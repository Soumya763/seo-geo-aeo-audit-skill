# SEO / GEO / AEO Audit Report

**Client:** {{client_name}}
**Domain:** {{domain}}
**Audit date:** {{audit_date}}
**Audit mode:** read-only. No changes made to the website, repository, code, CMS or live environment. {{mode_note}}
**Report version:** {{report_version}} (template 1.1.0)
**Rubric / scorer:** rubric {{rubric_version}}, scorer {{scorer_version}}
**Evidence file:** {{evidence_file}}
**Previous audit compared:** {{previous_audit_or_none}}

---

## 1. Scores and coverage

| Discipline | Score (/100) | Coverage | Status | Why provisional or withheld | Not available |
|---|---|---|---|---|---|
| SEO | {{seo_score}} | {{seo_cov}} | {{seo_status}} | {{seo_reasons}} | {{seo_na}} |
| GEO | {{geo_score}} | {{geo_cov}} | {{geo_status}} | {{geo_reasons}} | {{geo_na}} |
| AEO | {{aeo_score}} | {{aeo_cov}} | {{aeo_status}} | {{aeo_reasons}} | {{aeo_na}} |
| Overall | {{overall_score}} | | {{overall_status}} | {{overall_reasons}} | |

**Provisional means:** {{provisional_explanation}} (state each evidence limitation that applies: heuristic, lab-only, site-internal source, or a missing data source.)

**What these scores do not show:** AEO is answer-format readiness, not a proven ranking factor. GEO does not measure citations unless monitoring data is supplied. No score reflects Search Console, traffic, rankings or field performance unless listed as measured below.

## 2. Severity definitions

| Severity | Meaning |
|---|---|
| Critical | Blocks crawling, indexing or primary content across the site or a primary template |
| High | Defect on a priority URL (sitemap, navigation or primary service) that search or answer systems read |
| Medium | Defect weakening ranking, extraction or trust on several URLs, or on one important page |
| Low | Best-practice gap with limited scope |
| Info | Observation requiring no action |

Severity describes impact. Fractions follow the scoring rules; where severity and fraction differ, the note says why.

## 3. Findings summary

| ID | Finding | Severity | Priority | Status (verified / potential / not measured) | Exact URL(s) | Approval needed |
|---|---|---|---|---|---|---|
| {{id}} | {{title}} | {{severity}} | {{priority}} | {{status}} | {{urls}} | {{approval}} |

## 4. Verified findings

For each finding:
- **ID / title / severity / priority**
- **Exact affected URL(s):** full URLs (list in appendix A if more than five)
- **Evidence:** quoted value, header, element or script output, with artifact path and ledger ID
- **Root cause:** mechanism, and whether it is confirmed or not confirmed
- **Developer implementation:**
  - *Where:* file, template, route rule, or CMS field; or "location unknown, needs client repository or host access"
  - *Element:* selector or head element, with current raw value quoted
  - *Exact change:* code block with the replacement
  - *Test command and expected output*
  - *Rollback:* how to revert
  - *Approval:* whether a live change needs written approval
- **Verification steps:** commands to run after the change, and what a pass looks like
- **Priority**

## 5. Potential findings (confirm before acting)

| ID | Finding | Why it is potential | How to confirm | Affects score |
|---|---|---|---|---|

## 6. Not measured

| Item | Reason | Unlocks it |
|---|---|---|

## 7. Tool substitutions and failures

| Tool | What happened (verbatim) | Substitute used | Guard affected? | Effect on score |
|---|---|---|---|---|

## 8. Specialist invocation log

| Specialist or script | Phase | Mandatory / optional | Invoked (yes/no) | How | Why | Output path | Result |
|---|---|---|---|---|---|---|---|

Record "no" with a reason for every optional specialist not invoked.

## 9. Competitor analysis

State exactly one of: "Performed with reliable evidence: {{source, date, scope}}" or "Not performed. Reliable competitor evidence not available. To enable: {{data sources}}". Never state competitor rankings, traffic, keyword volume or AI-visibility metrics without such evidence.

## 10. Demand and question coverage

- Question sources used (tier and name): {{sources}}
- Coverage measured: {{coverage}}
- Search demand validated: {{yes_or_no}}. If no: "Search demand not validated: {{reason}}."

## 11. Implementation plan

| Order | ID | Priority | Summary | Needs approval | Rollback note | Owner |
|---|---|---|---|---|---|---|

No change to the live site has been made or is authorised by this report.

## 12. Verification plan and log

Commands to re-run, and the log filled in after implementation:

| ID | Check | Date | Result | Evidence | Status (verified / partially_verified / not_verified / regressed) |
|---|---|---|---|---|---|

## 13. Errata to earlier reports

{{errata_or_none}}. Each erratum: original statement, corrected statement, evidence, rule version.

## 14. Historical comparison

| Discipline | Previous score (rubric) | Current score (rubric) | Change | Comparable? | Reason |
|---|---|---|---|---|---|

## Appendix A: Full URL lists
## Appendix B: Methods, commands and versions
- Commands run with dates; scripts and versions; browser and Node versions from `lab.json` environment block.
- Lab conditions (from `lab.json` conditions block) and limitations (from `lab.json` limitations list).
- Limitations of this report.
