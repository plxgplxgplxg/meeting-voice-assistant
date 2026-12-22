import time
from capture_common import *
with browser_context() as ctx:
    page = ctx.new_page()
    login(page)
    page.get_by_role("button", name="Tải Lên").first.click()
    page.wait_for_timeout(500)
    page.set_input_files("input[type=file]", "/tmp/mva_shots/demo.mp3")
    page.get_by_label("Tiêu Đề Bản Ghi").fill("Họp sprint 12 (bản ghi âm thử)")
    page.wait_for_timeout(400)
    shot(page, "m04-tai-len")
    page.get_by_role("button", name="Xử Lý", exact=True).click()
    page.wait_for_url("**/meetings/**", timeout=30000)
    print(page.url)
    for i in range(40):
        page.wait_for_timeout(4000)
        txt = page.inner_text("body")
        if i in (1, 5):
            shot(page, f"m05-tien-do-{i}")
        if "Đang Phiên Âm" in txt and not (OUT_DIR / "m05-phien-am.png").exists():
            shot(page, "m05-phien-am")
        if "Đã Xong" in txt or "Xử Lý Thất Bại" in txt:
            break
    page.wait_for_timeout(2000)
    shot(page, "m06-ket-qua-sau-xu-ly")
    print(page.url, "Xử Lý Thất Bại" in txt)
