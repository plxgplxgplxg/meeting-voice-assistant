from capture_common import *
with browser_context(1440, 1000) as ctx:
    page = ctx.new_page(); login(page)
    page.goto(f"{WEB}/live"); page.wait_for_load_state("networkidle"); page.wait_for_timeout(800)
    page.get_by_label("Tiêu Đề").fill("Họp sprint 12 (ghi âm trực tiếp)") if page.get_by_label("Tiêu Đề").count() else None
    shot(page, "m21-ghi-am-truoc")
    page.get_by_role("button", name="Bắt Đầu Ghi Âm").click()
    page.wait_for_timeout(22000)
    shot(page, "m21-ghi-am-truc-tiep")
