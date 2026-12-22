import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest


APP_DIR = Path(__file__).resolve().parents[1] / "jobgenie"
sys.path.insert(0, str(APP_DIR))


def _run_page(monkeypatch, page_name, api_response=None):
    api_request = Mock(return_value=api_response)
    switch_page = Mock()
    monkeypatch.setattr("api_client.api_request", api_request)
    monkeypatch.setattr(st, "switch_page", switch_page)
    app = AppTest.from_file(str(APP_DIR / "pages" / page_name)).run()
    return app, api_request, switch_page


def _response(*, ok=False, status_code=400, data=None):
    return SimpleNamespace(
        ok=ok,
        status_code=status_code,
        json=lambda: data or {},
    )


def test_signin_requires_username_and_password(monkeypatch):
    app, api_request, _ = _run_page(monkeypatch, "signin.py")

    app.form_submit_button[0].click().run()

    assert "Please enter both username and password." in app.error[0].value
    api_request.assert_not_called()


def test_signin_shows_api_error_for_invalid_credentials(monkeypatch):
    app, api_request, _ = _run_page(
        monkeypatch,
        "signin.py",
        _response(data={"error": "Invalid username or password."}),
    )
    app.text_input[0].set_value("candidate")
    app.text_input[1].set_value("wrong-password")

    app.form_submit_button[0].click().run()

    assert "Invalid username or password." in app.error[0].value
    api_request.assert_called_once_with(
        "POST",
        "/api/auth/login/",
        json={"username": "candidate", "password": "wrong-password"},
    )


@pytest.mark.parametrize(
    ("is_admin", "destination"),
    [
        (False, "pages/job_seeker_home.py"),
        (True, "pages/admin_home.py"),
    ],
)
def test_signin_stores_user_and_opens_role_page(
    monkeypatch, is_admin, destination
):
    app, api_request, switch_page = _run_page(
        monkeypatch,
        "signin.py",
        _response(
            ok=True,
            data={"username": "candidate", "is_admin": is_admin},
        ),
    )
    app.text_input[0].set_value("candidate")
    app.text_input[1].set_value("correct-password")

    app.form_submit_button[0].click().run()

    assert app.session_state["username"] == "candidate"
    assert app.session_state["is_admin"] is is_admin
    api_request.assert_called_once()
    switch_page.assert_called_once_with(destination)


@pytest.mark.parametrize(
    ("username", "password", "email", "mobile", "address", "expected_error"),
    [
        ("", "", "", "", "", "Please fill in all the fields."),
        ("ab", "password123", "valid@example.com", "1234567890", "Address", "at least 3 characters"),
        ("candidate", "short", "valid@example.com", "1234567890", "Address", "at least 8 characters"),
        ("candidate", "password123", "not-an-email", "1234567890", "Address", "valid email"),
        ("candidate", "password123", "valid@example.com", "12345", "Address", "10-digit mobile"),
    ],
)
def test_signup_validates_fields_before_api_call(
    monkeypatch, username, password, email, mobile, address, expected_error
):
    app, api_request, _ = _run_page(monkeypatch, "signup.py")
    for field, value in zip(
        app.text_input, (username, password, email, mobile), strict=True
    ):
        field.set_value(value)
    app.text_area[0].set_value(address)

    app.form_submit_button[0].click().run()

    assert expected_error in app.error[0].value
    api_request.assert_not_called()


def test_signup_submits_valid_data_and_routes_to_signin(monkeypatch):
    app, api_request, switch_page = _run_page(
        monkeypatch,
        "signup.py",
        _response(status_code=201, data={"message": "Account created successfully."}),
    )
    values = ("candidate", "password123", "candidate@example.com", "1234567890")
    for field, value in zip(app.text_input, values, strict=True):
        field.set_value(value)
    app.text_area[0].set_value("123 Main Street")

    app.form_submit_button[0].click().run()

    assert "Account created. Please sign in." in app.success[0].value
    api_request.assert_called_once_with(
        "POST",
        "/api/auth/signup/",
        json={
            "username": "candidate",
            "password": "password123",
            "email": "candidate@example.com",
            "mobile": "1234567890",
            "address": "123 Main Street",
        },
    )
    switch_page.assert_called_once_with("pages/signin.py")


def test_signup_displays_server_validation_error(monkeypatch):
    app, _, _ = _run_page(
        monkeypatch,
        "signup.py",
        _response(data={"errors": {"username": "This username is already registered."}}),
    )
    for field, value in zip(
        app.text_input,
        ("candidate", "password123", "candidate@example.com", "1234567890"),
        strict=True,
    ):
        field.set_value(value)
    app.text_area[0].set_value("123 Main Street")

    app.form_submit_button[0].click().run()

    assert "This username is already registered." in app.error[0].value
