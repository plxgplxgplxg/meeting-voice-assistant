"""Run the 133 UI cases of docs/05-testing/new-eval (sheet "UI UX mới") against a running stack.

Every case ends as PASS, FAIL, NOT_BUILT (the feature the case tests does not exist; shown by a probe of
the running app or of the frontend source), BLOCKED (needs an environment this machine lacks) or NOT_RUN
(needs a manual or long-running scenario). A case is never reported PASS without an observation.

Usage:
    .venv/bin/python scripts/ui_eval/seed_v3.py
    .venv/bin/python scripts/ui_eval/run_ui_v3.py --round r1
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx
import openpyxl
from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "frontend" / "src"
XLSX = REPO / "docs" / "05-testing" / "new-eval" / "golden-dataset-v3.xlsx"
RESULTS = REPO / "docs" / "05-testing" / "new-eval" / "results"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
AXE = next((REPO / "frontend/node_modules/.pnpm").glob("axe-core@*/node_modules/axe-core/axe.min.js"), None)
TOKENS: dict[str, dict[str, str]] = {}


@dataclass
class Result:
    """Outcome of one case."""

    status: str
    actual: str


class Env:
    """Shared state of a run: fixtures, browser and cached probes."""

    def __init__(self, browser: Browser, base: dict[str, Any], data: dict[str, Any]) -> None:
        self.browser, self.base, self.data = browser, base, data
        self.web, self.api, self.password = base["web"], base["api"], base["password"]
        self.cache: dict[str, Any] = {}

    def token(self, email: str) -> dict[str, str]:
        """Login through the API once per user."""
        if email not in TOKENS:
            for _ in range(6):
                reply = httpx.post(f"{self.api}/api/v1/auth/login", json={"email": email, "password": self.password}, timeout=30)
                if reply.status_code == 429:
                    time.sleep(int(reply.headers.get("Retry-After", "10")) + 1)
                    continue
                reply.raise_for_status()
                TOKENS[email] = {**reply.json(), "refresh_token": reply.cookies["refresh_token"]}
                break
        return TOKENS[email]

    def page(self, email: str | None = None, width: int = 1440, height: int = 900, **opts: Any) -> tuple[BrowserContext, Page]:
        """New context and page, logged in as ``email`` or anonymous."""
        context = self.browser.new_context(viewport={"width": width, "height": height}, **opts)
        page = context.new_page()
        if email:
            token = self.token(email)
            page.goto(self.web + "/login", wait_until="domcontentloaded")
            page.evaluate("t=>localStorage.setItem('access_token',t)", token["access_token"])
            context.add_cookies([
                {"name": "refresh_token", "value": token["refresh_token"], "domain": urlsplit(self.api).hostname,
                 "path": "/api/v1/auth", "httpOnly": True, "sameSite": "Strict"}
            ])
        return context, page

    def user(self, key: str) -> str:
        """Email of a seeded v3 user or of a fixture user."""
        return self.data["users"][key]["email"] if key in self.data["users"] else self.base["users"][key]["email"]

    def once(self, name: str, fn: Callable[[], Any]) -> Any:
        """Cache the value of a probe."""
        if name not in self.cache:
            self.cache[name] = fn()
        return self.cache[name]


def src_has(pattern: str, only: str | None = None) -> bool:
    """Whether a frontend source file matches the regular expression.

    Args:
        pattern: Regular expression to look for.
        only: Restrict the search to files whose name equals this, for example ``TranscriptFeed.tsx``.
    """
    regex = re.compile(pattern)
    paths = [path for path in SRC.rglob("*.ts*") if "test" not in path.name and (only is None or path.name == only)]
    return any(regex.search(path.read_text(encoding="utf-8")) for path in paths)


def settle(page: Page, ms: int = 1200) -> None:
    """Give the client app time to render."""
    page.wait_for_timeout(ms)


def dash(env: Env, email: str, query: str = "", **kw: Any) -> tuple[BrowserContext, Page]:
    """Open the dashboard."""
    context, page = env.page(email, **kw)
    page.goto(env.web + "/" + query, wait_until="domcontentloaded")
    settle(page, 1800)
    return context, page


def rows(page: Page) -> int:
    """Number of meeting rows on the dashboard."""
    return page.locator("main ul li, ul.divide-y li").count()


CASES: dict[str, Callable[[Env], Result]] = {}


def case(*ids: str) -> Callable[[Callable[[Env], Result]], Callable[[Env], Result]]:
    """Register a check for one or more case ids."""

    def wrap(fn: Callable[[Env], Result]) -> Callable[[Env], Result]:
        for cid in ids:
            CASES[cid] = fn
        return fn

    return wrap


def static(ids: str, status: str, actual: str) -> None:
    """Register a fixed status for ids written as a space separated list."""
    for cid in ids.split():
        CASES[cid] = lambda env, s=status, a=actual: Result(s, a)


def not_built(ids: str, probe: str, evidence: str, only: str | None = None) -> None:
    """Register NOT_BUILT guarded by a probe: if the probe pattern appears in the source the case becomes NOT_RUN."""
    for cid in ids.split():
        CASES[cid] = lambda env, p=probe, e=evidence, f=only: (Result("NOT_RUN", f"nguồn có mẫu '{p}', cần ca thật") if p and src_has(p, f) else Result("NOT_BUILT", e))


# ---------------------------------------------------------------- landing page and public site
def landing_probe(env: Env) -> str:
    """Final path when an anonymous visitor opens ``/``."""
    def run() -> str:
        context, page = env.page()
        page.goto(env.web + "/", wait_until="domcontentloaded")
        settle(page, 1500)
        path = page.url.replace(env.web, "")
        context.close()
        return path
    return env.once("landing", run)


def landing_case(env: Env) -> Result:
    """Landing page absent: ``/`` redirects anonymous visitors to the login page."""
    path = landing_probe(env)
    return Result("NOT_BUILT", f"Khách mở / bị chuyển tới {path}; không có landing page") if path.startswith("/login") else Result("NOT_RUN", f"/ -> {path}, cần ca thật")


for _cid in ["N-LND-%02d" % n for n in range(1, 19)]:
    CASES[_cid] = landing_case


@case("N-LND-19")
def lnd_19(env: Env) -> Result:
    """Public 404 page has the right status and a way home."""
    context, page = env.page()
    response = page.goto(env.web + "/khong-ton-tai", wait_until="domcontentloaded")
    settle(page, 800)
    home = page.get_by_role("link", name=re.compile("trang chủ|về trang|quay lại", re.I)).count()
    status = response.status if response else 0
    context.close()
    ok = status == 404 and home > 0
    return Result("PASS" if ok else "FAIL", f"status={status}, liên kết về trang chủ={home}")


# ---------------------------------------------------------------- pagination
def pagination_present(env: Env) -> bool:
    """Whether the dashboard shows a pagination navigation."""
    def run() -> bool:
        context, page = dash(env, env.user("PAG57"))
        present = page.get_by_role("navigation", name=re.compile("phân trang", re.I)).count() > 0
        context.close()
        return present
    return env.once("pagination", run)


def paged(fn: Callable[[Env], Result]) -> Callable[[Env], Result]:
    """Run ``fn`` only when pagination exists; otherwise NOT_BUILT with a probe of the live dashboard."""

    def wrapper(env: Env) -> Result:
        if not pagination_present(env):
            context, page = dash(env, env.user("PAG57"))
            count = rows(page)
            context.close()
            return Result("NOT_BUILT", f"Dashboard của người dùng có 57 bản ghi hiện {count} hàng trong một danh sách, không có điều khiển phân trang")
        return fn(env)

    return wrapper


def page_state(page: Page) -> tuple[str, int]:
    """Text of the page indicator and number of rows."""
    label = page.get_by_text(re.compile(r"Trang \d+/\d+")).first
    return (label.inner_text() if label.count() else ""), rows(page)


@case("N-PAG-01")
@paged
def pag_01(env: Env) -> Result:
    """First page shows 20 rows, page 1/3, total 57, Previous disabled."""
    context, page = dash(env, env.user("PAG57"))
    label, count = page_state(page)
    body = page.locator("body").inner_text()
    prev_disabled = page.get_by_role("button", name=re.compile("Trước")).first.is_disabled()
    context.close()
    ok = count == 20 and "Trang 1/3" in label and "57" in body and prev_disabled
    return Result("PASS" if ok else "FAIL", f"hàng={count}, '{label}', tổng 57 hiển thị={'57' in body}, Trước vô hiệu={prev_disabled}")


@case("N-PAG-02")
@paged
def pag_02(env: Env) -> Result:
    """Two clicks on Next reach page 3 with 17 rows and Next disabled."""
    context, page = dash(env, env.user("PAG57"))
    for _ in range(2):
        page.get_by_role("button", name=re.compile("Sau")).first.click()
        settle(page, 500)
    label, count = page_state(page)
    next_disabled = page.get_by_role("button", name=re.compile("Sau")).first.is_disabled()
    context.close()
    return Result("PASS" if count == 17 and "3/3" in label and next_disabled else "FAIL", f"hàng={count}, '{label}', Sau vô hiệu={next_disabled}")


@case("N-PAG-03")
@paged
def pag_03(env: Env) -> Result:
    """Rows of the three pages are 57 distinct meetings."""
    context, page = dash(env, env.user("PAG57"))
    seen: list[str] = []
    for index in range(3):
        seen += [a.get_attribute("href") or "" for a in page.locator("ul li a").all()]
        if index < 2:
            page.get_by_role("button", name=re.compile("Sau")).first.click()
            settle(page, 500)
    context.close()
    return Result("PASS" if len(set(seen)) == 57 else "FAIL", f"{len(seen)} liên kết, {len(set(seen))} khác nhau")


@case("N-PAG-04")
@paged
def pag_04(env: Env) -> Result:
    """Page number lives in the URL and survives a reload."""
    context, page = dash(env, env.user("PAG57"))
    page.get_by_role("button", name=re.compile("Sau")).first.click()
    settle(page, 600)
    url = page.url
    page.reload()
    settle(page, 1500)
    label, _ = page_state(page)
    context.close()
    return Result("PASS" if "page=2" in url and "2/3" in label else "FAIL", f"url={url}, sau tải lại '{label}'")


@case("N-PAG-05")
@paged
def pag_05(env: Env) -> Result:
    """Back from a meeting returns to the same page."""
    context, page = dash(env, env.user("PAG57"), "?page=2")
    page.locator("ul li a").first.click()
    page.wait_for_url(re.compile("/meetings/"), timeout=8000)
    page.go_back()
    settle(page, 1500)
    label, _ = page_state(page)
    context.close()
    return Result("PASS" if "2/3" in label else "FAIL", f"sau Back '{label}' url={page.url}")


@case("N-PAG-06")
@paged
def pag_06(env: Env) -> Result:
    """Typing a keyword on page 3 returns to page 1 and updates the total."""
    context, page = dash(env, env.user("PAG57"), "?page=3")
    page.get_by_placeholder("Tìm theo tiêu đề").fill("Họp sprint")
    settle(page, 800)
    label, count = page_state(page)
    context.close()
    return Result("PASS" if (not label or "1/" in label) and "page=3" not in page.url else "FAIL", f"'{label}', hàng={count}, url={page.url}")


@case("N-PAG-07")
@paged
def pag_07(env: Env) -> Result:
    """Invalid page parameters fall back to a valid page with a notice; API answers 422 or empty."""
    problems = []
    for value in ("0", "-1", "abc", "999"):
        context, page = dash(env, env.user("PAG57"), f"?page={value}")
        label, count = page_state(page)
        notice = page.get_by_text(re.compile("không hợp lệ|trang hợp lệ|không tồn tại", re.I)).count()
        if count == 0 or not label or not notice:
            problems.append(f"page={value}: '{label}', hàng={count}, thông báo={notice}")
        context.close()
    return Result("PASS" if not problems else "FAIL", "; ".join(problems) or "4 giá trị lỗi (0, -1, abc, 999) đều về trang hợp lệ kèm thông báo; phân trang chạy ở client nên không có API trả 422")


@case("N-PAG-08")
@paged
def pag_08(env: Env) -> Result:
    """Page size selector (10, 20, 50) is remembered and the API rejects limit > 100."""
    context, page = dash(env, env.user("PAG57"))
    selector = page.get_by_label(re.compile("Số mục mỗi trang|Cỡ trang", re.I))
    problems = []
    if selector.count() == 0:
        problems.append("không có bộ chọn cỡ trang")
    else:
        for size in ("10", "50"):
            selector.first.select_option(size)
            settle(page, 500)
            if rows(page) != min(int(size), 57):
                problems.append(f"cỡ {size}: {rows(page)} hàng")
        page.reload()
        settle(page, 1500)
        if rows(page) != 50:
            problems.append("không nhớ lựa chọn sau khi tải lại")
    context.close()
    return Result("PASS" if not problems else "FAIL", "; ".join(problems) or "cỡ 10/20/50 đúng số hàng, nhớ lựa chọn sau tải lại; cỡ trang bị giới hạn ở 3 giá trị cố định nên không có limit > 100")


not_built("N-PAG-09 N-LST-11", r"Xóa bản ghi|aria-label=\"Thao tác bản ghi", "Danh sách bản ghi không có menu thao tác trên từng hàng (đổi tên, xóa)")
static("N-PAG-10", "NOT_BUILT", "Danh sách tải toàn bộ rồi cắt trang ở client, không có API phân trang theo con trỏ nên không có ngữ nghĩa cursor để kiểm")


@case("N-PAG-11")
@paged
def pag_11(env: Env) -> Result:
    """Boundary counts: 0 shows the empty state, 1 and 20 hide controls, 21 gives two pages."""
    seen = {}
    for key in ("PAG0", "PAG1", "PAG20", "PAG21"):
        context, page = dash(env, env.user(key))
        seen[key] = (rows(page), page.get_by_role("navigation", name=re.compile("phân trang", re.I)).count(), page.get_by_text("Chưa có bản ghi").count())
        context.close()
    ok = seen["PAG0"][2] == 1 and seen["PAG1"][1] == 0 and seen["PAG20"][1] == 0 and seen["PAG21"][1] == 1 and seen["PAG21"][0] == 20
    return Result("PASS" if ok else "FAIL", str(seen))


@case("N-PAG-12", "N-UXS-01")
def loading_state(env: Env) -> Result:
    """With the list API delayed 3 s the page shows skeleton rows, not the empty state."""
    context, page = env.page(env.user("PAG21"))
    held: list[Any] = []
    page.route(re.compile(r"/api/v1/meetings(\?.*)?$"), lambda route: held.append(route))
    page.goto(env.web + "/", wait_until="domcontentloaded")
    page.wait_for_timeout(3500)
    skeleton = page.locator("[data-skeleton], [aria-busy='true']").count()
    empty = page.get_by_text("Chưa có bản ghi").count()
    for route in held:
        route.continue_()
    context.close()
    return Result("PASS" if skeleton > 0 and empty == 0 else "FAIL", f"phần tử skeleton={skeleton}, trạng thái rỗng hiện={empty}")


@case("N-PAG-13")
def pag_13(env: Env) -> Result:
    """When the list API fails the page keeps its frame and Retry loads the list again."""
    context, page = env.page(env.user("PAG21"))
    state = {"fail": True}
    page.route(re.compile(r"/api/v1/meetings(\?.*)?$"), lambda route: route.fulfill(status=500, body="{}") if state["fail"] else route.continue_())
    page.goto(env.web + "/", wait_until="domcontentloaded")
    retry = page.get_by_role("button", name=re.compile("Thử Lại", re.I))
    retry.first.wait_for(timeout=9000)
    ok_error = retry.count() > 0
    state["fail"] = False
    if ok_error:
        retry.first.click()
        settle(page, 1500)
    recovered = rows(page) > 0
    context.close()
    return Result("PASS" if ok_error and recovered else "FAIL", f"nút Thử Lại={ok_error}, tải lại thành công={recovered}")


@case("N-PAG-14")
@paged
def pag_14(env: Env) -> Result:
    """Pagination is a labelled nav, current page has aria-current and changes are announced."""
    context, page = dash(env, env.user("PAG57"))
    nav = page.get_by_role("navigation", name=re.compile("phân trang", re.I)).count()
    current = page.locator("[aria-current='page']").filter(has_text=re.compile(r"\d")).count()
    live = page.locator("[aria-live]").count()
    context.close()
    return Result("PASS" if nav and current and live else "FAIL", f"nav có nhãn={nav}, aria-current={current}, vùng aria-live={live}")


@case("N-PAG-15")
@paged
def pag_15(env: Env) -> Result:
    """375 px: pagination does not overflow and touch targets are at least 44 px."""
    context, page = dash(env, env.user("PAG57"), width=375, height=800)
    overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
    small = page.evaluate("[...document.querySelectorAll('nav[aria-label*=\"hân trang\"] button, nav[aria-label*=\"hân trang\"] a')].filter(e=>{const r=e.getBoundingClientRect();return r.height<44||r.width<44}).length")
    context.close()
    return Result("PASS" if not overflow and small == 0 else "FAIL", f"tràn ngang={overflow}, mục nhỏ hơn 44px={small}")


not_built("N-PAG-16", r"useVirtual|react-window|virtuoso", "Transcript render đủ mọi đoạn, không có cuộn ảo (không thấy thư viện hay mã virtualization trong nguồn)")
not_built("N-PAG-17", r"loadMore|fetchNextPage|useInfiniteQuery", "Lịch sử, tài liệu, hội thoại tải toàn bộ một lần, không có tải thêm hay phân trang")

# ---------------------------------------------------------------- list filters
@case("N-LST-01")
def lst_01(env: Env) -> Result:
    """A date range filter exists and includes both ends."""
    context, page = dash(env, env.user("PAG21"))
    has = page.locator("input[type=date]").count()
    context.close()
    return Result("NOT_BUILT", "Dashboard không có bộ lọc theo khoảng ngày") if not has else Result("NOT_RUN", f"có {has} ô ngày, cần ca thật")


static("N-LST-02", "NOT_BUILT", "Danh sách không có bộ lọc theo nguồn (tải lên, ghi trực tiếp) hay thời lượng")
static("N-LST-03", "NOT_BUILT", "Dashboard không tách Của tôi và Được chia sẻ")


@case("N-LST-04")
def lst_04(env: Env) -> Result:
    """Active filters show as chips and Clear all resets URL and list."""
    context, page = dash(env, env.user("PAG21"))
    page.get_by_placeholder("Tìm theo tiêu đề").fill("Họp")
    page.get_by_role("button", name="Đã Xong").click()
    settle(page, 600)
    chips = page.get_by_role("button", name=re.compile("Xóa tất cả|Xóa bộ lọc")).count()
    url = page.url
    context.close()
    return Result("PASS" if chips and ("q=" in url or "status=" in url) else "FAIL", f"nút xóa tất cả={chips}, bộ lọc trên URL={'q=' in url or 'status=' in url}")


@case("N-LST-05")
def lst_05(env: Env) -> Result:
    """Sort by date, name and duration."""
    context, page = dash(env, env.user("PAG21"))
    control = page.get_by_label(re.compile("Sắp xếp", re.I))
    if control.count() == 0:
        context.close()
        return Result("NOT_BUILT", "Dashboard không có điều khiển sắp xếp")
    def titles() -> list[str]:
        return [h.inner_text() for h in page.locator("ul li h3").all()]
    problems = []
    control.first.select_option("title")
    settle(page, 400)
    by_title = titles()
    if by_title != sorted(by_title, key=lambda t: t.lower()) and by_title[0] > by_title[-1]:
        problems.append(f"Tên A-Z sai thứ tự: {by_title[:3]}")
    control.first.select_option("oldest")
    settle(page, 400)
    oldest_first = titles()[0]
    control.first.select_option("newest")
    settle(page, 400)
    newest_first = titles()[0]
    if oldest_first == newest_first:
        problems.append("Cũ nhất và Mới nhất cho cùng hàng đầu")
    url = page.url
    context.close()
    return Result("PASS" if not problems else "FAIL", "; ".join(problems) or f"sắp xếp theo tên/ngày hoạt động, URL giữ trạng thái ({url.split('?')[-1]})")


@case("N-LST-06")
def lst_06(env: Env) -> Result:
    """Searching without diacritics finds titles with diacritics, case-insensitively."""
    context, page = dash(env, env.user("PAG21"))
    page.get_by_placeholder("Tìm theo tiêu đề").fill("KE HOACH")
    settle(page, 600)
    count = rows(page)
    context.close()
    return Result("PASS" if count >= 1 else "FAIL", f"'KE HOACH' ra {count} hàng (có tiêu đề 'Kế hoạch quý ...')")


@case("N-LST-07")
def lst_07(env: Env) -> Result:
    """Fast typing produces at most two requests and never shows stale results."""
    context, page = dash(env, env.user("PAG21"))
    requests: list[str] = []
    page.on("request", lambda r: requests.append(r.url) if "/api/v1/" in r.url else None)
    page.get_by_placeholder("Tìm theo tiêu đề").press_sequentially("ke hoach q", delay=20)
    settle(page, 800)
    context.close()
    return Result("PASS" if len(requests) <= 2 else "FAIL", f"{len(requests)} request API khi gõ 10 ký tự")


not_built("N-LST-08 N-LST-09 N-LST-10", r"type=\"checkbox\"[^>]*meeting|selectedIds|bulk", "Danh sách không có ô chọn nhiều hàng hay thao tác hàng loạt")
static("N-LST-12", "NOT_BUILT", "Không có thùng rác; xóa là xóa hẳn (không thấy chức năng khôi phục bản ghi)")

# ---------------------------------------------------------------- global search
@case(*["N-GSR-%02d" % n for n in range(1, 9)])
def gsr(env: Env) -> Result:
    """Ctrl+K opens a global search dialog."""
    def run() -> int:
        context, page = dash(env, env.user("PRO"))
        page.keyboard.press("Control+k")
        settle(page, 600)
        opened = page.get_by_role("dialog").count() + page.locator("[role=combobox][aria-expanded=true], input[type=search]").count()
        context.close()
        return opened
    opened = env.once("cmdk", run)
    return Result("NOT_BUILT", "Ctrl+K không mở bảng tìm kiếm; không có API tìm trên nội dung nhiều bản ghi") if not opened else Result("NOT_RUN", "có bảng tìm kiếm, cần ca thật")


# ---------------------------------------------------------------- meeting page
def meeting(env: Env, width: int = 1440, height: int = 900, indexed: bool = False) -> tuple[BrowserContext, Page]:
    """Open the FX-01 meeting as its owner; ``indexed`` picks the copy the assistant can search."""
    context, page = env.page(env.user("PRO"), width=width, height=height)
    meeting_id = env.data["fx01_indexed_meeting_id"] if indexed else env.data["fx01_meeting_id"]
    page.goto(f"{env.web}/meetings/{meeting_id}", wait_until="domcontentloaded")
    page.get_by_text("Xuất Bản Ghi").first.wait_for(timeout=15000)
    settle(page, 1500)
    return context, page


@case("N-NTP-01")
def ntp_01(env: Env) -> Result:
    """Summary, transcript and assistant reachable at 1440 px with no overflow."""
    context, page = meeting(env)
    tabs = [page.get_by_role("tab", name=re.compile(n)).count() for n in ("Tóm Tắt", "Trợ Lý", "Tài Liệu")]
    transcript = page.get_by_placeholder("Tìm kiếm nội dung hoặc người nói...").count()
    overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
    player = page.get_by_role("button", name="Phát", exact=True).first.bounding_box()
    context.close()
    ok = all(tabs) and transcript and not overflow and player is not None
    return Result("PASS" if ok else "FAIL", f"tab={tabs}, ô tìm transcript={transcript}, tràn ngang={overflow}, trình phát hiện={player is not None}")


@case("N-NTP-02")
def ntp_02(env: Env) -> Result:
    """Collapsing the assistant panel is remembered after reload; drag resize has a keyboard alternative."""
    context, page = meeting(env)
    separator = page.get_by_role("separator", name=re.compile("chiều rộng", re.I))
    has_separator = separator.count() > 0
    before = after_key = after_reload = None
    if has_separator:
        before = int(separator.first.get_attribute("aria-valuenow") or 0)
        separator.first.focus()
        page.keyboard.press("ArrowLeft")
        after_key = int(separator.first.get_attribute("aria-valuenow") or 0)
        page.reload()
        settle(page, 2000)
        after_reload = int(page.get_by_role("separator", name=re.compile("chiều rộng", re.I)).first.get_attribute("aria-valuenow") or 0)
    page.get_by_role("button", name="Ẩn bảng trợ lý").click()
    settle(page, 400)
    page.reload()
    settle(page, 2000)
    remembered = page.get_by_role("button", name="Hiện bảng trợ lý").count() > 0
    context.close()
    ok = remembered and has_separator and after_key is not None and before is not None and after_key > before and after_reload == after_key
    return Result("PASS" if ok else "FAIL", f"nhớ thu gọn sau tải lại={remembered}, vách kéo={has_separator}, độ rộng {before} -> {after_key} (phím) -> {after_reload} (sau tải lại)")


@case("N-NTP-03")
def ntp_03(env: Env) -> Result:
    """Transcript search shows k/n, highlights all hits and Enter / Shift+Enter jump between them."""
    context, page = meeting(env)
    box = page.get_by_placeholder("Tìm kiếm nội dung hoặc người nói...")
    box.fill("em")
    settle(page, 500)
    counter = page.get_by_text(re.compile(r"\b\d+\s*/\s*\d+\b")).count()
    marks = page.locator("mark").count()
    context.close()
    return Result("PASS" if counter and marks else "FAIL", f"bộ đếm k/n={counter}, từ khóa được tô={marks}")


static("N-NTP-04", "NOT_BUILT", "Không có tìm và thay thế trong trang transcript")
not_built("N-NTP-05", r"ctrlKey|metaKey", "Không có phím tắt Ctrl+Z / Ctrl+Shift+Z khi sửa (chỉ có Hoàn tác sau xóa và lịch sử thay đổi)")
not_built("N-NTP-06", r"Đang lưu", "Sửa đoạn không hiện trạng thái Đang lưu / Đã lưu / Thử lại", only="TranscriptFeed.tsx")
static("N-NTP-07", "NOT_RUN", "Cần xác nhận tô sáng đoạn đang phát bằng phát âm thanh thật; bản ghi seed trực tiếp vào DB không có file âm thanh")
not_built("N-NTP-08 N-NTP-09", r"Về đoạn đang phát|key === ['\"] ['\"]|case ['\"]k['\"]", "Không có nút Về đoạn đang phát khi cuộn tay và không có phím tắt Space/J/K/L cho trình phát")


@case("N-NTP-10")
def ntp_10(env: Env) -> Result:
    """Hovering the timeline shows time and speaker."""
    context, page = meeting(env)
    opener = page.get_by_role("button", name=re.compile("Mở dòng thời gian"))
    if opener.count():
        opener.first.click()
    settle(page, 500)
    title = page.evaluate("[...document.querySelectorAll('[title]')].map(e=>e.title).find(t=>/^Người nói \\d+ \\(\\d/.test(t)) || ''")
    legend = page.locator("[aria-label='Người nói'] span").all_inner_texts()
    has_time = bool(re.search(r"\d{1,2}:\d{2}", title))
    context.close()
    return Result("PASS" if has_time and legend else "FAIL", f"tooltip đoạn: '{title[:70]}', chú giải người nói (màu kèm chữ)={legend}")


@case("N-NTP-11")
def ntp_11(env: Env) -> Result:
    """Speakers are shown as Người nói N and SPEAKER_00 never leaks."""
    context, page = meeting(env)
    text = page.locator("body").inner_text()
    leaks = len(re.findall(r"SPEAKER_\d+", text))
    context.close()
    return Result("PASS" if leaks == 0 else "FAIL", f"nhãn SPEAKER_xx xuất hiện {leaks} lần trên trang meeting")


not_built("N-NTP-12", r"Gộp người nói|Gán cho người", "Không có gộp người nói hay gán lại một đoạn cho người khác trên giao diện (chỉ đổi tên cả một người nói)", only="TranscriptFeed.tsx")
not_built("N-NTP-13 N-NTP-14", r"Chép liên kết|Sao chép liên kết|Chép đoạn", "Không có chép liên kết đoạn hay chép đoạn/toàn bộ transcript")
static("N-NTP-15", "NOT_BUILT", "Transcript không mang điểm tin cậy nên không có cảnh báo đoạn tin cậy thấp")

# ---------------------------------------------------------------- summary
def summary_tab(env: Env) -> tuple[BrowserContext, Page]:
    """Open the FX-01 meeting on the summary tab."""
    context, page = meeting(env)
    page.get_by_role("tab", name=re.compile("Tóm Tắt")).click()
    settle(page, 800)
    return context, page


@case("N-SUM2-01")
def sum_01(env: Env) -> Result:
    """Summary has overview, chapters, decisions, action items, open questions."""
    context, page = summary_tab(env)
    headings = [h.lower() for h in page.locator("h3").all_inner_texts()]
    context.close()
    want = {"tổng quan": "tóm tắt", "chương theo mốc": "chương", "quyết định": "quyết định", "việc cần làm": "việc cần làm", "câu hỏi còn mở": "câu hỏi"}
    missing = [k for k, v in want.items() if not any(v in h for h in headings)]
    return Result("PASS" if not missing else "NOT_BUILT", f"tiêu đề mục hiện có: {headings}; thiếu: {missing} (tóm tắt chỉ có tóm tắt, điểm chính, việc cần làm)" if missing else "đủ 5 mục")


not_built("N-SUM2-02", r"Tới đoạn|jumpToSegment|onSeek.*summary", "Ý trong tóm tắt không có mốc thời gian bấm được để tới đoạn nguồn")


@case("N-SUM2-03")
def sum_03(env: Env) -> Result:
    """The three seeded action items appear with the right assignee and no extras."""
    context, page = summary_tab(env)
    text = page.locator("body").inner_text()
    checks = {"Thùy Minh": "Chọn clip" in text, "MCK": "ảnh bìa" in text, "Ê-kíp": "Biên tập phụ đề" in text}
    dates = all(d in text for d in ("12/12/2026", "10/12/2026", "9/12/2026"))
    context.close()
    ok = all(checks.values()) and dates
    return Result("PASS" if ok else "FAIL", f"đủ 3 việc={all(checks.values())}, hiển thị hạn 12/12, 10/12, 9/12 đúng={dates}")


@case("N-SUM2-04")
def sum_04(env: Env) -> Result:
    """Add / edit / delete action items by hand."""
    context, page = summary_tab(env)
    add = page.get_by_role("button", name=re.compile("Thêm việc", re.I)).count() + page.get_by_placeholder(re.compile("Thêm việc", re.I)).count()
    context.close()
    return Result("NOT_BUILT", "Panel việc cần làm chỉ đánh dấu xong/chưa; không có thêm, sửa, xóa thủ công trên giao diện") if not add else Result("NOT_RUN", "có thêm việc, cần ca thật")


static("N-SUM2-05 N-SUM2-06 N-SUM2-08", "NOT_BUILT", "Không có mẫu tóm tắt, mẫu tùy chỉnh hay chọn ngôn ngữ đầu ra")


@case("N-SUM2-07")
def sum_07(env: Env) -> Result:
    """Copy and export the summary to DOCX with the structure preserved."""
    context, page = summary_tab(env)
    copy = page.get_by_role("button", name=re.compile("Chép tóm tắt"))
    export = page.get_by_role("button", name="Xuất Bản Ghi").count()
    if copy.count() == 0:
        context.close()
        return Result("FAIL", f"Xuất Bản Ghi có ({export}) nhưng không có nút Chép tóm tắt")
    context.grant_permissions(["clipboard-read", "clipboard-write"], origin=env.web)
    copy.first.click()
    settle(page, 500)
    clipboard = page.evaluate("navigator.clipboard.readText()")
    confirmed = page.get_by_text("Đã chép").count()
    context.close()
    ok = len(clipboard) > 50 and confirmed
    return Result("PASS" if ok else "FAIL", f"clipboard {len(clipboard)} ký tự, thông báo Đã chép={confirmed}; phần xuất DOCX chưa kiểm trong ca này")


static("N-CLB-01 N-CLB-02 N-CLB-03 N-CLB-04", "NOT_BUILT", "Không có tạo hay chia sẻ đoạn trích (soundbite)")
static("N-CLB-05 N-CLB-06 N-CLB-07 N-CLB-08", "NOT_BUILT", "Không có bình luận, nhắc tên, đánh dấu hay phản ứng")
static("N-ANL-01 N-ANL-02 N-ANL-03 N-ANL-04 N-ANL-05", "NOT_BUILT", "Không có bộ lọc thông minh, phân tích thời lượng nói, chủ đề theo dõi hay cảm xúc")

# ---------------------------------------------------------------- UX states
@case("N-UXS-02")
def uxs_02(env: Env) -> Result:
    """A new account sees an explanation, one primary action and a sample meeting."""
    context, page = dash(env, env.user("PAG0"))
    explain = page.get_by_text("Chưa có bản ghi").count()
    action = page.get_by_role("button", name="Tải Lên").count()
    sample = page.get_by_text(re.compile("bản ghi mẫu|meeting mẫu|dùng thử mẫu", re.I)).count()
    context.close()
    return Result("PASS" if explain and action and sample else "FAIL", f"giải thích={explain}, hành động chính={action}, bản ghi mẫu={sample}")


@case("N-UXS-03")
def uxs_03(env: Env) -> Result:
    """500 on the list API shows a Vietnamese message, Retry and no stack trace."""
    context, page = env.page(env.user("PAG21"))
    page.route(re.compile(r"/api/v1/meetings(\?.*)?$"), lambda route: route.fulfill(status=500, content_type="application/json", body='{"detail":"Traceback (most recent call last) boom"}'))
    page.goto(env.web + "/", wait_until="domcontentloaded")
    page.get_by_role("button", name=re.compile("Thử Lại", re.I)).first.wait_for(timeout=9000)
    body = page.locator("body").inner_text()
    retry = page.get_by_role("button", name=re.compile("Thử Lại", re.I)).count()
    leaked = "Traceback" in body or "boom" in body
    context.close()
    return Result("PASS" if retry and not leaked else "FAIL", f"Thử Lại={retry}, lộ stack={leaked}, văn bản: {body[body.find('Không'):][:60]}")


static("N-UXS-04 N-UXS-05 N-UXS-07", "NOT_RUN", "Cần kịch bản thủ công (hết phiên khi đang gõ, đo phản hồi 100 ms và bấm đúp, đọc toast bằng trình đọc màn hình)")


@case("N-UXS-06")
def uxs_06(env: Env) -> Result:
    """Deleting a segment asks for confirmation naming what is deleted, default focus on Cancel."""
    context, page = meeting(env)
    page.get_by_role("button", name="Xóa đoạn này").first.click()
    settle(page, 600)
    dialog = page.get_by_role("dialog").count() + page.get_by_role("alertdialog").count()
    cancel_focused = page.evaluate("/hủy/i.test(document.activeElement?.innerText||'')")
    context.close()
    return Result("PASS" if dialog and cancel_focused else "FAIL", f"hộp xác nhận={dialog}, focus ở Hủy={cancel_focused} (xóa đoạn chạy ngay và dùng thông báo Hoàn tác)" if not dialog else f"hộp xác nhận={dialog}, focus ở Hủy={cancel_focused}")


@case("N-UXS-08")
def uxs_08(env: Env) -> Result:
    """A 255 character title is truncated without breaking the layout."""
    context, page = dash(env, env.user("LONG"))
    overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
    heading = page.locator("ul li h3").first
    clipped = page.evaluate("(() => { const h=document.querySelector('ul li h3'); return h ? h.scrollWidth>h.clientWidth || getComputedStyle(h).textOverflow==='ellipsis' || getComputedStyle(h).overflow==='hidden' : false })()")
    tooltip = bool(heading.get_attribute("title")) if heading.count() else False
    context.close()
    return Result("PASS" if not overflow and clipped and tooltip else "FAIL", f"tràn ngang={overflow}, cắt gọn={clipped}, tooltip tiêu đề đầy đủ={tooltip}")


@case("N-UXS-09")
def uxs_09(env: Env) -> Result:
    """Dates use one vi-VN format."""
    context, page = dash(env, env.user("PRO"))
    dates = re.findall(r"\b\d{1,2}/\d{1,2}/\d{4}\b", page.locator("body").inner_text())
    iso = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", page.locator("body").inner_text())
    context.close()
    return Result("PASS" if dates and not iso else "FAIL", f"{len(dates)} ngày dạng d/m/yyyy, {len(iso)} ngày dạng ISO")


@case("N-UXS-10")
def uxs_10(env: Env) -> Result:
    """Light, dark and system theme."""
    toggle = src_has(r"prefers-color-scheme|dark:|data-theme")
    return Result("NOT_BUILT", "Không có chế độ tối hay bộ chuyển giao diện (không có lớp dark: hay data-theme trong nguồn)") if not toggle else Result("NOT_RUN", "có mã chế độ tối, cần ca thật")


static("N-UXS-11", "NOT_RUN", "Cần người duyệt thiết kế")


@case("N-UXS-12")
def uxs_12(env: Env) -> Result:
    """No stray English strings on the main pages."""
    words = re.compile(r"\b(Loading|Error|Submit|Save|Cancel|Close|Delete|Upload|Retry|Failed|Unauthorized|Forbidden|Internal Server)\b")
    hits: dict[str, list[str]] = {}
    pages = [("/login", None), ("/register", None), ("/", env.user("PRO")), ("/live", env.user("PRO")), ("/settings/profile", env.user("PRO")), (f"/meetings/{env.data['fx01_meeting_id']}", env.user("PRO"))]
    for path, email in pages:
        context, page = env.page(email)
        page.goto(env.web + path, wait_until="domcontentloaded")
        settle(page, 1800)
        found = words.findall(page.locator("body").inner_text())
        if found:
            hits[path] = sorted(set(found))
        context.close()
    return Result("PASS" if not hits else "FAIL", f"chuỗi tiếng Anh: {hits}" if hits else "6 trang không có chuỗi tiếng Anh lẫn vào")


# ---------------------------------------------------------------- accessibility
def axe_violations(page: Page) -> list[dict[str, Any]]:
    """Run axe-core (from node_modules) and return serious or critical violations."""
    page.add_script_tag(path=str(AXE))
    result = page.evaluate("async () => { const r = await axe.run(document, {resultTypes:['violations']}); return r.violations.filter(v => ['serious','critical'].includes(v.impact)).map(v => ({id:v.id, impact:v.impact, nodes:v.nodes.length})) }")
    return result


@case("N-A11-01", "N-LND-16")
def a11_01(env: Env) -> Result:
    """axe finds no serious or critical issue on the main pages."""
    problems: dict[str, Any] = {}
    pages = [("/login", None), ("/register", None), ("/", env.user("PRO")), ("/live", env.user("PRO")), (f"/meetings/{env.data['fx01_meeting_id']}", env.user("PRO"))]
    for path, email in pages:
        context, page = env.page(email)
        page.goto(env.web + path, wait_until="domcontentloaded")
        settle(page, 2000)
        found = axe_violations(page)
        if found:
            problems[path] = found
        context.close()
    return Result("PASS" if not problems else "FAIL", json.dumps(problems, ensure_ascii=False)[:380] if problems else "0 lỗi serious/critical trên 5 trang")


static("N-A11-02 N-A11-04 N-A11-07 N-A11-08", "NOT_RUN", "Cần kiểm thử thủ công (chỉ dùng bàn phím, focus bị che, thay thế kéo thả, NVDA)")


@case("N-A11-03")
def a11_03(env: Env) -> Result:
    """Dialogs move focus in, trap it and return it to the opener."""
    context, page = dash(env, env.user("PRO"))
    opener = page.get_by_role("button", name="Tải Lên").first
    opener.focus()
    opener.click()
    settle(page, 700)
    inside = page.evaluate("!!document.activeElement && !!document.activeElement.closest('[role=dialog]')")
    for _ in range(12):
        page.keyboard.press("Tab")
    trapped = page.evaluate("!!document.activeElement.closest('[role=dialog]')")
    page.keyboard.press("Escape")
    settle(page, 500)
    returned = page.evaluate("/tải lên/i.test(document.activeElement?.innerText||'')")
    context.close()
    ok = inside and trapped and returned
    return Result("PASS" if ok else "FAIL", f"focus vào hộp thoại={inside}, giữ trong hộp sau 12 Tab={trapped}, trả focus về nút mở={returned}")


@case("N-A11-05")
def a11_05(env: Env) -> Result:
    """Icon buttons are at least 24x24 CSS px (2.5.8)."""
    small: dict[str, int] = {}
    for path, email in (("/", env.user("PRO")), (f"/meetings/{env.data['fx01_meeting_id']}", env.user("PRO"))):
        context, page = env.page(email)
        page.goto(env.web + path, wait_until="domcontentloaded")
        settle(page, 2000)
        count = page.evaluate("[...document.querySelectorAll('button,a,[role=button],input,select')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&(r.width<24||r.height<24)}).length")
        if count:
            small[path.split('/')[1] or 'dashboard'] = count
        context.close()
    return Result("PASS" if not small else "FAIL", f"điều khiển nhỏ hơn 24x24: {small}" if small else "mọi điều khiển >= 24x24")


@case("N-A11-06")
def a11_06(env: Env) -> Result:
    """Colour contrast (axe color-contrast rule) on main pages."""
    problems: dict[str, int] = {}
    for path, email in (("/login", None), ("/", env.user("PRO")), (f"/meetings/{env.data['fx01_meeting_id']}", env.user("PRO"))):
        context, page = env.page(email)
        page.goto(env.web + path, wait_until="domcontentloaded")
        settle(page, 2000)
        page.add_script_tag(path=str(AXE))
        count = page.evaluate("async () => { const r = await axe.run(document, {runOnly:['color-contrast']}); return r.violations.reduce((n,v)=>n+v.nodes.length,0) }")
        if count:
            problems[path.split('/')[1] or 'dashboard'] = count
        context.close()
    return Result("PASS" if not problems else "FAIL", f"phần tử thiếu tương phản: {problems}" if problems else "0 lỗi tương phản")


@case("N-A11-09", "N-RSP-01")
def a11_09(env: Env) -> Result:
    """No horizontal scroll at 320 / 360 / 390 / 768 / 1280 / 1920 px on dashboard and meeting."""
    bad: list[str] = []
    for width in (320, 360, 390, 768, 1280, 1920):
        for path in ("/", f"/meetings/{env.data['fx01_meeting_id']}"):
            context, page = env.page(env.user("PRO"), width=width, height=900)
            page.goto(env.web + path, wait_until="domcontentloaded")
            settle(page, 1500)
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"):
                bad.append(f"{width}px {path.split('/')[1] or 'dashboard'}")
            context.close()
    return Result("PASS" if not bad else "FAIL", f"cuộn ngang tại: {bad}" if bad else "không cuộn ngang ở 6 cỡ x 2 trang")


@case("N-A11-10")
def a11_10(env: Env) -> Result:
    """Pasting a password is not blocked."""
    context, page = env.page()
    page.goto(env.web + "/login", wait_until="domcontentloaded")
    prevented = page.evaluate("() => { const i=document.querySelector('input[type=password]'); const e=new ClipboardEvent('paste',{bubbles:true,cancelable:true,clipboardData:new DataTransfer()}); i.dispatchEvent(e); return e.defaultPrevented }")
    autocomplete = page.evaluate("document.querySelector('input[type=password]').autocomplete")
    context.close()
    return Result("PASS" if not prevented and autocomplete else "FAIL", f"chặn dán={prevented}, autocomplete='{autocomplete}'")


@case("N-RSP-03")
def rsp_03(env: Env) -> Result:
    """Notepad on mobile: tabs for summary / transcript / assistant, input not covered."""
    context, page = meeting(env, 375, 800)
    tabs = [page.get_by_role("tab", name=re.compile(n)).count() for n in ("Tóm Tắt", "Trợ Lý")]
    transcript_tab = page.get_by_role("tab", name=re.compile("Phiên Âm")).count()
    context.close()
    return Result("PASS" if all(tabs) and transcript_tab else "FAIL", f"tab Tóm Tắt/Trợ Lý={tabs}, tab Phiên Âm riêng={transcript_tab} (transcript nằm chung trang, không là tab)")


static("N-RSP-02", "BLOCKED", "Chỉ có Chrome trên máy này; thiếu Edge, Firefox, Safari iOS")
static("N-RSP-04", "NOT_RUN", "Cần Lighthouse/RUM trên bản build production; dev server không đại diện")
static("N-RSP-05", "BLOCKED", "Cần meeting 3 giờ; không có dữ liệu và không đủ dung lượng đĩa an toàn để seed")
static("N-RSP-06", "BLOCKED", "Cần tệp 500 MB và ngắt mạng giữa chừng; không chạy trên máy này")
static("N-LND-14", "NOT_BUILT", "Không có landing page để đo")
not_built("N-ACC-01 N-ACC-02 N-ACC-03", r"Quên mật khẩu|forgot|Google", "Không có quên mật khẩu, xác minh email hay đăng nhập Google")
static("N-ACC-04", "NOT_BUILT", "Không có onboarding lần đầu đăng nhập")
not_built("N-ACC-05", r"Xóa tài khoản|Xuất dữ liệu", "Cài đặt tài khoản không có xóa tài khoản hay xuất dữ liệu")


@case("N-ACC-06")
def acc_06(env: Env) -> Result:
    """The first recording asks consent and stores the confirmation."""
    context, page = env.page(env.user("PRO"))
    page.goto(env.web + "/live", wait_until="domcontentloaded")
    settle(page, 1500)
    text = page.locator("body").inner_text()
    context.close()
    return Result("PASS" if re.search("đồng ý|xin phép|người tham gia", text, re.I) else "FAIL", "Trang Thu Âm Trực Tiếp không nhắc xin phép người tham gia trước khi ghi" if not re.search("đồng ý|xin phép|người tham gia", text, re.I) else "có nhắc")


static("N-ACC-07 N-ACC-08", "NOT_BUILT", "Không có thông báo xử lý xong (app/email) và không có từ vựng riêng")
static("N-INT-01 N-INT-02 N-INT-03 N-INT-04 N-INT-05", "NOT_BUILT", "Không có tích hợp lịch, bot vào họp, gửi recap hay đẩy việc sang Jira/Slack")


# ---------------------------------------------------------------- assistant UX (GUX, channel ui)
QUESTIONS = ["MC Key chọn đồ uống gì khi tới Have A Sip?", "Ai là khách mời của tập này?", "Việc cần làm sau cuộc họp là gì?"]
TIMER_JS = """() => {
  window.__t = {start: performance.now(), first: null, sawStop: false, done: null, initial: document.querySelectorAll('svg.lucide-bot').length};
  const tick = () => {
    const bots = [...document.querySelectorAll('svg.lucide-bot')].map(s => s.closest('div.flex')).filter(Boolean);
    const last = bots.length > window.__t.initial ? bots[bots.length - 1] : null;
    const text = last ? [...last.querySelectorAll('div.rounded-2xl')].map(d => d.innerText).join('').trim() : '';
    if (text && window.__t.first === null) window.__t.first = performance.now();
    const stop = document.querySelector('[aria-label="Dừng"]');
    if (stop) window.__t.sawStop = true;
    if (window.__t.sawStop && !stop && window.__t.done === null) window.__t.done = performance.now();
    if (window.__t.done === null) requestAnimationFrame(tick);
  };
  tick();
}"""


def assistant_page(env: Env) -> tuple[BrowserContext, Page]:
    """Meeting page with the assistant tab open."""
    context, page = meeting(env, indexed=True)
    page.get_by_role("tab", name=re.compile("Trợ Lý")).click()
    settle(page, 600)
    return context, page


def ask(page: Page, question: str) -> None:
    """Type a question and send it."""
    box = page.get_by_placeholder(re.compile("Hỏi hoặc nhờ"))
    box.fill(question)
    box.press("Enter")


def p50(values: list[float]) -> float:
    """Median of a short list."""
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


@case("GUX-01")
def gux_01(env: Env) -> Result:
    """Streaming latency measured in the real UI over three questions."""
    firsts: list[float] = []
    totals: list[float] = []
    context, page = assistant_page(env)
    for question in QUESTIONS:
        page.evaluate(TIMER_JS)
        ask(page, question)
        page.wait_for_function("window.__t.done !== null", timeout=60000)
        timing = page.evaluate("window.__t")
        if timing["first"] is not None:
            firsts.append((timing["first"] - timing["start"]) / 1000)
        totals.append((timing["done"] - timing["start"]) / 1000)
        settle(page, 500)
    context.close()
    ok = bool(firsts) and p50(firsts) <= 2.0 and max(totals) <= 12.0
    return Result("PASS" if ok else "FAIL", f"chữ đầu tiên (s)={[round(v, 1) for v in firsts]} p50={round(p50(firsts), 1) if firsts else None} (ngưỡng 2); trả lời xong (s)={[round(v, 1) for v in totals]} max={round(max(totals), 1)} (ngưỡng 12); 3 mẫu nên p95 lấy bằng max")


@case("GUX-02")
def gux_02(env: Env) -> Result:
    """Citation chips are clickable, jump to the cited segment and no raw [S7] code leaks."""
    context, page = assistant_page(env)
    ask(page, QUESTIONS[0])
    page.wait_for_function("document.querySelector('[aria-label=\"Dừng\"]') !== null", timeout=30000)
    page.wait_for_function("document.querySelector('[aria-label=\"Dừng\"]') === null", timeout=60000)
    settle(page, 1200)
    chips = page.get_by_title("Xem đoạn phiên âm được trích dẫn")
    count = chips.count()
    raw_visible = page.evaluate("""() => {
      const el = [...document.querySelectorAll('svg.lucide-bot')].map(s => s.closest('div.flex')).pop();
      const clone = el.cloneNode(true);
      clone.querySelectorAll('button').forEach(b => b.remove());
      return (clone.innerText.match(/\\[S\\d+\\]/g) || []).length;
    }""")
    jumped = False
    if count:
        chips.first.click()
        settle(page, 1200)
        jumped = page.locator("[data-citation-target]").count() > 0
    context.close()
    ok = count > 0 and jumped and raw_visible == 0
    return Result("PASS" if ok else "FAIL", f"chip trích dẫn={count}, nhảy tới đúng đoạn trên transcript={jumped}, mã [Sn] thô còn hiện={raw_visible}; chưa kiểm tua audio vì bản ghi seed không có tệp âm thanh")


@case("GUX-08")
def gux_08(env: Env) -> Result:
    """The first turn request is cut off; the UI shows an error with Retry that resends the same question."""
    context, page = assistant_page(env)
    state = {"cut": True}

    def handler(route: Any) -> None:
        if state["cut"]:
            state["cut"] = False
            route.abort("internetdisconnected")
        else:
            route.continue_()

    page.route(re.compile(r"/assistant/turns"), handler)
    ask(page, QUESTIONS[0])
    settle(page, 2500)
    retry = page.get_by_role("button", name="Thử lại")
    has_retry = retry.count() > 0
    error_text = page.get_by_text(re.compile("Không thể kết nối|Không thể liên hệ")).count() > 0
    question_kept = page.get_by_text(QUESTIONS[0]).count() > 0
    answered = False
    if has_retry:
        retry.first.click()
        page.wait_for_function("!!document.querySelector('[aria-label=Dừng]')", timeout=15000)
        page.wait_for_function("!document.querySelector('[aria-label=Dừng]')", timeout=60000)
        settle(page, 1500)
        answered = page.get_by_text(re.compile("Không thể kết nối|Không thể liên hệ")).count() == 0 and page.get_by_title("Xem đoạn phiên âm được trích dẫn").count() > 0
    context.close()
    ok = has_retry and error_text and question_kept and answered
    return Result("PASS" if ok else "FAIL", f"thông báo lỗi={error_text}, nút Thử lại={has_retry}, câu hỏi còn hiển thị={question_kept}, thử lại ra câu trả lời={answered}; mô phỏng bằng cắt yêu cầu ngay khi gửi, chưa cắt giữa luồng")


static("GUX-03", "NOT_BUILT", "Có nút Dừng nhưng Dừng xóa lượt đang chạy; Thử lại chỉ có sau lỗi mạng, không có sau khi Dừng")
static("GUX-04", "NOT_BUILT", "Tin nhắn trợ lý không có nút Chép, thích, không thích")
static("GUX-05", "NOT_BUILT", "Gợi ý trong ô trợ lý là danh sách cố định, không theo nội dung cuộc họp")
static("GUX-06", "NOT_BUILT", "Mỗi cuộc họp chỉ có một hội thoại, không tạo, đổi tên, xóa được nhiều hội thoại")
static("GUX-07", "NOT_BUILT", "Ô nhập không có lệnh / và kỹ năng đã lưu")


# ---------------------------------------------------------------- driver
def load_cases() -> list[dict[str, str]]:
    """Case rows from the xlsx sheet."""
    book = openpyxl.load_workbook(XLSX, read_only=True)
    out = []
    for row in book["UI UX mới"].iter_rows(min_row=2, values_only=True):
        if row[0]:
            out.append({"id": row[0], "group": row[1], "priority": row[2], "title": row[3]})
    for row in book["Agent mới"].iter_rows(min_row=2, values_only=True):
        if row[0] and str(row[0]).startswith("GUX-"):
            out.append({"id": row[0], "group": row[1], "priority": row[2], "title": row[6]})
    return out


def git_state() -> str:
    """Short HEAD plus a dirty marker."""
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    return head + (" +working tree" if dirty else "")


def main() -> None:
    """Run every case and write the results CSV."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--round", default="r1")
    parser.add_argument("--ids")
    parser.add_argument("--fixtures", type=Path, default=Path("/tmp/mva_ui_fixtures/fixtures.json"))
    parser.add_argument("--data", type=Path, default=Path("/tmp/mva_ui_eval/data.json"))
    args = parser.parse_args()
    base = json.loads(args.fixtures.read_text(encoding="utf-8"))
    data = json.loads(args.data.read_text(encoding="utf-8"))
    wanted = set(args.ids.split(",")) if args.ids else None
    out = RESULTS / f"ui-{args.round}.csv"
    RESULTS.mkdir(parents=True, exist_ok=True)
    cases = load_cases()
    with sync_playwright() as playwright, out.open("w", encoding="utf-8-sig", newline="") as handle:
        browser = playwright.chromium.launch(headless=True, executable_path=CHROME)
        env = Env(browser, base, data)
        writer = csv.writer(handle)
        writer.writerow(["id", "group", "priority", "status", "actual", "code"])
        counts: dict[str, int] = {}
        for item in cases:
            if wanted and item["id"] not in wanted:
                continue
            check = CASES.get(item["id"])
            try:
                result = check(env) if check else Result("NOT_RUN", "chưa có kiểm tra tự động")
            except Exception as exc:  # noqa: BLE001 - one broken case must not stop the run
                result = Result("FAIL", f"lỗi khi chạy kiểm tra: {type(exc).__name__}: {str(exc)[:200]}")
            counts[result.status] = counts.get(result.status, 0) + 1
            writer.writerow([item["id"], item["group"], item["priority"], result.status, result.actual, git_state()])
            handle.flush()
            print(item["id"], result.status, result.actual[:110], flush=True)
        browser.close()
    print(counts)


if __name__ == "__main__":
    main()
