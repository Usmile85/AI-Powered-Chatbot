"""
run_test_cases.py
-----------------
Runs the 10 sample test questions from the project handbook (Part B3)
through the chatbot and saves a test log in the format of the handbook (C8).

Run from the project folder:
    python tests/run_test_cases.py

The DeepSeek key is read from the DEEPSEEK_API_KEY environment variable
or from .streamlit/secrets.toml. Without a key, the offline mode is tested.

IMPORTANT: The Pass/Fail column is left for YOU to fill in after reading
each actual answer. Do not invent results (handbook C3: Originality and Integrity).
"""

import os
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

# Let Python find chatbot.py etc. in the main project folder
PROJECT_FOLDER = Path(__file__).parent.parent
sys.path.append(str(PROJECT_FOLDER))

from chatbot import get_answer                    # noqa: E402
from knowledge_base import DEFAULT_FAQ_FILE, load_faq_csv  # noqa: E402


def read_api_key():
    key = os.getenv("DEEPSEEK_API_KEY")
    if key:
        return key
    secrets_file = PROJECT_FOLDER / ".streamlit" / "secrets.toml"
    if secrets_file.exists():
        for line in secrets_file.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("DEEPSEEK_API_KEY"):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def main():
    faqs = load_faq_csv(DEFAULT_FAQ_FILE)
    tests = pd.read_csv(PROJECT_FOLDER / "data" / "test_questions.csv")
    api_key = read_api_key()
    print("Mode:", "DeepSeek" if api_key else "Offline (no API key)")

    rows = []
    for _, test in tests.iterrows():
        result = get_answer(test["user_input"], faqs, api_key=api_key)
        source_ids = ", ".join(faq["faq_id"] for faq in result["sources"])

        print(f"\n{test['test_id']}: {test['user_input']}")
        print("  ->", result["answer"])

        rows.append({
            "Test ID": test["test_id"],
            "Input": test["user_input"],
            "Expected Output": test["expected_behaviour"],
            "Actual Output": result["answer"],
            "Pass/Fail": "",   # fill in yourself after checking
            "Notes": f"mode={result['mode']}; status={result['status']}; FAQs used={source_ids or 'none'}",
        })

    results_folder = PROJECT_FOLDER / "results"
    results_folder.mkdir(exist_ok=True)
    file_name = results_folder / f"test_log_{datetime.now():%Y%m%d_%H%M}.csv"
    pd.DataFrame(rows).to_csv(file_name, index=False, encoding="utf-8-sig")
    print("\nTest log saved to:", file_name)


if __name__ == "__main__":
    main()
