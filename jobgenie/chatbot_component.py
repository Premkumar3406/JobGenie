from datetime import datetime

import requests
import streamlit as st

from api_client import api_request


ADMIN_SUGGESTIONS = (
    ("Active jobs?", "Show all active job notifications."),
    ("Application totals?", "How many applications have been submitted?"),
    ("Recent jobs?", "Show the latest posted jobs."),
)
JOB_SEEKER_SUGGESTIONS = (
    ("Python roles?", "Show me Python developer jobs."),
    ("Find my matches?", "Recommend jobs based on my interests."),
    ("My application status?", "What is my application status?"),
)


CHATBOT_CSS = """
<style>
div.st-key-jobgenie_chat_launcher {
    position: fixed !important;
    right: 1.5rem !important;
    bottom: 1.5rem !important;
    z-index: 10001 !important;
    width: 4.5rem !important;
    box-sizing: border-box !important;
}

div.st-key-jobgenie_chat_launcher div[data-testid="stButton"],
div.st-key-jobgenie_chat_launcher button {
    width: 4.5rem !important;
}

div.st-key-jobgenie_chat_launcher button {
    height: 4.5rem !important;
    min-height: 4.5rem !important;
    padding: 0 !important;
    border: 0 !important;
    border-radius: 50% !important;
    background: #4f46e5 !important;
    box-shadow: 0 10px 28px rgba(51, 45, 154, .32) !important;
    color: #fff !important;
    font-family: "Segoe UI Symbol", sans-serif !important;
    font-size: 2.5rem !important;
    line-height: 1 !important;
}

div.st-key-jobgenie_chat_launcher button:hover {
    background: #4338ca !important;
    transform: translateY(-2px);
    box-shadow: 0 12px 32px rgba(51, 45, 154, .4) !important;
}

div.st-key-jobgenie_chat_window {
    position: fixed !important;
    right: 1.5rem !important;
    bottom: 7rem !important;
    width: min(390px, calc(100vw - 2rem)) !important;
    max-height: calc(100dvh - 9rem) !important;
    overflow: auto !important;
    border: 1px solid #dce5f1 !important;
    border-radius: 16px !important;
    box-shadow: 0 18px 55px rgba(16, 35, 67, .24) !important;
    background: #fff !important;
    color: #172b4d !important;
    padding: .8rem !important;
    z-index: 10000 !important;
    box-sizing: border-box !important;
    --text-color: #172b4d;
    --secondary-text-color: #5e6c84;
    --background-color: #fff;
    --secondary-background-color: #f3f6fa;
}

div.st-key-jobgenie_chat_window p,
div.st-key-jobgenie_chat_window label,
div.st-key-jobgenie_chat_window [data-testid="stMarkdownContainer"] {
    color: #172b4d !important;
}

div.st-key-jobgenie_chat_window input {
    border-color: #d9e2ec !important;
    background: #fff !important;
    color: #172b4d !important;
}

.jg-chat-heading {
    margin: 0 0 .2rem;
    color: #142a4a;
    font-size: 1.12rem;
    font-weight: 750;
}

.jg-chat-subheading {
    margin-bottom: .65rem;
    color: #68788f;
    font-size: .76rem;
}

div[data-testid="stChatMessage"] {
    max-width: 92%;
    margin: .35rem 0;
    padding: .55rem .65rem;
    border-radius: 14px;
    color: #172b4d !important;
}

div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    margin-left: auto;
    background: #eaf2ff;
    color: #172b4d !important;
}

div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
    margin-right: auto;
    background: #f2f5f9;
    color: #172b4d !important;
}

div[data-testid="stChatMessage"] p,
div[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] {
    color: #172b4d !important;
}

div[data-testid="stChatMessage"] p {
    margin-bottom: .25rem;
    font-size: .88rem;
    line-height: 1.45;
}

div[data-testid="stChatMessage"] [data-testid="stCaptionContainer"] p {
    margin: .15rem 0 0;
    color: #78879b;
    font-size: .66rem;
}

div.st-key-jobgenie_chat_window div.stButton > button {
    min-height: 2rem;
    padding: .2rem .45rem;
    border-radius: 9px;
    font-size: .75rem;
    line-height: 1.2;
}

div.st-key-jobgenie_chat_window div[data-testid="stForm"] {
    padding: .25rem 0 0;
    border: 0;
}

div.st-key-jobgenie_chat_window div[data-testid="stFormSubmitButton"] button p {
    color: #fff !important;
}

@media (max-width: 640px) {
    div.st-key-jobgenie_chat_launcher {
        right: .8rem !important;
        bottom: .8rem !important;
        width: 3.75rem !important;
    }

    div.st-key-jobgenie_chat_launcher div[data-testid="stButton"],
    div.st-key-jobgenie_chat_launcher button {
        width: 3.75rem !important;
    }

    div.st-key-jobgenie_chat_launcher button {
        height: 3.75rem !important;
        min-height: 3.75rem !important;
        font-size: 1.8rem !important;
    }

    div.st-key-jobgenie_chat_window {
        right: .5rem !important;
        bottom: 5.1rem !important;
        width: calc(100vw - 1rem) !important;
        max-width: calc(100vw - 1rem) !important;
        max-height: calc(100dvh - 6rem) !important;
        border-radius: 15px !important;
        padding: .65rem !important;
    }

    div[data-testid="stChatMessage"] {
        max-width: 98%;
    }
}
</style>
"""


