
from pathlib import Path
import sys

import pytest
import requests
import streamlit as st

from types import SimpleNamespace
from streamlit.testing.v1 import AppTest


# --------------------------------------------------
# PROJECT PATH
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

matching_files = list(PROJECT_ROOT.rglob("saved_jobs.py"))

if not matching_files:
    raise FileNotFoundError("saved_jobs.py not found")

APP_FILE = matching_files[0]

import api_client


# --------------------------------------------------
# MOCK API RESPONSE
# --------------------------------------------------

class FakeResponse:

    def __init__(self, status_code=200, data=None, text=""):
        self.status_code = status_code
        self.data = data if data is not None else {}
        self.text = text

    def json(self):
        return self.data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(self.text)


# --------------------------------------------------
# SAMPLE SAVED JOB DATA
# --------------------------------------------------

SAVED_JOBS = [
    {
        "id": 501,
        "job": {
            "id": 101,
            "job_title": "Python Developer",
            "company_name": "ABC Technologies",
            "company_logo": "",
            "job_role": "Backend Developer",
            "job_location": "Bangalore",
            "employment_type": "Full Time",
            "salary_package": "6 LPA",
            "job_status": "Active",
            "apply_link": "https://example.com/apply"
        }
    }
]


# --------------------------------------------------
# FIXTURE
# --------------------------------------------------

@pytest.fixture
def setup_app(monkeypatch):

    api_calls = []
    switch_calls = []
    clear_auth_calls = []
    rerun_calls = []

    # Mock Django API
    def fake_api_request(method, endpoint, **kwargs):

        api_calls.append({
            "method": method,
            "endpoint": endpoint,
            "kwargs": kwargs
        })

        if method == "GET" and endpoint == "/api/saved-jobs/":
            return FakeResponse(200, SAVED_JOBS)

        if method == "POST" and endpoint == "/api/auth/logout/":
            return FakeResponse(200, {"message": "Logged out"})

        if method == "POST" and endpoint == "/api/saved-jobs/501/remove/":
            return FakeResponse(200, {"message": "Job removed"})

        return FakeResponse(404, text="Not found")

    # Patch API and authentication functions
    monkeypatch.setattr(
        api_client,
        "api_request",
        fake_api_request
    )

    monkeypatch.setattr(
        api_client,
        "clear_auth_state",
        lambda: clear_auth_calls.append(True)
    )

    # Mock navigation
    monkeypatch.setattr(
        st,
        "switch_page",
        lambda page: switch_calls.append(page)
    )

    # Prevent actual rerun during remove test
    monkeypatch.setattr(
        st,
        "rerun",
        lambda: rerun_calls.append(True)
    )

    def run_app(username="Prem"):

        app = AppTest.from_file(str(APP_FILE))

        if username:
            app.session_state["username"] = username

        app.run()

        return app

    return SimpleNamespace(
        run_app=run_app,
        api_calls=api_calls,
        switch_calls=switch_calls,
        clear_auth_calls=clear_auth_calls,
        rerun_calls=rerun_calls
    )


# --------------------------------------------------
# TEST 1: PAGE LOADS SUCCESSFULLY
# --------------------------------------------------

def test_saved_jobs_page_loads(setup_app):

    app = setup_app.run_app()

    assert not app.exception

    assert any(
        "Saved Jobs" in element.value
        for element in app.title
    )


# --------------------------------------------------
# TEST 2: USER LOGIN VALIDATION
# --------------------------------------------------

def test_user_login_required():

    app = AppTest.from_file(str(APP_FILE))

    app.run()

    assert any(
        "Please log in to view your saved jobs."
        in warning.value
        for warning in app.warning
    )


# --------------------------------------------------
# TEST 3: SAVED JOB API CALLED
# --------------------------------------------------

def test_saved_jobs_api_called(setup_app):

    setup_app.run_app()

    assert any(
        call["method"] == "GET"
        and call["endpoint"] == "/api/saved-jobs/"
        for call in setup_app.api_calls
    )


# --------------------------------------------------
# TEST 4: SAVED JOB DETAILS DISPLAYED
# --------------------------------------------------


def test_saved_job_details_displayed(setup_app):

    app = setup_app.run_app()

    # Collect Markdown elements
    markdown_text = " ".join(
        str(element.value)
        for element in app.markdown
    )

    # Collect Caption elements separately
    caption_text = " ".join(
        str(element.value)
        for element in app.caption
    )

    # Combine both text collections
    page_text = markdown_text + " " + caption_text

    # Verify job title and company
    assert "Python Developer" in page_text
    assert "ABC Technologies" in page_text

    # Verify role and location
    assert "Backend Developer" in page_text
    assert "Bangalore" in caption_text

    # Verify employment details
    assert "Full Time" in page_text
    assert "6 LPA" in page_text



# --------------------------------------------------
# TEST 5: SAVED JOB COUNT DISPLAYED
# --------------------------------------------------

