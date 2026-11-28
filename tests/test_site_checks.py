"""Tests for scripts/site_checks.py using a synthetic site and, optionally, saved pilot artifacts."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SCRIPT = SKILL / "scripts" / "site_checks.py"
sys.path.insert(0, str(SKILL / "scripts"))
import site_checks as sc  # noqa: E402

HOME = """<!doctype html><html><head><title>Acme Tyres | Home</title>
<script type="application/ld+json">{"@type":"Organization","name":"Acme Tyres Ltd"}</script></head>
<body><nav><a href="/guide/">Guides</a><a href="/services/">Services</a><a href="/gone/">Gone</a></nav>
<main><h1>Acme Tyres</h1><p>We fit tyres.</p></main></body></html>"""
SERVICES = """<!doctype html><html><head><title>Acme Services</title></head><body>
<nav><a href="/guide/">Guides</a><a href="/services/">Services</a><a href="/gone/">Gone</a></nav>
<main><h1>Services</h1><p>Wheel alignment. <a href="/guide/">Read our guide</a></p>
<a href="/">Home</a></main></body></html>"""
GUIDE = """<!doctype html><html><head><title>Acme Tyres guide</title></head><body>
<nav><a href="/guide/">Guides</a><a href="/services/">Services</a><a href="/gone/">Gone</a></nav>
<main><h1>Tyre guide</h1><p>Body.</p></main></body></html>"""
GONE = """<!doctype html><html><head><title>Acme | Page Not Found</title></head><body>
<nav><a href="/guide/">Guides</a><a href="/services/">Services</a><a href="/gone/">Gone</a></nav>
<main><h1>Page Not Found</h1><p>Sorry! The page you're looking for doesn't exist.</p></main></body></html>"""
FAQ = """<!doctype html><html><head><title>FAQ</title>
<script type="application/ld+json">{"@type":"FAQPage","mainEntity":[
{"@type":"Question","name":"How much is a tyre?"},{"@type":"Question","name":"Do you fit EVs?"},
{"@type":"Question","name":"Stale markup question?"}]}</script></head><body>
<nav><a href="/guide/">Guides</a><a href="/services/">Services</a><a href="/gone/">Gone</a></nav>
<main><h1>FAQ</h1><h2>How much is a tyre?</h2><p>Varies.</p><h2>Do you fit EVs?</h2><p>Yes.</p>
<h2>Are you open late?</h2><p>Yes.</p><h2>Still have questions?</h2></main></body></html>"""


def build_site(tmp, with_faq=True):
    d = Path(tmp)
    files = {"home.html": HOME, "services.html": SERVICES, "guide.html": GUIDE, "gone.html": GONE}
    if with_faq:
        files["faq.html"] = FAQ
    for name, body in files.items():
        (d / name).write_text(body, encoding="utf-8")
    rows = [("https://acme.example/", "home.html", "", 200, 1),
            ("https://acme.example/services/", "services.html", "", 200, 1),
            ("https://acme.example/guide/", "guide.html", "", 200, 0),
            ("https://acme.example/gone/", "gone.html", "", 200, 1)]
    if with_faq:
        rows.append(("https://acme.example/faq/", "faq.html", "", 200, 1))
    rows.append(("https://acme.example/missing-control/", "gone.html", "", 404, 0))
    m = d / "manifest.tsv"
    with open(m, "w", encoding="utf-8") as fh:
        fh.write("url\traw_file\trendered_file\tstatus\tpriority\n")
        for u, f, r, s, p in rows:
            fh.write(f"{u}\t{d / f}\t{r}\t{s}\t{p}\n")
    return m


class TestSyntheticSite(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.m = build_site(self.tmp.name)
        self.rows = sc.read_manifest(self.m)

    def tearDown(self):
        self.tmp.cleanup()

    def test_soft404_finds_200_error_page_only(self):
        res = sc.check_soft404(self.rows)
        urls = [x["url"] for x in res["defective_urls"]]
        self.assertEqual(urls, ["https://acme.example/gone/"])
        self.assertIn("Page Not Found", res["defective_urls"][0]["h1"])

    def test_soft404_ignores_correct_404_status(self):
        res = sc.check_soft404(self.rows)
        self.assertNotIn("https://acme.example/missing-control/", [x["url"] for x in res["defective_urls"]])

    def test_links_orphans_and_navigation(self):
        res = sc.check_links(self.rows, min_contextual=3, nav_threshold=0.8, flag_prefixes=("https://acme.example/guide/",))
        pages = {p["url"]: p for p in res["pages"]}
        self.assertEqual(pages["https://acme.example/guide/"]["inbound_contextual"], 1)  # only services page links in body
        # /guide/ is a navigation target, so the under-linking flag must not apply to it (hub pages are nav-linked by design)
        self.assertNotIn("https://acme.example/guide/", res["under_linked_contextually"])
        self.assertIn("https://acme.example/guide/", res["navigation_targets"])
        self.assertEqual(pages["https://acme.example/services/"]["click_depth"], 1)

    def test_unreferenced_text_resource_is_unlinked_not_html_orphan(self):
        d = Path(self.tmp.name)
        (d / "rates.txt").write_text("Rates page", encoding="utf-8")
        rows = list(self.rows) + [dict(url="https://acme.example/rates.txt", raw_file=str(d / "rates.txt"),
                                       rendered_file=None, status=200, priority=0)]
        res = sc.check_links(rows, machine_readable_sources=[str(d / "llms.txt")])
        self.assertNotIn("https://acme.example/rates.txt", res["orphans"])
        item = [x for x in res["non_html_resources_without_html_links"] if x["url"].endswith("rates.txt")][0]
        self.assertEqual(item["classification"], "unlinked_resource")

    def test_faq_markup_mismatch_and_coverage_gap(self):
        res = sc.check_faq(self.rows, exclude_phrases=["still have questions"])
        page = [p for p in res["pages"] if p["url"].endswith("/faq/")][0]
        self.assertEqual(page["markup_not_visible"], ["Stale markup question?"])
        self.assertEqual(page["visible_not_marked"], ["Are you open late?"])
        self.assertEqual(res["markup_mismatches"], 1)

    def test_faq_exclusion_removes_cta(self):
        with_cta = sc.check_faq(self.rows, exclude_phrases=[])
        without = sc.check_faq(self.rows, exclude_phrases=["still have questions"])
        p1 = [p for p in with_cta["pages"] if p["url"].endswith("/faq/")][0]
        p2 = [p for p in without["pages"] if p["url"].endswith("/faq/")][0]
        self.assertEqual(p1["visible_questions"] - p2["visible_questions"], 1)

    def test_brand_inconsistency_detected(self):
        res = sc.check_brands(self.rows, ["Acme Tyres", "Acme Services Ltd"])
        self.assertIn("Acme Tyres", res["variants_seen_site_wide"])
        self.assertFalse(res["consistent"] and len(res["variants_seen_site_wide"]) > 1)

    def test_parity_without_rendered_files_reports_missing(self):
        res = sc.check_parity(self.rows)
        self.assertEqual(res["scanned"], 0)
        self.assertEqual(len(res["pages_without_rendered_file"]), len(self.rows))

    def test_parity_detects_js_dependent_page(self):
        d = Path(self.tmp.name)
        (d / "rendered_gone.html").write_text("<html><body><main>" + "Full service content words. " * 60 + "</main></body></html>", encoding="utf-8")
        rows = list(self.rows)
        rows[3] = dict(rows[3], rendered_file=str(d / "rendered_gone.html"))
        res = sc.check_parity(rows)
        page = res["pages"][0]
        self.assertEqual(page["verdict"], "fail_js_dependent")
        self.assertLess(page["ratio"], 0.8)

    def test_manifest_validation(self):
        bad = Path(self.tmp.name) / "bad.tsv"
        bad.write_text("wrong\theader\nx\ty\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            sc.read_manifest(bad)

    def test_cli_runs_and_writes_json(self):
        out = Path(self.tmp.name) / "out.json"
        r = subprocess.run([sys.executable, str(SCRIPT), "--manifest", str(self.m), "--out", str(out), "--checks", "soft404,faq"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(out.read_text())
        self.assertEqual(set(data["checks"]), {"soft404", "faq"})
        self.assertTrue(data["limitations"])

    def test_cli_rejects_unknown_check(self):
        r = subprocess.run([sys.executable, str(SCRIPT), "--manifest", str(self.m), "--checks", "nope"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


class TestPilotArtifacts(unittest.TestCase):
    """Optional regression test against saved audit artifacts.

    Needs two environment variables:
      SEO_PILOT_ARTIFACTS     folder containing v1.1-checks/manifest.tsv (read-only use)
      SEO_PILOT_EXPECTATIONS  JSON file with the expected findings (kept outside the repository)
    Client-specific values live only in the expectations file, never in this repository.
    """

    @classmethod
    def setUpClass(cls):
        root = os.environ.get("SEO_PILOT_ARTIFACTS")
        exp = os.environ.get("SEO_PILOT_EXPECTATIONS")
        if not root or not exp or not (Path(root) / "v1.1-checks" / "manifest.tsv").exists() or not Path(exp).exists():
            raise unittest.SkipTest("SEO_PILOT_ARTIFACTS / SEO_PILOT_EXPECTATIONS not set")
        cls.e = json.loads(Path(exp).read_text(encoding="utf-8"))
        cls.root = Path(root)
        cls.rows = sc.read_manifest(cls.root / "v1.1-checks" / "manifest.tsv")
        cls.cwd = os.getcwd()
        os.chdir(cls.root)  # manifest uses paths relative to the audit folder

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "cwd"):
            os.chdir(cls.cwd)

    def test_soft404_finds_expected_urls(self):
        res = sc.check_soft404(self.rows, self.e["control_404_file"])
        self.assertEqual(sorted(x["url"] for x in res["defective_urls"]), sorted(self.e["soft404_urls"]))
        self.assertTrue(res["control_404"]["noindex"])

    def test_faq_markup_has_no_mismatch_and_expected_gap_count(self):
        res = sc.check_faq(self.rows, exclude_phrases=self.e["faq_exclude_phrases"])
        self.assertEqual(res["markup_mismatches"], 0)
        faq = [p for p in res["pages"] if p["url"].endswith(self.e["faq_page_suffix"])][0]
        self.assertEqual(len(faq["visible_not_marked"]), self.e["faq_visible_not_marked_count"])

    def test_brand_variants_inconsistent(self):
        res = sc.check_brands(self.rows, self.e["brand_terms"])
        self.assertFalse(res["consistent"])
        self.assertIn(self.e["brand_variant_expected_in_seen"], res["variants_seen_site_wide"])

    def test_nonhtml_resource_is_machine_readable_reference_not_html_orphan(self):
        res = sc.check_links(self.rows, min_contextual=3, nav_threshold=0.8,
                             flag_prefixes=(self.e["contextual_link_prefix"],),
                             machine_readable_sources=[self.e["machine_readable_source"]])
        self.assertFalse([u for u in res["orphans"] if u.endswith(self.e["nonhtml_resource_suffix"])])
        item = [x for x in res["non_html_resources_without_html_links"] if x["url"].endswith(self.e["nonhtml_resource_suffix"])][0]
        self.assertEqual(item["classification"], "machine_readable_reference_only")
        self.assertIn(self.e["machine_readable_source"], item["referenced_in_machine_readable"])
        self.assertTrue([u for u in res["under_linked_contextually"] if u.endswith(self.e["under_linked_suffix"])])


if __name__ == "__main__":
    unittest.main()
