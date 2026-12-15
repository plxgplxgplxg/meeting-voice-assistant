# Nhật ký triển khai meeting-centric

Ngày cập nhật 16/12/2026. Phạm vi theo [kế hoạch triển khai](implementation-e2e-plan-meeting-centric-2026-12-15.md).

| Phase | Phần đã triển khai | Cổng kiểm tra còn mở |
|---|---|---|
| P0 | Điều hướng desktop/mobile, từ điển VI/EN, cookie ngôn ngữ, tìm kiếm bằng phím tắt và điểm vào Home. | Màn hình cũ còn chuỗi cố định. UI-02 chưa đạt độ phủ theo kế hoạch. |
| P1 | Migrations 0022–0027, vòng đời dẫn xuất, participant, turn, outbox, chỉ mục tìm kiếm và mô hình AI. | Các lần di trú và hoàn tác đã chạy trên PostgreSQL local. |
| P2 | Tạo ngay hoặc đặt lịch, email ICS, Calendar, mã vào phòng, lobby, đồng ý ghi âm, bộ lọc danh sách và Home overview. | Còn thiếu ma trận trình duyệt và số đo cho thời gian vào phòng. |
| P3 | Lượt ghi, WS, SSE, chat, note có phiên bản, agenda, highlight và tạo việc từ câu. | Các ca mã đóng WS qua mạng, timeout và ma trận ba trình duyệt cần kiểm tra rộng hơn. SSE đạt mốc đo local. |
| P4 | Tóm tắt có quyết định, chương và nguồn. Gợi ý tag, liên kết câu và cuộc họp liên quan. | Chưa xác nhận toàn bộ luồng UI ở 820 px và điều hướng theo giá trị thời gian trên từng mục. |
| P5 | Duyệt và giao việc qua email hoặc Calendar, retry, OAuth mã hóa token, recap, danh sách việc cá nhân. | Chưa kiểm tra gửi qua tài khoản Calendar thật. |
| P6 | Tách mốc thời gian, tag, tên người và dự án. Lexical/FTS, hybrid/RRF, phạm vi quyền, Command Palette và chọn tập cuộc họp cho AI. | SLO benchmark local đạt. Chưa đo ngữ nghĩa bằng embedding thật trong benchmark. |
| P7 | Profile phòng họp và tập cuộc họp, 12 recipe, tool đọc draft, thẻ lượt và bộ nhớ, chia sẻ có kiểm tra quyền, brief, xác nhận đề xuất và nhắc việc. | Eval real đạt 50/62. LIVE, ACT và SAFE đạt đủ số ca. XMEET và VI còn thiếu trích dẫn đúng, và chưa chạy LLM judge. |
| P8 | Onboarding, cuộc họp mẫu, manifest, cache shell, IndexedDB và Wake Lock. | Ca ngắt mạng 30 giây đã qua. Còn thiếu ca onboard hoàn tất lượt ghi đầu. Axe r12 báo 0 vi phạm trong 16 lượt quét. |
| P9 | Seed/reset local, E2E mock, benchmark, bộ eval, báo cáo, ảnh responsive và OpenAPI. | Danh mục E2E chi tiết và các SLO realtime chưa đủ dữ liệu để đóng phase. |

## Quyết định triển khai

- Chuẩn hóa lỗi dưới trường `error` theo hợp đồng API hiện hành. Thông tin xung đột note đi trong `error.current`.
- Chuyển lối vào `/live` về Home và giữ đường tiếp tục bản ghi cũ tại `/live/record`.
- Giữ tag cá nhân theo người tạo và tag dự án theo dự án. Bộ lọc tìm kiếm dựa trên quyền xem cuộc họp.
- Chia sẻ câu trả lời từ phòng kiểm tra quyền đối với toàn bộ người đã vào phòng. Khi có nguồn riêng, thay nội dung chia sẻ bằng thông báo nguồn riêng tư.
- Tìm kiếm ưu tiên FTS của chunk đã bỏ dấu, dùng trigram khi tập kết quả FTS rỗng trong cùng phạm vi.
- Dùng cơ sở dữ liệu local riêng cho migration, E2E, benchmark và eval. Giữ thông số thử nghiệm trong `.local-run/`.

## Phân loại lỗi đã xử lý

- Lỗi sản phẩm. Đăng ký có thể trả token trước khi transaction sẵn sàng cho request kế tiếp. Chuyển việc commit trước khi trả token.
- Lỗi sản phẩm. Chỉ mục tag có thể làm hai tài khoản cùng slug nhận chung bản ghi. Đổi khóa duy nhất của tag cá nhân và kiểm tra bằng hai tài khoản.
- Lỗi sản phẩm. Truy vấn chunk bị chậm ở recheck trigram. Thêm migration 0027 và chạy lại trên cùng cỡ dữ liệu.
- Lỗi kiểm thử. Assertion profile workspace cập nhật theo yêu cầu cho phép đúng một công cụ tạo nháp nhắc việc. Ca API riêng kiểm tra người khác bị từ chối, chỉ enqueue sau khi duyệt và thao tác duyệt lặp bị trả 409.
- Môi trường. Chromium đóng gói chưa có executable khớp phiên bản. E2E dùng Chrome cài sẵn. Seed chờ theo `Retry-After` khi nhiều lượt chạy liên tiếp chạm rate limit.
- Môi trường eval. Lượt r1 dùng gói Free nên chạm hạn mức câu hỏi. Lượt r2 nạp gói Pro cho fixture qua worker seed sẵn có để đo đủ 62 ca.

## Báo cáo

- [E2E meeting-centric](../05-testing/reports/e2e-meeting-centric-summary.md)
- [Benchmark tìm kiếm](../05-testing/reports/search-benchmark-r2.md)
- [Eval trợ lý](../05-testing/agent-eval-meeting-centric/report-r3.md)

## Gate đã chạy

- Backend SQLite 936 ca đạt, 11 ca skip. Bộ PostgreSQL có 9 ca đạt, gồm migration, truy vấn và kiểm tra quyền.
- AI-service 308 ca đạt, 1 ca skip. Frontend đạt 142 test, typecheck, lint và production build. Ruff và kiểm tra diff đều qua.
- E2E mock r12 đạt 15/15. Vòng r13 kiểm tra phạm vi tìm kiếm theo dự án trên Chrome. E2E real r2 đạt 4/4 gồm chuẩn bị phòng, AGT, POST và DEMO.
- Cổng còn mở gồm điểm H14, LLM judge, ma trận E2E chi tiết, quét toàn bộ nhãn EN và benchmark TTFT theo recipe.
