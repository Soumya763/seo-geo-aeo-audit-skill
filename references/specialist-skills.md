# Specialist Skills Registry

Status date: 2026-11-28. Re-check availability in Phase 1 of every audit; installed skills can be removed or changed.

## 1. Installed specialist skills

| Skill | Source | Installed at | Owns criteria (authoritative) | Corroborates | Capability notes |
|---|---|---|---|---|---|
| `claude-seo:seo-audit` | AgriciDaniel/claude-seo 2.2.0 (plugin) | plugin cache | None (orchestrator) | All | Full multi-page audit with up to 15 subagents. Use only for depth. Its health score is NOT used; this skill's scores replace it |
| `claude-seo:seo-technical` | claude-seo | plugin cache | SEO-01, SEO-02, SEO-09 | GEO-02 | Crawlability, indexability, security headers, mobile, JS rendering |
| `claude-seo:seo-page` | claude-seo | plugin cache | SEO-03, SEO-04 | SEO-10 | Single-page on-page analysis |
| `claude-seo:seo-content` | claude-seo | plugin cache | SEO-05 | GEO-05, GEO-06, AEO-07 | E-E-A-T, readability, thin content, AI citation readiness |
| `claude-seo:seo-schema` | claude-seo | plugin cache | SEO-07 | AEO-03, AEO-05 | Detect, validate, generate JSON-LD |
| `claude-seo:seo-images` | claude-seo | plugin cache | SEO-10 | | Alt text, file size, formats |
| `claude-seo:seo-geo` | claude-seo | plugin cache | GEO-01, GEO-08, GEO-09 | GEO-03, GEO-07 | AI crawler rules, media, snippet controls. Its citability section is a cross-check only |
| `claude-seo:seo-drift` | claude-seo | plugin cache | Historical comparison (Phase 7) | | Needs Playwright/Chromium |
| `claude-seo:seo-google` | claude-seo | plugin cache | SEO-08 only if credentials are configured | | Not configured: `not_available` |
| `marketing:seo-audit` | Anthropic marketing plugin 1.2.0 | plugin cache | None (question list source) | AEO-02 | Keyword and competitor research. Provides question sources, not scores |
| `ai-seo` | coreyhaines31/marketingskills @2bf95ed (MIT) | `~/.claude/skills/ai-seo/` | None (method references) | GEO-04, GEO-05, GEO-06, GEO-10, AEO-01, AEO-02, AEO-04, AEO-06, AEO-07 | Method and examples only. Names vendor tools (Profound, Ahrefs, Semrush, Peec, Otterly, BrightEdge, Scrunch); these are not operational here |
| `geo-citability` | zubair-trabzada/geo-seo-claude @989cae0 (MIT) | `~/.claude/skills/geo-citability/` | GEO-03 (through the scorer) | AEO-07 | Scorer: `~/.claude/skills/geo/scripts/citability_scorer.py`. Heuristic, passage-level |
| `geo-llmstxt` | zubair-trabzada/geo-seo-claude @989cae0 (MIT) | `~/.claude/skills/geo-llmstxt/` | GEO-07 (through `llmstxt_generator.py`) | | Validates and generates llms.txt; Google does not use llms.txt for AI features, so GEO-07 is low weight |
| `core-web-vitals` | addyosmani/web-quality-skills @afa8da9 (MIT) | `~/.claude/skills/core-web-vitals/` | SEO-08 (method) | | Method only. Needs field data (CrUX via PageSpeed, not configured) or a trace (Chrome DevTools MCP, not configured) |
| `performance` | addyosmani/web-quality-skills @afa8da9 (MIT) | `~/.claude/skills/performance/` | SEO-08 (measurement method and budgets) | SEO-09 | Method only; same data requirements as above |
| `firecrawl:*` (12 skills) | Anthropic plugin directory, firecrawl 1.0.9 | plugin cache | None | Crawl fallback | CLI not installed; no API key. Not operational |
| `copywriting-kit:*` (5 skills) | Anthropic plugin directory, copywriting-kit 0.1.28 | plugin cache | None | | Out of audit scope; use only for an approved follow-up rewrite |

Local scripts owned by this skill: `scripts/aeo_extract.py` (AEO structural signals, AEO-01 to AEO-09 inputs) and `scripts/score_audit.py` (the only scorer).

## 2. Candidates rejected or not installed

