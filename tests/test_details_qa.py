"""Tests for the backward-compatible details_qa field in scripts/aeo_extract.py."""
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))
import aeo_extract as ae  # noqa: E402

FAQ = """<!doctype html><html><body><main><h1>FAQ</h1>
<details><summary><h3>How often should I service my car?</h3></summary>
<div>Every six months or ten thousand kilometres, whichever comes first, according to the schedule in your handbook.</div></details>
<details><summary><h3>Do you fit electric vehicles</h3></summary>
<div>Yes. We fit tyres to electric vehicles and balance them with the correct load rating.</div></details>
<details><summary>Plain summary</summary><div>Not a question.</div></details>
</main></body></html>"""


class TestDetailsQa(unittest.TestCase):
    def setUp(self):
        self.sig = ae.analyze(FAQ, base_url="https://faq.example/")

    def test_pairs_summary_question_with_div_answer(self):
        items = self.sig["details_qa"]
        self.assertEqual(len(items), 3)
        self.assertEqual(items[0]["question"], "How often should I service my car?")
        self.assertTrue(items[0]["is_question"])

    def test_answer_word_counts_exclude_summary(self):
        first = self.sig["details_qa"][0]
        # literal count: "Every six months or ten thousand kilometres, whichever comes first, according to the schedule in your handbook." = 17 words
        self.assertEqual(first["answer_word_count"], 17)

    def test_question_detection_for_non_question_summary(self):
        self.assertFalse(self.sig["details_qa"][2]["is_question"])

    def test_summary_counts(self):
        s = self.sig["details_qa_summary"]
        self.assertEqual(s["items"], 3)
        self.assertEqual(s["questions"], 2)
        self.assertEqual(s["answers_under_60_words"], 3)

    def test_legacy_fields_unchanged(self):
        for key in ("direct_answers", "headings", "json_ld", "meta", "lists", "tables", "hidden_content", "main_text"):
            self.assertIn(key, self.sig)


if __name__ == "__main__":
    unittest.main()
