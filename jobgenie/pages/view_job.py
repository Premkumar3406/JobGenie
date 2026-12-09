
import streamlit as st
import requests
from datetime import datetime

DJANGO_BASE_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Job Details | JobGenie",
    page_icon="💼",
    layout="wide"
)

# ---------------- USER SESSION ----------------

username = st.session_state.get("username", "")

if not username:
    st.warning("Please log in to view job details.")
    st.stop()

# ---------------- GET JOB ID ----------------

job_id = st.session_state.get("selected_job_id")

if not job_id:
    job_id = st.query_params.get("job_id")

if not job_id:
    st.error("No job selected.")
    st.stop()

# ---------------- NAVIGATION ----------------

col1, col2, col3, col4 = st.columns(4)

with col1:
    if st.button("⬅ BACK TO JOBS", use_container_width=True):
        st.switch_page("pages/show_jobs.py")

with col2:
    if st.button("⭐ SAVED JOBS", use_container_width=True):
        st.switch_page("pages/saved_jobs.py")

with col3:
    if st.button("📋 MY APPLICATIONS", use_container_width=True):
        st.switch_page("pages/my_applications.py")

with col4:
    if st.button("🚪 LOG OUT", use_container_width=True):
        try:
            requests.post(
                f"{DJANGO_BASE_URL}/api/logout/",
                timeout=10
            )
        except requests.RequestException:
            pass

        st.session_state.clear()
        st.switch_page("app.py")

st.divider()

# ---------------- FETCH JOB DETAILS ----------------

try:
    response = requests.get(
        f"{DJANGO_BASE_URL}/api/jobs/{job_id}/",
        timeout=15
    )

    response.raise_for_status()
    data = response.json()

    job = data.get("job", data) if isinstance(data, dict) else {}

    is_applied = data.get("is_applied", False) if isinstance(data, dict) else False
    is_saved = data.get("is_saved", False) if isinstance(data, dict) else False

except requests.RequestException as e:
    st.error("Unable to fetch job details.")
    st.info("Check whether Django is running and the job details API exists.")
    st.caption(str(e))
    st.stop()

# ---------------- JOB HEADER ----------------

st.title("💼 Job Details")

col1, col2 = st.columns([1, 5])

with col1:
    company_logo = job.get("company_logo", "")

    if company_logo:
        st.image(company_logo, width=100)
    else:
        st.markdown("### 🏢")

with col2:
    st.subheader(job.get("job_title", "Job Title"))
    st.markdown(f"**{job.get('company_name', 'Company')}**")

    status = job.get("job_status", "")

    if status == "Active":
        st.success("🟢 Active")
    else:
        st.warning(f"Status: {status}")

    st.caption(f"Employment Type: {job.get('employment_type', '')}")

st.divider()

# ---------------- JOB INFORMATION ----------------

st.subheader("📌 Job Information")

col1, col2 = st.columns(2)

with col1:
    st.markdown("**Job Role**")
    st.write(job.get("job_role", "Not specified"))

    st.markdown("**Company Name**")
    st.write(job.get("company_name", "Not specified"))

    st.markdown("**Job Location**")
    st.write(job.get("job_location", "Not specified"))

    st.markdown("**Employment Type**")
    st.write(job.get("employment_type", "Not specified"))

    st.markdown("**Salary / Package**")
    st.write(job.get("salary_package", "Not specified"))

with col2:
    st.markdown("**Experience Required**")
    st.write(job.get("experience_required", "Not specified"))

    st.markdown("**Required Skills**")
    st.write(job.get("required_skills", "Not specified"))

    st.markdown("**Number of Openings**")
    openings = int(job.get("number_of_openings") or 0)
    st.write(f"{openings} opening(s)")

    st.markdown("**Application Deadline**")
    st.write(job.get("application_deadline") or "Ongoing / Rolling")

    st.markdown("**Job Posted Date**")
    posted_date = job.get("posted_date")

    if posted_date:
        try:
            formatted_date = datetime.strptime(
                str(posted_date)[:10], "%Y-%m-%d"
            ).strftime("%B %d, %Y")
        except ValueError:
            formatted_date = posted_date
    else:
        formatted_date = "Not available"

    st.write(formatted_date)

st.divider()

# ---------------- APPLY LINK ----------------

st.subheader("🔗 Official Apply Link")

apply_link = job.get("apply_link", "")

if apply_link and apply_link != "#":
    st.link_button(
        "Visit Company Application Portal ↗",
        apply_link,
        use_container_width=True
    )
else:
    st.info("Application link is not available.")

st.divider()

# ---------------- JOB DESCRIPTION ----------------

st.subheader("📄 Full Job Description")

st.markdown(
    f"""
    <div style="
        background-color: #f1f5f9;
        padding: 20px;
        border-radius: 10px;
        border: 1px solid #cbd5e1;
        line-height: 1.7;
        white-space: pre-wrap;
        color: #1e293b;
    ">
    {job.get('job_description', 'No description available.')}
    </div>
    """,
    unsafe_allow_html=True
)

st.divider()

# ---------------- APPLY / BOOKMARK ACTIONS ----------------

st.subheader("🚀 Application Actions")

col1, col2 = st.columns(2)

with col1:

    if is_applied:
        st.success("✅ Already Applied")
    else:
        if st.button("Apply for This Job", use_container_width=True):

            try:
                apply_response = requests.post(
                    f"{DJANGO_BASE_URL}/api/jobs/{job_id}/apply/",
                    timeout=15
                )

                apply_response.raise_for_status()

                st.success("Application submitted successfully!")
                st.rerun()

            except requests.RequestException as e:
                st.error("Unable to submit application.")
                st.caption(str(e))

with col2:

    if is_saved:
        st.success("⭐ Bookmarked in Saved Jobs")
    else:
        if st.button("⭐ Save / Bookmark Job", use_container_width=True):

            try:
                save_response = requests.post(
                    f"{DJANGO_BASE_URL}/api/jobs/{job_id}/save/",
                    timeout=15
                )

                save_response.raise_for_status()

                st.success("Job saved successfully!")
                st.rerun()

            except requests.RequestException as e:
                st.error("Unable to save this job.")
                st.caption(str(e))
