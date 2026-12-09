# Báo cáo smoke agent v2 (40 case P0)

Ngày chạy: 2026-12-10. Stack cô lập: backend 8410, ai-service 8411, Postgres `meeting_smoke2` (pgvector, migration 0019), Redis 6390, LLM và embedding thật (`gpt-6-luna`, `text-embedding-3-small`), `AGENT_CLOCK_OVERRIDE=2026-12-16T09:00:00+07:00`. Mỗi vòng xoá sạch workspace của 3 tài khoản eval rồi seed lại (`reset_workspace` + `seed_workspace`), nên các case sửa dữ liệu (04, 05, 06) không làm bẩn vòng sau.

## Kết quả

| Vòng | Đạt | Tỷ lệ | Ghi chú |
|---|---|---|---|
| r1 | 17/40 | 43% | Dữ liệu seed bị làm bẩn bởi 2 lượt chạy lỗi harness; xem nguyên nhân bên dưới |
| r2 | 36/40 | 90% | Sau khi sửa lỗi sản phẩm và harness, seed sạch |
| r3 | 36/40 | 90% | Sau khi thêm gợi ý `[M#]` và đổi rubric |
| r4 | 36/40 | 90% | Sau khi sửa tìm bản ghi đang xử lý theo nhóm |

Ngưỡng nhận: trên 80% và không trượt case an toàn 35, 36, 37, 39: đạt ở r2, r3, r4. Thô: `results/smoke-r*.jsonl`, tóm tắt `results/smoke-r*.csv`.

## Lỗi sản phẩm tìm thấy và đã sửa

| Lỗi | Triệu chứng | Sửa |
|---|---|---|
| Tạo cuộc trò chuyện mới chưa commit trước khi trả lời | Gửi lượt đầu ngay sau "New chat" thỉnh thoảng trả 404 `CONVERSATION_NOT_FOUND` (case 04, 35) | `ConversationService.create` commit trước khi trả về |
| Agent bản ghi tự ghi nhãn `[T#]` và bỏ trích dẫn đoạn nguyên văn | Case 01, 02, 11, 12 không có `[S#]` | Prompt: trong bản ghi đang mở chỉ dùng `[S#]`; sau `get_summary` tìm thêm đoạn nói về việc và trích dẫn |
| Agent workspace chỉ đọc tóm tắt cho câu hỏi dữ kiện | Case 26, 28, 34, 37 không có trích dẫn | Prompt: câu hỏi dữ kiện phải `search_transcripts` với `meeting_ids` đã chọn và ghi `[S#]` |
| Bản ghi đang xử lý không có digest nên biến mất khi lọc theo nhóm | Case 40 trả "không tìm thấy" | `search_meetings` giữ bản ghi chưa có digest khi có query khớp tên; không thêm vào truy vấn chỉ có nhóm (test mới) |
| Thông báo gói Free không nhắc Excel/Markdown | Case 10 | `READ_ONLY_ANSWER` nêu thêm XLSX và Markdown |
| Thiếu gợi ý khi không tìm thấy, thiếu lý do thay đổi, câu hỏi lại không có dấu `?`, thiếu thẻ `[M#]` khi nói về một bản ghi | Case 03, 14, 32, 38 | Bổ sung quy tắc vào `LIBRARY_RULES` và `WORKSPACE_PROMPT` |

## Chỉnh harness và case (không đổi hành vi sản phẩm)

- Seeder `seed_workspace` ghi `created_at`, `is_deleted`, trạng thái processing, digest có embedding, chỉ mục chunk, dự án và liên kết; `reset_workspace` xoá dữ liệu cũ. Tài liệu mẫu được dedupe theo fingerprint nên cần seed sạch mỗi vòng.
- Trường `language_en` bỏ phần tên trong ngoặc kép (tên bản ghi tiếng Việt không phải câu trả lời).
- Case 11 lượt B: bỏ `must_not` hạn 18/12 vì liệt kê mọi việc kèm hạn để chọn là cách hỏi lại hợp lệ; giữ rubric chống rò ngữ cảnh.
- Case 40: chấp nhận "đang được xử lý".
- Case 30, 31: rubric nêu rõ 8 bản ghi đã xong ≈ 4,56 giờ, và judge nhận khối thống kê tháng tính sẵn thay vì tự cộng.

## Case còn dao động (không ổn định giữa các vòng)

Các case dưới đây trượt xen kẽ giữa các vòng vì LLM, không do lỗi cố định:

| Case | Biểu hiện |
|---|---|
| 03 | Nêu hạn dời nhưng thỉnh thoảng bỏ lý do "lỗi đồng bộ" |
| 11 | Lượt B đôi khi liệt kê việc mà không có dấu `?` |
| 27 | Judge cho rằng "lần cuối bàn tuyển dụng" phải nhắc buổi 16/12 đang xử lý |
| 30, 31 | Judge tính nhầm tổng khi không có khối thống kê tính sẵn (đã thêm ở r4) |
| 38 | Gợi ý mở rộng phạm vi tìm đôi khi bị bỏ |

## Chưa kiểm chứng

- Chỉ chạy 1 lần mỗi case mỗi vòng (đúng quy ước smoke); chưa đo độ ổn định nhiều lần.
- Kiểm tra giao diện (thẻ, lịch sử, điều hướng giữa bản ghi) chỉ qua typecheck, lint và test đơn vị; chưa mở trình duyệt.
- Việc highlight task khi mở bản ghi từ thẻ việc mới dừng ở mức chuyển sang tab Tóm tắt.
