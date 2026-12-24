# KHẢO SÁT VÀ PHÂN TÍCH YÊU CẦU

Chương này khảo sát các công cụ hỗ trợ cuộc họp đang được dùng phổ biến, so sánh cách làm biên bản thủ công với quy trình khi có hệ thống, từ đó xác định các chức năng cần xây dựng. Chức năng được mô tả bằng biểu đồ use case và biểu đồ hoạt động theo UML 2.5.1 [@uml], sau đó đặc tả theo khuôn mẫu của Cockburn [@cockburn].

## Khảo sát các công cụ liên quan {#sec:c2-1}

Phần khảo sát xem xét ba công cụ là Microsoft Teams, Fireflies.ai và Otter.ai, dựa trên trang hướng dẫn sử dụng công khai của từng hãng. Teams đại diện cho nhóm nền tảng họp có sẵn tính năng AI, hai công cụ còn lại đại diện cho nhóm dịch vụ ghi chú độc lập.

Microsoft Teams đặt phần tổng kết ngay trong cuộc họp đã lên lịch. Sau buổi họp, người dùng mở mục Recap để xem bản ghi hình, transcript, ghi chú do AI viết và các việc cần làm; bản ghi được chia theo chủ đề và theo người nói [@teams]. Lịch, danh sách người dự và kết quả nằm cùng một nơi nên người dùng không phải nhập lại thông tin. Đổi lại, cuộc họp phải diễn ra trên Teams và được bật transcript, phần ghi chú AI cần giấy phép Teams Premium hoặc Microsoft Copilot. Danh sách ngôn ngữ trên trang hướng dẫn này cũng chưa có tiếng Việt.

Fireflies.ai đưa một bot vào phòng họp trực tuyến để ghi âm, hoặc nhận tệp ghi âm do người dùng tải lên. Kết quả gồm transcript, tóm tắt và đầu việc nằm trên cùng một trang; người dùng sửa được transcript và hỏi trợ lý AskFred về nội dung đã họp [@fireflies-notepad]. Công cụ này hỗ trợ tiếng Việt [@fireflies]. Cách dùng bot phù hợp với họp trực tuyến, còn khi cả nhóm ngồi chung một phòng thì phải có người tự ghi âm rồi tải tệp lên.

Otter.ai ghi âm trực tiếp trên điện thoại hoặc trình duyệt và hiện chữ trong lúc nói, nên dùng được cả khi họp trực tiếp. Trợ lý của Otter trả lời câu hỏi dựa trên các cuộc họp đã lưu [@otter-chat]. Tiếng Việt đã có trong danh sách ngôn ngữ, nhưng người dùng phải chọn trước khi ghi [@otter]. Người dùng sửa được transcript sau khi xử lý xong, còn bản tóm tắt phải tự yêu cầu tạo lại thì mới khớp với nội dung vừa sửa.

Bảng [[tab:so-sanh]] đối chiếu ba công cụ với hướng thiết kế của Meeting Voice Assistant theo năm tiêu chí.

| Tiêu chí | Microsoft Teams | Fireflies.ai | Otter.ai | Hướng thiết kế của đồ án |
|---|---|---|---|---|
| Nguồn âm thanh | Cuộc họp trên Teams | Bot vào họp trực tuyến; tải tệp lên | Ghi trực tiếp; bot vào họp trực tuyến; tải tệp lên | Các thành viên thay nhau ghi trong phòng họp; tải tệp lên |
| Tiếng Việt | Chưa có trong danh sách ngôn ngữ của trang hướng dẫn | Có | Có, chọn trước khi ghi | Có [@gladia-lang], giao diện mặc định cũng là tiếng Việt |
| Sửa transcript | Trang hướng dẫn không nêu | Sửa trực tiếp, tìm và thay thế, hoàn tác khi đang sửa | Người có quyền cộng tác được sửa | Lưu lịch sử từng lần sửa, hoàn tác được, báo khi hai người sửa trùng nhau |
| Hỏi đáp bằng AI | Qua Copilot, cần giấy phép | Trợ lý AskFred | Hỏi trên các cuộc họp đã lưu | Hỏi trong phòng họp, trong một hoặc nhiều cuộc họp; câu trả lời kèm trích dẫn nghe lại được |
| Triển khai | Dịch vụ của Microsoft | Dịch vụ của Fireflies | Dịch vụ của Otter | Tự triển khai trên máy chủ riêng; chỉ gọi dịch vụ ngoài để phiên âm và sinh văn bản |

