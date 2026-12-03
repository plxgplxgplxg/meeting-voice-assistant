# Kiểm tra E2E UX local — 02/12/2026

Đây là kết quả từng phần, không phải kết quả toàn bộ bộ 297 ca. Thanh toán SePay ngoài phạm vi theo yêu cầu. Stack đã có sẵn: frontend 3100, backend 8000, AI 8001, PostgreSQL, Redis, worker, beat và MinIO; `/health/ready` báo sẵn sàng. Các fixture có sẵn được dùng lại, không chạy lại seed vì seed kích hoạt gói qua webhook thanh toán.

## Kết quả đã chạy

| Kiểm tra | Kết quả |
|---|---|
| API pipeline với Gladia và LLM thật | 16/17 bước đạt; pipeline hoàn thành, transcript, tóm tắt, quota, xuất và cách ly người dùng đạt. Bước hỏi đáp thất bại: trợ lý từ chối trả lời câu hỏi về PDF. Transcript ASR đã nhận sai cụm này thành “suất tệt tờ DS”, nên không đủ bằng chứng để kết luận lỗi truy hồi hay buộc trợ lý suy đoán. Báo cáo máy: `/tmp/mva_e2e/api-report.json`. |
| LGN-01, 02, 03, 05–09, 11; SHL-03–05, 14 | Đạt qua trình duyệt. Ca LGN-11 cần chờ chuyển trang; kiểm tra tức thời sau click có thể cho kết quả sai. SHL-14 phải chọn phần tử mobile đang hiển thị thay vì phần tử desktop ẩn. |
| SUM-06, SUM-07 | Viewer từng thấy nút tạo lại; sau sửa, viewer không thấy nút còn editor thấy nút. Banner tóm tắt cũ vẫn hiện. |
| UPL-12, UPL-14 | Sau sửa, gợi ý hiện FLAC, WebM, MP4; thuộc tính `accept` bao gồm `.webm`, `.mp4`. |
| UPL-11 | Không đạt yêu cầu không tạo meeting: sau lỗi hết quota, cơ sở dữ liệu vẫn có meeting `draft`. Danh sách có thể chưa hiện ngay do thời điểm tải lại; không dùng sự vắng mặt tức thời trên UI làm bằng chứng không tạo dữ liệu. |
| Frontend | `pnpm typecheck`, `pnpm lint`, `pnpm test`: thành công, 33 test đạt. |
| Bộ ca | `python3 -m scripts.ui_autotest.build --check`: thành công. Coverage ở đây là truy vết yêu cầu, không phải tỷ lệ chạy hoặc pass. |

## Việc còn lại

- Chạy và ghi kết quả riêng cho các ca còn lại; kiểm tra cả trường hợp lỗi, quyền, upload, ghi âm, chia sẻ, trợ lý và responsive. Không thể suy ra 100% pass từ các kiểm tra phía trên.
- Sửa luồng tạo meeting rồi upload để lỗi quota hoặc tệp không hợp lệ không để lại bản nháp; cần xử lý an toàn cả trường hợp mất phản hồi mạng và liên kết dự án. Xác minh lại qua UI và DB.
- Kiểm tra `SUM-08`, `SHR-14`, `API-35`, `API-36` và các ca cần môi trường riêng. Kiểm thử ghi âm bằng micro thật và chất lượng ASR với nhiều người nói.
- Đánh giá AI với bộ audio và câu hỏi có nhãn; phân biệt lỗi ASR với lỗi truy hồi hoặc sinh câu trả lời.

## Tham khảo sản phẩm tương tự

[Otter: sửa nội dung hội thoại](https://help.otter.ai/hc/en-us/articles/360047731754-Edit-a-conversation) và [Otter: chia sẻ hội thoại](https://help.otter.ai/hc/en-us/articles/360048338793-Share-a-conversation) củng cố các ca sửa transcript, đổi người nói, phân quyền xem/sửa và thu hồi chia sẻ. [Zoom: audio transcript](https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=0064927) là tham khảo cho sửa transcript và tên người nói. Các nguồn không chứng minh độ phủ đầy đủ của sản phẩm này.

## Lượt tiếp tục

- Upload tạo meeting và lưu audio trong cùng request. Kiểm lại qua UI và PostgreSQL: tệp giả và lỗi hết quota không tạo meeting; tệp hợp lệ tạo meeting, kể cả khi chọn dự án. API có kiểm thử quyền dự án và biên tiêu đề.
- Tóm tắt lỗi hiện thông báo và nút tạo lại cho người có quyền sửa. Với fixture đặt `summary_status=failed`, UI giữ transcript, gửi yêu cầu tạo lại và trở về trạng thái có tóm tắt.
- Email đăng ký, đăng nhập và mời vào dự án được so sánh không phân biệt hoa/thường; kiểm tra REG-12 và LGN-12 qua UI. Migration 0009 dừng khi có email trùng kiểu này để người vận hành xử lý, không tự gộp tài khoản. Tài khoản trùng do lượt kiểm thử tạo ra đã được đổi sang địa chỉ test riêng trước khi chạy migration local.
- Metadata playback có thêm `file_name`; API-34 đạt sau khi sửa.
- Trợ lý Pro thật đã tạo đề xuất đổi tên người nói, duyệt, hoàn tác và từ chối đề xuất tiếp theo. Các kiểm tra này chỉ được ghi là ca đạt khi toàn bộ kỳ vọng của ca tương ứng đã được xác minh.
- Backend: `pytest -q --tb=short` đạt 521, bỏ qua 7; AI service: 153 đạt, bỏ qua 1. Frontend: typecheck, lint, 33 test đạt. Kiểm tra API trên stack thật có kết quả tại `/tmp/mva_e2e/api_checks_current.txt`.
- [Bảng kết quả từng ca](ui-autotest/results-2026-12-02.csv) ghi rõ `PASSED`, `BLOCKED` cho các ca thanh toán đã loại, và `NOT RUN` cho ca chưa có đủ bằng chứng. Không tính các ca unit/API tương tự là đã chạy ca UI.

Những mục “Việc còn lại” ở trên được cập nhật bởi bảng kết quả và phần này; các ca chưa chạy và các yêu cầu chưa triển khai vẫn chưa thể coi là đạt. Phần thanh toán tiếp tục ngoài phạm vi.
