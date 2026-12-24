import os
from urllib.parse import urlsplit

import requests
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


def _secret_value(name):
    try:
        return st.secrets.get(name)
    except StreamlitSecretNotFoundError:
        return None


def _base_url():
    configured_url = os.environ.get("JOBGENIE_API_URL") or _secret_value(
        "JOBGENIE_API_URL"
    )
    if configured_url:
        return configured_url.rstrip("/")

    api_host = os.environ.get("JOBGENIE_API_HOST") or _secret_value(
        "JOBGENIE_API_HOST"
    )
    if api_host:
        return f"https://{api_host}".rstrip("/")

    return "http://127.0.0.1:8000"


def _store_cookies(session):
    session_cookie_name = st.session_state.get(
        "django_session_cookie_name",
        "sessionid",
    )
    csrf_cookie_name = st.session_state.get(
        "django_csrf_cookie_name",
        "csrftoken",
    )
    session_cookie = session.cookies.get(session_cookie_name)
    csrf_cookie = session.cookies.get(csrf_cookie_name)
    if session_cookie:
        st.session_state["django_session_id"] = session_cookie
    if csrf_cookie:
        st.session_state["django_csrf_cookie"] = csrf_cookie


def _add_stored_cookies(session, base_url):
    hostname = urlsplit(base_url).hostname
    session_cookie_name = st.session_state.get(
        "django_session_cookie_name",
        "sessionid",
    )
    csrf_cookie_name = st.session_state.get(
        "django_csrf_cookie_name",
        "csrftoken",
    )
    session_cookie = st.session_state.get("django_session_id")
    csrf_cookie = st.session_state.get("django_csrf_cookie")
    if session_cookie:
        session.cookies.set(session_cookie_name, session_cookie, domain=hostname, path="/")
    if csrf_cookie:
        session.cookies.set(csrf_cookie_name, csrf_cookie, domain=hostname, path="/")


def _ensure_csrf_token(session, base_url):
    if (
        st.session_state.get("django_csrf_token")
        and st.session_state.get("django_csrf_cookie")
    ):
        return
    response = session.get(f"{base_url}/api/csrf/", timeout=15)
    response.raise_for_status()
    token_data = response.json()
    st.session_state["django_csrf_token"] = token_data["csrf_token"]
    st.session_state["django_csrf_cookie_name"] = token_data["csrf_cookie_name"]
    st.session_state["django_session_cookie_name"] = token_data["session_cookie_name"]
    _store_cookies(session)


def api_request(method, path, **kwargs):
    base_url = _base_url()
    session = requests.Session()
    try:
        _add_stored_cookies(session, base_url)

        headers = dict(kwargs.pop("headers", {}))
        if method.upper() not in {"GET", "HEAD", "OPTIONS"}:
            _ensure_csrf_token(session, base_url)
            headers.setdefault(
                "X-CSRFToken",
                st.session_state.get("django_csrf_cookie")
                or st.session_state["django_csrf_token"],
            )
            headers.setdefault("Referer", f"{base_url}/")

        response = session.request(
            method,
            f"{base_url}/{path.lstrip('/')}",
            headers=headers,
            timeout=kwargs.pop("timeout", 15),
            **kwargs,
        )
        _store_cookies(session)
        return response
    finally:
        session.close()


def clear_auth_state():
    for key in (
        "username",
        "is_admin",
        "django_session_id",
        "django_csrf_token",
        "django_csrf_cookie",
        "submitted_application",
        "selected_job_id",
        "history_username",
        "jobgenie_chat_conversation_id",
        "jobgenie_chat_open",
    ):
        st.session_state.pop(key, None)
