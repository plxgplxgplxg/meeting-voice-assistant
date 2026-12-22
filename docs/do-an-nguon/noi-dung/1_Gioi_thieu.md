# GIỚI THIỆU ĐỀ TÀI

## Đặt vấn đề {#sec:c1-1}

Giá trị của một cuộc họp nằm ở những gì còn giữ lại được sau đó: nội dung đã thảo luận, quyết định đã thống nhất, đầu việc và người phụ trách. Để có những kết quả này, người thư ký phải vừa nghe vừa ghi, hoặc nghe lại toàn bộ bản ghi. Với cuộc họp dài một giờ, việc nghe lại, xác định ai nói gì rồi viết thành văn bản mất thêm nhiều thời gian, và thông tin vẫn dễ bị bỏ sót khi nhiều người nói xen nhau.

Khó khăn không chỉ nằm ở lúc lập biên bản. Trước cuộc họp, người tham dự thường không nhớ buổi trước đã chốt điều gì. Trong cuộc họp, người vào muộn không biết nhóm đã bàn tới đâu. Sau cuộc họp, đầu việc nằm lại trong biên bản mà không tới người phụ trách. Khi số cuộc họp tăng lên, muốn tìm lại một chi tiết như "hạn nộp là ngày nào", người dùng phải nhớ đúng buổi họp rồi tua lại bản ghi.

Nhận dạng tiếng nói tự động (ASR) và mô hình ngôn ngữ lớn (LLM) có thể đảm nhận một phần công việc trên, nhưng cũng đặt ra ba vấn đề mới. Thứ nhất, nhận dạng tiếng Việt trong hội thoại nhiều người vẫn còn lỗi nên cần con người hiệu đính. Thứ hai, mô hình ngôn ngữ có thể viết trôi chảy nhưng sai với nguồn, hiện tượng được gọi là ảo giác [@hallucination], nên câu trả lời phải có căn cứ để kiểm tra. Thứ ba, khi trợ lý AI được phép thao tác trên dữ liệu, một yêu cầu bị hiểu sai hoặc một câu lệnh độc hại lẫn trong cuộc họp có thể khiến nó sửa biên bản hay gửi thông tin ra ngoài mà người dùng không biết [@greshake].

Giải quyết được các vấn đề này, các nhóm đồ án, nhóm phát triển sản phẩm và người quản lý dự án sẽ bớt thời gian lập biên bản và theo dõi được quyết định qua nhiều buổi họp, trong khi vẫn là người quyết định nội dung cuối cùng. Cách tiếp cận tương tự cũng áp dụng được cho những công việc cần biến lời nói thành tài liệu có kiểm chứng, chẳng hạn phỏng vấn hoặc hội thảo chuyên môn.

## Mục tiêu và phạm vi đề tài {#sec:c1-2}

Các sản phẩm hỗ trợ cuộc họp hiện nay thuộc hai nhóm. Nhóm thứ nhất là tính năng tóm tắt gắn trong nền tảng họp trực tuyến, tiêu biểu là Microsoft Teams Premium [@teams]. Nhóm thứ hai là dịch vụ ghi chú độc lập như Fireflies.ai [@fireflies] và Otter.ai [@otter]. Cả hai nhóm đều có trải nghiệm hoàn thiện, nhưng là dịch vụ đóng, dữ liệu nằm trên hạ tầng của nhà cung cấp và mức hỗ trợ tiếng Việt không đồng đều.

Từ đánh giá trên, đồ án tập trung vào ba hạn chế: (i) thiếu một ứng dụng tự triển khai được và ưu tiên tiếng Việt; (ii) câu trả lời của trợ lý AI chưa gắn chặt với bằng chứng nghe lại được; (iii) việc để AI thao tác trên nội dung chưa đi kèm cơ chế duyệt, lịch sử và hoàn tác đủ chặt.

Mục tiêu của đồ án là xây dựng Meeting Voice Assistant, một ứng dụng web hỗ trợ trọn vòng đời cuộc họp tiếng Việt với bốn nhóm chức năng. Nhóm thứ nhất phục vụ trước và trong cuộc họp: lên lịch, mời người, vào phòng bằng mã, ghi âm theo lượt với bản nháp hiện dần. Nhóm thứ hai xử lý nội dung: phiên âm có phân tách người nói, tóm tắt, tách đầu việc và biên tập transcript có phiên bản. Nhóm thứ ba là trợ lý AI, trả lời kèm trích dẫn tua được về âm thanh gốc và thực hiện yêu cầu dưới dạng đề xuất chờ duyệt. Nhóm thứ tư khai thác kết quả: tìm kiếm liên cuộc họp, giao việc, sinh tài liệu, tổ chức theo dự án và quản lý gói cước.

