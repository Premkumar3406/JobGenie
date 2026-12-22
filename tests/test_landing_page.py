import sys
from pathlib import Path
from unittest.mock import Mock

import streamlit as st
from streamlit.testing.v1 import AppTest


APP_DIR = Path(__file__).resolve().parents[1] / "jobgenie"
sys.path.insert(0, str(APP_DIR))


def _run_landing_page(monkeypatch):
    switch_page = Mock()
    monkeypatch.setattr(st, "switch_page", switch_page)
    app = AppTest.from_file(str(APP_DIR / "landingpage.py")).run()
    return app, switch_page


def test_landing_page_shows_hero_and_auth_actions(monkeypatch):
    app, _ = _run_landing_page(monkeypatch)

    assert not app.exception
    assert {button.label for button in app.button} == {"Get started", "Sign in"}
    assert any("Dream big." in block.value for block in app.markdown)
    assert any("Your next chapter starts here" in block.value for block in app.markdown)


def test_get_started_navigates_to_signup(monkeypatch):
    app, switch_page = _run_landing_page(monkeypatch)
    next(button for button in app.button if button.label == "Get started").click().run()

    switch_page.assert_called_once_with("pages/signup.py")


def test_sign_in_navigates_to_signin(monkeypatch):
    app, switch_page = _run_landing_page(monkeypatch)
    next(button for button in app.button if button.label == "Sign in").click().run()

    switch_page.assert_called_once_with("pages/signin.py")
