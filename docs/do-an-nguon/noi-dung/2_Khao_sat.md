# KHẢO SÁT VÀ PHÂN TÍCH YÊU CẦU

Chương [[chapter:Introduction]] đã nêu bài toán và mục tiêu của đồ án. Chương này chuyển chúng thành yêu cầu phần mềm. Trước hết, mục [[sec:c2-1]] khảo sát người dùng và các sản phẩm tương tự. Mục [[sec:c2-2]] mô tả chức năng bằng biểu đồ use case và biểu đồ hoạt động theo UML 2.5.1 [@uml]. Mục [[sec:c2-3]] đặc tả năm use case quan trọng nhất theo khuôn mẫu của Cockburn [@cockburn], các use case còn lại nằm ở Phụ lục [[chapter:PhuLucUC]]. Cuối cùng, mục [[sec:c2-4]] nêu yêu cầu phi chức năng theo ISO/IEC 25010 [@iso25010].

## Khảo sát hiện trạng {#sec:c2-1}

Khảo sát dựa trên ba nguồn: người dùng mục tiêu, sản phẩm tương tự và thử nghiệm mô hình nhận dạng tiếng nói.

Yêu cầu của người dùng được thu thập chủ yếu qua các buổi trao đổi với giảng viên hướng dẫn, người đóng vai trò đại diện cho nhóm chủ trì cuộc họp. Transcript phải cho biết ai nói câu nào và phải sửa được; những đoạn ngoài lề hoặc số liệu chưa xác nhận cần xóa hoặc che được; bản tóm tắt phải nêu rõ quyết định và đầu việc. Với sinh viên và các nhóm dự án, nhu cầu là tổ chức cuộc họp theo dự án, thấy chữ hiện ra ngay khi nói, hỏi lại nội dung đã bàn và theo dõi việc được giao qua nhiều buổi.

Về sản phẩm, hai nhóm giải pháp có điểm mạnh và điểm yếu khác nhau. Tính năng gắn trong nền tảng họp có sẵn lịch, danh sách người tham dự và âm thanh, nhưng chỉ dùng được với cuộc họp diễn ra trên chính nền tảng đó. Dịch vụ độc lập nhận âm thanh từ nhiều nguồn và tìm kiếm tốt trên kho cuộc họp, nhưng người dùng phải giao toàn bộ nội dung cho bên thứ ba. Bảng [[tab:so-sanh]] so sánh ba sản phẩm đại diện với đồ án, dựa trên tài liệu công khai của nhà cung cấp. Những điểm mà tài liệu không mô tả đủ, chẳng hạn cơ chế duyệt thay đổi do AI thực hiện, không được đưa vào so sánh.

| Sản phẩm | Điểm vào và chức năng chính | Hỗ trợ tiếng Việt | Bài học cho thiết kế |
|---|---|---|---|
| Microsoft Teams Premium [@teams] | Tóm tắt thông minh gắn với cuộc họp trên Teams | Không có trong 25 ngôn ngữ của tính năng tóm tắt | Giữ lịch, phòng họp và kết quả trong cùng một thực thể |
| Fireflies.ai [@fireflies] | Dịch vụ độc lập, phiên âm và tìm kiếm trên các cuộc họp | Có, mã `vi` trong hơn 100 ngôn ngữ | Tìm lại dữ kiện xuyên nhiều cuộc họp |
| Otter.ai [@otter] | Dịch vụ độc lập, ghi chú và trợ lý hỏi đáp | Có, trong 17 ngôn ngữ phiên âm | Gắn câu trả lời với đoạn nguồn |
| Đồ án | Ứng dụng tự triển khai: phòng họp chia lượt ghi, tệp tải lên, trợ lý AI | Có, Gladia cho bản chính thức [@gladia-lang], Zipformer cục bộ cho bản nháp | Đưa hiệu đính, phân quyền và duyệt vào cùng quy trình |

