"""Shared helpers for the thesis screenshot scripts (Playwright with the cached Chrome for Testing)."""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from playwright.sync_api import BrowserContext, Page, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT.parent / "SOICT_DATN_Application_VIE_Template" / "Hinhve" / "man-hinh"
WEB = os.environ.get("MVA_WEB", "http://localhost:3000")
CHROME = Path.home() / "Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
EMAIL = "thesis.demo@example.com"
PASSWORD = "Passw0rd!"
FAKE_AUDIO = os.environ.get("MVA_FAKE_AUDIO", "/tmp/mva_shots/demo.wav")


@contextmanager
def browser_context(width: int = 1440, height: int = 900, mobile: bool = False) -> Iterator[BrowserContext]:
    """Open a Chrome context that auto-grants the microphone and feeds a WAV file as the microphone.

    Args:
        width: Viewport width in CSS pixels.
        height: Viewport height in CSS pixels.
        mobile: Emulate a phone (touch, mobile user agent).

    Yields:
        A browser context; closed on exit.
    """
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=str(CHROME),
            headless=True,
            args=[
                "--use-fake-ui-for-media-stream",
                "--use-fake-device-for-media-stream",
                f"--use-file-for-fake-audio-capture={FAKE_AUDIO}",
            ],
        )
        context = browser.new_context(
            viewport={"width": width, "height": height},
            locale="vi-VN",
            device_scale_factor=1.5,
            is_mobile=mobile,
            has_touch=mobile,
            permissions=["microphone"],
        )
        try:
            yield context
        finally:
            context.close()
            browser.close()


def login(page: Page) -> None:
    """Sign in through the real login form and wait for the dashboard."""
    page.goto(f"{WEB}/login")
    page.get_by_label("Địa Chỉ Email").fill(EMAIL)
    page.get_by_label("Mật Khẩu").fill(PASSWORD)
    page.get_by_role("button", name="Đăng Nhập").click()
    page.wait_for_url("**/meetings**", timeout=20000)


def shot(page: Page, name: str, full_page: bool = False) -> Path:
    """Save a screenshot under ``Hinhve/man-hinh``.

    Args:
        page: Page to capture.
        name: File name without extension.
        full_page: Capture the whole scroll height instead of the viewport.

    Returns:
        Path of the PNG.
    """
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    page.add_style_tag(content="nextjs-portal, [data-nextjs-toast] { display: none !important; }")
    path = OUT_DIR / f"{name}.png"
    page.screenshot(path=str(path), full_page=full_page)
    return path
