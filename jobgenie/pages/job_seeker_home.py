
import streamlit as st
import requests
import pandas as pd

DJANGO_BASE_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Job Seeker Dashboard | JobGenie",
    page_icon="💼",
    layout="wide"
)

# ---------------- SESSION DATA ----------------

username = st.session_state.get("username", "")

if not username:
    st.warning("Please log in to access your dashboard.")
    st.stop()

st.title(f"Welcome, {username}!")
st.caption("Explore live job alerts and track your career opportunities")

# ---------------- NAVIGATION ----------------

col1, col2, col3 = st.columns(3)

with col1:
    if st.button("⭐ SAVED JOBS", use_container_width=True):
        st.switch_page("pages/saved_jobs.py")

with col2:
    if st.button("📋 MY APPLICATIONS", use_container_width=True):
        st.switch_page("pages/application_history.py")

with col3:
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

# ---------------- SEARCH AND FILTER ----------------

st.subheader("Search & Filter Job Notifications")

with st.form("job_search_form"):

    col1, col2 = st.columns(2)

    with col1:
        q = st.text_input(
            "Search Title / Company",
            placeholder="e.g. Python, Infosys, Frontend..."
        )

        location = st.text_input(
            "Location",
            placeholder="e.g. Bangalore, Remote, Pune..."
        )

    with col2:
        skills = st.text_input(
            "Required Skills",
            placeholder="e.g. Django, SQL, React..."
        )

        experience = st.text_input(
            "Experience",
            placeholder="e.g. 0-2 years, 3+ years..."
        )

    employment_type = st.selectbox(
        "Employment Type",
        ["All", "Full-Time", "Part-Time", "Internship"]
    )

    search_clicked = st.form_submit_button(
        "🔍 Search Jobs",
        use_container_width=True
    )

# ---------------- FETCH JOBS ----------------

params = {
    "q": q,
    "location": location,
    "skills": skills,
    "experience": experience,
    "employment_type": employment_type
}

# The endpoint below is an assumed API route.
# It must be created in your Django backend.
try:
    response = requests.get(
        f"{DJANGO_BASE_URL}/api/jobs/",
        params=params,
        timeout=15
    )
    response.raise_for_status()

    data = response.json()

    if isinstance(data, dict):
        jobs = data.get("jobs", [])
        saved_job_ids = data.get("saved_job_ids", [])
        applied_job_ids = data.get("applied_job_ids", [])
    else:
        jobs = data
        saved_job_ids = []
        applied_job_ids = []

except requests.RequestException as e:
    st.error("Unable to connect to Django backend.")
    st.info(
        "Check whether your Django server is running "
        "and whether the jobs API endpoint exists."
    )
    st.caption(str(e))
    st.stop()

# ---------------- JOB NOTIFICATIONS ----------------

st.subheader(f"Latest Job Notifications ({len(jobs)})")

if not jobs:
    st.info(
        "No job notifications matched your criteria. "
        "Try adjusting your search filters."
    )

else:

    for job in jobs:

        job_id = job.get("id")

        job_title = job.get("job_title", "")
        company_name = job.get("company_name", "")
        company_logo = job.get("company_logo", "")
        job_role = job.get("job_role", "")
        required_skills = job.get("required_skills", "")
        job_location = job.get("job_location", "")
        employment = job.get("employment_type", "")
        experience_required = job.get("experience_required", "")
        salary_package = job.get("salary_package", "")
        deadline = job.get("application_deadline") or "Ongoing"
        status = job.get("job_status", "")

        is_saved = job_id in saved_job_ids
        is_applied = job_id in applied_job_ids

        with st.container(border=True):

            # Job heading and logo
            col1, col2 = st.columns([5, 1])

            with col1:
                st.markdown(f"### {job_title}")
                st.markdown(f"**{company_name}**")

            with col2:
                if company_logo:
                    st.image(company_logo, width=90)

            st.divider()

            # Job information
            col1, col2, col3 = st.columns(3)

            with col1:
                st.markdown("**Role & Skills**")
                st.write(job_role)
                st.caption(f"Skills: {required_skills[:45]}")

            with col2:
                st.markdown("**Location & Type**")
                st.write(job_location)
                st.write(f"Employment: {employment}")

            with col3:
                st.markdown("**Experience & Salary**")
                st.write(experience_required)
                st.write(f"Salary: {salary_package}")

            col1, col2 = st.columns(2)

            with col1:
                st.caption(f"Application Deadline: {deadline}")

            with col2:
                st.caption(f"Job Status: {status}")

            st.divider()

            # ---------------- OPERATIONS ----------------

            c1, c2, c3 = st.columns(3)

            with c1:
                if st.button(
                    "View Details",
                    key=f"details_{job_id}",
                    use_container_width=True
                ):
                    st.query_params["job_id"] = str(job_id)
                    st.switch_page("pages/job_details.py")

            with c2:

                if is_saved:
                    st.success("⭐ Saved")

                else:
                    if st.button(
                        "⭐ Save Job",
                        key=f"save_{job_id}",
                        use_container_width=True
                    ):
                        try:
                            result = requests.post(
                                f"{DJANGO_BASE_URL}/api/jobs/{job_id}/save/",
                                json={"username": username},
                                timeout=15
                            )
                            result.raise_for_status()
                            st.success("Job saved successfully!")
                            st.rerun()

                        except requests.RequestException:
                            st.error("Unable to save job.")

            with c3:

                if is_applied:
                    st.info("You already applied for this job")

                elif status != "Active":
                    st.error("Applications closed")

                else:
                    if st.button(
                        "Apply Now",
                        key=f"apply_{job_id}",
                        use_container_width=True
                    ):
                        st.session_state["selected_job_id"] = job_id
                        st.switch_page("pages/apply_job.py")
