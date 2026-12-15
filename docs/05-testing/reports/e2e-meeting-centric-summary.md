# Kiểm thử E2E meeting-centric

Ngày 16/12/2026. Các phép thử chạy trên stack local cô lập với PostgreSQL, Redis và hộp thư file. Vòng real dùng giọng tổng hợp tiếng Việt với Gladia và trợ lý thật. Các thao tác email và Calendar trong kiểm thử đi qua adapter giả.

## Kết quả theo nhóm

| Nhóm | Mock r12 | Real r2 | Phạm vi đã quan sát |
|---|---:|---:|---|
| LIFE | 2/2 | — | Lịch, ICS, quyền nhìn thấy và rate limit mã phòng |
| ROOM | 4/4 | 1/1 | Lobby, consent, chuyển lượt, race, chat, note, đo SSE và ghi khi mất mạng |
| POST | 1/1 | 1/1 | Transcript, quyết định, chương, đề xuất tag và recap |
| TASK | 1/1 | — | Giao việc, Calendar, cập nhật trạng thái và phân quyền |
| SRCH | 1/1 | — | Bỏ dấu, lỗi chính tả, tag và phạm vi quyền |
| AGT | 1/1 | 1/1 | Câu hỏi live có nguồn, phiên riêng, sai recipe và khóa AI |
| SEC | 1/1 | — | Người ngoài, phiên cá nhân và quyền sở hữu tag |
| ONB | 1/1 | — | Điều hướng lần đầu và lưu lựa chọn khi tải lại |
| DEMO | 1/1 | 1/1 | Cuộc họp mẫu, transcript, tóm tắt và cách ly tài khoản |
| UI | 2/2 | — | Ba ngữ cảnh trình duyệt, 48 ảnh, kiểm tra tràn ngang và axe |
| **Tổng** | **15/15** | **4/4** | Kịch bản đã chạy |

- [Kết quả mock r12](e2e-meeting-centric-mock-r12.json)
- [Vòng bổ sung SRCH-04 và hai ca chuẩn bị r13](e2e-meeting-centric-mock-r13.json)
- [Kết quả real r2](e2e-meeting-centric-real-r2.json)
- [Ảnh 48 tổ hợp màn hình, kích thước và ngôn ngữ](e2e-mc-shots/)
- [Chi tiết axe r12](e2e-meeting-centric-axe-r12.json)

## Latency local

SSE ghi nhận năm mẫu mỗi loại sau khi mở stream. Thời gian máy chủ từ snapshot phòng dùng để ước lượng lệch đồng hồ. p95 trên năm mẫu là giá trị cao nhất.

| Đo lường | p50 | p95 | Mốc yêu cầu |
|---|---:|---:|---:|
| Draft segment qua SSE | 19,53 ms | 34,39 ms | p50 ≤ 3 s |
| Chat qua SSE | 19,47 ms | 22,38 ms | ≤ 500 ms |
| Chuyển lượt qua SSE | 11,62 ms | 21,83 ms | ≤ 1 s |
| Lexical trên corpus benchmark | 131,28 ms | 294,58 ms | p95 ≤ 300 ms |
| Hybrid trên corpus benchmark | 135,59 ms | 297,82 ms | p95 ≤ 800 ms |

Trong ROOM-15, trình duyệt mất mạng 30 giây khi đang ghi. Audio đã lưu tăng từ 5,0 lên 35,3 giây sau khi kết nối lại và dừng lượt.

Hai hàng tìm kiếm đo trong tiến trình API và gồm embedding giả trong chế độ hybrid. Chưa chạy phép đo TTFT 10 lần cho từng recipe. [Báo cáo search](search-benchmark-r2.md)

## Ca lỗi trong các vòng sửa

| Vòng | Phân loại | Quan sát | Xử lý |
|---|---|---|---|
| Mock r1 | Môi trường | Chromium đóng gói không có executable khớp | Chạy lại trên Chrome cài sẵn |
| Mock r7 | Sản phẩm | Join tức thì có thể nhận 404 ngay sau khi tạo phòng | Commit các thao tác tạo phòng và đổi quyền trước khi trả thành công |
| Real r1, AGT | Sản phẩm | Model trả lời câu hỏi hiện tại như thể người dùng hỏi cuộc họp trước | Cung cấp cửa sổ draft của phòng và giữ nguồn theo thứ tự câu |
| Real r1, POST | Kiểm thử | Gladia nhận đúng ngày nhưng phiên âm “hạn chốt” và “thứ 6” | Kiểm tra cả hai cách ghi của cùng dữ kiện, giữ assertion phải có hạn thứ sáu |

Axe r12 báo 0 vi phạm ở 16 lượt quét, gồm tám màn ở 1440 px với hai ngôn ngữ. Ma trận ảnh chụp thêm ở 390 px và 820 px. Việc kiểm tra tất cả chuỗi hiển thị đã dịch sang EN thuộc UI-02 và chưa có kết quả.

## Truy vết góp ý

| Mục tiêu | Tính năng | Ca hoặc chứng cứ |
|---|---|---|
| Cuộc họp là điểm vào chính | Home overview, đặt lịch, lọc giai đoạn, join và lobby | LIFE-02, LIFE-06, ROOM-SMOKE, ONB-01 |
| Nhiều người ghi theo lượt trong cùng một cuộc họp | RecordingTurn, hạn chế WS theo người giữ lượt, SSE | ROOM-SMOKE, ROOM-05, ROOM-15, ROOM-LATENCY |
| Hậu xử lý và quản lý công việc | Quyết định, timeline, liên kết nguồn, gán việc, recap | POST-SMOKE, TASK-SMOKE |
| Tìm lại cuộc họp và dữ kiện | Bỏ dấu, lỗi chính tả, thời gian, tag, tập cuộc họp | SRCH-SMOKE, benchmark |
| Trợ lý AI hỗ trợ trước, trong và sau họp | Brief, recipe, trợ lý phòng, thẻ và xác nhận đề xuất | AGT-SMOKE và [eval 62 ca](../agent-eval-meeting-centric/report-r3.md) |
| Giao diện dễ dùng trên nhiều thiết bị | Điều hướng đáp ứng, onboarding, ngôn ngữ, theme và focus | UI-SMOKE, UI-01, axe |

Ma trận ở mục 7.5 của kế hoạch có nhiều kịch bản chi tiết hơn các ca trong bảng. Chưa có kết quả cho toàn bộ ma trận, kiểm tra dịch UI-02 và nhịp demo đầy đủ. Vòng bổ sung r13 xác nhận SRCH-04 trên trình duyệt khi thu hẹp tìm kiếm vào dự án rồi mở rộng ra toàn bộ cuộc họp được phép xem. H14 phải đạt ít nhất 90% để đóng cổng chất lượng.
