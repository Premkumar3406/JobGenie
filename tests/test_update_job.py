
import copy
import requests
import pytest
import streamlit as st
import api_client

from datetime import date
from pathlib import Path
from types import SimpleNamespace
from streamlit.testing.v1 import AppTest


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

matching_files = [
    path
    for path in PROJECT_ROOT.rglob("update_job.py")
    if "tests" not in path.parts
    and "__pycache__" not in path.parts
    and ".venv" not in path.parts
    and "venv" not in path.parts
]

if not matching_files:
    raise FileNotFoundError(
        f"update_job.py not found inside {PROJECT_ROOT}"
    )

if len(matching_files) > 1:
    raise RuntimeError(
        "Multiple update_job.py files found:\n"
        + "\n".join(str(path) for path in matching_files)
    )

APP_FILE = matching_files[0]

print(f"\nApplication file found: {APP_FILE}")


# --------------------------------------------------
# SAMPLE JOB DATA
# --------------------------------------------------

SAMPLE_JOB = {
    "id": 101,
    "job_title": "Python Developer",
    "company_name": "ABC Technologies",
    "company_logo": "https://example.com/logo.png",
    "job_role": "Backend Developer",
    "employment_type": "Full-Time",
    "experience_required": "Fresher",
    "job_location": "Bangalore",
    "salary_package": "6 LPA",
    "number_of_openings": 2,
    "job_status": "Active",
    "required_skills": "Python, Django, REST API, SQL",
    "apply_link": "https://example.com/apply",
    "application_deadline": "2027-01-30",
    "job_description": "Develop backend applications using Python."
}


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
            error = requests.HTTPError(
                f"HTTP Error: {self.status_code}"
            )
            error.response = self
            raise error


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def get_widget(app, collection_name, label):

    widgets = getattr(app, collection_name)

    matching_widgets = [
        widget for widget in widgets
        if widget.label == label
    ]

    assert matching_widgets, (
        f"Widget '{label}' not found in {collection_name}"
    )

    return matching_widgets[0]


def set_widget_value(app, collection_name, label, value):

    widget = get_widget(app, collection_name, label)
    widget.set_value(value)


def click_button(app, label):

    matching_buttons = [
        button for button in app.button
        if button.label == label
    ]

    assert matching_buttons, (
        f"Button '{label}' not found"
    )

    matching_buttons[0].click()
    app.run()


def submit_update_form(app):

    matching_buttons = [
        button for button in app.button
        if button.label == "💾 Save Changes"
    ]

    assert matching_buttons, (
        "Save Changes form submit button not found"
    )

    matching_buttons[0].click()
    app.run()


def get_page_text(app):

    collections = [
        app.title,
        app.header,
        app.subheader,
        app.markdown,
        app.caption,
        app.success,
        app.error,
        app.warning,
        app.info
    ]

    values = []

    for collection in collections:
        for element in collection:
            values.append(str(element.value))

    return " ".join(values)


# --------------------------------------------------
# FIXTURE
# --------------------------------------------------

@pytest.fixture
def setup_app(monkeypatch):

    state = SimpleNamespace(
        api_calls=[],
        switch_calls=[],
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
                method,
                endpoint,
                **kwargs
            )

        if method == "GET":
            return FakeResponse({
                "job": copy.deepcopy(SAMPLE_JOB)
            })

        if method == "PUT":
            return FakeResponse({
                "message": "Job updated successfully"
            })

        return FakeResponse({})

    def fake_switch_page(page):
        state.switch_calls.append(page)

    monkeypatch.setattr(
        api_client,
        "api_request",
        fake_api_request
    )

    monkeypatch.setattr(
        st,
        "switch_page",
        fake_switch_page
    )

    def run_app(
        username="admin",
        is_admin=True,
        job_id=101
    ):

        app = AppTest.from_file(
            str(APP_FILE),
            default_timeout=10
        )

        app.session_state["username"] = username
        app.session_state["is_admin"] = is_admin

        if job_id is not None:
            app.session_state["selected_job_id"] = job_id

        app.run()

        return app

    state.run_app = run_app

    return state


# --------------------------------------------------
# TEST 1: PAGE LOADS SUCCESSFULLY
# --------------------------------------------------

def test_update_job_page_loads(setup_app):

    app = setup_app.run_app()

    assert not app.exception

    assert any(
        "Update Job Notification" in str(item.value)
        for item in app.title
    )


# --------------------------------------------------
# TEST 2: LOGIN REQUIRED
# --------------------------------------------------

def test_user_login_required(setup_app):

    app = setup_app.run_app(username="")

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
# TEST 4: JOB ID REQUIRED
# --------------------------------------------------

