"""Offline tests for system browser selection and independent Playwright sessions."""
import os
import sys
import unittest
from unittest.mock import Mock, patch

from playwright.sync_api import Error
from treehouse.browser_runtime import launch_browser
from treehouse.config import Settings
from treehouse.errors import DependencyError


class BrowserRuntimeTests(unittest.TestCase):
    def test_windows_prefers_edge(self):
        chromium = Mock()
        messages = []
        with patch("treehouse.browser_runtime.sys.platform", "win32"), patch.object(Settings, "executable", return_value=None):
            result = launch_browser(chromium, Settings(headless=True), messages.append)
        self.assertIs(result, chromium.launch.return_value)
        chromium.launch.assert_called_once_with(channel="msedge", headless=True, timeout=30000)
        self.assertIn("Microsoft Edge", messages[-1])

    def test_edge_failure_then_chrome(self):
        chromium = Mock()
        chrome = Mock()
        chromium.launch.side_effect = [Error("missing"), chrome]
        with patch("treehouse.browser_runtime.sys.platform", "win32"), patch.object(Settings, "executable", return_value=None):
            result = launch_browser(chromium, Settings(connection_mode="direct"))
        self.assertIs(result, chrome)
        self.assertEqual([c.kwargs["channel"] for c in chromium.launch.call_args_list], ["msedge", "chrome"])
        self.assertTrue(all(c.kwargs["args"] == ["--no-proxy-server"] for c in chromium.launch.call_args_list))

    def test_existing_playwright_chromium_is_third_choice(self):
        chromium = Mock()
        fallback = Mock()
        chromium.launch.side_effect = [Error("missing"), Error("missing"), fallback]
        with patch("treehouse.browser_runtime.sys.platform", "win32"), patch.object(Settings, "executable", return_value=None):
            self.assertIs(launch_browser(chromium, Settings()), fallback)
        self.assertNotIn("channel", chromium.launch.call_args.kwargs)

    def test_missing_browser_actionable_no_install(self):
        chromium = Mock()
        chromium.launch.side_effect = Error("missing")
        with patch("treehouse.browser_runtime.sys.platform", "win32"), patch.object(Settings, "executable", return_value=None):
            with self.assertRaisesRegex(DependencyError, "不会自动下载安装浏览器"):
                launch_browser(chromium, Settings())
        self.assertEqual(chromium.launch.call_count, 3)

    def test_explicit_browser_override_and_nonwindows_defaults(self):
        chromium = Mock()
        with patch("treehouse.browser_runtime.sys.platform", "win32"), patch.object(Settings, "executable", return_value="explicit.exe"):
            launch_browser(chromium, Settings())
        chromium.launch.assert_called_once_with(executable_path="explicit.exe", headless=False, timeout=30000)
        chromium.reset_mock()
        with patch("treehouse.browser_runtime.sys.platform", "linux"), patch.object(Settings, "executable", return_value=None):
            launch_browser(chromium, Settings())
        chromium.launch.assert_called_once_with(headless=False, timeout=30000)

    def test_cancellation_is_checked_before_fallback(self):
        chromium = Mock()
        chromium.launch.side_effect = Error("missing")
        check = Mock(side_effect=[None, RuntimeError("cancelled")])
        with patch("treehouse.browser_runtime.sys.platform", "win32"), patch.object(Settings, "executable", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "cancelled"):
                launch_browser(chromium, Settings(), check=check)
        chromium.launch.assert_called_once()


@unittest.skipUnless(sys.platform == "win32" and os.getenv("TREE_RUN_SYSTEM_BROWSER_TESTS") == "1",
                     "installed Windows system browser smoke test")
class SystemBrowserSmokeTest(unittest.TestCase):
    def test_system_browser_launch_and_independent_context(self):
        from playwright.sync_api import sync_playwright

        messages = []
        with sync_playwright() as pw, patch.object(Settings, "executable", return_value=None):
            browser = launch_browser(pw.chromium, Settings(headless=True), messages.append)
            try:
                # The test must use a system browser, not the packaged/cached Chromium.
                self.assertTrue(any("已启动 Microsoft Edge" in m or "已启动 Google Chrome" in m for m in messages))
                context = browser.new_context()
                try:
                    self.assertEqual(context.cookies(), [])
                    page = context.new_page()
                    page.goto("data:text/html,<h1>Offline browser smoke</h1>")
                    self.assertEqual(page.locator("h1").inner_text(), "Offline browser smoke")
                    self.assertTrue(page.screenshot().startswith(b"\x89PNG"))
                finally:
                    context.close()
            finally:
                browser.close()
