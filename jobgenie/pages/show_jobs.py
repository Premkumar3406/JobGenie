
import streamlit as st
import requests

from api_client import api_request, clear_auth_state

st.set_page_config(
    page_title="Manage Job Notifications | JOBGENIE",
    page_icon="💼",
    layout="wide"
)

# ---------------- ADMIN SESSION ----------------

username = st.session_state.get("username", "")

if not username or not st.session_state.get("is_admin"):
    st.warning("Please log in to access the admin panel.")
    st.stop()

# ---------------- PAGE HEADER ----------------

st.title("Manage Posted Job Notifications")

st.write(
    "Admin panel to view, update, delete, and inspect "
    "all posted job notifications."
)

# ---------------- NAVIGATION ----------------

col1, col2, col3 = st.columns(3)

with col1:
    if st.button("➕ POST NEW JOB", use_container_width=True):
        st.switch_page("pages/add_job.py")

with col2:
    if st.button("🏠 ADMIN DASHBOARD", use_container_width=True):
        st.switch_page("pages/admin_home.py")

with col3:
    if st.button("🚪 LOG OUT", use_container_width=True):
        try:
            response = api_request("POST", "/api/auth/logout/")
            response.raise_for_status()
            clear_auth_state()
            st.switch_page("landingpage.py")
        except requests.RequestException as error:
            st.error(f"Unable to sign out: {error}")

st.divider()

# ---------------- FETCH JOB LIST ----------------

try:
    response = api_request("GET", "/api/admin/jobs/")

    response.raise_for_status()
    data = response.json()

    if isinstance(data, dict):
        job_list = data.get("jobList", data.get("jobs", []))
    else:
        job_list = data

except requests.RequestException as e:
    st.error("Unable to fetch posted job notifications.")

    st.info(
        "Check whether Django is running and whether "
        "the admin jobs API endpoint exists."
    )

    st.caption(str(e))
    st.stop()

# ---------------- JOB TABLE ----------------

st.subheader(f"All Posted Jobs ({len(job_list)})")

if not job_list:

    st.info("No job notifications posted yet.")

    if st.button("Post the First Job"):
        st.switch_page("pages/add_job.py")

else:

    for job in job_list:

        job_id = job.get("id")

        job_title = job.get("job_title", "")
        company_name = job.get("company_name", "")
        company_logo = job.get("company_logo", "")
        job_role = job.get("job_role", "")
        required_skills = job.get("required_skills", "")
        job_location = job.get("job_location", "")
        employment_type = job.get("employment_type", "")
        experience_required = job.get("experience_required", "")
        number_of_openings = job.get("number_of_openings", 0)
        salary_package = job.get("salary_package", "")
        application_deadline = job.get("application_deadline") or "Ongoing"
        job_status = job.get("job_status", "")

        with st.container(border=True):

            # ---------------- JOB TITLE & LOGO ----------------

            col1, col2 = st.columns([5, 1])

            with col1:
                st.markdown(f"### {job_title}")
                st.write(company_name)

            with col2:
                if company_logo:
                    st.image(company_logo, width=70)
                else:
                    st.caption("No Logo")

            st.divider()

            # ---------------- JOB INFORMATION ----------------

            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.markdown("**Role & Skills**")
                st.write(job_role)
                st.caption(f"Skills: {required_skills[:45]}")

            with col2:
                st.markdown("**Location & Type**")
                st.write(job_location)
                st.write(employment_type)

            with col3:
                st.markdown("**Experience & Openings**")
                st.write(experience_required)

                opening_label = (
                    "opening" if number_of_openings == 1
                    else "openings"
                )

                st.write(
                    f"{number_of_openings} {opening_label}"
                )

            with col4:
                st.markdown("**Salary Package**")
                st.write(salary_package)

            col1, col2 = st.columns(2)

            with col1:
                st.caption(
                    f"Deadline: {application_deadline}"
                )

            with col2:
                st.caption(f"Status: {job_status}")

            st.divider()

            # ---------------- ADMIN OPERATIONS ----------------

            c1, c2, c3, c4 = st.columns(4)

            # UPDATE JOB
            with c1:

                if st.button(
                    "✏️ Update Job",
                    key=f"update_{job_id}",
                    use_container_width=True
                ):

                    st.session_state["selected_job_id"] = job_id

                    st.switch_page("pages/update_job.py")

            # DELETE JOB
            with c2:

                if st.button(
                    "🗑 Delete Job",
                    key=f"delete_{job_id}",
                    use_container_width=True
                ):

                    st.session_state["confirm_delete_job_id"] = job_id

            # VIEW APPLICANTS
            with c3:

                if st.button(
                    "👥 View Applicants",
                    key=f"applicants_{job_id}",
                    use_container_width=True
                ):

                    st.query_params["job_id"] = str(job_id)

                    st.switch_page("pages/admin_candidate.py")

            with c4:
                if st.button(
                    "🧩 Manage Openings",
                    key=f"openings_{job_id}",
                    use_container_width=True,
                ):
                    st.session_state["selected_job_id"] = job_id
                    st.switch_page("pages/manage_job.py")

            # ---------------- DELETE CONFIRMATION ----------------

            if st.session_state.get("confirm_delete_job_id") == job_id:

                st.warning(
                    f"Are you sure you want to delete {job_title}?"
                )

                yes_col, no_col = st.columns(2)

                with yes_col:

                    if st.button(
                        "Yes, Delete",
                        key=f"confirm_{job_id}",
                        type="primary"
                    ):

                        try:
                            delete_response = api_request(
                                "DELETE",
                                f"/api/admin/jobs/{job_id}/delete/",
                            )

                            delete_response.raise_for_status()

                            st.session_state.pop(
                                "confirm_delete_job_id",
                                None
                            )

                            st.success("Job deleted successfully!")
                            st.rerun()

                        except requests.RequestException:
                            st.error("Unable to delete this job.")

                with no_col:

                    if st.button(
                        "Cancel",
                        key=f"cancel_{job_id}"
                    ):

                        st.session_state.pop(
                            "confirm_delete_job_id",
                            None
                        )

                        st.rerun()
