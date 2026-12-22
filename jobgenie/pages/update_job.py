
import streamlit as st
import requests
from datetime import date, datetime

from api_client import api_request

st.set_page_config(
    page_title="Update Job Notification | JOBGENIE",
    page_icon="💼",
    layout="wide"
)

# ---------------- ADMIN SESSION ----------------

username = st.session_state.get("username", "")

if not username or not st.session_state.get("is_admin"):
    st.warning("Please log in to access the admin panel.")
    st.stop()

job_id = st.session_state.get("selected_job_id") or st.query_params.get("job_id")

if not job_id:
    st.error("No job selected. Please select a job to update.")
    if st.button("Back to Manage Jobs"):
        st.switch_page("pages/show_jobs.py")
    st.stop()

# ---------------- PAGE HEADER ----------------

st.title("✏️ Update Job Notification")
st.write("Modify hiring criteria, deadlines, and job descriptions.")

# ---------------- NAVIGATION ----------------

col1, col2 = st.columns(2)

with col1:
    if st.button("⬅ Back to Manage Jobs", use_container_width=True):
        st.switch_page("pages/show_jobs.py")

with col2:
    if st.button("🏠 Admin Dashboard", use_container_width=True):
        st.switch_page("pages/admin_home.py")

st.divider()

# ---------------- FETCH EXISTING JOB ----------------

try:
    response = api_request("GET", f"/api/admin/jobs/{job_id}/")

    response.raise_for_status()
    data = response.json()

    job = data.get("job", data) if isinstance(data, dict) else {}

except requests.RequestException as e:
    st.error("Unable to fetch job details.")
    st.info("Check whether Django is running and the job details API exists.")
    st.caption(str(e))
    st.stop()

# ---------------- DATE CONVERSION ----------------

deadline_value = job.get("application_deadline")

if deadline_value:
    try:
        deadline_date = datetime.strptime(
            str(deadline_value)[:10], "%Y-%m-%d"
        ).date()
    except ValueError:
        deadline_date = date.today()
else:
    deadline_date = date.today()

# ---------------- UPDATE JOB FORM ----------------

st.subheader(f"Editing: {job.get('job_title', 'Job Notification')}")

with st.form("update_job_form"):

    st.markdown("### Basic Job Information")

    col1, col2 = st.columns(2)

    with col1:
        job_title = st.text_input(
            "Job Title",
            value=job.get("job_title", "")
        )

        company_name = st.text_input(
            "Company Name",
            value=job.get("company_name", "")
        )

        job_role = st.text_input(
            "Job Role",
            value=job.get("job_role", "")
        )

        employment_type = st.selectbox(
            "Employment Type",
            ["Full-Time", "Part-Time", "Internship"],
            index=(
                ["Full-Time", "Part-Time", "Internship"].index(
                    job.get("employment_type")
                )
                if job.get("employment_type") in
                ["Full-Time", "Part-Time", "Internship"]
                else 0
            )
        )

        experience_required = st.text_input(
            "Experience Required",
            value=job.get("experience_required", "")
        )

    with col2:
        job_location = st.text_input(
            "Job Location",
            value=job.get("job_location", "")
        )

        salary_package = st.text_input(
            "Salary / Package",
            value=job.get("salary_package", "")
        )

        number_of_openings = st.number_input(
            "Number of Openings",
            min_value=1,
            step=1,
            value=max(1, int(job.get("number_of_openings") or 1))
        )

        job_status = st.selectbox(
            "Job Status",
            ["Active", "Closed"],
            index=(
                ["Active", "Closed"].index(job.get("job_status"))
                if job.get("job_status") in ["Active", "Closed"]
                else 0
            )
        )

    st.divider()

    st.markdown("### Application Information")

    required_skills = st.text_input(
        "Required Skills",
        value=job.get("required_skills", "")
    )

    apply_link = st.text_input(
        "Apply Link",
        value=job.get("apply_link", "")
    )

    company_logo = st.text_input(
        "Company Logo / Banner URL",
        value=job.get("company_logo", "")
    )

    has_deadline = st.checkbox(
        "Set Application Deadline",
        value=bool(deadline_value)
    )

    if has_deadline:
        application_deadline = st.date_input(
            "Application Deadline",
            value=deadline_date
        )
    else:
        application_deadline = None

    job_description = st.text_area(
        "Job Description",
        value=job.get("job_description", ""),
        height=180
    )

    st.divider()

    submitted = st.form_submit_button(
        "💾 Save Changes",
        use_container_width=True,
        type="primary"
    )

# ---------------- SAVE UPDATED JOB ----------------

if submitted:

    if not all([
        job_title.strip(),
        company_name.strip(),
        job_role.strip(),
        experience_required.strip(),
        job_location.strip(),
        salary_package.strip(),
        required_skills.strip(),
        apply_link.strip(),
        job_description.strip()
    ]):
        st.error("Please fill in all required fields.")

    elif not apply_link.startswith(("http://", "https://")):
        st.error("Please enter a valid Apply Link.")

    else:

        updated_data = {
            "job_title": job_title,
            "company_name": company_name,
            "job_role": job_role,
            "employment_type": employment_type,
            "experience_required": experience_required,
            "job_location": job_location,
            "salary_package": salary_package,
            "number_of_openings": int(number_of_openings),
            "application_deadline": (
                application_deadline.isoformat()
                if application_deadline else None
            ),
            "job_status": job_status,
            "required_skills": required_skills,
            "apply_link": apply_link,
            "company_logo": company_logo,
            "job_description": job_description
        }

        try:
            update_response = api_request(
                "PUT",
                f"/api/admin/jobs/{job_id}/update/",
                json=updated_data,
            )

            update_response.raise_for_status()

            st.success("Job notification updated successfully! 🎉")

            st.session_state.pop("selected_job_id", None)

            st.switch_page("pages/show_jobs.py")

        except requests.RequestException as e:

            st.error("Unable to update job notification.")

            if e.response is not None:
                st.caption(
                    f"Server response: {e.response.text}"
                )
            else:
                st.caption(str(e))
