# B. ĐẶC TẢ USE CASE

Phụ lục này đặc tả chín use case bổ sung cho mục [[sec:c2-3]], theo cùng khuôn mẫu: đăng ký và đăng nhập, chia sẻ cuộc họp, mua gói cước, sinh tài liệu bằng trợ lý, tạo lại tóm tắt, quản lý dự án, thùng rác, hoàn tác thay đổi transcript và xuất biên bản.

## Đặc tả use case "Đăng ký và đăng nhập" {#sec:cB-1}

Bảng [[tab:tB-1]] trình bày đặc tả use case "Đăng ký và đăng nhập".

| Mục | Nội dung |
|---|---|
| Mã use case | UC-01 |
| Tên use case | Đăng ký và đăng nhập |
| Tác nhân chính | Người dùng |
| Tác nhân phụ | Google (khi đăng nhập bằng Google) |
| Tiền điều kiện | Với đăng ký: email chưa tồn tại. Với đăng nhập: tài khoản đang hoạt động. |

: Đặc tả use case "Đăng ký và đăng nhập" {#tab:tB-1}


**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Nhập email, họ tên (2–255 ký tự) và mật khẩu (6–128 ký tự) để đăng ký, hoặc email và mật khẩu để đăng nhập. |
| 2 | Hệ thống | Kiểm tra dữ liệu; khi đăng ký thì băm mật khẩu bằng bcrypt, tạo người dùng và gán gói Free. |
| 3 | Hệ thống | Tạo một phiên đăng nhập (kèm thiết bị và địa chỉ), ghi lịch sử đăng nhập, cấp cặp access token và refresh token gắn với phiên đó cùng hồ sơ người dùng. |
| 4 | Hệ thống | Giao diện lưu token, gọi `/auth/me` và chuyển tới trang người dùng định mở ban đầu (tham số `next`, chỉ chấp nhận đường dẫn cùng trang). |
| 5 | Hệ thống | Khi access token hết hạn, giao diện tự đổi refresh token lấy cặp mới đúng một lần cho mọi yêu cầu đang chờ, rồi gửi lại yêu cầu. |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 2a | Hệ thống | Email đã đăng ký: báo lỗi (`EMAIL_ALREADY_REGISTERED`, 409). |
| 2b | Hệ thống | Sai email hoặc mật khẩu: báo lỗi (`INVALID_CREDENTIALS`, 401), không tiết lộ email có tồn tại hay không. |
| 2c | Hệ thống | Tài khoản bị khóa: báo lỗi (`ACCOUNT_DISABLED`, 403). |
| 2d | Hệ thống | Vượt 10 yêu cầu đăng nhập hoặc đăng ký mỗi phút trên một địa chỉ: trả 429 kèm `Retry-After`. |
| 2e | Người dùng | Chọn "Đăng nhập bằng Google": hệ thống sinh `code_verifier`, `code_challenge` và trạng thái, chuyển người dùng tới Google; sau khi Google trả mã, hệ thống đổi mã kèm `code_verifier` lấy hồ sơ, tạo hoặc liên kết tài khoản theo email rồi tiếp tục từ bước 3. Tùy chọn này chỉ hiển thị khi máy chủ được cấu hình khóa Google. |
| 2g | Người dùng | Xác minh email bằng mã dùng một lần trước khi tạo liên kết chia sẻ, gửi lời mời thành viên qua email hoặc tạo đơn thanh toán VietQR. |
| 2f | Người dùng | Quên mật khẩu: nhập email, nhận mã xác nhận qua thư có hiệu lực 10 phút, xác minh mã để nhận token đặt lại, gửi token cùng mật khẩu mới và đăng xuất các thiết bị; mã sai nhiều lần hoặc hết hạn bị từ chối (`RESET_CODE_INVALID`). |
| 5a | Hệ thống | Refresh token đã dùng được gửi lại: thu hồi toàn bộ chuỗi token (`REFRESH_TOKEN_REUSED`), người dùng phải đăng nhập lại. |
| 5b | Người dùng | Mở màn hình bảo mật tài khoản, xem danh sách thiết bị đang đăng nhập và thu hồi một phiên hoặc tất cả phiên khác. |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Người dùng có phiên làm việc hợp lệ. Đổi mật khẩu làm mọi token cũ mất hiệu lực. |

## Đặc tả use case "Chia sẻ cuộc họp bằng liên kết" {#sec:cB-2}

Bảng [[tab:tB-2]] trình bày đặc tả use case "Chia sẻ cuộc họp bằng liên kết".

| Mục | Nội dung |
|---|---|
| Mã use case | UC-08 |
| Tên use case | Chia sẻ cuộc họp bằng liên kết |
| Tác nhân chính | Người dùng (người tạo cuộc họp), Khách |
| Tiền điều kiện | Người dùng có quyền quản lý cuộc họp. |

: Đặc tả use case "Chia sẻ cuộc họp bằng liên kết" {#tab:tB-2}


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

## Đặc tả use case "Mua gói cước qua VietQR" {#sec:cB-3}

Bảng [[tab:tB-3]] trình bày đặc tả use case "Mua gói cước qua VietQR".

| Mục | Nội dung |
|---|---|
| Mã use case | UC-10 |
| Tên use case | Mua gói cước qua VietQR |
| Tác nhân chính | Người dùng |
| Tác nhân phụ | SePay |
| Tiền điều kiện | Người dùng đã đăng nhập; thông tin tài khoản nhận tiền và khóa webhook đã được cấu hình. |

: Đặc tả use case "Mua gói cước qua VietQR" {#tab:tB-3}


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

## Đặc tả use case "Yêu cầu trợ lý sinh tài liệu" {#sec:cB-4}

Bảng [[tab:tB-4]] trình bày đặc tả use case "Yêu cầu trợ lý sinh tài liệu".

| Mục | Nội dung |
|---|---|
| Mã use case | UC-12 |
| Tên use case | Yêu cầu trợ lý sinh tài liệu |
| Tác nhân chính | Người dùng gói trả phí |
| Tác nhân phụ | Dịch vụ LLM |
| Tiền điều kiện | Người dùng có quyền xem cuộc họp và gói có tính năng công cụ trợ lý. |

: Đặc tả use case "Yêu cầu trợ lý sinh tài liệu" {#tab:tB-4}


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

## Đặc tả use case "Xem và tạo lại tóm tắt" {#sec:cB-5}

Bảng [[tab:tB-5]] trình bày đặc tả use case "Xem và tạo lại tóm tắt".

| Mục | Nội dung |
|---|---|
| Mã use case | UC-05 |
| Tên use case | Xem và tạo lại tóm tắt |
| Tác nhân chính | Người dùng |
| Tác nhân phụ | Dịch vụ LLM |
| Tiền điều kiện | Cuộc họp đã xử lý xong (UC-03). |

: Đặc tả use case "Xem và tạo lại tóm tắt" {#tab:tB-5}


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

## Đặc tả use case "Quản lý dự án và thành viên" {#sec:cB-6}

Bảng [[tab:tB-6]] trình bày đặc tả use case "Quản lý dự án và thành viên".

| Mục | Nội dung |
|---|---|
| Mã use case | UC-02 |
| Tên use case | Quản lý dự án và thành viên |
| Tác nhân chính | Người dùng (chủ sở hữu dự án) |
| Tác nhân phụ | Biên tập viên, Người xem |
| Tiền điều kiện | Người dùng đã đăng nhập. |

: Đặc tả use case "Quản lý dự án và thành viên" {#tab:tB-6}


**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Mở trang "Dự Án", chọn tạo dự án, nhập tên và mô tả. |
| 2 | Hệ thống | Tạo dự án và tư cách thành viên với vai trò chủ sở hữu cho người tạo; ghi vào nhật ký hoạt động của dự án. |
| 3 | Người dùng | Mời thành viên bằng thư điện tử với vai trò biên tập viên hoặc người xem, hoặc bật liên kết mời để người khác tham gia. |
| 4 | Người dùng | Thêm các cuộc họp mình có quyền sửa vào dự án, hoặc chọn dự án khi tải tệp lên. |
| 5 | Hệ thống | Thành viên của dự án có quyền với các cuộc họp liên kết theo vai trò: chủ sở hữu và biên tập viên sửa được, người xem chỉ xem. |
| 6 | Người dùng | Đổi vai trò hoặc xóa thành viên, chuyển quyền sở hữu, nhân bản, xóa hoặc khôi phục dự án. |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1a | Hệ thống | Tên dự án rỗng hoặc dài quá 255 ký tự: báo lỗi, không tạo dự án. |
| 3a | Hệ thống | Người được mời đã là thành viên: từ chối. |
| 4a | Hệ thống | Người dùng không có quyền sửa cuộc họp hoặc không phải chủ sở hữu hay biên tập viên của dự án: từ chối (403). |
| 6a | Hệ thống | Chủ sở hữu duy nhất rời dự án: từ chối; phải chuyển quyền sở hữu trước. |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Dự án, thành viên, lời mời và liên kết cuộc họp được lưu bền vững; người ngoài dự án không thấy dự án và các cuộc họp của dự án. |

## Đặc tả use case "Xóa, khôi phục và xóa vĩnh viễn bản ghi" {#sec:cB-7}

Bảng [[tab:tB-7]] trình bày đặc tả use case "Xóa, khôi phục và xóa vĩnh viễn bản ghi".

| Mục | Nội dung |
|---|---|
| Mã use case | UC-S07 |
| Tên use case | Xóa, khôi phục và xóa vĩnh viễn bản ghi |
| Tác nhân chính | Người dùng (người tạo cuộc họp) |
| Tiền điều kiện | Người dùng có quyền quản lý cuộc họp. |

: Đặc tả use case "Xóa, khôi phục và xóa vĩnh viễn bản ghi" {#tab:tB-7}


**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Chọn một hoặc nhiều bản ghi trong danh sách, hoặc mở trang bản ghi, và chọn chuyển vào thùng rác. |
| 2 | Hệ thống | Đánh dấu đã xóa kèm thời điểm xóa; bản ghi biến mất khỏi danh sách, dự án và các màn hình khác. |
| 3 | Người dùng | Mở trang "Thùng Rác", tìm kiếm, lọc theo thời gian xóa và chọn các mục cần xử lý. |
| 4 | Người dùng | Khôi phục các mục đã chọn, hoặc xóa vĩnh viễn. |
| 5 | Hệ thống | Khi khôi phục, bản ghi quay lại danh sách; khi xóa vĩnh viễn, xóa dữ liệu cùng tệp ghi âm và tài liệu sinh ra trong kho đối tượng. |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1a | Hệ thống | Mã bản ghi không thuộc người gọi: bị bỏ qua, không tính vào số bản ghi bị tác động. |
| 5a | Hệ thống | Mục ở trong thùng rác quá 30 ngày: tiến trình định kỳ chạy mỗi giờ xóa vĩnh viễn, mục không còn khôi phục được. |
| 5b | Hệ thống | Xóa vĩnh viễn bản ghi chưa ở trong thùng rác: không thực hiện. |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Bản ghi trong thùng rác không còn truy cập được bằng các thao tác thông thường nhưng khôi phục được trong 30 ngày; sau đó dữ liệu bị xóa hẳn. |

## Đặc tả use case "Hoàn tác thay đổi transcript" {#sec:cB-8}

Bảng [[tab:t2-7]] trình bày đặc tả use case "Hoàn tác thay đổi transcript".

| Mục | Nội dung |
|---|---|
| Mã use case | UC-11 |
| Tên use case | Hoàn tác thay đổi transcript |
| Tác nhân chính | Người dùng có quyền sửa |
| Tiền điều kiện | Transcript có ít nhất một lần thay đổi. |

: Đặc tả use case "Hoàn tác thay đổi transcript" {#tab:t2-7}


**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Mở ngăn "Lịch sử thay đổi". |
| 2 | Hệ thống | Hiển thị danh sách lần thay đổi: tác nhân (người dùng hoặc trợ lý), tóm tắt, thời điểm. |
| 3 | Người dùng | Mở một mục để xem trạng thái trước và sau của từng đoạn, nhấn "Hoàn tác". |
| 4 | Hệ thống | Kiểm tra lần thay đổi chưa bị hoàn tác và không có lần sửa muộn hơn chạm vào cùng đoạn. |
| 5 | Hệ thống | Áp dụng phép nghịch đảo thành một lần thay đổi mới, tăng phiên bản transcript, đánh dấu tóm tắt và chỉ mục là cũ. |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 4a | Hệ thống | Đã hoàn tác trước đó: báo lỗi (`ALREADY_REVERTED`, 409). |
| 4b | Hệ thống | Có lần sửa muộn hơn chạm cùng đoạn: báo lỗi (`TRANSCRIPT_REVERT_CONFLICT`, 409). |
| 4c | Hệ thống | Người gọi chỉ có quyền xem: từ chối (403). |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Văn bản trở về đúng trạng thái trước lần thay đổi; lịch sử vẫn đầy đủ, có thêm một bản ghi hoàn tác. |

## Đặc tả use case "Xuất biên bản" {#sec:cB-9}

Bảng [[tab:t2-8]] trình bày đặc tả use case "Xuất biên bản".

| Mục | Nội dung |
|---|---|
| Mã use case | UC-07 |
| Tên use case | Xuất biên bản |
| Tác nhân chính | Người dùng, Khách |
| Tiền điều kiện | Người gọi có quyền xem cuộc họp. |

: Đặc tả use case "Xuất biên bản" {#tab:t2-8}


**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Chọn định dạng TXT, SRT, VTT, JSON hoặc DOCX. |
| 2 | Hệ thống | Kiểm tra định dạng nằm trong gói của chủ cuộc họp. |
| 3 | Hệ thống | Đọc transcript, tóm tắt và đầu việc một lần, chọn bộ kết xuất tương ứng với định dạng. |
| 4 | Hệ thống | Trả tệp đính kèm, tên tệp tiếng Việt được mã hóa theo RFC 8187 [@rfc8187]. |
| 5 | Người dùng | Trình duyệt tải tệp về máy. |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 2a | Hệ thống | Định dạng không có trong gói (gói Free chỉ có TXT, JSON): báo lỗi (`PLAN_FEATURE_REQUIRED`, 402). |
| 2b | Hệ thống | Định dạng không được hỗ trợ: báo lỗi (`UNSUPPORTED_EXPORT_FORMAT`, 422). |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Người dùng có tệp biên bản mở được bằng phần mềm tương ứng. |

