import pytest
import requests
import streamlit as st

from pathlib import Path
from types import SimpleNamespace
from streamlit.testing.v1 import AppTest


# --------------------------------------------------
# FIND VIEW_JOB.PY
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

matching_files = [
    path
    for path in PROJECT_ROOT.rglob("view_job.py")
    if "tests" not in path.parts
    and "__pycache__" not in path.parts
    and ".venv" not in path.parts
    and "venv" not in path.parts
]

if not matching_files:
    raise FileNotFoundError("view_job.py was not found in the project.")

if len(matching_files) > 1:
    raise RuntimeError(
        f"Multiple view_job.py files found: {matching_files}"
    )

APP_FILE = matching_files[0]


# --------------------------------------------------
# SAMPLE JOB DATA
# --------------------------------------------------

SAMPLE_JOB = {
    "id": 101,
    "job_title": "Python Developer",
    "company_name": "ABC Technologies",
    "company_logo": "",
    "job_status": "Active",
    "employment_type": "Full-Time",
    "job_role": "Backend Developer",
    "job_location": "Bangalore",
    "salary_package": "6 LPA",
    "experience_required": "Fresher",
    "required_skills": "Python, Django, REST API, SQL",
    "number_of_openings": 4,
    "application_deadline": "2027-01-30",
    "posted_date": "2026-12-15",
    "apply_link": "https://example.com/apply",
    "job_description": "Develop backend applications using Python.",
}


# --------------------------------------------------
# MOCK API RESPONSE
# --------------------------------------------------

class MockResponse:

    def __init__(self, data=None, status_code=200, text=""):
        self.data = data if data is not None else {}
        self.status_code = status_code
        self.text = text

    def json(self):
        return self.data

    def raise_for_status(self):
        if self.status_code >= 400:
            error = requests.HTTPError(
                f"HTTP Error: {self.status_code}"
            )
            error.response = self
            raise error


# --------------------------------------------------
# FIXTURE
# --------------------------------------------------

@pytest.fixture
def setup_app(monkeypatch):

    state = SimpleNamespace(
        api_calls=[],
        switch_calls=[],
        clear_calls=[],
        api_handler=None,
        username="prem",
        is_admin=False,
        job_id=101,
        job_response={
            "job": SAMPLE_JOB,
            "is_applied": False,
            "is_saved": False,
        },
    )

    def mock_api_request(method, endpoint, **kwargs):

        call = {
            "method": method,
            "endpoint": endpoint,
            "kwargs": kwargs,
        }

        state.api_calls.append(call)

        if state.api_handler:
            return state.api_handler(method, endpoint, **kwargs)

        return MockResponse(state.job_response)

    def mock_switch_page(page):
        state.switch_calls.append(page)

    def mock_clear_auth_state():
        state.clear_calls.append(True)

    monkeypatch.setattr(
        "api_client.api_request",
        mock_api_request
    )

    monkeypatch.setattr(
        "api_client.clear_auth_state",
        mock_clear_auth_state
    )

    monkeypatch.setattr(
        st,
        "switch_page",
        mock_switch_page
    )

    def run_app():

        app = AppTest.from_file(str(APP_FILE))

        app.session_state["username"] = state.username
        app.session_state["is_admin"] = state.is_admin
        app.session_state["selected_job_id"] = state.job_id

        app.run()

        return app

    state.run_app = run_app

    return state


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def get_page_text(app):

    text_values = []

    for collection_name in [
        "markdown",
        "title",
        "subheader",
        "header",
        "caption",
        "text",
        "success",
        "error",
        "warning",
        "info",
    ]:

        collection = getattr(app, collection_name, [])

        for element in collection:
            text_values.append(str(element.value))

    return " ".join(text_values)


def click_button(app, label):

    matching_buttons = [
        button
        for button in app.button
        if button.label == label
    ]

    assert matching_buttons, f"Button not found: {label}"

    matching_buttons[0].click()

    app.run()

    return app

# ==================================================
# PAGE LOADING AND SESSION TESTS
# ==================================================

