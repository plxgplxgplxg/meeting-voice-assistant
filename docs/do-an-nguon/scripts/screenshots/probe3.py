from capture_common import *
MID = open("/tmp/mva_shots/mid2.txt").read().strip()
with browser_context(1440, 1150) as ctx:
    page = ctx.new_page(); login(page)
    page.goto(f"{WEB}/meetings/{MID}"); page.wait_for_load_state("networkidle"); page.wait_for_timeout(1500)
    page.get_by_text("Trợ Lý", exact=True).first.click(); page.wait_for_timeout(1500)
    page.mouse.move(1600, 600)
    for _ in range(6): page.mouse.wheel(0, 2000)
    page.wait_for_timeout(500)
    shot(page, "probe3")
