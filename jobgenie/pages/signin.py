
import streamlit as st
import requests

from api_client import api_request

# Page configuration
st.set_page_config(
    page_title="JOBGENIE | Sign In",
    page_icon="💼",
    layout="centered"
)

# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

* {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: linear-gradient(135deg, #080f20, #172554, #312e81);
}

header, footer, #MainMenu {
    visibility: hidden;
}

.block-container {
    padding-top: 4rem;
    max-width: 650px;
}

/* Logo */

.logo {
    text-align: center;
    color: white;
    font-size: 32px;
    font-weight: 800;
}

.logo span {
    color: #38bdf8;
}

/* Heading */

.heading {
    text-align: center;
    color: white;
    font-size: 35px;
    font-weight: 800;
    margin-top: 35px;
}

.subtitle {
    text-align: center;
    color: #cbd5e1;
    font-size: 14px;
    margin-bottom: 30px;
}

/* Form card */

div[data-testid="stForm"] {
    background: white;
    padding: 35px;
    border-radius: 20px;
    box-shadow: 0 15px 40px rgba(0,0,0,0.3);
    border: none;
}

div[data-testid="stForm"] label {
    color: #172554 !important;
    font-weight: 600 !important;
}

div[data-testid="stForm"] input {
    border-radius: 9px;
}

/* Buttons */

div[data-testid="stForm"] button {
    border-radius: 10px;
    height: 45px;
    font-weight: 700;
    background: linear-gradient(90deg, #2563eb, #6366f1);
    color: white;
    border: none;
}

div[data-testid="stForm"] button:hover {
    background: #1d4ed8;
    color: white;
}

/* Footer */

.footer {
    text-align: center;
    color: #94a3b8;
    margin-top: 35px;
    font-size: 12px;
}

</style>
""", unsafe_allow_html=True)


# ---------------- LOGO ----------------

st.markdown("""
<div class="logo">
    JOB<span>GENIE</span> 💼
</div>

<div class="heading">
    Welcome Back!
</div>

<div class="subtitle">
    Sign in to your account and continue your career journey.
</div>
""", unsafe_allow_html=True)


# ---------------- SIGN IN FORM ----------------

with st.form("signin_form"):

    st.markdown(
        "<h3 style='color:#172554;text-align:center;'>SIGN IN BELOW</h3>",
        unsafe_allow_html=True
    )

    username = st.text_input(
        "Username",
        placeholder="Enter your username"
    )

    password = st.text_input(
        "Password",
        type="password",
        placeholder="Enter your password"
    )

    st.write("")

    # Two buttons
    col1, col2 = st.columns(2)

    with col1:
        signin_button = st.form_submit_button(
            "SIGN IN →",
            use_container_width=True
        )

    with col2:
        cancel_button = st.form_submit_button(
            "CANCEL",
            use_container_width=True
        )


# ---------------- FORM VALIDATION ----------------

if signin_button:

    if not username or not password:
        st.error("⚠️ Please enter both username and password.")

    else:
        try:
            response = api_request(
                "POST",
                "/api/auth/login/",
                json={"username": username, "password": password},
            )
            result = response.json()
            if response.ok:
                st.session_state["username"] = result["username"]
                st.session_state["is_admin"] = result["is_admin"]
                target = (
                    "pages/admin_home.py"
                    if result["is_admin"]
                    else "pages/job_seeker_home.py"
                )
                st.switch_page(target)
            else:
                st.error(result.get("error", "Invalid username or password."))
        except requests.RequestException as error:
            st.error(f"Unable to connect to the account service: {error}")

if cancel_button:
    st.switch_page("landingpage.py")


# ---------------- FOOTER ----------------

st.markdown("""
<div class="footer">
    <p>Don't have an account? Create your JOBGENIE account.</p>
    <p>© 2026 JOBGENIE | Where you meet your first job.</p>
</div>
""", unsafe_allow_html=True)
st.page_link("pages/signup.py", label="Create account")
