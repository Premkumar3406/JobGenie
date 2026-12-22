import json
import os
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from django.core.cache import cache
from django.core.management import call_command, CommandError
from django.test import override_settings
from django.test import Client, TestCase
from django.core.files.uploadedfile import SimpleUploadedFile

from .arbeitnow import ARBEITNOW_CACHE_KEY, get_arbeitnow_jobs
from .models import Customer, JobApplication, JobNotification, JobOpening, SavedJob


class StreamlitApiTests(TestCase):
    def setUp(self):
        self.media_directory = TemporaryDirectory()
        media_settings = override_settings(MEDIA_ROOT=self.media_directory.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)
        self.addCleanup(self.media_directory.cleanup)
        self.client = Client(enforce_csrf_checks=True)
        csrf_response = self.client.get('/api/csrf/')
        self.csrf_token = csrf_response.json()['csrf_token']

    def post_json(self, url, payload, token=None):
        return self.client.post(
            url,
            data=json.dumps(payload),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=token or self.csrf_token,
            HTTP_REFERER='http://testserver/',
        )

    def post_multipart(self, url, payload, token=None):
        return self.client.post(
            url,
            data=payload,
            HTTP_X_CSRFTOKEN=token or self.csrf_token,
            HTTP_REFERER='http://testserver/',
        )

    def create_customer(self, username):
        customer = Customer.objects.create(
            username=username,
            password='',
            email=f'{username}@example.com',
            mobile='1234567890',
            address='Example address',
        )
        customer.set_password('long-enough-password')
        customer.save()
        return customer

    def login(self, username):
        response = self.post_json('/api/auth/login/', {
            'username': username,
            'password': 'long-enough-password',
        })
        self.assertEqual(response.status_code, 200)
        self.csrf_token = response.json()['csrf_token']
        return self.csrf_token

    def create_job(self, **overrides):
        values = {
            'job_title': 'Python Developer',
            'company_name': 'Example Inc',
            'job_description': 'Build and maintain services.',
            'job_role': 'Backend Developer',
            'required_skills': 'Python, Django',
            'experience_required': '0-2 years',
            'job_location': 'Remote',
            'employment_type': 'Full-Time',
            'salary_package': 'Competitive',
            'number_of_openings': 2,
            'application_deadline': None,
            'apply_link': 'https://example.com/jobs',
            'company_logo': '',
            'job_status': 'Active',
        }
        values.update(overrides)
        return JobNotification.objects.create(**values)

    def test_api_requires_a_signed_in_customer_and_admin(self):
        self.assertEqual(self.client.get('/api/jobs/').status_code, 401)
        self.assertEqual(self.client.get('/api/admin/jobs/').status_code, 401)

    @patch.dict(os.environ, {'JOBGENIE_INITIAL_ADMIN_PASSWORD': 'secure-admin-password'})
    def test_render_admin_bootstrap_creates_admin_once(self):
        call_command('bootstrap_render_admin')
        admin = Customer.objects.get(username='admin')
        self.assertTrue(admin.check_password('secure-admin-password'))

        os.environ.pop('JOBGENIE_INITIAL_ADMIN_PASSWORD')
        call_command('bootstrap_render_admin')
        self.assertEqual(Customer.objects.filter(username='admin').count(), 1)

    @patch.dict(os.environ, {}, clear=False)
    def test_render_admin_bootstrap_requires_a_password(self):
        os.environ.pop('JOBGENIE_INITIAL_ADMIN_PASSWORD', None)
        with self.assertRaises(CommandError):
            call_command('bootstrap_render_admin')

    def test_signup_and_login_create_a_csrf_protected_session(self):
        response = self.post_json('/api/auth/signup/', {
            'username': 'candidate',
            'password': 'long-enough-password',
            'email': 'candidate@example.com',
            'mobile': '1234567890',
            'address': 'Example address',
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            self.client.post(
                '/api/auth/login/',
                data=json.dumps({
                    'username': 'candidate',
                    'password': 'long-enough-password',
                }),
                content_type='application/json',
            ).status_code,
            403,
        )
        csrf_token = self.login('candidate')
        with patch('delivery.api.get_arbeitnow_jobs', return_value=[]):
            jobs_response = self.client.get('/api/jobs/')
        self.assertEqual(jobs_response.status_code, 200)
        self.assertEqual(jobs_response.json()['jobs'], [])
        self.assertEqual(len(csrf_token), 64)

    def test_candidate_can_filter_save_apply_and_view_own_jobs(self):
        customer = self.create_customer('candidate')
        matching = self.create_job(job_location='Remote')
        self.create_job(job_title='Designer', job_location='London')
        csrf_token = self.login(customer.username)

        with patch('delivery.api.get_arbeitnow_jobs', return_value=[]):
            listing = self.client.get('/api/jobs/?location=remote')
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(
            [job['id'] for job in listing.json()['jobs']],
            [matching.id],
        )

        saved = self.post_json(
            f'/api/jobs/{matching.id}/save/',
            {},
            csrf_token,
        )
        self.assertEqual(saved.status_code, 201)
        self.assertEqual(SavedJob.objects.count(), 1)

        application = self.post_multipart(
            f'/api/jobs/{matching.id}/apply/',
            {
                'applicant_name': 'Candidate One',
                'applicant_email': 'candidate@example.com',
                'applicant_mobile': '1234567890',
                'applicant_address': 'Example address',
                'resume': SimpleUploadedFile(
                    'candidate.pdf',
                    b'%PDF-1.4 candidate resume',
                    content_type='application/pdf',
                ),
            },
            csrf_token,
        )
        self.assertEqual(application.status_code, 201)
        self.assertEqual(JobApplication.objects.count(), 1)
        application_data = application.json()
        self.assertEqual(
            application_data['resume_url'],
            f'/api/applications/{application_data["id"]}/resume/',
        )
        self.assertEqual(
            self.client.get('/api/applications/').json()['applications'][0]['job']['id'],
            matching.id,
        )
        resume_response = self.client.get(application_data['resume_url'])
        self.assertEqual(resume_response.status_code, 200)
        resume_content = b''.join(resume_response.streaming_content)
        resume_response.close()
        self.assertEqual(resume_content, b'%PDF-1.4 candidate resume')
        self.assertIn('attachment', resume_response['Content-Disposition'])

        detail = self.client.get(f'/api/jobs/{matching.id}/')
        self.assertTrue(detail.json()['is_saved'])
        self.assertTrue(detail.json()['is_applied'])

    def test_candidate_cannot_download_another_candidates_resume(self):
        owner = self.create_customer('owner')
        job = self.create_job()
        csrf_token = self.login(owner.username)
        application_response = self.post_multipart(
            f'/api/jobs/{job.id}/apply/',
            {
                'applicant_name': 'Owner',
                'applicant_email': 'owner@example.com',
                'applicant_mobile': '1234567890',
                'applicant_address': 'Example address',
                'resume': SimpleUploadedFile(
                    'owner.pdf',
                    b'%PDF-1.4 private resume',
                    content_type='application/pdf',
                ),
            },
            csrf_token,
        )
        self.assertEqual(application_response.status_code, 201)
        resume_url = application_response.json()['resume_url']

        other_candidate = self.create_customer('other')
        self.login(other_candidate.username)
        response = self.client.get(resume_url)

        self.assertEqual(response.status_code, 404)

        admin = self.create_customer('admin')
        self.login(admin.username)
        admin_response = self.client.get(resume_url)
        self.assertEqual(admin_response.status_code, 200)
        admin_response.close()

    def test_application_requires_a_pdf_or_docx_resume(self):
        candidate = self.create_customer('candidate')
        job = self.create_job()
        csrf_token = self.login(candidate.username)
        response = self.post_multipart(
            f'/api/jobs/{job.id}/apply/',
            {
                'applicant_name': 'Candidate',
                'applicant_email': 'candidate@example.com',
                'applicant_mobile': '1234567890',
                'applicant_address': 'Example address',
                'resume': SimpleUploadedFile(
                    'candidate.txt',
                    b'not a supported resume',
                    content_type='text/plain',
                ),
            },
            csrf_token,
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('resume', response.json()['errors'])

    def test_admin_can_create_jobs_and_specialized_openings(self):
        admin = self.create_customer('admin')
        csrf_token = self.login(admin.username)

        job_payload = {
            'job_title': 'Python Developer',
            'company_name': 'Example Inc',
            'job_description': 'Build and maintain services.',
            'job_role': 'Backend Developer',
            'required_skills': 'Python, Django',
            'experience_required': '0-2 years',
            'job_location': 'Remote',
            'employment_type': 'Full-Time',
            'salary_package': 'Competitive',
            'number_of_openings': 2,
            'application_deadline': None,
            'apply_link': 'https://example.com/jobs',
            'company_logo': '',
            'job_status': 'Active',
        }
        created = self.post_json(
            '/api/admin/jobs/create/',
            job_payload,
            csrf_token,
        )
        self.assertEqual(created.status_code, 201)
        job_id = created.json()['job']['id']

        opening = self.post_json(
            f'/api/jobs/{job_id}/add-opening/',
            {
                'name': 'Platform Team',
                'description': 'Own platform services.',
                'price': 900000,
                'remote_friendly': True,
                'picture': 'https://example.com/team.png',
            },
            csrf_token,
        )
        self.assertEqual(opening.status_code, 201)
        self.assertEqual(JobOpening.objects.count(), 1)

        detail = self.client.get(f'/api/jobs/{job_id}/')
        self.assertEqual(
            detail.json()['applications'],
            [],
        )
        self.assertEqual(
            detail.json()['itemList'][0]['remote_friendly'],
            True,
        )

    def test_regular_customer_cannot_access_admin_api(self):
        customer = self.create_customer('candidate')
        self.login(customer.username)
        self.assertEqual(self.client.get('/api/admin/jobs/').status_code, 403)

    def test_only_admin_can_delete_a_job(self):
        job = self.create_job()
        candidate = self.create_customer('candidate')
        candidate_token = self.login(candidate.username)

        forbidden = self.client.delete(
            f'/api/admin/jobs/{job.id}/delete/',
            HTTP_X_CSRFTOKEN=candidate_token,
            HTTP_REFERER='http://testserver/',
        )
        self.assertEqual(forbidden.status_code, 403)
        self.assertTrue(JobNotification.objects.filter(id=job.id).exists())

        self.csrf_token = candidate_token
        admin = self.create_customer('admin')
        admin_token = self.login(admin.username)
        deleted = self.client.delete(
            f'/api/admin/jobs/{job.id}/delete/',
            HTTP_X_CSRFTOKEN=admin_token,
            HTTP_REFERER='http://testserver/',
        )
        self.assertEqual(deleted.status_code, 200)
        self.assertFalse(JobNotification.objects.filter(id=job.id).exists())


class ArbeitnowIntegrationTests(TestCase):
    def setUp(self):
        cache.delete(ARBEITNOW_CACHE_KEY)

    def tearDown(self):
        cache.delete(ARBEITNOW_CACHE_KEY)

    def test_external_jobs_are_normalized_cached_and_filtered(self):
        response = Mock()
        response.json.return_value = {
            'data': [
                {
                    'slug': 'python-remote',
                    'company_name': 'Example GmbH',
                    'title': 'Python Developer',
                    'description': (
                        '&lt;p&gt;Build Python systems&lt;/p&gt;'
                        '&lt;script&gt;ignore this&lt;/script&gt;'
                    ),
                    'remote': True,
                    'url': 'https://www.arbeitnow.com/jobs/python-remote',
                    'tags': ['Python', 'Django'],
                    'job_types': ['Full Time'],
                    'location': 'Berlin',
                    'created_at': 1796874919,
                },
                {
                    'slug': 'designer',
                    'company_name': 'Design GmbH',
                    'title': 'Product Designer',
                    'url': 'https://www.arbeitnow.com/jobs/designer',
                    'tags': ['Design'],
                    'job_types': ['Full Time'],
                    'location': 'Berlin',
                },
            ],
        }

        with patch('delivery.arbeitnow.requests.get', return_value=response) as get:
            jobs = get_arbeitnow_jobs(
                query='python',
                location='remote',
                skills='django',
                employment_type='Full-Time',
            )
            get_arbeitnow_jobs()

        get.assert_called_once()
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]['id'], 'arbeitnow:python-remote')
        self.assertEqual(jobs[0]['source'], 'Arbeitnow')
        self.assertEqual(jobs[0]['job_location'], 'Remote · Berlin')
        self.assertEqual(jobs[0]['job_description'], 'Build Python systems')
        self.assertEqual(
            jobs[0]['apply_link'],
            'https://www.arbeitnow.com/jobs/python-remote',
        )

    def test_unsafe_external_application_urls_are_not_returned(self):
        response = Mock()
        response.json.return_value = {
            'data': [{
                'slug': 'unsafe-link',
                'company_name': 'Example GmbH',
                'title': 'Developer',
                'url': 'javascript:alert(1)',
            }],
        }

        with patch('delivery.arbeitnow.requests.get', return_value=response):
            jobs = get_arbeitnow_jobs()

        self.assertEqual(jobs[0]['apply_link'], '')

    def test_api_returns_external_jobs_and_surfaces_upstream_errors(self):
        customer = Customer.objects.create(
            username='candidate',
            password='',
            email='candidate@example.com',
            mobile='1234567890',
            address='Example address',
        )
        customer.set_password('long-enough-password')
        customer.save()
        client = Client()
        client.post('/api/csrf/')
        response = client.post(
            '/api/auth/login/',
            data=json.dumps({
                'username': customer.username,
                'password': 'long-enough-password',
            }),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)

        external_job = {
            'id': 'arbeitnow:sample-job',
            'source': 'Arbeitnow',
            'job_title': 'Sample role',
            'apply_link': 'https://www.arbeitnow.com/jobs/sample-job',
        }
        with patch(
            'delivery.api.get_arbeitnow_jobs',
            return_value=[external_job],
        ):
            listing = client.get('/api/jobs/')
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.json()['arbeitnow_jobs'], [external_job])

        from .arbeitnow import ArbeitnowError

        with patch(
            'delivery.api.get_arbeitnow_jobs',
            side_effect=ArbeitnowError('Arbeitnow is temporarily unavailable.'),
        ):
            listing = client.get('/api/jobs/')
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.json()['jobs'], [])
        self.assertEqual(
            listing.json()['arbeitnow_error'],
            'Arbeitnow is temporarily unavailable.',
        )
