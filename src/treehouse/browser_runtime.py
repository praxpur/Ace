"""Launch an isolated Playwright browser without shipping a browser binary."""

import sys

from .errors import DependencyError


def launch_browser(chromium, settings, log=lambda message: None, check=lambda: None):
    """Prefer installed Edge/Chrome on Windows, with existing Chromium as fallback.

    An explicit developer executable remains authoritative. Playwright launch()
    creates a fresh profile; callers use only Ace's own storage_state.
    """
    from playwright.sync_api import Error

    options = {"headless": settings.headless,
               "timeout": settings.page_timeout * 1000}
    if settings.connection_mode == "direct":
        options["args"] = ["--no-proxy-server"]
        log("本次浏览器使用直连，不使用系统代理。")

    explicit = settings.executable()
    if explicit:
        check()
        browser = chromium.launch(executable_path=explicit, **options)
        log("已启动指定浏览器。")
        return browser

    if sys.platform != "win32":
        check()
        return chromium.launch(**options)

    for channel, name in (("msedge", "Microsoft Edge"), ("chrome", "Google Chrome"),
                          (None, "已安装的 Playwright Chromium")):
        check()
        try:
            browser = chromium.launch(**options, **({"channel": channel} if channel else {}))
        except Error:
            log(f"{name} 无法启动，将检查下一个浏览器。")
            continue
        log(f"已启动 {name}（独立会话）。")
        return browser

    raise DependencyError(
        "无法启动本机 Edge、Chrome 或已安装的 Playwright Chromium。"
        "请安装或更新 Microsoft Edge/Google Chrome，并检查浏览器策略。"
        "Ace 不会自动下载安装浏览器。"
    )
