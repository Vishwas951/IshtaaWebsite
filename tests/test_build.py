"""Build regression tests use disposable copies, never the user's working tree."""
from datetime import date
import re
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ["index.html", "menu.html", "sitemap.xml", "styles.min.css",
           "docs/ishtaa-menu-4lang.csv", "docs/ishtaa-menu-list.md"] + [
    f"{lang}/{page}.html" for lang in ("zh", "ja", "ko") for page in ("index", "menu")]


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cwd = Path(self.temp.name)
        for name in OUTPUTS + ["build-i18n.py", "styles.css"]:
            dest = self.cwd / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, dest)
        self.git("init", "-q")
        self.git("config", "user.name", "Build test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("add", "index.html", "menu.html")
        self.git("commit", "-qm", "Fixture")

    def git(self, *args, env=None):
        return subprocess.run(["git", *args], cwd=self.cwd, env=env,
                              capture_output=True, text=True, check=True)

    def run_build(self, code=None):
        command = [sys.executable, "-B"]
        if code:
            command += ["-c", "import runpy; b = runpy.run_path('build-i18n.py'); " + code]
        else:
            command += ["build-i18n.py"]
        return subprocess.run(command, cwd=self.cwd, capture_output=True, text=True)

    def snapshot(self):
        return {name: (self.cwd / name).read_bytes() for name in OUTPUTS}

    def change(self, name, old, new):
        p = self.cwd / name
        text = p.read_text()
        self.assertIn(old, text)
        p.write_text(text.replace(old, new, 1))

    def test_noop_build_is_byte_identical(self):
        # First normalize dates to the fixture commit, then demand stability.
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)
        before = self.snapshot()
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.snapshot(), before)
        self.assertIn("48 dishes, 54 schema offers, 6 homepage cards", result.stdout)

    def test_staged_and_unstaged_source_dates(self):
        env = dict(os.environ, GIT_AUTHOR_DATE="2020-01-02T12:00:00+00:00",
                   GIT_COMMITTER_DATE="2020-01-02T12:00:00+00:00")
        self.git("commit", "--amend", "--no-edit", "--date", env["GIT_AUTHOR_DATE"], env=env)
        code = "print(b['source_date']('index.html'))"
        self.assertEqual(self.run_build(code).stdout.strip(), "2020-01-02")
        with (self.cwd / "index.html").open("a") as f:
            f.write("\n<!-- test-only edit -->\n")
        self.assertEqual(self.run_build(code).stdout.strip(), date.today().isoformat())
        self.git("add", "index.html")
        self.assertEqual(self.run_build(code).stdout.strip(), date.today().isoformat())

    def test_bad_translation_leaves_all_outputs_unchanged(self):
        before = self.snapshot()
        result = self.run_build('b["T"]["ko"][\'"dateModified"\'] = \'"dateModified" broken\'; b["main"]()')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.snapshot(), before)

    def test_bad_english_schema_leaves_all_outputs_unchanged(self):
        self.change("index.html", '"dateModified":', '"dateModified" broken:')
        before = self.snapshot()
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.snapshot(), before)

    def test_price_mismatch_fails_before_writing(self):
        self.change("menu.html", 'data-price="12.9"', 'data-price="99"')
        before = self.snapshot()
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("price check failed", result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_missing_visible_price_is_rejected(self):
        # Take whichever price comes first rather than naming a dish: the old
        # fixture was Fish Head Curry, which broke this test when it left the menu.
        menu = (self.cwd / "menu.html").read_text(encoding="utf-8")
        first = re.search(r'<span class="price">RM [\d.]+</span>', menu).group(0)
        self.change("menu.html", first, '')
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("price check failed", result.stderr)

    def test_missing_homepage_card_is_rejected(self):
        self.change("index.html", 'data-rec="chicken-65"', 'data-no-rec="chicken-65"')
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("price check failed", result.stderr)

    def test_duplicate_homepage_card_is_rejected(self):
        self.change("index.html", 'data-rec="chicken-65"', 'data-rec="butter-cake"')
        result = self.run_build()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("is duplicated", result.stderr)

    def test_staging_write_failure_does_not_replace_outputs(self):
        before = self.snapshot()
        result = self.run_build('''
from unittest.mock import patch
from pathlib import Path
original = Path.write_text
def fail_second(path, *args, **kwargs):
    if path.name == "menu.html":
        raise OSError("simulated disk error")
    return original(path, *args, **kwargs)
with patch.object(Path, "write_text", fail_second):
    b["write_outputs"]({"index.html": "test home", "menu.html": "test menu"})
''')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("simulated disk error", result.stderr)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(list(self.cwd.glob(".ishtaa-build-*")), [])

    def test_date_without_git_history_falls_back_to_today(self):
        (self.cwd / ".git").rename(self.cwd / "fixture-git-backup")
        result = self.run_build("print(b['source_date']('index.html'))")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), date.today().isoformat())


if __name__ == "__main__":
    unittest.main()
