
import streamlit as st
import requests

from api_client import api_request
from streamlit_helpers import render_table

# ----------------------------------
# Page Configuration
# ----------------------------------

st.set_page_config(
    page_title="Candidate Profiles | JOBGENIE",
    page_icon="👥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ----------------------------------
# Custom CSS
# ----------------------------------

st.markdown("""
<style>

.block-container {
    max-width: 1200px;
    padding-top: 2rem;
}

.eyebrow {
    color: #2563eb;
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 1px;
}

.dashboard-title {
    color: #172554;
    font-size: 36px;
    font-weight: 800;
}

.dashboard-welcome {
    color: #64748b;
    font-size: 16px;
}

div.stButton > button {
    height: 45px;
    border-radius: 8px;
    font-weight: 600;
}

</style>
""", unsafe_allow_html=True)


# ----------------------------------
# Get Optional Job ID
# ----------------------------------

if not st.session_state.get("username") or not st.session_state.get("is_admin"):
    st.warning("Please sign in with an administrator account.")
    st.stop()

job_id = st.query_params.get("job_id")

job = None
applications = []


# ----------------------------------
# Fetch Candidate Applications
# ----------------------------------

try:

    if job_id:

        response = api_request(
            "GET",
            "/api/admin/candidates/",
            params={"job_id": job_id},
        )

    else:

        response = api_request("GET", "/api/admin/candidates/")

    response.raise_for_status()
    data = response.json()
    job = data.get("job")
    applications = data.get("applications", [])

except requests.exceptions.ConnectionError:

    st.error("Django server is not running. Please start the backend.")

except requests.exceptions.RequestException as e:

    st.error(f"Error fetching candidate profiles: {e}")
    st.stop()


# ----------------------------------
# Dashboard Header
# ----------------------------------

header_col1, header_col2 = st.columns([4, 1])

with header_col1:

    st.markdown(
        '<p class="eyebrow">JOBGENIE / Administration</p>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="dashboard-title">Candidate profiles</div>',
        unsafe_allow_html=True
    )

    if job:

        st.markdown(
            f'<p class="dashboard-welcome">'
            f'Applicants for <strong>{job.get("job_title", "")}</strong> '
            f'at {job.get("company_name", "")}.</p>',
            unsafe_allow_html=True
        )

    else:

        st.markdown(
            '<p class="dashboard-welcome">'
            'Candidates who have applied for posted jobs.</p>',
            unsafe_allow_html=True
        )


with header_col2:

    if st.button("🏠 Admin dashboard", use_container_width=True):

        st.switch_page("pages/admin_home.py")


st.divider()


# ----------------------------------
# Candidate Profiles Table
# ----------------------------------

st.subheader("👥 Candidate Applications")

if applications:
    render_table(
        ["Candidate", "Contact", "Address", "Applied for","Resume", "Application date"],
        [
            (
                application.get("applicant_name")
                or application.get("customer", {}).get("username", "N/A"),
                (
                    f"{application.get('applicant_email') or application.get('customer', {}).get('email', 'N/A')}\n"
                    f"{application.get('applicant_mobile') or application.get('customer', {}).get('mobile', 'N/A')}"
                ),
                application.get("applicant_address")
                or application.get("customer", {}).get("address", "N/A"),
                (
                    f"{application.get('job', {}).get('job_title', 'N/A')}\n"
                    f"{application.get('job', {}).get('company_name', 'N/A')}"
                ),
                "Available" if application.get("resume_url") else "Not provided",
                application.get("applied_at", "N/A"),
            )
            for application in applications
        ],
        [2, 2, 2, 3, 2],
    )
    for application in applications:
        if not application.get("resume_url"):
            continue
        candidate_name = (
            application.get("applicant_name")
            or application.get("customer", {}).get("username", "Candidate")
        )
        with st.expander(f"Resume: {candidate_name}"):
            if st.button(
                "Prepare resume download",
                key=f"prepare_resume_{application['id']}",
            ):
                try:
                    resume_response = api_request(
                        "GET",
                        application["resume_url"],
                    )
                    resume_response.raise_for_status()
                    st.download_button(
                        "Download resume",
                        data=resume_response.content,
                        file_name=application.get("resume_name") or "resume",
                        mime=resume_response.headers.get(
                            "Content-Type",
                            "application/octet-stream",
                        ),
                        key=f"download_resume_{application['id']}",
                    )
                except requests.exceptions.RequestException as e:
                    st.error(f"Unable to download resume: {e}")

else:

    if job:

        st.info(
            "No candidates have applied for this job yet."
        )

    else:

        st.info(
            "No candidates have applied for any jobs yet."
        )


st.divider()


# ----------------------------------
# Admin Navigation
# ----------------------------------

if st.button("📋 Manage posted jobs"):

    st.switch_page("pages/show_jobs.py")
