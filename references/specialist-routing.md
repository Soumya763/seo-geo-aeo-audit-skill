# Specialist Routing (version 1.1.0)

Every audit states which specialists were mandatory, which were optional, and which were actually invoked. Routing is by phase. A criterion has one owner (see `specialist-skills.md`); specialists corroborate in the ledger.

## Mandatory and optional specialists by phase

| Phase | Mandatory | Optional (invoke when the condition is met) | Feeds |
|---|---|---|---|
| 1 Preflight | `scripts/preflight.py` | none | Rendering method |
| 2 Capture | Saved raw HTML, robots.txt, sitemap, llms.txt, status log (`fetch_page.py` or curl per `capture-fallbacks.md`); `parse_html.py --json` | `render_page.py` (only when preflight says `python_playwright`); `scripts/lab_cwv.js` (required if SEO-08 will be scored) | SEO-01–04, SEO-09, GEO-02 |
| 3a SEO technical | `claude-seo:seo-technical` | `claude-seo:seo-images` when images are scored by file quality | SEO-01, SEO-02, SEO-09, SEO-10 |
| 3a SEO content and page | `claude-seo:seo-content` (owner SEO-05); `claude-seo:seo-page` (corroboration for SEO-03, SEO-04) | `claude-seo:seo-sitemap` when sitemap is inconsistent | SEO-03, SEO-04, SEO-05, SEO-06 |
| 3a Structured data | `claude-seo:seo-schema` (owner SEO-07) | `claude-seo:seo-hreflang`, `seo-ecommerce`, `seo-local` only when the site has that property | SEO-07, AEO-03, AEO-05 |
| 3a Core Web Vitals | `scripts/lab_cwv.js` (lab) | `core-web-vitals`, `performance` (method only); field data only if an authorised key exists | SEO-08 |
| 3b GEO crawler and snippets | `claude-seo:seo-geo` (owner GEO-01, GEO-09) | `ai-seo` method references | GEO-01, GEO-08, GEO-09 |
| 3b GEO llms.txt | `geo-llmstxt` script (owner GEO-07) | none | GEO-07 |
| 3b GEO citability | `geo-citability` scorer (owner GEO-03; heuristic) | none | GEO-03 |
| 3b GEO entity and other | none mandatory | `ai-seo` references (GEO-04, GEO-05, GEO-06, GEO-10) | GEO-04–06 |
| 3c AEO structure | `scripts/aeo_extract.py`; `scripts/site_checks.py --checks faq` (owner AEO-03) | `ai-seo` references (AEO-01, AEO-04, AEO-06, AEO-07) | AEO-01, AEO-03–08 |
| 3c question sources | Documented source (T1/T2/T3) recorded in the evidence file | `marketing:seo-audit` for keyword and question research only when a data source is configured | AEO-02 |
| 3 cross-cutting | `scripts/site_checks.py` (soft404, links, brands, parity where rendered files exist) | none | SEO-02, SEO-06, GEO-02, GEO-04, AEO-05 |
| 5 Score | `scripts/score_audit.py` | none | All |
| 7 History | Prior `evidence.json` and `scores.json` (kept unchanged) | `claude-seo:seo-drift` only when Playwright/Chromium is available | Historical comparison |
| 8 Verify | Same commands as Phases 2–3 on the same URLs | `seo-drift` | Verification |

## Never used in an audit

- `copywriting-kit:*` (rewrites copy; separate approved task)
- `firecrawl:*` unless the user has supplied a key and the CLI is installed
- Paid tools (DataForSEO, Semrush, Ahrefs, AI monitoring vendors) unless the user has approved and configured them

## Invocation log (required in every report)

| Specialist or script | Phase | Mandatory or optional | Invoked (yes/no) | How (skill, script or manual) | Why | Output path | Result status |
|---|---|---|---|---|---|---|---|

Rules:
- Record "no" with a reason for every optional specialist that was not invoked.
- Record scripts with their version (for example `site_checks.py 1.1.0`).
- If a mandatory specialist could not run, mark the affected criteria `not_available` and say why.
- Pilot audits created before v1.1.0 do not have this log. Their reports say so.
