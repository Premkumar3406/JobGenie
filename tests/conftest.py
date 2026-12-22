
# tests/conftest.py

import sys
from pathlib import Path

# Project directories
PROJECT_DIR = Path(__file__).resolve().parents[1]

# Add the inner jobgenie package to Python path
JOBGENIE_PACKAGE = PROJECT_DIR / "jobgenie"

sys.path.insert(0, str(JOBGENIE_PACKAGE))

import pytest
import api_client
import job_listing_component
import chatbot_component

from streamlit.testing.v1 import AppTest
from pathlib import Path


# Change this path if your dashboard is located elsewhere.
APP_PATH = (
    Path(__file__).resolve().parents[1]
    / "jobgenie"
    / "pages"
    / "job_seeker_home.py"
)


class MockResponse:

    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


@pytest.fixture
def api_calls(monkeypatch):

    calls = {
        "api": [],
        "notifications": []
    }

    def mock_api_request(method, endpoint, **kwargs):

        calls["api"].append({
            "method": method,
            "endpoint": endpoint,
            "kwargs": kwargs
        })

        return MockResponse({
            "jobs": [],
            "arbeitnow_jobs": [],
            "arbeitnow_error": None,
            "saved_job_ids": [],
            "applied_job_ids": []
        })

    def mock_notifications(
        jobs,
        role,
        saved_job_ids,
        applied_job_ids
    ):

        calls["notifications"].append({
            "jobs": jobs,
            "role": role,
            "saved_job_ids": saved_job_ids,
            "applied_job_ids": applied_job_ids
        })

    monkeypatch.setattr(
        api_client,
        "api_request",
        mock_api_request
    )

    monkeypatch.setattr(
        job_listing_component,
        "render_job_notifications",
        mock_notifications
    )

    monkeypatch.setattr(
        chatbot_component,
        "render_chatbot_launcher",
        lambda: None
    )

    return calls


@pytest.fixture
def logged_in_app(api_calls):

    app = AppTest.from_file(str(APP_PATH))

    app.session_state["username"] = "premkumar"
    app.session_state["is_admin"] = False

    app.run()

    return app
