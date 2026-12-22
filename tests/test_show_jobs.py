
import requests
import pytest
import streamlit as st
import api_client

from pathlib import Path
from types import SimpleNamespace
from streamlit.testing.v1 import AppTest


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Search the entire project for show_jobs.py
matching_files = [
    file_path
    for file_path in PROJECT_ROOT.rglob("show_jobs.py")
    if "tests" not in file_path.parts
    and "__pycache__" not in file_path.parts
    and ".venv" not in file_path.parts
    and "venv" not in file_path.parts
]

if not matching_files:
    raise FileNotFoundError(
        "Could not find show_jobs.py inside your project.\n"
        f"Project directory: {PROJECT_ROOT}\n"
        "Please check the actual filename and location."
    )

if len(matching_files) > 1:
    raise RuntimeError(
        "Multiple show_jobs.py files found:\n"
        + "\n".join(str(path) for path in matching_files)
    )

APP_FILE = matching_files[0]

print(f"\nApplication file found: {APP_FILE}")



# --------------------------------------------------
# SAMPLE JOB DATA
# --------------------------------------------------

SAMPLE_JOBS = [
    {
        "id": 101,
        "job_title": "Python Developer",
        "company_name": "ABC Technologies",
        "company_logo": "",
        "job_role": "Backend Developer",
        "required_skills": "Python, Django, REST API, SQL",
        "job_location": "Bangalore",
        "employment_type": "Full Time",
        "experience_required": "Fresher",
        "number_of_openings": 2,
        "salary_package": "6 LPA",
        "application_deadline": "2027-01-30",
        "job_status": "Active"
    },
    {
        "id": 102,
        "job_title": "Java Developer",
        "company_name": "XYZ Solutions",
        "company_logo": "",
        "job_role": "Java Backend Developer",
        "required_skills": "Java, Spring Boot, SQL",
        "job_location": "Hyderabad",
        "employment_type": "Full Time",
        "experience_required": "1-2 Years",
        "number_of_openings": 1,
        "salary_package": "8 LPA",
        "application_deadline": None,
        "job_status": "Inactive"
    }
]


# --------------------------------------------------
# FAKE API RESPONSE
# --------------------------------------------------

class FakeResponse:

    def __init__(self, data=None, status_code=200):
        self.data = data if data is not None else {}
        self.status_code = status_code
        self.text = str(self.data)

    def json(self):
        return self.data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(
                f"HTTP Error: {self.status_code}"
            )


# --------------------------------------------------
# HELPER FUNCTION
# --------------------------------------------------

def click_button(app, label):

    matching_buttons = [
        button for button in app.button
        if button.label == label
    ]

    assert matching_buttons, (
        f"Button '{label}' was not found"
    )

    matching_buttons[0].click()
    app.run()


def get_page_text(app):

    elements = (
        list(app.markdown)
        + list(app.caption)
        + list(app.success)
        + list(app.error)
        + list(app.warning)
        + list(app.info)
    )

    return " ".join(
        str(element.value)
        for element in elements
    )


# --------------------------------------------------
# FIXTURE
# --------------------------------------------------

@pytest.fixture
def setup_app(monkeypatch):

    state = SimpleNamespace(
        api_calls=[],
        switch_calls=[],
        clear_auth_calls=[],
        rerun_calls=[],
        api_handler=None
    )

    def fake_api_request(method, endpoint, **kwargs):

        state.api_calls.append({
            "method": method,
            "endpoint": endpoint,
            "kwargs": kwargs
        })

        if state.api_handler:
            return state.api_handler(
                method, endpoint, **kwargs
            )

        return FakeResponse(SAMPLE_JOBS)

    def fake_clear_auth_state():
        state.clear_auth_calls.append(True)

    def fake_switch_page(page):
        state.switch_calls.append(page)

    def fake_rerun():
        state.rerun_calls.append(True)

    # Mock API and Streamlit navigation
    monkeypatch.setattr(
        api_client,
        "api_request",
        fake_api_request
    )

    monkeypatch.setattr(
        api_client,
        "clear_auth_state",
        fake_clear_auth_state
    )

    monkeypatch.setattr(
        st,
        "switch_page",
        fake_switch_page
    )

    monkeypatch.setattr(
        st,
        "rerun",
        fake_rerun
    )

    def run_app(username="admin", is_admin=True):

        app = AppTest.from_file(
            str(APP_FILE),
            default_timeout=10
        )

        app.session_state["username"] = username
        app.session_state["is_admin"] = is_admin

        app.run()

        return app

    state.run_app = run_app

    return state


