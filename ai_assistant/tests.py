import json

from django.test import Client, TestCase
from django.urls import reverse

from delivery.models import Customer, JobApplication, JobNotification
from .models import ChatMessage, Conversation


class ChatbotApiTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = self.create_customer("admin")
        self.user = self.create_customer("candidate")
        self.other_user = self.create_customer("another-candidate")

    def create_customer(self, username):
        return Customer.objects.create(
            username=username,
            password="hashed-not-used",
            email=f"{username}@example.com",
            mobile="1234567890",
            address="Example address",
        )

    def create_job(self, title="Python Developer", **overrides):
        values = {
            "job_title": title,
            "company_name": "Example Co",
            "job_description": "Build backend services using Python.",
            "job_role": "Backend Developer",
            "required_skills": "Python, Django",
            "experience_required": "0-2 years",
            "job_location": "Remote",
            "employment_type": "Full-Time",
            "salary_package": "Competitive",
        }
        values.update(overrides)
        return JobNotification.objects.create(**values)

    def login_as(self, customer):
        session = self.client.session
        session["username"] = customer.username
        session["is_admin"] = customer.username.casefold() == "admin"
        session.save()

    def ask(self, question, conversation_id=None):
        payload = {"message": question}
        if conversation_id is not None:
            payload["conversation_id"] = conversation_id
        return self.client.post(
            reverse("chatbot_message"),
            data=json.dumps(payload),
            content_type="application/json",
        )

    def test_admin_gets_live_job_count(self):
        self.create_job("Python Developer")
        self.create_job("Java Developer")
        self.create_job("Closed Listing", job_status="Closed")
        self.login_as(self.admin)

        response = self.ask("How many jobs have been posted?")

        self.assertEqual(response.status_code, 200)
        self.assertIn("There are 3 jobs posted", response.json()["answer"])
        self.assertEqual(response.json()["role"], "admin")

    def test_admin_available_job_count_excludes_closed_listings(self):
        self.create_job("Active Python Developer")
        self.create_job("Closed Java Developer", job_status="Closed")
        self.login_as(self.admin)

        response = self.ask("How many jobs are currently available?")

        self.assertEqual(response.status_code, 200)
        self.assertIn("There are 1 active jobs", response.json()["answer"])

    def test_admin_gets_live_application_count(self):
        job = self.create_job()
        JobApplication.objects.create(customer=self.user, job=job)
        self.login_as(self.admin)

        response = self.ask("How many applications have been submitted?")

        self.assertEqual(response.status_code, 200)
        self.assertIn("1 job applications submitted", response.json()["answer"])

    def test_admin_gets_latest_posted_job_names(self):
        self.create_job("Older Listing")
        self.create_job("Newest Listing")
        self.login_as(self.admin)

        response = self.ask("Show the latest posted jobs.")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Newest Listing", response.json()["answer"])
        self.assertIn("Older Listing", response.json()["answer"])

    def test_job_seeker_can_search_by_skill(self):
        self.create_job("Python Developer")
        self.create_job(
            "Java Developer",
            required_skills="Java",
            job_description="Build Java services.",
        )
        self.login_as(self.user)

        response = self.ask("Show me Python developer jobs.")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Python Developer", response.json()["answer"])
        self.assertNotIn("Java Developer", response.json()["answer"])

    def test_job_seeker_free_form_listing_question_uses_job_context(self):
        self.create_job("Python Developer")
        self.login_as(self.user)

        response = self.ask("What salary does Python offer?")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Python Developer", response.json()["answer"])
        self.assertIn("Competitive", response.json()["answer"])

    def test_fresher_search_matches_entry_level_listings(self):
        self.create_job("Entry-level Python Developer")
        self.create_job(
            "Senior Engineer",
            experience_required="5+ years",
        )
        self.login_as(self.user)

        response = self.ask("Find jobs suitable for freshers.")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Entry-level Python Developer", response.json()["answer"])
        self.assertNotIn("Senior Engineer", response.json()["answer"])

    def test_job_seeker_recommendations_use_question_and_history(self):
        self.create_job("Python Developer")
        self.create_job(
            "Java Developer",
            required_skills="Java",
            job_description="Build Java services.",
        )
        self.login_as(self.user)
        conversation = self.ask("I have experience with Python.")
        conversation_id = conversation.json()["conversation_id"]

        response = self.ask(
            "Recommend jobs based on my interests.",
            conversation_id,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Python Developer", response.json()["answer"])
        self.assertNotIn("Java Developer", response.json()["answer"])

    def test_application_history_contains_only_logged_in_users_jobs(self):
        own_job = self.create_job("My Python Role")
        other_job = self.create_job("Private Java Role", required_skills="Java")
        JobApplication.objects.create(customer=self.user, job=own_job)
        JobApplication.objects.create(customer=self.other_user, job=other_job)
        self.login_as(self.user)

        response = self.ask("Show my application history.")

        self.assertEqual(response.status_code, 200)
        self.assertIn("My Python Role", response.json()["answer"])
        self.assertNotIn("Private Java Role", response.json()["answer"])

    def test_application_status_explains_status_is_not_stored(self):
        job = self.create_job("Python Role")
        JobApplication.objects.create(customer=self.user, job=job)
        self.login_as(self.user)

        response = self.ask("What is my application status?")

        self.assertEqual(response.status_code, 200)
        self.assertIn("don't store a separate status field", response.json()["answer"])
        self.assertIn("Python Role", response.json()["answer"])

    def test_job_seeker_cannot_read_admin_statistics(self):
        self.create_job()
        self.login_as(self.user)

        response = self.ask("How many jobs are currently available?")

        self.assertEqual(response.status_code, 200)
        self.assertIn("can't provide administrative statistics", response.json()["answer"])
        self.assertNotIn("There are 1 active jobs", response.json()["answer"])

    def test_conversation_history_is_scoped_to_its_owner(self):
        self.login_as(self.user)
        created = self.ask("Show me Python jobs.")
        conversation_id = created.json()["conversation_id"]
        self.login_as(self.other_user)

        response = self.client.get(
            reverse("chatbot_history"),
            {"conversation_id": conversation_id},
        )

        self.assertEqual(response.status_code, 404)

    def test_history_rejects_malformed_conversation_id(self):
        self.login_as(self.user)

        response = self.client.get(
            reverse("chatbot_history"),
            {"conversation_id": "not-a-number"},
        )

        self.assertEqual(response.status_code, 400)

    def test_user_cannot_post_to_another_users_conversation(self):
        self.login_as(self.user)
        created = self.ask("Show me Python jobs.")
        conversation_id = created.json()["conversation_id"]
        self.login_as(self.other_user)

        response = self.ask("Show my applications.", conversation_id)

        self.assertEqual(response.status_code, 404)

    def test_unauthenticated_requests_are_rejected(self):
        history = self.client.get(reverse("chatbot_history"))
        message = self.ask("Show jobs.")

        self.assertEqual(history.status_code, 401)
        self.assertEqual(message.status_code, 401)

    def test_unrelated_question_gets_graceful_fallback_and_is_saved(self):
        self.login_as(self.user)

        response = self.ask("What is the capital of France?")

        self.assertEqual(response.status_code, 200)
        self.assertIn("I can answer using JobGenie job listings", response.json()["answer"])
        self.assertEqual(Conversation.objects.count(), 1)
        self.assertEqual(ChatMessage.objects.count(), 2)

    def test_message_input_is_validated(self):
        self.login_as(self.user)

        empty = self.ask("  ")
        oversized = self.ask("x" * 2001)
        invalid_id = self.ask("Show jobs.", True)

        self.assertEqual(empty.status_code, 400)
        self.assertEqual(oversized.status_code, 400)
        self.assertEqual(invalid_id.status_code, 400)

    def test_clear_history_deletes_only_current_users_conversations(self):
        self.login_as(self.user)
        self.ask("Show Python jobs.")
        self.login_as(self.other_user)
        self.ask("Show Java jobs.")
        self.login_as(self.user)

        response = self.client.delete(reverse("chatbot_history"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            Conversation.objects.filter(customer=self.user).count(),
            0,
        )
        self.assertEqual(
            Conversation.objects.filter(customer=self.other_user).count(),
            1,
        )
