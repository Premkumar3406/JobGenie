import pytest
import requests
import streamlit as st
import api_client
import streamlit_helpers

from pathlib import Path
from types import SimpleNamespace
from streamlit.testing.v1 import AppTest


# =================================================
# CONFIGURATION
# =================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

PAGE_DIR = PROJECT_ROOT / "jobgenie" / "pages"

# Automatically locate the candidate page.
candidate_pages = list(PAGE_DIR.glob("*candidate*.py"))

if len(candidate_pages) == 0:
    raise FileNotFoundError(
        f"No candidate page found inside: {PAGE_DIR}"
    )

if len(candidate_pages) > 1:
    raise RuntimeError(
        f"Multiple candidate pages found: {candidate_pages}. "
        "Please select the correct file."
    )

ADMIN_CANDIDATE_PAGE = candidate_pages[0]

print(f"\nTesting candidate page: {ADMIN_CANDIDATE_PAGE}")


# =================================================
# MOCK RESPONSE HELPER
# =================================================

class MockResponse:

    def __init__(self, data=None, status_code=200):
        self.data = data or {}
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(
                f"HTTP Error: {self.status_code}"
            )

    def json(self):
        return self.data


# =================================================
# SAMPLE DATA
# =================================================

SAMPLE_JOB = {
    "job_title": "Python Developer",
    "company_name": "Infosys"
}

SAMPLE_APPLICATIONS = [
    {
        "id": 101,
        "applicant_name": "Prem Kumar",
        "applicant_email": "prem@example.com",
        "applicant_mobile": "9876543210",
        "applicant_address": "Bangalore",
        "job": {
            "job_title": "Python Developer",
            "company_name": "Infosys"
        },
        "resume_url": "/api/applications/101/resume/",
        "resume_name": "resume.pdf",
        "applied_at": "2026-12-20"
    },
    {
        "id": 102,
        "applicant_name": "Rahul",
        "applicant_email": "rahul@example.com",
        "applicant_mobile": "9876500000",
        "applicant_address": "Hyderabad",
        "job": {
            "job_title": "Java Developer",
            "company_name": "TCS"
        },
        "resume_url": "/api/applications/102/resume/",
        "resume_name": "rahul.pdf",
        "applied_at": "2026-12-19"
    }
]


# =================================================
# FIXTURE: MOCK API AND TABLE
# =================================================

@pytest.fixture
def mock_dependencies(monkeypatch):

    api_calls = []
    table_calls = []
    navigation_calls = []

    def mock_api_request(method, endpoint, **kwargs):

        api_calls.append({
            "method": method,
            "endpoint": endpoint,
            "kwargs": kwargs
        })

        return MockResponse({
            "job": None,
            "applications": SAMPLE_APPLICATIONS
        })

    def mock_render_table(headers, rows, column_widths):

        table_calls.append({
            "headers": headers,
            "rows": rows,
            "column_widths": column_widths
        })

    def mock_switch_page(page):

        navigation_calls.append(page)

    monkeypatch.setattr(
        api_client,
        "api_request",
        mock_api_request
    )

    monkeypatch.setattr(
        streamlit_helpers,
        "render_table",
        mock_render_table
    )

    monkeypatch.setattr(
        st,
        "switch_page",
        mock_switch_page
    )

    return {
        "api_calls": api_calls,
        "table_calls": table_calls,
        "navigation_calls": navigation_calls
    }


# =================================================
# FIXTURE: AUTHENTICATED ADMIN
# =================================================

@pytest.fixture
def admin_app(mock_dependencies):

    assert ADMIN_CANDIDATE_PAGE.is_file(), (
        f"Candidate page not found: {ADMIN_CANDIDATE_PAGE}"
    )

    app = AppTest.from_file(
        str(ADMIN_CANDIDATE_PAGE),
        default_timeout=10
    )

    app.session_state["username"] = "admin"
    app.session_state["is_admin"] = True

    app.run()

    assert not app.exception, (
        f"Candidate page error: {app.exception}"
    )

    return app


# =================================================
# HELPER: READ STREAMLIT MESSAGES
# =================================================

def get_messages(app, element_type):

    elements = getattr(app, element_type, [])

    return [
        str(element.value)
        for element in elements
        if getattr(element, "value", None) is not None
    ]


# =================================================
# TEST CASE 01: PAGE LOADS
# =================================================

def test_candidate_page_loads(admin_app):

    content = " ".join(
        get_messages(admin_app, "markdown")
    )

    assert "Candidate profiles" in content


# =================================================
# TEST CASE 02: ADMIN AUTHENTICATION
# =================================================

def test_unauthorized_user_cannot_access_page():

    app = AppTest.from_file(
        str(ADMIN_CANDIDATE_PAGE),
        default_timeout=10
    )

    app.session_state["username"] = ""
    app.session_state["is_admin"] = False

    app.run()

    warnings = get_messages(app, "warning")

    assert any(
        "administrator account" in message.lower()
        for message in warnings
    )


# =================================================
# TEST CASE 03: FETCH ALL CANDIDATES
# =================================================

