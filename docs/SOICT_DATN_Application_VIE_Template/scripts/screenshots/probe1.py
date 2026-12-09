from capture_common import *
with browser_context() as ctx:
    page = ctx.new_page()
    page.goto(f"{WEB}/")
    page.wait_for_load_state("networkidle")
    shot(page, "m01-landing")
    page.goto(f"{WEB}/login"); page.wait_for_load_state("networkidle")
    shot(page, "m02-dang-nhap")
    login(page)
    page.wait_for_load_state("networkidle")
    shot(page, "m03-bang-dieu-khien")
    print(page.url)