# --------------------------------------------------
# TEST 1: PAGE LOADS SUCCESSFULLY
# --------------------------------------------------

def test_show_jobs_page_loads(setup_app):

    app = setup_app.run_app()

    assert not app.exception

    assert any(
        "Manage Posted Job Notifications" in str(item.value)
        for item in app.title
    )


# --------------------------------------------------
# TEST 2: LOGIN REQUIRED
# --------------------------------------------------

def test_user_login_required(setup_app):

    app = setup_app.run_app(
        username="",
        is_admin=True
    )

    assert any(
        "Please log in to access the admin panel."
        in str(item.value)
        for item in app.warning
    )


# --------------------------------------------------
# TEST 3: ADMIN AUTHORIZATION REQUIRED
# --------------------------------------------------

def test_non_admin_user_denied(setup_app):

    app = setup_app.run_app(
        username="candidate",
        is_admin=False
    )

    assert any(
        "Please log in to access the admin panel."
        in str(item.value)
        for item in app.warning
    )


# --------------------------------------------------
# TEST 4: FETCH JOBS API CALLED
# --------------------------------------------------

def test_jobs_api_called(setup_app):

    setup_app.run_app()

    assert {
        "method": "GET",
        "endpoint": "/api/admin/jobs/"
    } == {
        "method": setup_app.api_calls[0]["method"],
        "endpoint": setup_app.api_calls[0]["endpoint"]
    }


# --------------------------------------------------
# TEST 5: JOB DETAILS DISPLAYED
# --------------------------------------------------

def test_job_details_displayed(setup_app):

    app = setup_app.run_app()

    page_text = get_page_text(app)

    assert "Python Developer" in page_text
    assert "ABC Technologies" in page_text
    assert "Backend Developer" in page_text
    assert "Bangalore" in page_text
    assert "Full Time" in page_text
    assert "Fresher" in page_text
    assert "6 LPA" in page_text
    assert "Python, Django, REST API" in page_text


# --------------------------------------------------
# TEST 6: JOB COUNT DISPLAYED
# --------------------------------------------------

def test_job_count_displayed(setup_app):

    app = setup_app.run_app()

    assert any(
        "All Posted Jobs (2)" in str(item.value)
        for item in app.subheader
    )


# --------------------------------------------------
# TEST 7: DICTIONARY RESPONSE WITH jobList
# --------------------------------------------------

def test_joblist_dictionary_response(setup_app):

    setup_app.api_handler = lambda method, endpoint, **kwargs: (
        FakeResponse({"jobList": SAMPLE_JOBS})
    )

    app = setup_app.run_app()

    assert not app.exception
    assert "Python Developer" in get_page_text(app)


# --------------------------------------------------
# TEST 8: DICTIONARY RESPONSE WITH jobs
# --------------------------------------------------

def test_jobs_dictionary_response(setup_app):

    setup_app.api_handler = lambda method, endpoint, **kwargs: (
        FakeResponse({"jobs": SAMPLE_JOBS})
    )

    app = setup_app.run_app()

    assert not app.exception
    assert "Java Developer" in get_page_text(app)


# --------------------------------------------------
# TEST 9: EMPTY JOB LIST
# --------------------------------------------------

def test_no_jobs_available(setup_app):

    setup_app.api_handler = lambda method, endpoint, **kwargs: (
        FakeResponse([])
    )

    app = setup_app.run_app()

    assert any(
        "No job notifications posted yet."
        in str(item.value)
        for item in app.info
    )


# --------------------------------------------------
# TEST 10: POST FIRST JOB NAVIGATION
# --------------------------------------------------

def test_post_first_job_navigation(setup_app):

    setup_app.api_handler = lambda method, endpoint, **kwargs: (
        FakeResponse([])
    )

    app = setup_app.run_app()

    click_button(app, "Post the First Job")

    assert "pages/add_job.py" in setup_app.switch_calls


# --------------------------------------------------
# TEST 11: UPDATE JOB NAVIGATION
# --------------------------------------------------

def test_update_job_navigation(setup_app):

    app = setup_app.run_app()

    click_button(app, "✏️ Update Job")

    assert (
        app.session_state["selected_job_id"] == 101
    )

    assert "pages/update_job.py" in setup_app.switch_calls


# --------------------------------------------------
# TEST 12: VIEW APPLICANTS NAVIGATION
# --------------------------------------------------

