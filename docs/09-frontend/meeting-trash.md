# Thùng rác bản ghi và thanh tab thư viện

## Hành vi

- Xóa bản ghi là chuyển vào thùng rác (`is_deleted = true`, `deleted_at = now`). Bản ghi biến mất khỏi danh sách, dự án và các màn hình khác.
- Mục trong thùng rác giữ 30 ngày (`TRASH_RETENTION`). Hết hạn: không còn khôi phục được và bị xóa hẳn cùng file ghi âm, tài liệu sinh ra trong MinIO.
- Chỉ người tạo bản ghi (`my_permission = manage`) thấy và thao tác được thùng rác của bản ghi đó.
- Xóa vĩnh viễn chỉ áp dụng cho bản ghi đang trong thùng rác.
- Celery beat chạy `purge_expired_meetings` mỗi giờ. Danh sách thùng rác cũng tự ẩn mục quá hạn.

## API

| Method | Đường dẫn | Mô tả |
| --- | --- | --- |
| DELETE | `/meetings/{id}` | Chuyển một bản ghi vào thùng rác |
| POST | `/meetings/trash` | Chuyển nhiều bản ghi vào thùng rác |
| GET | `/meetings/deleted` | Danh sách thùng rác (kèm `deleted_at`, `purge_at`) |
| POST | `/meetings/restore` | Khôi phục nhiều bản ghi |
| POST | `/meetings/purge` | Xóa vĩnh viễn nhiều bản ghi trong thùng rác |

Body của ba lệnh POST: `{"meeting_ids": [uuid, ...]}` (1 đến 200 id). Kết quả: `{"affected": n}`; id không thuộc người gọi bị bỏ qua. Client tự chia lô 200 id khi chọn nhiều hơn.

Migration: `0015_meeting_trash` (cột `deleted_at`, backfill cho bản ghi đã xóa mềm, index).

## Giao diện

- `LibraryTabs`: thanh tab Bản ghi | Dự án | Thùng rác ở đầu ba trang `/meetings`, `/projects`, `/trash` (dùng `ui/TabBar`). Sidebar có thêm mục "Thùng Rác".
- Danh sách bản ghi: checkbox chọn nhiều, "Chọn tất cả", nút "Chuyển vào thùng rác" hàng loạt, nút thùng rác trên từng dòng, toast "Hoàn tác".
- Trang chi tiết bản ghi: nút thùng rác ở header, có hộp xác nhận, xong chuyển tới `/trash`.
- `/trash`: chuyển giữa Bản ghi và Dự án (`?tab=projects`). Có tìm kiếm không dấu, lọc theo thời gian xóa (hôm nay, 7 ngày, sắp bị xóa hẳn), sắp xếp, phân trang 10 mục, chọn nhiều (kể cả "Chọn cả N mục"), khôi phục, xóa vĩnh viễn đã chọn, "Dọn thùng rác", số ngày còn lại (đỏ khi còn 7 ngày hoặc ít hơn).
- `/projects/trash` chuyển hướng sang `/trash?tab=projects`.

## Mã nguồn

- Backend: `app/services/meeting_trash_service.py`, endpoint trong `app/api/v1/endpoints/meetings.py`, task `purge_expired_meetings` trong `app/workers`.
- Frontend: `components/trash/*`, `app/(app)/trash/page.tsx`, `hooks/useMeetingTrash.ts`, `lib/trash-list.ts` (lọc, sắp xếp, phân trang thuần), `lib/api/meetings.ts`.
- Test: `backend-api/tests/test_meeting_trash.py`, `frontend/tests/trash-list.test.ts`.

## Đăng nhập Google và quên mật khẩu bằng OTP

Đã có sẵn (xem `docs/04-design/tai-khoan-va-du-an.md`). Google chỉ bật khi đặt `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI` và `FRONTEND_URL` trong `.env.development`; chưa có thì nút Google ẩn và `/auth/google` trả `GOOGLE_NOT_CONFIGURED`. Mã OTP đặt lại mật khẩu gửi qua mailer; ở môi trường dev chưa cấu hình SMTP thì mã được ghi vào log backend.

## Thêm bản ghi vào dự án

- Trang dự án, tab Bản ghi: nút "Thêm bản ghi" (chủ sở hữu và editor) mở hộp chọn nhiều bản ghi, có tìm kiếm không dấu; chỉ hiện bản ghi mình có quyền sửa và chưa thuộc dự án.
- Danh sách bản ghi: chọn nhiều rồi bấm "Thêm vào dự án" để chọn dự án đích (chỉ dự án có quyền chỉnh sửa).
- Dùng API có sẵn `POST /projects/{id}/meetings/{meeting_id}` (lặp lại không tạo trùng). Gỡ khỏi dự án dùng nút gỡ trên từng dòng.

## Phân trang và thanh bên

- Danh sách bản ghi và thùng rác hiện 10 mục mỗi trang, phân trang dạng số (trang đầu, trang cuối, trang kề trang hiện tại, `...` ở chỗ bị ẩn) kèm mũi tên trước/sau. Logic chọn số trang ở `lib/pagination.ts`.
- Nút thu gọn/mở rộng thanh bên nằm cạnh logo ở đầu sidebar (trước đây nằm dưới đáy). Trạng thái được nhớ giữa các lần mở.
