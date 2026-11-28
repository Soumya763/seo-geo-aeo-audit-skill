#!/usr/bin/env python3
"""Extract structural AEO signals from one saved HTML page.

This reports what is present in the markup: question headings, the first
paragraph under each question heading (with word counts), lists, tables,
definition-style sentences, JSON-LD types (FAQPage, Organization, Person,
Article dates and sameAs), dates, author signals, snippet-control directives,
hidden or collapsed text, and outbound citations in the main content.

It makes NO quality judgments. Whether an answer is correct, self-contained
or on-intent is for the auditor to decide and record in the evidence ledger.

Usage:
  python3 aeo_extract.py page.html [--base-url https://example.com/] [--pretty]
Output: JSON on stdout. Requires beautifulsoup4 and lxml.
"""
import argparse
import json
import re
import sys
from urllib.parse import urlparse

from bs4 import BeautifulSoup

QUESTION_WORDS = {
    "who", "what", "when", "where", "why", "how", "which",
    "can", "does", "do", "is", "are", "should", "will", "would", "could",
}
HEADING_RE = re.compile(r"^h[1-6]$")
DEFINITION_RE = re.compile(
    r"^[A-Z][\w\-' ]{1,60}?\s(?:is|are|refers to|means|describes)\s"
)
PHONE_RE = re.compile(r"\(?\d{3}\)?[\s.\-]\d{3}[\s.\-]\d{4}")
HOURS_RE = re.compile(
    r"\b(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*\b.{0,40}?\d{1,2}(?::\d{2})?\s?(?:am|pm)\b",
    re.IGNORECASE,
)
DATE_TEXT_RE = re.compile(
    r"\b(updated|last (?:updated|reviewed)|published)\b[:\s]+"
    r"((?:[A-Z][a-z]+\.? \d{1,2},? \d{4})|(?:\d{4}-\d{2}-\d{2}))",
    re.IGNORECASE,
)
BYLINE_RE = re.compile(r"\bBy [A-Z][a-z]+(?: [A-Z][a-z]+)+")
NUMERIC_RE = re.compile(r"(?:\$|€|£)\s?\d[\d,.]*|\b\d[\d,.]*\s?(?:%|percent|million|billion|hours?|days?|years?)\b", re.IGNORECASE)
SNIPPET_DIRECTIVES = ("nosnippet", "noarchive", "max-snippet:0", "max-snippet: 0", "none")


def text_of(el):
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip()


def word_count(text):
    return len(re.findall(r"\b\w[\w'\-]*\b", text))


def is_question(text):
    t = text.strip()
    if not t:
        return False
    if t.endswith("?"):
        return True
    words = t.lower().split()
    return len(words) >= 3 and words[0].strip(",:;") in QUESTION_WORDS


def first_sentence(text):
    parts = re.split(r"(?<=[.!?])\s", text, maxsplit=1)
    return parts[0][:200]


def main_container(soup):
    for selector in ("main", "article", "[role=main]"):
        found = soup.select_one(selector)
        if found is not None:
            return found
    return soup.body or soup


def outside_chrome(el):
    """True when the element is not inside nav, header or footer."""
    for parent in el.parents:
        if parent.name in ("nav", "header", "footer", "aside"):
            return False
    return True


def headings_info(soup):
    rows = []
    for h in soup.find_all(HEADING_RE):
        text = text_of(h)
        rows.append({
            "level": int(h.name[1]),
            "text": text[:300],
            "line": h.sourceline,
            "is_question": is_question(text),
        })
    return rows


def direct_answers(soup):
    out = []
    for h in soup.find_all(HEADING_RE):
        level = int(h.name[1])
        text = text_of(h)
        if level > 3 or not is_question(text):
            continue
        para = None
        for nxt in h.find_all_next():
            if nxt.name and HEADING_RE.match(nxt.name) and int(nxt.name[1]) <= level:
                break
            if nxt.name == "p" and text_of(nxt):
                para = nxt
                break
        if para is None:
            out.append({"heading": text[:300], "heading_line": h.sourceline, "answer_found": False})
            continue
        ans = text_of(para)
        wc = word_count(ans)
        out.append({
            "heading": text[:300],
            "heading_line": h.sourceline,
            "answer_found": True,
            "answer_line": para.sourceline,
            "answer_word_count": wc,
            "within_40_60_words": 40 <= wc <= 60,
            "under_60_words": wc <= 60,
            "first_sentence": first_sentence(ans),
        })
    return out


