#!/usr/bin/env python3
"""Dependency preflight for rendering and measurement (version 1.1.0).

Checks, without installing anything:
  1. Python Playwright package (import playwright)
  2. Node Playwright package (node -e "require('playwright')")
  3. Chromium executable candidates (CHROMIUM_PATH, /opt/pw-browsers/chromium*, /usr/bin/google-chrome,
     /usr/bin/chromium, /usr/bin/chromium-browser); each candidate is run with --version
  4. Optional --launch: starts Node Playwright headless on about:blank to prove the browser works

Recommendation order:
  node_playwright    Node Playwright present and Chromium launches  (default for lab_cwv.js)
  python_playwright  Python Playwright present and Chromium found   (for claude-seo render_page.py)
  curl_raw_only     Neither; capture raw HTML with curl and mark rendered-only criteria not_available

Usage: python3 preflight.py [--launch] [--json]
Exit: 0 always (it reports; it does not install or fix anything).
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

__version__ = "1.1.0"
CHROMIUM_CANDIDATES_GLOB = ["/opt/pw-browsers/chromium-*/chrome-linux*/chrome", "/opt/pw-browsers/chromium/chrome",
                            "/opt/pw-browsers/chromium"]
STATIC_CANDIDATES = ["/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]
SCRIPT_DIR = Path(__file__).resolve().parent


def check_python_playwright():
    try:
        import importlib.util
        spec = importlib.util.find_spec("playwright")
        if spec is None:
            return {"available": False, "detail": "python package 'playwright' not installed"}
        return {"available": True, "detail": f"python package located at {spec.origin}"}
    except Exception as exc:  # pragma: no cover - defensive
        return {"available": False, "detail": str(exc)}


def check_node_playwright(node="node"):
    if not shutil.which(node):
        return {"available": False, "detail": "node not found on PATH", "node_version": None}
    try:
        v = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=20).stdout.strip()
        r = subprocess.run([node, "-e", "const p=require('playwright');console.log(require.resolve('playwright'))"],
                           capture_output=True, text=True, timeout=30, cwd=str(SCRIPT_DIR))
        if r.returncode == 0:
            return {"available": True, "detail": f"resolved {r.stdout.strip()}", "node_version": v}
        return {"available": False, "detail": (r.stderr or r.stdout).strip().splitlines()[0][:200], "node_version": v}
    except Exception as exc:
        return {"available": False, "detail": str(exc), "node_version": None}


def chromium_candidates(env=None):
    env = os.environ if env is None else env
    found = []
    if env.get("CHROMIUM_PATH"):
        found.append(env["CHROMIUM_PATH"])
    for pattern in CHROMIUM_CANDIDATES_GLOB:
        found.extend(sorted(glob.glob(pattern)))
    found.extend(STATIC_CANDIDATES)
    seen, out = set(), []
    for f in found:
        if f not in seen and os.path.isfile(f) and os.access(f, os.X_OK):
            seen.add(f)
            out.append(f)
    return out


def check_chromium(env=None):
    results = []
    for path in chromium_candidates(env):
        try:
            v = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=20)
            ok = v.returncode == 0
            results.append({"path": path, "runs": ok, "version": (v.stdout or v.stderr).strip()[:120]})
        except Exception as exc:
            results.append({"path": path, "runs": False, "version": str(exc)[:120]})
    usable = [r for r in results if r["runs"]]
    return {"candidates": results, "usable": usable, "available": bool(usable),
            "preferred": usable[0]["path"] if usable else None}


def launch_test(executable):
    js = ("const {chromium}=require('playwright');(async()=>{"
          "const b=await chromium.launch({executablePath:process.argv[1],args:['--no-sandbox']});"
          "const p=await b.newPage();await p.setContent('<h1>ok</h1>');"
          "console.log(await p.textContent('h1'));await b.close();})().catch(e=>{console.error(e.message.split('\\n')[0]);process.exit(1)});")
    try:
        r = subprocess.run(["node", "-e", js, executable], capture_output=True, text=True, timeout=90, cwd=str(SCRIPT_DIR))
        return {"launched": r.returncode == 0, "detail": (r.stdout or r.stderr).strip()[:200]}
    except Exception as exc:
        return {"launched": False, "detail": str(exc)[:200]}


def recommend(py_ok, node_ok, chromium_ok, node_launch_ok=None):
    if node_ok and chromium_ok and (node_launch_ok is None or node_launch_ok):
        return "node_playwright"
    if py_ok and chromium_ok:
        return "python_playwright"
    return "curl_raw_only"


def run(launch=False):
    py = check_python_playwright()
    node = check_node_playwright()
    chrome = check_chromium()
    launch_res = None
    if launch and node["available"] and chrome["preferred"]:
        launch_res = launch_test(chrome["preferred"])
    rec = recommend(py["available"], node["available"], chrome["available"],
                    None if launch_res is None else launch_res["launched"])
    notes = []
    if not py["available"]:
        notes.append("python playwright missing: claude-seo render_page.py cannot run until the operator approves installation")
    if not chrome["available"]:
        notes.append("no runnable Chromium found: rendered-only criteria must be not_available")
    if rec == "curl_raw_only":
        notes.append("only raw HTML capture is possible; SEO-08 and rendered parity become not_available or potential")
    return {"tool": "preflight", "version": __version__,
            "python_playwright": py, "node_playwright": node, "chromium": chrome,
            "launch_test": launch_res, "recommended_method": rec, "notes": notes,
            "installed_by_this_script": False}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--launch", action="store_true", help="also launch Chromium through Node Playwright")
    ap.add_argument("--json", action="store_true", help="JSON only")
    a = ap.parse_args(argv)
    res = run(a.launch)
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"python playwright : {'OK' if res['python_playwright']['available'] else 'MISSING'} ({res['python_playwright']['detail']})")
        print(f"node playwright   : {'OK' if res['node_playwright']['available'] else 'MISSING'} ({res['node_playwright']['detail']})")
        print(f"chromium          : {'OK ' + res['chromium']['preferred'] if res['chromium']['available'] else 'NOT FOUND'}")
        if res["launch_test"] is not None:
            print(f"launch test       : {'OK' if res['launch_test']['launched'] else 'FAILED'} ({res['launch_test']['detail']})")
        print(f"recommended       : {res['recommended_method']}")
        for n in res["notes"]:
            print(f"note              : {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
