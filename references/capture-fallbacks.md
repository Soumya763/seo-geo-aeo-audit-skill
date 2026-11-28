# Capture Fallbacks

Use the first option that works. Record every attempt in `crawl-log.tsv` (URL, status, final URL, redirect count, bytes, timestamp, method, error).

## Order

1. **claude-seo `fetch_page.py`** (preferred; it has SSRF and DNS-rebinding guards).
2. **curl to the public URL** through the environment's configured egress proxy. Use `curl -sS -L -m 20 -o FILE -w '%{http_code}\t%{url_effective}\t%{num_redirects}\t%{size_download}'`. Do not unset `HTTPS_PROXY`, do not set `NO_PROXY` to bypass the proxy, and do not use IP addresses in place of hostnames.
3. **Rendered DOM** through `scripts/lab_cwv.js --save-rendered DIR` (Node Playwright) when preflight recommends it, or claude-seo `render_page.py` when preflight recommends `python_playwright`.
4. **Manual artifact** supplied by the client (saved HTML, export file) with a note of who supplied it and when.

## When a guard refuses

If `fetch_page.py` (or any other tool) reports that a guard refused the request (for example `url_safety: refused to resolve ... to non-public IP`):

- Record the refusal verbatim in the ledger and the report's tool-substitution section.
- Use step 2 only if the target is a public site and the request goes through the normal egress path. Do not edit the guard, its allowlist, its environment variables or its configuration.
- Never try alternative hostnames, IP addresses, DNS overrides, other proxies or headers that change how the guard classifies the target.
- If no safe method works, mark the dependent criteria `not_available` with the reason.

## What is never done

- Disabling or editing SSRF, URL, DNS or TLS checks.
- Changing proxy or environment settings to route around a refusal.
- Impersonating search-engine crawlers (for example Googlebot user agents) to obtain different content.
- Using credentials the client did not supply.
- Capturing pages behind login, paywalls or forms.
- Sending client content to third-party services.

## Redirects and status

- Record the full redirect chain. More than one hop is a finding (SEO-02).
- A 200 response whose body reads as an error page is a soft 404. Detect it with `site_checks.py --checks soft404`; do not rely on the status code alone.
- Save `robots.txt`, `sitemap.xml` and `llms.txt` with their status codes, even when they are missing (a 404 is evidence).
