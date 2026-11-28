# Changelog: SEO-GEO-AEO-Audit

## 1.1.0 (2026-11-28): ready for reuse

Final decisions at release
- Rubric 1.1.0 adopted for all future client audits, subject to the documented rules.
- Historical scores are preserved and labelled with their rubric version (1.0.0). Recalculated 1.1.0 scores are stored separately and labelled. Scores from different rubric versions are not presented as comparable; `score_audit.py` states comparability in every output.
- `site_checks.py` classifies non-HTML resources separately from HTML orphans. A reference from a machine-readable file (for example `llms.txt`) is recorded as a machine-readable reference, not as an HTML link and not as an orphan defect.
- Investigation of the pilot FAQ finding: the three questions are visible on the page and absent from FAQPage markup. The finding is valid. It was not caused by the extractor. The zero-mismatch result tests the opposite direction (markup questions missing from visible text) and does not contradict it.


Added
- `scripts/site_checks.py`: soft-404 detection, raw versus rendered parity, internal-link graph (navigation separated structurally), FAQ markup versus visible questions, brand-name consistency. Reads saved files only; configuration per client.
- `scripts/lab_cwv.js`: laboratory Core Web Vitals with Node Playwright; fixed and recorded conditions (device, CPU throttle, network preset), repeat runs, summary, explicit limitations; labelled as lab data.
- `scripts/preflight.py`: reports Python Playwright, Node Playwright and Chromium availability and recommends a rendering method. Installs nothing.
- `scripts/score_audit.py` 1.1.0: fraction rules (`SR-DEFECT-SHARE`, `SR-ANSWER-SHORT`, `SR-LAB-CWV`, `SR-CITABILITY-HEUR`, `SR-QUESTION-COVERAGE`) and `MANUAL-ANCHOR`; recorded fractions are checked against rules; legacy 1.0.0 evidence reproduces exactly.
- `scripts/aeo_extract.py`: `details_qa` field (backward compatible) pairing `<details><summary>` questions with answers.
- References: `specialist-routing.md`, `capture-fallbacks.md`, `competitor-rule.md`.
- Tests: rules, scorer consistency, site checks (synthetic and optional pilot artifacts), preflight, lab script on localhost, references.
- Report template 1.1.0: severity definitions, verified / potential / not-measured sections, tool substitutions, exact URLs, root causes, developer instructions, verification, rollback, approvals, specialist invocation log, demand disclosure, competitor rule.

Changed (justified)
- AEO-02 no longer capped at 0.5 automatically. Measures question coverage against documented sources (T1, T2, T3); T3 capped at 0.75 by rule; demand validation disclosed separately. Weights unchanged.
- Provisional scores explain each limitation.
- Rubric file 1.1.0 with `fraction_rules` documentation; weights unchanged.

Preserved
- Weights, criteria IDs, scoring formula and overall weighting (40/30/30).
- Legacy evidence (rubric 1.0.0) reproduces its published scores exactly.

Known limitations
- `aeo_extract.py` `direct_answers` reads only the first paragraph under a heading; answers in `<div>` inside `<details>` are reported by `details_qa` instead.
- `lab_cwv.js` does not measure INP.
- `site_checks.py` parity uses HTML text, while the 2026-11-28 pilot used rendered `innerText`; pilot and v1.1 parity values are not directly comparable.

## 1.0.0 (2026-11-28)
- Initial skill: rubric, scoring, evidence ledger, AEO extraction, templates, specialist registry, provenance record.
