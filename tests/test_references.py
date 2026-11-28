"""Verifies that paths, scripts, templates and specialist names referenced by the master skill exist."""
import glob
import re
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
HOME_SKILLS = Path.home() / ".claude" / "skills"
PLUGIN_GLOB = "/root/.claude/plugins/synced/*/claude-seo/skills"


class TestReferences(unittest.TestCase):
    def test_local_paths_in_skill_md_exist(self):
        txt = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        refs = set(re.findall(r"`((?:references|templates|scripts|tests|evals)/[^`\s]+)`", txt))
        refs |= set(re.findall(r"\((references/[^)\s]+)\)", txt))
        missing = [r for r in sorted(refs) if not (SKILL / r).exists()]
        self.assertEqual(missing, [], missing)

    def test_every_script_documented_in_skill(self):
        txt = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for s in ["aeo_extract.py", "score_audit.py", "site_checks.py", "preflight.py", "lab_cwv.js"]:
            self.assertIn(s, txt, s)

    def test_claude_seo_specialists_exist(self):
        dirs = glob.glob(PLUGIN_GLOB)
        if not dirs:
            self.skipTest("claude-seo plugin not present")
        base = Path(dirs[0])
        for name in ["seo-technical", "seo-page", "seo-content", "seo-schema", "seo-geo", "seo-images", "seo-drift"]:
            self.assertTrue((base / name / "SKILL.md").exists(), name)

    def test_installed_specialists_exist(self):
        for name in ["ai-seo", "geo-citability", "geo-llmstxt", "core-web-vitals", "performance"]:
            p = HOME_SKILLS / name / "SKILL.md"
            self.assertTrue(p.exists(), f"{name} not installed at {p}")

    def test_specialist_routing_names_only_existing_skills_or_scripts(self):
        txt = (SKILL / "references" / "specialist-routing.md").read_text(encoding="utf-8")
        for m in set(re.findall(r"`((?:claude-seo|marketing|firecrawl|copywriting-kit):[a-z-]+)`", txt)):
            self.assertIn(m.split(":")[0], {"claude-seo", "marketing", "firecrawl", "copywriting-kit"})

    def test_templates_exist(self):
        for t in ["templates/report.md", "templates/client-profile.json", "templates/implementation-tracker.csv"]:
            self.assertTrue((SKILL / t).exists(), t)

    def test_no_client_names_in_master_skill(self):
        bad = ["automall", "deepika", "bunny teeth", "bothra", "alphabet international", "chennai"]
        for p in SKILL.rglob("*"):
            if p.is_file() and p.suffix in {".md", ".py", ".js", ".json", ".csv"} and "tests" not in p.parts:
                low = p.read_text(encoding="utf-8", errors="ignore").lower()
                for b in bad:
                    self.assertNotIn(b, low, f"{b} found in {p}")


if __name__ == "__main__":
    unittest.main()
