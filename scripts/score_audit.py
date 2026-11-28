#!/usr/bin/env python3
"""Compute separate SEO, GEO and AEO scores (0-100) with coverage.

Version 1.1.0. Weights come from rubric.json and are unchanged from 1.0.0.

Evidence file (JSON):
{
  "audit_id": "...",
  "rubric_version": "1.1.0",          # 1.0.0 or absent = legacy mode (fractions as recorded)
  "criteria": {
    "SEO-02": {"status": "scored", "rule": "SR-DEFECT-SHARE",
               "inputs": {"defective": 1, "total": 28, "priority_defect": true},
               "evidence_status": "confirmed", "ledger_ids": ["EV-AM-02", "EV-AM-03"],
               "reason": "..."},
    "AEO-09": {"status": "scored", "rule": "MANUAL-ANCHOR", "inputs": {"anchor": "0.75"},
               "evidence_status": "confirmed", "ledger_ids": ["..."], "reason": "..."},
    "GEO-08": {"status": "not_available", "reason": "..."},
    "AEO-09b": {"status": "not_applicable", "reason": "..."}
  }
}

Rules (rubric.json "fraction_rules") are pure functions of the recorded inputs, so
the same evidence always gives the same score. Legacy (1.0.0) evidence may give a
"fraction" directly. Evidence with rubric_version >= 1.1.0 must give a rule.

Usage:
  python3 score_audit.py evidence.json [--markdown] [-o scores.json]
Exit codes: 0 ok, 2 invalid evidence or rubric.
"""
import argparse
import json
import sys
from pathlib import Path

__version__ = "1.1.0"
RUBRIC_PATH = Path(__file__).with_name("rubric.json")
VALID_STATUS = {"scored", "not_available", "not_applicable"}
VALID_EVIDENCE = {"confirmed", "potential"}
ANCHORS = {"1": 1.0, "0.75": 0.75, "0.5": 0.5, "0.25": 0.25, "0": 0.0}
LEGACY_FRACTIONS = {0, 0.25, 0.5, 0.75, 1}


class EvidenceError(Exception):
    pass


def _ver(v):
    return tuple(int(x) for x in str(v).split("."))


# ---------- fraction rules (pure functions) ----------

def rule_defect_share(i):
    d, n = int(i["defective"]), int(i["total"])
    prio = bool(i.get("priority_defect", False))
    if n <= 0:
        raise EvidenceError("SR-DEFECT-SHARE: total must be > 0")
    if d < 0 or d > n:
        raise EvidenceError("SR-DEFECT-SHARE: defective must be between 0 and total")
    if d == 0:
        return 1.0, f"0 of {n} defective"
    s = d / n
    if s <= 0.10:
        r = 0.75
    elif s <= 0.25:
        r = 0.5
    elif s <= 0.50:
        r = 0.25
    else:
        r = 0.0
    if prio:
        r = min(r, 0.5)
    return r, f"{d} of {n} ({s:.1%}) defective; priority_defect={prio}"


def rule_answer_short(i):
    s_, n = int(i["short"]), int(i["total"])
    if n <= 0:
        raise EvidenceError("SR-ANSWER-SHORT: total must be > 0")
    share = s_ / n
    if share >= 0.8:
        r = 1.0
    elif share >= 0.6:
        r = 0.75
    elif share >= 0.4:
        r = 0.5
    else:
        r = 0.25
    return r, f"{s_} of {n} ({share:.1%}) answers <=60 words"


def rule_lab_cwv(i):
    lcp, cls = float(i["lcp_ms_max"]), float(i["cls_max"])
    if i.get("field_available"):
        flcp, fcls = float(i["field_lcp_p75_ms"]), float(i["field_cls_p75"])
        if flcp <= 2500 and fcls <= 0.1:
            return 1.0, f"field p75 LCP {flcp:.0f} ms, CLS {fcls}: good"
        if flcp <= 4000 and fcls <= 0.25:
            return 0.5, f"field p75 LCP {flcp:.0f} ms, CLS {fcls}: needs improvement"
        return 0.0, f"field p75 LCP {flcp:.0f} ms, CLS {fcls}: poor"
    if lcp <= 2500 and cls <= 0.1:
        return 0.5, f"LAB ONLY max LCP {lcp:.0f} ms, max CLS {cls}: within good thresholds (lab cap 0.5)"
    if lcp <= 4000 and cls <= 0.25:
        return 0.25, f"LAB ONLY max LCP {lcp:.0f} ms, max CLS {cls}: needs improvement"
    return 0.0, f"LAB ONLY max LCP {lcp:.0f} ms, max CLS {cls}: poor"


def rule_citability(i):
    avg, blocks = float(i["avg_score"]), int(i["blocks"])
    if blocks < 3:
        raise EvidenceError("SR-CITABILITY-HEUR: at least 3 blocks required")
    if avg >= 70:
        r = 1.0
    elif avg >= 55:
        r = 0.75
    elif avg >= 40:
        r = 0.5
    else:
        r = 0.25
    return r, f"block-weighted heuristic average {avg:.1f} over {blocks} blocks (heuristic)"