def details_qa(main):
    """Pair <details><summary>question</summary>answer</details> items (backward-compatible addition).

    Reports the question text, whether it is a question, and the word count of the
    answer (all text in the details element except the summary). Answers in <div> are
    detected here even though direct_answers only looks at the first <p> after a heading.
    """
    out = []
    for d in main.find_all("details"):
        summ = d.find("summary")
        q = text_of(summ) if summ else ""
        answer_text = text_of(d)
        if summ:
            answer_text = answer_text.replace(q, "", 1).strip()
        wc = word_count(answer_text)
        out.append({
            "question": q[:300],
            "is_question": is_question(q),
            "line": d.sourceline,
            "answer_word_count": wc,
            "under_60_words": wc <= 60,
        })
    return out[:200]


def definition_sentences(main):
    hits = []
    for p in main.find_all("p"):
        text = text_of(p)
        if DEFINITION_RE.match(text):
            hits.append({"line": p.sourceline, "text": text[:160]})
    return hits


def json_ld_info(soup):
    info = {
        "types": [], "parse_errors": 0, "faq_page_present": False, "faq_question_count": 0,
        "organization_present": False, "person_present": False, "same_as_count": 0,
        "article_present": False, "date_published": None, "date_modified": None,
        "author_in_schema": False,
    }
    objects = []

    def collect(node):
        if isinstance(node, dict):
            objects.append(node)
            for v in node.values():
                if isinstance(v, (dict, list)):
                    collect(v)
        elif isinstance(node, list):
            for v in node:
                collect(v)

    for script in soup.find_all("script", attrs={"type": re.compile(r"ld\+json", re.I)}):
        raw = script.string or script.get_text() or ""
        try:
            collect(json.loads(raw))
        except json.JSONDecodeError:
            info["parse_errors"] += 1

    def types_of(obj):
        t = obj.get("@type")
        if isinstance(t, str):
            return [t]
        if isinstance(t, list):
            return [x for x in t if isinstance(x, str)]
        return []

    for obj in objects:
        types = types_of(obj)
        info["types"].extend(types)
        if "FAQPage" in types:
            info["faq_page_present"] = True
            main_entity = obj.get("mainEntity")
            if isinstance(main_entity, dict):
                main_entity = [main_entity]
            info["faq_question_count"] += len(main_entity or [])
        if any(t in ("Organization", "LocalBusiness", "Corporation", "NGO", "EducationalOrganization") for t in types):
            info["organization_present"] = True
            same_as = obj.get("sameAs")
            if isinstance(same_as, str):
                info["same_as_count"] += 1
            elif isinstance(same_as, list):
                info["same_as_count"] += len(same_as)
        if "Person" in types:
            info["person_present"] = True
        if any(t in ("Article", "NewsArticle", "BlogPosting", "WebPage") for t in types):
            if any(t in ("Article", "NewsArticle", "BlogPosting") for t in types):
                info["article_present"] = True
            info["date_published"] = info["date_published"] or obj.get("datePublished")
            info["date_modified"] = info["date_modified"] or obj.get("dateModified")
            if obj.get("author"):
                info["author_in_schema"] = True
    info["types"] = sorted(set(info["types"]))
    return info


def meta_info(soup):
    def meta(name):
        el = soup.find("meta", attrs={"name": re.compile(f"^{name}$", re.I)})
        return el.get("content") if el else None

    robots = " ".join(filter(None, [meta("robots"), meta("googlebot")])).lower()
    directives = [d for d in SNIPPET_DIRECTIVES if d in robots]
    title = soup.title.get_text(strip=True) if soup.title else None
    return {
        "title": title,
        "meta_description": meta("description"),
        "meta_author": meta("author"),
        "meta_robots": robots or None,
        "snippet_directives": directives,
    }


