# CHƯƠNG 1. GIỚI THIỆU ĐỀ TÀI

<!-- Mẫu: Chương 1 dài 3-6 trang. Chỉ trình bày vấn đề ở 1.1, tổng quan ở 1.2, định hướng ngắn gọn ở 1.3. -->

## 1.1 Đặt vấn đề

Cuộc họp là hình thức trao đổi thường xuyên nhất của các nhóm làm việc, từ buổi hướng dẫn đồ án giữa giảng viên và sinh viên, buổi họp giao ban của một nhóm phát triển phần mềm cho tới cuộc họp điều hành của một đơn vị. Kết quả có giá trị của một cuộc họp không nằm ở bản ghi âm mà ở biên bản: những nội dung chính đã được thảo luận, các quyết định đã thống nhất và các đầu việc kèm người phụ trách. Để có biên bản, người được giao thư ký thường phải vừa nghe vừa ghi chép, hoặc nghe lại toàn bộ bản ghi sau cuộc họp. Với một cuộc họp dài một giờ, việc nghe lại, đối chiếu ai đã nói gì và tổng hợp thành văn bản tốn thêm nhiều thời gian, và thông tin dễ bị bỏ sót khi nhiều người nói xen nhau.

Khó khăn không dừng ở lúc lập biên bản. Khi số cuộc họp tăng lên, việc tìm lại một nội dung cụ thể như "lần trước nhóm đã thống nhất hạn nộp là ngày nào" đòi hỏi người dùng phải nhớ cuộc họp nào và tua lại bản ghi để tìm đúng đoạn. Một biên bản viết tay cũng không cho người đọc kiểm chứng câu chữ trong biên bản có đúng với điều người phát biểu đã nói hay không.

Sự phát triển của nhận dạng tiếng nói tự động (ASR) và mô hình ngôn ngữ lớn (LLM) cho phép tự động hóa một phần công việc trên: chuyển lời nói thành văn bản, xác định lượt nói của từng người, tóm tắt và trả lời câu hỏi về nội dung cuộc họp. Tuy nhiên, khi đưa các mô hình này vào quy trình lập biên bản, ba vấn đề phát sinh. Thứ nhất, chất lượng nhận dạng tiếng Việt hội thoại có nhiều người nói, có tiếng ồn và có từ mượn tiếng Anh vẫn chưa hoàn hảo, nên văn bản tự động luôn cần được con người hiệu đính. Thứ hai, câu trả lời của LLM có thể sai so với nội dung thực tế (hiện tượng "ảo giác"), nên người dùng cần có căn cứ để kiểm tra lại từng câu trả lời. Thứ ba, khi trợ lý AI được phép sửa trực tiếp biên bản, một lệnh sai hoặc một đoạn văn bản độc hại nằm trong chính nội dung cuộc họp có thể khiến trợ lý thay đổi dữ liệu ngoài ý muốn mà người dùng không biết và không hoàn tác được.

Nếu giải quyết được các vấn đề trên, người dùng giảm được đáng kể thời gian lập biên bản trong khi vẫn giữ quyền kiểm soát nội dung cuối cùng. Đối tượng hưởng lợi gồm sinh viên và nhóm đồ án ghi lại buổi hướng dẫn, nhóm sản phẩm và kỹ thuật theo dõi quyết định, người quản lý dự án tổ chức và chia sẻ biên bản theo dự án. Cách tiếp cận "AI đề xuất, con người duyệt, mọi thay đổi đều truy vết và hoàn tác được" cũng áp dụng được cho các lĩnh vực có văn bản phải chịu trách nhiệm khác như biên bản phỏng vấn, ghi chép lớp học hay hồ sơ tư vấn.

## 1.2 Mục tiêu và phạm vi đề tài

