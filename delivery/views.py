from urllib.parse import urlencode

from django.conf import settings
from django.shortcuts import redirect


def _streamlit_page(page="", **query):
    base_url = settings.JOBGENIE_STREAMLIT_URL.rstrip("/")
    page_path = f"/{page.lstrip('/')}" if page else "/"
    query_string = urlencode({
        key: value for key, value in query.items() if value is not None
    })
    url = f"{base_url}{page_path}"
    if query_string:
        url = f"{url}?{query_string}"
    return redirect(url)


def index(request):
    return _streamlit_page()


def open_signup(request):
    return _streamlit_page("signup")


def signup(request):
    return open_signup(request)


def open_signin(request):
    return _streamlit_page("signin")


def signin(request):
    return open_signin(request)


def signout(request):
    return _streamlit_page()


def open_add_job(request):
    return _streamlit_page("add_job")


def add_job(request):
    return open_add_job(request)


def admin_home(request):
    return _streamlit_page("admin_home")


def show_job(request):
    return _streamlit_page("show_jobs")


def admin_candidates(request, job_id=None):
    return _streamlit_page("admin_candidate", job_id=job_id)


def open_update_job(request, job_id):
    return _streamlit_page("update_job", job_id=job_id)


def update_job(request, job_id):
    return open_update_job(request, job_id)


def delete_job(request, job_id):
    return show_job(request)


def job_seeker_home(request, username):
    return _streamlit_page("job_seeker_home")


def job_details(request, job_id, username):
    return _streamlit_page("view_job", job_id=job_id)


def save_job(request, job_id, username):
    return _streamlit_page("saved_jobs")


def saved_jobs(request, username):
    return _streamlit_page("saved_jobs")


def remove_saved_job(request, saved_id, username):
    return _streamlit_page("saved_jobs")


def apply_job(request, job_id, username):
    return _streamlit_page("apply_job", job_id=job_id)


def application_history(request, username):
    return _streamlit_page("application_history")
