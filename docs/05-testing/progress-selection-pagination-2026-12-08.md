# Tiến độ xử lý, chọn đoạn cho trợ lý, phân trang phiên âm, chuẩn hóa văn bản (2026-12-08)

## 1. Thanh tiến trình khi đang xử lý

Nhà cung cấp phiên âm (Gladia) chỉ trả `processing` hoặc `done`, không có phần trăm. Backend ước tính từ dữ kiện có thật (`backend-api/app/services/processing/progress.py`):

| Giai đoạn | Khoảng % | Cách tính |
|---|---|---|
| Chờ xử lý | 3 | cố định |
| Phiên âm | 5-75 | `1 - exp(-đã chạy / dự kiến)`, dự kiến = 8 giây + 0,08 x độ dài audio, không bao giờ chạm 75 |
| Tóm tắt và lập chỉ mục | 75-99 | 75, cộng 10 khi tóm tắt xong, cộng 10 khi chỉ mục xong; trong lúc chờ mô hình tóm tắt tăng dần tới 85 |
| Xong | không còn `progress` | trạng thái `ready` |

Ước tính luôn tăng, không báo 100% trước khi bản ghi thật sự xong; giao diện ghi chú "Tiến độ là ước tính".

Luồng SSE:

- `GET /api/v1/meetings/{id}/events`: thêm sự kiện `progress` (`percent`, `stage`) mỗi giây trong lúc xử lý; trang chi tiết hiển thị trong banner.
- `GET /api/v1/meeting-progress/events` (mới): một luồng cho mọi bản ghi đang xử lý của người dùng, gửi `progress` khi đổi và `settled` khi xong; danh sách bản ghi dùng luồng này, không mở một kết nối cho mỗi dòng.
- `GET /meetings` và `GET /meetings/{id}` trả thêm trường `progress` để lần tải đầu đã có số.

Frontend: `ProgressBar` (thanh trượt mượt 1,2 giây), `useMeetingProgressStream`, `lib/event-stream.ts` (client SSE dùng chung, `useMeetingEvents` đã chuyển sang dùng).

## 2. Chọn đoạn làm ngữ cảnh cho trợ lý

- Mặc định không chọn gì và không gửi ngữ cảnh nào.
- Đoạn đang phát chỉ hiện thành gợi ý phía trên ô chat ("Gợi ý: Người nói 1 01:09" kèm nút +); bấm + mới thêm vào ngữ cảnh, khi đó hiện "Đang chọn: ... x" như cũ.
- Trong transcript: rê chuột vào đoạn hiện nút +, bấm thì thành ô tích và đoạn được viền; thanh phía trên có "Chọn tất cả" (ba trạng thái), "Đã chọn N đoạn", "Bỏ chọn". Khi đang tìm kiếm, "Chọn tất cả kết quả". Tối đa 50 đoạn (giới hạn của backend).
- Lượt nói gộp nhiều đoạn chọn hoặc bỏ cả lượt cùng lúc.

## 3. Phân trang phiên âm

40 lượt nói mỗi trang (`lib/transcript-pages.ts`), bộ chuyển trang dưới danh sách chỉ hiện khi có từ 2 trang. Khi đang bám theo phát, trang tự chuyển tới trang của đoạn đang phát; đổi trang bằng tay thì tắt bám theo (nút "Về đoạn đang phát" đưa về). Tìm kiếm (Enter) và trích dẫn của trợ lý tự nhảy sang đúng trang.

## 4. Chuẩn hóa dấu câu, chữ hoa, chính tả bằng trợ lý

`propose_proofread` (ai-service) có thêm tham số `fix_punctuation_and_case`. Bật lên thì dùng prompt chuẩn hóa (dấu câu, chữ hoa tên riêng và đầu câu, chính tả), vẫn kiểm tra từng chỉnh sửa so với bản gốc (loại bản viết lại, đổi nghĩa), vẫn tạo đề xuất để người dùng duyệt và hoàn tác được như các sửa transcript khác. Nhiều đoạn thì thành đề xuất hàng loạt duyệt theo trang. Prompt dặn trợ lý bật tham số này khi người dùng nhắc dấu câu, viết hoa, chuẩn hóa.

Lỗi người dùng gặp ("Ở chế độ hỏi đáp tôi chỉ đọc bản phiên âm...") là do tài khoản ở gói Miễn Phí, gói này không có công cụ chỉnh sửa. `scripts/run-local.sh up` giờ nâng tài khoản demo lên Chuyên Nghiệp qua thanh toán thử (`scripts/seed_local_user.py`).

## Kết quả kiểm tra

- Backend 632 test, ai-service 269 test, frontend 83 test, `tsc` và `eslint` sạch; `docs/04-design/api-specification.yaml` đã xuất lại.
- Trình duyệt, stack local: thanh tiến trình chạy trong danh sách và trong trang chi tiết (5 mốc qua phiên âm, tóm tắt, xong); chọn đoạn bằng + và ô tích, chọn tất cả ba trạng thái, gợi ý đoạn đang phát khi phát, bấm + thành "Đang chọn"; yêu cầu "chuẩn hóa dấu câu, viết hoa, chính tả toàn bộ bản ghi" ra đề xuất 19 đoạn (ví dụ "Gõ Để không" thành "Gõ để không ... hấp dẫn."); phân trang kiểm tra với cỡ trang tạm 3: bám theo phát, đổi trang tay, nút về đoạn đang phát, tìm kiếm nhảy trang.

## Chưa kiểm chứng

- Duyệt đề xuất chuẩn hóa (chưa bấm Duyệt trên bản ghi thử), chất lượng chuẩn hóa trên bản ghi dài hàng trăm đoạn.
- Phân trang chỉ thử với cỡ trang 3 trên bản ghi 15 lượt nói, chưa thử bản ghi thật vài trăm lượt.
- Bản ghi trong dự án (`GET /projects/{id}`) chưa trả `progress` ở lần tải đầu, số chỉ hiện sau giây đầu tiên của luồng SSE.