def _send_message(message, conversation_id):
    try:
        with st.spinner("JobGenie AI is checking the latest data..."):
            response = api_request(
                "POST",
                "/api/chatbot/message/",
                json={
                    "message": message,
                    "conversation_id": conversation_id,
                },
            )
            response.raise_for_status()
            st.session_state["jobgenie_chat_conversation_id"] = (
                response.json()["conversation_id"]
            )
        st.rerun()
    except requests.RequestException as error:
        st.error(f"Unable to send your message: {error}")


def _format_timestamp(value):
    if not value:
        return ""
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return ""
    return timestamp.astimezone().strftime("%b %d, %I:%M %p").replace(" 0", " ")


def _render_message(item):
    speaker = "user" if item.get("role") == "user" else "assistant"
    avatar = "👤" if speaker == "user" else "✨"
    with st.chat_message(speaker, avatar=avatar):
        st.markdown(item.get("content", ""))
        timestamp = _format_timestamp(item.get("created_at"))
        if timestamp:
            st.caption(timestamp)


def render_chatbot():
    try:
        response = api_request("GET", "/api/chatbot/history/")
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as error:
        st.error(f"Unable to load chatbot history: {error}")
        return

    role = data.get("role")
    conversation_id = data.get("conversation_id")
    if conversation_id is not None:
        st.session_state["jobgenie_chat_conversation_id"] = conversation_id
    else:
        st.session_state.pop("jobgenie_chat_conversation_id", None)

    role_label = "Admin assistant" if role == "admin" else "Job seeker assistant"
    st.markdown(
        f'<div class="jg-chat-subheading">🔒 {role_label} · '
        "Answers use current JobGenie records</div>",
        unsafe_allow_html=True,
    )

    clear_column, _ = st.columns([1, 4])
    with clear_column:
        if st.button("Clear chat", key="jobgenie_clear_chat"):
            try:
                clear_response = api_request(
                    "DELETE",
                    "/api/chatbot/history/",
                )
                clear_response.raise_for_status()
                st.session_state.pop("jobgenie_chat_conversation_id", None)
                st.session_state.pop("jobgenie_chat_input", None)
                st.rerun()
            except requests.RequestException as error:
                st.error(f"Unable to clear chatbot history: {error}")

    messages = data.get("messages", [])
    with st.container(height=210, border=False, autoscroll=True):
        if messages:
            for item in messages:
                _render_message(item)
        else:
            greeting = (
                "Welcome to JobGenie AI Assistant! I can help you with live "
                "hiring information."
                if role == "admin"
                else "Welcome to JobGenie AI Assistant! Ask me to find jobs, "
                "explore skills, or check your applications."
            )
            _render_message({
                "role": "assistant",
                "content": greeting,
                "created_at": datetime.now().astimezone().isoformat(),
            })

    suggestions = (
        ADMIN_SUGGESTIONS if role == "admin" else JOB_SEEKER_SUGGESTIONS
    )
    st.caption("Suggested questions")
    for label, question in suggestions:
        if st.button(
            label,
            key=f"jobgenie_suggestion_{label}",
            use_container_width=True,
        ):
            _send_message(question, conversation_id)

    with st.form("jobgenie_chat_form", clear_on_submit=True):
        input_column, send_column = st.columns([5, 1], vertical_alignment="bottom")
        with input_column:
            message = st.text_input(
                "Message JobGenie AI Assistant",
                key="jobgenie_chat_input",
                placeholder="Ask a question...",
                label_visibility="collapsed",
            )
        with send_column:
            submitted = st.form_submit_button(
                "Send",
                use_container_width=True,
                type="primary",
            )
    if submitted:
        if not message.strip():
            st.warning("Enter a question before sending.")
        else:
            _send_message(message.strip(), conversation_id)


def render_chatbot_launcher():
    st.markdown(CHATBOT_CSS, unsafe_allow_html=True)
    if "jobgenie_chat_open" not in st.session_state:
        st.session_state["jobgenie_chat_open"] = False

    with st.container(key="jobgenie_chat_launcher"):
        if st.button(
            "✦",
            key="jobgenie_chat_toggle",
            help="Open JobGenie AI Assistant",
            type="primary",
        ):
            st.session_state["jobgenie_chat_open"] = not st.session_state[
                "jobgenie_chat_open"
            ]

    if not st.session_state["jobgenie_chat_open"]:
        return

    with st.container(key="jobgenie_chat_window"):
        header, close = st.columns([5, 1], vertical_alignment="center")
        with header:
            st.markdown(
                '<div class="jg-chat-heading">✨ JobGenie AI Assistant</div>',
                unsafe_allow_html=True,
            )
        with close:
            if st.button("✕", key="jobgenie_chat_close", help="Close chat"):
                st.session_state["jobgenie_chat_open"] = False
                st.rerun()
        render_chatbot()
