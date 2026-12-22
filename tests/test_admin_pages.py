
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests
from streamlit.testing.v1 import AppTest


# -------------------------------------------------
# PROJECT PATH CONFIGURATION
# -------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parents[1]
DJANGO_STREAMLIT_DIR = (
    PROJECT_DIR / "jobgenie" / "jobgenie"
)

sys.path.insert(0, str(DJANGO_STREAMLIT_DIR))


# Project root: jobtracker/jobgenie
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Correct admin dashboard location
ADMIN_PAGE = (
    PROJECT_ROOT
    / "jobgenie"
    / "pages"
    / "admin_home.py"
)

print("Admin page path:", ADMIN_PAGE)
print("File exists:", ADMIN_PAGE.is_file())



# -------------------------------------------------
# MOCK API RESPONSE
# -------------------------------------------------

class FakeResponse:

    def __init__(self, data=None, status_error=None):
        self.data = data or {}
        self.status_error = status_error

    def raise_for_status(self):
        if self.status_error:
            raise self.status_error

    def json(self):
        return self.data


# -------------------------------------------------
# SAMPLE TEST DATA
# -------------------------------------------------

DASHBOARD_DATA = {
    "total_jobs": 8,
    "active_jobs": 5,
    "closed_jobs": 3,
    "total_candidates": 8,
    "recent_applications": [
        {
            "applicant_name": "Prem Kumar",
            "applicant_email": "prem@example.com",
            "applicant_mobile": "9876543210",
            "job": {
                "job_title": "Python Developer",
                "company_name": "Prem Company"
            },
            "applied_at": "2026-12-20"
        }
    ]
}

JOB_DATA = {
    "jobList": [
        {
            "id": 1,
            "job_title": "Python Developer",
            "company_name": "Prem Company",
            "role": "Backend Developer",
            "required_skills": "Python, Django",
            "job_location": "Bangalore",
            "employment_type": "Full-Time",
            "experience": "0-2 years"
        }
    ]
}


# -------------------------------------------------
# FIXTURES
# -------------------------------------------------

@pytest.fixture
def mock_dependencies(monkeypatch):

    import api_client
    import chatbot_component
    import job_listing_component
    import streamlit_helpers
    import streamlit as st

    api_mock = Mock()

    def fake_api_request(method, endpoint, **kwargs):

        if endpoint == "/api/admin-dashboard/":
            return FakeResponse(DASHBOARD_DATA)

        if endpoint == "/api/admin/jobs/":
            return FakeResponse(JOB_DATA)

        if endpoint == "/api/auth/logout/":
            return FakeResponse({"message": "Logged out"})

        raise AssertionError(f"Unexpected API endpoint: {endpoint}")

    api_mock.side_effect = fake_api_request

    monkeypatch.setattr(api_client, "api_request", api_mock)

    clear_auth_mock = Mock()
    monkeypatch.setattr(
        api_client,
        "clear_auth_state",
        clear_auth_mock
    )

    # Mock components to isolate dashboard testing.

    job_notifications_mock = Mock()
    monkeypatch.setattr(
        job_listing_component,
        "render_job_notifications",
        job_notifications_mock
    )

    chatbot_mock = Mock()
    monkeypatch.setattr(
        chatbot_component,
        "render_chatbot_launcher",
        chatbot_mock
    )

    table_mock = Mock()
    monkeypatch.setattr(
        streamlit_helpers,
        "render_table",
        table_mock
    )

    switch_page_mock = Mock()
    monkeypatch.setattr(
        st,
        "switch_page",
        switch_page_mock
    )

    return {
        "api": api_mock,
        "clear_auth": clear_auth_mock,
        "notifications": job_notifications_mock,
        "chatbot": chatbot_mock,
        "table": table_mock,
        "switch_page": switch_page_mock
    }


# -------------------------------------------------
# APP TEST FIXTURE
# -------------------------------------------------



@pytest.fixture
def admin_app(mock_dependencies):

    # Step 1: Verify admin page exists
    assert ADMIN_PAGE.is_file(), (
        f"Admin page not found: {ADMIN_PAGE}"
    )

    # Step 2: Create Streamlit AppTest
    app = AppTest.from_file(
        str(ADMIN_PAGE),
        default_timeout=10
    )

    # Step 3: Set admin authentication
    app.session_state["username"] = "admin"
    app.session_state["is_admin"] = True

    # Step 4: Execute Streamlit application
    app.run()

    # Step 5: Check application exceptions
    assert not app.exception, (
        f"Admin dashboard error: {app.exception}"
    )

    return app



def get_dashboard_content(app):

    content = []

    element_types = [
        "title",
        "header",
        "subheader",
        "markdown",
        "caption",
        "text",
        "metric"
    ]

    for element_type in element_types:

        elements = getattr(app, element_type, [])

        for element in elements:

            value = getattr(element, "value", None)

            if value is not None:
                content.append(str(value))

            label = getattr(element, "label", None)

            if label is not None:
                content.append(str(label))

    return " ".join(content)

# -------------------------------------------------
# ADMIN DASHBOARD TEST CASES
# -------------------------------------------------

