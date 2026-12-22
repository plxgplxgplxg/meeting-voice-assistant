# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

Các chương trước đã trình bày quá trình xây dựng hệ thống từ yêu cầu đến giải pháp. Chương cuối này đối chiếu kết quả với mục tiêu ban đầu (mục [[sec:c6-1]]) và đề xuất hướng phát triển (mục [[sec:c6-2]]).

## Kết luận {#sec:c6-1}

Đồ án đã xây dựng được Meeting Voice Assistant, một ứng dụng web hỗ trợ trọn vòng đời cuộc họp tiếng Việt và chạy được đầu cuối với dịch vụ thật. So với các sản phẩm đã khảo sát ở mục [[sec:c2-1]], hệ thống hẹp hơn về nguồn âm thanh: chỉ nhận âm thanh từ phòng họp của mình hoặc tệp tải lên, chưa có bot tham gia nền tảng khác. Bù lại, hệ thống giải quyết được ba hạn chế nêu ở Chương [[chapter:Introduction]]. Phần nghiệp vụ và dữ liệu tự triển khai được, với tiếng Việt là ngôn ngữ mặc định. Câu trả lời của trợ lý có trích dẫn tua được tới âm thanh gốc. Trợ lý thực hiện được yêu cầu bằng ngôn ngữ tự nhiên, nhưng mọi thay đổi trên dữ liệu cuộc họp đều phải được duyệt, và thay đổi trên transcript đều hoàn tác được.

Bốn nhóm chức năng đặt ra ở mục [[sec:c1-2]] đều đã hoàn thành. Toàn bộ 1.386 ca kiểm thử tự động, 15 ca đầu cuối với dịch vụ giả và 4 ca với dịch vụ thật đều đạt. Trên mô hình thật, nhận dạng tiếng Việt đạt WER 8,6% với giọng đọc, trợ lý từ chối đúng 10/10 câu hỏi không có đáp án và đạt trọn vẹn nhóm ca thao tác qua đề xuất. Đóng góp nổi bật nhất là cơ chế "đề xuất trước, ghi sau": nhờ đặt lớp bảo vệ ở ngoài mô hình, một tác tử bị điều khiển cũng không thể tự thay đổi dữ liệu cuộc họp.

Đồ án vẫn còn những phần chưa đạt. Độ chính xác trích dẫn là 81,5% và bộ ca trợ lý đạt 80,6%, đều thấp hơn chỉ tiêu 90%; điểm yếu rõ nhất là suy luận xuyên nhiều cuộc họp và tiếng Việt không dấu. Các số đo dựa trên giọng đọc và cuộc họp tổng hợp, chưa có số đo trên cuộc họp thật có nhãn chuẩn. Hệ thống chưa được triển khai và đo tải trên máy chủ công khai. Về bảo mật và quyền riêng tư, token đăng nhập còn lưu trong `localStorage`; máy chủ ghi nhận sự đồng ý ghi âm nhưng chưa từ chối âm thanh của người chưa đồng ý; âm thanh vẫn phải gửi tới Gladia để có transcript chính thức. Mô hình nhận dạng cục bộ có giấy phép phi thương mại nên phải thay nếu hệ thống thu phí. Đồng bộ Google Calendar mới theo một chiều.

Quá trình thực hiện để lại ba bài học. Trước hết là thứ tự xây dựng: ở phiên bản đầu, phân quyền nằm rải rác và không có lịch sử thay đổi, nên phải tái cấu trúc các phần này rồi mới làm được trợ lý; khi nền đã chắc, trợ lý gọn hơn nhiều vì chỉ gọi lại dịch vụ sẵn có. Tiếp theo là không để hệ thống tự sinh dữ liệu giả khi dịch vụ ngoài lỗi, vì khi đó cả người dùng lẫn kiểm thử đều không phân biệt được kết quả thật. Cuối cùng, tác tử phải được đánh giá trên mô hình thật: những lỗi như trợ lý từ chối đổi tên người nói theo vai trò chỉ lộ ra khi chạy bộ ca đánh giá.

## Hướng phát triển {#sec:c6-2}

Hướng phát triển gồm hai nhóm: hoàn thiện những chức năng đã có và mở rộng sang chức năng mới.

**Hoàn thiện các chức năng hiện có.** Công việc cần làm trước là nâng chất lượng truy hồi và trợ lý. Nhánh toàn văn nên chấp nhận khớp một phần thay vì nối mọi từ bằng AND. Với câu hỏi xuyên nhiều cuộc họp, trợ lý cần liệt kê các cuộc họp phải đối chiếu trước khi trả lời. Thẻ nhắc quyết định cũ cần thêm so khớp ngữ nghĩa. Sau đó, hệ thống cần được đo lại trên cuộc họp tiếng Việt thật có nhãn, cùng một bộ tấn công chèn lệnh theo hướng của AgentDojo [@agentdojo] và các ca đánh giá do người ngoài viết.

Về vận hành và bảo mật, cần kiểm tra sự đồng ý ghi âm ngay ở máy chủ, chuyển token sang cookie `HttpOnly`, bổ sung màn hình xử lý tác vụ hỏng, triển khai thử trên máy chủ công khai và đo tải nhiều người dùng.

**Mở rộng sang chức năng mới.** Có bốn hướng đáng phát triển: (i) tự vận hành hoàn toàn cho tổ chức không muốn gửi âm thanh ra ngoài, thay Gladia bằng PhoWhisper [@phowhisper] và pyannote.audio [@pyannote] trên máy chủ có GPU; (ii) phân tách người nói ngay trong bản nháp, để một thiết bị ghi được nhiều người; (iii) xây dựng bot tham gia các nền tảng họp trực tuyến; (iv) dùng các đề xuất bị từ chối hoặc bị sửa để cải thiện câu lệnh và mở rộng bộ đánh giá, khi người dùng cho phép.

Tóm lại, đồ án cho thấy có thể đưa trợ lý AI vào quy trình họp tiếng Việt mà con người vẫn kiểm soát nội dung, đồng thời chỉ ra những khoảng cách về chất lượng cần thu hẹp trước khi sử dụng rộng rãi.
