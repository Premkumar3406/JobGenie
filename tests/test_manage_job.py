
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

# Automatically locate manage_job.py
matching_files = list(PROJECT_ROOT.rglob("manage_job.py"))

if not matching_files:
    raise FileNotFoundError(
        f"manage_job.py not found inside {PROJECT_ROOT}"
    )

if len(matching_files) > 1:
    raise RuntimeError(
        f"Multiple manage_job.py files found: {matching_files}"
    )

APP_FILE = matching_files[0]

import api_client
import streamlit_helpers


# --------------------------------------------------
# MOCK RESPONSE
# --------------------------------------------------

class FakeResponse:

    def __init__(self, status_code=200, data=None, text=""):
        self.status_code = status_code
        self.data = data or {}
        self.text = text

    def json(self):
        return self.data


# --------------------------------------------------
# SAMPLE JOB DATA
# --------------------------------------------------

JOB_DATA = {
    "job_title": "Python Developer",
    "company_name": "ABC Technologies",
    "company_logo": "",
    "applications": [
        {
            "customer": {
                "username": "Prem",
                "email": "prem@gmail.com",
                "mobile": "9876543210",
                "address": "Bangalore"
            },
            "applicant_email": "prem@gmail.com",
            "applicant_mobile": "9876543210",
            "applicant_address": "Bangalore",
            "applied_at": "2026-12-20",
            "status": "Pending"
        }
    ],
    "itemList": [
        {
            "name": "Backend Developer",
            "description": "Develop REST APIs using Python.",
            "price": 900000,
            "remote_friendly": True,
            "picture": ""
        }
    ]
}


# --------------------------------------------------
# FIXTURE
# --------------------------------------------------

@pytest.fixture
def setup_app(monkeypatch):

    api_calls = []
    table_calls = []
    switch_calls = []

    def fake_api_request(method, endpoint, **kwargs):

        api_calls.append({
            "method": method,
            "endpoint": endpoint,
            "kwargs": kwargs
        })

        if method == "GET" and endpoint.startswith("/api/jobs/"):
            return FakeResponse(200, JOB_DATA)

        if method == "POST" and endpoint.endswith("/add-opening/"):
            return FakeResponse(
                201,
                {"message": "Opening added successfully"}
            )

        return FakeResponse(404, text="Not found")

    def fake_render_table(headers, rows, widths):
        table_calls.append({
            "headers": headers,
            "rows": rows,
            "widths": widths
        })

    # Mock Django API
    monkeypatch.setattr(
        api_client,
        "api_request",
        fake_api_request
    )

    # Mock table rendering
    monkeypatch.setattr(
        streamlit_helpers,
        "render_table",
        fake_render_table
    )

    # Prevent actual navigation
    monkeypatch.setattr(
        st,
        "switch_page",
        lambda page: switch_calls.append(page)
    )

    def run_app(
        username="Prem",
        is_admin=True,
        job_id=101
    ):

        app = AppTest.from_file(str(APP_FILE))

        if username:
            app.session_state["username"] = username

        if is_admin:
            app.session_state["is_admin"] = True

        if job_id is not None:
            app.session_state["selected_job_id"] = job_id

        app.run()

        return app

    return SimpleNamespace(
        run_app=run_app,
        api_calls=api_calls,
        table_calls=table_calls,
        switch_calls=switch_calls
    )


# --------------------------------------------------
# TEST 1: ADMIN PAGE LOADS
# --------------------------------------------------

def test_manage_job_page_loads(setup_app):

    app = setup_app.run_app()

    assert not app.exception

    assert any(
        "Python Developer" in element.value
        for element in app.markdown
    )


# --------------------------------------------------
# TEST 2: NON-ADMIN USER BLOCKED
# --------------------------------------------------

def test_non_admin_user_blocked(setup_app):

    app = setup_app.run_app(
        username="Prem",
        is_admin=False
    )

    assert any(
        "administrator account" in warning.value
        for warning in app.warning
    )

    # API should not be called for unauthorized users
    assert len(setup_app.api_calls) == 0


# --------------------------------------------------
# TEST 3: MISSING JOB ID
# --------------------------------------------------

def test_missing_job_id(setup_app):

    app = setup_app.run_app(job_id=None)

    assert any(
        "Job ID not found" in error.value
        for error in app.error
    )

    assert len(setup_app.api_calls) == 0


# --------------------------------------------------
# TEST 4: JOB DETAILS API
# --------------------------------------------------

