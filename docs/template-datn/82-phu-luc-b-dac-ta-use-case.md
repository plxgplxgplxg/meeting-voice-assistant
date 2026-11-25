# B. ĐẶC TẢ USE CASE

Nếu trong nội dung chính không đủ không gian cho các use case khác (ngoài các use case nghiệp vụ chính) thì đặc tả thêm cho các use case đó ở đây. Phụ lục này đặc tả năm use case bổ sung cho mục 2.3, cùng khuôn mẫu.

## B.1 Đặc tả use case "Đăng ký và đăng nhập"

Bảng B.1 trình bày đặc tả use case "Đăng ký và đăng nhập".

| Mục | Nội dung |
|---|---|
| Mã use case | UC01 |
| Tên use case | Đăng ký và đăng nhập |
| Tác nhân chính | Người dùng |
| Tiền điều kiện | Với đăng ký: email chưa tồn tại. Với đăng nhập: tài khoản đang hoạt động. |

**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Nhập email, họ tên (2–255 ký tự) và mật khẩu (6–128 ký tự) để đăng ký, hoặc email và mật khẩu để đăng nhập. |
| 2 | Hệ thống | Kiểm tra dữ liệu; khi đăng ký thì băm mật khẩu bằng bcrypt, tạo người dùng và gán gói Free. |
| 3 | Hệ thống | Cấp cặp access token và refresh token cùng hồ sơ người dùng. |
| 4 | Hệ thống | Giao diện lưu token, gọi `/auth/me` và chuyển tới trang người dùng định mở ban đầu (tham số `next`, chỉ chấp nhận đường dẫn cùng trang). |
| 5 | Hệ thống | Khi access token hết hạn, giao diện tự đổi refresh token lấy cặp mới đúng một lần cho mọi yêu cầu đang chờ, rồi gửi lại yêu cầu. |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 2a | Hệ thống | Email đã đăng ký: báo lỗi (`EMAIL_ALREADY_REGISTERED`, 409). |
| 2b | Hệ thống | Sai email hoặc mật khẩu: báo lỗi (`INVALID_CREDENTIALS`, 401), không tiết lộ email có tồn tại hay không. |
| 2c | Hệ thống | Tài khoản bị khóa: báo lỗi (`ACCOUNT_DISABLED`, 403). |
| 5a | Hệ thống | Refresh token đã dùng được gửi lại: thu hồi toàn bộ chuỗi token (`REFRESH_TOKEN_REUSED`), người dùng phải đăng nhập lại. |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Người dùng có phiên làm việc hợp lệ. Đổi mật khẩu làm mọi token cũ mất hiệu lực. |

*Bảng B.1: Đặc tả use case "Đăng ký và đăng nhập"*

## B.2 Đặc tả use case "Chia sẻ cuộc họp bằng liên kết"

Bảng B.2 trình bày đặc tả use case "Chia sẻ cuộc họp bằng liên kết".

| Mục | Nội dung |
|---|---|
| Mã use case | UC08 |
| Tên use case | Chia sẻ cuộc họp bằng liên kết |
| Tác nhân chính | Người dùng (người tạo cuộc họp), Khách |
| Tiền điều kiện | Người dùng có quyền quản lý cuộc họp. |

**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Mở hộp thoại chia sẻ, chọn quyền xem hoặc quyền sửa. |
| 2 | Hệ thống | Sinh token ngẫu nhiên, lưu băm SHA-256 của token cùng quyền vào một liên kết mới, trả đường dẫn chứa token (token rõ chỉ trả một lần). |
| 3 | Khách | Mở đường dẫn `/meetings/{id}?share={token}`. |
| 4 | Hệ thống | Giao diện gắn token vào mọi yêu cầu thuộc cuộc họp; dịch vụ tính quyền của khách theo liên kết. |
| 5 | Khách | Xem transcript, tóm tắt, nghe âm thanh, hỏi đáp có trích dẫn, xuất biên bản; biên tập transcript nếu liên kết có quyền sửa. |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1a | Hệ thống | Người gọi không phải người tạo cuộc họp: từ chối (403). |
| 2a | Người dùng | Đặt thời hạn liên kết 1–365 ngày (hiện chỉ có ở API). |
| 4a | Hệ thống | Token sai, liên kết đã thu hồi hoặc hết hạn: từ chối (403). |
| 5a | Hệ thống | Khách có liên kết quyền xem gọi thao tác sửa: từ chối (403). Khách không bao giờ được quyền quản lý, tải tệp lên hay dùng công cụ ghi của trợ lý. |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Mỗi lần chia sẻ tạo một liên kết riêng với quyền cố định; cấp liên kết quyền sửa không nâng quyền của liên kết quyền xem đã có. |

*Bảng B.2: Đặc tả use case "Chia sẻ cuộc họp bằng liên kết"*

## B.3 Đặc tả use case "Mua gói cước qua VietQR"

Bảng B.3 trình bày đặc tả use case "Mua gói cước qua VietQR".

| Mục | Nội dung |
|---|---|
| Mã use case | UC10 |
| Tên use case | Mua gói cước qua VietQR |
| Tác nhân chính | Người dùng |
| Tác nhân phụ | SePay |
| Tiền điều kiện | Người dùng đã đăng nhập; thông tin tài khoản nhận tiền và khóa webhook đã được cấu hình. |

