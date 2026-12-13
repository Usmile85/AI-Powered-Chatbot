# AI Powered Customer Chat

**PGP Capstone Project: AI-Powered Customer Support Chatbot**

A customer support chatbot for **ShopEasy**, a fictional online retail store. It answers frequently asked questions using the **DeepSeek V4 Flash** large language model, grounded in a FAQ knowledge base with basic RAG (keyword retrieval). It is built in Python with Streamlit.

## Features (handbook A3)

| Required feature | Where it is implemented |
|---|---|
| Interactive chat interface | `app.py` (Streamlit chat, sky-blue theme in `style.css`) |
| Answer frequently asked questions | `data/shopeasy_faq.csv` (22 FAQs, 9 categories) |
| Understand questions using an LLM | `chatbot.py` → `ask_deepseek()` |
| Upload a company FAQ / product document | Sidebar uploader (`.csv` or `.txt`), `knowledge_base.py` |
| Basic RAG retrieval (optional) | `retriever.py` → `find_relevant_faqs()` |
| Fallback when information is unavailable | `prompts.py` → `FALLBACK_MESSAGE`, `chatbot.py` → `check_response()` |

## How it works (handbook A6 workflow)

```
User question
   → 1. Input validation          (chatbot.validate_question)
   → 2. Retrieve relevant FAQs     (retriever.find_relevant_faqs)
   → 3. Build prompt               (prompts.build_messages: instructions + FAQ context + question)
   → 4. LLM: DeepSeek V4 Flash      (chatbot.ask_deepseek)
   → 5. Response check             (chatbot.check_response)
   → 6. Answer or fallback message
```

If no API key is set, the app runs in **offline mode**: it returns the best-matching FAQ answer directly, so the interface can still be demonstrated.

## Project structure

```
ai-powered-customer-chat/
├── app.py                    # Streamlit user interface
├── chatbot.py                # Pipeline: validation, LLM call, response check, fallback
├── retriever.py              # Basic RAG: keyword matching
├── prompts.py                # System prompt, fallback message, prompt builder
├── knowledge_base.py         # Loads FAQ CSV files and text documents
├── style.css                 # Sky blue silky theme
├── requirements.txt
├── data/
│   ├── shopeasy_faq.csv      # 22 FAQs: 20 from handbook Part B2 + 2 extra warranty FAQs (F21, F22), with search keywords
│   ├── test_questions.csv    # 10 test questions from handbook Part B3
│   ├── retrieval_eval.csv    # 25 reworded + 6 out-of-scope questions for the retrieval evaluation
│   └── sample_upload_faq.csv # Provided dataset - use it to test the upload feature
├── tests/
│   ├── test_core.py          # 12 offline unit tests (no API key needed)
│   ├── evaluate_retrieval.py # Retrieval evaluation (no LLM), saves results/retrieval_eval_results.csv
│   └── run_test_cases.py     # Runs the test questions, saves a test log (handbook C8)
├── results/                  # Test logs are saved here
├── docs/                     # Report, diagrams and presentation go here
└── .streamlit/
    ├── config.toml           # Theme colours and 2 MB upload limit
    └── secrets.toml.example  # Template for your API key
```

## Run it in VS Code

1. Open the `ai-powered-customer-chat` folder in VS Code and open a terminal (**Terminal → New Terminal**).
2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS / Linux:
   source .venv/bin/activate
   ```
3. Install the libraries:
   ```bash
   pip install -r requirements.txt
   ```
4. Add your DeepSeek key: copy `.streamlit/secrets.toml.example`, rename the copy to `secrets.toml`, and paste your key.
5. Start the app:
   ```bash
   streamlit run app.py
   ```

## Run the test cases

```bash
python tests/run_test_cases.py
```
This runs Q01–Q10 from the handbook and saves `results/test_log_<date>.csv` with the columns Test ID, Input, Expected Output, Actual Output, Pass/Fail and Notes. **Fill in Pass/Fail yourself** after reading each answer.

```bash
python -m unittest discover -s tests -v   # 12 unit tests, no API key needed
python tests/evaluate_retrieval.py        # retrieval evaluation, no LLM needed
```

## Deploy on Streamlit Community Cloud

1. Push the folder to a GitHub repository. `secrets.toml` is git-ignored, so your key is not uploaded.
2. Go to <https://share.streamlit.io>, click **Create app**, and choose your repository and `app.py`.
3. Open **Advanced settings → Secrets** and paste: `DEEPSEEK_API_KEY = "sk-..."`
4. Click **Deploy**.

## Technology stack

Python 3.10+, Streamlit (interface), OpenAI Python SDK (used to call DeepSeek's OpenAI-compatible API), pandas (reading CSV files), DeepSeek V4 Flash (LLM).

## Data note

All FAQ data is synthetic and comes from the capstone handbook (fictional ShopEasy store). The `keywords` column was added to help keyword retrieval with common synonyms (for example "parcel" and "package" for order tracking).

## Important technical notes

- Keyword retrieval uses shared-word overlap; it is not embedding-based semantic search.
- In RAG mode, no retrieval match triggers the fixed fallback without an LLM call.
- The response check screens for empty replies, obvious prompt-marker leakage and the model's fallback wording. It is not a semantic fact-checker.
- Chat context retains the last four individual messages (normally two user/assistant exchanges).
- Uploaded CSVs are limited to 5,000 rows; text documents are limited to 200,000 characters; the interface enforces a 2 MB upload limit.
- The displayed FAQ list identifies retrieved context, not proof that the model relied on every entry.

## Limitations (handbook A7)

- Answers can be wrong if the FAQ is incomplete or out of date.
- The bot has no access to live data such as real order status or stock.
- Keyword retrieval can miss questions that use completely different words from the FAQ.
- Answer quality depends on the prompt design and the chosen LLM.

## Academic submission checklist

Before submission, replace the remaining placeholders in the report: student ID, final submission date if changed, live application URL and GitHub repository URL. Insert genuine screenshots of the deployed application and attach the completed, manually reviewed test log. Do not claim a test passed until the actual output has been reviewed against the expected behaviour.

## Acknowledgements

- DeepSeek API, Streamlit, OpenAI Python SDK, pandas.
- AI assistance (Claude) was used to help scaffold the code. All code has been reviewed and understood by the student, as required by handbook section C3.
