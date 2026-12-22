import json
import mimetypes
from decimal import Decimal, InvalidOperation
from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator, URLValidator
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import FileResponse, JsonResponse
from django.middleware.csrf import get_token, rotate_token
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.dateparse import parse_date
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods

from .arbeitnow import ArbeitnowError, get_arbeitnow_jobs
from .forms import JobApplicationForm
from .models import (
    Customer,
    JobApplication,
    JobNotification,
    JobOpening,
    SavedJob,
)


def _read_json(request):
    try:
        payload = json.loads(request.body or b'{}')
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None, JsonResponse(
            {'error': 'Request body must contain valid JSON.'},
            status=400,
        )
    if not isinstance(payload, dict):
        return None, JsonResponse(
            {'error': 'Request body must be a JSON object.'},
            status=400,
        )
    return payload, None


def _customer_for_request(request, admin=False):
    username = request.session.get('username')
    if not username:
        return None, JsonResponse({'error': 'Sign in is required.'}, status=401)

    customer = Customer.objects.filter(username__iexact=username).first()
    if customer is None:
        request.session.flush()
        return None, JsonResponse({'error': 'Sign in is required.'}, status=401)

    if admin and (
        request.session.get('is_admin') is not True
        or customer.username.lower() != 'admin'
    ):
        return None, JsonResponse({'error': 'Admin access is required.'}, status=403)
    return customer, None


def _serialize_customer(customer):
    return {
        'username': customer.username,
        'email': customer.email,
        'mobile': customer.mobile,
        'address': customer.address,
    }


def _serialize_application(application):
    return {
        'id': application.id,
        'applicant_name': application.applicant_name,
        'applicant_email': application.applicant_email,
        'applicant_mobile': application.applicant_mobile,
        'applicant_address': application.applicant_address,
        'resume_url': (
            reverse('api_application_resume', args=[application.id])
            if application.resume else None
        ),
        'resume_name': (
            application.resume.name.rsplit('/', 1)[-1]
            if application.resume else None
        ),
        'applied_at': application.applied_at.isoformat(),
        'customer': _serialize_customer(application.customer),
        'job': _serialize_job(application.job),
    }


def _serialize_opening(opening):
    return {
        'id': opening.id,
        'name': opening.name,
        'description': opening.description,
        'price': str(opening.price),
        'remote_friendly': opening.remote_friendly,
        'picture': opening.picture,
    }


def _serialize_job(job, include_applications=False):
    data = {
        'id': job.id,
        'job_title': job.job_title,
        'company_name': job.company_name,
        'job_description': job.job_description,
        'job_role': job.job_role,
        'required_skills': job.required_skills,
        'experience_required': job.experience_required,
        'job_location': job.job_location,
        'employment_type': job.employment_type,
        'salary_package': job.salary_package,
        'number_of_openings': job.number_of_openings,
        'application_deadline': (
            job.application_deadline.isoformat()
            if job.application_deadline else None
        ),
        'apply_link': job.apply_link,
        'posted_date': job.posted_date.isoformat(),
        'job_status': job.job_status,
        'company_logo': job.company_logo,
    }
    if include_applications:
        data['applications'] = [
            _serialize_application(application)
            for application in job.applications.select_related(
                'customer', 'job'
            ).order_by('-applied_at')
        ]
        data['itemList'] = [
            _serialize_opening(opening)
            for opening in job.specialized_openings.all()
        ]
    return data


def _job_values(payload):
    required_fields = (
        'job_title',
        'company_name',
        'job_description',
        'job_role',
        'required_skills',
        'experience_required',
        'job_location',
        'salary_package',
        'apply_link',
    )
    values = {}
    errors = {}
    for field in required_fields:
        value = str(payload.get(field, '') or '').strip()
        max_length = JobNotification._meta.get_field(field).max_length
        if not value:
            errors[field] = 'This field is required.'
        elif max_length and len(value) > max_length:
            errors[field] = 'This value is too long.'
        values[field] = value

    employment_type = payload.get('employment_type')
    if employment_type not in dict(JobNotification.EMPLOYMENT_TYPES):
        errors['employment_type'] = 'Choose a valid employment type.'
    else:
        values['employment_type'] = employment_type

    job_status = payload.get('job_status', 'Active')
    if job_status not in dict(JobNotification.STATUS_CHOICES):
        errors['job_status'] = 'Choose a valid job status.'
    else:
        values['job_status'] = job_status

    try:
        raw_openings = payload.get('number_of_openings', 1)
        if isinstance(raw_openings, bool):
            raise ValueError
        openings = int(raw_openings)
        if openings < 1:
            raise ValueError
        values['number_of_openings'] = openings
    except (TypeError, ValueError):
        errors['number_of_openings'] = 'Enter a positive whole number.'

    deadline = payload.get('application_deadline') or None
    if deadline:
        parsed_deadline = parse_date(str(deadline))
        if parsed_deadline is None:
            errors['application_deadline'] = 'Enter a valid date.'
        else:
            values['application_deadline'] = parsed_deadline
    else:
        values['application_deadline'] = None

    company_logo = str(payload.get('company_logo', '') or '').strip()
    if company_logo:
        if len(company_logo) > JobNotification._meta.get_field('company_logo').max_length:
            errors['company_logo'] = 'Enter a valid URL.'
        else:
            try:
                URLValidator()(company_logo)
            except ValidationError:
                errors['company_logo'] = 'Enter a valid URL.'
    values['company_logo'] = company_logo

    if len(values.get('apply_link', '')) > JobNotification._meta.get_field('apply_link').max_length:
        errors['apply_link'] = 'Enter a valid URL.'
    else:
        try:
            URLValidator()(values.get('apply_link', ''))
        except ValidationError:
            errors['apply_link'] = 'Enter a valid URL.'

    if errors:
        return None, JsonResponse({'errors': errors}, status=400)
    return values, None


