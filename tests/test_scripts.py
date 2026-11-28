#!/usr/bin/env python3
"""Validation tests for scripts/score_audit.py and scripts/aeo_extract.py.

Run:  python3 -m unittest discover -s <skill-dir>/tests -v
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL / "scripts"
FIXTURE = SKILL / "tests" / "fixtures" / "sample_faq.html"
sys.path.insert(0, str(SCRIPTS))
# Word count of the first answer paragraph in fixtures/sample_faq.html (counted by hand, verified below).
EXPECTED_FIRST_ANSWER_WORDS = 33  # whitespace-split count of the first answer paragraph in the fixture

import aeo_extract  # noqa: E402
import score_audit  # noqa: E402


def full_evidence(**overrides):
    """All criteria scored at 1.0 with confirmed evidence, unless overridden."""
    rubric, criteria = score_audit.load_rubric()
    entries = {}
    for cid in criteria:
        entries[cid] = {
            "status": "scored", "fraction": 1, "evidence_status": "confirmed",
            "ledger_ids": ["EV-TEST-001"], "reason": "test",
        }
    for cid, value in overrides.items():
        entries[cid] = value
    return {"audit_id": "test", "criteria": entries}


class TestRubric(unittest.TestCase):
    def test_weights_sum_to_100_per_discipline(self):
        _, criteria = score_audit.load_rubric()
        for disc in ("SEO", "GEO", "AEO"):
            total = sum(c["weight"] for c in criteria.values() if c["discipline"] == disc)
            self.assertEqual(total, 100, disc)

    def test_criterion_counts(self):
        _, criteria = score_audit.load_rubric()
        counts = {d: sum(1 for c in criteria.values() if c["discipline"] == d) for d in ("SEO", "GEO", "AEO")}
        self.assertEqual(counts, {"SEO": 10, "GEO": 10, "AEO": 9})


class TestScoring(unittest.TestCase):
    def test_full_marks_give_100_in_each_discipline_and_overall(self):
        result = score_audit.compute(full_evidence())
        for d in ("SEO", "GEO", "AEO"):
            self.assertEqual(result["disciplines"][d]["score"], 100.0)
            self.assertEqual(result["disciplines"][d]["status"], "published")
        self.assertEqual(result["overall"]["score"], 100.0)

    def test_disciplines_are_independent(self):
        # SEO all 1.0, GEO all 0.0, AEO all 0.5: scores must differ, none copied.
        rubric, criteria = score_audit.load_rubric()
        ev = {"criteria": {}}
        fractions = {"SEO": 1, "GEO": 0, "AEO": 0.5}
        for cid, c in criteria.items():
            ev["criteria"][cid] = {"status": "scored", "fraction": fractions[c["discipline"]],
                                   "evidence_status": "confirmed", "ledger_ids": ["EV-1"], "reason": "t"}
        result = score_audit.compute(ev)
        self.assertEqual(result["disciplines"]["SEO"]["score"], 100.0)
        self.assertEqual(result["disciplines"]["GEO"]["score"], 0.0)
        self.assertEqual(result["disciplines"]["AEO"]["score"], 50.0)
        # overall = 0.4*100 + 0.3*0 + 0.3*50 = 55
        self.assertEqual(result["overall"]["score"], 55.0)

    def test_missing_data_withholds_score_when_coverage_low(self):
        rubric, criteria = score_audit.load_rubric()
        ev = full_evidence()
        # Make GEO almost entirely not_available: coverage far below 60%.
        for cid, c in criteria.items():
            if c["discipline"] == "GEO":
                ev["criteria"][cid] = {"status": "not_available", "reason": "no data"}
        result = score_audit.compute(ev)
        self.assertIsNone(result["disciplines"]["GEO"]["score"])
        self.assertEqual(result["disciplines"]["GEO"]["status"], "withheld")
        self.assertIsNone(result["overall"]["score"])
        self.assertIn("GEO", result["overall"]["reasons"][0])

    def test_provisional_when_coverage_between_60_and_80(self):
        rubric, criteria = score_audit.load_rubric()
        ev = full_evidence()
        # Drop AEO-01 (weight 20) -> AEO coverage 80/100... use AEO-01 + AEO-02 (34) -> 66%.
        ev["criteria"]["AEO-01"] = {"status": "not_available", "reason": "no data"}
        ev["criteria"]["AEO-02"] = {"status": "not_available", "reason": "no data"}
        result = score_audit.compute(ev)
        aeo = result["disciplines"]["AEO"]
        self.assertEqual(aeo["coverage"], 66.0)
        self.assertEqual(aeo["status"], "provisional")
        self.assertIsNotNone(aeo["score"])

    def test_not_applicable_removes_weight_from_denominator(self):
        ev = full_evidence(**{"AEO-09": {"status": "not_applicable", "reason": "informational site"}})
        result = score_audit.compute(ev)
        aeo = result["disciplines"]["AEO"]
        self.assertEqual(aeo["applicable_weight"], 94)
        self.assertEqual(aeo["coverage"], 100.0)
        self.assertEqual(aeo["status"], "published")

    def test_potential_only_evidence_marks_provisional(self):
        ev = full_evidence(**{"SEO-08": {"status": "scored", "fraction": 0.5, "evidence_status": "potential",
                                         "ledger_ids": ["EV-2"], "reason": "lab data only"}})
        result = score_audit.compute(ev)
        seo = result["disciplines"]["SEO"]
        self.assertEqual(seo["status"], "provisional")
        self.assertIn("SEO-08", seo["potential_only"])

    def test_missing_criteria_default_to_not_available(self):
        ev = {"criteria": {}}
        result = score_audit.compute(ev)
        for d in ("SEO", "GEO", "AEO"):
            self.assertIsNone(result["disciplines"][d]["score"])

    def test_weighted_points_are_correct(self):
        # SEO-01 (12) at 0.5 and SEO-02 (12) at 1.0, all other SEO not available -> coverage 24%
        ev = {"criteria": {
            "SEO-01": {"status": "scored", "fraction": 0.5, "evidence_status": "confirmed", "ledger_ids": ["E"], "reason": "r"},
            "SEO-02": {"status": "scored", "fraction": 1, "evidence_status": "confirmed", "ledger_ids": ["E"], "reason": "r"},
        }}
        seo = score_audit.compute(ev)["disciplines"]["SEO"]
        self.assertEqual(seo["coverage"], 24.0)
        self.assertIsNone(seo["score"])  # below 60% coverage


class TestEvidenceValidation(unittest.TestCase):
    def run_cli(self, payload):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump(payload, fh)
            path = fh.name
        return subprocess.run([sys.executable, str(SCRIPTS / "score_audit.py"), path],
                              capture_output=True, text=True)

    def test_rejects_bad_fraction(self):
        r = self.run_cli(full_evidence(**{"SEO-01": {"status": "scored", "fraction": 0.6,
                                                     "evidence_status": "confirmed", "ledger_ids": ["E"], "reason": "r"}}))
        self.assertEqual(r.returncode, 2)
        self.assertIn("fraction", r.stderr)

    def test_rejects_scored_without_ledger_id(self):
        r = self.run_cli(full_evidence(**{"SEO-01": {"status": "scored", "fraction": 1,
                                                     "evidence_status": "confirmed", "ledger_ids": [], "reason": "r"}}))
        self.assertEqual(r.returncode, 2)
        self.assertIn("ledger_id", r.stderr)

    def test_rejects_unknown_criterion(self):
        r = self.run_cli({"criteria": {"XYZ-99": {"status": "not_available", "reason": "x"}}})
        self.assertEqual(r.returncode, 2)
        self.assertIn("unknown", r.stderr)

    def test_rejects_not_available_without_reason(self):
        r = self.run_cli({"criteria": {"SEO-01": {"status": "not_available"}}})
        self.assertEqual(r.returncode, 2)

    def test_markdown_output_runs(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump(full_evidence(), fh)
            path = fh.name
        r = subprocess.run([sys.executable, str(SCRIPTS / "score_audit.py"), path, "--markdown"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("| SEO | 100.0 |", r.stdout)


class TestAeoExtract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = FIXTURE.read_text(encoding="utf-8")
        cls.sig = aeo_extract.analyze(cls.html, base_url="https://www.example.com/pricing")

    def test_question_headings_counted(self):
        # "How much...?", "What affects...?", "Widget versus gadget" (no), "Can I get...?", "FAQ" (no), "Do widgets ship...?" is in details not heading
        self.assertEqual(self.sig["question_heading_count"], 3)

    def test_direct_answer_word_count_and_range(self):
        first = self.sig["direct_answers"][0]
        self.assertEqual(first["heading"], "How much does a widget cost?")
        self.assertTrue(first["answer_found"])
        self.assertTrue(first["under_60_words"])
        self.assertEqual(first["answer_word_count"], EXPECTED_FIRST_ANSWER_WORDS)
        self.assertEqual(first["within_40_60_words"], 40 <= EXPECTED_FIRST_ANSWER_WORDS <= 60)
        self.assertTrue(first["first_sentence"].startswith("Widgets start at"))

    def test_question_without_paragraph_reports_no_answer(self):
        # "What affects widget pricing?" is followed by a list, not a paragraph before next heading
        item = next(a for a in self.sig["direct_answers"] if a["heading"] == "What affects widget pricing?")
        self.assertFalse(item["answer_found"])

    def test_lists_and_tables_outside_chrome(self):
        self.assertEqual(self.sig["lists"]["unordered"], 1)  # nav list excluded
        self.assertEqual(self.sig["tables"], 1)

    def test_json_ld_faq_and_entity(self):
        jl = self.sig["json_ld"]
        self.assertTrue(jl["faq_page_present"])
        self.assertEqual(jl["faq_question_count"], 2)
        self.assertTrue(jl["organization_present"])
        self.assertEqual(jl["same_as_count"], 2)
        self.assertTrue(jl["person_present"])  # nested author Person is collected
        self.assertEqual(jl["date_published"], "2026-03-01")
        self.assertEqual(jl["date_modified"], "2026-05-10")
        self.assertEqual(jl["parse_errors"], 1)
        self.assertTrue(jl["author_in_schema"])

    def test_snippet_directive_detected(self):
        self.assertIn("nosnippet", self.sig["meta"]["snippet_directives"])

    def test_hidden_and_details_content(self):
        self.assertGreaterEqual(self.sig["hidden_content"]["hidden_block_count"], 1)
        self.assertEqual(self.sig["hidden_content"]["details_count"], 1)

    def test_visible_dates_and_phone_and_hours(self):
        mt = self.sig["main_text"]
        self.assertTrue(any(d["value"] == "March 3, 2026" for d in mt["visible_dates"]))
        self.assertTrue(mt["phone_found"])
        self.assertGreaterEqual(mt["hours_pattern_count"], 1)
        self.assertTrue(mt["byline_found"])

    def test_external_citations_in_main_only(self):
        # bls.gov is external in main; example-partner.com is in footer and excluded.
        self.assertEqual(self.sig["outbound_citations_main"], 1)

    def test_definition_pattern(self):
        self.assertTrue(any("A widget is" in d["text"] for d in self.sig["definition_patterns"]))

    def test_output_is_json_serializable_and_cli_runs(self):
        json.dumps(self.sig)
        r = subprocess.run([sys.executable, str(SCRIPTS / "aeo_extract.py"), str(FIXTURE),
                            "--base-url", "https://www.example.com/"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["question_heading_count"], 3)

    def test_cli_missing_file_exit_code(self):
        r = subprocess.run([sys.executable, str(SCRIPTS / "aeo_extract.py"), "/nonexistent.html"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
