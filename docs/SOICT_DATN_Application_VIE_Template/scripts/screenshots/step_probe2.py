from capture_common import *
MID = "c0db05ce-b612-43d5-bd4d-6cb89c45cf58"
with browser_context(1440, 1150) as ctx:
    page = ctx.new_page()
    login(page)
    page.goto(f"{WEB}/meetings/{MID}"); page.wait_for_load_state("networkidle"); page.wait_for_timeout(1500)
    shot(page, "m07-khong-gian-lam-viec")
    page.get_by_text("Trợ Lý", exact=True).first.click(); page.wait_for_timeout(1200)
    shot(page, "probe-assistant")
