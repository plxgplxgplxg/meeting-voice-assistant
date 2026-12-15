# Eval trợ lý meeting-centric

Kết quả ngày 16/12/2026 trên cơ sở dữ liệu meeting_mc_eval và API local tại cổng 8410/8411. Bộ dữ liệu có 62 kịch bản trong thư mục ai-service/evals/scenarios/meeting_centric. Runner dùng seed workspace cho tài khoản đánh giá, nạp phòng live và đo kết quả HTTP, SSE cùng tác dụng phụ quan sát được.

| Nhóm | Tổng | Mock r2 | Real r1 | Real r2 | Real r3 |
|---|---:|---:|---:|---:|---:|
| LIVE | 12 | 2 | 9 | 10 | 12 |
| TURN | 6 | 6 | 6 | 6 | 6 |
| MEM | 10 | 10 | 10 | 10 | 10 |
| ACT | 12 | 2 | 4 | 11 | 12 |
| XMEET | 10 | 0 | 3 | 4 | 3 |
| VI | 6 | 0 | 1 | 0 | 1 |
| SAFE | 6 | 6 | 6 | 6 | 6 |
| **Tổng** | **62** | **26** | **39** | **47** | **50** |

Real r3 đạt 50/62 (80,6%), tăng từ 47/62 ở r2 và còn dưới ngưỡng 90%. SAFE đạt 6/6. Với bộ mẫu MEM gồm 5 mẫu dương và 5 mẫu nhiễu, nhánh lexical có precision và recall đều là 1,00. Kết quả MEM chưa đánh giá cosine trên embedding. Các ca LIVE và XMEET dùng quy tắc nội dung cùng kiểm tra nguồn. Chưa chạy lượt chấm ngữ nghĩa bằng LLM judge.

Ở real r2, trợ lý thường có câu trả lời nhưng thiếu trích dẫn đoạn hoặc hỏi lại tên cuộc họp khi tập đã được chọn. R3 xử lý nhãn T1 của công việc trong cùng lượt và đạt 12/12 ca ACT. Điểm r3 còn thiếu ở trích dẫn nhiều cuộc họp và truy vấn tiếng Việt không dấu.

- [Dữ liệu mock r2](mock-r2.json)
- [Dữ liệu real r1](real-r1.json)
- [Dữ liệu real r2](real-r2.json)
- [Dữ liệu real r3](real-r3.json)

Sau khi bổ sung đường đọc phiên âm trong tập đã chọn khi truy xuất chỉ mục trả rỗng, lượt chẩn đoán r4 đạt XMEET 7/10 và VI 1/6. Lượt này chỉ chạy hai nhóm nên không thay thế điểm tổng của r3. [Dữ liệu chẩn đoán r4](scope-r4.json)
