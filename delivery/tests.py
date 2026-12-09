from django.test import TestCase
from django.urls import reverse

from .models import Customer, JobApplication, JobNotification, SavedJob


class CustomerPasswordTests(TestCase):
    def test_password_is_hashed_and_can_be_verified(self):
        customer = Customer.objects.create(
            username='hashed-candidate',
            password='',
            email='hashed@example.com',
            mobile='',
            address='',
        )
        customer.set_password('long-enough-password')
        customer.save()

        self.assertNotEqual(customer.password, 'long-enough-password')
        self.assertTrue(customer.check_password('long-enough-password'))
        self.assertFalse(customer.check_password('incorrect-password'))

    def test_hashed_password_authenticates_through_django_signin(self):
        customer = Customer.objects.create(
            username='streamlit-candidate',
            password='',
            email='streamlit@example.com',
            mobile='',
            address='',
        )
        customer.set_password('long-enough-password')
        customer.save()

        response = self.client.post(reverse('signin'), {
            'username': customer.username,
            'password': 'long-enough-password',
        })

        self.assertRedirects(
            response,
            reverse('job_seeker_home', args=[customer.username]),
        )

    def test_legacy_plaintext_password_is_upgraded_after_successful_login(self):
        customer = Customer.objects.create(
            username='legacy-candidate',
            password='legacy-password',
            email='legacy@example.com',
            mobile='',
            address='',
        )

        self.assertTrue(customer.check_password('legacy-password'))

        customer.refresh_from_db()
        self.assertNotEqual(customer.password, 'legacy-password')
        self.assertTrue(customer.check_password('legacy-password'))


class CustomerSignupTests(TestCase):
    def test_signup_saves_a_password_that_django_signin_can_verify(self):
        response = self.client.post(reverse('signup'), {
            'username': 'new-candidate',
            'password': 'long-enough-password',
            'email': 'new@example.com',
            'mobile': '1234567890',
            'address': 'Example address',
        })

        self.assertEqual(response.status_code, 200)
        customer = Customer.objects.get(username='new-candidate')
        self.assertTrue(customer.check_password('long-enough-password'))

    def test_signup_rejects_reserved_admin_name(self):
        response = self.client.post(reverse('signup'), {
            'username': 'admin',
            'password': 'long-enough-password',
            'email': 'new-admin@example.com',
            'mobile': '',
            'address': '',
        })

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Customer.objects.filter(username='admin').exists())


class SavedJobsTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            username='candidate',
            password='password',
            email='candidate@example.com',
            mobile='1234567890',
            address='Example address',
        )
        self.job = JobNotification.objects.create(
            job_title='Developer',
            company_name='Example Co',
            job_description='Build software.',
            job_role='Engineer',
            required_skills='Python',
            experience_required='0-2 years',
            job_location='Remote',
            salary_package='Competitive',
        )
        self.saved_job = SavedJob.objects.create(
            customer=self.customer,
            job=self.job,
        )

    def test_saved_jobs_page_renders(self):
        response = self.client.get(
            reverse('saved_jobs', args=[self.customer.username])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.job.job_title)
        self.assertContains(response, reverse(
            'remove_saved_job',
            args=[self.saved_job.id, self.customer.username],
        ))

    def test_remove_saved_job_deletes_only_current_customers_entry(self):
        response = self.client.get(
            reverse(
                'remove_saved_job',
                args=[self.saved_job.id, self.customer.username],
            )
        )

        self.assertRedirects(
            response,
            reverse('saved_jobs', args=[self.customer.username]),
        )
        self.assertFalse(SavedJob.objects.filter(id=self.saved_job.id).exists())

    def test_saved_job_string_uses_customer(self):
        self.assertEqual(
            str(self.saved_job),
            f'{self.customer.username} saved {self.job.job_title}',
        )


