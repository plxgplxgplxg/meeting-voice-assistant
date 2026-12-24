"""Chụp toàn bộ ảnh giao diện của quyển từ dữ liệu do ``seed_demo.py`` tạo.

Chạy: ``.venv/bin/python docs/do-an-nguon/scripts/screenshots/capture_ui.py [tên ảnh ...]``.
Mật khẩu các tài khoản mẫu đọc từ ``.local-run/demo-password``.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

from playwright.sync_api import Browser, Page, sync_playwright

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "docs/SOICT_DATN_Application_VIE_Template/Hinhve/man-hinh"
WEB = "http://localhost:3000"
CHROME = (Path.home() / "Library/Caches/ms-playwright/chromium-1234/chrome-mac-arm64"
          / "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
HOST = "ha.nguyen@example.com"
MEMBER = "linh.pham@example.com"
WIDTH = 1180
HIDE_DEV_BADGE = """addEventListener('DOMContentLoaded', () => {
  const style = document.createElement('style');
  style.textContent = 'nextjs-portal{display:none!important}';
  document.head.append(style);
})"""


def open_page(browser: Browser, email: str | None, height: int) -> Page:
    """Mở một phiên trình duyệt mới, đăng nhập nếu có email.

    Args:
        browser: Trình duyệt đang chạy.
        email: Tài khoản mẫu, hoặc ``None`` để ở trạng thái khách.
        height: Chiều cao khung nhìn, tính bằng CSS pixel.

    Returns:
        Trang đã sẵn sàng điều hướng.
    """
    context = browser.new_context(viewport={"width": WIDTH, "height": height}, device_scale_factor=1.7, locale="vi-VN")
    context.add_init_script(HIDE_DEV_BADGE)
    page = context.new_page()
    if email:
        page.goto(f"{WEB}/login")
        page.fill("input[type=email]", email)
        page.fill("input[type=password]", (ROOT / ".local-run/demo-password").read_text().strip())
        page.keyboard.press("Enter")
        page.wait_for_url("**/home*")
    return page


def open_meeting(page: Page, title: str) -> None:
    """Mở trang chi tiết của cuộc họp có tiêu đề cho trước từ danh sách cuộc họp."""
    page.goto(f"{WEB}/meetings")
    page.get_by_role("link", name=title).first.click()
    page.wait_for_url("**/meetings/*-*")
    page.wait_for_timeout(2500)


def ask(page: Page, question: str) -> None:
    """Gửi một câu hỏi cho trợ lý đang mở và đợi câu trả lời xong."""
    box = page.locator("main input[type=text], main input:not([type]), main textarea").filter(visible=True).last
    box.fill(question)
    box.press("Enter")
    page.wait_for_timeout(20_000)
    page.evaluate("document.activeElement?.blur()")


def goto(path: str) -> Callable[[Page], None]:
    """Tạo bước chụp chỉ gồm việc mở một đường dẫn."""
    def step(page: Page) -> None:
        page.goto(WEB + path)
        page.wait_for_timeout(3000)
    return step


def live_room(page: Page) -> None:
    """Vào phòng đang họp và mở tab trò chuyện."""
    page.goto(f"{WEB}/home")
    page.get_by_role("link", name="Vào phòng").click()
    page.wait_for_timeout(3000)
    page.get_by_role("tab", name="Trò chuyện").click()
    page.wait_for_timeout(800)


def room_assistant(page: Page) -> None:
    """Hỏi trợ lý trong phòng đang họp."""
    page.goto(f"{WEB}/home")
    page.get_by_role("link", name="Vào phòng").click()
    page.wait_for_timeout(3000)
    ask(page, "Ai chạy lại kiểm thử tải và khi nào?")


def proposal(page: Page) -> None:
    """Nhờ trợ lý sửa transcript để hiện thẻ đề xuất."""
    open_meeting(page, "Giao ban tuần 50")
    page.get_by_role("tab", name="Trợ lý").click()
    ask(page, "Thay 'bộ nhớ đệm' thành 'cache' trong toàn bộ transcript")


SHOTS: dict[str, tuple[str | None, int, Callable[[Page], None]]] = {
    "tl-landing": (None, 760, goto("/")),
    "tl-dang-nhap": (None, 680, goto("/login")),
    "tl-thanh-toan": (HOST, 640, goto("/checkout?plan=pro")),
    "tl-trang-chu": (MEMBER, 700, goto("/home")),
    "tl-chuan-bi": (HOST, 760, lambda page: open_meeting(page, "Giao ban tuần 52")),
    "tl-viec-cua-toi": (MEMBER, 460, goto("/tasks")),
    "tl-phong-hop": (HOST, 720, live_room),
    "tl-tro-ly-phong": (HOST, 720, room_assistant),
    "tl-tom-tat": (HOST, 800, lambda page: open_meeting(page, "Giao ban tuần 50")),
    "tl-de-xuat": (HOST, 800, proposal),
    "tl-tro-ly-thu-vien": (HOST, 900, lambda page: (
        goto("/assistant")(page), ask(page, "Hiệu năng trang tìm kiếm thay đổi thế nào giữa hai cuộc họp gần nhất?"))[-1]),
}


def main(names: list[str]) -> None:
    """Chụp các ảnh được nêu tên, hoặc tất cả khi không nêu tên nào."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=str(CHROME), headless=True)
        for name in names or list(SHOTS):
            email, height, step = SHOTS[name]
            page = open_page(browser, email, height)
            step(page)
            page.screenshot(path=str(OUT / f"{name}.png"))
            page.context.close()
            print("chụp xong:", name)
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1:])
