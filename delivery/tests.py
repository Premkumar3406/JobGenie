from django.conf import settings
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import Customer, JobNotification, SavedJob


class CustomerPasswordTests(TestCase):
    def test_password_is_hashed_and_can_be_verified(self):
        customer = Customer.objects.create(
            username="hashed-candidate",
            password="",
            email="hashed@example.com",
            mobile="",
            address="",
        )
        customer.set_password("long-enough-password")
        customer.save()

        self.assertNotEqual(customer.password, "long-enough-password")
        self.assertTrue(customer.check_password("long-enough-password"))
        self.assertFalse(customer.check_password("incorrect-password"))

    def test_legacy_plaintext_password_is_upgraded_after_successful_check(self):
        customer = Customer.objects.create(
            username="legacy-candidate",
            password="legacy-password",
            email="legacy@example.com",
            mobile="",
            address="",
        )

        self.assertTrue(customer.check_password("legacy-password"))
        customer.refresh_from_db()
        self.assertNotEqual(customer.password, "legacy-password")
        self.assertTrue(customer.check_password("legacy-password"))


class SavedJobModelTests(TestCase):
    def test_saved_job_string_uses_customer_and_job(self):
        customer = Customer.objects.create(
            username="candidate",
            password="password",
            email="candidate@example.com",
            mobile="",
            address="",
        )
        job = JobNotification.objects.create(
            job_title="Developer",
            company_name="Example Co",
            job_description="Build software.",
            job_role="Engineer",
            required_skills="Python",
            experience_required="0-2 years",
            job_location="Remote",
            salary_package="Competitive",
        )

        saved_job = SavedJob.objects.create(customer=customer, job=job)
        self.assertEqual(str(saved_job), "candidate saved Developer")


class LegacyPageRedirectTests(TestCase):
    def setUp(self):
        self.client = Client()

    def assert_streamlit_redirect(self, response, page, query=""):
        base_url = settings.JOBGENIE_STREAMLIT_URL.rstrip("/")
        expected = f"{base_url}/{page}" if page else f"{base_url}/"
        if query:
            expected = f"{expected}?{query}"
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], expected)

    @override_settings(JOBGENIE_STREAMLIT_URL="https://streamlit.example/")
    def test_static_django_pages_redirect_to_streamlit(self):
        routes = (
            ("index", [], ""),
            ("open_signup", [], "signup"),
            ("signup", [], "signup"),
            ("open_signin", [], "signin"),
            ("signin", [], "signin"),
            ("signout", [], ""),
            ("admin_home", [], "admin_home"),
            ("open_add_job", [], "add_job"),
            ("add_job", [], "add_job"),
            ("show_job", [], "show_jobs"),
            ("admin_candidates", [], "admin_candidate"),
            ("job_seeker_home", ["candidate"], "job_seeker_home"),
            ("saved_jobs", ["candidate"], "saved_jobs"),
            ("application_history", ["candidate"], "application_history"),
        )

        for route_name, args, page in routes:
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name, args=args))
                self.assert_streamlit_redirect(response, page)

    def test_job_routes_preserve_ids_for_streamlit_pages(self):
        routes = (
            ("job_candidates", [17], "admin_candidate"),
            ("open_update_job", [17], "update_job"),
            ("update_job", [17], "update_job"),
            ("delete_job", [17], "show_jobs"),
            ("job_details", [17, "candidate"], "view_job"),
            ("save_job", [17, "candidate"], "saved_jobs"),
            ("remove_saved_job", [23, "candidate"], "saved_jobs"),
            ("apply_job", [17, "candidate"], "apply_job"),
        )

        for route_name, args, page in routes:
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name, args=args))
                query = "job_id=17" if page in {
                    "admin_candidate",
                    "update_job",
                    "view_job",
                    "apply_job",
                } else ""
                self.assert_streamlit_redirect(response, page, query)
