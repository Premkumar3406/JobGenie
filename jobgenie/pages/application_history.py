
import streamlit as st
import requests

from api_client import api_request
from streamlit_helpers import render_table

# ----------------------------------
# Page Configuration
# ----------------------------------

st.set_page_config(
    page_title="My Applications | JOBGENIE",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ----------------------------------
# Custom CSS
# ----------------------------------

st.markdown("""
<style>

.block-container {
    max-width: 1150px;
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
# Get Username
# ----------------------------------

username = st.session_state.get(
    "username",
    st.session_state.get("history_username", "")
)

if not username:
    st.error("Username not found. Please log in again.")
    st.stop()


# ----------------------------------
# Fetch Application History
# ----------------------------------

applications = []

try:

    response = api_request("GET", "/api/applications/")
    response.raise_for_status()
    applications = response.json().get("applications", [])

except requests.exceptions.ConnectionError:
    st.error("Django server is not running. Please start the backend.")

except requests.exceptions.RequestException as e:
    st.error(f"Error fetching applications: {e}")
    st.stop()


# ----------------------------------
# Dashboard Header
# ----------------------------------

header_col1, header_col2 = st.columns([4, 1])

with header_col1:

    st.markdown(
        '<p class="eyebrow">JOBGENIE / Job seeker</p>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="dashboard-title">My Applications</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<p class="dashboard-welcome">'
        f'Applications submitted by <strong>{username}</strong>.</p>',
        unsafe_allow_html=True
    )

with header_col2:

    if st.button("⬅ Back to jobs", use_container_width=True):
        st.switch_page("pages/job_seeker_home.py")


st.divider()


# ----------------------------------
# Applications Table
# ----------------------------------

st.subheader("📋 Application History")

if applications:
    render_table(
        ["Job", "Company", "Location", "Resume", "Applied"],
        [
            (
                application.get("job", {}).get("job_title", "N/A"),
                application.get("job", {}).get("company_name", "N/A"),
                application.get("job", {}).get("job_location", "N/A"),
                "Available" if application.get("resume_url") else "Not provided",
                application.get("applied_at", "N/A")[:10],
            )
            for application in applications
        ],
        [3, 3, 2, 1],
    )
    for application in applications:
        if not application.get("resume_url"):
            continue
        job_title = application.get("job", {}).get("job_title", "Application")
        with st.expander(f"Resume: {job_title}"):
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

    st.info("You have not applied for any jobs yet.")
