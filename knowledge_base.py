"""
knowledge_base.py
-----------------
Step 1 of the pipeline: load the FAQ knowledge base.

Every FAQ entry is stored as a simple Python dictionary, for example:
    {"faq_id": "F03", "category": "Orders",
     "question": "How do I track my order?",
     "answer": "Go to My Orders > Track Order ...",
     "keywords": "track tracking parcel"}
"""

from pathlib import Path

import pandas as pd

# The default knowledge base (path works no matter which folder you run from)
DEFAULT_FAQ_FILE = Path(__file__).parent / "data" / "shopeasy_faq.csv"


# Safety limits so a huge upload cannot slow down or crash the app
MAX_FAQ_ROWS = 5000
MAX_TEXT_CHARS = 200_000


def load_faq_csv(file):
    """Read a CSV file (a path or an uploaded file) and return a list of FAQ dictionaries.

    The CSV must have a 'question' column and an 'answer' column.
    The columns 'faq_id', 'category' and 'keywords' are optional.
    """
    table = pd.read_csv(file)

    if len(table) > MAX_FAQ_ROWS:
        raise ValueError(f"The FAQ file exceeds the limit of {MAX_FAQ_ROWS} rows.")

    # Make column names lower-case so "Question" and "question" both work
    table.columns = [name.strip().lower() for name in table.columns]

    if "question" not in table.columns or "answer" not in table.columns:
        raise ValueError("The CSV file must contain 'question' and 'answer' columns.")

    # Fill in any optional columns that are missing
    if "faq_id" not in table.columns:
        table["faq_id"] = ["FAQ" + str(number + 1) for number in range(len(table))]
    if "category" not in table.columns:
        table["category"] = "General"
    if "keywords" not in table.columns:
        table["keywords"] = ""

    # Replace missing cells, trim text, and discard rows without a usable answer.
    table = table.fillna("")
    for column in ("faq_id", "category", "question", "answer", "keywords"):
        table[column] = table[column].astype(str).str.strip()
    table = table[table["answer"] != ""]
    if table.empty:
        raise ValueError("The FAQ file contains no rows with a usable answer.")

    # Convert each table row into a plain dictionary (values are already text)
    columns = ["faq_id", "category", "question", "answer", "keywords"]
    return table[columns].to_dict("records")


def load_text_document(text):
    """Turn a plain-text product or policy document into FAQ-style entries.

    The text is split into paragraphs (separated by blank lines).
    Each paragraph becomes one entry so the retriever can search it.
    """
    if len(text) > MAX_TEXT_CHARS:
        raise ValueError(f"The text document exceeds the {MAX_TEXT_CHARS:,}-character limit.")
    paragraphs = [part.strip() for part in text.split("\n\n") if part.strip()]
    if not paragraphs:
        raise ValueError("The text document is empty or contains no usable paragraphs.")

    faqs = []
    for number, paragraph in enumerate(paragraphs, start=1):
        faqs.append({
            "faq_id": "DOC" + str(number),
            "category": "Document",
            "question": "",
            "answer": paragraph,
            "keywords": "",
        })
    return faqs
