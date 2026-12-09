# Xuất bản ghi (meeting export)

Tài liệu mô tả cách dựng file xuất của bản ghi: bố cục Word, nội dung theo từng loại dữ liệu và quy ước đặt tên file.

## Thành phần (backend-api/app/services/export)

| File | Vai trò |
|------|---------|
| `document.py` | Read model `MeetingDocument`, dùng chung cho mọi renderer |
| `minutes.py` | Quyết định nội dung: mục nào xuất hiện, đánh số La Mã, bảng thông tin, thống kê người nói |
| `docx_theme.py` | Giao diện Word: khổ A4, font, màu, bảng, đầu trang, chân trang |
| `renderers/docx.py`, `renderers/txt.py` | Dựng Word và văn bản từ `MinutesPlan` |
| `renderers/srt.py`, `vtt.py`, `json_renderer.py` | Định dạng phụ đề và dữ liệu, không đổi bố cục |
| `markdown_docx.py` | Tài liệu do agent tạo (artifact `minutes_docx`), dùng cùng giao diện Word |
| `filename.py` | Chuẩn hóa tên file tải về |

Dự án hiện chưa có định dạng xlsx hoặc csv. Khi cần, thêm renderer mới và đăng ký trong `registry.py`; `build_minutes_plan` có thể tái sử dụng để các định dạng cùng một bộ mục.

## Bố cục Word

Bám theo file mẫu "Tai lieu ban ghi - Tien do thu 2.docx":

- A4, lề trái phải 2,25 cm, lề trên dưới 2,3 cm; font Times New Roman 12 pt.
- Tiêu đề "TÀI LIỆU BẢN GHI" 18 pt đậm màu `1F3864`, tên bản ghi 13 pt đậm bên dưới.
- Bảng thông tin 4 cột: Ngày tạo, Thời lượng (dấu phẩy thập phân, ví dụ `3,8 phút`), Mã bản ghi, Số lượt phát biểu.
- Tiêu đề mục đánh số La Mã, đậm, 13 pt, màu `1F3864`.
- Bảng dữ liệu: hàng tiêu đề nền `1F3864` chữ trắng, lặp lại ở mỗi trang; hàng xen kẽ nền `F5F7FA`; viền `8C8C8C`; hàng không bị cắt ngang trang.
- Đầu trang: "Tài liệu bản ghi – <tên bản ghi>" 9,5 pt xám, có đường kẻ dưới. Chân trang: "Trang x / y" căn giữa.

## Mục nội dung theo dữ liệu

Thứ tự: Người phát biểu, Tóm tắt nội dung, Ý chính, Việc cần làm, Phiên âm theo người nói.

| Mục | Điều kiện xuất hiện |
|-----|---------------------|
| Người phát biểu | Bản ghi có ít nhất một đoạn phiên âm |
| Tóm tắt nội dung | Luôn có; nếu chưa có tóm tắt thì ghi "Chưa có tóm tắt cho bản ghi này." |
| Ý chính | Có ít nhất một ý chính không rỗng |
| Việc cần làm | Có ít nhất một action item |
| Phiên âm theo người nói | Có ít nhất một đoạn phiên âm |

Mục không có dữ liệu bị bỏ hẳn và các số La Mã được đánh lại liên tục. File `.txt` dùng cùng bộ mục.

## Tên file

Dạng `Tai lieu ban ghi - <tiêu đề> - <YYYY-MM-DD>.<đuôi>`, ví dụ `Tai lieu ban ghi - Tien do thu 2 - 2026-12-07.docx`.

- Tiêu đề được chuyển không dấu (kể cả `đ`), ký tự đặc biệt và dấu gạch chéo thành khoảng trắng, gộp khoảng trắng, cắt tối đa 60 ký tự ở ranh giới từ; rỗng thì dùng `Khong ten`.
- Tên chỉ gồm ASCII nên header `Content-Disposition` an toàn trên mọi trình duyệt. Backend khai báo `expose_headers=["Content-Disposition"]` trong CORS để frontend đọc được tên này; frontend chỉ dùng tên dự phòng `Tai lieu ban ghi.<đuôi>` khi response không có header.
- Frontend đọc tên qua `parseContentDispositionFilename` (`frontend/src/lib/content-disposition.ts`), ưu tiên `filename*` (RFC 5987) rồi tới `filename`.

## Kiểm thử

- `backend-api/tests/test_export_content.py`: tên file, quyết định mục, bố cục Word, ký tự điều khiển, văn bản và artifact.
- `backend-api/tests/test_exports.py`: header `Content-Disposition` của endpoint.
- `frontend/tests/content-disposition.test.ts`: đọc tên file từ header.
