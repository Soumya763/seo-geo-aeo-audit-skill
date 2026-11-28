#!/usr/bin/env python3
"""Reusable site-level checks for SEO-GEO-AEO-Audit (version 1.1.0).

Works on SAVED artifacts only. It does not fetch the network. Capture first, then check.

Inputs
  --manifest  TSV with a header row:  url<TAB>raw_file<TAB>rendered_file<TAB>status<TAB>priority
              rendered_file and status may be empty. priority is 1 for sitemap, navigation
              or primary-service URLs, else 0 (default 0).
  --config    Optional JSON: {"brand_terms": [...], "faq_exclude_phrases": [...],
              "control_404_file": "...", "min_contextual_inbound": 3,
              "contextual_link_prefixes": ["https://example.com/guides/"],
              "machine_readable_sources": ["path/to/llms.txt"],
              "nav_threshold": 0.8, "parity_threshold": 0.8}
  --checks    Comma list from: soft404,parity,links,faq,brands,all (default all)
  --out       Output JSON path (default stdout)

Checks
  soft404  HTTP 200 pages whose visible H1, title or body states "page not found" or similar
  parity   Raw HTML text versus rendered DOM text per page (needs rendered_file)
  links    Internal link graph: inbound, contextual inbound, navigation set, click depth, orphans
  faq      FAQPage markup questions versus visible question headings, both directions
  brands   Brand-term consistency across <title>, <h1> and JSON-LD name fields

Every finding carries the URL, the quoted evidence and the rule that produced it.
Limitations are written into the output. Nothing here modifies an input file.
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse, urldefrag

from bs4 import BeautifulSoup

__version__ = "1.1.0"
SOFT404_PATTERNS = re.compile(
    r"page not found|page does not exist|page you(?:'|&#x27;|’)?re looking for|"
    r"doesn(?:'|&#x27;|’)?t exist|may have been moved or deleted|error 404|404 not found",
    re.IGNORECASE,
)
ERROR_TITLE = re.compile(r"\b404\b|not found", re.IGNORECASE)


def load_html(path):
    return Path(path).read_text(encoding="utf-8", errors="replace")


def visible_text(html):
    soup = BeautifulSoup(html, "lxml")
    for t in soup(["script", "style", "noscript", "template"]):
        t.decompose()
    return " ".join(soup.get_text(" ", strip=True).split())


def norm_url(u):
    u, _ = urldefrag(u)
    p = urlparse(u)
    path = p.path or "/"
    if not path.endswith("/") and "." not in path.rsplit("/", 1)[-1]:
        path += "/"
    return f"{p.scheme}://{p.netloc.lower()}{path}"


def read_manifest(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        header = fh.readline().rstrip("\n").split("\t")
        if header[:2] != ["url", "raw_file"]:
            raise ValueError("manifest header must start with url<TAB>raw_file")
        for line in fh:
            if not line.strip():
                continue
            parts = (line.rstrip("\n").split("\t") + ["", "", "", ""])[:5]
            url, raw, rendered, status, priority = parts
            rows.append({
                "url": url, "raw_file": raw, "rendered_file": rendered or None,
                "status": int(status) if status.strip().isdigit() else None,
                "priority": int(priority) if priority.strip().isdigit() else 0,
            })
    if not rows:
        raise ValueError("manifest has no rows")
    return rows


# ---------- checks ----------

def check_soft404(rows, control_file=None):
    findings, scanned = [], 0
    for r in rows:
        if r["status"] not in (None, 200):
            continue
        if not r["raw_file"].lower().endswith((".html", ".htm")):
            continue
        scanned += 1
        soup = BeautifulSoup(load_html(r["raw_file"]), "lxml")
        h1 = " ".join(h.get_text(" ", strip=True) for h in soup.find_all("h1"))
        title = soup.title.get_text(strip=True) if soup.title else ""
        body = visible_text(str(soup))
        quote = None
        m = SOFT404_PATTERNS.search(h1) or SOFT404_PATTERNS.search(body)
        if m:
            quote = m.group(0)
        if quote:
            start = max(0, body.lower().find(quote.lower()))
            findings.append({
                "url": r["url"], "http_status": r["status"] or 200, "h1": h1[:200], "title": title[:200],
                "quote": body[start:start + 160], "priority": r["priority"],
                "rule": "HTTP 200 and error-template wording in H1 or body",
            })
    control = None
    if control_file:
        cs = BeautifulSoup(load_html(control_file), "lxml")
        noindex = bool(re.search(r"noindex", str(cs.find("meta", attrs={"name": re.compile("robots", re.I)})), re.I))
        control = {"file": control_file, "h1": " ".join(h.get_text(" ", strip=True) for h in cs.find_all("h1"))[:200],
                   "noindex": noindex, "note": "control page should carry HTTP 404 status in its manifest row"}
    return {"scanned_html_pages": scanned, "defective_urls": findings, "defective_count": len(findings), "control_404": control}


def check_parity(rows, threshold=0.8):
    out, missing = [], []
    for r in rows:
        if not r["rendered_file"] or not Path(r["rendered_file"]).exists():
            missing.append(r["url"])
            continue
        raw_t = visible_text(load_html(r["raw_file"]))
        ren_t = visible_text(load_html(r["rendered_file"]))
        ratio = len(raw_t) / max(1, len(ren_t))
        verdict = "pass" if ratio >= threshold else "fail_js_dependent"
        if ratio > 1.5:
            verdict = "raw_heavier_check_hidden_content"
        out.append({"url": r["url"], "raw_chars": len(raw_t), "rendered_chars": len(ren_t),
                    "ratio": round(ratio, 3), "verdict": verdict, "priority": r["priority"],
                    "rule": f"ratio >= {threshold} pass; < {threshold} fail; > 1.5 flagged for hidden content"})
    defective = [x for x in out if x["verdict"] == "fail_js_dependent"]
    return {"pages": out, "pages_without_rendered_file": missing, "defective_count": len(defective),
            "scanned": len(out), "threshold": threshold}


NON_HTML_EXT = (".txt", ".xml", ".json", ".pdf", ".csv", ".md")


def is_html_page(row):
    """True for HTML documents: saved as HTML and not a machine-readable resource by URL extension."""
    return (row["raw_file"].lower().endswith((".html", ".htm"))
            and not urlparse(row["url"]).path.lower().endswith(NON_HTML_EXT))


def split_links(html, page_url):
    """Return (body_targets, chrome_targets) for one page. Chrome = links inside nav, header, footer, aside."""
    soup = BeautifulSoup(html, "lxml")
    chrome = set()
    for el in soup.find_all(["nav", "header", "footer", "aside"]):
        for a in el.find_all("a", href=True):
            chrome.add(norm_url(urljoin(page_url, a["href"])))
        el.decompose()
    body = {norm_url(urljoin(page_url, a["href"])) for a in soup.find_all("a", href=True)}
    return body, chrome


def check_links(rows, min_contextual=3, nav_threshold=0.8, flag_prefixes=(), machine_readable_sources=()):
    """Internal link graph over the manifest sample.

    Chrome links (nav, header, footer, aside) are separated structurally from body links.
    A target is a navigation target when it appears in chrome on >= nav_threshold of HTML pages.
    Contextual inbound = number of distinct sample pages linking to the target from their body.
    """
    html_rows = [r for r in rows if is_html_page(r)]
    scheme_host = urlparse(rows[0]["url"])
    prefix = f"{scheme_host.scheme}://{scheme_host.netloc.lower()}"
    urls = [norm_url(r["url"]) for r in rows]
    sample = set(urls)
    body_by, chrome_by = {}, {}
    for r in html_rows:
        u = norm_url(r["url"])
        body, chrome = split_links(load_html(r["raw_file"]), r["url"])
        body_by[u] = {t for t in body if t.startswith(prefix) and t != u}
        chrome_by[u] = {t for t in chrome if t.startswith(prefix) and t != u}
    n_html = len(html_rows)
    counts = collections.Counter(t for u in chrome_by for t in chrome_by[u])
    nav = {t for t, c in counts.items() if n_html and c / n_html >= nav_threshold}
    inbound_all = {u: set() for u in urls}
    contextual = {u: set() for u in urls}
    for src, tgts in body_by.items():
        for t in tgts:
            if t in inbound_all:
                inbound_all[t].add(src)
                contextual[t].add(src)
    for src, tgts in chrome_by.items():
        for t in tgts:
            if t in inbound_all:
                inbound_all[t].add(src)
    home = urls[0]
    depth = {home: 0}
    queue = collections.deque([home])
    while queue:
        cur = queue.popleft()
        for nxt in (body_by.get(cur, set()) | chrome_by.get(cur, set())):
            if nxt in sample and nxt not in depth:
                depth[nxt] = depth[cur] + 1
                queue.append(nxt)
    per_page = []
    for r, u in zip(rows, urls):
        flag = None
        if (flag_prefixes and any(r["url"].startswith(pf) for pf in flag_prefixes)
                and len(contextual[u]) < min_contextual and u != home and u not in nav):
            flag = "under_linked_contextually"
        per_page.append({
            "url": r["url"], "inbound_total": len(inbound_all[u]), "inbound_contextual": len(contextual[u]),
            "click_depth": depth.get(u), "priority": r["priority"], "navigation_target": u in nav, "flag": flag,
        })
    orphans = [r["url"] for r, u in zip(rows, urls)
               if not inbound_all[u] and u != home and is_html_page(r) and r["status"] in (None, 200)]
    # Non-HTML resources: no HTML-page link is a discoverability fact, not an orphan defect.
    # Machine-readable references (for example llms.txt) are reported separately.
    mr_refs = {}
    for r, u in zip(rows, urls):
        if is_html_page(r) or inbound_all[u]:
            continue
        refs = []
        for fpath in machine_readable_sources:
            try:
                text = Path(fpath).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if r["url"] in text or r["url"].replace("https://", "") in text:
                refs.append(fpath)
        mr_refs[r["url"]] = refs
    non_html_unlinked = [{"url": r["url"], "html_inbound": 0, "referenced_in_machine_readable": mr_refs.get(r["url"], []),
                          "classification": ("machine_readable_reference_only" if mr_refs.get(r["url"]) else "unlinked_resource")}
                         for r, u in zip(rows, urls) if not is_html_page(r) and not inbound_all[u] and u != home]
    return {"pages": per_page, "navigation_targets": sorted(nav), "orphans": orphans,
            "non_html_resources_without_html_links": non_html_unlinked,
            "under_linked_contextually": [p["url"] for p in per_page if p["flag"]],
            "min_contextual_inbound": min_contextual, "nav_threshold": nav_threshold,
            "method": "chrome (nav/header/footer/aside) links separated from body links structurally",
            "machine_readable_sources_checked": list(machine_readable_sources),
            "note": ("orphans lists HTML pages only. Non-HTML resources are listed separately: an absence of HTML links "
                     "is a discoverability fact; a reference from a machine-readable file (llms.txt) is recorded as such.")}


def _q_norm(s):
    return " ".join(s.split()).strip().casefold().replace("’", "'")


def check_faq(rows, exclude_phrases=()):
    results = []
    excl = [e.casefold() for e in exclude_phrases]
    for r in rows:
        if not r["raw_file"].lower().endswith((".html", ".htm")):
            continue
        soup = BeautifulSoup(load_html(r["raw_file"]), "lxml")
        marked = []
        for sc in soup.find_all("script", attrs={"type": re.compile(r"ld\+json", re.I)}):
            try:
                data = json.loads(sc.string or "")
            except json.JSONDecodeError:
                continue
            items = data.get("@graph", [data]) if isinstance(data, dict) else data
            for it in items if isinstance(items, list) else [items]:
                if isinstance(it, dict) and "FAQPage" in str(it.get("@type")):
                    for q in it.get("mainEntity", []) or []:
                        if isinstance(q, dict) and q.get("name"):
                            marked.append(q["name"])
        visible = []
        for el in soup.find_all(["h2", "h3", "h4", "summary", "dt"]):
            t = el.get_text(" ", strip=True)
            if t.endswith("?") and not any(e in t.casefold() for e in excl):
                visible.append(t)
        if not marked and not visible:
            continue
        vset = {_q_norm(v) for v in visible}
        mset = {_q_norm(m) for m in marked}
        results.append({
            "url": r["url"], "markup_questions": len(marked), "visible_questions": len(visible),
            "markup_not_visible": sorted(m for m in marked if _q_norm(m) not in vset),
            "visible_not_marked": sorted(v for v in visible if _q_norm(v) not in mset),
            "priority": r["priority"],
        })
    mism = sum(len(x["markup_not_visible"]) for x in results)
    return {"pages": results, "markup_mismatches": mism,
            "rule": "markup questions must appear as visible question text on the same page; visible questions not marked are reported as coverage gaps",
            "excluded_phrases": list(exclude_phrases)}


def check_brands(rows, terms):
    if not terms:
        return {"skipped": "no brand_terms in config"}
    pats = {t: re.compile(re.escape(t), re.IGNORECASE) for t in terms}
    per_page, site_counts = [], collections.Counter()
    for r in rows:
        if not r["raw_file"].lower().endswith((".html", ".htm")):
            continue
        soup = BeautifulSoup(load_html(r["raw_file"]), "lxml")
        title = soup.title.get_text(strip=True) if soup.title else ""
        h1 = " ".join(h.get_text(" ", strip=True) for h in soup.find_all("h1"))
        jnames = []
        for sc in soup.find_all("script", attrs={"type": re.compile(r"ld\+json", re.I)}):
            try:
                txt = sc.string or ""
                jnames += re.findall(r'"name"\s*:\s*"([^"]+)"', txt)
            except Exception:
                pass
        found = {}
        for t, p in pats.items():
            hits = {"title": bool(p.search(title)), "h1": bool(p.search(h1)), "json_ld_name": any(p.search(n) for n in jnames)}
            if any(hits.values()):
                found[t] = hits
                site_counts[t] += 1
        per_page.append({"url": r["url"], "title": title[:200], "h1": h1[:200], "terms_found": found, "priority": r["priority"]})
    variants_seen = sorted(t for t, c in site_counts.items() if c)
    return {"pages": per_page, "variants_seen_site_wide": variants_seen, "variant_counts": dict(site_counts),
            "consistent": len(variants_seen) <= 1,
            "rule": "titles, H1s and JSON-LD names should use one brand variant; more than one is reported as inconsistency"}


LIMITATIONS = [
    "Static HTML analysis of saved files; JavaScript behaviour is only reflected where rendered files are supplied.",
    "Only the URLs in the manifest are checked; no crawl beyond the manifest is performed.",
    "soft404 uses wording patterns; a page in another language will need a config update.",
    "links depends on the manifest covering the internal link targets; orphans are relative to the sample.",
    "No network requests are made by this script.",
]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--config")
    ap.add_argument("--checks", default="all")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        rows = read_manifest(a.manifest)
        cfg = json.loads(Path(a.config).read_text(encoding="utf-8")) if a.config else {}
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    want = {"soft404", "parity", "links", "faq", "brands"} if a.checks == "all" else set(a.checks.split(","))
    unknown = want - {"soft404", "parity", "links", "faq", "brands"}
    if unknown:
        print(f"error: unknown checks {sorted(unknown)}", file=sys.stderr)
        return 2
    out = {"tool": "site_checks", "version": __version__, "manifest": a.manifest, "urls": len(rows),
           "limitations": LIMITATIONS, "checks": {}}
    if "soft404" in want:
        out["checks"]["soft404"] = check_soft404(rows, cfg.get("control_404_file"))
    if "parity" in want:
        out["checks"]["parity"] = check_parity(rows, cfg.get("parity_threshold", 0.8))
    if "links" in want:
        out["checks"]["links"] = check_links(rows, cfg.get("min_contextual_inbound", 3), cfg.get("nav_threshold", 0.8),
                                             tuple(cfg.get("contextual_link_prefixes", [])),
                                             tuple(cfg.get("machine_readable_sources", [])))
    if "faq" in want:
        out["checks"]["faq"] = check_faq(rows, cfg.get("faq_exclude_phrases", []))
    if "brands" in want:
        out["checks"]["brands"] = check_brands(rows, cfg.get("brand_terms", []))
    text = json.dumps(out, indent=2, ensure_ascii=False)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
