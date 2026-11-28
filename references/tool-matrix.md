# Tool Matrix

Which tool provides evidence for which criterion, what it needs, and its status when this skill was built. Status is re-checked in Phase 1 of every audit; this table is a starting point, not a guarantee.

## Status at build time (2026-11-28)

| Capability | Source | Status | Needs |
|---|---|---|---|
| Page fetch (raw HTML, status, headers) | claude-seo `fetch_page.py` | Available (script present) | Network access to the site |
| Rendered page, text extraction | claude-seo `render_page.py` | Script present; Playwright/Chromium needed | Chromium (pre-installed in this environment; verify on each run) |
| On-page parsing (titles, meta, headings, canonicals, images) | claude-seo `parse_html.py` | Available | Saved HTML |
| AEO structural signals | This skill `scripts/aeo_extract.py` | Available (tested) | bs4, lxml |
| Scoring and coverage | This skill `scripts/score_audit.py` | Available (tested) | Python 3 |
| Drift baseline and comparison | claude-seo `drift_baseline.py`, `drift_compare.py`, `drift_history.py` | Script present; needs Playwright; stores in `~/.cache/claude-seo/drift/` | Chromium; a stable cache directory |
| Schema validation and generation | claude-seo `seo-schema` skill and `schema_generate.py` | Available | Saved HTML |
| Content quality heuristics | claude-seo `content_quality.py`, `seo-content` skill | Available | Text |
| AI crawler and llms.txt checks | claude-seo `seo-geo` skill | Available | robots.txt, homepage |
| Full multi-page audit | claude-seo `seo-audit` skill | Available; spawns specialist agents | Crawl budget and time |
| Marketing SEO audit (keywords, competitors, gaps) | `marketing:seo-audit` skill | Installed; uses web search and connectors | Web search; connectors for paid data |
| Firecrawl (scrape, map, crawl) | `firecrawl` plugin | Skills installed; **CLI not installed; no API key found** | Firecrawl CLI and API key (user to supply) |
| Search Console (queries, indexing, sitemaps) | `Search_console` connector (GSCmate) | Connected but **free quota exhausted** (50 calls). Its tool descriptions also mention sample data in a review workspace. | Upgrade (user approval) or a Google API route (see below) |
| Google Search Console API direct | claude-seo `seo-google` and `gsc_query.py` / `gsc_inspect.py` | Scripts present; needs Google OAuth or service-account credentials | User to create and authorize credentials; not configured here |
| PageSpeed Insights / CrUX field data | claude-seo `pagespeed_check.py`, `crux_history.py` | Scripts present; needs Google API key | User to supply key |
| DataForSEO (SERP, keywords, AI visibility) | claude-seo extension `dataforseo` | Source present; **not configured**; purchase needed | User approval for purchase and key |
| Ahrefs, Similarweb, Amplitude, Canva, Figma, Notion, Klaviyo, Slack | Connectors | Need OAuth in claude.ai connector settings | User to authorize; not usable now |
| HubSpot | Connector | Failed to connect (incompatible auth server) | Not usable |
| Lighthouse CLI | — | Not installed | Use PageSpeed route instead |
| Screenshots | claude-seo `capture_screenshot.py` | Script present; needs Chromium | Chromium |

## Search Console route (investigation result)

Options, in order of cost:

1. **Google Search Console API with the user's own OAuth credentials (free).** claude-seo's `seo-google` skill and `gsc_query.py` use the Search Console API. Required: a Google Cloud project, the Search Console API enabled, and an OAuth client or service account granted access to the verified property. The user must create this and authorize it; this skill never creates or assumes it. Check claude-seo's `scripts/google_auth.py --check` to see whether credentials exist; do not ask the user to paste tokens into chat.
2. **GSCmate connector (paid upgrade).** Requires the user's approval and purchase. Its free quota is spent. Its tool descriptions mention a sample-data review workspace; figures from it must be confirmed against the live property before use in a client report.
3. **Manual export.** The user exports Performance reports (CSV) from the Search Console web UI and provides the file. Record as `confirmed` only for the exported scope and date range; the exported file is the artifact.