def test_view_applicants_navigation(setup_app):

    app = setup_app.run_app()

    click_button(app, "👥 View Applicants")

    assert (
        "pages/admin_candidate.py"
        in setup_app.switch_calls
    )

    assert app.query_params["job_id"] == "101"


# --------------------------------------------------
# TEST 13: MANAGE OPENINGS NAVIGATION
# --------------------------------------------------

def test_manage_openings_navigation(setup_app):

    app = setup_app.run_app()

    click_button(app, "🧩 Manage Openings")

    assert (
        app.session_state["selected_job_id"] == 101
    )

    assert (
        "pages/manage_job.py"
        in setup_app.switch_calls
    )


# --------------------------------------------------
# TEST 14: DELETE CONFIRMATION DISPLAYED
# --------------------------------------------------

def test_delete_confirmation_displayed(setup_app):

    app = setup_app.run_app()

    click_button(app, "🗑 Delete Job")

    assert (
        app.session_state["confirm_delete_job_id"] == 101
    )

    assert any(
        "Are you sure you want to delete Python Developer?"
        in str(item.value)
        for item in app.warning
    )


# --------------------------------------------------
# TEST 15: CANCEL DELETE
# --------------------------------------------------

def test_cancel_delete_job(setup_app):

    app = setup_app.run_app()

    click_button(app, "🗑 Delete Job")

    click_button(app, "Cancel")

    assert (
        "confirm_delete_job_id"
        not in app.session_state
    )

    assert not any(
        call["method"] == "DELETE"
        for call in setup_app.api_calls
    )


# --------------------------------------------------
# TEST 16: SUCCESSFUL JOB DELETION
# --------------------------------------------------

def test_successful_job_deletion(setup_app):

    def api_handler(method, endpoint, **kwargs):

        if method == "DELETE":
            return FakeResponse({}, status_code=200)

        return FakeResponse(SAMPLE_JOBS)

    setup_app.api_handler = api_handler

    app = setup_app.run_app()

    click_button(app, "🗑 Delete Job")

    click_button(app, "Yes, Delete")

    delete_calls = [
        call for call in setup_app.api_calls
        if call["method"] == "DELETE"
    ]

    assert len(delete_calls) == 1

    assert (
        delete_calls[0]["endpoint"]
        == "/api/admin/jobs/101/delete/"
    )

    assert (
        "confirm_delete_job_id"
        not in app.session_state
    )

    assert setup_app.rerun_calls


# --------------------------------------------------
# TEST 17: JOB DELETION FAILURE
# --------------------------------------------------

def test_job_deletion_failure(setup_app):

    def api_handler(method, endpoint, **kwargs):

        if method == "DELETE":
            raise requests.ConnectionError(
                "Unable to connect to Django"
            )

        return FakeResponse(SAMPLE_JOBS)

    setup_app.api_handler = api_handler

    app = setup_app.run_app()

    click_button(app, "🗑 Delete Job")

    click_button(app, "Yes, Delete")

    assert any(
        "Unable to delete this job."
        in str(item.value)
        for item in app.error
    )


# --------------------------------------------------
# TEST 18: DJANGO API FAILURE
# --------------------------------------------------

def test_django_connection_failure(setup_app):

    def api_handler(method, endpoint, **kwargs):

        raise requests.ConnectionError(
            "Django server is not running"
        )

    setup_app.api_handler = api_handler

    app = setup_app.run_app()

    assert any(
        "Unable to fetch posted job notifications."
        in str(item.value)
        for item in app.error
    )


# --------------------------------------------------
# TEST 19: SUCCESSFUL LOGOUT
# --------------------------------------------------

def test_logout_success(setup_app):

    app = setup_app.run_app()

    click_button(app, "🚪 LOG OUT")

    assert setup_app.clear_auth_calls

    assert (
        "landingpage.py"
        in setup_app.switch_calls
    )


# --------------------------------------------------
# TEST 20: LOGOUT FAILURE
# --------------------------------------------------

def test_logout_failure(setup_app):

    def api_handler(method, endpoint, **kwargs):

        if endpoint == "/api/auth/logout/":
            raise requests.ConnectionError(
                "Logout failed"
            )

        return FakeResponse(SAMPLE_JOBS)

    setup_app.api_handler = api_handler

    app = setup_app.run_app()

    click_button(app, "🚪 LOG OUT")

    assert any(
        "Unable to sign out:" in str(item.value)
        for item in app.error
    )

    assert not setup_app.clear_auth_calls
