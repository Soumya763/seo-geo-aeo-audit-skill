"""Tests for the fraction rules and scorer 1.1.0 (scripts/score_audit.py)."""
import copy
import json
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))
import score_audit as sa  # noqa: E402

HIST_EVIDENCE = None  # optional: set SEO_PILOT_ARTIFACTS to check historical reproduction


class TestRules(unittest.TestCase):
    def test_defect_share_bands(self):
        self.assertEqual(sa.rule_defect_share({"defective": 0, "total": 28})[0], 1.0)
        self.assertEqual(sa.rule_defect_share({"defective": 2, "total": 28})[0], 0.75)   # 7.1%, not priority
        self.assertEqual(sa.rule_defect_share({"defective": 4, "total": 28})[0], 0.5)    # 14.3%
        self.assertEqual(sa.rule_defect_share({"defective": 10, "total": 28})[0], 0.25)  # 35.7%
        self.assertEqual(sa.rule_defect_share({"defective": 20, "total": 28})[0], 0.0)   # 71%

    def test_priority_defect_caps_at_half(self):
        self.assertEqual(sa.rule_defect_share({"defective": 1, "total": 28, "priority_defect": True})[0], 0.5)
        self.assertEqual(sa.rule_defect_share({"defective": 0, "total": 28, "priority_defect": True})[0], 1.0)

    def test_defect_share_rejects_bad_inputs(self):
        with self.assertRaises(sa.EvidenceError):
            sa.rule_defect_share({"defective": 1, "total": 0})
        with self.assertRaises(sa.EvidenceError):
            sa.rule_defect_share({"defective": 5, "total": 3})

    def test_answer_short_bands(self):
        self.assertEqual(sa.rule_answer_short({"short": 96, "total": 157})[0], 0.75)  # 61%
        self.assertEqual(sa.rule_answer_short({"short": 130, "total": 157})[0], 1.0)  # 83%
        self.assertEqual(sa.rule_answer_short({"short": 50, "total": 100})[0], 0.5)

    def test_lab_cwv_lab_cap(self):
        self.assertEqual(sa.rule_lab_cwv({"lcp_ms_max": 1148, "cls_max": 0.001})[0], 0.5)
        self.assertEqual(sa.rule_lab_cwv({"lcp_ms_max": 3000, "cls_max": 0.2})[0], 0.25)
        self.assertEqual(sa.rule_lab_cwv({"lcp_ms_max": 5000, "cls_max": 0.2})[0], 0.0)

    def test_lab_cwv_field_overrides_lab(self):
        v, note = sa.rule_lab_cwv({"lcp_ms_max": 9000, "cls_max": 0.5, "field_available": True,
                                   "field_lcp_p75_ms": 2000, "field_cls_p75": 0.05})
        self.assertEqual(v, 1.0)
        self.assertIn("field", note)

    def test_citability_bands(self):
        self.assertEqual(sa.rule_citability({"avg_score": 40.6, "blocks": 34})[0], 0.5)
        self.assertEqual(sa.rule_citability({"avg_score": 72, "blocks": 10})[0], 1.0)
        with self.assertRaises(sa.EvidenceError):
            sa.rule_citability({"avg_score": 50, "blocks": 2})

    def test_question_coverage_t3_cap_is_not_automatic_half(self):
        v, note = sa.rule_question_coverage({"coverage": 1.0, "source_tier": "T3", "documented_sources": ["faq page"],
                                             "demand_validated": False, "demand_disclosure": "no GSC data"})
        self.assertEqual(v, 0.75)
        self.assertIn("cap 0.75", note)

    def test_question_coverage_t1_full_band(self):
        v, _ = sa.rule_question_coverage({"coverage": 0.9, "source_tier": "T1", "documented_sources": ["GSC export"],
                                          "demand_validated": True})
        self.assertEqual(v, 1.0)

    def test_question_coverage_requires_demand_disclosure_when_unvalidated(self):
        with self.assertRaises(sa.EvidenceError):
            sa.rule_question_coverage({"coverage": 0.9, "source_tier": "T2", "documented_sources": ["list"],
                                       "demand_validated": False, "demand_disclosure": ""})

    def test_manual_anchor(self):
        self.assertEqual(sa.rule_manual({"anchor": "0.75"})[0], 0.75)
        with self.assertRaises(sa.EvidenceError):
            sa.rule_manual({"anchor": "0.6"})


