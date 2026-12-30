"""Offline regressions for real login response shapes and the desktop bridge."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import requests
from api.base import Account, Chaoxing, SessionManager
from api.login_feedback import PasswordLoginGuard, failure_message


class LoginFeedbackTest(unittest.TestCase):
    def test_password_message_preferred(self):
        result = failure_message({"msg2": "账号或密码错误", "msg": "失败"}, 200)
        self.assertEqual(result, {"status": False, "msg": "账号或密码错误", "cooldown_seconds": 0})

    def test_alternate_fields_and_invalid_payload(self):
        self.assertEqual(failure_message({"message": "密码错误"}, 403)["msg"], "密码错误")
        self.assertIn("超星", failure_message(None, 502)["msg"])

    def test_cooldown_does_not_guess_when_password_wrong(self):
        self.assertEqual(failure_message({"msg2": "密码错误"}, 200)["cooldown_seconds"], 0)
        self.assertEqual(failure_message({"msg2": "登录次数过多，请15分钟后再次登录"}, 200)["cooldown_seconds"], 900)
        self.assertEqual(failure_message({"msg2": "请求频繁"}, 429, "120")["cooldown_seconds"], 120)

    def test_cooldown_blocks_network_until_wait_elapsed(self):
        now = [100.0]
        guard = PasswordLoginGuard(clock=lambda: now[0])
        login = Mock(side_effect=[{"status": False, "msg": "15分钟后重试", "cooldown_seconds": 900},
                                 {"status": True, "msg": "登录成功"}])
        self.assertEqual(guard.perform(login)["cooldown_seconds"], 900)
        now[0] += 30
        self.assertEqual(guard.perform(login)["cooldown_seconds"], 870)
        login.assert_called_once()
        now[0] += 870
        self.assertTrue(guard.perform(login)["status"])
        self.assertEqual(login.call_count, 2)

    def test_parallel_password_request_not_sent(self):
        guard = PasswordLoginGuard()
        nested = Mock()
        result = guard.perform(lambda: guard.perform(nested))
        self.assertIn("正在登录", result["msg"])
        nested.assert_not_called()

    def test_password_http_error_and_non_json(self):
        cx = Chaoxing(Account("mock-user", "mock-secret"))
        for code, payload in ((403, {"msg2": "密码错误"}), (429, {"msg2": "请15分钟后重试"}), (502, None)):
            response = requests.Response()
            response.status_code = code
            response._content = json.dumps(payload, ensure_ascii=False).encode() if payload else b"<html>"
            response.encoding = "utf-8"
            with patch("api.base.requests.Session") as session:
                session.return_value.post.return_value = response
                result = cx._password_login_once()
                self.assertFalse(result["status"])
                if code == 403:
                    self.assertEqual(result["msg"], "密码错误")
                if code == 429:
                    self.assertEqual(result["cooldown_seconds"], 900)
                self.assertEqual(session.return_value.post.call_count, 1)

    def test_automatic_relogin_failure_stops_retrying(self):
        cx = Mock()
        cx.account.username = "dummy"
        cx.account.password = "dummy"
        cx._login_failed = False
        cx._validate_cookie_session.return_value = False
        cx.login.return_value = {"status": False, "msg": "密码错误"}
        self.assertFalse(SessionManager.relogin_if_needed(cx))
        self.assertFalse(SessionManager.relogin_if_needed(cx))
        cx.login.assert_called_once()

    def test_desktop_bridge_transmits_feedback_and_does_not_keep_failed_session(self):
        import gui_main
        config = json.dumps({"common": {"username": "test-user", "password": "test-pass"}})
        with tempfile.TemporaryDirectory() as temp, patch.object(
                gui_main, "GUI_CONFIG_PATH", str(Path(temp) / "config.json")), patch.object(
                gui_main, "init_chaoxing") as initialize:
            api = gui_main.Api()
            initialize.return_value.login.return_value = {
                "status": False, "msg": "登录频繁，请15分钟后重试", "cooldown_seconds": 900}
            result = api.save_config_and_login(config)
            self.assertEqual(result, {"success": False, "msg": "登录频繁，请15分钟后重试",
                                      "cooldown_seconds": 900})
            self.assertIsNone(api._chaoxing)
            self.assertFalse(api.get_courses()["success"])
            self.assertFalse(api.start_tasks("[]")["success"])
            initialize.return_value.login.return_value = {"status": True, "msg": "登录成功"}
            self.assertTrue(api.save_config_and_login(config)["success"])
            self.assertIs(api._chaoxing, initialize.return_value)
