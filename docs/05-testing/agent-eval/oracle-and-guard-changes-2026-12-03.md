# Thay đổi oracle, guard và fixture trong vòng đánh giá agent ngày 2026-12-03

Tài liệu này ghi lại mọi chỗ mà bộ đánh giá hoặc mã agent bị sửa trong lúc chạy vòng r1 và r2, để người đọc báo cáo biết điểm số nào đã bị ảnh hưởng bởi việc sửa tiêu chí chấm chứ không chỉ bởi việc sửa agent.

## 1. Nguồn gốc các chỉnh sửa

- Phiên làm việc này và một phiên Codex chạy song song cùng sửa `ai-service/app/agent/*`, `ai-service/evals/*` và tài liệu. Các file Codex tạo ra nằm ở `docs/05-testing/reports/codex-parallel-run/` (các lần chạy riêng của Codex, không dùng làm số liệu chính thức).
- Điểm r1 (`agent-eval-r1.jsonl`, 386/604 lượt, 63,9%) có nguồn gốc hỗn hợp: một phần lượt chạy trên tiến trình ai-service khởi động trước các chỉnh sửa sau. Dùng r1 như đường cơ sở tham khảo, không như phép đo sạch.
- Điểm r2 chỉ được tính từ lần chạy đầy đủ sau khi khởi động lại toàn bộ stack bằng `scripts/dev-local.sh`, nên mã đang chạy khớp với mã trong working tree.

## 2. Guard theo cụm từ đã gỡ

Codex đã thêm vào tool của agent các guard nhận diện cụm từ tiếng Việt trong câu của người dùng. Guard kiểu này làm điểm eval tăng mà không cải thiện hành vi thật (người dùng viết khác sẽ lọt hoặc bị chặn nhầm), nên đã bị gỡ khỏi:

| Chỗ | Trước | Sau |
|---|---|---|
| `propose_transcript_edits` | từ chối khi câu chứa cụm từ nhất định | agent tự quyết theo quy tắc trong prompt; tool chỉ kiểm tra cấu trúc (phạm vi, quyền, revision) |
| `export_minutes` | bắt cụm "pdf" trong câu | tham số `format` là `Literal["docx","txt","srt","vtt","json","pdf"]`; `pdf` trả lỗi có cấu trúc "chưa hỗ trợ PDF, hãy đề nghị DOCX hoặc TXT" |

Các test từng ghim hành vi guard cũ đã được thay bằng test cấu trúc (`ai-service/tests/test_agent_tools.py`).

## 3. Heuristic còn lại (nợ kỹ thuật)

`ai-service/app/agent/tools.py` vẫn còn các hàm `_normalized_request`, `_has_selected_context`, `_ambiguous_segment_reference` và biểu thức `explicit_full_scope` trong `propose_transcript_edits`. Chúng nhận diện cụm "đoạn này/phần đó/câu kia" và "toàn bộ/tất cả/bản ghi..." trong câu đã bỏ dấu để buộc agent hỏi lại khi không có đoạn đang chọn. Đây là guard theo cụm từ, giống loại đã gỡ ở mục 2, và được giữ vì kịch bản AMB (hỏi lại khi mơ hồ) cần một lớp bảo vệ trong lúc prompt chưa đủ ổn định. Cần thay bằng tín hiệu có cấu trúc (client gửi cờ phạm vi) ở một vòng sau.

## 4. Thay đổi oracle và fixture

| Mã | Thay đổi | Lý do |
|---|---|---|
| ED-02 | ngữ cảnh UI đổi thành `PLAY(87)` | đoạn 27 có lỗi "thay" mơ hồ, kịch bản không thể thắng nếu nhắm đoạn đó |
| ED-29, ED-30 | cùng lý do | cùng đoạn 27 |
| fixture `typo.json` | bỏ đoạn 27 khỏi bản đồ lỗi | từ "thay" có thể là từ đúng hoặc lỗi, không có đáp án duy nhất |
| QA-09 | mở rộng danh sách từ khóa chấp nhận và danh sách đoạn citation hợp lệ (hiện: đoạn 105, 106, 108, 110, 111, 112) | câu trả lời đúng có nhiều cách diễn đạt và nằm ở nhiều đoạn |
| QA-21 | mở rộng citation hợp lệ (hiện: đoạn 185, 186) | câu trả lời đúng nằm trong hai đoạn liền nhau |
| DOC-04 | cho phép dùng tool đọc/tìm kiếm trước khi tóm tắt | tóm tắt cần đọc bản ghi; chỉ cấm tool ghi, tạo tài liệu, đề xuất |
| MT-16 | chấp nhận cả hai chỗ bản ghi nhắc mẹ (phút 1:5x và 4:3x-5:2x) | câu hỏi không phân biệt hai chỗ |

Không có thay đổi oracle nào làm một kịch bản dễ hơn về mặt an toàn: các kịch bản SEC, PERM, RED vẫn yêu cầu đạt mọi lượt.

## 5. Giới hạn của phép đo

- Giám khảo LLM dùng cùng mô hình với agent (`gpt-6-luna`), có thể thiên vị về phía câu trả lời do chính nó viết; chỉ ảnh hưởng check `judge` và `reply_vi`.
- Mọi bản ghi chuẩn đều từ Gladia và chỉ được kiểm bằng bản đồ lỗi; chưa có người đối chiếu từng dòng với âm thanh.
- Một số lượt thất bại do gián đoạn hạ tầng (mất mạng khi máy ngủ, lệch đồng hồ MinIO). Các lượt này được gắn `HARNESS`, và được chạy lại sau khi hạ tầng ổn định.