def _base(version="1.1.0"):
    rubric, criteria = sa.load_rubric()
    entries = {cid: {"status": "scored", "rule": "MANUAL-ANCHOR", "inputs": {"anchor": "1"},
                     "evidence_status": "confirmed", "ledger_ids": ["EV-T"], "reason": "t"} for cid in criteria}
    return {"audit_id": "t", "rubric_version": version, "criteria": entries}


class TestScorer(unittest.TestCase):
    def test_all_anchor_one_gives_100(self):
        r = sa.compute(_base())
        self.assertEqual(r["overall"]["score"], 100.0)
        self.assertEqual(r["scorer_version"], "1.1.0")

    def test_strict_evidence_requires_rule(self):
        ev = _base()
        ev["criteria"]["SEO-01"] = {"status": "scored", "fraction": 1, "evidence_status": "confirmed",
                                    "ledger_ids": ["E"], "reason": "r"}
        with self.assertRaises(sa.EvidenceError):
            sa.compute(ev)

    def test_recorded_fraction_must_match_rule(self):
        ev = _base()
        ev["criteria"]["SEO-02"] = {"status": "scored", "rule": "SR-DEFECT-SHARE", "fraction": 1,
                                    "inputs": {"defective": 1, "total": 28, "priority_defect": True},
                                    "evidence_status": "confirmed", "ledger_ids": ["E"], "reason": "r"}
        with self.assertRaises(sa.EvidenceError):
            sa.compute(ev)

    def test_rule_result_is_recorded_per_criterion(self):
        ev = _base()
        ev["criteria"]["SEO-02"] = {"status": "scored", "rule": "SR-DEFECT-SHARE",
                                    "inputs": {"defective": 1, "total": 28, "priority_defect": True},
                                    "evidence_status": "confirmed", "ledger_ids": ["E"], "reason": "r"}
        r = sa.compute(ev)
        self.assertEqual(r["criteria"]["SEO-02"]["fraction"], 0.5)
        self.assertEqual(r["criteria"]["SEO-02"]["rule"], "SR-DEFECT-SHARE")
        self.assertIn("priority", r["criteria"]["SEO-02"]["rule_result"])

    def test_legacy_evidence_still_accepts_recorded_fraction(self):
        ev = {"audit_id": "legacy", "criteria": {"SEO-01": {"status": "scored", "fraction": 0.5,
              "evidence_status": "confirmed", "ledger_ids": ["E"], "reason": "r"}}}
        r = sa.compute(ev)
        self.assertEqual(r["criteria"]["SEO-01"]["fraction"], 0.5)
        self.assertIsNone(r["criteria"]["SEO-01"]["rule"])

    def test_provisional_reasons_name_criteria(self):
        ev = _base()
        ev["criteria"]["AEO-02"] = {"status": "scored", "rule": "SR-QUESTION-COVERAGE",
                                    "inputs": {"coverage": 1.0, "source_tier": "T3", "documented_sources": ["faq"],
                                               "demand_validated": False, "demand_disclosure": "no query data"},
                                    "evidence_status": "potential", "ledger_ids": ["E"], "reason": "site-internal"}
        r = sa.compute(ev)
        self.assertEqual(r["disciplines"]["AEO"]["status"], "provisional")
        self.assertTrue(any("AEO-02" in x for x in r["disciplines"]["AEO"]["reasons"]))

    def test_rubric_weights_and_rule_docs_present(self):
        rubric, criteria = sa.load_rubric()
        for d in ("SEO", "GEO", "AEO"):
            self.assertEqual(sum(c["weight"] for c in criteria.values() if c["discipline"] == d), 100)
        self.assertEqual(set(rubric["fraction_rules"]), {"SR-DEFECT-SHARE", "SR-ANSWER-SHORT", "SR-LAB-CWV",
                                                          "SR-CITABILITY-HEUR", "SR-QUESTION-COVERAGE", "MANUAL-ANCHOR"})

    def test_historical_pilot_scores_reproduce_when_artifacts_present(self):
        import os
        root = os.environ.get("SEO_PILOT_ARTIFACTS")
        if not root:
            self.skipTest("SEO_PILOT_ARTIFACTS not set")
        ev = json.loads((Path(root) / "evidence.json").read_text())
        r = sa.compute(ev)
        scores = json.loads((Path(root) / "scores.json").read_text())
        for d in ("SEO", "GEO", "AEO"):
            self.assertEqual(r["disciplines"][d]["score"], scores["disciplines"][d]["score"], d)
        self.assertEqual(r["overall"]["score"], scores["overall"]["score"])


if __name__ == "__main__":
    unittest.main()
