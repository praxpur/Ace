"""Offline catalog and player snapshots; no platform access or progress writes."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from treehouse.adapter import CatalogRecord, PageProbe
from treehouse.config import Settings
from treehouse.errors import PlaybackError, UserCancelled
from treehouse.models import Choice, PageKind
from treehouse.workflow import VideoJob, Workflow


class ProgressStatusTests(unittest.TestCase):
    def setUp(self):
        self.adapter = Mock()
        self.events = []
        self.workflow = Workflow(Settings(), choose=None, adapter=self.adapter,
                                 emit=self.events.append)
        self.url = "https://course.invalid/lesson"
        self.page = Mock(url=self.url)
        self.page.is_closed.return_value = False
        self.scope = SimpleNamespace(url=self.url)
        self.video = Choice("row:1", "示例", "00:10")
        self.job = VideoJob(None, self.url, self.video, "sig", completed=True)
        self.old = CatalogRecord(self.video, None, "sig", True)
        self.catalog = PageProbe(self.page, self.scope, PageKind.RESOURCES,
                                 self.url, records=[self.old])
        self.adapter.is_shared_course.return_value = True

    def status(self):
        return self.workflow.catalog_status_after_play(self.catalog, self.job)

    def test_only_new_matching_row_is_evidence(self):
        for value in (True, False, None):
            with self.subTest(value=value):
                row = CatalogRecord(Choice("new-index", "示例", "00:10"), None, "sig", value)
                self.adapter.shared_resource_records.return_value = [row]
                self.assertIs(self.status(), value)
        self.adapter.is_shared_course.return_value = False
        self.adapter.resource_records.return_value = []
        self.assertIsNone(self.status())
        self.adapter.resource_records.assert_called_once_with(self.scope)

    def test_missing_ambiguous_or_changed_catalog_is_unknown(self):
        for rows in ([], [self.old, self.old], [CatalogRecord(self.video, None, "other", True)]):
            self.adapter.shared_resource_records.return_value = rows
            self.assertIsNone(self.status())
        self.adapter.shared_resource_records.reset_mock()
        self.scope.url += "/another-course"
        self.assertIsNone(self.status())
        self.adapter.shared_resource_records.assert_not_called()
        self.assertIsNone(self.workflow.catalog_status_after_play(None, self.job))

    def test_transient_read_error_is_unknown_but_cancel_propagates(self):
        self.adapter.shared_resource_records.side_effect = TimeoutError("frame detached")
        self.assertIsNone(self.status())
        self.adapter.shared_resource_records.side_effect = UserCancelled("stop")
        with self.assertRaises(UserCancelled):
            self.status()

    def run_one(self, player_error=None):
        context = SimpleNamespace(pages=[self.page])
        playback = PageProbe(self.page, self.scope, PageKind.VIDEO, self.url)
        self.workflow.open_url = Mock(return_value=self.catalog)
        self.adapter.follow_click.return_value = playback
        self.adapter.video_locator.return_value = (self.scope, Mock())
        self.workflow.finish = lambda status, message: (status, message)
        with patch("treehouse.workflow.VideoPlayer") as player:
            player.return_value.play.side_effect = player_error
            return self.workflow.play_queue(context, self.page, [self.job])

    def test_media_ended_does_not_promote_incomplete_to_confirmed(self):
        self.adapter.shared_resource_records.return_value = [
            CatalogRecord(self.video, None, "sig", False)]
        result, message = self.run_one()
        events = [event.data for event in self.events if event.kind == "queue"]
        self.assertEqual(result, "complete")  # local playback queue, not a credit receipt
        self.assertIn("未完成 1 个", message)
        self.assertEqual(events[0]["platform_counts"]["incomplete"], 0)
        self.assertEqual(events[1]["completed"], 1)
        self.assertEqual(events[1]["platform_status"], "incomplete")
        self.assertEqual(events[1]["platform_counts"], {"confirmed": 0, "incomplete": 1, "unknown": 0})

    def test_playback_failure_is_not_counted_as_media_ended(self):
        with self.assertRaises(PlaybackError):
            self.run_one(PlaybackError("播放超时"))
        events = [event.data for event in self.events if event.kind == "queue"]
        self.assertEqual([event["completed"] for event in events], [0])
        self.adapter.shared_resource_records.assert_not_called()
