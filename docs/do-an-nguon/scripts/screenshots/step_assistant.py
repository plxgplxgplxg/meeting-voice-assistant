from capture_common import *
MID = "c0db05ce-b612-43d5-bd4d-6cb89c45cf58"

def ask(page, text, timeout=120000):
    page.get_by_placeholder("Hỏi hoặc nhờ chỉnh sửa").fill(text)
    page.get_by_role("button", name="Gửi").click()
    page.wait_for_timeout(2000)
    page.wait_for_function("() => !document.querySelector(\"button[aria-label='Dừng']\")", timeout=timeout)
    page.wait_for_timeout(2500)

def tab(page, name):
    page.get_by_text(name, exact=True).first.click(); page.wait_for_timeout(900)

with browser_context(1440, 1150) as ctx:
    page = ctx.new_page()
    login(page)
    page.goto(f"{WEB}/meetings/{MID}"); page.wait_for_load_state("networkidle"); page.wait_for_timeout(1500)
    tab(page, "Tóm Tắt & Việc Cần Làm")
    shot(page, "m08-tom-tat")
    tab(page, "Trợ Lý")
    ask(page, "Hạn nghiệm thu bản báo cáo Word là ngày nào và ai đã xác nhận?")
    shot(page, "m09-hoi-dap-trich-dan")
    page.get_by_text("Đề xuất chờ duyệt").first.scroll_into_view_if_needed(); page.wait_for_timeout(800)
    shot(page, "m10-de-xuat-tro-ly")
    page.get_by_role("button", name="Duyệt", exact=True).first.click(); page.wait_for_timeout(2500)
    shot(page, "m11-da-ap-dung")
    print("ok1")
