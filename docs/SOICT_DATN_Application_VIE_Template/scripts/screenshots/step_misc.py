import traceback
from capture_common import *
MID = "c0db05ce-b612-43d5-bd4d-6cb89c45cf58"

def attempt(name, fn):
    try:
        fn()
    except Exception as exc:
        print("FAILED", name, str(exc)[:200])

with browser_context(1440, 1000) as ctx:
    page = ctx.new_page(); login(page)

    def share():
        page.goto(f"{WEB}/meetings/{MID}"); page.wait_for_load_state("networkidle"); page.wait_for_timeout(1200)
        page.get_by_role("button", name="Chia Sẻ").click(); page.wait_for_timeout(800)
        page.get_by_role("button", name="Tạo Liên Kết").click(); page.wait_for_timeout(1500)
        shot(page, "m15-chia-se")
        page.keyboard.press("Escape"); page.wait_for_timeout(500)
    attempt("share", share)

    def export():
        page.get_by_role("button", name="Xuất Bản Ghi").click(); page.wait_for_timeout(800)
        shot(page, "m16-xuat-ban-ghi")
        page.keyboard.press("Escape")
    attempt("export", export)

    def pricing():
        page.get_by_text("Gói Chuyên Nghiệp").first.click(); page.wait_for_timeout(1500)
        shot(page, "m17-bang-gia")
        page.keyboard.press("Escape")
    attempt("pricing", pricing)

    def projects():
        page.goto(f"{WEB}/projects"); page.wait_for_load_state("networkidle"); page.wait_for_timeout(1000)
        shot(page, "m18-du-an")
    attempt("projects", projects)

    def trash():
        page.goto(f"{WEB}/trash"); page.wait_for_load_state("networkidle"); page.wait_for_timeout(1000)
        shot(page, "m19-thung-rac")
    attempt("trash", trash)

    def security():
        page.goto(f"{WEB}/settings/security"); page.wait_for_load_state("networkidle"); page.wait_for_timeout(1500)
        shot(page, "m20-bao-mat-tai-khoan")
    attempt("security", security)

    def live():
        page.goto(f"{WEB}/live"); page.wait_for_load_state("networkidle"); page.wait_for_timeout(1000)
        shot(page, "m21-ghi-am-truoc")
        page.get_by_role("button", name="Bắt Đầu Ghi Âm").click()
        page.wait_for_timeout(14000)
        shot(page, "m21-ghi-am-truc-tiep")
    attempt("live", live)
