from datetime import date

import requests
import streamlit as st

from api_client import api_request


JOB_LIST_CSS = """
<style>
.job-list-header {
    min-height: 3rem;
    display: flex;
    align-items: center;
    padding: .5rem .65rem;
    border-right: 1px solid rgba(255,255,255,.2);
    background: #2d55bd;
    color: #fff;
    font-size: .82rem;
    font-weight: 700;
    line-height: 1.2;
}

div.st-key-job_listing_header [data-testid="stHorizontalBlock"] {
    gap: 0 !important;
}

div.st-key-job_listing_header [data-testid="stMarkdownContainer"] {
    padding: 0 !important;
}

@media (max-width: 900px) {
    .job-list-header {
        font-size: .68rem;
        padding: .35rem;
    }

    .job-listing-cell {
        font-size: .74rem;
    }
}
</style>
"""

JOB_COLUMN_WIDTHS = [1.4, 0.9, 2.4, 1.25, 1.4, 1.35, 1.1]
JOB_COLUMN_HEADERS = (
    "Job Title & Company",
    "Logo",
    "Role & Skills",
    "Location & Type",
    "Experience & Salary",
    "Deadline & Status",
    "Operations",
)


def _render_header():
    with st.container(key="job_listing_header"):
        columns = st.columns(JOB_COLUMN_WIDTHS, gap="small")
        for column, header in zip(columns, JOB_COLUMN_HEADERS):
            with column:
                st.markdown(
                    f'<div class="job-list-header">{header}</div>',
                    unsafe_allow_html=True,
                )


def _open_job(job_id):
    st.session_state["selected_job_id"] = job_id
    st.query_params["job_id"] = str(job_id)
    st.switch_page("pages/view_job.py")


def _delete_job(job_id):
    try:
        response = api_request(
            "DELETE",
            f"/api/admin/jobs/{job_id}/delete/",
        )
        response.raise_for_status()
        st.session_state.pop("admin_home_confirm_delete_job_id", None)
        st.success("Job deleted successfully.")
        st.rerun()
    except requests.RequestException as error:
        st.error(f"Unable to delete this job: {error}")


def _format_deadline(value):
    if not value:
        return "Ongoing"
    try:
        return date.fromisoformat(value).strftime("%b %d, %Y").replace(" 0", " ")
    except (TypeError, ValueError):
        return str(value)


def render_job_notifications(
    jobs,
    *,
    role,
    saved_job_ids=(),
    applied_job_ids=(),
):
    st.markdown(JOB_LIST_CSS, unsafe_allow_html=True)
    st.subheader(f"Latest Job Notifications ({len(jobs)})")

    if not jobs:
        st.info("No job notifications match your search.")
        return

    _render_header()
    saved_ids = set(saved_job_ids)
    applied_ids = set(applied_job_ids)
    is_admin = role == "admin"

    for job in jobs:
        job_id = job.get("id")
        if job_id is None:
            continue

        with st.container(border=True, key=f"job_listing_{job_id}"):
            columns = st.columns(JOB_COLUMN_WIDTHS, gap="small")

            with columns[0]:
                st.markdown(f"**{job.get('job_title', 'Job opportunity')}**")
                st.caption(
                    job.get("company_name", "Company not specified")
                )

            with columns[1]:
                logo = job.get("company_logo")
                if logo:
                    st.image(logo, width=54)
                else:
                    st.caption("No logo")

            with columns[2]:
                st.markdown(f"**{job.get('job_role', 'Role not specified')}**")
                st.caption(
                    f"Skills: {job.get('required_skills') or 'Not specified'}"
                )

            with columns[3]:
                st.write(
                    f"{job.get('job_location') or 'Not specified'}\n"
                    f"{job.get('employment_type') or 'Type not specified'}"
                )

            with columns[4]:
                st.write(
                    f"{job.get('experience_required') or 'Not specified'}\n"
                    f"{job.get('salary_package') or 'Salary not specified'}"
                )

            with columns[5]:
                st.write(
                    f"{_format_deadline(job.get('application_deadline'))}\n"
                    f"{job.get('job_status') or 'Status unknown'}"
                )

            with columns[6]:
                if st.button(
                    "View Details",
                    key=f"job_view_{role}_{job_id}",
                    use_container_width=True,
                ):
                    _open_job(job_id)

                if is_admin:
                    if st.button(
                        "Delete Job",
                        key=f"job_delete_{job_id}",
                        use_container_width=True,
                        type="secondary",
                    ):
                        st.session_state[
                            "admin_home_confirm_delete_job_id"
                        ] = job_id
                        st.rerun()
                else:
                    if job_id in saved_ids:
                        st.caption("⭐ Saved")
                    elif st.button(
                        "Save Job",
                        key=f"job_save_{job_id}",
                        use_container_width=True,
                    ):
                        try:
                            response = api_request(
                                "POST",
                                f"/api/jobs/{job_id}/save/",
                            )
                            response.raise_for_status()
                            st.success("Job saved.")
                            st.rerun()
                        except requests.RequestException as error:
                            st.error(f"Unable to save this job: {error}")

                    if job_id in applied_ids:
                        st.caption("Applied")
                    elif job.get("job_status") == "Active":
                        if st.button(
                            "Apply Now",
                            key=f"job_apply_{job_id}",
                            use_container_width=True,
                            type="primary",
                        ):
                            st.session_state["selected_job_id"] = job_id
                            st.switch_page("pages/apply_job.py")
                    else:
                        st.caption("Applications closed")

            if (
                is_admin
                and st.session_state.get("admin_home_confirm_delete_job_id")
                == job_id
            ):
                st.warning(
                    f"Delete {job.get('job_title', 'this job')}? "
                    "This cannot be undone."
                )
                confirm, cancel = st.columns(2)
                with confirm:
                    if st.button(
                        "Confirm delete",
                        key=f"job_confirm_delete_{job_id}",
                        type="primary",
                    ):
                        _delete_job(job_id)
                with cancel:
                    if st.button("Cancel", key=f"job_cancel_delete_{job_id}"):
                        st.session_state.pop(
                            "admin_home_confirm_delete_job_id",
                            None,
                        )
                        st.rerun()