def test_saved_job_count_displayed(setup_app):

    app = setup_app.run_app()

    assert any(
        "Bookmarked Job Notifications (1)" in element.value
        for element in app.subheader
    )


# --------------------------------------------------
# TEST 6: EMPTY SAVED JOB LIST
# --------------------------------------------------

def test_no_saved_jobs_message(setup_app, monkeypatch):

    monkeypatch.setattr(
        api_client,
        "api_request",
        lambda method, endpoint, **kwargs:
            FakeResponse(200, [])
    )

    app = setup_app.run_app()

    assert any(
        "You have not bookmarked any jobs yet."
        in element.value
        for element in app.info
    )


# --------------------------------------------------
# TEST 7: DICTIONARY API RESPONSE
# --------------------------------------------------

def test_saved_jobs_dictionary_response(setup_app, monkeypatch):

    monkeypatch.setattr(
        api_client,
        "api_request",
        lambda method, endpoint, **kwargs:
            FakeResponse(200, {"saved_entries": SAVED_JOBS})
    )

    app = setup_app.run_app()

    assert not app.exception

    assert any(
        "Python Developer" in element.value
        for element in app.markdown
    )


# --------------------------------------------------
# TEST 8: VIEW JOB DETAILS
# --------------------------------------------------

def test_view_job_details_navigation(setup_app):

    app = setup_app.run_app()

    view_button = next(
        button for button in app.button
        if button.label == "View Details"
    )

    view_button.click()

    app.run()

    assert "pages/view_job.py" in setup_app.switch_calls


# --------------------------------------------------
# TEST 9: REMOVE SAVED JOB
# --------------------------------------------------

def test_remove_saved_job(setup_app):

    app = setup_app.run_app()

    remove_button = next(
        button for button in app.button
        if button.label == "🗑 Remove"
    )

    remove_button.click()

    app.run()

    assert any(
        call["method"] == "POST"
        and call["endpoint"] == "/api/saved-jobs/501/remove/"
        for call in setup_app.api_calls
    )

    assert len(setup_app.rerun_calls) == 1


# --------------------------------------------------
# TEST 10: REMOVE JOB API FAILURE
# --------------------------------------------------

def test_remove_saved_job_failure(setup_app, monkeypatch):

    def failed_api_request(method, endpoint, **kwargs):

        if method == "GET":
            return FakeResponse(200, SAVED_JOBS)

        if method == "POST":
            raise requests.exceptions.ConnectionError(
                "Unable to connect"
            )

    monkeypatch.setattr(
        api_client,
        "api_request",
        failed_api_request
    )

    app = setup_app.run_app()

    remove_button = next(
        button for button in app.button
        if button.label == "🗑 Remove"
    )

    remove_button.click()

    app.run()

    assert any(
        "Unable to remove this saved job."
        in error.value
        for error in app.error
    )


# --------------------------------------------------
# TEST 11: DJANGO API CONNECTION FAILURE
# --------------------------------------------------

def test_django_connection_failure(monkeypatch):

    def failed_api_request(method, endpoint, **kwargs):

        raise requests.exceptions.ConnectionError(
            "Django server unavailable"
        )

    monkeypatch.setattr(
        api_client,
        "api_request",
        failed_api_request
    )

    app = AppTest.from_file(str(APP_FILE))

    app.session_state["username"] = "Prem"

    app.run()

    assert any(
        "Unable to load saved jobs."
        in error.value
        for error in app.error
    )


# --------------------------------------------------
# TEST 12: LOGOUT SUCCESS
# --------------------------------------------------

def test_logout_success(setup_app):

    app = setup_app.run_app()

    logout_button = next(
        button for button in app.button
        if button.label == "🚪 LOG OUT"
    )

    logout_button.click()

    app.run()

    assert any(
        call["method"] == "POST"
        and call["endpoint"] == "/api/auth/logout/"
        for call in setup_app.api_calls
    )

    assert len(setup_app.clear_auth_calls) == 1

    assert "landingpage.py" in setup_app.switch_calls


# --------------------------------------------------
# TEST 13: LOGOUT FAILURE
# --------------------------------------------------

def test_logout_failure(setup_app, monkeypatch):

    def failed_api_request(method, endpoint, **kwargs):

        if method == "GET":
            return FakeResponse(200, SAVED_JOBS)

        if method == "POST":
            raise requests.exceptions.ConnectionError(
                "Logout connection failed"
            )

    monkeypatch.setattr(
        api_client,
        "api_request",
        failed_api_request
    )

    app = setup_app.run_app()

    logout_button = next(
        button for button in app.button
        if button.label == "🚪 LOG OUT"
    )

    logout_button.click()

    app.run()

    assert any(
        "Unable to sign out:" in error.value
        for error in app.error
    )

    assert len(setup_app.clear_auth_calls) == 0
