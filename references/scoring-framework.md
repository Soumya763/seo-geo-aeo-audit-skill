# Scoring Framework (rubric 1.1.0, scorer 1.1.0)

Three independent scores out of 100 (SEO, GEO, AEO) plus an overall score. Weights live in `scripts/rubric.json`. This document explains the rules that `scripts/score_audit.py` applies. If the two ever disagree, the code and rubric.json win, and this document must be corrected.

## Principles

1. **Separate scores.** SEO, GEO and AEO use different criteria. Never copy or derive one from another.
2. **Fixed weights.** Weights are unchanged from 1.0.0 (SEO 100, GEO 100, AEO 100 across their criteria). Historical scores therefore reproduce.
3. **Objective where possible.** A criterion with a numeric rule takes its fraction from recorded inputs. The scorer recomputes it and rejects a recorded fraction that disagrees.
4. **Documented judgment where not.** A criterion without a numeric rule uses `MANUAL-ANCHOR`: the fraction must equal one anchor (1, 0.75, 0.5, 0.25, 0). The reason states how the evidence matches the anchor.
5. **Every criterion cites evidence.** Each scored criterion has at least one ledger ID and a reason.
6. **Missing data is not a fail.** `not_available` removes the criterion's points from the score and lowers coverage. It is never scored as 0.
7. **Non-applicable is not missing.** `not_applicable` removes the weight from the denominator and needs a reason.
8. **Withhold, do not guess.** A discipline is withheld below 60% coverage. Overall is withheld unless all three are published.
9. **Show the context.** Each score is shown with coverage, provisional reasons, rule results and the list of not-available criteria.

## Fraction rules

Values are fractions in {0, 0.25, 0.5, 0.75, 1}. Shares use the sample size stated in the evidence.

### SR-DEFECT-SHARE (defects in a sample)
Inputs: `defective`, `total`, `priority_defect` (true when the defective URL is in the sitemap, the navigation, or a primary service page).

| Defect share s | Fraction |
|---|---|
| 0 defects | 1 |
| s ≤ 10% | 0.75 |
| 10% < s ≤ 25% | 0.5 |
| 25% < s ≤ 50% | 0.25 |
| s > 50% | 0 |

If `priority_defect` is true and there is at least one defect, the fraction is capped at **0.5**. This rule exists so that one broken service page cannot score as minor when it is linked site-wide.

### SR-ANSWER-SHORT (direct answers of 60 words or fewer)
Inputs: `short`, `total` (total > 0). Share ≥ 80% → 1; ≥ 60% → 0.75; ≥ 40% → 0.5; else 0.25.

### SR-LAB-CWV (Core Web Vitals)
- Field data available (p75 from CrUX or RUM): LCP ≤ 2,500 ms and CLS ≤ 0.1 → 1; LCP ≤ 4,000 ms and CLS ≤ 0.25 → 0.5; else 0.
- Lab only (`lab_cwv.js` runs): LCP ≤ 2,500 ms and CLS ≤ 0.1 across all runs → **0.5 (lab cap)**; LCP ≤ 4,000 ms and CLS ≤ 0.25 → 0.25; else 0.
- Lab results are always `potential` evidence.

### SR-CITABILITY-HEUR (passage citability heuristic, GEO-03)
Block-weighted average heuristic score over at least 3 blocks: ≥ 70 → 1; ≥ 55 → 0.75; ≥ 40 → 0.5; else 0.25. Always `potential`. The heuristic is not an official standard.

### SR-QUESTION-COVERAGE (AEO-02)
Inputs: `coverage` (0–1), `source_tier` (T1, T2 or T3), `documented_sources`, `demand_validated`, `demand_disclosure`.
- Coverage band: ≥ 0.8 → 1; ≥ 0.6 → 0.75; ≥ 0.4 → 0.5; else 0.25.
- Tier T1 (external demand data) or T2 (client-provided list): band as stated.
- Tier T3 (site-internal set only): **capped at 0.75**. A site cannot demonstrate demand for its own questions.
- If `demand_validated` is false, `demand_disclosure` must state that search demand is not validated. The disclosure does not change the fraction.

