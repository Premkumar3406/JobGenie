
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

matching_files = list(PROJECT_ROOT.rglob("apply_job.py"))

if not matching_files:
    raise FileNotFoundError("apply_job.py not found")

APP_FILE = matching_files[0]

import api_client


# --------------------------------------------------
# MOCK API RESPONSE
# --------------------------------------------------

class FakeResponse:

    def __init__(self, status_code=200, data=None, text=""):
        self.status_code = status_code
        self.data = data or {}
        self.text = text

    def json(self):
        return self.data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(self.text)


# --------------------------------------------------
# SAMPLE DATA
# --------------------------------------------------

JOB_DATA = {
    "job_title": "Python Developer",
    "company_name": "ABC Technologies",
    "job_location": "Bangalore"
}

PROFILE_DATA = {
    "username": "Prem Kumar",
    "email": "prem@gmail.com",
    "mobile": "9876543210",
    "address": "Bangalore"
}


# --------------------------------------------------
# FIXTURE
# --------------------------------------------------

@pytest.fixture
def setup_app(monkeypatch):

    api_calls = []
    switch_calls = []

    def fake_api_request(method, endpoint, **kwargs):

        api_calls.append({
            "method": method,
            "endpoint": endpoint,
            "kwargs": kwargs
        })

        if method == "GET" and endpoint.startswith("/api/jobs/"):
            return FakeResponse(200, JOB_DATA)

        if method == "GET" and endpoint == "/api/session/":
            return FakeResponse(200, PROFILE_DATA)

        if method == "POST":
            return FakeResponse(
                201,
                {
                    "message": "Application submitted",
                    "job": JOB_DATA
                }
            )

        return FakeResponse(404, text="Not found")

    monkeypatch.setattr(
        api_client,
        "api_request",
        fake_api_request
    )

    monkeypatch.setattr(
        st,
        "switch_page",
        lambda page: switch_calls.append(page)
    )

    def run_app():

        app = AppTest.from_file(str(APP_FILE))

        app.session_state["selected_job_id"] = 101
        app.session_state["username"] = "Prem"

        app.run()

        return app

    return SimpleNamespace(
        run_app=run_app,
        api_calls=api_calls,
        switch_calls=switch_calls
    )


# --------------------------------------------------
# TEST 1: PAGE LOAD
# --------------------------------------------------

def test_apply_job_page_loads(setup_app):

    app = setup_app.run_app()

    assert not app.exception

    assert any(
        "Apply for Python Developer" in element.value
        for element in app.markdown
    )


# --------------------------------------------------
# TEST 2: JOB API
# --------------------------------------------------

def test_job_details_api_called(setup_app):

    setup_app.run_app()

    assert any(
        call["endpoint"] == "/api/jobs/101/"
        and call["method"] == "GET"
        for call in setup_app.api_calls
    )


# --------------------------------------------------
# TEST 3: PROFILE API
# --------------------------------------------------

def test_profile_api_called(setup_app):

    setup_app.run_app()

    assert any(
        call["endpoint"] == "/api/session/"
        for call in setup_app.api_calls
    )


# --------------------------------------------------
# TEST 4: FORM FIELDS
# --------------------------------------------------

def test_application_form_displayed(setup_app):

    app = setup_app.run_app()

    assert len(app.text_input) == 3
    assert len(app.text_area) == 1
    assert len(app.get("file_uploader")) == 1
    assert len(app.get("form_submit_button")) == 1


# --------------------------------------------------
# TEST 5: PROFILE PREFILLED
# --------------------------------------------------

def test_profile_details_prefilled(setup_app):

    app = setup_app.run_app()

    assert app.text_input[0].value == "Prem Kumar"
    assert app.text_input[1].value == "prem@gmail.com"
    assert app.text_input[2].value == "9876543210"
    assert app.text_area[0].value == "Bangalore"


# --------------------------------------------------
# TEST 6: MISSING JOB ID
# --------------------------------------------------

def test_missing_job_id():

    app = AppTest.from_file(str(APP_FILE))

    app.session_state["username"] = "Prem"

    app.run()

    assert any(
        "Job ID not found" in error.value
        for error in app.error
    )


# --------------------------------------------------
# TEST 7: EMPTY FIELDS
# --------------------------------------------------

def test_empty_fields_validation(setup_app):

    app = setup_app.run_app()

    app.text_input[0].set_value("")
    app.text_input[1].set_value("")
    app.text_input[2].set_value("")
    app.text_area[0].set_value("")

    app.get("form_submit_button")[0].click()
    app.run()

    assert any(
        "Please complete all required fields and upload your resume."
        in error.value
        for error in app.error
    )


# --------------------------------------------------
# TEST 8: INVALID EMAIL
# --------------------------------------------------

def test_invalid_email_validation(setup_app):

    app = setup_app.run_app()

    app.text_input[1].set_value("invalidemail")

    app.get("form_submit_button")[0].click()
    app.run()

    assert any(
        "Please enter a valid email address."
        in error.value
        for error in app.error
    )


# --------------------------------------------------
# TEST 9: RESUME REQUIRED BEFORE SUBMISSION
# --------------------------------------------------

def test_submission_requires_uploaded_resume(setup_app):

    app = setup_app.run_app()

    app.text_input[0].set_value("Prem Kumar")
    app.text_input[1].set_value("prem@gmail.com")
    app.text_input[2].set_value("9876543210")
    app.text_area[0].set_value("Bangalore")

    app.get("form_submit_button")[0].click()
    app.run()

    post_calls = [
        call for call in setup_app.api_calls
        if call["method"] == "POST"
    ]

    assert post_calls == []
    assert any(
        "upload your resume" in error.value
        for error in app.error
    )


# --------------------------------------------------
# TEST 10: DJANGO CONNECTION FAILURE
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
    app.session_state["selected_job_id"] = 101

    app.run()

    assert any(
        "Unable to connect to Django" in error.value
        for error in app.error
    )