**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Chọn gói Pro (99.000đ) hoặc Business (299.000đ). |
| 2 | Hệ thống | Tạo đơn mã `MVA` kèm 10 ký tự thập lục phân, hết hạn sau 30 phút, sinh nội dung chuyển khoản và ảnh VietQR. |
| 3 | Người dùng | Quét mã và chuyển khoản đúng số tiền, đúng nội dung. |
| 4 | Hệ thống | Giao diện định kỳ hỏi trạng thái đơn; chỉ chủ đơn xem được. |
| 5 | SePay | Gửi webhook giao dịch kèm khóa API. |
| 6 | Hệ thống | Xác thực khóa, ghi sự kiện theo mã giao dịch làm cổng lũy đẳng, khóa dòng đơn `FOR UPDATE`, kiểm tra hạn và số tiền. |
| 7 | Hệ thống | Hoàn tất đơn, thêm dòng gói mới, gói cũ chuyển `replaced`; giao diện hiển thị thành công. |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1a | Hệ thống | Chọn gói Free hoặc mã gói không tồn tại: báo lỗi (`INVALID_PLAN`, 422). |
| 6a | Hệ thống | Thiếu hoặc sai khóa webhook: từ chối (401). |
| 6b | Hệ thống | Mã giao dịch đã xử lý: ghi nhận `duplicate`, không kích hoạt lần hai. |
| 6c | Hệ thống | Chuyển thiếu tiền (`partial_amount`) hoặc đơn hết hạn (`expired_order`): không kích hoạt gói. |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Gói mới có hiệu lực từ thời điểm thanh toán; lịch sử các gói được giữ. |

*Bảng B.3: Đặc tả use case "Mua gói cước qua VietQR"*

## B.4 Đặc tả use case "Yêu cầu trợ lý sinh tài liệu"

Bảng B.4 trình bày đặc tả use case "Yêu cầu trợ lý sinh tài liệu".

| Mục | Nội dung |
|---|---|
| Mã use case | UC12 |
| Tên use case | Yêu cầu trợ lý sinh tài liệu |
| Tác nhân chính | Người dùng gói trả phí |
| Tác nhân phụ | Dịch vụ LLM |
| Tiền điều kiện | Người dùng có quyền xem cuộc họp và gói có tính năng công cụ trợ lý. |

**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Yêu cầu, ví dụ "soạn biên bản họp dạng Word" hoặc "soạn email gửi các đầu việc". |
| 2 | Hệ thống | Trợ lý đọc dữ liệu cần thiết rồi gọi công cụ `create_artifact` với loại tài liệu `minutes_docx`, `email_draft`, `srt` hoặc `custom_md`. |
| 3 | Hệ thống | Dựng tài liệu (biên bản DOCX chuẩn từ dữ liệu cuộc họp, hoặc DOCX/Markdown từ nội dung trợ lý soạn), lưu tệp kèm phiên bản transcript nguồn. |
| 4 | Hệ thống | Trợ lý trả lời kèm liên kết; thẻ "Tài Liệu" liệt kê tài liệu mới. |
| 5 | Người dùng | Tải tài liệu về. |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 2a | Hệ thống | Gói Free: báo lỗi (402), trợ lý giải thích cho người dùng. |
| 3a | Hệ thống | Thiếu nội dung với loại `email_draft`, `custom_md`, hoặc nội dung vượt 200.000 ký tự: báo lỗi (422). |
| 5a | Người dùng | Xóa tài liệu: chỉ người tạo cuộc họp (quyền quản lý) được xóa. |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Tài liệu là dữ liệu dẫn xuất, không làm thay đổi cuộc họp nên không cần bước duyệt. |

*Bảng B.4: Đặc tả use case "Yêu cầu trợ lý sinh tài liệu"*

## B.5 Đặc tả use case "Xem và tạo lại tóm tắt"

Bảng B.5 trình bày đặc tả use case "Xem và tạo lại tóm tắt".

| Mục | Nội dung |
|---|---|
| Mã use case | UC05 |
| Tên use case | Xem và tạo lại tóm tắt |
| Tác nhân chính | Người dùng |
| Tác nhân phụ | Dịch vụ LLM |
| Tiền điều kiện | Cuộc họp đã xử lý xong (UC03). |

**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Mở thẻ "Tóm Tắt & Việc Cần Làm". |
| 2 | Hệ thống | Hiển thị tóm tắt điều hành, các ý chính và danh sách đầu việc kèm người phụ trách, trạng thái. |
| 3 | Hệ thống | Nếu transcript đã sửa sau lần tóm tắt, hiển thị thông báo "Tóm tắt đã cũ" và nút "Tạo lại". |
| 4 | Người dùng | Nhấn "Tạo lại". |
| 5 | Hệ thống | Xếp tác vụ tóm tắt; dịch vụ LLM sinh tóm tắt mới từ transcript hiện tại. |
| 6 | Hệ thống | Cập nhật tóm tắt; thay các đầu việc do AI sinh, giữ nguyên các đầu việc do người dùng tạo hoặc sửa. |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 4a | Hệ thống | Cuộc họp chưa sẵn sàng: báo lỗi (409). |
| 5a | Hệ thống | Dịch vụ LLM lỗi hoặc thiếu khóa: trạng thái tóm tắt chuyển `failed`, transcript vẫn dùng được. |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Tóm tắt phản ánh transcript hiện tại; đầu việc của người dùng không bị mất. |

*Bảng B.5: Đặc tả use case "Xem và tạo lại tóm tắt"*

---

[Trang trước: Phụ lục A](81-phu-luc-a-huong-dan-viet-do-an-tot-nghiep.md) | [Về đầu quyển](00-bia-ngoai.md)
