"""Dependency-free release safeguards. Run with unittest discover -s tests."""
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from urllib.parse import urljoin, urlparse, unquote

ROOT = Path(__file__).resolve().parents[1]
PAGES = [prefix + page for prefix in ("", "zh/", "ja/", "ko/")
         for page in ("index.html", "menu.html")]


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for key in ("src", "href", "data-src"):
            if key in attrs:
                self.urls.append(attrs[key])
        if tag == "meta" and attrs.get("property") == "og:image":
            self.urls.append(attrs["content"])


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cwd = Path(self.temp.name)
        subprocess.run(["git", "init", "-q", str(self.cwd)], check=True)
        (self.cwd / ".gitignore").write_bytes((ROOT / ".assetsignore").read_bytes())

    def ignored(self, paths):
        result = subprocess.run(
            ["git", "-c", "core.excludesFile=/dev/null", "check-ignore", "--no-index", "--stdin"],
            cwd=self.cwd, input="\n".join(sorted(paths)) + "\n",
            text=True, capture_output=True)
        self.assertIn(result.returncode, (0, 1), result.stderr)
        return set(result.stdout.splitlines())

    def test_required_assets_exist_and_are_allowed(self):
        required = set(PAGES) | {"_headers", "robots.txt", "llms.txt", "sitemap.xml", "wordmark.svg"}
        for page in PAGES:
            parser = References()
            parser.feed((ROOT / page).read_text())
            for url in parser.urls:
                parsed = urlparse(urljoin("https://www.ishtaa.my/" + page, url))
                if parsed.netloc != "www.ishtaa.my" or parsed.scheme != "https":
                    continue
                path = unquote(parsed.path).lstrip("/")
                if not path or path.endswith("/"):
                    path += "index.html"
                elif not Path(path).suffix:
                    path += ".html"
                required.add(path)
        for url in re.findall(r'url\([\'"]?([^\)\'"\s]+)', (ROOT / "styles.css").read_text()):
            if not url.startswith(("data:", "https:")):
                required.add(url)
        for path in required:
            self.assertTrue((ROOT / path).is_file(), path)
        self.assertEqual(self.ignored(required), set())

    def test_private_and_unexpected_files_are_denied(self):
        private = {
            ".git/config", ".env", ".env.local", ".dev.vars", ".DS_Store",
            "private.key", "private.pem", "build-i18n.py", "styles.css",
            "wrangler.jsonc", "README.md", "notes.txt", "backup.zip", "report.pdf",
            "index.html.bak", "debug.html", "debug.js", "__pycache__/build.pyc",
            "docs/report.pdf", "docs/ishtaa-menu-4lang.csv", "tests/test_release.py",
            ".claude/settings.json", ".wrangler/state.json", "photos/originals/photo.jpg",
            "photos/report.pdf", "photos/unapproved.webp", "zh/private.html",
            "ja/.env", "ko/backup.html", "new-folder/index.html",
        }
        self.assertEqual(self.ignored(private), private)


if __name__ == "__main__":
    unittest.main()
