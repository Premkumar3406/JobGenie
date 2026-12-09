
import streamlit as st
import requests
import pandas as pd

# ----------------------------------
# Configuration
# ----------------------------------

DJANGO_BASE_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Admin Dashboard | JobGenie",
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
    max-width: 1200px;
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

total_jobs = 0
active_jobs = 0
closed_jobs = 0
total_candidates = 0
recent_applications = []

try:
    response = requests.get(
        f"{DJANGO_BASE_URL}/api/admin-dashboard/",
        timeout=10
    )

    if response.status_code == 200:
        data = response.json()

        total_jobs = data.get("total_jobs", 0)
        active_jobs = data.get("active_jobs", 0)
        closed_jobs = data.get("closed_jobs", 0)
        total_candidates = data.get("total_candidates", 0)

        recent_applications = data.get(
            "recent_applications", []
        )

    else:
        st.warning("Unable to fetch dashboard information.")

except requests.exceptions.ConnectionError:
    st.error("Django server is not running. Please start the backend.")

except requests.exceptions.RequestException as e:
    st.error(f"Error fetching dashboard data: {e}")


# ----------------------------------
# Dashboard Header
# ----------------------------------

header_col1, header_col2 = st.columns([5, 1])

with header_col1:

    st.markdown(
        '<p class="eyebrow">Jobgenie / Administration</p>',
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
        st.session_state["logged_in"] = False
        st.switch_page("app.py")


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
        st.switch_page("add_job.py")

with action2:
    if st.button("📋 Manage posted jobs", use_container_width=True):
        st.switch_page("manage_jobs.py")

with action3:
    if st.button("👥 View candidate profiles", use_container_width=True):
        st.switch_page("admin_candidates.py")


st.divider()


# ----------------------------------
# Recent Applications
# ----------------------------------

st.markdown(
    '<div class="section-title">Recent applications</div>',
    unsafe_allow_html=True
)

if recent_applications:

    application_rows = []

    for application in recent_applications:

        candidate_name = application.get(
            "applicant_name",
            application.get("customer", {}).get("username", "N/A")
        )

        candidate_email = application.get(
            "applicant_email",
            application.get("customer", {}).get("email", "N/A")
        )

        candidate_mobile = application.get(
            "applicant_mobile",
            application.get("customer", {}).get("mobile", "N/A")
        )

        job_title = application.get(
            "job", {}
        ).get("job_title", "N/A")

        company_name = application.get(
            "job", {}
        ).get("company_name", "N/A")

        applied_at = application.get(
            "applied_at", "N/A"
        )

        application_rows.append({
            "Candidate": candidate_name,
            "Contact": f"{candidate_email}\n{candidate_mobile}",
            "Applied for": f"{job_title}\n{company_name}",
            "Application date": applied_at
        })

    df = pd.DataFrame(application_rows)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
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
    st.switch_page("admin_candidates.py")
