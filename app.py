"""
app.py
------
AI Powered Customer Chat (PGP Capstone Project)
The Streamlit user interface. Run it with:   streamlit run app.py

The chatbot logic lives in chatbot.py, retriever.py, prompts.py and knowledge_base.py.
This file only handles what the user sees.
"""

import os
from pathlib import Path

import streamlit as st

from chatbot import DEFAULT_MODEL, get_answer
from knowledge_base import DEFAULT_FAQ_FILE, load_faq_csv, load_text_document

APP_TITLE = "AI Powered Customer Chat"

# Must match maxUploadSize in .streamlit/config.toml (Streamlit counts 1 MB as 1024 * 1024 bytes)
MAX_UPLOAD_MB = 2

SUGGESTED_QUESTIONS = [
    "How do I track my order?",
    "What are the delivery charges?",
    "Which items cannot be returned?",
    "How do I reset my password?",
]

st.set_page_config(page_title=APP_TITLE, page_icon="☁️", layout="centered")


# ---------- Helper functions ----------
def load_css(file_name):
    """Add our custom sky-blue styles to the page."""
    with open(file_name, encoding="utf-8") as css_file:
        st.markdown(f"<style>{css_file.read()}</style>", unsafe_allow_html=True)


def get_api_key():
    """Read the DeepSeek API key from Streamlit secrets or an environment variable.
    The key is never written in the source code."""
    try:
        if "DEEPSEEK_API_KEY" in st.secrets:
            return st.secrets["DEEPSEEK_API_KEY"]
    except Exception:
        pass  # no secrets.toml file - that is fine
    return os.getenv("DEEPSEEK_API_KEY")


@st.cache_data  # read the default CSV once, not on every rerun
def load_default_faq():
    return load_faq_csv(DEFAULT_FAQ_FILE)


def show_sources(sources):
    """Show which FAQ entries were used, so answers can be checked."""
    if sources:
        with st.expander("📚 FAQ entries used"):
            for faq in sources:
                st.markdown(f"**{faq['faq_id']}** · {faq['category']} — {faq['question'] or faq['answer'][:80]}")


# ---------- Page setup ----------
load_css(Path(__file__).parent / "style.css")
api_key = get_api_key()

# Session state keeps data between reruns of the script
if "messages" not in st.session_state:
    st.session_state.messages = []
if "faqs" not in st.session_state:
    st.session_state.faqs = load_default_faq()
    st.session_state.kb_name = "ShopEasy FAQ (default)"


# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## ☁️ Sky Assistant")

    if api_key:
        st.markdown('<span class="status-pill status-online">● DeepSeek connected</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="status-pill status-offline">● Offline mode (no API key)</span>', unsafe_allow_html=True)
        st.caption("Add DEEPSEEK_API_KEY to secrets to enable the AI model.")

    # Customer-facing control: start a fresh conversation
    if st.button("🧹 Clear chat"):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    # Admin / demo controls are collapsed so customers don't change them by accident.
    # Widgets inside an expander keep working (and keep their values) while it is closed.
    with st.expander("🔧 Admin / demo settings", expanded=False):
        st.markdown("**📂 Knowledge base**")
        st.caption(f"Using: **{st.session_state.kb_name}** ({len(st.session_state.faqs)} entries)")

        # Let the admin replace the default FAQ with their own CSV or text file
        uploaded_file = st.file_uploader("Upload a company FAQ (.csv) or product document (.txt)", type=["csv", "txt"])
        if uploaded_file is not None and st.button("Use this file"):
            try:
                if uploaded_file.size > MAX_UPLOAD_MB * 1024 * 1024:
                    raise ValueError(f"Please upload a file smaller than {MAX_UPLOAD_MB} MB.")
                if uploaded_file.name.lower().endswith(".csv"):
                    new_faqs = load_faq_csv(uploaded_file)
                else:
                    new_faqs = load_text_document(uploaded_file.getvalue().decode("utf-8-sig"))

                if len(new_faqs) == 0:
                    st.error("The file has no usable entries.")
                else:
                    st.session_state.faqs = new_faqs
                    st.session_state.kb_name = uploaded_file.name
                    st.session_state.messages = []
                    st.success(f"Loaded {len(new_faqs)} entries.")
                    st.rerun()
            except Exception as error:
                st.error(f"Could not read the file: {error}")

        if st.button("Reset to ShopEasy FAQ"):
            st.session_state.faqs = load_default_faq()
            st.session_state.kb_name = "ShopEasy FAQ (default)"
            st.session_state.messages = []
            st.rerun()

        st.markdown("**⚙️ Model settings**")
        use_rag = st.toggle("Use basic RAG (keyword retrieval)", value=True,
                            help="On: only the most relevant FAQs are sent to the LLM. Off: the whole FAQ is sent.")
        # An empty box falls back to the default model instead of breaking the chat
        model = st.text_input("DeepSeek model", value=DEFAULT_MODEL).strip() or DEFAULT_MODEL

    st.divider()
    st.caption("PGP Capstone Project · Python, Streamlit, DeepSeek V4 Flash. "
               "Sample data is synthetic. The bot cannot see live orders or stock.")


# ---------- Main page ----------
st.markdown(
    f"""
    <div class="hero">
        <h1>{APP_TITLE}</h1>
        <p>Quick, consistent answers to your shopping questions — 24/7.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Welcome card and suggested questions (only before the first message)
clicked_question = None
if len(st.session_state.messages) == 0:
    st.markdown(
        """
        <div class="glass-card">
        👋 <b>Hi, I'm Sky!</b> I can help with orders, delivery, payments, returns,
        refunds, your account and offers. Ask me a question or try one below.
        </div>
        """,
        unsafe_allow_html=True,
    )
    columns = st.columns(2)
    for index, suggestion in enumerate(SUGGESTED_QUESTIONS):
        if columns[index % 2].button(suggestion, use_container_width=True):
            clicked_question = suggestion

# Show the conversation so far
for message in st.session_state.messages:
    avatar = "🧑" if message["role"] == "user" else "☁️"
    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])
        if message["role"] == "assistant":
            show_sources(message.get("sources", []))

# Get a new question (typed or clicked)
typed_question = st.chat_input("Type your question here...")
question = typed_question or clicked_question

# Run the chatbot pipeline (chatbot.get_answer) and display the result
if question:
    with st.chat_message("user", avatar="🧑"):
        st.markdown(question)

    with st.chat_message("assistant", avatar="☁️"):
        # Show a "thinking" indicator straight away inside the reply bubble,
        # then replace it with the answer in the same spot.
        answer_area = st.empty()
        answer_area.markdown(
            '<div class="typing-indicator">Sky is thinking<span>.</span><span>.</span><span>.</span></div>',
            unsafe_allow_html=True,
        )
        # Only send the role and text of earlier messages to the LLM
        history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
        result = get_answer(
            question,
            st.session_state.faqs,
            api_key=api_key,
            chat_history=history,
            use_rag=use_rag,
            model=model,
        )
        answer_area.markdown(result["answer"])
        show_sources(result["sources"])

    # Save both messages so they stay on screen
    st.session_state.messages.append({"role": "user", "content": question})
    st.session_state.messages.append(
        {"role": "assistant", "content": result["answer"], "sources": result["sources"]}
    )
    if clicked_question:
        st.rerun()   # hides the suggestion buttons after the first question
