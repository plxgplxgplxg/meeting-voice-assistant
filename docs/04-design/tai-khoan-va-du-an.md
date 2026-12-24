# Tài khoản, phiên đăng nhập và quản lý dự án

Tài liệu mô tả các chức năng đưa từ TECHTACK-VOICE vào hệ thống: phiên và thiết bị, đăng nhập Google, quên và đổi mật khẩu, hồ sơ, xóa tài khoản, và vòng đời dự án (mời, chia sẻ, thùng rác).

## Phiên đăng nhập và Redis

- `family_id` của refresh token chính là mã phiên và là claim `sid` trong access token.
- Refresh token chỉ đi trong cookie `refresh_token` (HttpOnly, SameSite=Strict, Path `/api/v1/auth`, Secure ở production). `POST /auth/refresh` chỉ đọc cookie; `POST /auth/logout` nhận access token hoặc cookie nên vẫn chạy khi access token hết hạn.
- Thu hồi phiên đánh dấu dòng `auth_sessions`, thu hồi refresh token và ghi khóa denylist vào Redis với TTL bằng thời hạn access token cộng 60 giây. Nếu Redis lỗi, việc kiểm tra phiên rơi về cơ sở dữ liệu.
- `EphemeralStore` (`app/core/ephemeral_store.py`) là giao diện chung cho dữ liệu ngắn hạn: `put`, `put_if_absent`, `get`, `pop` (GETDEL), `delete`, `increment`. Bản Redis dùng tiền tố `mva:eph:`; bản trong bộ nhớ dùng cho test.
- Dùng chung kho này: state OAuth (600 giây), mã trao đổi một lần của Google (60 giây), mã đặt lại mật khẩu (600 giây, tối đa 5 lần thử, chờ 60 giây giữa hai lần gửi) và denylist phiên.

## API

| Nhóm | Endpoint |
| --- | --- |
| Phiên | `GET /auth/sessions`, `DELETE /auth/sessions/{id}`, `DELETE /auth/sessions` (các thiết bị khác), `GET /auth/login-history` |
| Mật khẩu | `POST /auth/password/forgot` (202, luôn cùng phản hồi), `POST /auth/password/reset`, `POST /users/me/change-password`, `POST /users/me/set-password` |
| Google | `GET /auth/providers`, `GET /auth/google`, `GET /auth/google/callback`, `POST /auth/google/exchange` |
| Hồ sơ | `PATCH /users/me`, `GET /users/me/delete-preview`, `DELETE /users/me` |
| Dự án | CRUD, `GET /projects/deleted`, `POST /projects/{id}/restore`, `DELETE /projects/{id}/permanent`, `duplicate`, `transfer`, `leave`, thành viên, lời mời, liên kết mời, `activities`, `action-items`, gỡ bản ghi |

Đặc tả đầy đủ nằm ở `api-specification.yaml` (sinh bằng `backend-api/scripts/export_openapi.py`).

## Đăng nhập Google

Luồng authorization code với PKCE (S256). Callback chuyển hướng về `{FRONTEND_URL}/auth/google/callback#code=<mã dùng một lần>` hoặc `#error=<mã lỗi>`; token không bao giờ nằm trong URL. Frontend gọi `POST /auth/google/exchange` để nhận token. Tài khoản đã có được liên kết theo email đã xác minh; tài khoản mới tạo không có mật khẩu và có thể đặt mật khẩu ở trang Bảo mật.

Cấu hình: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`, `FRONTEND_URL`. Để trống `GOOGLE_CLIENT_ID` thì tính năng tắt và nút bị ẩn.

## Email

`SMTP_*` cấu hình thư gửi mã đặt lại mật khẩu và lời mời dự án. Không có `SMTP_HOST`: môi trường phát triển ghi nội dung email ra log backend; production báo lỗi khi khởi động dịch vụ gửi thư.

## Dự án

- Xóa mềm với thời gian lưu thùng rác 30 ngày, có khôi phục và xóa vĩnh viễn.
- Mời bằng email (token băm, hạn 7 ngày, chỉ email được mời mới chấp nhận) hoặc liên kết mời (bật tắt, chọn quyền, tạo lại token). Quyền: chủ sở hữu, biên tập viên, người xem.
- Chuyển quyền sở hữu (chủ cũ thành biên tập viên), rời dự án, nhân bản (chỉ bản ghi có quyền chỉnh sửa, không sao chép thành viên), gỡ bản ghi, nhật ký hoạt động, tổng hợp việc cần làm.
- Xóa tài khoản bị chặn khi người dùng còn sở hữu dự án có thành viên khác.

## Giao diện

- `/projects`, `/projects/[id]` (tab Bản ghi, Thành viên, Việc cần làm, Hoạt động, Cài đặt), `/projects/trash`, `/projects/join?invitation=|link=`.
- `/settings/profile` (thông tin, đổi hoặc đặt mật khẩu), `/settings/security` (thiết bị, lịch sử đăng nhập, xóa tài khoản), `/forgot-password`, `/auth/google/callback`.
- Điện thoại (dưới 640px) dùng root font 14px; ô nhập giữ 16px trên thiết bị cảm ứng để iOS không phóng to trang.
