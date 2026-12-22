# ĐẶC TẢ USE CASE

Phụ lục này bổ sung cho Chương [[chapter:Related_works]] danh mục use case con, ba biểu đồ phân rã còn lại và đặc tả tám use case theo cùng khuôn mẫu. Use case giám sát vận hành (UC-14) chỉ gồm kiểm tra trạng thái dịch vụ và nhật ký nên không được đặc tả riêng.

## Danh mục use case con {#sec:cB-0}

Bảng [[tab:uc-con]] liệt kê các use case con, được đối chiếu với API và giao diện của hệ thống, cùng vị trí của bảng đặc tả.

| Use case tổng quát | Use case con | Đặc tả |
|---|---|---|
| Quản lý tài khoản (UC-01) | Đăng ký; xác minh email; đăng nhập; đăng nhập bằng Google; đặt lại mật khẩu; đổi mật khẩu; cập nhật hồ sơ và ảnh đại diện; đổi email; xem lịch sử đăng nhập; thu hồi phiên trên thiết bị; kết nối Google Calendar; xóa tài khoản | Bảng [[tab:tB-1]] |
| Quản lý dự án và thành viên (UC-02) | Tạo và cập nhật dự án; mời thành viên qua thư; mời bằng liên kết; tham gia dự án; đổi vai trò; xóa thành viên; chuyển quyền sở hữu; rời dự án; thêm, gỡ cuộc họp; xem hoạt động và đầu việc; nhân bản; xóa và khôi phục dự án | Bảng [[tab:tB-2]] |
| Chuẩn bị và lên lịch cuộc họp (UC-03) | Tạo cuộc họp ngay; lên lịch; mời người tham dự; soạn chương trình họp; xem tóm lược trước cuộc họp; đưa chủ đề gợi ý vào chương trình; hủy cuộc họp | Bảng [[tab:tB-3]] |
| Tham gia phòng họp và ghi âm theo lượt (UC-04) | Vào phòng bằng mã; chờ ở phòng chờ; duyệt, từ chối người tham dự; bắt đầu, kết thúc cuộc họp; đồng ý ghi âm; ghi âm theo lượt; xin lượt; chuyển, thu hồi lượt; theo dõi bản nháp; trò chuyện; ghi chú chung; đánh dấu đoạn | Bảng [[tab:uc04]] |
| Tải lên và xử lý tệp ghi âm (UC-05) | Tải lên tệp; theo dõi tiến độ; xử lý lại; sinh lại tóm tắt | Bảng [[tab:uc05]] |
| Biên tập transcript (UC-06) | Nghe lại âm thanh; sửa, tách, gộp, xóa đoạn; đổi tên người nói; che nội dung nhạy cảm; xem lịch sử thay đổi; hoàn tác | Bảng [[tab:uc06]] |
| Hỏi đáp với trợ lý AI có trích dẫn (UC-07) | Hỏi trong một cuộc họp; hỏi trong phòng họp; hỏi trên cả thư viện; dùng công thức có sẵn; nghe đoạn được trích dẫn; chia sẻ câu trả lời; xem, bỏ qua thẻ gợi ý; quản lý hội thoại | Bảng [[tab:uc07]] |
| Yêu cầu trợ lý thao tác và duyệt đề xuất (UC-08) | Yêu cầu thao tác; xem bản so sánh; sửa đề xuất; duyệt; từ chối | Bảng [[tab:uc08]] |
| Sinh và xuất tài liệu (UC-09) | Xuất transcript và biên bản; sinh tài liệu từ mẫu; soạn tài liệu bằng trợ lý; tải, xóa tài liệu đã sinh | Bảng [[tab:tB-4]] |
| Quản lý và chuyển giao đầu việc (UC-10) | Tạo đầu việc; xác nhận, sửa đầu việc; gửi cho người phụ trách; xem việc của tôi; cập nhật trạng thái; gửi thư tổng kết | Bảng [[tab:tB-5]] |
| Tìm kiếm liên cuộc họp (UC-11) | Tìm kiếm; lọc kết quả; xem cuộc họp liên quan; áp dụng thẻ gợi ý | Bảng [[tab:tB-6]] |
| Chia sẻ, xóa và khôi phục cuộc họp (UC-12) | Tạo, thu hồi liên kết chia sẻ; chuyển vào thùng rác; khôi phục; xóa vĩnh viễn | Bảng [[tab:tB-7]] |
| Mua gói cước qua VietQR (UC-13) | Xem bảng giá; xem gói và hạn mức; tạo đơn và thanh toán; theo dõi trạng thái đơn | Bảng [[tab:tB-8]] |
| Giám sát vận hành (UC-14) | Kiểm tra trạng thái dịch vụ; xem nhật ký | Không có |

