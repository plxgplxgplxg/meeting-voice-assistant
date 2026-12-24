# ĐẶC TẢ USE CASE

Phụ lục này bổ sung cho Chương [[chapter:Related_works]] ba biểu đồ phân rã còn lại và đặc tả mười hai use case theo cùng khuôn mẫu. Mã và tên use case lấy theo Bảng [[tab:uc-ds]].

## Biểu đồ use case phân rã {#sec:cB-9}

### Phân rã UC-01, UC-02, UC-09 và UC-10 {#sec:cB-9-2}

Hình [[fig:uc-tai-khoan]] phân rã bốn use case "Đăng ký tài khoản", "Đăng nhập", "Quản lý tài khoản" và "Mua gói cước". Khách có thể đăng nhập bằng Google hoặc đặt lại mật khẩu khi quên. Sau khi đăng nhập, người dùng cập nhật hồ sơ, quản lý thiết bị, kết nối Google Calendar hoặc xóa tài khoản. Mua gói cước luôn gồm bước thanh toán bằng mã VietQR, được SePay báo về hệ thống.

![Biểu đồ use case phân rã UC-01, UC-02, UC-09 và UC-10](Hinhve/so-do/uc-tai-khoan.png){#fig:uc-tai-khoan width=0.95}

### Phân rã UC-03, UC-07, UC-11, UC-12 và UC-13 {#sec:cB-9-1}

Hình [[fig:uc-khai-thac]] phân rã các use case dùng kết quả của cuộc họp, gồm "Xem cuộc họp được chia sẻ", "Quản lý đầu việc", "Chia sẻ cuộc họp", "Tìm kiếm cuộc họp" và "Xuất tài liệu". Khi mở cuộc họp được chia sẻ, khách có thể xuất tài liệu, hỏi trợ lý, hoặc biên tập transcript nếu liên kết cho phép.

![Biểu đồ use case phân rã UC-03, UC-07, UC-11, UC-12 và UC-13](Hinhve/so-do/uc-khai-thac.png){#fig:uc-khai-thac width=0.95}

### Phân rã UC-08 {#sec:cB-9-3}

Hình [[fig:uc-du-an]] phân rã use case "Quản lý dự án". Chỉ chủ sở hữu mới phân quyền thành viên và xóa hoặc khôi phục dự án; mời thành viên cần vai trò chủ sở hữu hoặc biên tập viên.

![Biểu đồ use case phân rã UC-08](Hinhve/so-do/uc-du-an.png){#fig:uc-du-an width=0.95}

## Đặc tả UC-01 "Đăng ký tài khoản" {#sec:cB-uc01}

Bảng [[tab:uc01]] đặc tả việc tạo tài khoản bằng email.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-01: Đăng ký tài khoản |
| Tác nhân | | Khách; phụ: Máy chủ thư |
| Tiền điều kiện | | Email chưa được dùng để đăng ký. |
| **Luồng chính** | | |
| 1 | Khách | Nhập họ tên, email và mật khẩu. |
| 2 | Hệ thống | Kiểm tra dữ liệu, hash mật khẩu, tạo tài khoản với gói Free và mở phiên làm việc. |
| 3 | Người dùng | Yêu cầu mã xác minh email và nhập mã 6 số nhận qua thư. |
| 4 | Hệ thống | Đánh dấu email đã xác minh, mở các chức năng chia sẻ, mời thành viên và mua gói. |
| **Luồng thay thế** | | |
| 2a | Hệ thống | Email đã đăng ký: từ chối (`EMAIL_ALREADY_REGISTERED`, 409). |
| 3a | Người dùng | Bỏ qua bước xác minh: vẫn dùng được ứng dụng, trừ các chức năng ở bước 4. |
| 4a | Hệ thống | Mã sai hoặc quá 10 phút (`OTP_INVALID`); sai quá 5 lần (`OTP_TOO_MANY_ATTEMPTS`); xin lại trước 60 giây (`OTP_RESEND_COOLDOWN`). |
| Hậu điều kiện | | Người dùng có tài khoản gói Free và đang đăng nhập. |

: Đặc tả UC-01 "Đăng ký tài khoản" {#tab:uc01}

## Đặc tả UC-02 "Đăng nhập" {#sec:cB-uc02}

Bảng [[tab:uc02]] đặc tả việc đăng nhập và cấp phiên làm việc.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-02: Đăng nhập |
| Tác nhân | | Khách; phụ: Google, Máy chủ thư |
| Tiền điều kiện | | Tài khoản đang hoạt động. |
| **Luồng chính** | | |
| 1 | Khách | Nhập email và mật khẩu. |
| 2 | Hệ thống | Kiểm tra thông tin, tạo phiên gắn với thiết bị và ghi lịch sử đăng nhập. |
| 3 | Hệ thống | Cấp access token 60 phút và refresh token 30 ngày trong cookie `HttpOnly`, mở trang chủ. |
| **Luồng thay thế** | | |
| 1a | Khách | Chọn đăng nhập bằng Google: hệ thống chuyển hướng theo OAuth 2.0 kèm PKCE, nhận hồ sơ rồi tạo hoặc liên kết tài khoản. |
| 1b | Khách | Quên mật khẩu: nhận mã qua thư, xác minh mã rồi đặt mật khẩu mới; các phiên cũ bị thu hồi. |
| 2a | Hệ thống | Sai thông tin: từ chối (`INVALID_CREDENTIALS`, 401). |
| 2b | Hệ thống | Quá 10 lần đăng nhập mỗi phút: tạm từ chối (429). |
| 3a | Hệ thống | Refresh token đã dùng được gửi lại: thu hồi cả chuỗi token (`REFRESH_TOKEN_REUSED`). |
| Hậu điều kiện | | Người dùng có phiên hợp lệ trên thiết bị đang dùng. |

: Đặc tả UC-02 "Đăng nhập" {#tab:uc02}

## Đặc tả UC-03 "Xem cuộc họp được chia sẻ" {#sec:cB-uc03}

Bảng [[tab:uc03]] đặc tả việc mở cuộc họp bằng liên kết chia sẻ.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-03: Xem cuộc họp được chia sẻ |
| Tác nhân | | Khách |
| Tiền điều kiện | | Có liên kết do người dùng tạo ở UC-11. |
| **Luồng chính** | | |
| 1 | Khách | Mở liên kết chia sẻ. |
| 2 | Hệ thống | Kiểm tra token của liên kết và xác định quyền xem hoặc quyền sửa. |
| 3 | Hệ thống | Hiển thị transcript, tóm tắt, đầu việc và âm thanh của cuộc họp. |
| 4 | Khách | Đọc nội dung và nghe lại đoạn cần xem. |
| **Luồng thay thế** | | |
| 2a | Hệ thống | Token sai, đã thu hồi hoặc hết hạn: từ chối (`MEETING_FORBIDDEN`, 403). |
| 4a | Khách | Hỏi trợ lý trong phạm vi cuộc họp này, theo UC-16. |
| 4b | Khách | Tải transcript hoặc biên bản, theo UC-13. |
| 4c | Khách | Liên kết có quyền sửa: biên tập transcript theo UC-15. Liên kết chỉ xem: thao tác sửa bị từ chối (403). |
| Hậu điều kiện | | Khách chỉ thấy cuộc họp được chia sẻ, không thấy dữ liệu khác của chủ cuộc họp. |

: Đặc tả UC-03 "Xem cuộc họp được chia sẻ" {#tab:uc03}

## Đặc tả UC-04 "Lên lịch cuộc họp" {#sec:cB-uc04}

Bảng [[tab:uc04]] đặc tả việc lên lịch và chuẩn bị trước cuộc họp.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-04: Lên lịch cuộc họp |
| Tác nhân | | Chủ trì cuộc họp; phụ: Google, Máy chủ thư |
| Tiền điều kiện | | Người dùng đã đăng nhập. |
| **Luồng chính** | | |
| 1 | Chủ trì | Nhập tiêu đề, thời gian, dự án, người tham dự, chương trình họp và buổi họp trước nếu có. |
| 2 | Hệ thống | Kiểm tra dữ liệu, tạo cuộc họp ở trạng thái đã lên lịch cùng mã tham gia. |
| 3 | Hệ thống | Mời qua sự kiện Google Calendar nếu chủ trì đã kết nối; nếu không, gửi thư mời kèm tệp lịch iCalendar. |
| 4 | Người dùng | Mở tóm lược trước cuộc họp để xem quyết định và việc còn dở từ các buổi liên quan. |
| 5 | Chủ trì | Đưa chủ đề được gợi ý vào chương trình họp. |
| **Luồng thay thế** | | |
| 1a | Chủ trì | Chọn họp ngay: bỏ qua thời gian, phòng mở lập tức. |
| 2a | Hệ thống | Giờ kết thúc trước giờ bắt đầu (`SCHEDULE_INVALID`, 422). |
| 4a | Hệ thống | Không có buổi liên quan mà người đọc được xem: hiển thị trạng thái trống. |
| 5a | Chủ trì | Hủy cuộc họp đã lên lịch: hệ thống báo người được mời và cập nhật lịch. |
| Hậu điều kiện | | Cuộc họp sẵn sàng để bắt đầu; người được mời có mã và liên kết vào phòng. |

: Đặc tả UC-04 "Lên lịch cuộc họp" {#tab:uc04}

## Đặc tả UC-05 "Điều hành phòng họp" {#sec:cB-uc05}

Bảng [[tab:uc05]] đặc tả phần việc của chủ trì trong phòng họp.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-05: Điều hành phòng họp |
| Tác nhân | | Chủ trì cuộc họp |
| Tiền điều kiện | | Cuộc họp đã được lên lịch hoặc tạo ngay; chủ trì đang ở trong phòng. |
| **Luồng chính** | | |
| 1 | Chủ trì | Bắt đầu cuộc họp. |
| 2 | Hệ thống | Chuyển cuộc họp sang trạng thái đang diễn ra và báo cho cả phòng. |
| 3 | Chủ trì | Duyệt hoặc từ chối người đang ở phòng chờ. |
| 4 | Chủ trì | Chuyển lượt ghi cho một người, hoặc dừng lượt đang ghi. |
| 5 | Hệ thống | Đóng lượt cũ, mở lượt mới và báo cho cả phòng. |
| 6 | Chủ trì | Kết thúc cuộc họp. |
| 7 | Hệ thống | Ghép âm thanh các lượt thành một tệp FLAC và chuyển sang xử lý từ bước 5 của UC-14. |
| **Luồng thay thế** | | |
| 4a | Hệ thống | Người được chọn chưa đồng ý ghi âm hoặc chỉ có quyền xem: không chuyển lượt. |
| 7a | Hệ thống | Không có âm thanh nào: hủy bản ghi, không xử lý. |
| Hậu điều kiện | | Cuộc họp đã kết thúc và bản ghi đang được xử lý. |

: Đặc tả UC-05 "Điều hành phòng họp" {#tab:uc05}

## Đặc tả UC-07 "Quản lý đầu việc" {#sec:cB-uc07}

Bảng [[tab:uc07]] đặc tả đường đi của đầu việc từ cuộc họp tới người phụ trách.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-07: Quản lý đầu việc |
| Tác nhân | | Người dùng; phụ: Máy chủ thư, Google |
| Tiền điều kiện | | Cuộc họp có đầu việc do AI tách ra hoặc người dùng tạo. |
| **Luồng chính** | | |
| 1 | Người dùng | Xem đầu việc được gợi ý và mở câu nói gốc để đối chiếu. |
| 2 | Người dùng | Xác nhận hoặc sửa nội dung, người phụ trách và hạn hoàn thành. |
| 3 | Người dùng | Chọn các việc cần gửi và kênh gửi. |
| 4 | Hệ thống | Ghi sổ theo dõi và xếp hàng gửi; hiển thị trạng thái từng việc. |
| 5 | Người dùng | Người phụ trách thấy việc trong trang "Việc của tôi" và đánh dấu hoàn thành. |
| **Luồng thay thế** | | |
| 2a | Hệ thống | Người phụ trách không thuộc cuộc họp (`ASSIGNEE_NOT_IN_MEETING`, 422). |
| 4a | Hệ thống | Nội dung không đổi so với lần gửi trước: bỏ qua, không gửi trùng. |
| 4b | Hệ thống | Gửi lỗi: thử lại; hết lượt thì báo lỗi và người dùng gửi lại được. |
| Hậu điều kiện | | Đầu việc có người phụ trách, trạng thái và liên kết về câu nói gốc. |

: Đặc tả UC-07 "Quản lý đầu việc" {#tab:uc07}

## Đặc tả UC-08 "Quản lý dự án" {#sec:cB-uc08}

Bảng [[tab:uc08]] đặc tả việc tổ chức cuộc họp theo dự án.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-08: Quản lý dự án |
| Tác nhân | | Người dùng (chủ sở hữu hoặc thành viên của dự án); phụ: Máy chủ thư |
| Tiền điều kiện | | Người dùng đã đăng nhập; muốn mời thành viên thì email đã xác minh. |
| **Luồng chính** | | |
| 1 | Người dùng | Tạo dự án với tên và mô tả. |
| 2 | Hệ thống | Tạo dự án, gán người tạo làm chủ sở hữu, ghi nhật ký hoạt động. |
| 3 | Chủ sở hữu, biên tập viên | Mời thành viên qua thư với vai trò biên tập viên hoặc người xem, hoặc bật liên kết mời. |
| 4 | Người dùng | Chấp nhận lời mời và trở thành thành viên. |
| 5 | Người dùng | Thêm cuộc họp mình có quyền sửa vào dự án. |
| 6 | Chủ sở hữu | Đổi vai trò, xóa thành viên, chuyển quyền sở hữu hoặc xóa dự án. |
| **Luồng thay thế** | | |
| 4a | Hệ thống | Lời mời hết hạn (`INVITATION_INVALID`) hoặc gửi cho email khác (`INVITATION_EMAIL_MISMATCH`). |
| 5a | Hệ thống | Cuộc họp đã thuộc dự án khác (`MEETING_IN_OTHER_PROJECT`), hoặc người gọi chỉ là người xem (`PROJECT_FORBIDDEN`). |
| Hậu điều kiện | | Thành viên có quyền trên các cuộc họp của dự án theo vai trò; người ngoài không thấy dự án. |

: Đặc tả UC-08 "Quản lý dự án" {#tab:uc08}

## Đặc tả UC-09 "Quản lý tài khoản" {#sec:cB-uc09}

Bảng [[tab:uc09]] đặc tả các thao tác trên tài khoản của người đã đăng nhập.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-09: Quản lý tài khoản |
| Tác nhân | | Người dùng; phụ: Google, Máy chủ thư |
| Tiền điều kiện | | Người dùng đã đăng nhập. |
| **Luồng chính** | | |
| 1 | Người dùng | Mở trang tài khoản, cập nhật họ tên, ảnh đại diện hoặc mật khẩu. |
| 2 | Hệ thống | Kiểm tra và lưu thay đổi. |
| 3 | Người dùng | Xem danh sách thiết bị đang đăng nhập, thu hồi thiết bị lạ. |
| 4 | Hệ thống | Thu hồi phiên của thiết bị đó. |
| 5 | Người dùng | Kết nối Google Calendar để gửi lời mời và đầu việc vào lịch. |
| **Luồng thay thế** | | |
| 1a | Người dùng | Đổi email: nhập mã gửi tới địa chỉ mới rồi hệ thống mới cập nhật. |
| 1b | Người dùng | Xóa tài khoản: nhập mã qua thư cùng mật khẩu (hoặc email nếu chỉ dùng Google); bị từ chối khi còn sở hữu dự án có thành viên khác. |
| Hậu điều kiện | | Thông tin tài khoản và danh sách phiên được cập nhật. |

: Đặc tả UC-09 "Quản lý tài khoản" {#tab:uc09}

## Đặc tả UC-10 "Mua gói cước" {#sec:cB-uc10}

Bảng [[tab:uc10]] đặc tả việc nâng gói bằng chuyển khoản.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-10: Mua gói cước |
| Tác nhân | | Người dùng; phụ: SePay |
| Tiền điều kiện | | Người dùng đã xác minh email. |
| **Luồng chính** | | |
| 1 | Người dùng | Chọn gói Pro hoặc Business. |
| 2 | Hệ thống | Tạo đơn có mã duy nhất, hạn 30 phút, hiển thị mã VietQR chứa số tiền và nội dung chuyển khoản. |
| 3 | Người dùng | Quét mã và chuyển khoản. |
| 4 | SePay | Gửi thông báo giao dịch kèm khóa xác thực tới webhook. |
| 5 | Hệ thống | Kiểm tra khóa, ghi sự kiện theo mã giao dịch, khóa đơn và đối chiếu số tiền, hạn. |
| 6 | Hệ thống | Hoàn tất đơn và kích hoạt gói mới; giao diện báo thành công. |
| **Luồng thay thế** | | |
| 5a | Hệ thống | Sai khóa webhook: từ chối (`INVALID_WEBHOOK_KEY`, 401). |
| 5b | Hệ thống | Giao dịch đã xử lý: ghi nhận trùng, không kích hoạt lần hai. |
| 5c | Hệ thống | Chuyển thiếu tiền hoặc đơn hết hạn: không kích hoạt gói. |
| Hậu điều kiện | | Gói mới có hiệu lực; lịch sử gói cũ được giữ. |

: Đặc tả UC-10 "Mua gói cước" {#tab:uc10}

## Đặc tả UC-11 "Chia sẻ cuộc họp" {#sec:cB-uc11}

Bảng [[tab:uc11]] đặc tả việc chia sẻ cuộc họp cho người không có tài khoản.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-11: Chia sẻ cuộc họp |
| Tác nhân | | Người dùng |
| Tiền điều kiện | | Người dùng có quyền quản lý cuộc họp và email đã xác minh. |
| **Luồng chính** | | |
| 1 | Người dùng | Chọn quyền xem hoặc quyền sửa và tạo liên kết. |
| 2 | Hệ thống | Sinh token ngẫu nhiên, chỉ lưu hash của token và trả đường dẫn một lần. |
| 3 | Người dùng | Gửi đường dẫn cho người cần xem. |
| **Luồng thay thế** | | |
| 3a | Người dùng | Thu hồi liên kết khi không cần nữa: đường dẫn cũ mất hiệu lực ngay. |
| Hậu điều kiện | | Người có đường dẫn mở được cuộc họp theo UC-03. |

: Đặc tả UC-11 "Chia sẻ cuộc họp" {#tab:uc11}

## Đặc tả UC-12 "Tìm kiếm cuộc họp" {#sec:cB-uc12}

Bảng [[tab:uc12]] đặc tả việc tìm lại thông tin trong tất cả cuộc họp.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-12: Tìm kiếm cuộc họp |
| Tác nhân | | Người dùng |
| Tiền điều kiện | | Người dùng đã đăng nhập. |
| **Luồng chính** | | |
| 1 | Người dùng | Mở ô tìm kiếm và nhập từ khóa, có thể không dấu hoặc kèm tên người, khoảng thời gian. |
| 2 | Hệ thống | Tách bộ lọc khỏi từ khóa, tìm đồng thời trên cuộc họp, đoạn hội thoại và đầu việc mà người dùng được xem. |
| 3 | Hệ thống | Trộn kết quả theo thứ hạng, trả kết quả theo nhóm với phần khớp được tô nổi bật. |
| 4 | Người dùng | Chọn kết quả để mở đúng cuộc họp, đúng đoạn. |
| **Luồng thay thế** | | |
| 2a | Hệ thống | Dịch vụ embedding lỗi: chỉ dùng tìm kiếm theo từ khóa. |
| 3a | Hệ thống | Không có kết quả: hiển thị trạng thái trống. |
| Hậu điều kiện | | Không có kết quả nào thuộc cuộc họp ngoài quyền của người dùng. |

: Đặc tả UC-12 "Tìm kiếm cuộc họp" {#tab:uc12}

## Đặc tả UC-13 "Xuất tài liệu" {#sec:cB-uc13}

Bảng [[tab:uc13]] đặc tả việc lấy kết quả cuộc họp ra thành tệp.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-13: Xuất tài liệu |
| Tác nhân | | Người dùng; Khách khi mở cuộc họp được chia sẻ, qua UC-03 |
| Tiền điều kiện | | Người gọi có quyền xem; cuộc họp đã có transcript. |
| **Luồng chính** | | |
| 1 | Người dùng | Chọn xuất transcript hoặc biên bản và định dạng tệp. |
| 2 | Hệ thống | Kiểm tra định dạng thuộc gói của chủ cuộc họp. |
| 3 | Hệ thống | Dựng tệp từ transcript, tóm tắt, quyết định và đầu việc, áp dụng che nội dung nhạy cảm. |
| 4 | Hệ thống | Trả tệp cho trình duyệt. |
| 5 | Người dùng | Tải tài liệu về. |
| **Luồng thay thế** | | |
| 2a | Hệ thống | Gói không có định dạng này (`PLAN_FEATURE_REQUIRED`, 402). |
| 2b | Hệ thống | Định dạng không được hỗ trợ (`UNSUPPORTED_EXPORT_FORMAT`, 422). |
| 5a | Hệ thống | Tài liệu do trợ lý soạn có nội dung bị che sau đó: không cho tải bản cũ (`ARTIFACT_REDACTION_STALE`). |
| Hậu điều kiện | | Người dùng có tệp tài liệu; việc xuất tệp không làm thay đổi cuộc họp. |

: Đặc tả UC-13 "Xuất tài liệu" {#tab:uc13}
