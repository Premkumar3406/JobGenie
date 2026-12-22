
import streamlit as st
import requests

from api_client import api_request

# ----------------------------------
# Page Configuration
# ----------------------------------

st.set_page_config(
    page_title="Apply for Job | JOBGENIE",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ----------------------------------
# Custom CSS
# ----------------------------------

st.markdown("""
<style>

.block-container {
    max-width: 1100px;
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
    font-size: 35px;
    font-weight: 800;
}

.dashboard-welcome {
    color: #64748b;
    font-size: 16px;
}

div.stButton > button,
div.stFormSubmitButton > button {
    height: 45px;
    border-radius: 8px;
    font-weight: 600;
}

</style>
""", unsafe_allow_html=True)


# ----------------------------------
# Get Job Information
# ----------------------------------

job_id = st.session_state.get("selected_job_id") or st.query_params.get("job_id")
username = st.session_state.get("username", "")

if not job_id:
    st.error("Job ID not found. Please select a job.")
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

except requests.exceptions.RequestException as e:
    st.error(f"Unable to connect to Django: {e}")
    st.stop()

try:
    profile_response = api_request("GET", "/api/session/")
    profile_response.raise_for_status()
    profile = profile_response.json()
except requests.exceptions.RequestException as e:
    st.error(f"Unable to load your account details: {e}")
    st.stop()


# ----------------------------------
# Header
# ----------------------------------

header_col1, header_col2 = st.columns([4, 1])

with header_col1:

    st.markdown(
        '<p class="eyebrow">JOBGENIE / Job application</p>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="dashboard-title">Apply for {job.get("job_title", "")}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<p class="dashboard-welcome">'
        f'{job.get("company_name", "")} · '
        f'{job.get("job_location", "")}</p>',
        unsafe_allow_html=True
    )

with header_col2:

    if st.button("⬅ Back to jobs", use_container_width=True):
        st.switch_page("pages/job_seeker_home.py")


st.divider()


# ----------------------------------
# Application Form
# ----------------------------------

st.subheader("📝 Job Application Form")

with st.form("apply_job_form"):

    st.write("Please provide your details to submit your application.")

    applicant_name = st.text_input(
        "Full Name *",
        value=profile.get("username", ""),
        placeholder="Enter your full name"
    )

    applicant_email = st.text_input(
        "Email Address *",
        value=profile.get("email", ""),
        placeholder="Enter your email address"
    )

    applicant_mobile = st.text_input(
        "Mobile Number *",
        value=profile.get("mobile", ""),
        placeholder="Enter your mobile number"
    )
    applicant_resume = st.file_uploader(
        "Upload Resume (PDF, DOCX) *",
        type=["pdf", "docx"],
        help="Upload your resume in PDF or DOCX format (10 MB maximum)."
    )

    applicant_address = st.text_area(
        "Address *",
        value=profile.get("address", ""),
        placeholder="Enter your current address"
    )

    submit_application = st.form_submit_button(
        "🚀 Submit application",
        use_container_width=True
    )


# ----------------------------------
# Submit Application
# ----------------------------------

if submit_application:

    if applicant_email.strip() and "@" not in applicant_email:
        st.error("Please enter a valid email address.")

    elif not all([
        applicant_name.strip(),
        applicant_email.strip(),
        applicant_mobile.strip(),
        applicant_address.strip(),
        applicant_resume,
    ]):

        st.error("Please complete all required fields and upload your resume.")

    else:

        application_data = {
            "applicant_name": applicant_name,
            "applicant_email": applicant_email,
            "applicant_mobile": applicant_mobile,
            "applicant_address": applicant_address,
        }

        try:

            application_response = api_request(
                "POST",
                f"/api/jobs/{job_id}/apply/",
                data=application_data,
                files={
                    "resume": (
                        applicant_resume.name,
                        applicant_resume.getvalue(),
                        applicant_resume.type or "application/octet-stream",
                    )
                },
            )

            if application_response.status_code in [200, 201]:

                st.session_state["submitted_application"] = (
                    application_response.json()
                )

                st.session_state["username"] = username

                st.success("Application submitted successfully!")

                st.switch_page(
                    "pages/application_submitted.py"
                )

            else:

                st.error(
                    f"Application failed: {application_response.text}"
                )

        except requests.exceptions.RequestException as e:

            st.error(f"Unable to submit application: {e}")
