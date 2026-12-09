import uuid, psycopg
from capture_common import *
MID = open("/tmp/mva_shots/mid2.txt").read().strip()
# share the audio of the uploaded demo meeting so the player has a file
c = psycopg.connect("postgresql://postgres:postgres@127.0.0.1:55432/meeting_dev"); cur = c.cursor()
cur.execute("""insert into audio_files (id, meeting_id, file_name, storage_key, mime_type, duration_seconds, file_size_bytes, upload_status, created_at)
select %s, %s, file_name, storage_key, mime_type, 210.0, file_size_bytes, upload_status, created_at from audio_files where meeting_id=%s limit 1""",
 (uuid.uuid4(), MID, "16679ebb-1f45-4076-9e80-f59773050ee3")); c.commit()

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
    tab(page, "Trợ Lý")
    ask(page, "Hạn nghiệm thu bản báo cáo Word là ngày nào, ai xác nhận? Trả lời bằng văn bản thường, không dùng ký hiệu định dạng.")
    shot(page, "m09-hoi-dap-trich-dan")
    ask(page, "Đổi tên người nói Lê Quang Huy thành Huy Lê")
    page.get_by_text("Đề xuất chờ duyệt").first.scroll_into_view_if_needed(); page.wait_for_timeout(800)
    shot(page, "m10-de-xuat-tro-ly")
    page.get_by_role("button", name="Duyệt", exact=True).first.click(); page.wait_for_timeout(2500)
    shot(page, "m11-da-ap-dung")
    ask(page, "Đức có nói đoạn về ngân sách không ghi vào biên bản, che đoạn đó giúp tôi. Trả lời văn bản thường.")
    page.get_by_text("Đề xuất chờ duyệt").first.scroll_into_view_if_needed(); page.wait_for_timeout(800)
    shot(page, "m12-de-xuat-che-noi-dung")
    page.get_by_role("button", name="Duyệt", exact=True).first.click(); page.wait_for_timeout(3000)
    loc = page.get_by_text("đã ẩn").first
    loc.scroll_into_view_if_needed(); page.wait_for_timeout(800)
    shot(page, "m13-noi-dung-da-che")
    page.get_by_role("button", name="Lịch sử thay đổi").click(); page.wait_for_timeout(1500)
    shot(page, "m14-lich-su-thay-doi")
    print(page.url)
