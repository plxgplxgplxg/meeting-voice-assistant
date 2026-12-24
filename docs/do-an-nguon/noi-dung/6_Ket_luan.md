# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## Kết luận {#sec:c6-1}

Đồ án đã xây dựng Meeting Voice Assistant, một ứng dụng web hỗ trợ cuộc họp tiếng Việt từ lúc chuẩn bị đến khi giao việc. Đối chiếu với các mục tiêu ở mục [[sec:c1-2]], hệ thống đã có phòng họp để nhóm thay nhau ghi âm và xem bản nháp, chuyển bản ghi thành transcript có tên người nói kèm tóm tắt và đầu việc, trợ lý AI trả lời có trích dẫn, cùng các chức năng tìm kiếm, giao việc, xuất tài liệu và quản lý theo dự án.

So với các sản phẩm đã khảo sát, hệ thống chưa có bot tham gia cuộc họp trên nền tảng khác, người dùng phải ghi âm trong phòng họp của ứng dụng hoặc tải tệp lên. Bù lại, hệ thống có thể tự triển khai, câu trả lời của trợ lý nghe lại được từ âm thanh gốc và mọi thay đổi do trợ lý đề xuất đều phải được người dùng duyệt.

Hệ thống vẫn còn một số hạn chế. Transcript chính thức phải nhờ dịch vụ Gladia, nên âm thanh vẫn được gửi ra ngoài. Mô hình tạo bản nháp có giấy phép phi thương mại, muốn thu phí thật thì phải thay mô hình khác. Trợ lý còn yếu với những câu hỏi phải đối chiếu nhiều cuộc họp và câu gõ không dấu. Google Calendar mới được đồng bộ một chiều từ hệ thống sang lịch.

Quá trình thực hiện đồ án rút ra ba bài học. Bài học đầu tiên là phải làm chắc phần dữ liệu trước khi thêm AI. Ở phiên bản đầu, việc kiểm tra quyền nằm rải rác và transcript không có lịch sử, hai phần này phải được viết lại rồi mới làm được trợ lý. Khi nền đã ổn, phần trợ lý đơn giản hơn nhiều vì chỉ cần gọi lại các chức năng đã có. Bài học thứ hai là khi dịch vụ ngoài bị lỗi thì phải báo lỗi rõ ràng, không được tạo dữ liệu thay thế, vì khi đó cả người dùng lẫn người kiểm thử đều không biết đâu là kết quả thật. Bài học cuối cùng là phải thử trợ lý với mô hình thật. Có những lỗi như trợ lý từ chối đổi tên người nói theo vai trò mà test với mô hình giả không phát hiện được.

## Hướng phát triển {#sec:c6-2}

Trước hết, chất lượng của trợ lý cần được cải thiện. Full-text search hiện yêu cầu mọi từ trong câu hỏi đều phải xuất hiện, nên cần nới lỏng để câu hỏi dài vẫn tìm được kết quả. Với câu hỏi trên nhiều cuộc họp, trợ lý nên liệt kê các buổi cần đọc trước rồi mới trả lời. Thẻ nhắc quyết định cũ có thể so thêm theo ngữ nghĩa thay vì chỉ so từ ngữ.

Về lâu dài, hệ thống có thể thay Gladia bằng PhoWhisper [@phowhisper] và pyannote.audio [@pyannote] cho những tổ chức có máy chủ GPU và không muốn gửi âm thanh ra ngoài. Bản nháp có thể nhận ra từng người nói để một máy ghi được cho cả phòng. Một bot tham gia Google Meet hoặc Zoom sẽ giúp ứng dụng dùng được cho cả các cuộc họp trực tuyến. Cuối cùng, những đề xuất bị người dùng từ chối hoặc sửa lại là nguồn dữ liệu tốt để cải thiện trợ lý, nếu người dùng đồng ý cho sử dụng.