def test_job_id_required(setup_app):

    app = setup_app.run_app(job_id=None)

    assert any(
        "No job selected. Please select a job to update."
        in str(item.value)
        for item in app.error
    )

    assert not setup_app.api_calls


# --------------------------------------------------
# TEST 5: BACK BUTTON WHEN JOB ID MISSING
# --------------------------------------------------

def test_back_button_without_job_id(setup_app):

    app = setup_app.run_app(job_id=None)

    click_button(app, "Back to Manage Jobs")

    assert (
        "pages/show_jobs.py"
        in setup_app.switch_calls
    )


# --------------------------------------------------
# TEST 6: JOB DETAILS API CALLED
# --------------------------------------------------

def test_job_details_api_called(setup_app):

    setup_app.run_app()

    assert setup_app.api_calls[0]["method"] == "GET"

    assert (
        setup_app.api_calls[0]["endpoint"]
        == "/api/admin/jobs/101/"
    )


# --------------------------------------------------
# TEST 7: JOB DETAILS DISPLAYED
# --------------------------------------------------



def test_existing_job_details_displayed(setup_app):

    app = setup_app.run_app()

    # Collect normal page text
    page_text = get_page_text(app)

    # Verify page title and job title
    assert "Update Job Notification" in page_text
    assert "Python Developer" in page_text

    # Collect text input values
    input_values = {
        element.label: element.value
        for element in app.text_input
    }

    # Verify existing job information
    assert input_values["Job Title"] == "Python Developer"
    assert input_values["Company Name"] == "ABC Technologies"
    assert input_values["Job Role"] == "Backend Developer"
    assert input_values["Job Location"] == "Bangalore"
    assert input_values["Salary / Package"] == "6 LPA"
    assert input_values["Experience Required"] == "Fresher"
    assert input_values["Required Skills"] == (
        "Python, Django, REST API, SQL"
    )

    # Verify job description
    description_values = {
        element.label: element.value
        for element in app.text_area
    }

    assert description_values["Job Description"] == (
        "Develop backend applications using Python."
    )



# --------------------------------------------------
# TEST 8: FORM DEFAULT VALUES
# --------------------------------------------------

def test_form_default_values(setup_app):

    app = setup_app.run_app()

    assert get_widget(
        app, "text_input", "Job Title"
    ).value == "Python Developer"

    assert get_widget(
        app, "text_input", "Company Name"
    ).value == "ABC Technologies"

    assert get_widget(
        app, "text_input", "Job Role"
    ).value == "Backend Developer"

    assert get_widget(
        app, "text_input", "Job Location"
    ).value == "Bangalore"

    assert get_widget(
        app, "text_input", "Salary / Package"
    ).value == "6 LPA"


# --------------------------------------------------
# TEST 9: EMPLOYMENT TYPE DEFAULT
# --------------------------------------------------

def test_employment_type_default(setup_app):

    app = setup_app.run_app()

    employment_type = get_widget(
        app, "selectbox", "Employment Type"
    )

    assert employment_type.value == "Full-Time"


# --------------------------------------------------
# TEST 10: JOB STATUS DEFAULT
# --------------------------------------------------

def test_job_status_default(setup_app):

    app = setup_app.run_app()

    job_status = get_widget(
        app, "selectbox", "Job Status"
    )

    assert job_status.value == "Active"


# --------------------------------------------------
# TEST 11: DEADLINE DEFAULT VALUE
# --------------------------------------------------

def test_application_deadline_displayed(setup_app):

    app = setup_app.run_app()

    checkbox = get_widget(
        app, "checkbox", "Set Application Deadline"
    )

    deadline = get_widget(
        app, "date_input", "Application Deadline"
    )

    assert checkbox.value is True
    assert deadline.value == date(2027, 1, 30)


# --------------------------------------------------
# TEST 12: API FETCH FAILURE
# --------------------------------------------------

def test_job_details_fetch_failure(setup_app):

    def api_handler(method, endpoint, **kwargs):
        raise requests.ConnectionError(
            "Django server is not running"
        )

    setup_app.api_handler = api_handler

    app = setup_app.run_app()

    assert any(
        "Unable to fetch job details."
        in str(item.value)
        for item in app.error
    )


# --------------------------------------------------
# TEST 13: REQUIRED FIELD VALIDATION
# --------------------------------------------------

def test_required_field_validation(setup_app):

    app = setup_app.run_app()

    set_widget_value(
        app,
        "text_input",
        "Job Title",
        ""
    )

    submit_update_form(app)

    assert any(
        "Please fill in all required fields."
        in str(item.value)
        for item in app.error
    )

    assert not any(
        call["method"] == "PUT"
        for call in setup_app.api_calls
    )


