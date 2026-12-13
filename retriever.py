"""
retriever.py
------------
Step 3 of the pipeline: basic RAG (Retrieval-Augmented Generation).

We use simple KEYWORD MATCHING:
  1. Break the user's question into important words (we drop words like "the", "is").
  2. Do the same for every FAQ entry.
  3. Count how many words they share. More shared words = more relevant.
  4. Return the best few FAQ entries. These are given to the LLM as context.
"""

import string

# Common words that carry no meaning for searching
STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "am",
    "i", "me", "my", "we", "our", "you", "your", "it", "its", "this", "that",
    "do", "does", "did", "can", "could", "will", "would", "should", "shall",
    "to", "of", "in", "on", "at", "for", "with", "and", "or", "but", "if",
    "what", "which", "who", "how", "when", "where", "why", "there", "have", "has",
    "please", "hi", "hello", "thanks", "thank", "get", "so", "about", "from",
}


def clean_words(text):
    """Return the important words from a piece of text."""
    text = text.lower()

    # Remove punctuation such as ? ! , .
    for symbol in string.punctuation:
        text = text.replace(symbol, " ")

    words = []
    for word in text.split():
        if word in STOP_WORDS:
            continue
        # Very simple "stemming": treat "returns" and "return" as the same word
        if len(word) > 3 and word.endswith("s"):
            word = word[:-1]
        words.append(word)
    return words


def find_relevant_faqs(question, faqs, top_k=4):
    """Return up to `top_k` FAQ entries that share the most words with the question.

    Each result is a dictionary: {"faq": <faq entry>, "score": <number of shared words>}
    Only entries with a score above 0 are returned.
    """
    question_words = set(clean_words(question))

    results = []
    for faq in faqs:
        # Search the question, keywords, category and answer of each FAQ
        faq_text = faq["question"] + " " + faq["keywords"] + " " + faq["category"] + " " + faq["answer"]
        faq_words = set(clean_words(faq_text))

        shared_words = question_words & faq_words
        score = len(shared_words)

        if score > 0:
            results.append({"faq": faq, "score": score})

    # Highest score first
    results.sort(key=lambda item: item["score"], reverse=True)
    return results[:top_k]