Các sản phẩm ghi chú cuộc họp bằng AI hiện nay thường được cung cấp dưới dạng dịch vụ phần mềm trực tuyến, tích hợp vào nền tảng hội nghị truyền hình hoặc hoạt động như một "bot" tham gia cuộc họp. Nhóm thứ nhất gồm các tính năng gắn với nền tảng họp như tóm tắt thông minh của Microsoft Teams Premium; theo trang hỗ trợ của Microsoft, danh sách ngôn ngữ được hỗ trợ cho tính năng này chưa có tiếng Việt [1]. Nhóm thứ hai gồm các dịch vụ độc lập như Fireflies.ai hay Otter.ai, có ghi âm, phiên âm, tóm tắt và hỏi đáp; Fireflies công bố hỗ trợ tiếng Việt trong danh sách hơn 100 ngôn ngữ [2], còn danh sách ngôn ngữ của Otter.ai thay đổi theo thời gian và cần đối chiếu tại thời điểm sử dụng [3]. Điểm chung của hai nhóm là dữ liệu cuộc họp được lưu trên hạ tầng của nhà cung cấp, quy trình xử lý là hộp đen đối với người dùng, và người dùng không tự triển khai được trên máy chủ của tổ chức. Chương 2 trình bày chi tiết khảo sát và bảng so sánh.

Từ khảo sát trên, có thể khái quát ba hạn chế mà đồ án hướng tới khắc phục. Một là thiếu một ứng dụng tự triển khai được, ưu tiên tiếng Việt, cho phép tổ chức kiểm soát nơi lưu dữ liệu. Hai là câu trả lời của trợ lý AI thường không gắn với bằng chứng có thể nghe lại, nên người dùng khó phát hiện câu trả lời sai. Ba là việc trợ lý AI tự sửa nội dung chưa đi kèm cơ chế duyệt, lịch sử và hoàn tác đủ chặt để dùng cho văn bản cần chịu trách nhiệm như biên bản.

Mục tiêu của đồ án là xây dựng một ứng dụng web xử lý nội dung cuộc họp tiếng Việt với các chức năng chính sau. Người dùng tải lên tệp ghi âm hoặc ghi âm trực tiếp trên trình duyệt; hệ thống xử lý nền để tạo transcript phân tách người nói có mốc thời gian, bản tóm tắt và danh sách đầu việc. Người dùng biên tập transcript trong một không gian làm việc có phát lại âm thanh đồng bộ, mỗi lần sửa được ghi thành một phiên bản và có thể hoàn tác. Người dùng hỏi đáp về nội dung cuộc họp, mỗi câu trả lời có trích dẫn tới đoạn hội thoại và nhấn vào trích dẫn sẽ tua tới đúng đoạn âm thanh. Người dùng gói trả phí có thêm trợ lý cuộc họp biết thao tác, ví dụ "đổi tên Speaker 1 thành An" hay "soạn biên bản dạng Word", nhưng trợ lý chỉ tạo đề xuất kèm bản so sánh trước và sau, chỉ khi người dùng duyệt thì thay đổi mới được áp dụng. Ngoài ra hệ thống hỗ trợ tổ chức cuộc họp theo dự án, chia sẻ bằng liên kết, xuất biên bản ở các định dạng TXT, SRT, VTT, JSON, DOCX và gói cước thanh toán qua VietQR.

Phạm vi đồ án không bao gồm phiên âm thời gian thực trong lúc đang nói, huấn luyện mô hình nhận dạng tiếng nói hay mô hình ngôn ngữ từ đầu, tìm kiếm xuyên nhiều cuộc họp, ứng dụng di động gốc và lưu trữ đối tượng phân tán. Đồ án cũng không thay thế bước hiệu đính của con người: hệ thống được thiết kế để con người luôn là người quyết định cuối cùng.

## 1.3 Định hướng giải pháp

Đồ án giải quyết bài toán theo hướng ứng dụng web nhiều dịch vụ, kết hợp dịch vụ AI trên đám mây với các mẫu thiết kế bảo đảm tính toàn vẹn dữ liệu. Nhận dạng tiếng nói và phân tách người nói được giao cho dịch vụ Gladia qua API, còn tóm tắt, hỏi đáp và điều khiển tác tử dùng mô hình Gemini hoặc OpenAI. Lý do lựa chọn là các thực nghiệm tự vận hành mô hình PhoWhisper và pyannote ở giai đoạn đầu của đồ án đòi hỏi GPU, trong khi mục tiêu triển khai là một máy chủ CPU; dùng API giúp phần tự vận hành gọn nhẹ và có thể thay nhà cung cấp mà không đổi logic nghiệp vụ.