class TestAdminDashboard:

    # ADM01: Dashboard loads successfully

    def test_admin_dashboard_loads(self, admin_app):

        assert not admin_app.exception

    # ADM02: Verify dashboard title

    def test_dashboard_title(self, admin_app):

        content = " ".join(
            element.value
            for element in admin_app.markdown
        )

        assert "Hiring dashboard" in content

    # ADM03: Verify welcome message

    def test_welcome_message(self, admin_app):

        content = " ".join(
            element.value
            for element in admin_app.markdown
        )

        assert "Welcome" in content
        assert "admin" in content

    # ADM04: Verify total jobs

    def test_total_jobs(self, admin_app):

        content = " ".join(
            element.value
            for element in admin_app.markdown
        )

        assert "8" in content
        assert "Total Jobs" in content

    # ADM05: Verify active jobs

    def test_active_jobs(self, admin_app):

        content = " ".join(
            element.value
            for element in admin_app.markdown
        )

        assert "Active Jobs" in content
        assert "5" in content

    # ADM06: Verify closed jobs

    def test_closed_jobs(self, admin_app):

        content = " ".join(
            element.value
            for element in admin_app.markdown
        )

        assert "Closed Jobs" in content
        assert "3" in content

    # ADM07: Verify total candidates

    def test_total_candidates(self, admin_app):

        content = " ".join(
            element.value
            for element in admin_app.markdown
        )

        assert "Candidates" in content

    # ADM08: Verify dashboard API requests

    def test_dashboard_api_calls(self, admin_app, mock_dependencies):

        api_mock = mock_dependencies["api"]

        endpoints = [
            call.args[1]
            for call in api_mock.call_args_list
        ]

        assert "/api/admin-dashboard/" in endpoints
        assert "/api/admin/jobs/" in endpoints

    # ADM09: Verify job notification component

    def test_job_notifications(self, admin_app, mock_dependencies):

        notification_mock = mock_dependencies["notifications"]

        notification_mock.assert_called_once_with(
            JOB_DATA["jobList"],
            role="admin"
        )

    # ADM10: Verify recent applications

    def test_recent_applications(self, admin_app, mock_dependencies):

        table_mock = mock_dependencies["table"]

        table_mock.assert_called_once()

        args = table_mock.call_args.args

        assert "Candidate" in args[0]
        assert "Contact" in args[0]
        assert "Applied for" in args[0]

        assert "Prem Kumar" in str(args[1])

    # ADM11: Verify chatbot component

    def test_chatbot_component(self, admin_app, mock_dependencies):

        mock_dependencies["chatbot"].assert_called_once()

    # ADM12: Verify logout button exists

    def test_logout_button_exists(self, admin_app):

        buttons = [
            button.label
            for button in admin_app.button
        ]

        assert "Logout" in buttons

    # ADM13: Verify logout functionality

    def test_logout(self, admin_app, mock_dependencies):

        logout_button = next(
            button
            for button in admin_app.button
            if button.label == "Logout"
        )

        logout_button.click().run()

        api_mock = mock_dependencies["api"]

        assert any(
            call.args[1] == "/api/auth/logout/"
            for call in api_mock.call_args_list
        )

        mock_dependencies["clear_auth"].assert_called_once()

        mock_dependencies["switch_page"].assert_called_once_with(
            "landingpage.py"
        )

    # ADM14: Verify unauthorized access

    def test_unauthorized_access(self, mock_dependencies):

        app = AppTest.from_file(str(ADMIN_PAGE))

        app.session_state["username"] = ""
        app.session_state["is_admin"] = False

        app.run()

        assert len(app.warning) == 1

        assert "administrator" in app.warning[0].value.lower()

        assert not mock_dependencies["api"].called

    # ADM15: Job seeker cannot access admin dashboard

    def test_job_seeker_access_denied(self, mock_dependencies):

        app = AppTest.from_file(str(ADMIN_PAGE))

        app.session_state["username"] = "prem"
        app.session_state["is_admin"] = False

        app.run()

        assert len(app.warning) == 1
        assert not mock_dependencies["api"].called

    # ADM16: Verify backend connection failure

    def test_dashboard_api_failure(self, monkeypatch):

        import api_client

        def failing_api_request(method, endpoint, **kwargs):

            raise requests.ConnectionError(
                "Django backend unavailable"
            )

        monkeypatch.setattr(
            api_client,
            "api_request",
            failing_api_request
        )

        app = AppTest.from_file(str(ADMIN_PAGE))

        app.session_state["username"] = "admin"
        app.session_state["is_admin"] = True

        app.run()

        assert len(app.error) == 1

        assert "Error fetching dashboard data" in app.error[0].value

    # ADM17: Verify empty recent applications

    def test_empty_recent_applications(
        self,
        monkeypatch,
        mock_dependencies
    ):

        import api_client

        def empty_api_request(method, endpoint, **kwargs):

            if endpoint == "/api/admin-dashboard/":
                return FakeResponse({
                    "total_jobs": 0,
                    "active_jobs": 0,
                    "closed_jobs": 0,
                    "total_candidates": 0,
                    "recent_applications": []
                })

            if endpoint == "/api/admin/jobs/":
                return FakeResponse({"jobList": []})

            raise AssertionError(endpoint)

        monkeypatch.setattr(
            api_client,
            "api_request",
            empty_api_request
        )

        app = AppTest.from_file(str(ADMIN_PAGE))

        app.session_state["username"] = "admin"
        app.session_state["is_admin"] = True

        app.run()

        assert any(
            "No applications received yet" in info.value
            for info in app.info
        )

    # ADM18: Verify logout API failure

    def test_logout_failure(self, admin_app, mock_dependencies):

        def failing_logout(method, endpoint, **kwargs):

            if endpoint == "/api/auth/logout/":
                raise requests.ConnectionError("Logout failed")

            if endpoint == "/api/admin-dashboard/":
                return FakeResponse(DASHBOARD_DATA)

            if endpoint == "/api/admin/jobs/":
                return FakeResponse(JOB_DATA)

        mock_dependencies["api"].side_effect = failing_logout

        logout_button = next(
            button
            for button in admin_app.button
            if button.label == "Logout"
        )

        logout_button.click().run()

        assert any(
            "Unable to sign out" in error.value
            for error in admin_app.error
        )

        mock_dependencies["clear_auth"].assert_not_called()