@ensure_csrf_cookie
@require_http_methods(['GET'])
def csrf_token(request):
    from django.conf import settings

    return JsonResponse({
        'csrf_token': get_token(request),
        'csrf_cookie_name': settings.CSRF_COOKIE_NAME,
        'session_cookie_name': settings.SESSION_COOKIE_NAME,
    })


@require_http_methods(['GET'])
def current_session(request):
    customer, error = _customer_for_request(request)
    if error:
        return error
    return JsonResponse({
        'username': customer.username,
        'is_admin': request.session.get('is_admin') is True,
        'email': customer.email,
        'mobile': customer.mobile,
        'address': customer.address,
    })


@require_http_methods(['POST'])
def signup(request):
    payload, error = _read_json(request)
    if error:
        return error

    username = str(payload.get('username', '')).strip()
    password = str(payload.get('password', ''))
    email = str(payload.get('email', '')).strip().lower()
    mobile = str(payload.get('mobile', '')).strip()
    address = str(payload.get('address', '')).strip()
    errors = {}

    if len(username) < 3 or len(username) > 100:
        errors['username'] = 'Username must be between 3 and 100 characters.'
    elif username.lower() == 'admin':
        errors['username'] = 'This username is reserved.'
    elif Customer.objects.filter(username__iexact=username).exists():
        errors['username'] = 'This username is already registered.'

    if len(password) < 8:
        errors['password'] = 'Password must contain at least 8 characters.'
    try:
        EmailValidator()(email)
    except ValidationError:
        errors['email'] = 'Enter a valid email address.'

    if Customer.objects.filter(email__iexact=email).exists():
        errors['email'] = 'This email is already registered.'
    if len(mobile) != 10 or not mobile.isdigit():
        errors['mobile'] = 'Enter a valid 10-digit mobile number.'
    if not address or len(address) > 50:
        errors['address'] = 'Address is required and must be 50 characters or fewer.'
    if errors:
        return JsonResponse({'errors': errors}, status=400)

    customer = Customer(
        username=username,
        email=email,
        mobile=mobile,
        address=address,
    )
    customer.set_password(password)
    customer.save()
    return JsonResponse({'message': 'Account created successfully.'}, status=201)


@require_http_methods(['POST'])
def signin(request):
    payload, error = _read_json(request)
    if error:
        return error

    username = str(payload.get('username', '')).strip()
    password = str(payload.get('password', ''))
    customer = next(
        (
            candidate
            for candidate in Customer.objects.filter(
                username__iexact=username
            ).order_by('id')
            if candidate.check_password(password)
        ),
        None,
    )
    if customer is None:
        return JsonResponse(
            {'error': 'Invalid username or password.'},
            status=401,
        )

    request.session.cycle_key()
    rotate_token(request)
    request.session['username'] = customer.username
    request.session['is_admin'] = customer.username.lower() == 'admin'
    return JsonResponse({
        'username': customer.username,
        'is_admin': request.session['is_admin'],
        'csrf_token': get_token(request),
    })


@require_http_methods(['POST'])
def signout(request):
    request.session.flush()
    return JsonResponse({'message': 'Signed out.'})