| Candidate | Source | Decision | Reason |
|---|---|---|---|
| geo-seo-claude: `geo-audit`, `geo-technical`, `geo-schema`, `geo-content`, `geo-platform-optimizer` | zubair-trabzada/geo-seo-claude | Not installed | Duplicate claude-seo `seo-geo`, `seo-technical`, `seo-schema`, `seo-content` |
| geo-seo-claude: `geo-crawlers` | same | Not installed | Duplicate of AI crawler checks in `claude-seo:seo-geo`. Its Cloudflare robots detection is a possible future addition, recorded here |
| geo-seo-claude: `geo-brand-mentions` | same | Rejected | Its `brand_scanner.py` builds search-results URLs on Reddit, Quora, YouTube, LinkedIn, G2, Trustpilot, Crunchbase and similar sites and reads the pages. Automated search scraping of third-party sites without an API has terms-of-service and blocking risk, and it is not needed for audit evidence |
| geo-seo-claude: `geo-report`, `geo-report-pdf`, `geo-prospect`, `geo-proposal`, `geo-compare` | same | Not installed | Agency sales and report workflows; reporting is handled by `templates/report.md` |
| geo-seo-claude: `geo-update` | same | Rejected | Pulls and replaces files from the upstream repository at run time. Unpinned remote code changes are unacceptable for a reusable audit skill |
| geo-seo-claude: `fetch_page.py` | same | Not installed | Sends Googlebot and BingBot user-agent strings. Use claude-seo's fetchers; do not impersonate crawlers to read pages |
| geo-seo-claude: `install.sh` / `install-win.sh` | same | Not used | Installs all 15 sub-skills and 5 agents, creates a Playwright venv, and rewrites markdown with `sed`. Selective manual install used instead |
| marketingskills: `schema-markup` (`schema`) | coreyhaines31/marketingskills | Not installed | Duplicates `claude-seo:seo-schema` |
| marketingskills: `seo-audit` | same | Not installed | Duplicates `marketing:seo-audit` |
| marketingskills: `competitors`, `competitor-profiling` | same | Not installed | Overlaps `marketing:competitive-brief`; competitor gap work is out of the audit score |
| marketingskills: `programmatic-seo`, `site-architecture` | same | Not installed | Overlaps `claude-seo:seo-programmatic` and `seo-plan` |
| marketingskills: `copywriting`, `copy-editing` | same | Not installed | Overlaps `copywriting-kit` |
| web-quality-skills: `web-quality-audit` | addyosmani/web-quality-skills | Not installed | Overlaps claude-seo `seo-technical` and `performance`; assumes Chrome DevTools MCP and Lighthouse CLI, neither configured |
| web-quality-skills: `seo`, `accessibility`, `best-practices` | same | Not installed | Duplicate or out of scope |
| dataforseo-claude | zubair-trabzada/dataforseo-claude | Rejected | Paid DataForSEO API. Not approved |
| ai-marketing-claude, ai-agency-claude, ai-sales-team, ai-reputation, others | zubair-trabzada | Rejected | Broad marketing, sales, legal and finance suites overlapping existing plugins; out of scope |
| aaron-he-zhu/seo-geo-claude-skills (257 stars) | GitHub | Not installed | Signposts to 16 skills in another repository. Not reviewed deeply, so not installed; re-evaluate if needed |
| dodopayments/dualmark, opencited, Canonry aeo-audit-action | GitHub | Not installed | Product or CI infrastructure, not skills. Would require changes to the client site |
| Unverified repos with 0–1 stars (kwouz, hmzainjamil, salihjrx, jeremy665, several "seo-geo-claude-skills" forks, and similar) | GitHub | Rejected | No verifiable maintainer history, low adoption, or unclear license |
| openclaudia, alirezarezvani, davila7 schema-markup skills | third-party mirrors | Rejected | Duplicate of `seo-schema`; not verified from source |
| secondsky web-performance-audit, hainrixz seo-core-web-vitals, guia-matthieu lighthouse-audit | third-party mirrors | Rejected | Duplicate of `core-web-vitals`/`performance`; lighthouse-audit needs Lighthouse CLI |
| Keyword research and search intent skills | Searched | None selected | No verified, maintained, free candidate found. Keyword volume requires DataForSEO, Semrush, or Ahrefs, all paid or not configured. `marketing:seo-audit` covers keyword work when it can run |
| Competitor and content gap skills | Searched | None selected | Covered by `marketing:competitive-brief` for positioning; gap data needs a paid tool |
| AI citation and visibility tracking tools | Vendor landscape | Not installed | Profound, Otterly, Peec, ZipTie, LLMrefs, Ahrefs Brand Radar, Semrush: paid. Not approved. GEO-10 is `not_available` until the user supplies monitoring data |
| Crawling and rendering | Searched | None new | `claude-seo` fetchers and `render_page.py` cover it; Firecrawl is optional and not configured |

## 3. Overlap rules (summary)

- **SEO criteria:** claude-seo owns all SEO technical, on-page, content, schema and image criteria.
- **GEO criteria:** claude-seo `seo-geo` owns crawler and snippet-control criteria. `geo-llmstxt` owns llms.txt. `geo-citability` owns the citability score for GEO-03. `ai-seo` provides method, not scores.
- **AEO criteria:** this skill owns the AEO module (`aeo-checklist.md`, `aeo_extract.py`). `ai-seo` and claude-seo `seo-schema` supply method and markup validity, but never a separate AEO score.
- **CWV:** `core-web-vitals` and `performance` define how to measure and what to fix. Only field data or a lab trace can produce a value.

## 4. Developer-level outputs

Specialist outputs are raw material. Before a finding enters the ledger it must have: the URL(s), the quoted element or header, the artifact path, and the specialist call that produced it. Recommendations are written in the developer-level format in `SKILL.md`.
