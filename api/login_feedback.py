"""Normalize authentication failures and respect platform login cooldowns."""

import math
import re
import threading
import time

from api.privacy import redact

_COOLDOWN_HINT = re.compile(r"冷却|频繁|次数.{0,8}(?:过多|超限|上限|限制)|(?:暂时|已被|被)锁定|(?:分钟|小时|秒)后.{0,10}(?:再|重试|登录)|too many (?:attempts|requests)|retry after", re.I)
_WAIT = re.compile(r"(\d+)\s*(小时|分钟|秒|hours?|minutes?|seconds?)", re.I)


def failure_message(payload, status_code, retry_after=None):
    """Return a safe, meaningful server message and indicated wait duration."""
    message = ""
    if isinstance(payload, dict):
        for key in ("msg2", "msg", "message", "error_description", "error"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                message = redact(value.strip())
                break
    limited = status_code == 429 or bool(_COOLDOWN_HINT.search(message))
    seconds = 0
    if limited:
        durations = []
        for amount, unit in _WAIT.findall(message):
            factor = 3600 if unit.lower().startswith(("小时", "hour")) else (
                60 if unit.lower().startswith(("分钟", "minute")) else 1)
            durations.append(int(amount) * factor)
        if str(retry_after or "").strip().isdigit():
            durations.append(int(retry_after))
        seconds = max(durations, default=900)
        seconds = max(seconds, 1)
    if not message:
        message = "超星限制了登录请求，请稍后再试。" if limited else (
            "超星未返回登录成功，请检查账号密码或网络连接。")
    return {"status": False, "msg": message, "cooldown_seconds": seconds}


class PasswordLoginGuard:
    """One password request at a time; don't retry during a platform cooldown."""

    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._lock = threading.Lock()
        self._deadline = 0.0
        self._message = ""

    def perform(self, operation):
        if not self._lock.acquire(blocking=False):
            return {"status": False, "msg": "正在登录，请等待当前请求结束。"}
        try:
            remaining = math.ceil(self._deadline - self._clock())
            if remaining > 0:
                return {"status": False, "msg": self._message, "cooldown_seconds": remaining}
            result = operation()
            seconds = result.get("cooldown_seconds", 0)
            if not result.get("status") and seconds > 0:
                self._deadline = self._clock() + seconds
                self._message = result["msg"]
            return result
        finally:
            self._lock.release()
