# Installed Third-Party Sources

Recorded on 2026-11-28. Each entry gives the source repository, the commit that was installed, the license, and exactly what was copied. Re-verify before updating: pull a new clone, review the diff, then re-copy. Never auto-update.

## 1. zubair-trabzada/geo-seo-claude

- Repository: https://github.com/zubair-trabzada/geo-seo-claude
- Commit installed: `989cae01e8ebbc42a9ec798eb9e7cb423f5ec89c` (2026-10-05, "docs: use the official star-history.com chart in the README")
- License: MIT (Copyright 2026 Zubair Trabzada). Copy of license: `~/.claude/skills/geo/LICENSE-geo-seo-claude.txt`
- Installed:
  - `~/.claude/skills/geo/scripts/citability_scorer.py`
  - `~/.claude/skills/geo/scripts/llmstxt_generator.py`
  - `~/.claude/skills/geo/requirements-reference.txt` (reference only; the installed scripts need only `requests` and `beautifulsoup4`, both present)
  - `~/.claude/skills/geo-citability/` (SKILL.md, unmodified)
  - `~/.claude/skills/geo-llmstxt/` (SKILL.md, unmodified)
- Not installed: the other 13 sub-skills, `fetch_page.py`, `brand_scanner.py`, `crm_dashboard.py`, the web app, agents, hooks, schema templates, report templates, and the installers. Reasons in `specialist-skills.md`.
- Modifications: none to the copied files.
- Tests: upstream tests (`tests/test_fetch_page_ssr.py`, `tests/test_fetch_robots_cloudflare.py`) test `fetch_page.py`, which was not installed. They were not run against the installed copy.
- Security notes: the upstream repository contains a user-agent spoofing fetcher (not installed) and a search-scraping brand scanner (not installed). No API keys are read. No network hosts other than the audited URL are contacted by the two installed scripts.

## 2. coreyhaines31/marketingskills

- Repository: https://github.com/coreyhaines31/marketingskills
- Commit installed: `2bf95ed` (2026-11-26, merge of PR #1065)
- License: MIT. Copy: `~/.claude/skills/ai-seo/LICENSE-marketingskills.txt`
- Installed: `~/.claude/skills/ai-seo/` (SKILL.md, `references/` with 17 files, `evals/evals.json`), unmodified.
- Not installed: schema, seo-audit, competitors, competitor-profiling, programmatic-seo, site-architecture, copywriting, copy-editing and other marketing skills (duplicates or out of scope).
- Caveats: the skill names many paid vendor tools as options. They are not operational in this environment and are not scored.
- The skill's own "Tool Integrations" table references `semrush` and `ahrefs`. Those integrations are not configured.

## 3. addyosmani/web-quality-skills

- Repository: https://github.com/addyosmani/web-quality-skills
- Commit installed: `afa8da9` (2026-08-24, merge of PR #19)
- License: MIT. Copies: `~/.claude/skills/core-web-vitals/LICENSE-web-quality-skills.txt`, `~/.claude/skills/performance/LICENSE-web-quality-skills.txt`
- Installed: `~/.claude/skills/core-web-vitals/` (SKILL.md, `references/LCP.md`, `INP.md`, `CLS.md`) and `~/.claude/skills/performance/` (SKILL.md, `references/MEASUREMENT.md`, `RUM.md`), unmodified.
- Not installed: `web-quality-audit`, `seo`, `accessibility`, `best-practices`.
- Caveats: both skills point to Chrome DevTools MCP (`performance_start_trace`, `performance_analyze_insight`) and to the Lighthouse CLI or PageSpeed Insights. Chrome DevTools MCP is not configured. Lighthouse CLI is not installed.
- Note: `core-web-vitals` links to `../performance/references/MEASUREMENT.md` and `../performance/SKILL.md`. Both are installed alongside it, so those links resolve.

## 4. Already-installed sources (not changed by this installation)

- AgriciDaniel claude-seo 2.2.0 (plugin cache: `/root/.claude/plugins/synced/*/claude-seo/`)
- Anthropic marketing plugin 1.2.0 (`marketing:seo-audit` and related)
- Anthropic copywriting-kit 0.1.28
- Anthropic firecrawl 1.0.9 (skills only; CLI not installed)
- Anthropic skill-creator (used for process only)

## 5. Verification record

- Frontmatter of all five installed SKILL.md files parses as YAML and `name` matches the directory (checked 2026-11-28).
- Each was invoked through the Skill tool and returned its full body (checked 2026-11-28).
- The two GEO scripts were run against a localhost fixture page. They returned JSON without errors.
