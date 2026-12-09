import streamlit as st


DJANGO_BASE_URL = "http://127.0.0.1:8000"
TEAM_IMAGE = (
    "https://images.unsplash.com/photo-1521737711867-e3b97375f902"
    "?auto=format&fit=crop&w=1400&q=85"
)
CAREER_IMAGE = (
    "https://images.unsplash.com/photo-1522202176988-66273c2fd55f"
    "?auto=format&fit=crop&w=500&q=85"
)

st.set_page_config(
    page_title="JOBGENIE | Your Career Starts Here",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.set_option("client.showSidebarNavigation", False)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

    * {
        font-family: 'DM Sans', sans-serif;
    }

    .stApp {
        min-height: 100vh;
        background:
            radial-gradient(ellipse at 12% 10%, rgba(56, 189, 248, .16), transparent 36%),
            radial-gradient(ellipse at 88% 76%, rgba(124, 58, 237, .17), transparent 38%),
            linear-gradient(135deg, #08111f, #101b35 58%, #171a3b);
        color: #f8fafc;
    }

    header, footer, #MainMenu,
    section[data-testid="stSidebar"],
    [data-testid="collapsedControl"] {
        visibility: hidden;
        display: none !important;
    }

    .block-container {
        max-width: 1180px;
        padding: clamp(3rem, 10vh, 6rem) 2rem 4rem;
    }

    .hero-copy {
        padding: 2rem 0;
    }

    .brand {
        margin-bottom: 3.5rem;
        color: #f8fafc;
        font-size: 1.35rem;
        font-weight: 800;
        letter-spacing: -.04em;
    }

    .brand span {
        color: #38bdf8;
    }

    .eyebrow {
        display: inline-flex;
        align-items: center;
        gap: 9px;
        padding: 9px 14px;
        border: 1px solid rgba(125, 211, 252, .26);
        border-radius: 999px;
        background: rgba(56, 189, 248, .08);
        color: #bae6fd;
        font-size: .73rem;
        font-weight: 700;
        letter-spacing: .1em;
        text-transform: uppercase;
    }

    .eyebrow-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #38bdf8;
        box-shadow: 0 0 14px rgba(56, 189, 248, .85);
    }

    .hero-title {
        margin: 1.5rem 0 1.15rem;
        color: #f8fafc;
        font-size: clamp(2.8rem, 5.2vw, 4.8rem);
        font-weight: 800;
        letter-spacing: -.065em;
        line-height: 1.06;
    }

    .hero-title span {
        background: linear-gradient(100deg, #38bdf8, #818cf8 62%, #c084fc);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .description {
        max-width: 520px;
        color: #b7c4d9;
        font-size: 1.05rem;
        line-height: 1.8;
    }

    .cta-note {
        margin-top: 1rem;
        color: #94a3b8;
        font-size: .85rem;
    }

    .photo-stage {
        position: relative;
        max-width: 500px;
        margin: 1rem auto 2rem;
        padding: 0 0 2.5rem 2rem;
    }

    .photo-main {
        display: block;
        width: 100%;
        height: 430px;
        border: 1px solid rgba(255, 255, 255, .16);
        border-radius: 24px;
        object-fit: cover;
        box-shadow: 0 24px 70px rgba(0, 0, 0, .35);
    }

    .photo-note {
        position: absolute;
        right: 0;
        bottom: 0;
        display: flex;
        align-items: center;
        gap: 13px;
        max-width: 330px;
        padding: 13px 17px 13px 13px;
        border: 1px solid rgba(255, 255, 255, .2);
        border-radius: 16px;
        background: rgba(15, 23, 42, .88);
        box-shadow: 0 14px 35px rgba(0, 0, 0, .28);
        backdrop-filter: blur(12px);
    }

    .photo-note img {
        width: 58px;
        height: 58px;
        border-radius: 11px;
        object-fit: cover;
    }

    .photo-note strong {
        display: block;
        color: #f8fafc;
        font-size: .92rem;
    }

    .photo-note span {
        color: #b7c4d9;
        font-size: .78rem;
    }

    div[data-testid="stLinkButton"] a {
        display: flex;
        min-height: 54px;
        align-items: center;
        justify-content: center;
        border: 1px solid rgba(255, 255, 255, .2);
        border-radius: 12px;
        background: linear-gradient(110deg, #1689e8, #5755e8);
        box-shadow: 0 12px 30px rgba(37, 99, 235, .22);
        color: #fff !important;
        font-size: .98rem;
        font-weight: 700;
        transition: transform .18s ease, box-shadow .18s ease;
    }

    div[data-testid="stLinkButton"] a:hover {
        transform: translateY(-2px);
        border-color: rgba(255, 255, 255, .42);
        box-shadow: 0 16px 36px rgba(56, 130, 246, .36);
        color: #fff !important;
    }

    div[data-testid="stLinkButton"] p {
        color: #fff !important;
    }

    @media (max-width: 700px) {
        .block-container {
            padding: 2.5rem 1.25rem 3rem;
        }

        .brand {
            margin-bottom: 2rem;
        }

        .hero-copy {
            padding: .5rem 0;
        }

        .photo-stage {
            padding-left: 1rem;
        }

        .photo-main {
            height: 320px;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

copy_col, image_col = st.columns([1.05, .95], gap="large", vertical_alignment="center")

with copy_col:
    st.markdown(
        """
        <div class="hero-copy">
            <div class="brand">JOB<span>GENIE</span></div>
            <div class="eyebrow">
                <span class="eyebrow-dot"></span>
                Your next chapter starts here
            </div>
            <h1 class="hero-title">
                Dream big.<br>
                <span>Move forward.</span>
            </h1>
            <p class="description">
                Every great career begins with one step. Discover opportunities,
                keep your job search organised, and move closer to work you love.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    signup_col, signin_col = st.columns(2, gap="small")
    with signup_col:
        st.link_button(
            "Get started",
            f"{DJANGO_BASE_URL}/open_signup",
            use_container_width=True,
        )
    with signin_col:
        st.link_button(
            "Sign in",
            f"{DJANGO_BASE_URL}/open_signin",
            use_container_width=True,
        )

    st.markdown(
        '<p class="cta-note">Take the first step. Your future is waiting.</p>',
        unsafe_allow_html=True,
    )

with image_col:
    st.markdown(
        f"""
        <div class="photo-stage">
            <img class="photo-main" src="{TEAM_IMAGE}"
                 alt="Professionals collaborating in a bright modern workspace">
            <div class="photo-note">
                <img src="{CAREER_IMAGE}"
                     alt="Colleagues working together on a laptop">
                <div>
                    <strong>Keep moving forward.</strong>
                    <span>Your next opportunity is ahead.</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
