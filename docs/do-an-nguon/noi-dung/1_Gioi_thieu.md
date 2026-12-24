# GIỚI THIỆU ĐỀ TÀI

## Đặt vấn đề {#sec:c1-1}

Sau mỗi cuộc họp, thứ còn dùng được là biên bản: nhóm đã bàn gì, chốt gì, ai làm việc gì và hạn khi nào. Để có biên bản này, một người phải vừa nghe vừa ghi, hoặc ngồi nghe lại bản ghi âm rồi gõ thành văn bản. Với cuộc họp một giờ có nhiều người nói xen nhau, việc nghe lại rất mất thời gian mà vẫn dễ sót ý hoặc ghi nhầm người nói.

Khó khăn không chỉ nằm ở lúc viết biên bản. Trước buổi họp, nhiều người không nhớ lần trước đã chốt điều gì. Trong lúc họp, người vào muộn không biết nhóm đang bàn tới đâu. Họp xong, việc được giao nằm trong biên bản mà người phụ trách không để ý. Khi đã có vài chục cuộc họp, muốn tìm lại một chi tiết như "hạn nộp là ngày nào", người dùng phải nhớ đúng buổi họp rồi tua lại từng đoạn ghi âm.

Nhận dạng tiếng nói tự động (ASR) và mô hình ngôn ngữ lớn (LLM) có thể làm thay phần lớn việc nghe và ghi, nhưng nếu chỉ ghép chúng lại với nhau thì kết quả chưa dùng được ngay. Hội thoại tiếng Việt nhiều người vẫn bị nhận dạng sai, nên phải có chỗ để người dùng nghe lại và sửa. Mô hình ngôn ngữ đôi khi trả lời trôi chảy nhưng sai với nội dung cuộc họp, hiện tượng này gọi là ảo giác [@hallucination], nên câu trả lời cần kèm nguồn để kiểm tra. Khi trợ lý AI được phép sửa dữ liệu, chỉ cần nó hiểu sai một yêu cầu, hoặc trong cuộc họp có người đọc một câu lệnh cài sẵn, biên bản có thể bị đổi mà không ai biết [@greshake].

Từ những vướng mắc đó, đồ án chọn đề tài xây dựng một ứng dụng hỗ trợ cuộc họp tiếng Việt, trong đó AI làm phần việc tốn công còn con người vẫn là người quyết định nội dung cuối cùng.

## Mục tiêu và phạm vi đề tài {#sec:c1-2}

Các sản phẩm hiện có đi theo hai hướng. Hướng thứ nhất là tính năng tóm tắt nằm sẵn trong nền tảng họp trực tuyến như Microsoft Teams Premium [@teams]. Hướng thứ hai là dịch vụ ghi chú độc lập như Fireflies.ai [@fireflies] và Otter.ai [@otter]. Các sản phẩm này dễ dùng và khá hoàn thiện, nhưng đều là dịch vụ đóng. Người dùng phải đưa toàn bộ nội dung họp lên hạ tầng của nhà cung cấp, và mức hỗ trợ tiếng Việt mỗi nơi một khác.

Đồ án xây dựng Meeting Voice Assistant, một ứng dụng web có thể tự triển khai, phục vụ từ lúc chuẩn bị đến sau khi họp xong. Mục tiêu đầu tiên là phòng họp: người dùng lên lịch, mời người, vào phòng bằng mã, thay nhau ghi âm và thấy chữ hiện ra khi đang nói. Mục tiêu tiếp theo là xử lý nội dung: chuyển bản ghi thành transcript có tên người nói, tóm tắt, tách đầu việc và cho phép sửa mà không mất bản cũ. Mục tiêu thứ ba là trợ lý AI có thể trả lời câu hỏi kèm trích dẫn nghe lại được, đồng thời thực hiện yêu cầu của người dùng dưới dạng đề xuất chờ duyệt. Cuối cùng, kết quả của các cuộc họp phải dùng tiếp được: tìm kiếm, giao việc, xuất tài liệu và quản lý theo dự án.

Đồ án sử dụng các mô hình AI có sẵn và không huấn luyện mô hình mới. Phòng họp dành cho nhóm đang ngồi cùng nhau hoặc đã có kênh thoại riêng, nên hệ thống không truyền hình ảnh và âm thanh giữa các thành viên. Ứng dụng di động riêng và bot tham gia Google Meet hay Zoom cũng nằm ngoài phạm vi.

## Định hướng giải pháp {#sec:c1-3}

Ban đầu, đồ án chạy thử PhoWhisper và pyannote.audio trên Kaggle để tự phiên âm và phân tách người nói. Cách này giữ được dữ liệu trên máy chủ riêng nhưng cần GPU, trong khi hệ thống hướng tới một máy chủ thông thường chỉ có CPU. Vì vậy, đồ án dùng dịch vụ Gladia cho transcript chính thức, còn bản nháp hiện trong lúc họp do mô hình Zipformer chạy ngay trên CPU của máy chủ.

Phần hỏi đáp dùng kỹ thuật truy hồi tăng cường sinh (RAG): hệ thống tìm các đoạn transcript liên quan trước rồi mới để mô hình trả lời. Trợ lý là một agent xây dựng bằng LangGraph, có thể tự chọn công cụ để tra cứu hoặc soạn đề xuất. Giao diện viết bằng Next.js, backend và AI service viết bằng FastAPI, dữ liệu lưu trong PostgreSQL và MinIO, toàn bộ được đóng gói bằng Docker Compose.

Phần được tập trung nhiều nhất là làm sao để các thành phần trên chạy cùng nhau mà dữ liệu vẫn đúng. Trợ lý chỉ được đề xuất, người dùng duyệt thì dữ liệu mới thay đổi. Nhiều người thay nhau ghi âm nhưng bản ghi vẫn liền mạch, kể cả khi mất mạng. Mỗi lần sửa transcript đều có lịch sử và hoàn tác được. Các giải pháp này được trình bày kỹ ở Chương [[chapter:SolutionAndContribution]].

## Bố cục đồ án {#sec:c1-4}

Phần còn lại của báo cáo gồm năm chương và hai phụ lục. Chương [[chapter:Related_works]] khảo sát các công cụ liên quan, so sánh quy trình trước và sau khi áp dụng hệ thống, sau đó phân tích các use case và đặc tả năm use case quan trọng nhất. Chương [[chapter:Methodology]] trình bày lý thuyết và công nghệ được sử dụng, kèm lý do lựa chọn. Chương [[chapter:Experiment]] mô tả kiến trúc, thiết kế chi tiết, ứng dụng đã xây dựng, cách kiểm thử và triển khai. Chương [[chapter:SolutionAndContribution]] đi sâu vào sáu giải pháp nổi bật của đồ án. Chương [[chapter:conclusion]] tổng kết và nêu hướng phát triển. Phụ lục [[chapter:PhuLucA]] bổ sung danh sách công cụ của trợ lý và một số màn hình, Phụ lục [[chapter:PhuLucUC]] đặc tả các use case còn lại.
