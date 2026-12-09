
import streamlit as st
import requests
import pandas as pd

# ----------------------------------
# Page Configuration
# ----------------------------------

st.set_page_config(
    page_title="My Applications | JobGenie",
    page_icon="📋",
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

    response = requests.get(
        f"{DJANGO_BASE_URL}/api/applications/{username}/",
        timeout=10
    )

    if response.status_code == 200:

        data = response.json()

        applications = data.get("applications", data if isinstance(data, list) else [])

    else:
        st.error("Unable to fetch your applications.")

except requests.exceptions.ConnectionError:
    st.error("Django server is not running. Please start the backend.")

except requests.exceptions.RequestException as e:
    st.error(f"Error fetching applications: {e}")


# ----------------------------------
# Dashboard Header
# ----------------------------------

header_col1, header_col2 = st.columns([4, 1])

with header_col1:

    st.markdown(
        '<p class="eyebrow">Jobgenie / Job seeker</p>',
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

    application_data = []

    for application in applications:

        job = application.get("job", {})

        application_data.append({

            "Job": job.get("job_title", "N/A"),

            "Company": job.get("company_name", "N/A"),

            "Location": job.get("job_location", "N/A"),

            "Applied": application.get(
                "applied_at",
                "N/A"
            )[:10]

        })

    df = pd.DataFrame(application_data)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

else:

    st.info("You have not applied for any jobs yet.")
