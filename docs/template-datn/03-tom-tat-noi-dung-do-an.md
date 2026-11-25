<div align="center">

# TÓM TẮT NỘI DUNG ĐỒ ÁN

</div>

<!-- Yêu cầu của mẫu: 200-350 từ, viết thành đoạn văn, theo trình tự (i) vấn đề, (ii) hướng tiếp cận, (iii) tổng quan giải pháp, (iv) đóng góp và kết quả. -->

Sau mỗi cuộc họp, người tham gia thường phải nghe lại bản ghi để lập biên bản, tổng hợp quyết định và xác định đầu việc; công việc này tốn thời gian và dễ bỏ sót. Các sản phẩm ghi chú cuộc họp bằng trí tuệ nhân tạo hiện có phần lớn hoạt động như dịch vụ đóng, hỗ trợ tiếng Việt chưa đồng đều, và khi trợ lý AI tự sửa nội dung thì người dùng khó kiểm chứng hay hoàn tác. Đồ án hướng tới một ứng dụng web xử lý cuộc họp tiếng Việt, trong đó mọi câu trả lời của AI có trích dẫn tới đoạn hội thoại và mốc thời gian, còn mọi thay đổi dữ liệu do AI đề xuất phải được con người duyệt. Hướng tiếp cận được chọn là dùng dịch vụ nhận dạng tiếng nói và phân tách người nói trên đám mây (Gladia) cùng mô hình ngôn ngữ lớn (Gemini hoặc OpenAI) qua API, thay cho việc tự vận hành mô hình trên GPU, để toàn bộ phần tự triển khai chạy được trên một máy chủ CPU. Hệ thống gồm giao diện Next.js, dịch vụ nghiệp vụ FastAPI, dịch vụ AI FastAPI và hàng đợi Celery; tệp ghi âm được xử lý nền qua cơ chế transactional outbox, transcript được lập chỉ mục trong PostgreSQL với pgvector để truy hồi lai kết hợp vector và toàn văn. Đóng góp chính của đồ án gồm: một tác tử trợ lý cuộc họp theo mẫu ReAct chỉ được tạo đề xuất, hoạt động bằng token ủy quyền giới hạn trong một cuộc họp; một tầng lệnh biên tập transcript có phiên bản, khóa lạc quan và hoàn tác; một quy trình xử lý nền bền vững trước sự cố hàng đợi; và một điểm phân quyền duy nhất cho giao diện, tác vụ nền và tác tử. Sản phẩm hoàn thành các luồng chính từ tải lên tới xuất biên bản và vượt qua 578 ca kiểm thử tự động.

<div align="right">

Sinh viên thực hiện<br>
*(Ký và ghi rõ họ tên)*

</div>

---

[Trang trước: Lời cảm ơn](02-loi-cam-on.md) | [Trang sau: Abstract](04-abstract.md)