def test_view_job_page_loads(setup_app):

    app = setup_app.run_app()

    assert "Job Details" in get_page_text(app)


def test_user_login_required(setup_app):

    setup_app.username = ""

    app = setup_app.run_app()

    assert any(
        "Please log in to view job details."
        in str(element.value)
        for element in app.warning
    )

    assert setup_app.api_calls == []


def test_job_id_required(setup_app):

    setup_app.job_id = None

    app = setup_app.run_app()

    assert any(
        "No job selected." in str(element.value)
        for element in app.error
    )

    assert setup_app.api_calls == []


# ==================================================
# API TESTS
# ==================================================

def test_job_details_api_called(setup_app):

    setup_app.run_app()

    assert setup_app.api_calls[0]["method"] == "GET"

    assert setup_app.api_calls[0]["endpoint"] == (
        "/api/jobs/101/"
    )


def test_job_details_displayed(setup_app):

    app = setup_app.run_app()

    page_text = get_page_text(app)

    assert "Python Developer" in page_text
    assert "ABC Technologies" in page_text
    assert "Active" in page_text
    assert "Full-Time" in page_text
    assert "Backend Developer" in page_text
    assert "Bangalore" in page_text
    assert "6 LPA" in page_text
    assert "Fresher" in page_text
    assert "Python, Django, REST API, SQL" in page_text
    assert "4 opening(s)" in page_text
    assert "2026" in page_text


def test_job_description_displayed(setup_app):

    app = setup_app.run_app()

    page_text = get_page_text(app)

    assert "Develop backend applications using Python." in page_text


def test_missing_company_logo_displays_fallback(setup_app):

    app = setup_app.run_app()

    assert "🏢" in get_page_text(app)


def test_job_details_api_failure(setup_app):

    def failing_api(method, endpoint, **kwargs):
        raise requests.ConnectionError("Server unavailable")

    setup_app.api_handler = failing_api

    app = setup_app.run_app()

    page_text = get_page_text(app)

    assert "Unable to fetch job details." in page_text
    assert "Check whether Django is running" in page_text


def test_job_response_without_job_key(setup_app):

    setup_app.job_response = SAMPLE_JOB.copy()

    app = setup_app.run_app()

    assert "Python Developer" in get_page_text(app)


# ==================================================
# JOB SEEKER NAVIGATION TESTS
# ==================================================

def test_job_seeker_navigation_buttons(setup_app):

    app = setup_app.run_app()

    button_labels = [
        button.label for button in app.button
    ]

    assert "⬅ BACK TO JOBS" in button_labels
    assert "⭐ SAVED JOBS" in button_labels
    assert "📋 MY APPLICATIONS" in button_labels
    assert "🚪 LOG OUT" in button_labels


def test_back_to_jobs_navigation(setup_app):

    app = setup_app.run_app()

    click_button(app, "⬅ BACK TO JOBS")

    assert setup_app.switch_calls == [
        "pages/job_seeker_home.py"
    ]


def test_saved_jobs_navigation(setup_app):

    app = setup_app.run_app()

    click_button(app, "⭐ SAVED JOBS")

    assert setup_app.switch_calls == [
        "pages/saved_jobs.py"
    ]


def test_my_applications_navigation(setup_app):

    app = setup_app.run_app()

    click_button(app, "📋 MY APPLICATIONS")

    assert setup_app.switch_calls == [
        "pages/application_history.py"
    ]


# ==================================================
# ADMIN NAVIGATION TESTS
# ==================================================

def test_admin_navigation_buttons(setup_app):

    setup_app.is_admin = True

    app = setup_app.run_app()

    button_labels = [
        button.label for button in app.button
    ]

    assert "⬅ ADMIN DASHBOARD" in button_labels
    assert "📋 ALL JOBS" in button_labels
    assert "👥 VIEW APPLICANTS" in button_labels
    assert "✏️ UPDATE JOB" in button_labels


def test_admin_dashboard_navigation(setup_app):

    setup_app.is_admin = True

    app = setup_app.run_app()

    click_button(app, "⬅ ADMIN DASHBOARD")

    assert setup_app.switch_calls == [
        "pages/admin_home.py"
    ]