# --------------------------------------------------
# TEST 14: INVALID APPLY LINK
# --------------------------------------------------

def test_invalid_apply_link(setup_app):

    app = setup_app.run_app()

    set_widget_value(
        app,
        "text_input",
        "Apply Link",
        "invalid-link"
    )

    submit_update_form(app)

    assert any(
        "Please enter a valid Apply Link."
        in str(item.value)
        for item in app.error
    )

    assert not any(
        call["method"] == "PUT"
        for call in setup_app.api_calls
    )


# --------------------------------------------------
# TEST 15: SUCCESSFUL JOB UPDATE
# --------------------------------------------------

def test_successful_job_update(setup_app):

    app = setup_app.run_app()

    submit_update_form(app)

    put_calls = [
        call for call in setup_app.api_calls
        if call["method"] == "PUT"
    ]

    assert len(put_calls) == 1

    update_call = put_calls[0]

    assert (
        update_call["endpoint"]
        == "/api/admin/jobs/101/update/"
    )

    updated_data = update_call["kwargs"]["json"]

    assert updated_data["job_title"] == "Python Developer"
    assert updated_data["company_name"] == "ABC Technologies"
    assert updated_data["job_role"] == "Backend Developer"
    assert updated_data["employment_type"] == "Full-Time"
    assert updated_data["job_location"] == "Bangalore"
    assert updated_data["salary_package"] == "6 LPA"
    assert updated_data["number_of_openings"] == 2
    assert updated_data["job_status"] == "Active"
    assert updated_data["application_deadline"] == "2027-01-30"

    assert "selected_job_id" not in app.session_state

    assert (
        "pages/show_jobs.py"
        in setup_app.switch_calls
    )


# --------------------------------------------------
# TEST 16: UPDATED JOB DATA
# --------------------------------------------------

def test_updated_job_data_sent_to_api(setup_app):

    app = setup_app.run_app()

    set_widget_value(
        app,
        "text_input",
        "Job Title",
        "Senior Python Developer"
    )

    set_widget_value(
        app,
        "text_input",
        "Salary / Package",
        "10 LPA"
    )

    submit_update_form(app)

    put_call = next(
        call for call in setup_app.api_calls
        if call["method"] == "PUT"
    )

    payload = put_call["kwargs"]["json"]

    assert payload["job_title"] == "Senior Python Developer"
    assert payload["salary_package"] == "10 LPA"


# --------------------------------------------------
# TEST 17: DEADLINE DISABLED
# --------------------------------------------------

def test_update_without_application_deadline(setup_app):

    app = setup_app.run_app()

    set_widget_value(
        app,
        "checkbox",
        "Set Application Deadline",
        False
    )

    submit_update_form(app)

    put_call = next(
        call for call in setup_app.api_calls
        if call["method"] == "PUT"
    )

    payload = put_call["kwargs"]["json"]

    assert payload["application_deadline"] is None


# --------------------------------------------------
# TEST 18: UPDATE API FAILURE
# --------------------------------------------------

def test_job_update_failure(setup_app):

    def api_handler(method, endpoint, **kwargs):

        if method == "PUT":
            raise requests.ConnectionError(
                "Unable to update job"
            )

        return FakeResponse({
            "job": copy.deepcopy(SAMPLE_JOB)
        })

    setup_app.api_handler = api_handler

    app = setup_app.run_app()

    submit_update_form(app)

    assert any(
        "Unable to update job notification."
        in str(item.value)
        for item in app.error
    )


# --------------------------------------------------
# TEST 19: BACK TO MANAGE JOBS
# --------------------------------------------------

def test_back_to_manage_jobs_navigation(setup_app):

    app = setup_app.run_app()

    click_button(app, "⬅ Back to Manage Jobs")

    assert (
        "pages/show_jobs.py"
        in setup_app.switch_calls
    )


# --------------------------------------------------
# TEST 20: ADMIN DASHBOARD NAVIGATION
# --------------------------------------------------

def test_admin_dashboard_navigation(setup_app):

    app = setup_app.run_app()

    click_button(app, "🏠 Admin Dashboard")

    assert (
        "pages/admin_home.py"
        in setup_app.switch_calls
    )


# --------------------------------------------------
# TEST 21: INVALID DEADLINE FALLBACK
# --------------------------------------------------

def test_invalid_deadline_uses_today(setup_app):

    invalid_job = copy.deepcopy(SAMPLE_JOB)
    invalid_job["application_deadline"] = "invalid-date"

    setup_app.api_handler = lambda method, endpoint, **kwargs: (
        FakeResponse({"job": invalid_job})
    )

    app = setup_app.run_app()

    deadline = get_widget(
        app, "date_input", "Application Deadline"
    )

    assert deadline.value == date.today()
