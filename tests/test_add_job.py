import pytest
import requests
import api_client

from types import SimpleNamespace
from streamlit.testing.v1 import AppTest
from pathlib import Path


# -------------------------------------------------
# Configuration
# -------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

ADD_JOB_PAGE = (
    PROJECT_ROOT / "jobgenie" / "pages" / "add_job.py"
)


# -------------------------------------------------
# Fixtures
# -------------------------------------------------

@pytest.fixture
def mock_api(monkeypatch):
    """Mock the Django API request."""

    def fake_api_request(*args, **kwargs):
        return SimpleNamespace(
            status_code=201,
            text="Job created successfully"
        )

    monkeypatch.setattr(
        api_client,
        "api_request",
        fake_api_request
    )


@pytest.fixture
def admin_app(monkeypatch, mock_api):
    """Create an authenticated admin AppTest session."""

    # Prevent actual page navigation during tests.
    monkeypatch.setattr(
        "streamlit.switch_page",
        lambda page: None
    )

    assert ADD_JOB_PAGE.is_file(), (
        f"Add job page not found: {ADD_JOB_PAGE}"
    )

    app = AppTest.from_file(
        str(ADD_JOB_PAGE),
        default_timeout=10
    )

    app.session_state["username"] = "admin"
    app.session_state["is_admin"] = True

    app.run()

    assert not app.exception, (
        f"Add job page raised an exception: {app.exception}"
    )

    return app


# -------------------------------------------------
# Helper: Fill the Job Form
# -------------------------------------------------

def fill_job_form(app):
    """Enter valid values into all mandatory fields."""

    # Text inputs, in the order they appear in add_job.py.
    text_values = [
        "Python Developer",                 # Job Title
        "Infosys",                           # Company Name
        "Backend Developer",                 # Job Role
        "Fresher",                           # Experience Required
        "Bangalore",                         # Job Location
        "5 LPA",                             # Salary Package
        "Python, Django, SQL",               # Required Skills
        "https://company.com/apply",         # Apply Link
    ]

    for index, value in enumerate(text_values):
        app.text_input[index].set_value(value)

    # Job description.
    app.text_area[0].set_value(
        "Develop backend applications using Python and Django."
    )


def click_submit(app):
    """Click the form submit button."""

    # Depending on your Streamlit version, form submit
    # buttons may be exposed through button or form_submit_button.
    buttons = getattr(app, "form_submit_button", None)

    if buttons is not None and len(buttons) > 0:
        buttons[0].click()
    else:
        # The first button is the form submit button.
        app.button[0].click()

    app.run()


# -------------------------------------------------
# ADM-JOB-01: Page Loading
# -------------------------------------------------

def test_add_job_page_loads(admin_app):

    assert any(
        "Post New Job Notification" in str(item.value)
        for item in admin_app.markdown
    )


# -------------------------------------------------
# ADM-JOB-02: Form Fields
# -------------------------------------------------

def test_job_form_contains_required_fields(admin_app):

    assert len(admin_app.text_input) >= 8
    assert len(admin_app.selectbox) >= 2
    assert len(admin_app.number_input) >= 1
    assert len(admin_app.date_input) >= 1
    assert len(admin_app.text_area) >= 1


# -------------------------------------------------
# ADM-JOB-03: Unauthorized User
# -------------------------------------------------

def test_unauthorized_user_cannot_access_page(
    monkeypatch
):

    app = AppTest.from_file(
        str(ADD_JOB_PAGE),
        default_timeout=10
    )

    app.session_state["username"] = ""
    app.session_state["is_admin"] = False

    app.run()

    warning_messages = [
        str(item.value) for item in app.warning
    ]

    assert any(
        "administrator account" in message
        for message in warning_messages
    )


# -------------------------------------------------
# ADM-JOB-04: Empty Form Validation
# -------------------------------------------------

def test_empty_form_displays_validation_error(
    admin_app
):

    click_submit(admin_app)

    errors = [
        str(item.value) for item in admin_app.error
    ]

    assert any(
        "fill in all required fields" in message.lower()
        for message in errors
    )


# -------------------------------------------------
# ADM-JOB-05: Successful Job Submission
# -------------------------------------------------

