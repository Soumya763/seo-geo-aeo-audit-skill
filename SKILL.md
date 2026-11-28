---
name: SEO-GEO-AEO-Audit
description: >-
  Run read-only SEO, GEO (generative/AI search) and AEO (answer-engine) audits of a client website and
  produce separate 0-100 scores for each discipline plus an overall score, with an evidence ledger,
  audit coverage, missing-data disclosure, objective scoring rules, historical comparison and post-fix
  verification. Use this whenever the user asks to audit, review, score, check or baseline a website for
  SEO, AI Overviews, ChatGPT or Perplexity visibility, featured snippets, FAQ or voice-search readiness,
  entity clarity, structured answers, citation readiness, Core Web Vitals or page performance as part of
  an audit, soft 404s, internal linking, brand-name consistency, or wants an implementation tracker or
  before/after verification for a client site. Also use it when the user only gives a URL and says
  "audit this site", "how is our site doing in AI search", or "re-check after the fixes". Do not use it
  for writing or rewriting copy, for keyword research without an audit, or for changing a live website.
compatibility: >-
  Requires Python 3 with requests, beautifulsoup4 and lxml. Node.js with Playwright is used for lab
  Core Web Vitals when available (preflight decides). Uses installed skills: claude-seo (plugin, scripts
  and sub-skills), ai-seo, geo-citability, geo-llmstxt, core-web-vitals, performance, and marketing
  seo-audit for question sources. Optional and not configured by default: Search Console or PageSpeed
  API credentials, Chrome DevTools MCP, Firecrawl CLI and key, DataForSEO, AI visibility monitoring.
metadata:
  version: "1.1.0"
  changelog: "CHANGELOG.md"
---

# SEO-GEO-AEO-Audit (v1.1.0, ready for reuse)

A client-independent audit workflow. It coordinates specialist skills and runs its own deterministic checks, then produces one evidence-based audit with three separate scores (SEO, GEO, AEO) and an overall score. The skill holds no client data. Client material lives in `~/seo-clients/<client-slug>/`.

## Non-negotiable rules

1. **Read-only by default.** Never log in, submit forms, edit a CMS, change robots.txt, push schema, deploy, or submit URLs to Google or IndexNow. Any live change needs explicit written approval for that specific change. Produce implementation specifications instead.
2. **No fabricated data.** A metric that was not measured is `not_available` with the reason. Never estimate Core Web Vitals, search volume, rankings, competitor metrics, backlinks, traffic or AI-citation rates. Never invent a credential, key, property or tool result.
3. **Never bypass security guards.** If a tool refuses a request (for example claude-seo `url_safety`), stop that route and use a documented alternative from `references/capture-fallbacks.md`, or record the gap. Do not edit guard code, disable TLS checks, change proxy settings or route around a refusal.
4. **Every score cites evidence.** Each criterion has ledger IDs and a documented reason. Fractions come from the rules in `references/scoring-framework.md`, or from a named judgment anchor. No score is copied between disciplines.
5. **Separate confirmed, potential and not measured.** Lab, heuristic and site-internal evidence is `potential`. Missing data is disclosed, never assumed.
6. **Exact URLs and quotes.** Every finding lists full affected URLs and the quoted element, header, rule or value.
7. **One owner per criterion.** Specialists corroborate in the ledger; they do not add scores. See `references/specialist-routing.md`.
8. **No installs, upgrades, purchases or new connectors without approval.** Run `scripts/preflight.py` to see what is available. Report what is missing and what it would unlock.

## Phases at a glance

| Phase | What happens | Authoritative reference |
|---|---|---|
| 0 Profile | Client profile, sample plan, approval mode | `templates/client-profile.json` |
| 1 Preflight | `scripts/preflight.py` checks Python Playwright, Node Playwright and Chromium; recommends a rendering method | `references/tool-matrix.md` |
| 2 Capture | Save raw HTML, robots.txt, sitemap, llms.txt, status and redirect log; rendered DOM if a browser is recommended | `references/capture-fallbacks.md` |
| 3 Analyse | Specialists (routed by phase), `aeo_extract.py`, `site_checks.py`, `lab_cwv.js` (lab only) | `references/specialist-routing.md` |
| 4 Root cause | Mechanism for each finding (template, host or build config, CMS field, content) | `references/methodology.md` |
| 5 Score | Fill `evidence.json` with rules; run `scripts/score_audit.py` | `references/scoring-framework.md` |
| 6 Report | `templates/report.md` with severity, verified/potential/not-measured, substitutions, developer instructions, verification, rollback, approvals | `templates/report.md` |
| 7 History | Compare to prior `evidence.json`/`scores.json`; retain historical files unchanged | `references/methodology.md` |
| 8 Verify | Re-run the same checks on the same URLs; mark each recommendation | `references/methodology.md` |

## Preflight and rendering choice

```bash
python3 "$SKILL_DIR/scripts/preflight.py" --launch      # reports only; installs nothing
```

Recommendation order: `node_playwright` (lab CWV and rendered DOM via `scripts/lab_cwv.js`), then `python_playwright` (claude-seo `render_page.py`), then `curl_raw_only` (raw HTML only; rendered-only criteria become `not_available`). Record the result in the report.

## Capture

Use claude-seo `fetch_page.py` first. If it is refused or fails, follow `references/capture-fallbacks.md`. Always save a status and redirect log (`crawl-log.tsv`) and the sitemap-derived URL list.

