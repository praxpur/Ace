"""Offline release consistency checks (no browser, account, or platform traffic)."""
from pathlib import Path
import os
import re
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]


class ReleaseConsistencyTests(unittest.TestCase):
    def test_tag_and_release_notes_match_package(self):
        if os.getenv("GITHUB_REF", "").startswith("refs/tags/v"):
            self.assertEqual(os.environ["GITHUB_REF"], f"refs/tags/v{VERSION}")
        notes = ROOT / "docs" / "releases" / f"v{VERSION}.md"
        self.assertTrue(notes.read_text(encoding="utf-8").strip())

    def test_documented_version_matches_ui_and_guide(self):
        for filename, pattern in (
            ("README.md", r"\[Ace ([\d.]+)\]\(https://github.com/praxpur/Ace/releases/latest\)"),
            ("frontend/src/AboutDialog.vue", r"about-english-name[^<]*>Ace</em>\s*<span>([\d.]+)</span>"),
            ("packaging/使用说明.txt", r"^分刷酱 · Ace ([\d.]+) · 使用说明"),
        ):
            with self.subTest(filename=filename):
                found = re.search(pattern, (ROOT / filename).read_text(encoding="utf-8"))
                self.assertIsNotNone(found)
                self.assertEqual(found.group(1), VERSION)

    def test_windows_file_and_product_versions_match(self):
        from ast import literal_eval

        info = (ROOT / "packaging" / "version_info.txt").read_text(encoding="utf-8")
        value = tuple(map(int, VERSION.split("."))) + (0,)
        for field in ("filevers", "prodvers"):
            found = re.findall(rf"\b{field}\s*=\s*(\([\d,\s]+\))", info)
            self.assertEqual([literal_eval(item) for item in found], [value])
        for field in ("FileVersion", "ProductVersion"):
            found = re.findall(rf"StringStruct\('{field}',\s*'([\d.]+)'\)", info)
            self.assertEqual(found, [VERSION + ".0"])
