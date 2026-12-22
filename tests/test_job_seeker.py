
# tests/test_job_seeker.py

import pytest
import requests

from streamlit.testing.v1 import AppTest
from pathlib import Path

APP_PATH = (
    Path(__file__).resolve().parents[1]
    / "jobgenie"
    / "pages"
    / "job_seeker_home.py"
)

def get_text(app):

    collections = [
        "markdown",
        "text",
        "title",
        "caption",
        "header",
        "subheader"
    ]

    values = []

    for collection in collections:
        elements = getattr(app, collection, [])

        for element in elements:
            values.append(str(element.value))

    return "\n".join(values)


def get_button(app, label):
    """Find a button by its visible label."""
    return next(
        button for button in app.button
        if button.label == label
    )


def get_input(app, label):
    """Find a text input by its label."""
    return next(
        element for element in app.text_input
        if element.label == label
    )


# -------------------------------------------------
# TC_01: Dashboard access without login
# -------------------------------------------------

def test_dashboard_without_login(api_calls):

    from conftest import APP_PATH

    app = AppTest.from_file(str(APP_PATH))
    app.run()

    assert any(
        "Please sign in" in str(warning.value)
        for warning in app.warning
    )

    assert len(api_calls["api"]) == 0


# -------------------------------------------------
# TC_02: Admin should not access job seeker page
# -------------------------------------------------

def test_admin_access_restricted(api_calls):

    from conftest import APP_PATH

    app = AppTest.from_file(str(APP_PATH))

    app.session_state["username"] = "admin"
    app.session_state["is_admin"] = True

    app.run()

    assert any(
        "Please sign in" in str(warning.value)
        for warning in app.warning
    )


# -------------------------------------------------
# TC_03: Verify welcome message
# -------------------------------------------------

def test_welcome_message(logged_in_app):

    text = get_text(logged_in_app)

    assert "Welcome, premkumar!" in text


# -------------------------------------------------
# TC_04: Verify dashboard branding
# -------------------------------------------------

def test_dashboard_branding(logged_in_app):

    text = get_text(logged_in_app)

    assert "JOBGENIE" in text
    assert "CAREER DASHBOARD" in text


# -------------------------------------------------
# TC_05: Verify navigation buttons
# -------------------------------------------------

@pytest.mark.parametrize(
    "button_name",
    [
        "⭐ Saved jobs",
        "📋 My applications",
        "Sign out"
    ]
)
def test_navigation_buttons(logged_in_app, button_name):

    labels = [
        button.label
        for button in logged_in_app.button
    ]

    assert button_name in labels


# -------------------------------------------------
# TC_06 to TC_09: Search filters
# -------------------------------------------------

@pytest.mark.parametrize(
    "field,value,expected_parameter",
    [
        ("Search Title / Company", "Python Developer", "q"),
        ("Location", "Bangalore", "location"),
        ("Required Skills", "Django, SQL", "skills"),
        ("Experience", "0-2 years", "experience")
    ]
)
def test_job_search_filters(
    logged_in_app,
    api_calls,
    field,
    value,
    expected_parameter
):

    app = logged_in_app

    get_input(app, field).set_value(value)

    get_button(app, "🔍 Search Jobs").click()

    app.run()

    last_call = api_calls["api"][-1]

    assert last_call["method"] == "GET"
    assert last_call["endpoint"] == "/api/jobs/"

    assert (
        last_call["kwargs"]["params"][expected_parameter]
        == value
    )


# -------------------------------------------------
# TC_10: Employment type filter
# -------------------------------------------------

@pytest.mark.parametrize(
    "employment_type",
    [
        "All",
        "Full-Time",
        "Part-Time",
        "Internship"
    ]
)
def test_employment_type_filter(
    logged_in_app,
    api_calls,
    employment_type
):

    app = logged_in_app

    app.selectbox[0].set_value(employment_type)

    get_button(app, "🔍 Search Jobs").click()

    app.run()

    params = api_calls["api"][-1]["kwargs"]["params"]

    assert params["employment_type"] == employment_type


# -------------------------------------------------
# TC_11: Empty search filters
# -------------------------------------------------

def test_empty_search(logged_in_app, api_calls):

    app = logged_in_app

    get_button(app, "🔍 Search Jobs").click()

    app.run()

    params = api_calls["api"][-1]["kwargs"]["params"]

    assert params["q"] == ""
    assert params["location"] == ""
    assert params["skills"] == ""
    assert params["experience"] == ""


# -------------------------------------------------
# TC_12: Backend API failure
# -------------------------------------------------

def test_backend_api_failure(
    logged_in_app,
    monkeypatch
):

    def failed_api(*args, **kwargs):

        raise requests.ConnectionError(
            "Django server unavailable"
        )

    monkeypatch.setattr(
        "api_client.api_request",
        failed_api
    )

    app = logged_in_app

    # Rerun after replacing the API implementation.
    app.run()

    assert any(
        "Unable to connect to Django backend."
        in str(error.value)
        for error in app.error
    )


# -------------------------------------------------
# TC_13: Verify job notifications component
# -------------------------------------------------

def test_job_notifications(logged_in_app, api_calls):

    assert len(api_calls["notifications"]) == 1

    notification = api_calls["notifications"][0]

    assert notification["role"] == "job_seeker"
    assert notification["jobs"] == []


# -------------------------------------------------
# TC_14: Saved job IDs
# -------------------------------------------------