def test_all_jobs_navigation(setup_app):

    setup_app.is_admin = True

    app = setup_app.run_app()

    click_button(app, "📋 ALL JOBS")

    assert setup_app.switch_calls == [
        "pages/show_jobs.py"
    ]


def test_update_job_navigation(setup_app):

    setup_app.is_admin = True

    app = setup_app.run_app()

    click_button(app, "✏️ UPDATE JOB")

    assert setup_app.switch_calls == [
        "pages/update_job.py"
    ]


def test_admin_view_applicants_navigation(setup_app):

    setup_app.is_admin = True

    app = setup_app.run_app()

    click_button(app, "👥 VIEW APPLICANTS")

    assert setup_app.switch_calls == [
        "pages/admin_candidate.py"
    ]


# ==================================================
# APPLY JOB TESTS
# ==================================================

def test_apply_button_displayed(setup_app):

    app = setup_app.run_app()

    button_labels = [
        button.label for button in app.button
    ]

    assert "Apply for This Job" in button_labels


def test_apply_job_navigation(setup_app):

    app = setup_app.run_app()

    click_button(app, "Apply for This Job")

    assert setup_app.switch_calls == [
        "pages/apply_job.py"
    ]


def test_already_applied_status(setup_app):

    setup_app.job_response["is_applied"] = True

    app = setup_app.run_app()

    assert any(
        "Already Applied" in str(element.value)
        for element in app.success
    )

    button_labels = [
        button.label for button in app.button
    ]

    assert "Apply for This Job" not in button_labels


# ==================================================
# SAVE JOB TESTS
# ==================================================

def test_save_job_button_displayed(setup_app):

    app = setup_app.run_app()

    button_labels = [
        button.label for button in app.button
    ]

    assert "⭐ Save / Bookmark Job" in button_labels


def test_successful_save_job(setup_app):

    app = setup_app.run_app()

    click_button(app, "⭐ Save / Bookmark Job")

    save_calls = [
        call for call in setup_app.api_calls
        if call["method"] == "POST"
    ]

    assert save_calls

    assert save_calls[0]["endpoint"] == (
        "/api/jobs/101/save/"
    )


def test_already_saved_job_status(setup_app):

    setup_app.job_response["is_saved"] = True

    app = setup_app.run_app()

    assert any(
        "Bookmarked in Saved Jobs" in str(element.value)
        for element in app.success
    )

    button_labels = [
        button.label for button in app.button
    ]

    assert "⭐ Save / Bookmark Job" not in button_labels


def test_save_job_failure(setup_app):

    def failing_api(method, endpoint, **kwargs):

        if method == "POST":
            raise requests.ConnectionError("Save failed")

        return MockResponse(setup_app.job_response)

    setup_app.api_handler = failing_api

    app = setup_app.run_app()

    click_button(app, "⭐ Save / Bookmark Job")

    assert any(
        "Unable to save this job." in str(element.value)
        for element in app.error
    )


# ==================================================
# LOGOUT TESTS
# ==================================================

def test_successful_logout(setup_app):

    app = setup_app.run_app()

    click_button(app, "🚪 LOG OUT")

    logout_calls = [
        call for call in setup_app.api_calls
        if call["method"] == "POST"
    ]

    assert logout_calls

    assert logout_calls[0]["endpoint"] == (
        "/api/auth/logout/"
    )

    assert setup_app.clear_calls == [True]

    assert setup_app.switch_calls == [
        "landingpage.py"
    ]


def test_logout_failure(setup_app):

    def failing_api(method, endpoint, **kwargs):

        if endpoint == "/api/auth/logout/":
            raise requests.ConnectionError("Logout failed")

        return MockResponse(setup_app.job_response)

    setup_app.api_handler = failing_api

    app = setup_app.run_app()

    click_button(app, "🚪 LOG OUT")

    assert any(
        "Unable to sign out" in str(element.value)
        for element in app.error
    )

    assert setup_app.clear_calls == []