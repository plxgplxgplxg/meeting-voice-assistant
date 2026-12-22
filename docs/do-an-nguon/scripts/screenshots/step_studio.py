from capture_common import *
MID = "c0db05ce-b612-43d5-bd4d-6cb89c45cf58"

def ask(page, text, wait_text=None, timeout=90000):
    box = page.get_by_placeholder("Hỏi hoặc nhờ chỉnh sửa")
    box.fill(text)
    page.get_by_role("button", name="Gửi").click()
    page.wait_for_timeout(1500)
    page.wait_for_selector("button[aria-label='Gửi']:not([disabled]), button[aria-label='Dừng']", timeout=5000) if False else None
    # wait until the Stop button disappears
    page.wait_for_function("() => !document.querySelector(\"button[aria-label='Dừng']\")", timeout=timeout)
    page.wait_for_timeout(1500)

with browser_context() as ctx:
    page = ctx.new_page()
    login(page)
    page.goto(f"{WEB}/meetings/{MID}"); page.wait_for_load_state("networkidle"); page.wait_for_timeout(1500)
    shot(page, "m07-khong-gian-lam-viec")
    page.get_by_role("tab", name="Tóm Tắt & Việc Cần Làm").click() if page.get_by_role("tab", name="Tóm Tắt & Việc Cần Làm").count() else page.get_by_text("Tóm Tắt & Việc Cần Làm").first.click()
    page.wait_for_timeout(800)
    shot(page, "m08-tom-tat")
    page.get_by_text("Trợ Lý", exact=True).first.click()
    page.wait_for_timeout(800)
    ask(page, "Nhóm đã quyết định gì về định dạng xuất báo cáo, và hạn nghiệm thu là khi nào?")
    shot(page, "m09-hoi-dap-trich-dan")
    ask(page, "Đổi tên người nói Lê Quang Huy thành Huy Lê")
    page.wait_for_timeout(1500)
    shot(page, "m10-de-xuat-tro-ly")
    print("ok")
