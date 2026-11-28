# Evidence Ledger

Every finding in an audit is a ledger row. Rows are the only source for the report's findings section and for `evidence.json`. A finding without a row is not reported.

## Statuses

| Status | Meaning | Allowed in report as |
|---|---|---|
| `confirmed` | Reproduced from a saved artifact: HTML, header, robots.txt, tool output, screenshot. The artifact path and the quoted value are recorded. | Fact ("Canonical is missing on 7 of 12 sampled URLs"). |
| `potential` | Likely issue based on a heuristic, a partial check, lab data, or a rule that needs human judgment. | "Potential issue; verify" with the reason it is not confirmed. |
| `inaccessible` | The data needed to check this could not be obtained (no credential, blocked request, tool failed). | "Not measured" with the reason. Never a pass or a fail. |
| `assumption` | A premise the audit relies on but has not verified (e.g., the client's target market, a business goal). | "Assumed: ..." with the owner who must confirm. |
| `not_applicable` | The criterion does not apply to this site. | Listed with the reason; removed from scoring denominator. |

A finding can be `confirmed` for the observation and still `potential` for its impact. Record both if they differ.

## Required fields for each row

```
id:            EV-<audit date>-<nnn>
criterion_id:  SEO-01 ... GEO-10 ... AEO-09 (from scripts/rubric.json)
status:        confirmed | potential | inaccessible | assumption | not_applicable
title:         one-line statement of the observation
urls:          exact affected URLs (full), or a template pattern plus the full list in the appendix
observation:   what was seen, with the quoted value (exact text, header, rule, or field)
artifact:      path to the saved file or tool output that shows it (e.g. audits/2026-01-15/raw/home.html:line 42)
method:        command or manual step used, with date
root_cause:    mechanism, or "not confirmed" plus what would confirm it
impact:        which criterion and how it affects the score (points or fraction)
limits:        what the check does not show
```

## Rules

1. **Quote, don't paraphrase, for confirmed rows.** Quote the element, header, rule or number exactly.
2. **Name every URL.** "Product pages" is not a URL. List the URLs or put them in the appendix with the full list.
3. **Separate observation from interpretation.** "No `<link rel=canonical>` in head" is the observation; "Duplicate content risk" is interpretation and must be marked as such.
4. **One artifact per claim.** If a claim cannot point to a saved artifact or a recorded command, it is `potential` at best.
5. **Lab and field data differ.** Lab data from a rendered run is `potential` for CWV; field data (CrUX) can be `confirmed` for the origin or URL it covers.
6. **Keep inaccessible data visible.** A missing data source is a row, not an omission. It appears in the coverage section of the report.
7. **Do not upgrade status silently.** If a later check confirms a potential row, add a new row that references the first, and mark the first `superseded`.

## Report wording

- Confirmed: state the fact and the scope ("On 12 sampled URLs, 7 lack a canonical tag.").
- Potential: "Potential issue, not confirmed: ... To confirm: ..."
- Inaccessible: "Not measured: ... Reason: ... Unlocks: ..."
- Assumption: "Assumes ... Client to confirm."

Never write "the site fails", "the site is penalized", or "AI engines do not see X" from an unconfirmed row.

## Example rows

```
id: EV-2026-01-15-004
criterion_id: SEO-02
status: confirmed
title: Canonical tag missing on product template
urls: https://example.com/products/alpha ; https://example.com/products/beta (7 of 12 sampled product URLs; full list in appendix A)
observation: head contains no <link rel="canonical">. Grep of raw HTML for 'rel="canonical"' returned 0 matches.
artifact: audits/2026-01-15/raw/products-alpha.html
method: fetch_page.py, then grep, 2026-01-15
root_cause: product template in CMS does not output canonical; the 5 other product URLs do include canonical, so the cause is probably a template variant (not confirmed; check template variants).
impact: SEO-02 fraction lowered; affects 7/12 sampled URLs.
limits: Only the raw HTML was checked; the rendered DOM was not compared.
```

```
id: EV-2026-01-15-011
criterion_id: AEO-08
status: potential
title: FAQ answers may be loaded only after click
urls: https://example.com/pricing
observation: raw HTML contains 6 FAQ question elements but answer text appears only in the rendered view.
artifact: audits/2026-01-15/raw/pricing.html ; rendered text length 3,421 chars vs raw 1,188 chars
method: render_page.py --mode always --json, 2026-01-15
root_cause: not confirmed; answers may be fetched by a script on interaction.
impact: AEO-08 fraction lowered if confirmed.
limits: Rendering was headless; a real browser may differ. Confirm by checking whether answer text is in the DOM without clicking.
```

## Version 1.1.0 additions

### Required per scored criterion
- `rule` (a fraction rule or `MANUAL-ANCHOR`) and `inputs` used to compute it, or `anchor` for MANUAL-ANCHOR.
- `ledger_ids` for every row that supports the score.
- `reason`: one sentence stating how the evidence maps to the rule or anchor.
- `evidence_status`: `confirmed` or `potential`, with a note if the evidence is heuristic, lab-only or site-internal.

### Verified, potential, not measured (report sections)
- **Verified:** confirmed rows with an artifact path (saved file or script output).
- **Potential:** rows that need confirmation; state the confirmation step.
- **Not measured:** items with no data source; state the reason and what would unlock them.

### Tool substitutions
Every tool substitution, refusal or fallback is a ledger row with the verbatim error text, the substitute method, and whether any guard was affected (see `capture-fallbacks.md`).

### Errata
Corrections to a historical report are added as a separate `ERRATA-<date>.md` file in the audit folder or in the new report's errata section. The historical report is not edited. An erratum states: the original statement, the corrected statement, the evidence, and the rule version used.
