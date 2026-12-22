
import streamlit as st
import requests

from api_client import api_request, clear_auth_state
from chatbot_component import render_chatbot_launcher
from job_listing_component import render_job_notifications
from streamlit_helpers import render_table

# ----------------------------------
# Configuration
# ----------------------------------

st.set_page_config(
    page_title="Admin Dashboard | JOBGENIE",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ----------------------------------
# Custom CSS
# ----------------------------------

st.markdown("""
<style>

.main {
    background-color: #f8fafc;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1440px;
}

.eyebrow {
    color: #2563eb;
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 1px;
}

.dashboard-title {
    color: #172554;
    font-size: 38px;
    font-weight: 800;
    margin-bottom: 5px;
}

.dashboard-welcome {
    color: #64748b;
    font-size: 16px;
}

.stat-card {
    background: white;
    padding: 25px;
    border-radius: 12px;
    border: 1px solid #e2e8f0;
    box-shadow: 0px 3px 10px rgba(0,0,0,0.04);
    text-align: center;
}

.stat-value {
    font-size: 32px;
    font-weight: 800;
    color: #2563eb;
}

.stat-label {
    color: #64748b;
    font-size: 15px;
    font-weight: 600;
}

.section-title {
    color: #172554;
    font-size: 24px;
    font-weight: 750;
}

div.stButton > button {
    border-radius: 8px;
    height: 45px;
    font-weight: 600;
}

</style>
""", unsafe_allow_html=True)


# ----------------------------------
# Fetch Dashboard Data from Django
# ----------------------------------

if not st.session_state.get("username") or not st.session_state.get("is_admin"):
    st.warning("Please sign in with an administrator account.")
    st.stop()

total_jobs = 0
active_jobs = 0
closed_jobs = 0
total_candidates = 0
recent_applications = []
job_list = []

try:
    response = api_request("GET", "/api/admin-dashboard/")
    response.raise_for_status()
    data = response.json()
    total_jobs = data.get("total_jobs", 0)
    active_jobs = data.get("active_jobs", 0)
    closed_jobs = data.get("closed_jobs", 0)
    total_candidates = data.get("total_candidates", 0)
    recent_applications = data.get("recent_applications", [])
    jobs_response = api_request("GET", "/api/admin/jobs/")
    jobs_response.raise_for_status()
    job_list = jobs_response.json().get("jobList", [])
except requests.RequestException as e:
    st.error(f"Error fetching dashboard data: {e}")
    st.stop()


# ----------------------------------
# Dashboard Header
# ----------------------------------

header_col1, header_col2 = st.columns([5, 1])

with header_col1:

    st.markdown(
        '<p class="eyebrow">JOBGENIE / Administration</p>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="dashboard-title">Hiring dashboard</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<p class="dashboard-welcome">'
        'Welcome, <b>admin</b>. Manage job notifications and candidates.'
        '</p>',
        unsafe_allow_html=True
    )

with header_col2:

    if st.button("Logout", use_container_width=True):
        try:
            response = api_request("POST", "/api/auth/logout/")
            response.raise_for_status()
            clear_auth_state()
            st.switch_page("landingpage.py")
        except requests.RequestException as error:
            st.error(f"Unable to sign out: {error}")


st.divider()


# ----------------------------------
# Hiring Summary Statistics
# ----------------------------------

st.markdown("### Hiring Summary")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-value">{total_jobs}</div>
        <div class="stat-label">Total Jobs</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-value">{active_jobs}</div>
        <div class="stat-label">Active Jobs</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-value">{closed_jobs}</div>
        <div class="stat-label">Closed Jobs</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-value">{total_candidates}</div>
        <div class="stat-label">Candidates</div>
    </div>
    """, unsafe_allow_html=True)


st.divider()


# ----------------------------------
# Admin Dashboard Actions
# ----------------------------------

st.markdown("### Dashboard Actions")

action1, action2, action3 = st.columns(3)

with action1:
    if st.button("➕ Post a new job", use_container_width=True):
        st.switch_page("pages/add_job.py")

with action2:
    if st.button("📋 Manage posted jobs", use_container_width=True):
        st.switch_page("pages/show_jobs.py")

with action3:
    if st.button("👥 View candidate profiles", use_container_width=True):
        st.switch_page("pages/admin_candidate.py")

st.divider()


# ----------------------------------
# Latest Job Notifications
# ----------------------------------

render_job_notifications(job_list, role="admin")


st.divider()


# ----------------------------------
# Recent Applications
# ----------------------------------

st.markdown(
    '<div class="section-title">Recent applications</div>',
    unsafe_allow_html=True
)

if recent_applications:
    render_table(
        ["Candidate", "Contact", "Applied for", "Application date"],
        [
            (
                application.get("applicant_name")
                or application.get("customer", {}).get("username", "N/A"),
                (
                    f"{application.get('applicant_email') or application.get('customer', {}).get('email', 'N/A')}\n"
                    f"{application.get('applicant_mobile') or application.get('customer', {}).get('mobile', 'N/A')}"
                ),
                (
                    f"{application.get('job', {}).get('job_title', 'N/A')}\n"
                    f"{application.get('job', {}).get('company_name', 'N/A')}"
                ),
                application.get("applied_at", "N/A"),
            )
            for application in recent_applications
        ],
        [2, 3, 3, 2],
    )

else:

    st.info(
        "No applications received yet. "
        "Submitted applications will appear here."
    )


# ----------------------------------
# View All Candidate Profiles
# ----------------------------------

if st.button("View all candidate profiles"):
    st.switch_page("pages/admin_candidate.py")

render_chatbot_launcher()
