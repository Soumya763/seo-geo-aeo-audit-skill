# Audit Methodology (version 1.1.0)

Run the phases in order. Each phase lists its inputs, steps and exit criteria. Do not move on until the exit criteria are met or the gap is recorded as `not_available` with a reason.

## Phase 0: Scope and client profile
- Copy `templates/client-profile.json` to the client folder and fill only confirmed fields.
- Record approval mode (default `read_only`) and any approved live change separately, with scope.
- Sampling plan: sitemap URLs (default), plus `pricing`/`contact`/`FAQ` pages, plus one nonexistent path as a 404 control. If no sitemap exists, crawl navigation up to a fixed limit and say so.
- Record the reference date. All findings are dated.
- Exit: profile saved; sample list written as `manifest.tsv` (url, raw_file, rendered_file, status, priority).

## Phase 1: Preflight
- Run `python3 scripts/preflight.py --launch`. It reports Python Playwright, Node Playwright and Chromium, and recommends `node_playwright`, `python_playwright` or `curl_raw_only`.
- Do not install anything. If a dependency is missing, report it and what it unlocks; wait for approval.
- Record the result in the tool matrix and the report.
- Exit: rendering method chosen and recorded.

## Phase 2: Capture
- Save raw HTML per URL, robots.txt, sitemap, llms.txt and llms-full.txt (status even if 404), and a status log.
- Use `references/capture-fallbacks.md` if a fetch tool refuses or fails. Never bypass a guard.
- If the recommended method is a browser, run `scripts/lab_cwv.js --save-rendered rendered/` for the same URLs so `site_checks.py` can compare raw with rendered text.
- Exit: every sampled URL has a raw file and a status row.

## Phase 3: Analysis
Run the specialists in the order given in `specialist-routing.md`. Before any check, read the ledger: if the criterion already has a row for this URL in this run, reuse it. Then run the deterministic checks:
```bash
python3 scripts/aeo_extract.py raw/<file>.html --base-url <url> > aeo-signals/<name>.json
python3 scripts/site_checks.py --manifest manifest.tsv --config config.json --out site-checks.json
node scripts/lab_cwv.js --urls urls.txt --out lab.json --runs 3 --profiles mobile,desktop
```
- Config files (`config.json`, brand terms, FAQ exclusion phrases, contextual link prefixes) belong to the client folder.
- Each finding goes into the ledger with status, URL, quote, artifact path, method and root cause.
- Exit: every criterion has either evidence or a not-available reason.

## Phase 4: Root cause
For each confirmed or potential finding state: where it comes from (template, host or build configuration, CMS field, content habit, data gap), which URLs it affects (full list), what evidence shows the mechanism, and what would confirm an unconfirmed cause. Write "cause not confirmed" when evidence does not establish it. Common patterns: client-side rendering that replaces a server-delivered shell; route rules that serve the wrong template; brand strings set per template; markup generated from a subset of visible content; answers stored in collapsed elements.

## Phase 5: Score
- Fill `evidence.json` with rules and inputs (see `scoring-framework.md`). Use `MANUAL-ANCHOR` only where no numeric rule exists, and state the anchor.
- Run `python3 scripts/score_audit.py evidence.json --markdown -o scores.json`.
- Do not edit scores by hand. Change the evidence and re-run.

## Phase 6: Priority, specifications and report
- Priority: P1 fix first (High and Critical findings on priority URLs); P2 (Medium, or High with a verification step first); P3 (Low); Verify (needs data first).
- Each recommendation gives: where, element, exact change, test command, rollback, approval requirement (see the template).
- Fill `templates/report.md` completely, including the specialist invocation log.

## Phase 7: History
- Compare to the prior `evidence.json` and `scores.json`. Show criterion-level differences and the rubric version of each.
- Do not alter historical files. If a historical statement is wrong, add an erratum (see `evidence-ledger.md`).
- Changes in the site are separated from changes in method (rubric or scorer version).

## Phase 8: Verification
- Re-run the same commands on the same URLs after approved changes.
- Mark each recommendation: `verified`, `partially_verified`, `not_verified`, `regressed`, with evidence.
- Score changes are reported with rubric version and coverage.

## Sampling and limits
- Findings from a sample describe the sample. Say "on 3 of 28 sampled URLs" unless the crawl covered the site.
- Re-check any single-URL finding before calling it a template issue.
- Lab measurements describe one machine and network; they are not field data.
