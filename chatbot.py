"""
chatbot.py
----------
The main pipeline, following the workflow in the project handbook (A6):

  User question -> Input validation -> Retrieve relevant FAQs -> Build prompt
  -> LLM (DeepSeek V4 Flash) -> Response check -> Answer or fallback message
"""

from openai import OpenAI

from prompts import FALLBACK_MESSAGE, build_context, build_messages
from retriever import find_relevant_faqs

# DeepSeek uses the same format as the OpenAI API, so we can use the openai library
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-v4-flash"

# Allowed question length (characters)
MIN_LENGTH = 2
MAX_LENGTH = 500

# Shown when the model's reply leaks internal prompt text
SAFE_DECLINE = "I'm sorry, I can only help with ShopEasy customer support questions."


# ---------------------------------------------------------------
# Step 2: Input validation
# ---------------------------------------------------------------
def validate_question(question):
    """Check the user's input. Returns (is_valid, error_message)."""
    text = question.strip()

    if len(text) == 0:
        return False, "Please type a question."
    if len(text) < MIN_LENGTH:
        return False, "Your question is too short. Please add more detail."
    if len(text) > MAX_LENGTH:
        return False, f"Your question is too long. Please keep it under {MAX_LENGTH} characters."
    if not any(character.isalpha() for character in text):
        return False, "Please type your question using words."

    return True, ""


# ---------------------------------------------------------------
# Step 5: Call the LLM
# ---------------------------------------------------------------
def ask_deepseek(messages, api_key, model=DEFAULT_MODEL):
    """Send the messages to DeepSeek and return the text of the reply."""
    client = OpenAI(api_key=api_key, base_url=DEEPSEEK_BASE_URL, timeout=60)
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.2,   # low temperature = more consistent, factual answers
        max_tokens=400,
    )
    return response.choices[0].message.content or ""


# ---------------------------------------------------------------
# Step 6: Response check (output verification)
# ---------------------------------------------------------------
def check_response(reply):
    """Verify the LLM reply before showing it. Returns (final_reply, status)."""
    text = reply.strip()

    # Empty reply -> fallback
    if text == "":
        return FALLBACK_MESSAGE, "fallback"

    # Block obvious prompt-marker leakage (a screening check, not a factuality proof).
    lowered = text.casefold()
    if "strict rules" in lowered or "faq context:" in lowered:
        return SAFE_DECLINE, "blocked"

    # Normalise the model's fallback to the approved exact wording.
    if "don't have information about that" in lowered:
        return FALLBACK_MESSAGE, "fallback"

    return text, "answered"


# ---------------------------------------------------------------
# Offline mode: used when no API key is set (so the app can still be demonstrated)
# ---------------------------------------------------------------
def offline_answer(results):
    """Return the best matching FAQ answer without using the LLM."""
    if results and results[0]["score"] >= 2:
        return results[0]["faq"]["answer"], "answered"
    return FALLBACK_MESSAGE, "fallback"


# ---------------------------------------------------------------
# The full pipeline
# ---------------------------------------------------------------
def get_answer(question, faqs, api_key=None, chat_history=None, use_rag=True,
               model=DEFAULT_MODEL, top_k=4):
    """Run the whole pipeline for one question.

    Returns a dictionary:
        answer  - text to show the customer
        status  - "answered", "fallback", "invalid", "blocked" or "error"
        sources - FAQ entries used as context
        mode    - "DeepSeek" or "Offline"
    """
    if chat_history is None:
        chat_history = []

    # Step 2: validate input
    is_valid, error_message = validate_question(question)
    if not is_valid:
        return {"answer": error_message, "status": "invalid", "sources": [], "mode": "-"}

    # Step 3: retrieve relevant FAQ entries (basic RAG)
    results = find_relevant_faqs(question, faqs, top_k=top_k)

    # In retrieval mode, no matching evidence means we should not ask the LLM
    # to answer from its general knowledge. This is a deterministic safe fallback.
    if use_rag and not results:
        return {"answer": FALLBACK_MESSAGE, "status": "fallback", "sources": [],
                "mode": "DeepSeek" if api_key else "Offline"}

    # Offline mode (no API key): answer straight from the FAQ
    if not api_key:
        answer, status = offline_answer(results)
        sources = [results[0]["faq"]] if status == "answered" else []
        return {"answer": answer, "status": status, "sources": sources, "mode": "Offline"}

    # Choose what to put in the prompt
    if use_rag:
        context_faqs = [item["faq"] for item in results]
    else:
        context_faqs = faqs   # simple approach: the whole FAQ goes into the prompt

    # Step 4: build the prompt
    context = build_context(context_faqs)
    messages = build_messages(question, context, chat_history)

    # Step 5: ask the LLM (with basic error handling)
    try:
        reply = ask_deepseek(messages, api_key, model)
    except Exception:  # network problem, bad key, timeout, etc.
        return {
            "answer": "Sorry, the assistant is not available right now. Please try again shortly.",
            "status": "error",
            "sources": [],
            "mode": "DeepSeek",
        }

    # Step 6: check the response
    answer, status = check_response(reply)
    sources = context_faqs if (use_rag and status == "answered") else []
    return {"answer": answer, "status": status, "sources": sources, "mode": "DeepSeek"}


# Quick command-line test: python chatbot.py
if __name__ == "__main__":
    import os

    from knowledge_base import DEFAULT_FAQ_FILE, load_faq_csv

    faq_list = load_faq_csv(DEFAULT_FAQ_FILE)
    key = os.environ.get("DEEPSEEK_API_KEY")  # optional; without it the offline mode is used
    print("Type a question (empty line to quit).")
    while True:
        text = input("You: ")
        if not text.strip():
            break
        output = get_answer(text, faq_list, api_key=key)
        print(f"Sky [{output['mode']}/{output['status']}]: {output['answer']}\n")
