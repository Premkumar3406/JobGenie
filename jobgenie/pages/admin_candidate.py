
import streamlit as st
import requests
import pandas as pd

# ----------------------------------
# Page Configuration
# ----------------------------------

st.set_page_config(
    page_title="Candidate Profiles | JobGenie",
    page_icon="👥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

DJANGO_BASE_URL = "http://127.0.0.1:8000"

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

job_id = st.query_params.get("job_id")

job = None
applications = []


# ----------------------------------
# Fetch Candidate Applications
# ----------------------------------

try:

    if job_id:

        response = requests.get(
            f"{DJANGO_BASE_URL}/api/admin/candidates/?job_id={job_id}",
            timeout=10
        )

    else:

        response = requests.get(
            f"{DJANGO_BASE_URL}/api/admin/candidates/",
            timeout=10
        )

    if response.status_code == 200:

        data = response.json()

        job = data.get("job")
        applications = data.get("applications", [])

    else:

        st.error("Unable to fetch candidate profiles.")

except requests.exceptions.ConnectionError:

    st.error("Django server is not running. Please start the backend.")

except requests.exceptions.RequestException as e:

    st.error(f"Error fetching candidate profiles: {e}")


# ----------------------------------
# Dashboard Header
# ----------------------------------

header_col1, header_col2 = st.columns([4, 1])

with header_col1:

    st.markdown(
        '<p class="eyebrow">Jobgenie / Administration</p>',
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

    candidate_data = []

    for application in applications:

        customer = application.get("customer") or application.get("user") or {}

        job_details = application.get("job", {})

        candidate_name = application.get(
            "applicant_name"
        ) or customer.get("username", "N/A")

        candidate_email = application.get(
            "applicant_email"
        ) or customer.get("email", "N/A")

        candidate_mobile = application.get(
            "applicant_mobile"
        ) or customer.get("mobile", "N/A")

        candidate_address = application.get(
            "applicant_address"
        ) or customer.get("address", "N/A")

        candidate_data.append({

            "Candidate": candidate_name,

            "Contact": f"{candidate_email}\n{candidate_mobile}",

            "Address": candidate_address,

            "Applied for": (
                f'{job_details.get("job_title", "N/A")}\n'
                f'{job_details.get("company_name", "N/A")}'
            ),

            "Application date": application.get(
                "applied_at", "N/A"
            )

        })

    df = pd.DataFrame(candidate_data)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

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

    st.switch_page("pages/manage_jobs.py")