## Deterministic checks

```bash
python3 "$SKILL_DIR/scripts/aeo_extract.py" raw/home.html --base-url https://example.com/ > aeo-signals/home.json
python3 "$SKILL_DIR/scripts/site_checks.py" --manifest manifest.tsv --config config.json --out site-checks.json
node "$SKILL_DIR/scripts/lab_cwv.js" --urls urls.txt --out lab.json --runs 3 --profiles mobile,desktop --save-rendered rendered/
```

`site_checks.py` checks soft 404s, raw-versus-rendered parity, internal-link graph, FAQ markup versus visible questions, and brand-name consistency. It reads saved files only and makes no network calls. Its manifest and config are per-client files kept in the client folder. The skill's own examples use placeholders only.

`lab_cwv.js` produces laboratory data only: fixed conditions, repeated runs, and an explicit limitations list. It is never field data.

## Scoring

**Version policy:** future audits use rubric 1.1.0. Historical scores keep their original rubric label (1.0.0). Where evidence allows, a separate 1.1.0 score is recalculated and stored apart. Scores from different rubric versions are never presented as directly comparable (see `references/scoring-framework.md`, "Version policy").

Three disciplines, each out of 100, with the rubric weights in `scripts/rubric.json` (unchanged since 1.0.0). Overall = 40% SEO + 30% GEO + 30% AEO when all three are published.

- Criteria with a numeric rule (`SR-DEFECT-SHARE`, `SR-ANSWER-SHORT`, `SR-LAB-CWV`, `SR-CITABILITY-HEUR`, `SR-QUESTION-COVERAGE`) take their fraction from recorded inputs. The scorer recomputes it.
- Criteria without a numeric rule use `MANUAL-ANCHOR`: the fraction must equal one documented anchor (1, 0.75, 0.5, 0.25, 0) with a reason.
- `not_available` (data missing) lowers coverage. `not_applicable` removes weight. Scores are withheld below 60% coverage and marked provisional below 80% or when any criterion rests on potential evidence. The report explains each provisional reason.

```bash
python3 "$SKILL_DIR/scripts/score_audit.py" audits/<date>/evidence.json --markdown -o audits/<date>/scores.json
```

Evidence files with `rubric_version` 1.0.0 (or none) are accepted in legacy mode, so historical scores reproduce exactly. Evidence files at 1.1.0 must use rules.

## AEO-02 question coverage and search demand

AEO-02 measures **question coverage** against a documented question source. Search-demand validation is a separate statement and is never implied by coverage.

- Accepted sources (tier): T1 external demand data (Search Console query export, keyword tool export); T2 client-provided list (FAQs, support tickets, sales-call questions, service-page questions the client confirms); T3 site-internal set (questions already on the site).
- Tier T1 or T2 can earn the full coverage band. T3 is capped at 0.75 by rule, because a site cannot show demand for its own questions.
- Without any external source, AEO-02 is still scored (no automatic cap at 0.5), with evidence `potential`, and the report states "search demand not validated".

## Competitor analysis

Reliable competitor evidence is defined in `references/competitor-rule.md`. Without a reliable source, competitor analysis is recorded as **not performed** and never estimated.

## Specialist routing and invocation log

`references/specialist-routing.md` defines mandatory and optional specialists per phase. Every audit records which specialists were invoked, how (skill, script or manual), why, and where the output is stored. Skipped optional specialists are listed with the reason.

## Reference files

- `references/specialist-routing.md`: mandatory and optional specialists per phase, invocation log format.
- `references/capture-fallbacks.md`: safe alternatives when a fetch tool fails; what is never done.
- `references/competitor-rule.md`: what counts as reliable competitor evidence.
- `references/methodology.md`: phases, sampling, root cause, verification, history.
- `references/scoring-framework.md`: rules, anchors, severity mapping, provisional explanation, rubric history.
- `references/aeo-checklist.md`: AEO criteria and implementation method; AEO-02 coverage tiers.
- `references/evidence-ledger.md`: statuses, required fields, errata procedure.
- `references/tool-matrix.md`: capability status, preflight results, missing dependencies.
- `references/specialist-skills.md`: registry, owners, overlaps, rejected candidates.
- `references/installed-third-party-sources.md`: provenance and pinned commits.
- `templates/report.md`, `templates/client-profile.json`, `templates/implementation-tracker.csv`.
- `CHANGELOG.md`: version history.

## Scripts

- `scripts/preflight.py`: dependency and rendering preflight (reports only).
- `scripts/aeo_extract.py`: AEO structural signals from saved HTML, including `details_qa`.
- `scripts/site_checks.py`: soft 404, parity, link graph, FAQ markup, brand consistency.
- `scripts/lab_cwv.js`: laboratory Core Web Vitals with Node Playwright.
- `scripts/score_audit.py`: scoring with fraction rules (rubric 1.1.0; legacy 1.0.0 supported).
- `scripts/rubric.json`: criteria, weights, evidence requirements, rule documentation.

## Quality bar

Before delivering: every score has coverage, provisional reasons and per-criterion rules or anchors; no criterion has two owners; each finding has a full URL, a quote, an artifact path, a root cause, a developer-level fix, a verification command, a rollback note and an approval flag; lab and field data are labelled; demand data availability is disclosed; the competitor section follows the rule; historical files were not altered; and the report states what was not measured.
