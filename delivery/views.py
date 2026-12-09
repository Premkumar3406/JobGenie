from django.http import HttpResponse, HttpResponseNotAllowed  # pyright: ignore[reportMissingModuleSource]
from django.shortcuts import get_object_or_404, redirect, render
from .forms import JobApplicationForm
from .models import Customer, JobApplication, JobNotification, SavedJob

# Create your views here.
def index(request):
    return render(request, 'delivery/index.html')

def open_signup(request):
    return render(request, 'delivery/signup.html')

def signup(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password')
        email = request.POST.get('email', '').strip().lower()
        mobile = request.POST.get('mobile')
        address = request.POST.get('address')
        if username.lower() == 'admin':
            return HttpResponse("Reserved username!", status=400)
        if Customer.objects.filter(username__iexact=username).exists():
            return HttpResponse("Duplicate username!")
        if Customer.objects.filter(email__iexact=email).exists():
            return HttpResponse("Duplicate email!")
        customer = Customer(
            username=username,
            email=email,
            mobile=mobile,
            address=address,
        )
        customer.set_password(password)
        customer.save()
    return render(request, 'delivery/signin.html')

def open_signin(request):
    return render(request, 'delivery/signin.html')

def signin(request):
    if request.method != 'POST':
        return redirect('open_signin')

    username = request.POST.get('username', '').strip()
    password = request.POST.get('password', '')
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
        return render(request, 'delivery/signin.html',
                      {'error': 'Invalid username or password. Please try again.'})

    request.session['username'] = customer.username
    request.session['is_admin'] = customer.username.lower() == 'admin'
    if customer.username.lower() == 'admin':
        return redirect('admin_home')

    return redirect('job_seeker_home', username=customer.username)

def signout(request):
    request.session.flush()
    return redirect('open_signin')

def open_add_job(request):
    return render(request, 'delivery/add_job.html')

def add_job(request):
    if request.method != 'POST':
        return render(request, 'delivery/add_job.html')

    company_name = request.POST.get('company_name')
    job_fields = {
        'job_title': request.POST.get('job_title'),
        'company_name': company_name,
        'job_description': request.POST.get('job_description'),
        'job_role': request.POST.get('job_role'),
        'required_skills': request.POST.get('required_skills'),
        'experience_required': request.POST.get('experience_required'),
        'job_location': request.POST.get('job_location'),
        'employment_type': request.POST.get('employment_type'),
        'salary_package': request.POST.get('salary_package'),
        'number_of_openings': request.POST.get('number_of_openings'),
        'application_deadline': request.POST.get('application_deadline') or None,
        'apply_link': request.POST.get('apply_link'),
        'job_status': request.POST.get('job_status') or 'Active',
    }
    company_logo = request.POST.get('company_logo')
    if company_logo:
        job_fields['company_logo'] = company_logo

    JobNotification.objects.create(**job_fields)
    return redirect('show_job')

def admin_home(request):
    jobs = JobNotification.objects.all()
    recent_applications = JobApplication.objects.select_related(
        'customer', 'job'
    ).order_by('-applied_at')[:5]
    return render(request, 'delivery/admin_home.html', {
        'total_jobs': jobs.count(),
        'active_jobs': jobs.filter(job_status='Active').count(),
        'closed_jobs': jobs.filter(job_status='Closed').count(),
        'total_candidates': Customer.objects.exclude(username__iexact='admin').count(),
        'recent_applications': recent_applications,
    })

def show_job(request):
    jobs = JobNotification.objects.all()
    return render(request, 
                  'delivery/show_job.html', {
        'jobList': jobs
    })

def admin_candidates(request, job_id=None):
    if request.session.get('is_admin') is not True:
        return redirect('open_signin')

    job = None
    applications = JobApplication.objects.select_related(
        'customer', 'job'
    ).order_by('-applied_at')
    if job_id is not None:
        job = get_object_or_404(JobNotification, id=job_id)
        applications = applications.filter(job=job)

    return render(request, 'delivery/candidate_profiles.html', {
        'applications': applications,
        'job': job,
    })

def open_update_job(request, job_id):
    try:
        job = JobNotification.objects.get(id=job_id)
        return render(request,
         'delivery/update_job.html', {'job': job})
    except JobNotification.DoesNotExist:
        return HttpResponse("Job not found.")

def update_job(request, job_id):
    try:
        job = JobNotification.objects.get(id=job_id)
        if request.method == 'POST':
            job.job_title = request.POST.get('job_title')
            job.company_name = request.POST.get('company_name')
            job.job_description = request.POST.get('job_description')
            job.job_role = request.POST.get('job_role')
            job.required_skills = request.POST.get('required_skills')
            job.experience_required = request.POST.get('experience_required')
            job.job_location = request.POST.get('job_location')
            job.employment_type = request.POST.get('employment_type')
            job.salary_package = request.POST.get('salary_package')
            job.number_of_openings = request.POST.get('number_of_openings')
            job.application_deadline = request.POST.get('application_deadline') or None
            job.apply_link = request.POST.get('apply_link')
            job.job_status = request.POST.get('job_status')
            job.company_logo = request.POST.get('company_logo') or job.company_logo

            # Save the updated job notification
            job.save()
            return redirect('show_job')
    except JobNotification.DoesNotExist:
        return HttpResponse("Job not found.")

def delete_job(request, job_id):
    try:
        job = JobNotification.objects.get(id=job_id)
        job.delete()
        return redirect('show_job')
    except JobNotification.DoesNotExist:
        return HttpResponse("Job not found.")

def job_seeker_home(request, username):
    customer = get_object_or_404(Customer, username=username)
    jobs = JobNotification.objects.all()
    return render(request, 'delivery/jobseeker_home.html', {
        'job': jobs,
        'username': username,
        'saved_job_ids': set(
            customer.saved_jobs.values_list('job_id', flat=True)
        ),
        'applied_job_ids': set(
            customer.applications.values_list('job_id', flat=True)
        ),
    })

def job_details(request, job_id, username):
    job = get_object_or_404(JobNotification, id=job_id)
    return render(request, 'delivery/view_details.html',
                   {'job': job, 'username': username})

def save_job(request, job_id, username):
    customer = get_object_or_404(
        Customer,
        username=username
    )
    job = get_object_or_404(
        JobNotification,
        id=job_id
    )
    SavedJob.objects.get_or_create(
        customer=customer,
        job=job
    )
    return redirect('saved_jobs', username=username)

def saved_jobs(request, username):
    customer = get_object_or_404(Customer, username=username)
    saved_entries = customer.saved_jobs.all()
    return render(request, 'delivery/saved_jobs.html',
                   {'saved_entries': saved_entries, 'username': username})

def remove_saved_job(request, saved_id, username):
    customer = get_object_or_404(Customer, username=username)
    saved_job = get_object_or_404(SavedJob, id=saved_id, customer=customer)
    saved_job.delete()
    return redirect('saved_jobs', username=username)


def apply_job(request, job_id, username):
    if request.method not in ('GET', 'POST'):
        return HttpResponseNotAllowed(['GET', 'POST'])

    customer = get_object_or_404(Customer, username=username)
    job = get_object_or_404(JobNotification, id=job_id)

    if JobApplication.objects.filter(customer=customer, job=job).exists():
        return redirect('application_history', username=username)
    if job.job_status != 'Active':
        return HttpResponse("This job is no longer accepting applications.", status=400)

    initial = {
        'applicant_name': customer.username,
        'applicant_email': customer.email,
        'applicant_mobile': customer.mobile,
        'applicant_address': customer.address,
    }
    form = JobApplicationForm(
        request.POST if request.method == 'POST' else None,
        initial=initial,
    )

    if request.method == 'POST' and form.is_valid():
        application, created = JobApplication.objects.get_or_create(
            customer=customer,
            job=job,
            defaults=form.cleaned_data,
        )
        if not created:
            return redirect('application_history', username=username)

        return render(request, 'delivery/application_confirmation.html', {
            'application': application,
            'username': username,
        })

    return render(request, 'delivery/application_form.html', {
        'form': form,
        'job': job,
        'username': username,
    })

def application_history(request, username):
    customer = get_object_or_404(Customer, username=username)
    applications = customer.applications.select_related('job').order_by('-applied_at')
    return render(request, 'delivery/applications.html', {
        'applications': applications,
        'username': username,
    })
