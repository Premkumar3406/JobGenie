
import streamlit as st
import re

# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="JOBify | Sign Up",
    page_icon="💼",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

* {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background:
    radial-gradient(circle at 10% 10%, #263d77 0%, transparent 35%),
    linear-gradient(135deg, #080f20, #172554, #312e81);
}

header, footer, #MainMenu {
    visibility: hidden;
}

.block-container {
    max-width: 700px;
    padding-top: 2rem;
    padding-bottom: 2rem;
}

/* LOGO */

.logo {
    text-align: center;
    font-size: 32px;
    font-weight: 900;
    color: white;
}

.logo span {
    color: #38bdf8;
}

/* HERO */

.heading {
    text-align: center;
    color: white;
    font-size: 36px;
    font-weight: 800;
    margin-top: 20px;
}

.subtitle {
    text-align: center;
    color: #cbd5e1;
    font-size: 14px;
    margin-bottom: 25px;
}

/* FORM CARD */

div[data-testid="stForm"] {
    background: rgba(255,255,255,0.97);
    padding: 30px;
    border-radius: 22px;
    border: none;
    box-shadow: 0 20px 50px rgba(0,0,0,0.25);
}

/* FORM LABELS */

div[data-testid="stForm"] label {
    color: #172554 !important;
    font-weight: 600 !important;
}

/* INPUTS */

div[data-testid="stForm"] input,
div[data-testid="stForm"] textarea {
    border-radius: 10px !important;
}

/* BUTTON */

div[data-testid="stForm"] button {
    background: linear-gradient(90deg, #2563eb, #6366f1);
    color: white;
    border: none;
    border-radius: 10px;
    height: 48px;
    font-weight: 700;
}

div[data-testid="stForm"] button:hover {
    background: #1d4ed8;
    color: white;
    border: none;
}

/* FOOTER */

.footer {
    text-align: center;
    color: #94a3b8;
    margin-top: 30px;
    font-size: 12px;
}

</style>
""", unsafe_allow_html=True)


# ---------------- HEADER ----------------

st.markdown("""
<div class="logo">
    JOB<span>ify</span> 💼
</div>

<div class="heading">
    Create Your Account
</div>

<div class="subtitle">
    Join JOBify and take the first step towards your dream career.
</div>
""", unsafe_allow_html=True)


# ---------------- SIGNUP FORM ----------------

with st.form("signup_form"):

    st.markdown(
        "<h3 style='color:#172554;text-align:center;'>SIGN UP BELOW</h3>",
        unsafe_allow_html=True
    )

    # Username
    username = st.text_input(
        "Username",
        placeholder="Enter your username"
    )

    # Password
    password = st.text_input(
        "Password",
        type="password",
        placeholder="Create a strong password"
    )

    # Email
    email = st.text_input(
        "Email",
        placeholder="Enter your email address"
    )

    # Mobile
    mobile = st.text_input(
        "Mobile",
        placeholder="Enter your 10-digit mobile number"
    )

    # Address
    address = st.text_area(
        "Address",
        placeholder="Enter your complete address",
        height=100
    )

    st.write("")

    signup_button = st.form_submit_button(
        "CREATE ACCOUNT →",
        use_container_width=True
    )


# ---------------- FORM VALIDATION ----------------

if signup_button:

    if not all([username, password, email, mobile, address]):
        st.error("⚠️ Please fill in all the fields.")

    elif len(username) < 3:
        st.error("Username must contain at least 3 characters.")

    elif len(password) < 8:
        st.error("Password must contain at least 8 characters.")

    elif not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        st.error("Please enter a valid email address.")

    elif not re.fullmatch(r"[0-9]{10}", mobile):
        st.error("Please enter a valid 10-digit mobile number.")

    else:
        st.success("🎉 Registration details validated successfully!")

        st.info(
            "Your registration form is ready. "
            "Connect SQLite or Django authentication "
            "to save your account."
        )


# ---------------- FOOTER ----------------

st.markdown("""
<div class="footer">
    <p>Already have an account? Sign in to JOBify.</p>
    <p>© 2026 JOBify | Where you meet your first job.</p>
</div>
""", unsafe_allow_html=True)
