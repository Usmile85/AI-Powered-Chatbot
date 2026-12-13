"""
evaluate_retrieval.py
---------------------
Measures how well the keyword retriever (retriever.py) finds the right FAQ entry.
No LLM is used, so it needs no API key and gives the same result every time.

Two question sets are used:
  - the 10 handbook questions (data/test_questions.csv); the expected FAQ IDs
    are read from the "(F03)"-style references in the expected behaviour text
  - 25 reworded questions (R01-R25) and 6 out-of-scope questions (N01-N06)
    in data/retrieval_eval.csv

For each question we record:
  top 1    - is an expected FAQ ranked first?
  in top 4 - are ALL expected FAQs among the 4 entries sent to the LLM?
  rejected - for out-of-scope questions: was nothing retrieved?

Run from the project folder:
    python tests/evaluate_retrieval.py
"""

import re
import sys
from pathlib import Path

import pandas as pd

PROJECT_FOLDER = Path(__file__).parent.parent
sys.path.append(str(PROJECT_FOLDER))

from knowledge_base import DEFAULT_FAQ_FILE, load_faq_csv  # noqa: E402
from retriever import find_relevant_faqs                    # noqa: E402


def load_questions():
    """Return a list of (id, question, [expected FAQ IDs]) from both question sets."""
    questions = []

    handbook = pd.read_csv(PROJECT_FOLDER / "data" / "test_questions.csv")
    for _, row in handbook.iterrows():
        expected = re.findall(r"F\d\d", row["expected_behaviour"])
        questions.append((row["test_id"], row["user_input"], expected))

    extra = pd.read_csv(PROJECT_FOLDER / "data" / "retrieval_eval.csv").fillna("")
    for _, row in extra.iterrows():
        expected = row["expected_faq_ids"].split() if row["expected_faq_ids"] else []
        questions.append((row["eval_id"], row["question"], expected))

    return questions


def main():
    faqs = load_faq_csv(DEFAULT_FAQ_FILE)
    rows = []

    for question_id, question, expected in load_questions():
        results = find_relevant_faqs(question, faqs, top_k=4)
        retrieved = [item["faq"]["faq_id"] for item in results]
        retrieved_text = ", ".join(f"{item['faq']['faq_id']}({item['score']})" for item in results) or "none"

        if expected:   # in-scope question
            top1 = bool(retrieved) and retrieved[0] in expected
            in_top4 = all(faq_id in retrieved for faq_id in expected)
        else:          # out-of-scope question: correct if nothing was retrieved
            top1 = in_top4 = (retrieved == [])

        rows.append({
            "ID": question_id,
            "Question": question,
            "Expected": " ".join(expected) or "NONE",
            "Retrieved (score)": retrieved_text,
            "Top 1 / rejected": "Yes" if top1 else "No",
            "In top 4": "Yes" if in_top4 else "No",
        })

    table = pd.DataFrame(rows)
    output_file = PROJECT_FOLDER / "results" / "retrieval_eval_results.csv"
    table.to_csv(output_file, index=False, encoding="utf-8-sig")

    def count(prefix, column):
        group = table[table["ID"].str.match(prefix)]
        return f"{(group[column] == 'Yes').sum()}/{len(group)}"

    print("Handbook Q01-Q07: expected FAQ ranked first   ", count(r"Q0[1-7]$", "Top 1 / rejected"))
    print("Handbook Q01-Q07: all expected FAQs in top 4  ", count(r"Q0[1-7]$", "In top 4"))
    print("Handbook Q08-Q10: nothing retrieved           ", count(r"Q(0[89]|10)$", "Top 1 / rejected"))
    print("Reworded R01-R25: expected FAQ ranked first   ", count(r"R", "Top 1 / rejected"))
    print("Reworded R01-R25: expected FAQ in top 4       ", count(r"R", "In top 4"))
    print("Out-of-scope N01-N06: nothing retrieved       ", count(r"N", "Top 1 / rejected"))
    print("\nPer-question results saved to:", output_file)


if __name__ == "__main__":
    main()
