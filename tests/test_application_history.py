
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

APPLICATION_HISTORY_PAGE = PAGE_DIR / "application_history.py"


# =================================================
# MOCK RESPONSE
# =================================================

class MockResponse:

    def __init__(self, data=None, status_code=200):
        self.data = data or {}
        self.status_code = status_code
        self.content = b"sample resume"
        self.headers = {"Content-Type": "application/pdf"}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(
                f"HTTP Error: {self.status_code}"
            )

    def json(self):
        return self.data


# =================================================
# SAMPLE APPLICATION DATA
# =================================================

SAMPLE_APPLICATIONS = [
    {
        "id": 101,
        "job": {
            "job_title": "Python Developer",
            "company_name": "Infosys",
            "job_location": "Bangalore"
        },
        "resume_url": "/api/applications/101/resume/",
        "resume_name": "prem_resume.pdf",
        "applied_at": "2026-12-20T10:30:00"
    },
    {
        "id": 102,
        "job": {
            "job_title": "Java Developer",
            "company_name": "TCS",
            "job_location": "Hyderabad"
        },
        "resume_url": "/api/applications/102/resume/",
        "resume_name": "rahul_resume.pdf",
        "applied_at": "2026-12-19T09:15:00"
    }
]


# =================================================
# FIXTURE: MOCK DEPENDENCIES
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
# FIXTURE: AUTHENTICATED USER
# =================================================

@pytest.fixture
def application_app(mock_dependencies):

    assert APPLICATION_HISTORY_PAGE.is_file(), (
        f"Application history page not found: "
        f"{APPLICATION_HISTORY_PAGE}"
    )

    app = AppTest.from_file(
        str(APPLICATION_HISTORY_PAGE),
        default_timeout=10
    )

    app.session_state["username"] = "prem"
    app.run()

    assert not app.exception, (
        f"Application history error: {app.exception}"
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
# TEST 01: PAGE LOADS
# =================================================

def test_application_history_page_loads(application_app):

    content = " ".join(
        get_messages(application_app, "markdown")
    )

    assert "My Applications" in content


# =================================================
# TEST 02: USERNAME DISPLAY
# =================================================

def test_username_is_displayed(application_app):

    content = " ".join(
        get_messages(application_app, "markdown")
    )

    assert "prem" in content


# =================================================
# TEST 03: FETCH APPLICATION HISTORY
# =================================================

def test_fetch_application_history(
    application_app,
    mock_dependencies
):

    api_calls = mock_dependencies["api_calls"]

    assert len(api_calls) == 1

    assert api_calls[0]["method"] == "GET"

    assert api_calls[0]["endpoint"] == (
        "/api/applications/"
    )


# =================================================
# TEST 04: APPLICATION TABLE HEADERS
# =================================================

def test_application_table_headers(
    application_app,
    mock_dependencies
):

    table_calls = mock_dependencies["table_calls"]

    assert len(table_calls) == 1

    headers = table_calls[0]["headers"]

    assert "Job" in headers
    assert "Company" in headers
    assert "Location" in headers
    assert "Resume" in headers
    assert "Applied" in headers


# =================================================
# TEST 05: APPLICATION DETAILS
# =================================================

def test_application_details_are_displayed(
    application_app,
    mock_dependencies
):

    rows = mock_dependencies["table_calls"][0]["rows"]

    assert len(rows) == 2

    assert rows[0][0] == "Python Developer"
    assert rows[0][1] == "Infosys"
    assert rows[0][2] == "Bangalore"

    assert rows[0][3] == "Available"

    assert rows[0][4] == "2026-12-20"


def test_resume_download_is_available(
    application_app,
    mock_dependencies,
):
    download_button = next(
        button
        for button in application_app.button
        if button.label == "Prepare resume download"
    )
    download_button.click()
    application_app.run()

    assert any(
        call["endpoint"] == "/api/applications/101/resume/"
        for call in mock_dependencies["api_calls"]
    )
    assert application_app.get("download_button")


# =================================================
# TEST 06: HISTORY USERNAME FALLBACK
# =================================================

def test_history_username_fallback(
    mock_dependencies
):

    app = AppTest.from_file(
        str(APPLICATION_HISTORY_PAGE),
        default_timeout=10
    )

    app.session_state["history_username"] = "rahul"

    app.run()

    assert not app.exception

    content = " ".join(
        get_messages(app, "markdown")
    )

    assert "rahul" in content


# =================================================
# TEST 07: USERNAME NOT FOUND
# =================================================

def test_username_missing_displays_error():

    app = AppTest.from_file(
        str(APPLICATION_HISTORY_PAGE),
        default_timeout=10
    )

    app.run()

    errors = get_messages(app, "error")

    assert any(
        "Username not found" in message
        for message in errors
    )


# =================================================
# TEST 08: EMPTY APPLICATION HISTORY
# =================================================

def test_empty_application_history(
    application_app,
    monkeypatch
):

    monkeypatch.setattr(
        api_client,
        "api_request",
        lambda *args, **kwargs: MockResponse({
            "applications": []
        })
    )

    application_app.run()

    messages = get_messages(
        application_app,
        "info"
    )

    assert any(
        "You have not applied for any jobs yet."
        in message
        for message in messages
    )


# =================================================
# TEST 09: DJANGO CONNECTION ERROR
# =================================================

def test_django_connection_error(
    application_app,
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

    application_app.run()

    errors = get_messages(
        application_app,
        "error"
    )

    assert any(
        "Django server is not running"
        in message
        for message in errors
    )


# =================================================
# TEST 10: API REQUEST EXCEPTION
# =================================================

def test_api_request_exception(
    application_app,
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

    application_app.run()

    errors = get_messages(
        application_app,
        "error"
    )

    assert any(
        "Error fetching applications"
        in message
        for message in errors
    )


# =================================================
# TEST 11: BACK TO JOBS NAVIGATION
# =================================================

def test_back_to_jobs_navigation(
    application_app,
    mock_dependencies
):

    application_app.button[0].click()
    application_app.run()

    navigation_calls = (
        mock_dependencies["navigation_calls"]
    )

    assert "pages/job_seeker_home.py" in (
        navigation_calls
    )
