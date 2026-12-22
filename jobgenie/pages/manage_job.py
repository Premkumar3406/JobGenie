
import streamlit as st
import requests

from api_client import api_request
from streamlit_helpers import render_table

# ----------------------------------
# Configuration
# ----------------------------------

st.set_page_config(
    page_title="Job Details | Openings & Applicants",
    page_icon="💼",
    layout="wide"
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

.job-title {
    font-size: 32px;
    font-weight: 800;
    color: #172554;
}

.subtitle {
    color: #64748b;
    font-size: 16px;
}

.section-title {
    color: #172554;
    font-size: 23px;
    font-weight: 750;
    margin-top: 20px;
}

.stButton button {
    border-radius: 8px;
    font-weight: 600;
    min-height: 42px;
}

</style>
""", unsafe_allow_html=True)


# ----------------------------------
# Get Job ID
# ----------------------------------

if not st.session_state.get("username") or not st.session_state.get("is_admin"):
    st.warning("Please sign in with an administrator account.")
    st.stop()

job_id = st.session_state.get("selected_job_id") or st.query_params.get("job_id")

if not job_id:
    st.error("Job ID not found. Please select a job first.")
    st.stop()


# ----------------------------------
# Fetch Job Details
# ----------------------------------

try:
    response = api_request("GET", f"/api/jobs/{job_id}/")

    if response.status_code != 200:
        st.error("Unable to fetch job details.")
        st.stop()

    job = response.json()

except requests.exceptions.ConnectionError:
    st.error("Unable to connect to Django backend.")
    st.stop()

except requests.exceptions.RequestException as e:
    st.error(f"Error: {e}")
    st.stop()


# ----------------------------------
# Job Header
# ----------------------------------

st.markdown(
    f'<div class="job-title">{job.get("job_title", "")} - '
    f'{job.get("company_name", "")}</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Manage job details, additional openings, '
    'and candidate applications</div>',
    unsafe_allow_html=True
)

st.divider()


# ----------------------------------
# Navigation
# ----------------------------------

nav1, nav2, nav3 = st.columns(3)

with nav1:
    if st.button("✏️ EDIT THIS JOB", use_container_width=True):
        st.session_state["selected_job_id"] = job_id
        st.switch_page("pages/update_job.py")

with nav2:
    if st.button("📋 ALL POSTED JOBS", use_container_width=True):
        st.switch_page("pages/show_jobs.py")

with nav3:
    if st.button("🏠 ADMIN DASHBOARD", use_container_width=True):
        st.switch_page("pages/admin_home.py")


st.divider()


# ----------------------------------
# Candidate Applications
# ----------------------------------

applications = job.get("applications", [])

st.markdown(
    f'<div class="section-title">👥 Candidate Applications '
    f'for this Job ({len(applications)})</div>',
    unsafe_allow_html=True
)

if applications:
    render_table(
        ["Applicant", "Email", "Mobile", "Location", "Applied date", "Status"],
        [
            (
                app.get("customer", {}).get("username", "N/A"),
                app.get("applicant_email") or app.get("customer", {}).get("email", "N/A"),
                app.get("applicant_mobile") or app.get("customer", {}).get("mobile", "N/A"),
                app.get("applicant_address") or app.get("customer", {}).get("address", "N/A"),
                app.get("applied_at", "N/A"),
                app.get("status", "Pending"),
            )
            for app in applications
        ],
        [2, 2, 2, 2, 3, 1],
    )

else:

    st.info("No applications received for this job yet.")


st.divider()


# ----------------------------------
# Specialized Openings / Team Tracks
# ----------------------------------

st.markdown(
    '<div class="section-title">🚀 Specialized Openings / Team Tracks</div>',
    unsafe_allow_html=True
)

item_list = job.get("itemList", [])

if item_list:

    for index, item in enumerate(item_list):

        with st.container(border=True):

            col1, col2 = st.columns([1, 3])

            with col1:

                picture = item.get("picture", "")

                if picture:
                    st.image(picture, use_container_width=True)
                else:
                    st.caption("No image available")

            with col2:

                st.subheader(item.get("name", "N/A"))

                st.write(item.get("description", "N/A"))

                st.write(
                    f"**Base Package:** ₹{item.get('price', 0):,}"
                )

                remote = item.get("remote_friendly", False)

                st.write(
                    f"**Remote Friendly:** {'Yes' if remote else 'No'}"
                )

else:

    st.info(
        "No additional tracks added. You can add one below."
    )


st.divider()


# ----------------------------------
# Add New Team Track / Opening
# ----------------------------------

st.markdown(
    '<div class="section-title">➕ Add New Team Track / Opening</div>',
    unsafe_allow_html=True
)

with st.form("add_track_form"):

    name = st.text_input(
        "Track / Sub-Role Title",
        placeholder="e.g. Core API Team / Lead Track"
    )

    description = st.text_area(
        "Track Responsibilities & Requirements",
        placeholder="Describe track responsibilities...",
        height=120
    )

    price = st.number_input(
        "Starting Package / Budget (₹)",
        min_value=0,
        step=1000,
        value=900000
    )

    remote_friendly = st.checkbox(
        "Remote Work Permitted"
    )

    picture = st.text_input(
        "Track Image URL",
        value=job.get("company_logo", "")
    )

    submit_track = st.form_submit_button(
        "➕ Add Track / Opening",
        use_container_width=True
    )


# ----------------------------------
# Submit Track to Django
# ----------------------------------

if submit_track:

    if not name.strip() or not description.strip():
        st.error("Please fill in the track title and description.")

    elif not picture.strip():
        st.error("Please enter a track image URL.")

    else:

        track_data = {
            "name": name,
            "description": description,
            "price": price,
            "remote_friendly": remote_friendly,
            "picture": picture
        }

        try:

            add_response = api_request(
                "POST",
                f"/api/jobs/{job_id}/add-opening/",
                json=track_data,
            )

            if add_response.status_code in [200, 201]:
                st.success("Track / Opening added successfully!")
                st.rerun()

            else:
                st.error(
                    f"Failed to add track: {add_response.text}"
                )

        except requests.exceptions.RequestException as e:
            st.error(f"Unable to submit track: {e}")