@require_http_methods(['GET'])
def jobs(request):
    customer, error = _customer_for_request(request)
    if error:
        return error

    job_list = JobNotification.objects.all()
    query = request.GET.get('q', '').strip()
    location = request.GET.get('location', '').strip()
    skills = request.GET.get('skills', '').strip()
    experience = request.GET.get('experience', '').strip()
    employment_type = request.GET.get('employment_type', '').strip()
    if query:
        job_list = job_list.filter(
            Q(job_title__icontains=query)
            | Q(company_name__icontains=query)
            | Q(job_role__icontains=query)
        )
    if location:
        job_list = job_list.filter(job_location__icontains=location)
    if skills:
        job_list = job_list.filter(required_skills__icontains=skills)
    if experience:
        job_list = job_list.filter(experience_required__icontains=experience)
    if employment_type and employment_type != 'All':
        job_list = job_list.filter(employment_type=employment_type)

    saved_job_ids = list(
        SavedJob.objects.filter(customer=customer).values_list('job_id', flat=True)
    )
    applied_job_ids = list(
        JobApplication.objects.filter(customer=customer).values_list('job_id', flat=True)
    )
    response_data = {
        'jobs': [_serialize_job(job) for job in job_list.order_by('-posted_date')],
        'saved_job_ids': saved_job_ids,
        'applied_job_ids': applied_job_ids,
    }
    try:
        response_data['arbeitnow_jobs'] = get_arbeitnow_jobs(
            query=query,
            location=location,
            skills=skills,
            experience=experience,
            employment_type=employment_type,
        )
    except ArbeitnowError as error:
        response_data['arbeitnow_jobs'] = []
        response_data['arbeitnow_error'] = str(error)
    return JsonResponse(response_data)


@require_http_methods(['GET'])
def job_detail(request, job_id):
    customer, error = _customer_for_request(request)
    if error:
        return error
    job = get_object_or_404(JobNotification, id=job_id)
    data = _serialize_job(
        job,
        include_applications=request.session.get('is_admin') is True,
    )
    data['is_saved'] = SavedJob.objects.filter(customer=customer, job=job).exists()
    data['is_applied'] = JobApplication.objects.filter(customer=customer, job=job).exists()
    return JsonResponse(data)


@require_http_methods(['POST'])
def save_job(request, job_id):
    customer, error = _customer_for_request(request)
    if error:
        return error
    job = get_object_or_404(JobNotification, id=job_id)
    saved_job, created = SavedJob.objects.get_or_create(
        customer=customer,
        job=job,
    )
    return JsonResponse(
        {'id': saved_job.id, 'created': created},
        status=201 if created else 200,
    )


@require_http_methods(['GET'])
def saved_jobs(request):
    customer, error = _customer_for_request(request)
    if error:
        return error
    entries = customer.saved_jobs.select_related('job').order_by('-saved_at')
    return JsonResponse({
        'saved_entries': [
            {
                'id': entry.id,
                'saved_at': entry.saved_at.isoformat(),
                'job': _serialize_job(entry.job),
            }
            for entry in entries
        ],
    })


@require_http_methods(['POST'])
def remove_saved_job(request, saved_id):
    customer, error = _customer_for_request(request)
    if error:
        return error
    entry = get_object_or_404(SavedJob, id=saved_id, customer=customer)
    entry.delete()
    return JsonResponse({'message': 'Saved job removed.'})


@require_http_methods(['POST'])
def apply_job(request, job_id):
    customer, error = _customer_for_request(request)
    if error:
        return error
    job = get_object_or_404(JobNotification, id=job_id)
    if job.job_status != 'Active':
        return JsonResponse({'error': 'This job is no longer accepting applications.'}, status=400)
    if JobApplication.objects.filter(customer=customer, job=job).exists():
        return JsonResponse({'error': 'You have already applied for this job.'}, status=409)

    form = JobApplicationForm(request.POST, request.FILES)
    if not form.is_valid():
        return JsonResponse({'errors': form.errors.get_json_data()}, status=400)

    try:
        with transaction.atomic():
            application = JobApplication.objects.create(
                customer=customer,
                job=job,
                **form.cleaned_data,
            )
    except IntegrityError:
        return JsonResponse({'error': 'You have already applied for this job.'}, status=409)
    return JsonResponse(_serialize_application(application), status=201)


@require_http_methods(['GET'])
def application_resume(request, application_id):
    customer, error = _customer_for_request(
        request,
        admin=request.session.get('is_admin') is True,
    )
    if error:
        return error
    application = get_object_or_404(
        JobApplication.objects.select_related('customer'),
        id=application_id,
    )
    is_admin = (
        request.session.get('is_admin') is True
        and customer.username.lower() == 'admin'
    )
    if not is_admin and application.customer_id != customer.id:
        return JsonResponse({'error': 'Resume not found.'}, status=404)
    if not application.resume:
        return JsonResponse({'error': 'No resume was uploaded.'}, status=404)

    content_type = mimetypes.guess_type(application.resume.name)[0]
    return FileResponse(
        application.resume.open('rb'),
        as_attachment=True,
        filename=application.resume.name.rsplit('/', 1)[-1],
        content_type=content_type or 'application/octet-stream',
    )


