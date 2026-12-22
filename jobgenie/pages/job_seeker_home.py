
import streamlit as st
import requests

from api_client import api_request, clear_auth_state
from chatbot_component import render_chatbot_launcher
from job_listing_component import render_job_notifications

st.set_page_config(
    page_title="Job Seeker Dashboard | JOBGENIE",
    page_icon="💼",
    layout="wide"
)

st.markdown("""
<style>
:root {
    --jg-ink: #172b4d;
    --jg-text: #263445;
    --jg-muted: #5e6c84;
    --jg-blue: #0a66c2;
    --jg-border: #d9e2ec;
    --jg-background: #f3f6f8;
    --jg-surface: #fff;
    --jg-control-hover: #f0f7ff;
    --jg-primary-hover: #084f96;
    --jg-shadow: rgba(23, 43, 77, .035);
}

.stApp {
    background: var(--jg-background);
    color: var(--jg-text);
    font-family: "Segoe UI", Inter, system-ui, sans-serif;
}

.stApp p, .stApp label {
    color: var(--jg-text);
}

header, footer, #MainMenu,
section[data-testid="stSidebar"],
[data-testid="collapsedControl"] {
    display: none !important;
    visibility: hidden;
}

.block-container {
    max-width: 1440px;
    padding: 1.25rem 1.25rem 2.5rem;
}

.dashboard-brand {
    display: flex;
    align-items: center;
    gap: .55rem;
    margin-bottom: .85rem;
    color: var(--jg-ink);
    font-size: .9rem;
    font-weight: 750;
    letter-spacing: .045em;
}

.dashboard-brand-mark {
    display: inline-flex;
    width: 1.65rem;
    height: 1.65rem;
    align-items: center;
    justify-content: center;
    border-radius: .4rem;
    background: var(--jg-blue);
    color: #fff;
    font-size: 1rem;
}

.dashboard-brand-label {
    color: var(--jg-muted);
    font-size: .68rem;
    font-weight: 600;
    letter-spacing: .11em;
}

h1 {
    margin: 0 0 .2rem !important;
    color: var(--jg-ink) !important;
    font-size: 1.8rem !important;
    font-weight: 700 !important;
    letter-spacing: -.025em;
}

h2, h3 {
    color: var(--jg-ink) !important;
    font-weight: 650 !important;
}

h3 {
    font-size: 1rem !important;
}

[data-testid="stCaptionContainer"] p {
    color: var(--jg-muted);
    font-size: .78rem;
}

div[data-testid="stForm"] {
    padding: .8rem 1rem;
    border: 1px solid var(--jg-border);
    border-radius: 12px;
    background: var(--jg-surface);
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    padding: .55rem .75rem;
    border-color: var(--jg-border) !important;
    border-radius: 12px !important;
    background: var(--jg-surface);
    box-shadow: 0 2px 6px var(--jg-shadow);
}

div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMarkdownContainer"] p {
    font-size: .88rem;
}

div.stButton > button,
div[data-testid="stFormSubmitButton"] > button,
div[data-testid="stLinkButton"] > a {
    min-height: 2.15rem;
    border-radius: 8px;
    font-size: .82rem;
    font-weight: 600;
}

div.stButton > button {
    border: 1px solid var(--jg-border) !important;
    background: var(--jg-surface) !important;
    color: var(--jg-ink) !important;
}

div.stButton > button p {
    color: var(--jg-ink) !important;
}

div.stButton > button:hover {
    border-color: var(--jg-blue) !important;
    background: var(--jg-control-hover) !important;
    color: var(--jg-blue) !important;
}

div.stButton > button:hover p {
    color: var(--jg-blue) !important;
}

div[data-testid="stCheckbox"] label[data-selected="true"] > div:first-of-type {
    background: var(--jg-blue) !important;
}

div[data-testid="stFormSubmitButton"] > button,
div[data-testid="stLinkButton"] > a {
    border-color: var(--jg-blue) !important;
    background: var(--jg-blue) !important;
    color: #fff !important;
}

div[data-testid="stFormSubmitButton"] > button p,
div[data-testid="stLinkButton"] > a p {
    color: #fff !important;
}

div[data-testid="stFormSubmitButton"] > button:hover,
div[data-testid="stLinkButton"] > a:hover {
    border-color: var(--jg-primary-hover) !important;
    background: var(--jg-primary-hover) !important;
    color: #fff !important;
}

input, textarea,
div[data-baseweb="select"] > div {
    border-color: var(--jg-border) !important;
    background: var(--jg-surface) !important;
    color: var(--jg-text) !important;
}

hr {
    margin: .45rem 0 !important;
    border-color: var(--jg-border) !important;
}

@media (max-width: 700px) {
    .block-container {
        padding: .8rem .7rem 1.5rem;
    }

    h1 {
        font-size: 1.5rem !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        padding: .45rem .55rem;
    }
}
</style>
""", unsafe_allow_html=True)

if st.session_state.get("dashboard_dark_mode", False):
    st.markdown("""
    <style>
    :root {
        --jg-ink: #e6edf7;
        --jg-text: #d7e0ed;
        --jg-muted: #a4b3c7;
        --jg-blue: #69b4ff;
        --jg-border: #35445a;
        --jg-background: #101927;
        --jg-surface: #192638;
        --jg-control-hover: #24364b;
        --jg-primary-hover: #378bd5;
        --jg-shadow: rgba(0, 0, 0, .15);
    }

    .stApp, [data-testid="stAppViewContainer"] {
        background: var(--jg-background);
        color: var(--jg-text);
    }

    div[data-testid="stForm"],
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: var(--jg-surface);
    }

    div[data-testid="stAlert"] {
        border-color: var(--jg-border);
        background: var(--jg-surface);
        color: var(--jg-text);
    }
    </style>
    """, unsafe_allow_html=True)

