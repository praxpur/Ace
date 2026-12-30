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

    def test_release_publishes_exe_installer_and_checksum(self):
        workflow = (ROOT / ".github/workflows/fenshuajiang-ci.yml").read_text(encoding="utf-8")
        script = (ROOT / "packaging/AceInstaller.iss").read_text(encoding="utf-8-sig")
        self.assertIn(f"Release Ace {VERSION}", workflow)
        self.assertIn(f"'v{VERSION}'", workflow)
        self.assertIn("Ace-$version-windows-x64-setup.exe", workflow)
        self.assertIn("steps.package.outputs.installer }}.sha256", workflow)
        self.assertNotIn("Compress-Archive", workflow)
        self.assertNotIn("windows-x64.zip", workflow)
        self.assertIn("OutputBaseFilename=Ace-{#AppVersion}-windows-x64-setup", script)
        self.assertIn("AppVersion={#AppVersion}", script)
        self.assertIn("Verify installer and uninstaller", workflow)

    def test_installer_is_per_user_and_excludes_private_runtime_files(self):
        script = (ROOT / "packaging/AceInstaller.iss").read_text(encoding="utf-8-sig")
        self.assertIn("PrivilegesRequired=lowest", script)
        self.assertIn(r"DefaultDirName={localappdata}\Programs\Ace", script)
        self.assertIn("gui_config.json,cookies.txt,.state", script)
        self.assertIn("skipifsilent", script)
        self.assertNotIn("[UninstallDelete]", script)
        self.assertIn('WorkingDir: "{app}"', script)

    def test_slim_installer_uses_system_browser(self):
        workflow = (ROOT / ".github/workflows/fenshuajiang-ci.yml").read_text(encoding="utf-8")
        release = workflow.split("  release:", 1)[1]
        spec = (ROOT / "Fenshuajiang.spec").read_text(encoding="utf-8")
        self.assertNotIn("playwright install chromium", release)
        self.assertNotIn("PLAYWRIGHT_BROWSERS_PATH", spec)
        self.assertIn("Unexpected browser binary in slim install", release)
        self.assertIn("Verify installed Windows browser", workflow)
        self.assertIn("Playwright driver is missing", release)
