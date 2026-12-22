
import pytest
from pathlib import Path
from streamlit.testing.v1 import AppTest


# ----------------------------------
# Application File Path
# ----------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

APP_FILE = PROJECT_ROOT / "jobgenie" / "pages" / "application_submitted.py"
# ----------------------------------
# Fixture: Launch Streamlit App
# ----------------------------------

@pytest.fixture
def app():

    at = AppTest.from_file(str(APP_FILE))

    at.session_state["username"] = "premkumar"

    at.session_state["submitted_application"] = {
        "job": {
            "job_title": "Python Developer",
            "company_name": "TCS"
        }
    }

    at.run()

    return at


# ----------------------------------
# Helper: Get Displayed Text
# ----------------------------------

def get_page_text(app):

    return " ".join(
        element.value
        for element in app.markdown
    )


# ----------------------------------
# Test 1: Page Loads Successfully
# ----------------------------------

def test_page_loads_successfully(app):

    assert not app.exception


# ----------------------------------
# Test 2: Page Heading
# ----------------------------------

def test_page_heading_displayed(app):

    assert "Application submitted" in get_page_text(app)


# ----------------------------------
# Test 3: Success Message
# ----------------------------------

def test_success_message_displayed(app):

    assert "Successfully Submitted!" in get_page_text(app)


# ----------------------------------
# Test 4: Job Title Display
# ----------------------------------

def test_job_title_displayed(app):

    assert "Python Developer" in get_page_text(app)


# ----------------------------------
# Test 5: Company Name Display
# ----------------------------------

def test_company_name_displayed(app):

    assert "TCS" in get_page_text(app)


# ----------------------------------
# Test 6: Application Received Message
# ----------------------------------

def test_application_received_message(app):

    assert "Your job application has been received." in get_page_text(app)


# ----------------------------------
# Test 7: Navigation Buttons
# ----------------------------------

def test_navigation_buttons_displayed(app):

    button_labels = [
        button.label
        for button in app.button
    ]

    assert "📋 View my applications" in button_labels

    assert "🏠 Back to jobs" in button_labels


# ----------------------------------
# Test 8: Default Job Title
# ----------------------------------

def test_default_job_title():

    at = AppTest.from_file(str(APP_FILE))

    at.run()

    assert not at.exception

    assert "Your selected job" in get_page_text(at)


# ----------------------------------
# Test 9: Default Company Name
# ----------------------------------

def test_default_company_name():

    at = AppTest.from_file(str(APP_FILE))

    at.run()

    assert not at.exception

    assert "the company" in get_page_text(at)


# ----------------------------------
# Test 10: Username Session State
# ----------------------------------

def test_username_session_state(app):

    assert app.session_state["username"] == "premkumar"