# ---------------- SESSION DATA ----------------

username = st.session_state.get("username", "")

if not username or st.session_state.get("is_admin") is True:
    st.warning("Please sign in with a job seeker account to access this dashboard.")
    st.stop()

brand_col, theme_col = st.columns([5, 1], vertical_alignment="center")

with brand_col:
    st.markdown(
    '<div class="dashboard-brand">'
    '<span class="dashboard-brand-mark">J</span>'
    '<span>JOBGENIE</span>'
    '<span class="dashboard-brand-label">CAREER DASHBOARD</span>'
    '</div>',
    unsafe_allow_html=True,
    )

with theme_col:
    st.toggle("Dark mode", key="dashboard_dark_mode")

st.title(f"Welcome, {username}!")
st.caption("Discover relevant roles, save opportunities, and track your applications.")

# ---------------- NAVIGATION ----------------

col1, col2, col3 = st.columns(3)

with col1:
    if st.button("⭐ Saved jobs", use_container_width=True):
        st.switch_page("pages/saved_jobs.py")

with col2:
    if st.button("📋 My applications", use_container_width=True):
        st.switch_page("pages/application_history.py")

with col3:
    if st.button("Sign out", use_container_width=True):
        try:
            response = api_request("POST", "/api/auth/logout/")
            response.raise_for_status()
            clear_auth_state()
            st.switch_page("landingpage.py")
        except requests.RequestException:
            st.error("Unable to sign out. Please try again.")

st.divider()

# ---------------- SEARCH AND FILTER ----------------

st.subheader("Find your next opportunity")
st.caption("Search by role, company, location, or skills. Narrow results by experience and job type.")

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

if search_clicked:
    st.session_state["arbeitnow_page"] = 1

# ---------------- FETCH JOBS ----------------

params = {
    "q": q,
    "location": location,
    "skills": skills,
    "experience": experience,
    "employment_type": employment_type
}

try:
    response = api_request(
        "GET",
        "/api/jobs/",
        params=params,
    )
    response.raise_for_status()

    data = response.json()

    if isinstance(data, dict):
        jobs = data.get("jobs", [])
        arbeitnow_jobs = data.get("arbeitnow_jobs", [])
        arbeitnow_error = data.get("arbeitnow_error")
        saved_job_ids = data.get("saved_job_ids", [])
        applied_job_ids = data.get("applied_job_ids", [])
    else:
        jobs = data
        arbeitnow_jobs = []
        arbeitnow_error = None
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

if arbeitnow_error:
    st.warning(arbeitnow_error)

render_job_notifications(
    jobs,
    role="job_seeker",
    saved_job_ids=saved_job_ids,
    applied_job_ids=applied_job_ids,
)

st.subheader(f"More opportunities · Arbeitnow ({len(arbeitnow_jobs)})")
st.caption(
    "Live external listings. Applications are submitted on the employer's site."
)
st.markdown("[Browse more jobs on Arbeitnow](https://www.arbeitnow.com)")

if not arbeitnow_jobs and not arbeitnow_error:
    st.info("No Arbeitnow jobs matched your search filters.")

page_size = 25
page_count = max(1, (len(arbeitnow_jobs) + page_size - 1) // page_size)
page_number = min(
    max(st.session_state.get("arbeitnow_page", 1), 1),
    page_count,
)
st.session_state["arbeitnow_page"] = page_number

if page_count > 1:
    previous_col, page_col, next_col = st.columns([1, 2, 1])
    with previous_col:
        if st.button("Previous", disabled=page_number == 1, key="arbeitnow_previous"):
            st.session_state["arbeitnow_page"] = page_number - 1
            st.rerun()
    with page_col:
        first_result = (page_number - 1) * page_size + 1
        last_result = min(page_number * page_size, len(arbeitnow_jobs))
        st.caption(
            f"Showing {first_result}-{last_result} of {len(arbeitnow_jobs)}"
        )
    with next_col:
        if st.button(
            "Next",
            disabled=page_number == page_count,
            key="arbeitnow_next",
        ):
            st.session_state["arbeitnow_page"] = page_number + 1
            st.rerun()

start_index = (page_number - 1) * page_size
visible_arbeitnow_jobs = arbeitnow_jobs[start_index:start_index + page_size]

for job in visible_arbeitnow_jobs:
    with st.container(border=True):
        st.markdown(f"### {job.get('job_title', 'Job opportunity')}")
        st.text(job.get("company_name", ""))
        st.caption(
            f"Arbeitnow · {job.get('job_location', 'Location not specified')} · "
            f"{job.get('employment_type', 'Employment type not specified')}"
        )

        tags = job.get("required_skills")
        if tags:
            st.write(f"Skills / tags: {tags}")
        st.caption(f"Posted: {job.get('posted_date') or 'Date not available'}")

        description = job.get("job_description")
        if description:
            with st.expander("Job description"):
                st.text(description)

        apply_link = job.get("apply_link")
        if apply_link:
            st.link_button(
                "Apply on Arbeitnow ↗",
                apply_link,
                use_container_width=True,
            )
        else:
            st.info("The external application link is unavailable.")

render_chatbot_launcher()