Về phạm vi, đồ án không huấn luyện mô hình từ đầu, không truyền hình ảnh và âm thanh hội nghị giữa các thành viên, không làm ứng dụng di động gốc và không có bot tham gia nền tảng họp khác. Phòng họp dành cho nhóm đang ngồi cùng nhau hoặc đã có kênh thoại riêng.

## Định hướng giải pháp {#sec:c1-3}

Để đạt mục tiêu ở mục [[sec:c1-2]], đồ án chọn hướng xây dựng một ứng dụng web nhiều dịch vụ, gọi mô hình AI có sẵn qua API và dùng các mẫu thiết kế bảo đảm toàn vẹn dữ liệu. Hướng này phù hợp với điều kiện một máy chủ không có GPU, đồng thời dồn công sức vào phần mà các sản phẩm hiện có còn thiếu là bằng chứng và quyền kiểm soát của con người.

Cụ thể, phiên âm chính thức do dịch vụ Gladia đảm nhiệm, bản nháp do mô hình Zipformer streaming chạy cục bộ trên CPU. Chức năng hỏi đáp dựa trên truy hồi tăng cường sinh (RAG), kết hợp tìm kiếm vector và toàn văn. Trợ lý là tác tử theo mẫu ReAct xây dựng bằng LangGraph, chọn công cụ theo ngữ cảnh và gọi dịch vụ nghiệp vụ bằng token ủy quyền. Toàn bộ hệ thống gồm giao diện Next.js, dịch vụ nghiệp vụ và dịch vụ AI viết bằng FastAPI, hàng đợi Celery trên Redis, PostgreSQL kèm pgvector và kho đối tượng MinIO, được đóng gói bằng Docker Compose.

Đồ án có sáu đóng góp chính: (i) cơ chế "đề xuất trước, ghi sau" cùng token ủy quyền giới hạn phạm vi cho tác tử AI; (ii) trợ lý bám theo vòng đời cuộc họp; (iii) giao thức ghi âm theo lượt không mất âm thanh; (iv) phiên bản transcript có khóa lạc quan và hoàn tác; (v) xử lý nền bền vững với transactional outbox; (vi) điểm phân quyền duy nhất cho giao diện, tác vụ nền và tác tử. Kết quả là một ứng dụng chạy được đầu cuối, được kiểm chứng bằng 1.386 ca kiểm thử tự động và các bộ đánh giá trên mô hình thật.

## Bố cục đồ án {#sec:c1-4}

Phần còn lại của báo cáo đồ án tốt nghiệp này được tổ chức như sau.

Chương [[chapter:Related_works]] khảo sát người dùng và các sản phẩm tương tự, từ đó xác định chức năng của hệ thống. Chương này trình bày biểu đồ use case, quy trình nghiệp vụ, đặc tả năm use case quan trọng nhất và các yêu cầu phi chức năng.

Chương [[chapter:Methodology]] giới thiệu nền tảng lý thuyết và công nghệ, gồm nhận dạng tiếng nói, truy hồi tăng cường sinh, tác tử mô hình ngôn ngữ lớn và các mẫu thiết kế về toàn vẹn dữ liệu. Với mỗi phần, chương so sánh các phương án và giải thích lựa chọn của đồ án.

Chương [[chapter:Experiment]] trình bày thiết kế kiến trúc, thiết kế chi tiết, kết quả xây dựng ứng dụng, kiểm thử, đánh giá trên mô hình thật và phương án triển khai.

Chương [[chapter:SolutionAndContribution]] phân tích sáu giải pháp mà sinh viên coi là đóng góp nổi bật, mỗi giải pháp gồm bài toán, cách giải quyết và kết quả đạt được.

Chương [[chapter:conclusion]] tổng kết những gì đã làm được và chưa làm được, rút ra bài học và đề xuất hướng phát triển. Cuối quyển, Phụ lục [[chapter:PhuLucA]] cung cấp thiết kế và kết quả bổ sung, Phụ lục [[chapter:PhuLucUC]] đặc tả các use case còn lại.