Giải pháp gồm giao diện Next.js, dịch vụ nghiệp vụ FastAPI sở hữu toàn bộ dữ liệu và phân quyền, dịch vụ AI FastAPI không giữ trạng thái nghiệp vụ, hàng đợi Celery trên Redis cho tác vụ dài, và PostgreSQL kèm pgvector để lưu cả dữ liệu quan hệ lẫn vector. Hỏi đáp dùng kỹ thuật truy hồi tăng cường sinh (RAG) với truy hồi lai kết hợp tìm kiếm vector và tìm kiếm toàn văn, hợp nhất bằng Reciprocal Rank Fusion. Trợ lý cuộc họp là một tác tử theo mẫu ReAct xây dựng bằng LangGraph, gọi công cụ của dịch vụ nghiệp vụ bằng token ủy quyền.

Đóng góp chính của đồ án gồm bốn giải pháp được trình bày chi tiết ở Chương 5: cơ chế "đề xuất trước, ghi sau" cho tác tử AI cùng token ủy quyền giới hạn trong một cuộc họp; tầng lệnh biên tập transcript có phiên bản, khóa lạc quan và hoàn tác; quy trình xử lý nền bền vững dựa trên transactional outbox và máy trạng thái; và điểm phân quyền duy nhất dùng chung cho giao diện, tác vụ nền và tác tử. Kết quả là một ứng dụng chạy được bằng Docker Compose trên một máy chủ, hoàn thành các luồng nghiệp vụ chính và được kiểm chứng bằng 578 ca kiểm thử tự động.

## 1.4 Bố cục đồ án

Phần còn lại của báo cáo đồ án tốt nghiệp này được tổ chức như sau.

Chương 2 trình bày kết quả khảo sát hiện trạng nhu cầu lập biên bản cuộc họp và các sản phẩm tương tự, từ đó xác định tác nhân và chức năng của hệ thống bằng biểu đồ use case tổng quát và các biểu đồ phân rã. Chương này mô tả hai quy trình nghiệp vụ quan trọng là lập biên bản từ tệp ghi âm và duyệt đề xuất của trợ lý, đặc tả chi tiết sáu use case chính, và kết thúc bằng các yêu cầu phi chức năng được phân loại theo mô hình chất lượng ISO/IEC 25010.

Chương 3 giới thiệu nền tảng lý thuyết và công nghệ được sử dụng. Phần lý thuyết gồm nhận dạng tiếng nói và phân tách người nói, truy hồi tăng cường sinh với tìm kiếm lai, tác tử mô hình ngôn ngữ lớn và nguy cơ chèn lệnh gián tiếp, cùng các mẫu thiết kế cho tính toàn vẹn dữ liệu. Phần công nghệ phân tích mỗi công nghệ giải quyết yêu cầu nào ở Chương 2 và lý do chọn so với phương án thay thế.

Chương 4 trình bày thiết kế kiến trúc, thiết kế chi tiết giao diện, lớp và cơ sở dữ liệu, quá trình xây dựng ứng dụng, kiểm thử và triển khai. Kiến trúc được mô tả bằng biểu đồ thành phần và biểu đồ gói; thiết kế lớp được minh họa bằng biểu đồ lớp và biểu đồ tuần tự cho ba use case quan trọng.

Chương 5 trình bày các giải pháp và đóng góp nổi bật của đồ án. Mỗi giải pháp được trình bày theo trình tự bài toán, giải pháp và kết quả, tập trung vào cơ chế an toàn cho tác tử AI, mô hình phiên bản transcript, quy trình xử lý nền bền vững và điểm phân quyền tập trung.

Chương 6 tổng kết kết quả đạt được so với mục tiêu, so sánh với các sản phẩm tương tự, nêu những phần chưa hoàn thành và đề xuất hướng phát triển.

---

[Trang trước: Danh mục thuật ngữ](08-danh-muc-thuat-ngu-va-tu-viet-tat.md) | [Trang sau: Chương 2](20-chuong-2-khao-sat-va-phan-tich-yeu-cau.md)