def rule_question_coverage(i):
    cov = float(i["coverage"])
    tier = str(i["source_tier"])
    if tier not in {"T1", "T2", "T3"}:
        raise EvidenceError("SR-QUESTION-COVERAGE: source_tier must be T1, T2 or T3")
    if not i.get("documented_sources"):
        raise EvidenceError("SR-QUESTION-COVERAGE: documented_sources must be listed")
    if not 0 <= cov <= 1:
        raise EvidenceError("SR-QUESTION-COVERAGE: coverage must be between 0 and 1")
    if cov >= 0.8:
        band = 1.0
    elif cov >= 0.6:
        band = 0.75
    elif cov >= 0.4:
        band = 0.5
    else:
        band = 0.25
    if not i.get("demand_validated", False):
        if not str(i.get("demand_disclosure", "")).strip():
            raise EvidenceError("SR-QUESTION-COVERAGE: demand_disclosure required when demand_validated is false")
    r = min(band, 0.75) if tier == "T3" else band
    return r, f"coverage {cov:.0%} from tier {tier}" + (" (site-internal cap 0.75)" if tier == "T3" and band > 0.75 else "")


def rule_manual(i):
    a = str(i.get("anchor", ""))
    if a not in ANCHORS:
        raise EvidenceError("MANUAL-ANCHOR: anchor must be one of 1, 0.75, 0.5, 0.25, 0")
    return ANCHORS[a], f"judgment matches anchor {a}"


RULES = {
    "SR-DEFECT-SHARE": rule_defect_share,
    "SR-ANSWER-SHORT": rule_answer_short,
    "SR-LAB-CWV": rule_lab_cwv,
    "SR-CITABILITY-HEUR": rule_citability,
    "SR-QUESTION-COVERAGE": rule_question_coverage,
    "MANUAL-ANCHOR": rule_manual,
}


def load_rubric():
    with RUBRIC_PATH.open(encoding="utf-8") as fh:
        rubric = json.load(fh)
    criteria = {c["id"]: c for c in rubric["criteria"]}
    for disc in ("SEO", "GEO", "AEO"):
        total = sum(c["weight"] for c in criteria.values() if c["discipline"] == disc)
        if total != 100:
            raise EvidenceError(f"rubric weights for {disc} sum to {total}, expected 100")
    missing = set(RULES) - set(rubric.get("fraction_rules", {}))
    if missing:
        raise EvidenceError(f"rubric.json lacks documentation for rules: {sorted(missing)}")
    return rubric, criteria


def validate(evidence, rubric, criteria):
    warnings = []
    ev_ver = evidence.get("rubric_version", "1.0.0")
    strict = _ver(ev_ver) >= (1, 1, 0)
    if ev_ver != rubric["rubric_version"]:
        warnings.append(
            f"evidence rubric_version {ev_ver} differs from scorer rubric {rubric['rubric_version']}; "
            "score changes may reflect method, not the site"
        )
    entries = evidence.get("criteria")
    if not isinstance(entries, dict):
        raise EvidenceError("evidence must contain a 'criteria' object")
    unknown = set(entries) - set(criteria)
    if unknown:
        raise EvidenceError(f"unknown criterion IDs: {sorted(unknown)}")

    normalized = {}
    for cid in criteria:
        entry = entries.get(cid)
        if entry is None:
            normalized[cid] = {"status": "not_available", "reason": "not assessed"}
            continue
        status = entry.get("status")
        if status not in VALID_STATUS:
            raise EvidenceError(f"{cid}: status must be one of {sorted(VALID_STATUS)}")
        if status == "scored":
            if not entry.get("reason"):
                raise EvidenceError(f"{cid}: scored criteria require a reason")
            ev_status = entry.get("evidence_status")
            if ev_status not in VALID_EVIDENCE:
                raise EvidenceError(f"{cid}: evidence_status must be confirmed or potential")
            ledger = entry.get("ledger_ids") or []
            if not ledger:
                raise EvidenceError(f"{cid}: scored criteria require at least one ledger_id")
            rule = entry.get("rule")
            if rule is None:
                if strict:
                    raise EvidenceError(f"{cid}: evidence {ev_ver} requires a fraction rule")
                fraction = entry.get("fraction")
                if fraction not in LEGACY_FRACTIONS:
                    raise EvidenceError(f"{cid}: fraction must be one of {sorted(LEGACY_FRACTIONS)}")
                rule_note = "legacy: fraction as recorded"
                rule_id = None
            else:
                if rule not in RULES:
                    raise EvidenceError(f"{cid}: unknown rule {rule}")
                value, rule_note = RULES[rule](entry.get("inputs") or {})
                if "fraction" in entry and abs(float(entry["fraction"]) - value) > 1e-9:
                    raise EvidenceError(f"{cid}: recorded fraction {entry['fraction']} disagrees with rule {rule} ({value})")
                fraction = value
                rule_id = rule
            normalized[cid] = {
                "status": "scored", "fraction": float(fraction), "rule": rule_id,
                "rule_result": rule_note, "evidence_status": ev_status,
                "ledger_ids": ledger, "reason": entry["reason"],
            }
        else:
            if not entry.get("reason"):
                raise EvidenceError(f"{cid}: {status} requires a reason")
            normalized[cid] = {"status": status, "reason": entry["reason"]}
    return normalized, warnings


