
import streamlit as st

# ----------------------------------
# Page Configuration
# ----------------------------------

st.set_page_config(
    page_title="Application Submitted | JobGenie",
    page_icon="✅",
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
    padding-top: 4rem;
}

.eyebrow {
    color: #2563eb;
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 1px;
}

.dashboard-title {
    color: #172554;
    font-size: 38px;
    font-weight: 800;
    margin-bottom: 15px;
}

.dashboard-welcome {
    color: #64748b;
    font-size: 17px;
    line-height: 1.8;
}

.success-card {
    background: #f0fdf4;
    border: 1px solid #bbf7d0;
    padding: 30px;
    border-radius: 12px;
    margin: 25px 0;
}

.success-icon {
    font-size: 55px;
    text-align: center;
}

div.stButton > button {
    height: 48px;
    border-radius: 8px;
    font-weight: 600;
}

</style>
""", unsafe_allow_html=True)


# ----------------------------------
# Get Application Details
# ----------------------------------

application = st.session_state.get("submitted_application", {})

job = application.get("job", {})

job_title = job.get("job_title", "Your selected job")
company_name = job.get("company_name", "the company")

username = st.session_state.get("username", "")


# ----------------------------------
# Success Header
# ----------------------------------

st.markdown(
    '<p class="eyebrow">Jobgenie / Job application</p>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="dashboard-title">Application submitted</div>',
    unsafe_allow_html=True
)


# ----------------------------------
# Application Success Message
# ----------------------------------

st.markdown("""
<div class="success-card">
    <div class="success-icon">✅</div>
    <h3 style="text-align:center;color:#166534;">
        Successfully Submitted!
    </h3>
    <p style="text-align:center;color:#166534;">
        Your job application has been received.
    </p>
</div>
""", unsafe_allow_html=True)

st.markdown(
    f"""
    <div class="dashboard-welcome">
        Your application for <strong>{job_title}</strong>
        at <strong>{company_name}</strong> has been received.
    </div>
    """,
    unsafe_allow_html=True
)

st.divider()


# ----------------------------------
# Application Navigation
# ----------------------------------

st.subheader("Application Navigation")

col1, col2 = st.columns(2)

with col1:

    if st.button(
        "📋 View my applications",
        use_container_width=True
    ):

        st.session_state["history_username"] = username

        st.switch_page("pages/application_history.py")


with col2:

    if st.button(
        "🏠 Back to jobs",
        use_container_width=True
    ):

        st.switch_page("pages/job_seeker_home.py")