def test_job_details_api_called(setup_app):

    setup_app.run_app()

    assert any(
        call["method"] == "GET"
        and call["endpoint"] == "/api/jobs/101/"
        for call in setup_app.api_calls
    )


# --------------------------------------------------
# TEST 5: JOB TITLE AND COMPANY DISPLAY
# --------------------------------------------------

def test_job_details_displayed(setup_app):

    app = setup_app.run_app()

    page_text = " ".join(
        element.value for element in app.markdown
    )

    assert "Python Developer" in page_text
    assert "ABC Technologies" in page_text


# --------------------------------------------------
# TEST 6: CANDIDATE APPLICATIONS DISPLAY
# --------------------------------------------------

def test_candidate_applications_displayed(setup_app):

    setup_app.run_app()

    assert len(setup_app.table_calls) == 1

    rows = setup_app.table_calls[0]["rows"]

    assert len(rows) == 1

    assert rows[0][0] == "Prem"
    assert rows[0][1] == "prem@gmail.com"
    assert rows[0][2] == "9876543210"


# --------------------------------------------------
# TEST 7: NO APPLICATIONS
# --------------------------------------------------

def test_no_applications_message(setup_app, monkeypatch):

    empty_job = {
        **JOB_DATA,
        "applications": []
    }

    monkeypatch.setattr(
        api_client,
        "api_request",
        lambda method, endpoint, **kwargs:
            FakeResponse(200, empty_job)
    )

    app = setup_app.run_app()

    assert any(
        "No applications received" in info.value
        for info in app.info
    )


# --------------------------------------------------
# TEST 8: SPECIALIZED OPENING DISPLAY
# --------------------------------------------------

def test_specialized_opening_displayed(setup_app):

    app = setup_app.run_app()

    page_text = " ".join(
        element.value for element in app.markdown
    )

    assert "Backend Developer" in page_text

    assert any(
        "Backend Developer" in element.value
        for element in app.subheader
    )


# --------------------------------------------------
# TEST 9: NO SPECIALIZED OPENINGS
# --------------------------------------------------


def test_specialized_opening_displayed(setup_app):

    app = setup_app.run_app()

    # Check the specialized opening title
    subheader_text = " ".join(
        element.value for element in app.subheader
    )

    assert "Backend Developer" in subheader_text

    # Check description
    page_text = " ".join(
        element.value for element in app.markdown
    )

    assert "Develop REST APIs using Python." in page_text


# --------------------------------------------------
# TEST 10: EMPTY TRACK VALIDATION
# --------------------------------------------------

def test_empty_track_validation(setup_app):

    app = setup_app.run_app()

    # Track title and description are empty by default
    app.get("form_submit_button")[0].click()

    app.run()

    assert any(
        "Please fill in the track title and description"
        in error.value
        for error in app.error
    )


# --------------------------------------------------
# TEST 11: SUCCESSFUL TRACK SUBMISSION
# --------------------------------------------------


def test_successful_track_submission(setup_app):

    app = setup_app.run_app()

    # Fill track title
    app.text_input[0].set_value("Data Science Team")

    # Fill description
    app.text_area[0].set_value(
        "Develop machine learning applications."
    )

    # Fill image URL (required field)
    app.text_input[1].set_value(
        "https://example.com/datascience.png"
    )

    # Enable remote work
    app.checkbox[0].check()

    # Submit form
    app.get("form_submit_button")[0].click()

    app.run()

    # Verify POST request
    post_calls = [
        call for call in setup_app.api_calls
        if call["method"] == "POST"
    ]

    assert len(post_calls) == 1

    post_call = post_calls[0]

    assert post_call["endpoint"] == "/api/jobs/101/add-opening/"

    # Verify submitted data
    submitted_data = post_call["kwargs"]["json"]

    assert submitted_data["name"] == "Data Science Team"

    assert submitted_data["description"] == (
        "Develop machine learning applications."
    )

    assert submitted_data["price"] == 900000

    assert submitted_data["remote_friendly"] is True

    assert submitted_data["picture"] == (
        "https://example.com/datascience.png"
    )

# --------------------------------------------------
# TEST 12: DJANGO CONNECTION FAILURE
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
    app.session_state["is_admin"] = True
    app.session_state["selected_job_id"] = 101

    app.run()

    assert any(
        "Unable to connect to Django backend"
        in error.value
        for error in app.error
    )