def score_discipline(disc, rubric, criteria, normalized):
    mine = [cid for cid, c in criteria.items() if c["discipline"] == disc]
    applicable = [cid for cid in mine if normalized[cid]["status"] != "not_applicable"]
    scored = [cid for cid in applicable if normalized[cid]["status"] == "scored"]
    not_avail = [cid for cid in applicable if normalized[cid]["status"] == "not_available"]
    potential_only = [cid for cid in scored if normalized[cid]["evidence_status"] == "potential"]

    applicable_weight = sum(criteria[c]["weight"] for c in applicable)
    available_weight = sum(criteria[c]["weight"] for c in scored)
    coverage = (available_weight / applicable_weight) if applicable_weight else 0.0

    reasons, score, status = [], None, "withheld"
    if applicable_weight == 0:
        reasons.append("no applicable criteria")
    elif coverage < rubric["min_coverage_for_score"]:
        reasons.append(f"coverage {coverage:.0%} below minimum {rubric['min_coverage_for_score']:.0%}")
    else:
        points = sum(criteria[c]["weight"] * normalized[c]["fraction"] for c in scored)
        score = round(100.0 * points / available_weight, 1)
        status = "published"
        if coverage < rubric["provisional_below_coverage"]:
            status = "provisional"
            reasons.append(f"coverage {coverage:.0%} below {rubric['provisional_below_coverage']:.0%}")
        for cid in potential_only:
            reasons.append(f"{cid} rests on potential evidence (heuristic, lab or site-internal source)")
        if potential_only:
            status = "provisional"

    return {
        "score": score, "status": status, "coverage": round(coverage * 100, 1),
        "applicable_weight": applicable_weight, "available_weight": available_weight,
        "not_available": not_avail,
        "not_applicable": [c for c in mine if normalized[c]["status"] == "not_applicable"],
        "potential_only": potential_only, "reasons": reasons,
    }


def compute(evidence):
    rubric, criteria = load_rubric()
    normalized, warnings = validate(evidence, rubric, criteria)
    disciplines = {d: score_discipline(d, rubric, criteria, normalized) for d in ("SEO", "GEO", "AEO")}
    weights = rubric["overall_weights"]
    overall = {"score": None, "status": "withheld", "reasons": []}
    if all(disciplines[d]["score"] is not None for d in weights):
        overall["score"] = round(sum(weights[d] * disciplines[d]["score"] for d in weights) / sum(weights.values()), 1)
        overall["status"] = "provisional" if any(disciplines[d]["status"] == "provisional" for d in weights) else "published"
        if overall["status"] == "provisional":
            overall["reasons"].append("inherits provisional status of at least one discipline")
    else:
        missing = [d for d in weights if disciplines[d]["score"] is None]
        overall["reasons"].append(f"overall withheld because {', '.join(missing)} not published")
    ev_ver = evidence.get("rubric_version", "1.0.0")
    return {
        "scorer_version": __version__,
        "audit_id": evidence.get("audit_id"),
        "rubric_version": rubric["rubric_version"],
        "evidence_rubric_version": ev_ver,
        "comparability": ("comparable with other 1.1.0 scores" if ev_ver == rubric["rubric_version"] else
                          f"NOT directly comparable with 1.1.0 scores: calculated under rubric {ev_ver}"),
        "overall_weights": weights,
        "disciplines": disciplines,
        "overall": overall,
        "criteria": {cid: {**normalized[cid], "weight": criteria[cid]["weight"], "discipline": criteria[cid]["discipline"]} for cid in criteria},
        "warnings": warnings,
    }


def to_markdown(result):
    lines = [f"Audit: {result['audit_id']}  |  Scorer {result['scorer_version']}  |  Rubric {result['rubric_version']}  |  Evidence {result['evidence_rubric_version']}",
             f"Comparability: {result['comparability']}", "",
             "| Discipline | Score (/100) | Coverage | Status | Not available | Notes |", "|---|---|---|---|---|---|"]
    for d in ("SEO", "GEO", "AEO"):
        r = result["disciplines"][d]
        score = "null" if r["score"] is None else f"{r['score']}"
        lines.append(f"| {d} | {score} | {r['coverage']}% | {r['status']} | {', '.join(r['not_available']) or '-'} | {'; '.join(r['reasons']) or '-'} |")
    o = result["overall"]
    lines.append(f"| **Overall** | {'null' if o['score'] is None else o['score']} | - | {o['status']} | - | {'; '.join(o['reasons']) or '-'} |")
    if result["warnings"]:
        lines += ["", "Warnings:"] + [f"- {w}" for w in result["warnings"]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("evidence")
    parser.add_argument("--markdown", action="store_true")
    parser.add_argument("-o", "--output")
    args = parser.parse_args(argv)
    try:
        with open(args.evidence, encoding="utf-8") as fh:
            evidence = json.load(fh)
        result = compute(evidence)
    except (EvidenceError, json.JSONDecodeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2)
    print(to_markdown(result) if args.markdown else json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