class AdminJobFlowTests(TestCase):
    def job_form_data(self):
        return {
            'job_title': 'Backend Developer',
            'company_name': 'Example Company',
            'job_description': 'Build and maintain services.',
            'job_role': 'Software Engineer',
            'required_skills': 'Python, Django',
            'experience_required': '2 years',
            'job_location': 'Remote',
            'employment_type': 'Full-Time',
            'salary_package': 'Competitive',
            'number_of_openings': '2',
            'application_deadline': '2027-01-31',
            'apply_link': 'https://example.com/careers',
            'job_status': 'Closed',
            'company_logo': 'https://example.com/logo.png',
        }

    def test_admin_dashboard_and_add_job_form_render(self):
        self.assertEqual(
            self.client.get(reverse('admin_home')).status_code,
            200,
        )
        response = self.client.get(reverse('open_add_job'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'delivery/add_job.html')

    def test_posting_job_saves_form_fields_and_returns_to_manage_jobs(self):
        response = self.client.post(
            reverse('add_job'),
            self.job_form_data(),
        )

        self.assertRedirects(response, reverse('show_job'))
        job = JobNotification.objects.get(company_name='Example Company')
        self.assertEqual(job.job_status, 'Closed')
        self.assertEqual(job.company_logo, 'https://example.com/logo.png')
        self.assertContains(self.client.get(reverse('show_job')), job.job_title)

    def test_updating_job_returns_to_populated_manage_jobs_page(self):
        job = JobNotification.objects.create(
            job_title='Old title',
            company_name='Example Company',
            job_description='Old description',
            job_role='Engineer',
            required_skills='Python',
            experience_required='1 year',
            job_location='Remote',
            salary_package='Competitive',
        )
        data = self.job_form_data()
        data['company_name'] = 'Updated Company'

        response = self.client.post(
            reverse('update_job', args=[job.id]),
            data,
        )

        self.assertRedirects(response, reverse('show_job'))
        job.refresh_from_db()
        self.assertEqual(job.company_name, 'Updated Company')
        self.assertEqual(job.job_status, 'Closed')

    def test_admin_login_redirects_to_admin_dashboard(self):
        admin = Customer.objects.create(
            username='admin',
            password='admin-password',
            email='admin@example.com',
            mobile='1234567890',
            address='Admin address',
        )

        response = self.client.post(reverse('signin'), {
            'username': admin.username,
            'password': admin.password,
        })

        self.assertRedirects(response, reverse('admin_home'))
        self.assertTrue(self.client.session['is_admin'])

    def test_admin_dashboard_contains_live_job_counts(self):
        JobNotification.objects.create(
            job_title='Active job',
            company_name='Active Company',
            job_description='Description',
            job_role='Engineer',
            required_skills='Python',
            experience_required='1 year',
            job_location='Remote',
            salary_package='Competitive',
            job_status='Active',
        )
        JobNotification.objects.create(
            job_title='Closed job',
            company_name='Closed Company',
            job_description='Description',
            job_role='Engineer',
            required_skills='Java',
            experience_required='2 years',
            job_location='Remote',
            salary_package='Competitive',
            job_status='Closed',
        )

        response = self.client.get(reverse('admin_home'))

        self.assertContains(response, '2')
        self.assertContains(response, 'Active Jobs')
        self.assertContains(response, 'Closed Jobs')


class AdminCandidateProfilesTests(TestCase):
    def setUp(self):
        self.admin = Customer.objects.create(
            username='admin',
            password='admin-password',
            email='admin@example.com',
            mobile='1234567890',
            address='Admin address',
        )
        self.candidate = Customer.objects.create(
            username='profile-candidate',
            password='password',
            email='candidate@example.com',
            mobile='9876543210',
            address='Candidate address',
        )
        self.job = JobNotification.objects.create(
            job_title='Product Engineer',
            company_name='Example Company',
            job_description='Build software.',
            job_role='Engineer',
            required_skills='Python',
            experience_required='2 years',
            job_location='Remote',
            salary_package='Competitive',
        )
        JobApplication.objects.create(customer=self.candidate, job=self.job)

        session = self.client.session
        session['username'] = self.admin.username
        session['is_admin'] = True
        session.save()

    def test_admin_dashboard_and_job_list_link_to_candidate_profiles(self):
        dashboard = self.client.get(reverse('admin_home'))
        job_list = self.client.get(reverse('show_job'))

        self.assertContains(
            dashboard, reverse('admin_candidates')
        )
        self.assertContains(dashboard, self.candidate.username)
        self.assertContains(dashboard, self.job.job_title)
        self.assertContains(
            job_list, reverse('job_candidates', args=[self.job.id])
        )

    def test_candidate_profiles_show_applicant_contact_and_applied_job(self):
        response = self.client.get(reverse('admin_candidates'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.candidate.username)
        self.assertContains(response, self.candidate.email)
        self.assertContains(response, self.candidate.mobile)
        self.assertContains(response, self.candidate.address)
        self.assertContains(response, self.job.job_title)
        self.assertContains(response, self.job.company_name)

    def test_job_candidate_page_filters_to_selected_job(self):
        other_candidate = Customer.objects.create(
            username='other-candidate',
            password='password',
            email='other@example.com',
            mobile='1111111111',
            address='Other address',
        )
        other_job = JobNotification.objects.create(
            job_title='Designer',
            company_name='Other Company',
            job_description='Design products.',
            job_role='Designer',
            required_skills='Design',
            experience_required='1 year',
            job_location='Remote',
            salary_package='Competitive',
        )
        JobApplication.objects.create(
            customer=other_candidate, job=other_job
        )

        response = self.client.get(reverse(
            'job_candidates', args=[self.job.id]
        ))

        self.assertContains(response, self.candidate.username)
        self.assertNotContains(response, other_candidate.username)

    def test_candidate_profiles_require_admin_session(self):
        self.client.session.flush()

        response = self.client.get(reverse('admin_candidates'))

        self.assertRedirects(response, reverse('open_signin'))


class JobSeekerApplicationFlowTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            username='applicant',
            password='password',
            email='applicant@example.com',
            mobile='1234567890',
            address='Applicant address',
        )
        self.job = JobNotification.objects.create(
            job_title='Developer',
            company_name='Example Co',
            job_description='Build software.',
            job_role='Engineer',
            required_skills='Python',
            experience_required='0-2 years',
            job_location='Remote',
            salary_package='Competitive',
            apply_link='https://example.com/apply',
        )

    def test_dashboard_links_to_applications_and_application_form(self):
        response = self.client.get(
            reverse('job_seeker_home', args=[self.customer.username])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse(
            'application_history', args=[self.customer.username]
        ))
        self.assertContains(response, reverse(
            'apply_job', args=[self.job.id, self.customer.username]
        ))
        self.assertContains(response, 'Apply Now')

    def test_apply_form_prefills_customer_profile(self):
        response = self.client.get(reverse(
            'apply_job', args=[self.job.id, self.customer.username]
        ))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'delivery/application_form.html')
        self.assertContains(response, self.customer.username)
        self.assertContains(response, self.customer.email)
        self.assertContains(response, self.customer.mobile)
        self.assertContains(response, self.customer.address)

    def test_submitting_application_saves_profile_and_confirms_once(self):
        apply_url = reverse(
            'apply_job', args=[self.job.id, self.customer.username]
        )
        application_data = {
            'applicant_name': 'Applicant Name',
            'applicant_email': 'applicant@example.com',
            'applicant_mobile': '1234567890',
            'applicant_address': 'New Applicant Address',
        }

        first_response = self.client.post(apply_url, application_data)
        second_response = self.client.post(apply_url, application_data)

        self.assertEqual(first_response.status_code, 200)
        self.assertTemplateUsed(
            first_response, 'delivery/application_confirmation.html'
        )
        self.assertRedirects(
            second_response,
            reverse('application_history', args=[self.customer.username]),
        )
        application = JobApplication.objects.get(
            customer=self.customer, job=self.job
        )
        self.assertEqual(application.applicant_name, 'Applicant Name')
        self.assertEqual(application.applicant_email, 'applicant@example.com')
        self.assertEqual(application.applicant_mobile, '1234567890')
        self.assertEqual(application.applicant_address, 'New Applicant Address')
        session = self.client.session
        session['is_admin'] = True
        session.save()
        candidate_profiles = self.client.get(reverse('admin_candidates'))
        self.assertContains(candidate_profiles, 'Applicant Name')
        self.assertContains(candidate_profiles, 'New Applicant Address')
        self.assertFalse(SavedJob.objects.filter(
            customer=self.customer, job=self.job
        ).exists())
        dashboard_response = self.client.get(reverse(
            'job_seeker_home', args=[self.customer.username]
        ))
        self.assertContains(
            dashboard_response, 'You already applied for this job'
        )
        self.assertContains(dashboard_response, self.job.job_title)
        self.assertNotContains(dashboard_response, 'Apply Now')

    def test_application_history_shows_submitted_jobs(self):
        JobApplication.objects.create(customer=self.customer, job=self.job)

        response = self.client.get(reverse(
            'application_history', args=[self.customer.username]
        ))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.job.job_title)
        self.assertContains(response, self.job.company_name)

    def test_closed_jobs_cannot_be_applied_to(self):
        self.job.job_status = 'Closed'
        self.job.save()

        response = self.client.get(reverse(
            'apply_job', args=[self.job.id, self.customer.username]
        ))

        self.assertEqual(response.status_code, 400)
        self.assertFalse(JobApplication.objects.exists())

    def test_application_form_does_not_require_external_application_link(self):
        self.job.apply_link = ''
        self.job.save()

        response = self.client.get(reverse(
            'apply_job', args=[self.job.id, self.customer.username]
        ))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'delivery/application_form.html')
        self.assertFalse(JobApplication.objects.exists())