: Danh mục use case con {#tab:uc-con}

## Biểu đồ use case phân rã bổ sung {#sec:cB-9}

### Biểu đồ phân rã "Khai thác kết quả cuộc họp" {#sec:cB-9-1}

Hình [[fig:uc-khai-thac]] phân rã UC-09 đến UC-12. Người dùng tìm kiếm cùng lúc trên cuộc họp, đoạn hội thoại và đầu việc, có thể lọc theo thời gian, người, dự án và thẻ. Đầu việc do AI tách ra được xác nhận rồi gửi cho người phụ trách qua thư hoặc Google Calendar. Người dùng cũng sinh tài liệu, chia sẻ bằng liên kết, xóa và khôi phục cuộc họp.

![Biểu đồ use case phân rã "Khai thác kết quả cuộc họp"](Hinhve/so-do/uc-khai-thac.png){#fig:uc-khai-thac width=0.76}

### Biểu đồ phân rã "Tài khoản và gói cước" {#sec:cB-9-2}

Hình [[fig:uc-tai-khoan]] phân rã UC-01 và UC-13. Đăng ký và xóa tài khoản đều cần mã gửi qua thư. Khi mua gói, hệ thống tạo mã VietQR, đối chiếu thông báo giao dịch từ SePay rồi mới kích hoạt.

![Biểu đồ use case phân rã "Tài khoản và gói cước"](Hinhve/so-do/uc-tai-khoan.png){#fig:uc-tai-khoan width=0.76}

### Biểu đồ phân rã "Dự án và thành viên" {#sec:cB-9-3}

Hình [[fig:uc-du-an]] phân rã UC-02. Chủ sở hữu có thêm quyền đổi vai trò, chuyển quyền sở hữu và xóa dự án; mời thành viên cần vai trò chủ sở hữu hoặc biên tập viên. Nhân bản chỉ sao chép các cuộc họp mà người thực hiện có quyền sửa, không sao chép thành viên.

![Biểu đồ use case phân rã "Dự án và thành viên"](Hinhve/so-do/uc-du-an.png){#fig:uc-du-an width=0.60}

## Đặc tả use case "Quản lý tài khoản" {#sec:cB-1}

Bảng [[tab:tB-1]] đặc tả việc đăng ký, đăng nhập và quản lý phiên.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Tên, mã | | Quản lý tài khoản (UC-01) |
| Tác nhân | | Khách, Người dùng, Google |
| Tiền điều kiện | | Đăng ký: email chưa tồn tại. Đăng nhập: tài khoản đang hoạt động. |
| **Luồng chính** | | |
| 1 | Khách | Nhập họ tên, email và mật khẩu để đăng ký, hoặc email và mật khẩu để đăng nhập. |
| 2 | Hệ thống | Kiểm tra dữ liệu; khi đăng ký thì băm mật khẩu và gán gói Free. |
| 3 | Hệ thống | Tạo phiên gắn với thiết bị, ghi lịch sử đăng nhập, cấp access token 60 phút và refresh token 30 ngày. |
| 4 | Người dùng | Yêu cầu mã xác minh email và nhập mã 6 số nhận qua thư. |
| 5 | Hệ thống | Đánh dấu email đã xác minh, mở các chức năng chia sẻ, mời thành viên và mua gói. |
| **Luồng thay thế** | | |
| 1a | Khách | Chọn đăng nhập bằng Google: hệ thống chuyển hướng theo OAuth 2.0 kèm PKCE, nhận hồ sơ rồi tạo hoặc liên kết tài khoản. |
| 1b | Khách | Quên mật khẩu: nhận mã qua thư, xác minh mã rồi đặt mật khẩu mới; các phiên cũ bị thu hồi. |
| 2a | Hệ thống | Email đã đăng ký (`EMAIL_ALREADY_REGISTERED`, 409) hoặc sai thông tin (`INVALID_CREDENTIALS`, 401). |
| 2b | Hệ thống | Quá 10 lần đăng nhập mỗi phút: tạm từ chối (429). |
| 3a | Hệ thống | Refresh token đã dùng được gửi lại: thu hồi cả chuỗi token (`REFRESH_TOKEN_REUSED`). |
| 4a | Hệ thống | Mã sai hoặc quá 10 phút (`OTP_INVALID`); sai quá 5 lần (`OTP_TOO_MANY_ATTEMPTS`); xin lại trước 60 giây (`OTP_RESEND_COOLDOWN`). |
| 5a | Người dùng | Đổi email: nhập mã gửi tới địa chỉ mới rồi hệ thống mới cập nhật. |
| 5b | Người dùng | Xóa tài khoản: nhập mã qua thư cùng mật khẩu (hoặc email nếu chỉ dùng Google); bị từ chối khi còn sở hữu dự án có thành viên khác. |
| Hậu điều kiện | | Người dùng có phiên hợp lệ, xem và thu hồi được từng thiết bị đang đăng nhập. |

: Đặc tả use case "Quản lý tài khoản" {#tab:tB-1}

## Đặc tả use case "Quản lý dự án và thành viên" {#sec:cB-2}

Bảng [[tab:tB-2]] đặc tả việc tổ chức cuộc họp theo dự án.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Tên, mã | | Quản lý dự án và thành viên (UC-02) |
| Tác nhân | | Người dùng, Chủ sở hữu dự án |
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

: Đặc tả use case "Quản lý dự án và thành viên" {#tab:tB-2}

## Đặc tả use case "Chuẩn bị và lên lịch cuộc họp" {#sec:cB-3}

Bảng [[tab:tB-3]] đặc tả các bước trước cuộc họp.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Tên, mã | | Chuẩn bị và lên lịch cuộc họp (UC-03) |
| Tác nhân | | Chủ trì cuộc họp, Người dùng, Google Calendar |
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

: Đặc tả use case "Chuẩn bị và lên lịch cuộc họp" {#tab:tB-3}

## Đặc tả use case "Sinh và xuất tài liệu" {#sec:cB-4}

Bảng [[tab:tB-4]] đặc tả việc lấy kết quả cuộc họp ra thành tệp.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Tên, mã | | Sinh và xuất tài liệu (UC-09) |
| Tác nhân | | Người dùng, Khách, Dịch vụ LLM |
| Tiền điều kiện | | Người gọi có quyền xem; cuộc họp đã có transcript. |
| **Luồng chính** | | |
| 1 | Người dùng | Chọn định dạng xuất, hoặc yêu cầu trợ lý, ví dụ "soạn biên bản dạng Word". |
| 2 | Hệ thống | Kiểm tra định dạng thuộc gói của chủ cuộc họp. |
| 3 | Hệ thống | Dựng tệp từ transcript, tóm tắt, quyết định và đầu việc, áp dụng che nội dung nhạy cảm. |
| 4 | Hệ thống | Trả tệp, hoặc lưu tài liệu do trợ lý soạn kèm phiên bản transcript nguồn. |
| 5 | Người dùng | Tải tài liệu về. |
| **Luồng thay thế** | | |
| 2a | Hệ thống | Gói không có định dạng này (`PLAN_FEATURE_REQUIRED`, 402). |
| 2b | Hệ thống | Định dạng không được hỗ trợ (`UNSUPPORTED_EXPORT_FORMAT`, 422). |
| 5a | Hệ thống | Có nội dung bị che sau khi tài liệu được tạo: không cho tải bản cũ (`ARTIFACT_REDACTION_STALE`). |
| Hậu điều kiện | | Tài liệu là dữ liệu dẫn xuất, không làm thay đổi cuộc họp. |

: Đặc tả use case "Sinh và xuất tài liệu" {#tab:tB-4}

## Đặc tả use case "Quản lý và chuyển giao đầu việc" {#sec:cB-5}

Bảng [[tab:tB-5]] đặc tả đường đi của đầu việc từ cuộc họp tới người phụ trách.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Tên, mã | | Quản lý và chuyển giao đầu việc (UC-10) |
| Tác nhân | | Người dùng, Dịch vụ thư điện tử, Google Calendar |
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

: Đặc tả use case "Quản lý và chuyển giao đầu việc" {#tab:tB-5}

## Đặc tả use case "Tìm kiếm liên cuộc họp" {#sec:cB-6}

Bảng [[tab:tB-6]] đặc tả việc tìm lại thông tin trong toàn bộ thư viện.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Tên, mã | | Tìm kiếm liên cuộc họp (UC-11) |
| Tác nhân | | Người dùng |
| Tiền điều kiện | | Người dùng đã đăng nhập. |
| **Luồng chính** | | |
| 1 | Người dùng | Mở ô tìm kiếm và nhập từ khóa, có thể không dấu hoặc kèm tên người, khoảng thời gian. |
| 2 | Hệ thống | Tách bộ lọc khỏi từ khóa, tìm đồng thời trên cuộc họp, đoạn hội thoại và đầu việc mà người dùng được xem. |
| 3 | Hệ thống | Hợp nhất thứ hạng, trả kết quả theo nhóm với phần khớp được tô nổi bật. |
| 4 | Người dùng | Chọn kết quả để mở đúng cuộc họp, đúng đoạn. |
| **Luồng thay thế** | | |
| 2a | Hệ thống | Dịch vụ embedding lỗi: chỉ dùng tìm kiếm từ vựng. |
| 3a | Hệ thống | Không có kết quả: hiển thị trạng thái trống. |
| Hậu điều kiện | | Không có kết quả nào thuộc cuộc họp ngoài quyền của người dùng. |

: Đặc tả use case "Tìm kiếm liên cuộc họp" {#tab:tB-6}

## Đặc tả use case "Chia sẻ, xóa và khôi phục cuộc họp" {#sec:cB-7}

Bảng [[tab:tB-7]] đặc tả các thao tác quản lý cuộc họp.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Tên, mã | | Chia sẻ, xóa và khôi phục cuộc họp (UC-12) |
| Tác nhân | | Người dùng, Khách |
| Tiền điều kiện | | Người dùng có quyền quản lý cuộc họp; muốn chia sẻ thì email đã xác minh. |
| **Luồng chính** | | |
| 1 | Người dùng | Tạo liên kết chia sẻ với quyền xem hoặc sửa. |
| 2 | Hệ thống | Sinh token ngẫu nhiên, chỉ lưu băm của token và trả đường dẫn một lần. |
| 3 | Khách | Mở đường dẫn, xem nội dung và hỏi đáp trong phạm vi quyền của liên kết. |
| 4 | Người dùng | Thu hồi liên kết khi không cần nữa. |
| 5 | Người dùng | Chuyển cuộc họp vào thùng rác; khôi phục hoặc xóa vĩnh viễn từ trang "Thùng rác". |
| **Luồng thay thế** | | |
| 3a | Hệ thống | Token sai, đã thu hồi hoặc hết hạn: từ chối (`MEETING_FORBIDDEN`, 403). |
| 3b | Hệ thống | Khách có quyền xem gọi thao tác sửa: từ chối (403). |
| 5a | Hệ thống | Cuộc họp ở thùng rác quá 30 ngày: tiến trình định kỳ xóa vĩnh viễn cả tệp âm thanh. |
| Hậu điều kiện | | Cuộc họp trong thùng rác không truy cập được bằng thao tác thông thường. |

: Đặc tả use case "Chia sẻ, xóa và khôi phục cuộc họp" {#tab:tB-7}

## Đặc tả use case "Mua gói cước qua VietQR" {#sec:cB-8}

Bảng [[tab:tB-8]] đặc tả việc nâng gói bằng chuyển khoản.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Tên, mã | | Mua gói cước qua VietQR (UC-13) |
| Tác nhân | | Người dùng, SePay |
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

: Đặc tả use case "Mua gói cước qua VietQR" {#tab:tB-8}