: Đối chiếu các công cụ hỗ trợ cuộc họp với hướng thiết kế của đồ án (truy cập ngày 24/12/2026) {#tab:so-sanh}

Các công cụ trên đã làm tốt việc ghi chép và tóm tắt, nên đồ án không đặt mục tiêu thay thế chúng. Phần đồ án tập trung là cuộc họp tiếng Việt của nhóm ngồi cùng nhau, việc sửa transcript có kiểm soát khi nhiều người cùng làm, và một trợ lý AI chỉ thay đổi dữ liệu khi người dùng đã duyệt.

## Quy trình nghiệp vụ trước và sau khi áp dụng hệ thống {#sec:c2-5}

### Cách làm thủ công {#sec:c2-5-1}

Khi chưa có hệ thống, chủ trì thường gửi lịch họp qua thư hoặc nhóm chat rồi nhờ một thành viên làm thư ký. Thư ký vừa dự họp vừa ghi ý chính, đồng thời dùng điện thoại ghi âm để phòng khi sót. Sau buổi họp, thư ký nghe lại bản ghi, soạn biên bản và gửi vào nhóm chat; mỗi người tự nhớ phần việc của mình. Bảng [[tab:kho-khan]] liệt kê những chỗ dễ hỏng của cách làm này và use case tương ứng trong hệ thống.

| Bước | Khó khăn khi làm thủ công | Cách hệ thống xử lý | Use case |
|---|---|---|---|
| Chuẩn bị | Lịch, nội dung cần bàn và danh sách người dự nằm ở nhiều nơi | Lên lịch, mời người và soạn chương trình họp trên cùng một trang | UC-04 |
| Trong lúc họp | Thư ký khó vừa nghe vừa ghi; người vào muộn không biết đã bàn gì | Các thành viên thay nhau ghi âm, cả phòng xem bản nháp và hỏi được trợ lý | UC-05, UC-06, UC-16 |
| Soạn biên bản | Phải nghe lại từ đầu, dễ ghi nhầm người nói | Tự động phiên âm, tách người nói, tóm tắt và nêu đầu việc | UC-06, UC-14 |
| Sửa biên bản | Nhiều bản sao, không rõ ai đã sửa gì | Sửa trên một bản chung, có lịch sử và hoàn tác | UC-15, UC-17 |
| Theo dõi việc | Việc được giao trôi trong nhóm chat | Mỗi đầu việc có người phụ trách và hạn, cần được xác nhận | UC-07 |
| Tra cứu | Phải nhớ đúng buổi họp rồi tua lại bản ghi | Tìm kiếm và hỏi đáp trên nhiều cuộc họp, mở lại đúng đoạn âm thanh | UC-12, UC-16 |

: Khó khăn của cách làm thủ công và use case tương ứng {#tab:kho-khan}

### Quy trình khi có hệ thống {#sec:c2-2-7}

Hình [[fig:act-cuoc-hop]] mô tả một cuộc họp từ lúc lên lịch đến khi gửi tổng kết. Chủ trì lên lịch, hệ thống gửi thư mời kèm mã tham gia. Người được mời nhập mã để vào phòng, người chưa được mời phải chờ chủ trì duyệt. Khi cuộc họp bắt đầu, mỗi thời điểm chỉ có một người ghi âm, những người khác cùng xem bản nháp. Chủ trì kết thúc cuộc họp thì hệ thống ghép âm thanh thành một tệp rồi phiên âm, tóm tắt và tách đầu việc. Nhóm đọc lại, sửa chỗ sai; chủ trì xác nhận đầu việc và gửi tổng kết. Nếu âm thanh được thu bằng thiết bị khác, người dùng tải tệp lên và quy trình bắt đầu từ bước phiên âm.

![Biểu đồ hoạt động quy trình vòng đời một cuộc họp](Hinhve/so-do/act-cuoc-hop.png){#fig:act-cuoc-hop width=1.00 height=0.80}

Hình [[fig:act-duyet-de-xuat]] mô tả những gì xảy ra khi người dùng nhờ trợ lý sửa dữ liệu. Trợ lý gửi danh sách thao tác, hệ thống kiểm tra rồi hiển thị bản so sánh trước và sau. Người dùng bấm duyệt thì thay đổi mới được áp dụng.

![Biểu đồ hoạt động quy trình thao tác có sự hỗ trợ của trợ lý](Hinhve/so-do/act-duyet-de-xuat.png){#fig:act-duyet-de-xuat width=0.88}

### Các tình huống ngoại lệ {#sec:c2-5-3}

Ngoài luồng thông thường, quy trình còn phải xử lý được những tình huống hay gặp khi họp thật. Người đang ghi bị mất mạng thì trình duyệt giữ lại phần âm thanh chưa gửi và gửi bù khi có mạng; nếu mất kết nối quá lâu, hệ thống đóng lượt để người khác ghi tiếp. Dịch vụ phiên âm gặp lỗi thì tệp ghi âm vẫn được giữ để xử lý lại. Hai người cùng sửa một transcript thì người lưu sau được báo để tải bản mới, không ghi đè lên bản của người trước. Đề xuất của trợ lý đã quá hạn, hoặc nội dung vừa bị người khác sửa, thì không áp dụng được nữa. Các tình huống này được đưa vào luồng thay thế của phần đặc tả ở Mục [[sec:c2-3]].

## Tác nhân và use case {#sec:c2-2}

Từ quy trình trên, hệ thống cần các chức năng cho cả ba giai đoạn trước, trong và sau cuộc họp. Ngoài ra còn có nhóm chức năng về tài khoản, dự án và gói cước; gói cước dùng để giới hạn mức sử dụng vì mỗi lần phiên âm và gọi mô hình đều tốn phí.

### Tác nhân và biểu đồ use case tổng quát {#sec:c2-2-1}

Bảng [[tab:tac-nhan]] nêu vai trò của từng tác nhân con người. Trợ lý AI nằm trong hệ thống và làm việc thay cho người gửi yêu cầu nên không phải là tác nhân.

| Tác nhân | Vai trò |
|---|---|
| Khách | Người chưa đăng nhập. Khách đăng ký, đăng nhập, hoặc mở cuộc họp bằng liên kết chia sẻ để xem, hỏi đáp và xuất biên bản; được biên tập transcript nếu liên kết có quyền sửa. |
| Người dùng | Người đã đăng ký. Với mỗi cuộc họp, người dùng là thành viên hoặc người xem; với mỗi dự án, là chủ sở hữu, biên tập viên hoặc người xem. |
| Chủ trì cuộc họp | Người dùng tạo cuộc họp hoặc được trao vai trò chủ trì, có quyền điều hành phòng họp. |
| Người dùng gói trả phí | Người dùng gói Pro hoặc Business, được dùng thêm các công cụ thao tác của trợ lý. |

: Các tác nhân là con người {#tab:tac-nhan}

Hình [[fig:uc-tong-quat]] trình bày 17 use case của hệ thống, đánh mã từ UC-01 đến UC-17. Bên trái là bốn tác nhân con người, trong đó Chủ trì cuộc họp và Người dùng gói trả phí kế thừa mọi use case của Người dùng. Bên phải là các hệ thống ngoài gồm máy chủ thư, Google, SePay, Gladia và dịch vụ LLM.

![Biểu đồ use case tổng quát](Hinhve/so-do/uc-tong-quat.png){#fig:uc-tong-quat width=1.00 height=0.755}

Bảng [[tab:uc-ds]] liệt kê các use case cùng vị trí biểu đồ phân rã và bảng đặc tả. Mã và tên trong bảng được dùng thống nhất trong toàn bộ báo cáo.

| Mã | Tên use case | Tác nhân chính | Phân rã | Đặc tả |
|---|---|---|---|---|
| UC-01 | Đăng ký tài khoản | Khách | Hình [[fig:uc-tai-khoan]] | Bảng [[tab:uc01]] |
| UC-02 | Đăng nhập | Khách | Hình [[fig:uc-tai-khoan]] | Bảng [[tab:uc02]] |
| UC-03 | Xem cuộc họp được chia sẻ | Khách | Hình [[fig:uc-khai-thac]] | Bảng [[tab:uc03]] |
| UC-04 | Lên lịch cuộc họp | Chủ trì cuộc họp | Hình [[fig:uc-cuoc-hop]] | Bảng [[tab:uc04]] |
| UC-05 | Điều hành phòng họp | Chủ trì cuộc họp | Hình [[fig:uc-cuoc-hop]] | Bảng [[tab:uc05]] |
| UC-06 | Tham gia phòng họp và ghi âm | Người dùng | Hình [[fig:uc-cuoc-hop]] | Bảng [[tab:uc06]] |
| UC-07 | Quản lý đầu việc | Người dùng | Hình [[fig:uc-khai-thac]] | Bảng [[tab:uc07]] |
| UC-08 | Quản lý dự án | Người dùng | Hình [[fig:uc-du-an]] | Bảng [[tab:uc08]] |
| UC-09 | Quản lý tài khoản | Người dùng | Hình [[fig:uc-tai-khoan]] | Bảng [[tab:uc09]] |
| UC-10 | Mua gói cước | Người dùng | Hình [[fig:uc-tai-khoan]] | Bảng [[tab:uc10]] |
| UC-11 | Chia sẻ cuộc họp | Người dùng | Hình [[fig:uc-khai-thac]] | Bảng [[tab:uc11]] |
| UC-12 | Tìm kiếm cuộc họp | Người dùng | Hình [[fig:uc-khai-thac]] | Bảng [[tab:uc12]] |
| UC-13 | Xuất tài liệu | Người dùng | Hình [[fig:uc-khai-thac]] | Bảng [[tab:uc13]] |
| UC-14 | Tải lên tệp ghi âm | Người dùng | Hình [[fig:uc-ban-ghi]] | Bảng [[tab:uc14]] |
| UC-15 | Biên tập transcript | Người dùng | Hình [[fig:uc-ban-ghi]] | Bảng [[tab:uc15]] |
| UC-16 | Hỏi đáp với trợ lý AI | Người dùng | Hình [[fig:uc-tro-ly]] | Bảng [[tab:uc16]] |
| UC-17 | Yêu cầu trợ lý thao tác | Người dùng gói trả phí | Hình [[fig:uc-tro-ly]] | Bảng [[tab:uc17]] |

: Danh sách use case của hệ thống {#tab:uc-ds}

### Phân rã UC-04, UC-05 và UC-06 {#sec:c2-2-2}

Hình [[fig:uc-cuoc-hop]] phân rã ba use case "Lên lịch cuộc họp", "Điều hành phòng họp" và "Tham gia phòng họp và ghi âm". Khi lên lịch, chủ trì có thể mời người qua thư hoặc Google Calendar và soạn chương trình họp. Trong phòng họp, chủ trì bắt đầu và kết thúc cuộc họp, duyệt người chưa được mời và chuyển lượt ghi. Người tham gia ghi âm khi đến lượt, trò chuyện và ghi chú chung.

![Biểu đồ use case phân rã UC-04, UC-05 và UC-06](Hinhve/so-do/uc-cuoc-hop.png){#fig:uc-cuoc-hop width=0.88}

### Phân rã UC-14 và UC-15 {#sec:c2-2-3}

Hình [[fig:uc-ban-ghi]] phân rã hai use case "Tải lên tệp ghi âm" và "Biên tập transcript". Tệp tải lên luôn được phiên âm và tóm tắt; nếu lỗi, người dùng yêu cầu xử lý lại. Khi đã có transcript, người dùng sửa nội dung từng đoạn, đổi tên người nói, che nội dung nhạy cảm và hoàn tác nếu sửa nhầm.

![Biểu đồ use case phân rã UC-14 và UC-15](Hinhve/so-do/uc-ban-ghi.png){#fig:uc-ban-ghi width=0.88}

### Phân rã UC-16 và UC-17 {#sec:c2-2-4}

Hình [[fig:uc-tro-ly]] phân rã hai use case "Hỏi đáp với trợ lý AI" và "Yêu cầu trợ lý thao tác". Việc hỏi đáp có ba trường hợp: hỏi ngay trong phòng đang họp, hỏi trong một cuộc họp đã xong hoặc hỏi trên nhiều cuộc họp. Người dùng gói trả phí còn yêu cầu được trợ lý sửa transcript, giao việc hay soạn thư và tài liệu, nhưng luôn phải duyệt đề xuất thì thay đổi mới được áp dụng.

![Biểu đồ use case phân rã UC-16 và UC-17](Hinhve/so-do/uc-tro-ly.png){#fig:uc-tro-ly width=0.94}

## Đặc tả chức năng {#sec:c2-3}

Mục này đặc tả năm use case trọng tâm: UC-06 và từ UC-14 đến UC-17. Bước thay thế mang số của bước chính mà nó rẽ nhánh, mã trong ngoặc là mã lỗi API.

### Đặc tả UC-06 "Tham gia phòng họp và ghi âm" {#sec:c2-3-1}

Ở use case này (Bảng [[tab:uc06]]), nhiều người nối tiếp nhau ghi cùng một cuộc họp, nên khi chuyển lượt không được để mất hoặc chồng âm thanh.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-06: Tham gia phòng họp và ghi âm |
| Tác nhân | | Người dùng |
| Tiền điều kiện | | Người dùng đã đăng nhập, có mã tham gia; trình duyệt có micro và chạy trên HTTPS hoặc `localhost`. |
| **Luồng chính** | | |
| 1 | Người dùng | Nhập mã tham gia 8 ký tự hoặc mở liên kết trong thư mời. |
| 2 | Hệ thống | Xác định người dùng đã được mời hoặc thuộc dự án của cuộc họp, chuyển trạng thái tham dự sang `joined`, mở phòng họp. |
| 3 | Người dùng | Khi cuộc họp đã bắt đầu, đồng ý ghi âm và mở lượt ghi, hoặc xin lượt nếu có người đang ghi. |
| 4 | Hệ thống | Nhận các khung âm thanh có số thứ tự, lưu từng phần 5 giây rồi xác nhận; phát bản nháp cho cả phòng. |
| 5 | Người dùng | Trò chuyện, ghi chú hoặc hỏi trợ lý trong khi theo dõi bản nháp. |
| 6 | Người dùng | Người đang ghi chuyển lượt cho người kế tiếp. |
| 7 | Hệ thống | Đóng lượt cũ, mở lượt mới trong một transaction, báo cho cả phòng; người mới ghi tiếp từ khung kế tiếp. |
| **Luồng thay thế** | | |
| 1a | Hệ thống | Nhập sai mã quá 10 lần mỗi phút: tạm khóa (429). |
| 2a | Hệ thống | Người chưa được mời: đưa vào phòng chờ để chủ trì duyệt. Người bị từ chối không vào lại được. |
| 3a | Hệ thống | Đã có lượt đang mở: từ chối mở lượt thứ hai (`TURN_ALREADY_OPEN`, 409). |
| 3b | Hệ thống | Người chỉ có quyền xem: không được ghi (`CANNOT_RECORD`, 403). |
| 3c | Hệ thống | Người ghi chưa đồng ý ghi âm: không mở lượt và không nhận âm thanh. |
| 4a | Hệ thống | Mất mạng: trình duyệt giữ khung chưa xác nhận, nối lại và gửi bù. |
| 4b | Hệ thống | Nhận dạng cục bộ quá tải: tiếp tục ghi, báo không có bản nháp. |
| 4c | Hệ thống | Người ghi mất kết nối quá 90 giây: tự đóng lượt (`timeout`). Hết hạn mức: dừng ghi. |
| Hậu điều kiện | | Cuộc họp có âm thanh liền mạch và danh sách lượt ghi; bản nháp được thay bằng transcript chính thức sau khi xử lý. |

: Đặc tả UC-06 "Tham gia phòng họp và ghi âm" {#tab:uc06}

### Đặc tả UC-14 "Tải lên tệp ghi âm" {#sec:c2-3-2}

Bảng [[tab:uc14]] đặc tả việc xử lý một tệp ghi âm. Âm thanh thu trong phòng họp cũng đi qua các bước từ 5 trở đi.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-14: Tải lên tệp ghi âm |
| Tác nhân | | Người dùng; phụ: Gladia, Dịch vụ LLM |
| Tiền điều kiện | | Người dùng đã đăng nhập; nếu tải vào cuộc họp có sẵn thì có quyền sửa và cuộc họp không đang xử lý. |
| **Luồng chính** | | |
| 1 | Người dùng | Nhập tiêu đề, chọn dự án và tệp ghi âm. |
| 2 | Hệ thống | Kiểm tra phần mở rộng, chữ ký nhị phân đầu tệp, kích thước tối đa 500 MB và hạn mức còn lại. |
| 3 | Hệ thống | Lưu tệp vào kho đối tượng; ghi tác vụ và sự kiện outbox trong cùng giao dịch; trả kết quả ngay. |
| 4 | Người dùng | Theo dõi tiến độ được đẩy về theo thời gian thực. |
| 5 | Hệ thống | Đo thời lượng, gửi tệp tới Gladia và định kỳ lấy kết quả. |
| 6 | Gladia | Trả về các lượt nói gồm nhãn người nói, mốc thời gian và văn bản. |
| 7 | Hệ thống | Lưu transcript, tạo hai tác vụ độc lập là tóm tắt và lập chỉ mục. |
| 8 | Dịch vụ LLM | Sinh tóm tắt, quyết định, chương mục và đầu việc theo lược đồ cố định. |
| 9 | Hệ thống | Lưu kết quả, chuyển cuộc họp sang `ready`, trừ hạn mức đúng một lần. |
| **Luồng thay thế** | | |
| 2a | Hệ thống | Sai định dạng hoặc quá kích thước: từ chối (`UNSUPPORTED_AUDIO_TYPE`, `UPLOAD_TOO_LARGE`), không để lại tệp. |
| 2b | Hệ thống | Hết hạn mức: từ chối (402) trước khi lưu tệp. |
| 5a | Hệ thống | Lỗi tạm thời: thử lại tối đa 3 lần với thời gian chờ tăng dần; hết lượt thì chuyển `failed` kèm lý do, không sinh dữ liệu giả. |
| 8a | Hệ thống | Tóm tắt lỗi: đánh dấu riêng phần tóm tắt, transcript vẫn dùng được. |
| 9a | Người dùng | Cuộc họp `failed`: nhấn "Thử lại" để tạo tác vụ mới. |
| Hậu điều kiện | | Có transcript, tóm tắt, đầu việc và chỉ mục, hoặc trạng thái lỗi có lý do. Chạy lại một tác vụ không tạo kết quả trùng. |

: Đặc tả UC-14 "Tải lên tệp ghi âm" {#tab:uc14}

### Đặc tả UC-15 "Biên tập transcript" {#sec:c2-3-3}

Với việc biên tập (Bảng [[tab:uc15]]), yêu cầu quan trọng nhất là không ghi đè lên thay đổi của người khác và luôn lấy lại được bản cũ.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-15: Biên tập transcript |
| Tác nhân | | Người dùng (có quyền sửa); Khách khi liên kết cho phép sửa, qua UC-03 |
| Tiền điều kiện | | Cuộc họp đã có transcript. |
| **Luồng chính** | | |
| 1 | Người dùng | Mở cuộc họp, nghe lại âm thanh đồng bộ với đoạn đang đọc. |
| 2 | Người dùng | Sửa nội dung, đổi tên người nói, xóa hoặc che một phần nội dung. |
| 3 | Hệ thống | Gửi thao tác kèm phiên bản transcript mà giao diện đang hiển thị. |
| 4 | Hệ thống | Khóa cuộc họp, kiểm tra quyền sửa và so sánh phiên bản. |
| 5 | Hệ thống | Ghi thay đổi cùng trạng thái trước và sau của từng đoạn, tăng phiên bản. |
| 6 | Hệ thống | Đánh dấu tóm tắt và chỉ mục là cũ, xếp lịch dựng lại chỉ mục, hiển thị nút "Hoàn tác". |
| **Luồng thay thế** | | |
| 4a | Hệ thống | Phiên bản đã đổi: báo xung đột (`TRANSCRIPT_REVISION_CONFLICT`, 409), không ghi gì, tải lại transcript. |
| 4b | Hệ thống | Người gọi chỉ có quyền xem: từ chối (403). |
| 5a | Hệ thống | Thao tác không làm thay đổi gì: báo lỗi (`NO_CHANGES`). |
| 6a | Người dùng | Nhấn "Hoàn tác": hệ thống áp dụng phép nghịch đảo thành một thay đổi mới. |
| Hậu điều kiện | | Transcript có phiên bản mới; lịch sử ghi ai đã sửa, sửa gì và khi nào. |

: Đặc tả UC-15 "Biên tập transcript" {#tab:uc15}

### Đặc tả UC-16 "Hỏi đáp với trợ lý AI" {#sec:c2-3-4}

Bảng [[tab:uc16]] dùng chung cho cả ba nơi hỏi trợ lý. Phạm vi hỏi được cố định khi mở hội thoại và trợ lý không tự mở rộng được.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-16: Hỏi đáp với trợ lý AI |
| Tác nhân | | Người dùng; Khách khi mở cuộc họp được chia sẻ, qua UC-03; phụ: Dịch vụ LLM |
| Tiền điều kiện | | Có quyền xem nội dung trong phạm vi hỏi; với cuộc họp đã xử lý, chỉ mục ở trạng thái sẵn sàng hoặc cũ. |
| **Luồng chính** | | |
| 1 | Người dùng | Mở trợ lý trong phòng họp, trong một cuộc họp hoặc ở trang trợ lý chung; nhập câu hỏi hoặc chọn câu hỏi soạn sẵn. |
| 2 | Hệ thống | Kiểm tra quyền và số câu hỏi còn lại, lưu tin nhắn, chọn bộ công cụ theo phạm vi. |
| 3 | Hệ thống | Agent tìm kiếm và đọc các đoạn liên quan bằng quyền của người hỏi; giao diện hiển thị từng bước tra cứu. |
| 4 | Dịch vụ LLM | Sinh câu trả lời, gắn nhãn của đoạn, cuộc họp hoặc đầu việc làm căn cứ. |
| 5 | Hệ thống | Chỉ giữ nhãn có thật trong kết quả tra cứu, đổi thành trích dẫn gồm người nói và mốc thời gian. |
| 6 | Người dùng | Bấm trích dẫn để mở cuộc họp và nghe lại đúng đoạn. |
| **Luồng thay thế** | | |
| 2a | Hệ thống | Gói Free hết 20 câu hỏi trong tháng: từ chối (`RAG_QUESTION_LIMIT`, 402). |
| 2b | Hệ thống | Gói Free và Khách hỏi trong một cuộc họp: dùng luồng RAG cố định với 5 đoạn, không có công cụ thao tác. |
| 2c | Hệ thống | Chủ trì đã tắt trợ lý trong phòng: từ chối (`ROOM_AI_DISABLED`). |
| 3a | Hệ thống | Agent vượt 24 bước: dừng lượt và báo lỗi. |
| 4a | Hệ thống | Dịch vụ LLM lỗi: lưu lượt ở trạng thái lỗi, cho phép thử lại mà không lặp thao tác đã ghi. |
| 5a | Hệ thống | Không có căn cứ: nêu rõ nội dung chưa được đề cập, không gắn trích dẫn. |
| 6a | Người dùng | Trong phòng họp: chia sẻ câu trả lời vào khung trò chuyện; nội dung bị che nếu có thành viên không được xem nguồn. |
| Hậu điều kiện | | Câu hỏi, câu trả lời và trích dẫn được lưu trong hội thoại riêng của người hỏi. |

: Đặc tả UC-16 "Hỏi đáp với trợ lý AI" {#tab:uc16}

### Đặc tả UC-17 "Yêu cầu trợ lý thao tác" {#sec:c2-3-5}

Bảng [[tab:uc17]] đặc tả chi tiết quy trình đã minh họa ở Hình [[fig:act-duyet-de-xuat]].

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Mã, tên | | UC-17: Yêu cầu trợ lý thao tác |
| Tác nhân | | Người dùng gói trả phí; phụ: Dịch vụ LLM |
| Tiền điều kiện | | Người dùng có quyền sửa cuộc họp; gói có tính năng công cụ trợ lý. |
| **Luồng chính** | | |
| 1 | Người dùng | Nhập yêu cầu, ví dụ "đổi Speaker 1 thành An" hoặc "giao việc kiểm thử tải cho Minh, hạn thứ Sáu". |
| 2 | Hệ thống | Cấp cho agent token ủy quyền hiệu lực 5 phút, chỉ dùng cho phạm vi hiện tại. |
| 3 | Hệ thống | Agent đọc dữ liệu liên quan rồi gọi công cụ đề xuất với danh sách thao tác. |
| 4 | Hệ thống | Kiểm tra quyền, gói và thao tác; tính bản so sánh; lưu đề xuất ở trạng thái `proposed`. |
| 5 | Người dùng | Xem bản so sánh, sửa hoặc bỏ bớt thao tác, nhấn "Duyệt". |
| 6 | Hệ thống | Kiểm tra người duyệt là chủ hội thoại, đề xuất còn hạn và dữ liệu nguồn chưa đổi. |
| 7 | Hệ thống | Áp dụng qua cùng tầng dịch vụ mà giao diện dùng, ghi tác nhân là trợ lý, chuyển đề xuất sang `applied`. |
| **Luồng thay thế** | | |
| 4a | Hệ thống | Người dùng chỉ có quyền xem hoặc thao tác sai: trả lý do để agent giải thích hoặc sửa. |
| 5a | Người dùng | Nhấn "Từ chối": đề xuất chuyển `rejected`, dữ liệu không đổi. |
| 6a | Hệ thống | Quá 30 phút (`PROPOSAL_EXPIRED`) hoặc nội dung đã đổi (`PROPOSAL_STALE`): trả 409, chuyển `expired`. |
| 6b | Hệ thống | Đề xuất đã được quyết định: báo lỗi (`ALREADY_DECIDED`). |
| Hậu điều kiện | | Nếu duyệt, dữ liệu thay đổi đúng như bản so sánh và truy vết được; nếu không, dữ liệu giữ nguyên. |

: Đặc tả UC-17 "Yêu cầu trợ lý thao tác" {#tab:uc17}

## Yêu cầu phi chức năng {#sec:c2-4}

Các yêu cầu phi chức năng ở Bảng [[tab:nfr]] được phân loại theo ISO/IEC 25010 [@iso25010] và viết sao cho kiểm tra được [@iso29148].

| Đặc tính | Mã | Yêu cầu |
|---|---|---|
| Hiệu năng | PERF-01 | Tìm kiếm liên cuộc họp đạt p95 không quá 300 ms trên 1.000 cuộc họp |
| Hiệu năng | PERF-02 | Tải tệp tới 500 MB, ghi luồng xuống đĩa thay vì nạp vào bộ nhớ |
| Hiệu năng | PERF-03 | Hệ số thời gian thực của nhận dạng cục bộ không quá 0,3 |
| Tin cậy | REL-01 | Không mất tác vụ khi Redis ngừng hoạt động |
| Tin cậy | REL-02 | Mất mạng 30 giây khi ghi không làm mất âm thanh đã thu |
| Tin cậy | REL-03 | Không lưu hay hiển thị nội dung do hệ thống tự bịa khi dịch vụ ngoài lỗi |
| Bảo mật | SEC-01 | Mọi API theo cuộc họp kiểm tra quyền qua một điểm duy nhất; trợ lý không vượt quyền người dùng |
| Bảo mật | SEC-02 | Trợ lý không ghi trực tiếp dữ liệu; nội dung cuộc họp được coi là dữ liệu không tin cậy |
| Bảo mật | SEC-03 | Chỉ Nginx mở cổng ra ngoài; API nội bộ không truy cập được từ Internet |
| Khả dụng | USE-01 | Trạng thái xử lý luôn hiển thị; lỗi có lý do và hành động tiếp theo |
| Khả dụng | USE-02 | Các màn hình chính không vi phạm quy tắc kiểm tra tự động về khả năng tiếp cận |
| Tương thích | CMP-01 | Đổi nhà cung cấp LLM bằng biến môi trường |
| Chất lượng AI | AIQ-01 | WER tiếng Việt của bản chính thức không quá 20% |
| Chất lượng AI | AIQ-02 | Recall@5 của truy hồi không thấp hơn 0,80 |
| Chất lượng AI | AIQ-03 | Độ chính xác trích dẫn không thấp hơn 0,90 |
| Chất lượng AI | AIQ-04 | Tỷ lệ đạt của bộ ca đánh giá trợ lý không thấp hơn 90% |

: Các yêu cầu phi chức năng tiêu biểu {#tab:nfr}

Trong bảng, WER là tỷ lệ từ bị nhận dạng sai, Recall@5 là tỷ lệ đoạn đúng có trong năm kết quả tìm kiếm đầu tiên. Hệ thống còn phải chạy được trên máy chủ chỉ có CPU và dùng được trên cả máy tính lẫn điện thoại. Chương [[chapter:Methodology]] trình bày công nghệ được chọn để đáp ứng các yêu cầu này.
