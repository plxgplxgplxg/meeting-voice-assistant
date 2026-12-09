from capture_common import *
PID = open("/tmp/mva_shots/pid.txt").read().strip()
MID = "c0db05ce-b612-43d5-bd4d-6cb89c45cf58"
with browser_context(1440, 900) as ctx:
    page = ctx.new_page(); login(page)
    def go(path, name, wait=1500):
        page.goto(f"{WEB}{path}"); page.wait_for_load_state("networkidle"); page.wait_for_timeout(wait); shot(page, name)
    go("/meetings", "m03-bang-dieu-khien")
    go("/projects", "m18-du-an")
    go(f"/projects/{PID}", "m18b-khong-gian-du-an")
    go("/trash", "m19-thung-rac")
    go("/settings/security", "m20-bao-mat-tai-khoan")
    go("/pricing", "m22-bang-gia-cong-khai")
with browser_context(390, 844, mobile=True) as ctx:
    page = ctx.new_page(); login(page)
    page.goto(f"{WEB}/meetings/{MID}"); page.wait_for_load_state("networkidle"); page.wait_for_timeout(1500)
    shot(page, "m23-giao-dien-di-dong")