### MANUAL-ANCHOR
Anchor 1, 0.75, 0.5, 0.25 or 0, with a reason explaining the match. Used for criteria without a numeric rule (for example GEO-01 policy judgment, SEO-05 content quality, AEO-04 format fit).

## Severity definitions (for findings, not for the score)

| Severity | Definition | Example |
|---|---|---|
| Critical | Blocks crawling, indexing or primary content for the whole site or a primary template | robots.txt disallows the site |
| High | Defect on a priority URL (sitemap, navigation or primary service) that search or answer systems would read | Soft 404 on a navigation service page |
| Medium | Defect that weakens ranking, extraction or trust on several URLs, or on one important page | Inconsistent brand name in titles and schema |
| Low | Best-practice gap with limited scope | Three FAQ questions missing from markup |
| Info | Observation with no required action | Retired rich-result type still present |

Severity describes impact on the site. The score fraction is set by the rules above, not by severity. Severity and fraction are reported side by side, and the report explains any difference.

## AEO-02 change in 1.1.0 (justified modification)

Version 1.0.0 capped AEO-02 at 0.5 whenever no question list was available. That cap was automatic and applied to every audit without Search Console. Version 1.1.0 measures question **coverage** against a documented source and applies a tier cap that depends on what the source can prove. Demand validation is reported separately.

The change alters no weight and is documented here, in CHANGELOG.md and in the AEO checklist. Historical audits keep their recorded scores.

## Provisional scores: what it means and why

A score is **provisional** when at least one of these holds:
1. Coverage is below 80% (some criteria are not available).
2. At least one scored criterion rests on `potential` evidence: heuristic (GEO-03), lab-only (SEO-08), site-internal source (AEO-02 under T3), or a single-source observation not yet corroborated.
3. The overall score is provisional when any discipline is provisional.

Provisional does **not** mean the audit failed or the site is weak. The report must name each provisional reason and the limitation behind it (for example "lab-only Core Web Vitals; no field data").

## Version policy (adopted 2026-11-28)

1. **Future audits use rubric 1.1.0** (scorer 1.1.0), subject to the documented rules above.
2. **Historical scores are preserved unchanged** and labelled with the rubric that produced them (for example "rubric 1.0.0").
3. **Recalculation:** where the historical evidence is sufficient to apply the 1.1.0 rules, a separate 1.1.0 score is calculated from the same evidence and labelled "recalculated 1.1.0". It is stored in its own file.
4. **No cross-version comparison.** Scores from different rubric versions are never presented as directly comparable, and a difference between them is not a change in the site. `score_audit.py` states comparability in every output (`comparability` field).
5. **Changes to rules** require a new rubric version, a changelog entry and a note on the effect of the change on earlier audits.

## Rubric and scorer history

| Version | Change | Historical effect |
|---|---|---|
| 1.0.0 | Initial rubric; manual fractions; AEO-02 capped at 0.5 without a question list | Pilot audit 2026-11-28 uses this (scores 69.5 / 77.6 / 75.0 / 73.6) |
| 1.1.0 | Same weights. Fraction rules added. AEO-02 coverage tiers replace automatic cap. Provisional reasons itemised | Legacy evidence (1.0.0) reproduces exactly. Reference re-score of the pilot is shown separately |

### Reference re-score of the pilot under 1.1.0 (not a replacement)

Applying the 1.1.0 rules to the same pilot evidence gives SEO 65.0, GEO 73.7, AEO 76.0, overall 70.9. Five criteria change: SEO-04, SEO-09, GEO-02 and AEO-08 fall from 0.75 to 0.5 (the priority-defect cap applied consistently), and AEO-02 rises from 0.5 to 0.75 (T3 coverage band). The historical scores are not changed. The difference is recorded in `scores-v1.1-reference.json` and in the v1.1 report, so the owner can decide how future audits treat such cases.

## Output

`score_audit.py` writes the score per discipline, coverage, status, provisional reasons, per-criterion fraction, rule, rule result (the computed explanation), evidence status and ledger IDs. Use `--markdown` for a summary table.
