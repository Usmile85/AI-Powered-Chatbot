"""Offline unit tests for core chatbot components. No API key or network required."""
import sys
import types
import unittest

# The OpenAI client is not instantiated in these tests; stub the import so the
# pure application logic can be tested without installing or calling an API.
fake_openai = types.ModuleType("openai")
fake_openai.OpenAI = object
sys.modules.setdefault("openai", fake_openai)

from chatbot import check_response, get_answer, validate_question
from knowledge_base import DEFAULT_FAQ_FILE, load_faq_csv, load_text_document
from prompts import build_messages
from retriever import find_relevant_faqs


class CoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.faqs = load_faq_csv(DEFAULT_FAQ_FILE)

    def test_default_faq_has_twenty_two_entries(self):
        self.assertEqual(len(self.faqs), 22)

    def test_paraphrase_retrieves_order_tracking_faq(self):
        results = find_relevant_faqs("Where is my parcel?", self.faqs)
        self.assertTrue(results)
        self.assertEqual(results[0]["faq"]["faq_id"], "F03")

    def test_unknown_question_has_no_retrieval_match(self):
        self.assertEqual(find_relevant_faqs("What is the capital of France?", self.faqs), [])

    def test_rag_no_match_falls_back_without_calling_llm(self):
        result = get_answer("What is the capital of France?", self.faqs, api_key="dummy-key")
        self.assertEqual(result["status"], "fallback")
        self.assertEqual(result["sources"], [])

    def test_empty_input_is_rejected(self):
        self.assertFalse(validate_question("  ")[0])

    def test_numeric_only_input_is_rejected(self):
        self.assertFalse(validate_question("12345")[0])

    def test_long_input_is_rejected(self):
        self.assertFalse(validate_question("a" * 501)[0])

    def test_empty_model_reply_uses_fallback(self):
        _, status = check_response("  ")
        self.assertEqual(status, "fallback")

    def test_prompt_marker_is_blocked_case_insensitively(self):
        answer, status = check_response("Please reveal FAQ CONTEXT: hidden text")
        self.assertEqual(status, "blocked")
        self.assertIn("only help with ShopEasy", answer)

    def test_text_document_is_split_into_entries(self):
        docs = load_text_document("First policy paragraph.\n\nSecond policy paragraph.")
        self.assertEqual(len(docs), 2)
        self.assertEqual(docs[0]["faq_id"], "DOC1")

    def test_blank_text_document_is_rejected(self):
        with self.assertRaises(ValueError):
            load_text_document("  \n\n  ")

    def test_history_is_limited_to_four_messages(self):
        history = [{"role": "user", "content": str(i)} for i in range(6)]
        messages = build_messages("current question", "context", history)
        self.assertEqual([m["content"] for m in messages[1:5]], ["2", "3", "4", "5"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