def hidden_info(soup, main):
    hidden = []
    for el in main.find_all(True):
        style = (el.get("style") or "").replace(" ", "").lower()
        is_hidden = el.has_attr("hidden") or "display:none" in style or el.get("aria-hidden") == "true"
        if not is_hidden:
            continue
        wc = word_count(text_of(el))
        if wc >= 20:
            hidden.append({"tag": el.name, "line": el.sourceline, "word_count": wc})
    details = main.find_all("details")
    return {
        "hidden_blocks": hidden[:50],
        "hidden_block_count": len(hidden),
        "details_count": len(details),
        "details_word_counts": [word_count(text_of(d)) for d in details[:50]],
        "data_nosnippet_count": len(soup.select("[data-nosnippet]")),
    }


def citations_info(main, base_host):
    external = 0
    for a in main.find_all("a", href=True):
        href = a["href"]
        if not href.startswith(("http://", "https://")):
            continue
        host = urlparse(href).netloc.lower()
        if base_host is None or host != base_host:
            external += 1
    return external


def main_text_info(main):
    text = text_of(main)
    return {
        "word_count": word_count(text),
        "numeric_claims": len(NUMERIC_RE.findall(text)),
        "phone_found": bool(PHONE_RE.search(text)),
        "hours_pattern_count": len(HOURS_RE.findall(text)),
        "visible_dates": [
            {"label": m.group(1), "value": m.group(2)} for m in DATE_TEXT_RE.finditer(text)
        ][:20],
        "byline_found": bool(BYLINE_RE.search(text)),
    }


def analyze(html, base_url=None):
    soup = BeautifulSoup(html, "lxml")
    main = main_container(soup)
    base_host = urlparse(base_url).netloc.lower() if base_url else None

    headings = headings_info(soup)
    answers = direct_answers(soup)
    lists_all = main.find_all(["ul", "ol"])
    lists_main = [el for el in lists_all if outside_chrome(el)]
    tables = [el for el in main.find_all("table") if outside_chrome(el)]
    dls = [el for el in main.find_all("dl") if outside_chrome(el)]
    jsonld = json_ld_info(soup)
    meta = meta_info(soup)
    hidden = hidden_info(soup, main)
    text_info = main_text_info(main)
    question_headings = [h for h in headings if h["is_question"]]
    faq_section = any("faq" in h["text"].lower() or "frequently asked" in h["text"].lower() for h in headings)

    warnings = []
    if not any(h["level"] == 1 for h in headings):
        warnings.append("no h1 found")
    if jsonld["parse_errors"]:
        warnings.append(f"{jsonld['parse_errors']} JSON-LD block(s) failed to parse")
    if not question_headings:
        warnings.append("no question-form headings found; AEO-02 needs manual review")
    if text_info["word_count"] < 50:
        warnings.append("very little main-content text; page may be JavaScript-rendered")

    return {
        "source_base_url": base_url,
        "meta": meta,
        "headings": headings[:300],
        "question_heading_count": len(question_headings),
        "faq_section_heading_present": faq_section,
        "direct_answers": answers[:100],
        "direct_answer_summary": {
            "questions_with_answer": sum(1 for a in answers if a.get("answer_found")),
            "questions_total": len(answers),
            "answers_under_60_words": sum(1 for a in answers if a.get("under_60_words")),
        },
        "lists": {
            "ordered": sum(1 for el in lists_main if el.name == "ol"),
            "unordered": sum(1 for el in lists_main if el.name == "ul"),
        },
        "tables": len(tables),
        "description_lists": len(dls),
        "definition_patterns": definition_sentences(main)[:50],
        "details_qa": details_qa(main),
        "details_qa_summary": {"items": len(details_qa(main)), "questions": sum(1 for x in details_qa(main) if x["is_question"]), "answers_under_60_words": sum(1 for x in details_qa(main) if x["under_60_words"])},
        "json_ld": jsonld,
        "hidden_content": hidden,
        "outbound_citations_main": citations_info(main, base_host),
        "main_text": text_info,
        "warnings": warnings,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("html_file", help="saved HTML file")
    parser.add_argument("--base-url", help="page URL, used to tell internal from external links")
    parser.add_argument("--pretty", action="store_true", help="indent JSON output")
    args = parser.parse_args(argv)
    try:
        with open(args.html_file, encoding="utf-8", errors="replace") as fh:
            html = fh.read()
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = analyze(html, args.base_url)
    print(json.dumps(result, indent=2 if args.pretty else None, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
