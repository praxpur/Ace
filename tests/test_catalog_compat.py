"""Read-only catalog recognition using synthetic, completely offline pages."""
import os
import unittest

from treehouse.adapter import ZhihuishuAdapter
from treehouse.config import Settings
from treehouse.models import PageKind


class HostBoundaryTests(unittest.TestCase):
    def test_unrelated_host_never_queries_the_dom(self):
        for url in (
            "https://fusioncourseh5.zhihuishu.com.invalid/study",
            "https://unrelated.invalid/?next=https://hike.zhihuishu.com",
            "https://studyvideoh5.zhihuishu.com/not-the-catalog",
        ):
            with self.subTest(url=url):
                self.assertEqual(ZhihuishuAdapter().identify_catalog(None, url), ("", 0))


@unittest.skipUnless(os.getenv("TREE_RUN_BROWSER_TESTS") == "1", "use --browser")
class CatalogCompatibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.pw = sync_playwright().start()
        cls.addClassCleanup(cls.pw.stop)
        cls.browser = cls.pw.chromium.launch(headless=True, executable_path=Settings().executable())
        cls.addClassCleanup(cls.browser.close)

    def probe(self, url, markup):
        context = self.browser.new_context(service_workers="block")
        self.addCleanup(context.close)
        # Fulfill every HTTP request locally; no test talks to a course platform.
        context.route("**/*", lambda route: route.fulfill(
            content_type="text/html; charset=utf-8", body=markup))
        page = context.new_page()
        page.goto(url)
        return ZhihuishuAdapter().probe_page(page)[0]

    def test_shared_layouts_do_not_create_new_playable_rows(self):
        url = "https://studyvideoh5.zhihuishu.com/stuStudy"
        for layout, markup in (
            ("shared-modern", '<div class="child-info hasvideo"><b class="child-name">A</b></div>'),
            ("shared-legacy", '<div class="clearfix video"><b id="lessonOrder">B</b></div>'),
        ):
            with self.subTest(layout=layout):
                probe = self.probe(url, markup)
                self.assertEqual((probe.catalog_layout, probe.catalog_rows), (layout, 1))
                self.assertFalse(probe.records)
                self.assertEqual(probe.kind, PageKind.LOADING)

    def test_fusion_counts_only_visible_titled_rows_without_clicks(self):
        markup = """<section class="chapter-item">
            <div class="chapter-item" onclick="this.remove()"><b class="item-name">A</b></div>
            <div class="chapter-item"><b class="item-name">A</b></div>
            <div class="chapter-item" hidden><b class="item-name">hidden</b></div>
            <div class="chapter-item"><b class="item-name" hidden>hidden label</b></div>
            <div class="chapter-item"><b class="item-name"> </b></div>
        </section>"""
        probe = self.probe("https://fusioncourseh5.zhihuishu.com/demo", markup)
        self.assertEqual(probe.serializable()["catalog_layout"], "fusion")
        self.assertEqual(probe.serializable()["catalog_rows"], 2)
        self.assertFalse(probe.records)
        self.assertEqual(probe.kind, PageKind.UNKNOWN)
        self.assertEqual(probe.scope.locator("[onclick]").count(), 1)

    def test_flipped_requires_both_row_and_title(self):
        markup = """<div class="file-item"><span title="A">A</span></div>
            <div class="file-item">loose text</div><span title="Elsewhere">B</span>"""
        probe = self.probe("https://hike.zhihuishu.com/demo", markup)
        self.assertEqual((probe.catalog_layout, probe.catalog_rows), ("flipped", 1))
        self.assertFalse(probe.records)

    def test_partial_shared_rows_do_not_hide_valid_lessons(self):
        markup = """<ul class="chapterScrollbar">
            <li class="video"><span class="time">00:30</span></li>
            <li class="video"><span class="catalogue_title">绪论</span></li>
        </ul>"""
        probe = self.probe("https://studyvideoh5.zhihuishu.com/stuStudy", markup)
        self.assertEqual(probe.kind, PageKind.RESOURCES)
        self.assertEqual(probe.catalog_rows, 1)
        self.assertEqual([(r.choice.label, r.choice.detail) for r in probe.records],
                         [("绪论", "共享课")])
        self.assertIsNone(probe.records[0].completed)

    def test_login_precedes_catalog_identification(self):
        markup = """<input><p>我已阅读并同意</p>
            <div class="chapter-item"><b class="item-name">A</b></div>"""
        probe = self.probe("https://fusioncourseh5.zhihuishu.com/demo", markup)
        self.assertEqual(probe.kind, PageKind.LOGIN)
        self.assertNotIn("catalog_layout", probe.serializable())
