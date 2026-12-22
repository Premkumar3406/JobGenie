
import streamlit as st
import requests
from datetime import date

from api_client import api_request

# -------------------------------
# Configuration
# -------------------------------

st.set_page_config(
    page_title="Post Job Notification | JOBGENIE",
    page_icon="💼",
    layout="wide"
)

# -------------------------------
# Custom CSS
# -------------------------------

st.markdown("""
<style>
.main {
    background-color: #f5f7fb;
}

.title {
    font-size: 34px;
    font-weight: 800;
    color: #1e293b;
}

.subtitle {
    color: #64748b;
    font-size: 16px;
    margin-bottom: 25px;
}

.stButton button {
    background-color: #2563eb;
    color: white;
    border-radius: 8px;
    height: 45px;
    font-weight: bold;
    width: 100%;
}

.stButton button:hover {
    background-color: #1d4ed8;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# -------------------------------
# Page Heading
# -------------------------------

st.markdown(
    '<div class="title">💼 Post New Job Notification</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Fill in all details to publish a new job opportunity for candidates.</div>',
    unsafe_allow_html=True
)

st.divider()

if not st.session_state.get("username") or not st.session_state.get("is_admin"):
    st.warning("Please sign in with an administrator account.")
    st.stop()

# -------------------------------
# Job Notification Form
# -------------------------------

with st.form("post_job_form"):

    st.subheader("🏢 Company & Job Information")

    col1, col2 = st.columns(2)

    with col1:
        job_title = st.text_input(
            "Job Title *",
            placeholder="e.g. Senior Python Developer"
        )

        company_name = st.text_input(
            "Company Name *",
            placeholder="e.g. Infosys, Wipro, TCS"
        )

        job_role = st.text_input(
            "Job Role *",
            placeholder="e.g. Backend Developer / Cloud Engineer"
        )

        employment_type = st.selectbox(
            "Employment Type *",
            ["Full-Time", "Part-Time", "Internship"]
        )

        experience_required = st.text_input(
            "Experience Required *",
            placeholder="e.g. 0-2 years, Fresher, 3+ years"
        )

        job_location = st.text_input(
            "Job Location *",
            placeholder="e.g. Bangalore, Remote, Hyderabad"
        )

    with col2:

        salary_package = st.text_input(
            "Salary / Package *",
            placeholder="e.g. ₹8,00,000 - ₹12,00,000 / year"
        )

        number_of_openings = st.number_input(
            "Number of Openings *",
            min_value=1,
            value=1,
            step=1
        )

        application_deadline = st.date_input(
            "Application Deadline *",
            min_value=date.today()
        )

        job_status = st.selectbox(
            "Job Status *",
            ["Active", "Closed"]
        )

        required_skills = st.text_input(
            "Required Skills *",
            placeholder="Python, Django, REST APIs, SQL, Docker"
        )

        apply_link = st.text_input(
            "Apply Link *",
            placeholder="https://careers.company.com/apply"
        )

    st.divider()

    st.subheader("🖼️ Company Branding")

    company_logo = st.text_input(
        "Company Logo / Banner URL",
        value="https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=400&q=80"
    )

    st.divider()

    st.subheader("📝 Job Description")

    job_description = st.text_area(
        "Job Description *",
        placeholder="Detail the responsibilities, qualifications, and day-to-day duties...",
        height=150
    )

    st.caption("* All fields except Company Logo / Banner URL are mandatory.")

    submit = st.form_submit_button("🚀 Post Job Notification")

# -------------------------------
# Form Submission
# -------------------------------

if submit:

    if not all([
        job_title,
        company_name,
        job_role,
        experience_required,
        job_location,
        salary_package,
        required_skills,
        apply_link,
        job_description
    ]):
        st.error("Please fill in all required fields.")

    else:

        job_data = {
            "job_title": job_title,
            "company_name": company_name,
            "job_role": job_role,
            "employment_type": employment_type,
            "experience_required": experience_required,
            "job_location": job_location,
            "salary_package": salary_package,
            "number_of_openings": number_of_openings,
            "application_deadline": application_deadline.isoformat(),
            "job_status": job_status,
            "required_skills": required_skills,
            "apply_link": apply_link,
            "company_logo": company_logo,
            "job_description": job_description
        }

        try:
            response = api_request(
                "POST",
                "/api/admin/jobs/create/",
                json=job_data,
            )

            if response.status_code == 201:
                st.success("✅ Job notification posted successfully!")
                st.balloons()
                st.switch_page("pages/show_jobs.py")

            else:
                st.error(f"Failed to post job: {response.text}")

        except requests.exceptions.ConnectionError:
            st.error("Unable to connect to Django server. Start your Django backend.")

        except requests.exceptions.RequestException as e:
            st.error(f"Request error: {e}")

# -------------------------------
# Dashboard Navigation
# -------------------------------

st.divider()

if st.button("⬅ Back to Admin Dashboard"):
    st.switch_page("pages/admin_home.py")
