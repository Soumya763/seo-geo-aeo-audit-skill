"""Tests for scripts/preflight.py and scripts/lab_cwv.js (localhost fixture only, no client sites)."""
import http.server
import json
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))
import preflight as pf  # noqa: E402


class TestPreflight(unittest.TestCase):
    def test_recommend_prefers_node_when_launch_ok(self):
        self.assertEqual(pf.recommend(py_ok=True, node_ok=True, chromium_ok=True, node_launch_ok=True), "node_playwright")

    def test_recommend_falls_back_to_python(self):
        self.assertEqual(pf.recommend(py_ok=True, node_ok=False, chromium_ok=True), "python_playwright")

    def test_recommend_falls_back_to_curl(self):
        self.assertEqual(pf.recommend(py_ok=False, node_ok=True, chromium_ok=False), "curl_raw_only")
        self.assertEqual(pf.recommend(py_ok=True, node_ok=True, chromium_ok=True, node_launch_ok=False), "python_playwright")

    def test_chromium_candidates_respect_env_and_skip_missing(self):
        with tempfile.TemporaryDirectory() as d:
            fake = Path(d) / "chrome"
            fake.write_text("#!/bin/sh\necho 'Fake 1.0'\n")
            fake.chmod(0o755)
            found = pf.chromium_candidates({"CHROMIUM_PATH": str(fake)})
            self.assertEqual(found[0], str(fake))
            found2 = pf.chromium_candidates({"CHROMIUM_PATH": "/does/not/exist"})
            self.assertNotIn("/does/not/exist", found2)

    def test_cli_json_has_required_keys(self):
        r = subprocess.run([sys.executable, str(SKILL / "scripts" / "preflight.py"), "--json"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        for k in ("python_playwright", "node_playwright", "chromium", "recommended_method", "installed_by_this_script"):
            self.assertIn(k, d)
        self.assertFalse(d["installed_by_this_script"])
        self.assertIn(d["recommended_method"], {"node_playwright", "python_playwright", "curl_raw_only"})


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


@unittest.skipUnless(shutil.which("node"), "node not installed")
class TestLabCwv(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        (d / "index.html").write_text(
            '<!doctype html><html><head><meta name="viewport" content="width=device-width"><title>Fx</title></head>'
            '<body><main><h1>Fixture</h1><p>Visible text for lab fixture.</p>'
            '<img src="/a.svg" width="200" height="100" alt="a"></main></body></html>', encoding="utf-8")
        (d / "a.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100"><rect width="200" height="100" fill="#ccc"/></svg>')
        handler = lambda *a, **k: _Quiet(*a, directory=cls.tmp.name, **k)  # noqa: E731
        socketserver.TCPServer.allow_reuse_address = True
        cls.httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.tmp.cleanup()

    def _run(self, *extra):
        d = Path(self.tmp.name)
        urls = d / "urls.txt"
        urls.write_text(f"http://127.0.0.1:{self.port}/index.html\n", encoding="utf-8")
        out = d / "lab.json"
        cmd = ["node", str(SKILL / "scripts" / "lab_cwv.js"), "--urls", str(urls), "--out", str(out),
               "--runs", "2", "--wait-ms", "300", *extra]
        return subprocess.run(cmd, capture_output=True, text=True, timeout=240), out

    def test_lab_output_records_conditions_and_limitations(self):
        r, out = self._run("--profiles", "mobile,desktop")
        if r.returncode == 3:
            self.skipTest("Node Playwright or Chromium unavailable: " + r.stderr.strip()[:120])
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(out.read_text())
        self.assertIn("LABORATORY", d["data_type"])
        self.assertEqual(d["conditions"]["runs_per_url_profile"], 2)
        self.assertEqual(len(d["runs"]), 4)
        self.assertTrue(all(x["ok"] for x in d["runs"]), d["runs"])
        self.assertTrue(any("INP is NOT measured" in x for x in d["limitations"]))
        self.assertEqual({s["profile"] for s in d["summary"]}, {"mobile", "desktop"})
        for s in d["summary"]:
            self.assertIn(s["classification_lab"], {"lab_good", "lab_needs_improvement", "lab_poor", "not_measured"})

    def test_bad_arguments_exit_2(self):
        r = subprocess.run(["node", str(SKILL / "scripts" / "lab_cwv.js"), "--urls", "x", "--out", "y", "--runs", "99"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_unknown_profile_rejected(self):
        r = subprocess.run(["node", str(SKILL / "scripts" / "lab_cwv.js"), "--urls", "x", "--out", "y", "--profiles", "tablet"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