def test_fetch_all_candidate_applications(
    admin_app,
    mock_dependencies
):

    api_calls = mock_dependencies["api_calls"]

    assert len(api_calls) == 1

    assert api_calls[0]["method"] == "GET"

    assert api_calls[0]["endpoint"] == (
        "/api/admin/candidates/"
    )

    assert "params" not in api_calls[0]["kwargs"]


# =================================================
# TEST CASE 04: FETCH CANDIDATES FOR A JOB
# =================================================

def test_fetch_candidates_using_job_id(
    mock_dependencies
):

    app = AppTest.from_file(
        str(ADMIN_CANDIDATE_PAGE),
        default_timeout=10
    )

    app.session_state["username"] = "admin"
    app.session_state["is_admin"] = True

    # Set the query parameter before running the page.
    app.query_params["job_id"] = "123"

    app.run()

    assert not app.exception

    api_calls = mock_dependencies["api_calls"]

    assert api_calls[0]["endpoint"] == (
        "/api/admin/candidates/"
    )

    assert api_calls[0]["kwargs"]["params"] == {
        "job_id": "123"
    }


# =================================================
# TEST CASE 05: CANDIDATE TABLE
# =================================================

def test_candidate_applications_are_displayed(
    admin_app,
    mock_dependencies
):

    table_calls = mock_dependencies["table_calls"]

    assert len(table_calls) == 1

    headers = table_calls[0]["headers"]

    assert "Candidate" in headers
    assert "Contact" in headers
    assert "Address" in headers
    assert "Applied for" in headers
    assert "Resume" in headers
    assert "Application date" in headers


# =================================================
# TEST CASE 06: VERIFY CANDIDATE DETAILS
# =================================================

def test_candidate_details_are_passed_to_table(
    admin_app,
    mock_dependencies
):

    rows = mock_dependencies["table_calls"][0]["rows"]

    assert len(rows) == 2

    assert rows[0][0] == "Prem Kumar"

    assert "prem@example.com" in rows[0][1]

    assert "9876543210" in rows[0][1]

    assert rows[0][2] == "Bangalore"

    assert "Python Developer" in rows[0][3]

    assert "Infosys" in rows[0][3]

    assert rows[0][4] == "Available"


# =================================================
# TEST CASE 07: EMPTY CANDIDATE LIST
# =================================================

def test_no_candidates_displays_information(
    admin_app,
    monkeypatch
):

    monkeypatch.setattr(
        api_client,
        "api_request",
        lambda *args, **kwargs: MockResponse({
            "job": None,
            "applications": []
        })
    )

    admin_app.run()

    messages = get_messages(admin_app, "info")

    assert any(
        "No candidates have applied for any jobs yet."
        in message
        for message in messages
    )


# =================================================
# TEST CASE 08: NO CANDIDATES FOR SPECIFIC JOB
# =================================================

def test_no_candidates_for_selected_job(
    admin_app,
    monkeypatch
):

    monkeypatch.setattr(
        api_client,
        "api_request",
        lambda *args, **kwargs: MockResponse({
            "job": SAMPLE_JOB,
            "applications": []
        })
    )

    admin_app.run()

    messages = get_messages(admin_app, "info")

    assert any(
        "No candidates have applied for this job yet."
        in message
        for message in messages
    )


# =================================================
# TEST CASE 09: CONNECTION ERROR
# =================================================

def test_django_connection_error(
    admin_app,
    monkeypatch
):

    def connection_error(*args, **kwargs):

        raise requests.exceptions.ConnectionError(
            "Django server is not running"
        )

    monkeypatch.setattr(
        api_client,
        "api_request",
        connection_error
    )

    admin_app.run()

    errors = get_messages(admin_app, "error")

    assert any(
        "Django server is not running"
        in message
        for message in errors
    )


# =================================================
# TEST CASE 10: OTHER REQUEST EXCEPTION
# =================================================

def test_api_request_exception(
    admin_app,
    monkeypatch
):

    def request_error(*args, **kwargs):

        raise requests.exceptions.RequestException(
            "API request failed"
        )

    monkeypatch.setattr(
        api_client,
        "api_request",
        request_error
    )

    admin_app.run()

    errors = get_messages(admin_app, "error")

    assert any(
        "Error fetching candidate profiles"
        in message
        for message in errors
    )


# =================================================
# TEST CASE 11: ADMIN DASHBOARD NAVIGATION
# =================================================

def test_admin_dashboard_navigation(
    admin_app,
    mock_dependencies
):

    # First button: Admin dashboard.
    admin_app.button[0].click()
    admin_app.run()

    navigation_calls = (
        mock_dependencies["navigation_calls"]
    )

    assert "pages/admin_home.py" in navigation_calls


# =================================================
# TEST CASE 12: MANAGE JOBS NAVIGATION
# =================================================

def test_manage_jobs_navigation(
    admin_app,
    mock_dependencies
):

    # Last button: Manage posted jobs.
    admin_app.button[-1].click()
    admin_app.run()

    navigation_calls = (
        mock_dependencies["navigation_calls"]
    )

    assert "pages/show_jobs.py" in navigation_calls