: Khảo sát các sản phẩm hỗ trợ cuộc họp (truy cập ngày 09/12/2026) {#tab:so-sanh}

Ở giai đoạn đầu, sinh viên chạy thử trên Kaggle phương án tự vận hành gồm PhoWhisper [@phowhisper] để nhận dạng và pyannote.audio [@pyannote] để phân tách người nói. Phương án này chạy được nhưng cần GPU, trong khi đồ án hướng tới một máy chủ chỉ có CPU. Vì vậy, bản chính thức được giao cho dịch vụ Gladia, còn bản nháp do mô hình Zipformer streaming [@zipformer] chạy cục bộ. Kết quả đo các mô hình được trình bày ở mục [[sec:c4-5]].

Từ khảo sát, hệ thống cần có bảy nhóm tính năng: (i) chuẩn bị cuộc họp và ghi âm theo lượt trong phòng họp; (ii) chuyển bản ghi thành transcript, tóm tắt và đầu việc; (iii) biên tập transcript có lịch sử và hoàn tác; (iv) hỏi đáp có trích dẫn với trợ lý AI; (v) thao tác qua trợ lý, chỉ áp dụng khi người dùng duyệt; (vi) tìm kiếm, giao việc, sinh tài liệu và chia sẻ; (vii) gói cước để giới hạn chi phí gọi dịch vụ AI.

## Tổng quan chức năng {#sec:c2-2}

### Biểu đồ use case tổng quát {#sec:c2-2-1}

Hình [[fig:uc-tong-quat]] trình bày 14 use case của hệ thống. Năm tác nhân là con người được mô tả ở Bảng [[tab:tac-nhan]]. Năm tác nhân còn lại là hệ thống ngoài: Gladia phiên âm và phân tách người nói; dịch vụ LLM (OpenAI hoặc Gemini) sinh tóm tắt, câu trả lời và điều khiển tác tử; Google xác thực OAuth và đồng bộ lịch; máy chủ thư chuyển thư mời, mã xác thực và thư tổng kết; SePay báo giao dịch ngân hàng để kích hoạt gói cước. Biểu đồ phân tích ghi nhãn tiếng Việt như bảng đặc tả; biểu đồ thiết kế ở các chương sau ghi nhãn tiếng Anh theo mã nguồn.

![Biểu đồ use case tổng quát](Hinhve/so-do/uc-tong-quat.png){#fig:uc-tong-quat width=0.80 height=0.8}

| Tác nhân | Vai trò |
|---|---|
| Khách | Người không có tài khoản, mở cuộc họp bằng liên kết chia sẻ để xem, hỏi đáp và xuất biên bản; được biên tập transcript nếu liên kết có quyền sửa. |
| Người dùng | Người đã đăng ký. Với mỗi cuộc họp, người dùng là thành viên hoặc người xem; với mỗi dự án, là chủ sở hữu, biên tập viên hoặc người xem. |
| Chủ trì cuộc họp | Người dùng tạo cuộc họp hoặc được trao vai trò chủ trì; mời người, duyệt phòng chờ, điều phối lượt ghi, kết thúc cuộc họp. |
| Người dùng gói trả phí | Người dùng gói Pro hoặc Business, được dùng thêm các công cụ thao tác của trợ lý. |
| Người vận hành | Người triển khai, theo dõi trạng thái dịch vụ và nhật ký. |

: Các tác nhân là con người {#tab:tac-nhan}

Trợ lý AI không phải là tác nhân vì nó nằm trong hệ thống và luôn hành động thay mặt người đã gửi yêu cầu. UC-03 đến UC-08 đi theo diễn biến của một cuộc họp nên được phân rã ngay dưới đây. Danh mục use case con (Bảng [[tab:uc-con]]) và biểu đồ phân rã của các nhóm còn lại nằm ở Phụ lục [[chapter:PhuLucUC]].

### Biểu đồ use case phân rã "Chuẩn bị và tham gia cuộc họp" {#sec:c2-2-2}

Hình [[fig:uc-cuoc-hop]] phân rã UC-03 và UC-04. Chủ trì lên lịch, mời người tham dự, soạn chương trình và điều khiển phòng họp. Người tham dự vào phòng bằng mã; ai chưa được mời thì chờ duyệt. Mỗi lần ghi âm đều cần sự đồng ý của người ghi. Trong lúc họp, thành viên có thể xin lượt ghi, theo dõi bản nháp, trò chuyện và ghi chú chung.

![Biểu đồ use case phân rã "Chuẩn bị và tham gia cuộc họp"](Hinhve/so-do/uc-cuoc-hop.png){#fig:uc-cuoc-hop width=1.00}

### Biểu đồ use case phân rã "Xử lý bản ghi và biên tập transcript" {#sec:c2-2-3}

Hình [[fig:uc-ban-ghi]] phân rã UC-05 và UC-06. Tệp tải lên được kiểm tra định dạng, kích thước và hạn mức trước khi xử lý. Ba nhóm thao tác biên tập là sửa đoạn, đổi tên người nói và che nội dung nhạy cảm đều phải kiểm tra phiên bản transcript để phát hiện hai người cùng sửa.

![Biểu đồ use case phân rã "Xử lý bản ghi và biên tập transcript"](Hinhve/so-do/uc-ban-ghi.png){#fig:uc-ban-ghi width=1.00}

### Biểu đồ use case phân rã "Sử dụng trợ lý AI" {#sec:c2-2-4}

Hình [[fig:uc-tro-ly]] phân rã UC-07 và UC-08. Người dùng có thể hỏi trong một cuộc họp, trong phòng đang họp hoặc trên cả thư viện; Khách chỉ hỏi được trong cuộc họp được chia sẻ. Mọi câu trả lời đều kèm trích dẫn để nghe lại. Người dùng cũng có thể chọn công thức, tức câu hỏi soạn sẵn như "Tôi đã bỏ lỡ gì", hoặc xem các thẻ gợi ý mà trợ lý chủ động đưa ra trong phòng.

Người dùng gói trả phí còn có thể nhờ trợ lý sửa transcript, giao việc, soạn thư hay tạo cuộc họp tiếp theo. Các yêu cầu này luôn đi qua bước duyệt, tại đó người dùng được sửa hoặc chỉ chấp nhận một phần đề xuất.

![Biểu đồ use case phân rã "Sử dụng trợ lý AI"](Hinhve/so-do/uc-tro-ly.png){#fig:uc-tro-ly width=1.00}

### Quy trình nghiệp vụ {#sec:c2-2-7}

Hình [[fig:act-cuoc-hop]] mô tả vòng đời một cuộc họp. Người được mời hoặc thuộc dự án vào phòng ngay, người khác chờ chủ trì duyệt. Trong cuộc họp, mỗi thời điểm chỉ một người giữ lượt ghi và cả phòng cùng xem bản nháp. Khi kết thúc, âm thanh được ghép lại để xử lý chính thức, sau đó nhóm hiệu đính, xác nhận đầu việc và gửi tổng kết. Với âm thanh thu ở nơi khác, quy trình bắt đầu từ bước xử lý.

![Biểu đồ hoạt động quy trình vòng đời một cuộc họp](Hinhve/so-do/act-cuoc-hop.png){#fig:act-cuoc-hop width=1.00 height=0.8}

Hình [[fig:act-duyet-de-xuat]] mô tả cách trợ lý thao tác trên dữ liệu. Trợ lý chỉ gửi danh sách thao tác; hệ thống kiểm tra, tính bản so sánh và lưu thành đề xuất. Dữ liệu chỉ thay đổi khi người dùng duyệt, đề xuất còn hạn và nội dung nguồn chưa bị sửa.

![Biểu đồ hoạt động quy trình thao tác có sự hỗ trợ của trợ lý](Hinhve/so-do/act-duyet-de-xuat.png){#fig:act-duyet-de-xuat width=1.00}

## Đặc tả chức năng {#sec:c2-3}

Mục này đặc tả năm use case trọng tâm. Bước thay thế mang số của bước chính mà nó rẽ nhánh; mã trong ngoặc là mã lỗi của API.

### Đặc tả use case "Tham gia phòng họp và ghi âm theo lượt" {#sec:c2-3-1}

Điểm đặc biệt của use case ở Bảng [[tab:uc04]] là nhiều người nối tiếp nhau ghi cùng một cuộc họp, nên việc chuyển lượt không được làm mất hay chồng âm thanh.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Tên, mã | | Tham gia phòng họp và ghi âm theo lượt (UC-04) |
| Tác nhân | | Người dùng, Chủ trì cuộc họp |
| Tiền điều kiện | | Người dùng đã đăng nhập, có mã tham gia; trình duyệt có micro và chạy trên HTTPS hoặc `localhost`. |
| **Luồng chính** | | |
| 1 | Người dùng | Nhập mã tham gia 8 ký tự hoặc mở liên kết trong thư mời. |
| 2 | Hệ thống | Xác định người dùng đã được mời hoặc thuộc dự án của cuộc họp, chuyển trạng thái tham dự sang `joined`, mở phòng họp. |
| 3 | Chủ trì | Bắt đầu cuộc họp. |
| 4 | Người dùng | Đồng ý ghi âm và mở lượt ghi, hoặc xin lượt nếu có người đang ghi. |
| 5 | Hệ thống | Nhận các khung âm thanh có số thứ tự, lưu từng phần 5 giây rồi xác nhận; phát bản nháp cho cả phòng. |
| 6 | Người dùng | Trò chuyện, ghi chú, đánh dấu đoạn hoặc hỏi trợ lý trong khi theo dõi bản nháp. |
| 7 | Chủ trì | Chuyển lượt cho người kế tiếp (người đang ghi cũng làm được). |
| 8 | Hệ thống | Đóng lượt cũ, mở lượt mới trong một giao dịch, báo cho cả phòng; người mới ghi tiếp từ khung kế tiếp. |
| 9 | Chủ trì | Kết thúc cuộc họp. |
| 10 | Hệ thống | Ghép các phần thành một tệp FLAC và chuyển sang xử lý như UC-05. |
| **Luồng thay thế** | | |
| 1a | Hệ thống | Nhập sai mã quá 10 lần mỗi phút: tạm khóa (429). |
| 2a | Hệ thống | Người lạ: đưa vào phòng chờ; chủ trì duyệt hoặc từ chối. Người bị từ chối không vào lại được. |
| 4a | Hệ thống | Đã có lượt đang mở: từ chối mở lượt thứ hai (`TURN_ALREADY_OPEN`, 409). |
| 4b | Hệ thống | Người chỉ có quyền xem: không được ghi (`CANNOT_RECORD`, 403). |
| 5a | Hệ thống | Mất mạng: trình duyệt giữ khung chưa xác nhận, nối lại và gửi bù. |
| 5b | Hệ thống | Nhận dạng cục bộ quá tải: tiếp tục ghi, báo không có bản nháp. |
| 5c | Hệ thống | Người ghi mất kết nối quá 90 giây: tự đóng lượt (`timeout`). Hết hạn mức: dừng ghi. |
| 10a | Hệ thống | Không có âm thanh nào: hủy bản ghi, không xử lý. |
| Hậu điều kiện | | Cuộc họp có tệp âm thanh liền mạch và danh sách lượt ghi; bản nháp được thay bằng transcript chính thức sau khi xử lý. |

: Đặc tả use case "Tham gia phòng họp và ghi âm theo lượt" {#tab:uc04}

### Đặc tả use case "Tải lên và xử lý tệp ghi âm" {#sec:c2-3-2}

Trong Bảng [[tab:uc05]], các bước từ 5 trở đi dùng chung cho tệp tải lên và âm thanh từ phòng họp.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Tên, mã | | Tải lên và xử lý tệp ghi âm (UC-05) |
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

: Đặc tả use case "Tải lên và xử lý tệp ghi âm" {#tab:uc05}

### Đặc tả use case "Biên tập transcript" {#sec:c2-3-3}

Bảng [[tab:uc06]] đặc tả việc biên tập, với yêu cầu không ghi đè thay đổi của người khác và luôn khôi phục được văn bản cũ.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Tên, mã | | Biên tập transcript (UC-06) |
| Tác nhân | | Người dùng có quyền sửa, Khách có liên kết quyền sửa |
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

: Đặc tả use case "Biên tập transcript" {#tab:uc06}

### Đặc tả use case "Hỏi đáp với trợ lý AI có trích dẫn" {#sec:c2-3-4}

Bảng [[tab:uc07]] áp dụng cho cả ba phạm vi hỏi. Phạm vi được cố định theo hội thoại, trợ lý không tự mở rộng được.

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Tên, mã | | Hỏi đáp với trợ lý AI có trích dẫn (UC-07) |
| Tác nhân | | Người dùng, Khách (chỉ trong một cuộc họp); phụ: Dịch vụ LLM |
| Tiền điều kiện | | Có quyền xem nội dung trong phạm vi hỏi; với cuộc họp đã xử lý, chỉ mục ở trạng thái sẵn sàng hoặc cũ. |
| **Luồng chính** | | |
| 1 | Người dùng | Mở trợ lý trong phòng họp, trong một cuộc họp hoặc ở trang trợ lý chung; nhập câu hỏi hoặc chọn công thức. |
| 2 | Hệ thống | Kiểm tra quyền và số câu hỏi còn lại, lưu tin nhắn, chọn bộ công cụ theo phạm vi. |
| 3 | Hệ thống | Tác tử tìm kiếm và đọc các đoạn liên quan bằng quyền của người hỏi; giao diện hiển thị từng bước tra cứu. |
| 4 | Dịch vụ LLM | Sinh câu trả lời, gắn nhãn của đoạn, cuộc họp hoặc đầu việc làm căn cứ. |
| 5 | Hệ thống | Chỉ giữ nhãn có thật trong kết quả tra cứu, đổi thành trích dẫn gồm người nói và mốc thời gian. |
| 6 | Người dùng | Bấm trích dẫn để mở cuộc họp và nghe lại đúng đoạn. |
| **Luồng thay thế** | | |
| 2a | Hệ thống | Gói Free hết 20 câu hỏi trong tháng: từ chối (`RAG_QUESTION_LIMIT`, 402). |
| 2b | Hệ thống | Gói Free và Khách hỏi trong một cuộc họp: dùng luồng RAG cố định với 5 đoạn, không có công cụ thao tác. |
| 2c | Hệ thống | Chủ trì đã tắt trợ lý trong phòng: từ chối (`ROOM_AI_DISABLED`). |
| 3a | Hệ thống | Tác tử vượt 24 bước: dừng lượt và báo lỗi. |
| 4a | Hệ thống | Dịch vụ LLM lỗi: lưu lượt ở trạng thái lỗi, cho phép thử lại mà không lặp thao tác đã ghi. |
| 5a | Hệ thống | Không có căn cứ: nêu rõ nội dung chưa được đề cập, không gắn trích dẫn. |
| 6a | Người dùng | Trong phòng họp: chia sẻ câu trả lời vào khung trò chuyện; nội dung bị che nếu có thành viên không được xem nguồn. |
| Hậu điều kiện | | Câu hỏi, câu trả lời và trích dẫn được lưu trong hội thoại riêng của người hỏi. |

: Đặc tả use case "Hỏi đáp với trợ lý AI có trích dẫn" {#tab:uc07}

### Đặc tả use case "Yêu cầu trợ lý thao tác và duyệt đề xuất" {#sec:c2-3-5}

Bảng [[tab:uc08]] đặc tả luồng thao tác đã minh họa ở Hình [[fig:act-duyet-de-xuat]].

| Mục | Thực hiện bởi | Nội dung |
|---|---|---|
| Tên, mã | | Yêu cầu trợ lý thao tác và duyệt đề xuất (UC-08) |
| Tác nhân | | Người dùng gói trả phí; phụ: Dịch vụ LLM |
| Tiền điều kiện | | Người dùng có quyền sửa cuộc họp; gói có tính năng công cụ trợ lý. |
| **Luồng chính** | | |
| 1 | Người dùng | Nhập yêu cầu, ví dụ "đổi Speaker 1 thành An" hoặc "giao việc kiểm thử tải cho Minh, hạn thứ Sáu". |
| 2 | Hệ thống | Cấp cho tác tử token ủy quyền hiệu lực 5 phút, chỉ dùng cho phạm vi hiện tại. |
| 3 | Hệ thống | Tác tử đọc dữ liệu liên quan rồi gọi công cụ đề xuất với danh sách thao tác. |
| 4 | Hệ thống | Kiểm tra quyền, gói và thao tác; tính bản so sánh; lưu đề xuất ở trạng thái `proposed`. |
| 5 | Người dùng | Xem bản so sánh, sửa hoặc bỏ bớt thao tác, nhấn "Duyệt". |
| 6 | Hệ thống | Kiểm tra người duyệt là chủ hội thoại, đề xuất còn hạn và dữ liệu nguồn chưa đổi. |
| 7 | Hệ thống | Áp dụng qua cùng tầng dịch vụ mà giao diện dùng, ghi tác nhân là trợ lý, chuyển đề xuất sang `applied`. |
| **Luồng thay thế** | | |
| 4a | Hệ thống | Người dùng chỉ có quyền xem hoặc thao tác sai: trả lý do để tác tử giải thích hoặc sửa. |
| 5a | Người dùng | Nhấn "Từ chối": đề xuất chuyển `rejected`, dữ liệu không đổi. |
| 6a | Hệ thống | Quá 30 phút (`PROPOSAL_EXPIRED`) hoặc nội dung đã đổi (`PROPOSAL_STALE`): trả 409, chuyển `expired`. |
| 6b | Hệ thống | Đề xuất đã được quyết định: báo lỗi (`ALREADY_DECIDED`). |
| Hậu điều kiện | | Nếu duyệt, dữ liệu thay đổi đúng như bản so sánh và truy vết được; nếu không, dữ liệu giữ nguyên. |

: Đặc tả use case "Yêu cầu trợ lý thao tác và duyệt đề xuất" {#tab:uc08}

## Yêu cầu phi chức năng {#sec:c2-4}

Bảng [[tab:nfr]] nêu các yêu cầu phi chức năng tiêu biểu, phân loại theo ISO/IEC 25010 [@iso25010] và viết ở dạng kiểm chứng được theo ISO/IEC/IEEE 29148 [@iso29148], kèm hiện trạng khi hoàn thành đồ án.

| Đặc tính | Mã | Yêu cầu | Hiện trạng |
|---|---|---|---|
| Hiệu năng | PERF-01 | Tìm kiếm liên cuộc họp đạt p95 không quá 300 ms trên 1.000 cuộc họp | Đạt trên máy phát triển, 295 ms với tìm theo từ vựng |
| Hiệu năng | PERF-02 | Tải tệp tới 500 MB, ghi luồng xuống đĩa thay vì nạp vào bộ nhớ | Đạt |
| Hiệu năng | PERF-03 | Hệ số thời gian thực của nhận dạng cục bộ không quá 0,3 | Đạt, 0,027 |
| Tin cậy | REL-01 | Không mất tác vụ khi Redis ngừng hoạt động | Đạt qua kiểm thử |
| Tin cậy | REL-02 | Mất mạng 30 giây khi ghi không làm mất âm thanh đã thu | Đạt qua kiểm thử E2E |
| Tin cậy | REL-03 | Không lưu hay hiển thị nội dung do hệ thống tự bịa khi dịch vụ ngoài lỗi | Đạt |
| Bảo mật | SEC-01 | Mọi API theo cuộc họp kiểm tra quyền qua một điểm duy nhất; trợ lý không vượt quyền người dùng | Đạt qua kiểm thử |
| Bảo mật | SEC-02 | Trợ lý không ghi trực tiếp dữ liệu; nội dung cuộc họp được coi là dữ liệu không tin cậy | Đạt qua kiểm thử |
| Bảo mật | SEC-03 | Chỉ Nginx mở cổng ra ngoài; API nội bộ không truy cập được từ Internet | Đạt qua kiểm tra cấu hình |
| Khả dụng | USE-01 | Trạng thái xử lý luôn hiển thị; lỗi có lý do và hành động tiếp theo | Đạt |
| Khả dụng | USE-02 | Các màn hình chính không vi phạm quy tắc kiểm tra tự động về khả năng tiếp cận | Đạt, 16 lượt quét |
| Tương thích | CMP-01 | Đổi nhà cung cấp LLM bằng biến môi trường | Đạt một phần |
| Chất lượng AI | AIQ-01 | WER tiếng Việt của bản chính thức không quá 20% | Đạt, 8,6% trên giọng đọc |
| Chất lượng AI | AIQ-02 | Recall@5 của truy hồi không thấp hơn 0,80 | 0,752 và 0,900 trên hai bộ dữ liệu |
| Chất lượng AI | AIQ-03 | Độ chính xác trích dẫn không thấp hơn 0,90 | Chưa đạt, 81,5% |
| Chất lượng AI | AIQ-04 | Tỷ lệ đạt của bộ ca đánh giá trợ lý không thấp hơn 90% | Chưa đạt, 80,6% |

: Các yêu cầu phi chức năng tiêu biểu {#tab:nfr}

Ngoài ra, phần tự vận hành phải chạy được trên một máy chủ CPU bằng Docker Compose; giao diện mặc định bằng tiếng Việt, dùng được trên máy tính và điện thoại; ghi âm ngoài `localhost` bắt buộc qua HTTPS.

Chương này đã xác định phạm vi chức năng, quy trình nghiệp vụ và các ràng buộc chất lượng của hệ thống. Trong đó, hai yêu cầu chi phối thiết kế nhiều nhất là trợ lý chỉ được thay đổi dữ liệu khi con người đồng ý, và âm thanh cùng transcript phải toàn vẹn khi nhiều người cùng thao tác. Chương [[chapter:Methodology]] trình bày lý thuyết và công nghệ được chọn để đáp ứng các yêu cầu này.