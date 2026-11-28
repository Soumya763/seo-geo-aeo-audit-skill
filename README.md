# SEO-GEO-AEO-Audit skill, version 1.1.0

A reusable Claude Code skill for read-only SEO, GEO (generative/AI search) and AEO (answer-engine) audits of client websites. It produces separate 0-100 SEO, GEO and AEO scores, an overall score, an evidence ledger, a developer-level implementation plan, verification steps and rollback notes. It contains no client data.

## Contents of this package

- `SEO-GEO-AEO-Audit/`: the skill folder (install this folder)
- `README.md`: this file (outside the skill folder)

## Install (for a teammate)

1. Copy the `SEO-GEO-AEO-Audit` folder to `~/.claude/skills/`, so the result is `~/.claude/skills/SEO-GEO-AEO-Audit/SKILL.md`.
2. Install the Python packages the scripts need: `pip install requests beautifulsoup4 lxml`.
3. Optional, for laboratory Core Web Vitals and rendered-DOM checks: Node.js with the Playwright package and a Chromium browser. Check with `python3 ~/.claude/skills/SEO-GEO-AEO-Audit/scripts/preflight.py --launch`. The script installs nothing.
4. Optional specialist skills that the audit routing refers to: the claude-seo plugin (scripts and sub-skills), `ai-seo`, `geo-citability`, `geo-llmstxt`, `core-web-vitals`, `performance`. The skill works without them, but the affected criteria are then recorded as not measured.
5. Verify: `cd ~/.claude/skills/SEO-GEO-AEO-Audit && python3 -m unittest discover -s tests -p "test_*.py"`. Expect all tests to pass; two pilot-dependent tests skip unless `SEO_PILOT_ARTIFACTS` is set.

## How to use it in Claude Code

Ask Claude in plain language, for example:
- "Audit https://example.com for SEO, GEO and AEO using the SEO-GEO-AEO-Audit skill."
- "Re-check the site after the fixes and compare with the baseline."

Claude loads the skill, runs preflight, captures the site, runs the checks, scores with rubric 1.1.0 and writes a report under `~/seo-clients/<client-slug>/audits/<date>/`.

Command-line use (from the skill folder):
- `python3 scripts/preflight.py --launch`: check rendering tools (reports only)
- `python3 scripts/aeo_extract.py page.html --base-url https://example.com/`: AEO structure from one saved page
- `python3 scripts/site_checks.py --manifest manifest.tsv --config config.json --out checks.json`: soft 404, parity, links, FAQ markup, brand consistency
- `node scripts/lab_cwv.js --urls urls.txt --out lab.json --runs 3`: laboratory Core Web Vitals
- `python3 scripts/score_audit.py evidence.json --markdown -o scores.json`: scores

Start with `templates/client-profile.json` and keep per-client files (manifest, config, evidence, report) in the client folder, not in the skill.

## Rules the skill enforces

- Read-only. No client site, repository or CMS is changed without written approval for each change.
- No fabricated data. Missing data is shown as not available, with the reason.
- Security guards are never bypassed. Alternatives are listed in `references/capture-fallbacks.md`.
- Every score cites evidence. Fractions come from documented rules or named judgment anchors.
- Lab and heuristic results are labelled as potential evidence.
- Scores from different rubric versions are never presented as directly comparable.

## Version and scoring policy

- Future audits use rubric 1.1.0. Weights are unchanged from 1.0.0.
- Historical scores keep their 1.0.0 label. Recalculated 1.1.0 scores are stored separately.
- Full history: `SEO-GEO-AEO-Audit/CHANGELOG.md`.

## Known limitations

- Field Core Web Vitals, Search Console data, keyword volumes, competitor metrics and AI visibility are not included. They need data from the client or an approved tool.
- Search demand is not validated unless the client supplies a query export or question list.
- Lab Core Web Vitals describe one machine and network, and INP is not measured.
- The citability score is a heuristic.