Recommendation: option 3 for the first audit (no setup), option 1 if the user wants repeatable runs. Do not use option 2 without approval.

## Firecrawl (optional)

Firecrawl is optional. Use only when the user has supplied a key and the CLI is installed. The local claude-seo fetchers cover the basic case. Firecrawl is useful for JavaScript-heavy sites or bulk crawls where the local renderer fails; record which tool produced each artifact.

## Crawl policy

- Respect robots.txt for every automated request, and record the rule checked. Where robots.txt disallows a path, do not fetch it; record `inaccessible: blocked by robots.txt` for that URL.
- Use a descriptive User-Agent only if the client agrees; otherwise use the tool default and record it. Do not put the client's or user's personal details in requests to third-party services.
- Rate: keep requests sequential or lightly parallel for a sample of 20–30 URLs.

## Dependencies to report at the end of every audit

List any dependency that was missing or failed, with the exact error and the criteria it left `not_available`.

## Added 2026-11-28 (specialist installation)

| Capability | Source | Status | Needs |
|---|---|---|---|
| AEO method references | `ai-seo` (installed) | Available (method only) | None |
| Passage citability scorer | `geo-citability` + `~/.claude/skills/geo/scripts/citability_scorer.py` | Available (tested on localhost fixture) | `requests`, `beautifulsoup4` (present); needs a fetchable URL |
| llms.txt check and generation | `geo-llmstxt` + `~/.claude/skills/geo/scripts/llmstxt_generator.py` | Available (tested on localhost fixture; 404 reported correctly) | `requests`, `beautifulsoup4`; needs a fetchable URL |
| CWV method | `core-web-vitals`, `performance` (installed) | Method available; measurement needs data | Field data (CrUX via PageSpeed key: not configured) or a trace (Chrome DevTools MCP: not configured) |
| Lighthouse CLI | — | Not installed | Not installed; not required by the installed skills' core method |
| Chrome DevTools MCP | — | Not configured | User to configure; not installed in this session |
| Keyword and search-intent data | DataForSEO (not configured), Semrush, Ahrefs | Not available | Paid service or key; not approved |
| AI visibility monitoring (GEO-10) | Profound, Otterly, Peec, ZipTie, LLMrefs, Ahrefs Brand Radar | Not available | Paid; not approved |
| Competitor gap data | Paid SEO tools | Not available | Paid; not approved |

Rejected and why: see `references/specialist-skills.md`, section 2.

## Version 1.1.0 tools

| Tool | Script | Status | Needs | Notes |
|---|---|---|---|---|
| Dependency preflight | `scripts/preflight.py` | Available (reports only) | Python 3, Node (for launch test) | Recommends rendering method; installs nothing |
| Soft 404, parity, link graph, FAQ markup, brand consistency | `scripts/site_checks.py` | Available (tested with synthetic site and pilot artifacts) | Python 3, bs4, lxml; saved files and a manifest | No network calls |
| Laboratory Core Web Vitals | `scripts/lab_cwv.js` | Available when preflight reports Node Playwright and Chromium (tested on localhost fixture) | Node Playwright, Chromium | Lab data only; INP not measured |
| Fraction rules and scorer | `scripts/score_audit.py` | Available (1.1.0; legacy 1.0.0 supported) | Python 3 | Recomputes rule fractions |
| AEO structure, including FAQ details answers | `scripts/aeo_extract.py` | Available (`details_qa` added in 1.1.0) | bs4, lxml | Known limitation: direct_answers reads the first paragraph only |

Pilot environment (2026-11-28): Python Playwright missing; Node Playwright and Chromium available; `preflight.py --launch` recommends `node_playwright`.