def test_successful_job_submission(
    admin_app,
    monkeypatch
):

    api_mock = pytest.MonkeyPatch()

    mock_request = api_mock.setattr(
        api_client,
        "api_request",
        lambda *args, **kwargs: SimpleNamespace(
            status_code=201,
            text="Created"
        )
    )

    fill_job_form(admin_app)
    click_submit(admin_app)

    success_messages = [
        str(item.value) for item in admin_app.success
    ]

    assert any(
        "posted successfully" in message.lower()
        for message in success_messages
    )

    api_mock.undo()


# -------------------------------------------------
# ADM-JOB-06: Verify API Request
# -------------------------------------------------

def test_job_data_sent_to_django_api(
    admin_app,
    monkeypatch
):

    captured = {}

    def mock_api_request(method, endpoint, **kwargs):

        captured["method"] = method
        captured["endpoint"] = endpoint
        captured["json"] = kwargs.get("json")

        return SimpleNamespace(
            status_code=201,
            text="Created"
        )

    monkeypatch.setattr(
        api_client,
        "api_request",
        mock_api_request
    )

    fill_job_form(admin_app)
    click_submit(admin_app)

    assert captured["method"] == "POST"

    assert captured["endpoint"] == (
        "/api/admin/jobs/create/"
    )

    assert captured["json"]["job_title"] == (
        "Python Developer"
    )

    assert captured["json"]["company_name"] == (
        "Infosys"
    )

    assert captured["json"]["job_role"] == (
        "Backend Developer"
    )

    assert captured["json"]["job_location"] == (
        "Bangalore"
    )

    assert captured["json"]["required_skills"] == (
        "Python, Django, SQL"
    )


# -------------------------------------------------
# ADM-JOB-07: Backend Failure
# -------------------------------------------------

def test_backend_failure_displays_error(
    admin_app,
    monkeypatch
):

    monkeypatch.setattr(
        api_client,
        "api_request",
        lambda *args, **kwargs: SimpleNamespace(
            status_code=400,
            text="Invalid job details"
        )
    )

    fill_job_form(admin_app)
    click_submit(admin_app)

    errors = [
        str(item.value) for item in admin_app.error
    ]

    assert any(
        "failed to post job" in message.lower()
        for message in errors
    )


# -------------------------------------------------
# ADM-JOB-08: Connection Error
# -------------------------------------------------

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

    fill_job_form(admin_app)
    click_submit(admin_app)

    errors = [
        str(item.value) for item in admin_app.error
    ]

    assert any(
        "unable to connect to django server" in message.lower()
        for message in errors
    )


# -------------------------------------------------
# ADM-JOB-09: Other Request Error
# -------------------------------------------------

def test_request_exception_is_handled(
    admin_app,
    monkeypatch
):

    def request_error(*args, **kwargs):
        raise requests.exceptions.RequestException(
            "Something went wrong"
        )

    monkeypatch.setattr(
        api_client,
        "api_request",
        request_error
    )

    fill_job_form(admin_app)
    click_submit(admin_app)

    errors = [
        str(item.value) for item in admin_app.error
    ]

    assert any(
        "request error" in message.lower()
        for message in errors
    )


# -------------------------------------------------
# ADM-JOB-10: Back to Admin Dashboard
# -------------------------------------------------

def test_back_to_admin_dashboard_button(
    admin_app
):

    # The Back button is outside the form.
    # It should be the second button on the page.
    admin_app.button[-1].click()
    admin_app.run()

    assert not admin_app.exception

def test_successful_job_submission(
    admin_app,
    monkeypatch
):
    mock_request = monkeypatch.Mock() if hasattr(
        monkeypatch, "Mock"
    ) else None

    def successful_response(*args, **kwargs):
        return SimpleNamespace(
            status_code=201,
            text="Created"
        )

    monkeypatch.setattr(
        api_client,
        "api_request",
        successful_response
    )

    fill_job_form(admin_app)
    click_submit(admin_app)

    success_messages = [
        str(item.value) for item in admin_app.success
    ]

    assert any(
        "posted successfully" in message.lower()
        for message in success_messages
    )