def test_saved_job_ids(
    logged_in_app,
    api_calls,
    monkeypatch
):

    from conftest import MockResponse

    def mock_api(*args, **kwargs):

        return MockResponse({
            "jobs": [],
            "arbeitnow_jobs": [],
            "arbeitnow_error": None,
            "saved_job_ids": [101, 102],
            "applied_job_ids": []
        })

    monkeypatch.setattr(
        "api_client.api_request",
        mock_api
    )

    app = logged_in_app
    app.run()

    notification = api_calls["notifications"][-1]

    assert notification["saved_job_ids"] == [101, 102]


# -------------------------------------------------
# TC_15: Applied job IDs
# -------------------------------------------------

def test_applied_job_ids(
    logged_in_app,
    api_calls,
    monkeypatch
):

    from conftest import MockResponse

    def mock_api(*args, **kwargs):

        return MockResponse({
            "jobs": [],
            "arbeitnow_jobs": [],
            "arbeitnow_error": None,
            "saved_job_ids": [],
            "applied_job_ids": [201, 202]
        })

    monkeypatch.setattr(
        "api_client.api_request",
        mock_api
    )

    app = logged_in_app
    app.run()

    notification = api_calls["notifications"][-1]

    assert notification["applied_job_ids"] == [201, 202]


# -------------------------------------------------
# TC_16: External jobs display
# -------------------------------------------------

def test_external_jobs_display(
    logged_in_app,
    api_calls,
    monkeypatch
):

    from conftest import MockResponse

    external_jobs = [
        {
            "job_title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_location": "Bangalore",
            "employment_type": "Full-Time",
            "required_skills": "Python, Django",
            "posted_date": "2026-12-21",
            "job_description": "Develop Python applications.",
            "apply_link": "https://example.com/apply"
        }
    ]

    def mock_api(*args, **kwargs):

        return MockResponse({
            "jobs": [],
            "arbeitnow_jobs": external_jobs,
            "arbeitnow_error": None,
            "saved_job_ids": [],
            "applied_job_ids": []
        })

    monkeypatch.setattr(
        "api_client.api_request",
        mock_api
    )

    app = logged_in_app
    app.run()

    text = get_text(app)

    assert "Python Developer" in text
    assert "ABC Technologies" in text


# -------------------------------------------------
# TC_17: Missing external application link
# -------------------------------------------------

def test_missing_external_apply_link(
    logged_in_app,
    monkeypatch
):

    from conftest import MockResponse

    external_jobs = [
        {
            "job_title": "QA Engineer",
            "company_name": "Test Company",
            "job_location": "Bangalore",
            "employment_type": "Full-Time",
            "required_skills": "Pytest",
            "apply_link": None
        }
    ]

    def mock_api(*args, **kwargs):

        return MockResponse({
            "jobs": [],
            "arbeitnow_jobs": external_jobs,
            "arbeitnow_error": None,
            "saved_job_ids": [],
            "applied_job_ids": []
        })

    monkeypatch.setattr(
        "api_client.api_request",
        mock_api
    )

    app = logged_in_app
    app.run()

    assert any(
        "external application link is unavailable"
        in str(info.value).lower()
        for info in app.info
    )


# -------------------------------------------------
# TC_18: Pagination - Next page
# -------------------------------------------------

def test_external_jobs_next_page(
    logged_in_app,
    monkeypatch
):

    from conftest import MockResponse

    jobs = [
        {
            "job_title": f"External Job {i}",
            "company_name": "Test Company",
            "job_location": "Bangalore",
            "employment_type": "Full-Time",
            "required_skills": "Python",
            "posted_date": "2026-12-21"
        }
        for i in range(1, 31)
    ]

    def mock_api(*args, **kwargs):

        return MockResponse({
            "jobs": [],
            "arbeitnow_jobs": jobs,
            "arbeitnow_error": None,
            "saved_job_ids": [],
            "applied_job_ids": []
        })

    monkeypatch.setattr(
        "api_client.api_request",
        mock_api
    )

    app = logged_in_app
    app.run()

    next_button = get_button(app, "Next")
    next_button.click()

    app.run()

    assert app.session_state["arbeitnow_page"] == 2

    text = get_text(app)

    assert "External Job 26" in text


# -------------------------------------------------
# TC_19: Dark mode toggle
# -------------------------------------------------

def test_dark_mode_toggle(logged_in_app):

    app = logged_in_app

    app.toggle[0].set_value(True)

    app.run()

    assert app.session_state["dashboard_dark_mode"] is True


# -------------------------------------------------
# TC_20: Sign out
# -------------------------------------------------

def test_sign_out(
    logged_in_app,
    monkeypatch,
    api_calls
):

    import streamlit as st

    def mock_api_request(method, endpoint, **kwargs):

        api_calls["api"].append({
            "method": method,
            "endpoint": endpoint,
            "kwargs": kwargs
        })

        from conftest import MockResponse

        return MockResponse({
            "jobs": [],
            "arbeitnow_jobs": [],
            "arbeitnow_error": None,
            "saved_job_ids": [],
            "applied_job_ids": [],
        })

    monkeypatch.setattr(
        "api_client.api_request",
        mock_api_request
    )

    monkeypatch.setattr(
        "api_client.clear_auth_state",
        lambda: None
    )

    monkeypatch.setattr(
        st,
        "switch_page",
        lambda page: None
    )

    app = logged_in_app

    get_button(app, "Sign out").click()

    app.run()

    logout_calls = [
        call for call in api_calls["api"]
        if call["endpoint"] == "/api/auth/logout/"
    ]

    assert len(logout_calls) == 1
    assert logout_calls[0]["method"] == "POST"