@require_http_methods(['GET'])
def applications(request):
    customer, error = _customer_for_request(request)
    if error:
        return error
    application_list = customer.applications.select_related(
        'customer', 'job'
    ).order_by('-applied_at')
    return JsonResponse({
        'applications': [
            _serialize_application(application)
            for application in application_list
        ],
    })


@require_http_methods(['GET'])
def admin_dashboard(request):
    _, error = _customer_for_request(request, admin=True)
    if error:
        return error
    jobs = JobNotification.objects.all()
    recent = JobApplication.objects.select_related(
        'customer', 'job'
    ).order_by('-applied_at')[:5]
    return JsonResponse({
        'total_jobs': jobs.count(),
        'active_jobs': jobs.filter(job_status='Active').count(),
        'closed_jobs': jobs.filter(job_status='Closed').count(),
        'total_candidates': Customer.objects.exclude(username__iexact='admin').count(),
        'recent_applications': [
            _serialize_application(application)
            for application in recent
        ],
    })


@require_http_methods(['GET'])
def admin_jobs(request, job_id=None):
    _, error = _customer_for_request(request, admin=True)
    if error:
        return error
    if job_id is not None:
        job = get_object_or_404(JobNotification, id=job_id)
        return JsonResponse({'job': _serialize_job(job)})
    job_list = JobNotification.objects.all().order_by('-posted_date')
    return JsonResponse({
        'jobList': [_serialize_job(job) for job in job_list],
    })


@require_http_methods(['POST'])
def create_job(request):
    customer, error = _customer_for_request(request, admin=True)
    if error:
        return error
    payload, error = _read_json(request)
    if error:
        return error
    values, error = _job_values(payload)
    if error:
        return error
    job = JobNotification.objects.create(posted_by=customer, **values)
    return JsonResponse({'job': _serialize_job(job)}, status=201)


@require_http_methods(['PUT'])
def update_job(request, job_id):
    _, error = _customer_for_request(request, admin=True)
    if error:
        return error
    payload, error = _read_json(request)
    if error:
        return error
    values, error = _job_values(payload)
    if error:
        return error
    job = get_object_or_404(JobNotification, id=job_id)
    for field, value in values.items():
        setattr(job, field, value)
    job.save()
    return JsonResponse({'job': _serialize_job(job)})


@require_http_methods(['DELETE'])
def delete_job(request, job_id):
    _, error = _customer_for_request(request, admin=True)
    if error:
        return error
    job = get_object_or_404(JobNotification, id=job_id)
    job.delete()
    return JsonResponse({'message': 'Job deleted.'})


@require_http_methods(['GET'])
def admin_candidates(request):
    _, error = _customer_for_request(request, admin=True)
    if error:
        return error
    applications = JobApplication.objects.select_related(
        'customer', 'job'
    ).order_by('-applied_at')
    job = None
    job_id = request.GET.get('job_id')
    if job_id:
        job = get_object_or_404(JobNotification, id=job_id)
        applications = applications.filter(job=job)
    return JsonResponse({
        'job': _serialize_job(job) if job else None,
        'applications': [
            _serialize_application(application)
            for application in applications
        ],
    })


@require_http_methods(['POST'])
def add_opening(request, job_id):
    _, error = _customer_for_request(request, admin=True)
    if error:
        return error
    payload, error = _read_json(request)
    if error:
        return error
    name = str(payload.get('name', '')).strip()
    description = str(payload.get('description', '')).strip()
    picture = str(payload.get('picture', '') or '').strip()
    try:
        price = Decimal(str(payload.get('price', 0))).quantize(Decimal('0.01'))
        if price < 0:
            raise ValueError
    except (InvalidOperation, TypeError, ValueError):
        return JsonResponse({'errors': {'price': 'Enter a non-negative amount.'}}, status=400)
    if not name or not description:
        return JsonResponse({'error': 'Track title and description are required.'}, status=400)
    if picture:
        try:
            URLValidator()(picture)
        except ValidationError:
            return JsonResponse({'errors': {'picture': 'Enter a valid URL.'}}, status=400)
    job = get_object_or_404(JobNotification, id=job_id)
    opening = JobOpening.objects.create(
        job=job,
        name=name,
        description=description,
        price=price,
        remote_friendly=payload.get('remote_friendly') is True,
        picture=picture,
    )
    return JsonResponse({'opening': _serialize_opening(opening)}, status=201)
