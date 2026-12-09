
import streamlit as st
import requests
import pandas as pd

DJANGO_BASE_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Saved Jobs | JobGenie",
    page_icon="⭐",
    layout="wide"
)

# ---------------- USER SESSION ----------------

username = st.session_state.get("username", "")

if not username:
    st.warning("Please log in to view your saved jobs.")
    st.stop()

# ---------------- NAVIGATION HEADER ----------------

st.title("⭐ Saved Jobs (Bookmarks)")
st.caption(f"Candidate: {username}")

col1, col2 = st.columns([3, 1])

with col1:
    if st.button("⬅ BACK TO JOB LISTINGS"):
        st.switch_page("pages/job_seeker_home.py")

with col2:
    if st.button("🚪 LOG OUT"):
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

# ---------------- FETCH SAVED JOBS ----------------

# Assumed API endpoint. Connect this to your actual Django URL/view.
try:
    response = requests.get(
        f"{DJANGO_BASE_URL}/api/saved-jobs/",
        params={"username": username},
        timeout=15
    )

    response.raise_for_status()
    data = response.json()

    if isinstance(data, dict):
        saved_entries = data.get("saved_entries", [])
    else:
        saved_entries = data

except requests.RequestException as e:
    st.error("Unable to load saved jobs.")
    st.info(
        "Check your Django server and confirm that "
        "the saved-jobs API endpoint exists."
    )
    st.caption(str(e))
    st.stop()

# ---------------- SAVED JOBS TABLE ----------------

st.subheader(
    f"Bookmarked Job Notifications ({len(saved_entries)})"
)

if not saved_entries:

    st.info(
        "You have not bookmarked any jobs yet. "
        "Browse jobs to save your favourite opportunities."
    )

    if st.button("Browse Jobs"):
        st.switch_page("pages/job_seeker_home.py")

else:

    for entry in saved_entries:

        # Saved entry information
        saved_id = entry.get("id")

        # Job information
        job = entry.get("job", {})

        job_id = job.get("id")
        job_title = job.get("job_title", "")
        company_name = job.get("company_name", "")
        company_logo = job.get("company_logo", "")
        job_role = job.get("job_role", "")
        job_location = job.get("job_location", "")
        employment_type = job.get("employment_type", "")
        salary_package = job.get("salary_package", "")
        job_status = job.get("job_status", "")
        apply_link = job.get("apply_link", "")

        with st.container(border=True):

            # Job title and company
            col1, col2 = st.columns([5, 1])

            with col1:
                st.markdown(f"### {job_title}")
                st.markdown(f"**{company_name}**")

            with col2:
                if company_logo:
                    st.image(company_logo, width=90)

            st.divider()

            # Job details
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.markdown("**Role & Location**")
                st.write(job_role)
                st.caption(job_location)

            with col2:
                st.markdown("**Employment Type**")
                st.write(employment_type)

            with col3:
                st.markdown("**Salary Package**")
                st.write(salary_package)

            with col4:
                st.markdown("**Status**")

                if job_status == "Active":
                    st.success(job_status)
                else:
                    st.error(job_status)

            st.divider()

            # ---------------- OPERATIONS ----------------

            c1, c2, c3 = st.columns(3)

            with c1:

                if st.button(
                    "View Details",
                    key=f"details_{saved_id}",
                    use_container_width=True
                ):
                    st.query_params["job_id"] = str(job_id)
                    st.switch_page("pages/job_details.py")

            with c2:

                if apply_link:

                    st.link_button(
                        "Apply Now",
                        apply_link,
                        use_container_width=True
                    )

            with c3:

                if st.button(
                    "🗑 Remove",
                    key=f"remove_{saved_id}",
                    use_container_width=True
                ):

                    try:
                        remove_response = requests.post(
                            f"{DJANGO_BASE_URL}/api/saved-jobs/{saved_id}/remove/",
                            json={"username": username},
                            timeout=15
                        )

                        remove_response.raise_for_status()

                        st.success("Job removed from saved jobs!")
                        st.rerun()

                    except requests.RequestException:
                        st.error("Unable to remove this saved job.")
