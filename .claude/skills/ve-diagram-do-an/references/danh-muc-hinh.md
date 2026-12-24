# Danh mục 30 hình

Thứ tự trong bảng là thứ tự vẽ. Nguồn của mỗi hình: `docs/do-an-nguon/so-do/src/<tên>.puml`. Trong thư mục đó có các `.puml` khác không nằm trong bảng: đó là bản cũ, không vẽ.

## Cỡ hình

Vùng chữ của quyển rộng 15 cm, cao khoảng 25 cm. Hình càng rộng thì chữ khi in càng nhỏ, nên:

- Đặt cỡ chữ **14** cho mọi chữ trong hình (mặc định 12 và 11 quá nhỏ khi in).
- `Tối đa` là bề rộng lớn nhất (đơn vị canvas) mà chữ in ra vẫn từ 7,5 pt. `Đích` là cỡ của hình hiện có, nên bám theo.
- Chiều cao không quá 1110 đơn vị.
- `Tỉ lệ` là phần bề rộng trang mà quyển đang dành cho hình. Hình cần rộng hơn thì có thể tăng tỉ lệ này, sau đó kiểm tra lại số trang.

| # | Tên | Chương | Chú thích trong quyển | Tỉ lệ | Đích (rộng x cao) | Rộng tối đa | Bố cục |
|---|---|---|---|---|---|---|---|
| 1 | `uc-cuoc-hop` | 2 | Biểu đồ use case phân rã UC-04, UC-05 và UC-06 | 0.94 | 776 x 497 | 790 | Use case chính có mã ở cột trái, use case con (include, extend, trường hợp cụ thể) ở cột phải. |
| 2 | `uc-tong-quat` | 2 | Biểu đồ use case tổng quát | 1 | 758 x 957 | 790 | Một cột 17 use case có mã; 4 tác nhân người bên trái, 5 hệ thống ngoài bên phải, mỗi tác nhân vẽ một lần. |
| 3 | `uc-ban-ghi` | 2 | Biểu đồ use case phân rã UC-14 và UC-15 | 0.94 | 776 x 381 | 790 | Use case chính có mã ở cột trái, use case con (include, extend, trường hợp cụ thể) ở cột phải. |
| 4 | `uc-tro-ly` | 2 | Biểu đồ use case phân rã UC-16 và UC-17 | 0.94 | 776 x 474 | 790 | Use case chính có mã ở cột trái, use case con (include, extend, trường hợp cụ thể) ở cột phải. |
| 5 | `act-cuoc-hop` | 2 | Biểu đồ hoạt động quy trình vòng đời một cuộc họp | 1 | 690 x 1100 | 790 | Ba làn: Chủ trì, Hệ thống, Thành viên. Có vòng lặp lượt ghi và fork tóm tắt, lập chỉ mục. |
| 6 | `act-duyet-de-xuat` | 2 | Biểu đồ hoạt động quy trình thao tác có sự hỗ trợ của trợ lý | 1 | 840 x 890 | 840 (*) | Ba làn: Người dùng, Trợ lý AI, Hệ thống. Vòng lặp kiểm tra đề xuất quay lên từ bên phải. |
| 7 | `act-rag` | 3 | Biểu đồ hoạt động của truy hồi lai và sinh câu trả lời có trích dẫn | 0.5 | 410 x 660 | 410 (*) | Một cột dọc, không làn. Fork hai nhánh vector và full text. |
| 8 | `state-react` | 3 | Máy trạng thái của vòng lặp ReAct trong trợ lý | 1 | 760 x 140 | 790 | Nằm ngang, hai trạng thái, hai transition ngược chiều cách nhau đủ xa để nhãn không đè. |
| 9 | `component-kien-truc` | 4 | Biểu đồ thành phần kiến trúc tổng thể | 1 | 830 x 350 | 830 (*) | Ba hàng: hệ thống ngoài và Nginx; Frontend, Backend, AI, Worker; Data Stores. |
| 10 | `package-backend` | 4 | Biểu đồ phụ thuộc gói của dịch vụ nghiệp vụ | 0.52 | 340 x 390 | 410 | Các tầng: api, workers; services; schemas, models, clients; domain, core. |
| 11 | `package-ai-service` | 4 | Biểu đồ phụ thuộc gói của dịch vụ AI | 0.65 | 430 x 420 | 520 | Các tầng: routers; agent, deps, live_asr; rag, pipelines, storage; core. |
| 12 | `class-tro-ly` | 4 | Thiết kế nhóm gói trợ lý AI | 1 | 790 x 780 | 790 | Khung backend trên, ai-service dưới. Hai interface đặt cạnh lớp thực thi. |
| 13 | `class-phong-hop` | 4 | Thiết kế nhóm gói phòng họp và ghi âm theo lượt | 1 | 870 x 490 | 870 (*) | Ba hàng: MeetingLifecycleService; ba service; ba entity và Meeting. |
| 14 | `class-bien-tap` | 4 | Thiết kế nhóm gói biên tập transcript | 1 | 820 x 710 | 820 (*) | TranscriptEditor ở giữa, các service quanh, entity hàng dưới. |
| 15 | `state-cuoc-hop` | 4 | Biểu đồ trạng thái của cuộc họp | 0.66 | 440 x 610 | 520 | Dọc. Processing là trạng thái lồng ở giữa; Ready, Failed dưới; Cancelled sang bên. |
| 16 | `seq-chuyen-luot` | 4 | Biểu đồ tuần tự chuyển lượt ghi âm trong phòng họp | 1 | 860 x 690 | 860 (*) | 6 lifeline. Khung loop chứa khung opt. |
| 17 | `seq-xu-ly-nen` | 4 | Biểu đồ tuần tự tiếp nhận và xử lý nền một bản ghi | 1 | 920 x 920 | 920 (*) | 7 lifeline, hình dài. Có loop, loop, break, par. |
| 18 | `seq-hoi-dap` | 4 | Biểu đồ tuần tự một lượt hội thoại với trợ lý | 1 | 760 x 890 | 790 | 6 lifeline. Có break, ref (Run Agent Loop), loop. |
| 19 | `seq-vong-lap` | 4 | Biểu đồ tuần tự vòng lặp gọi công cụ của tác tử | 1 | 760 x 640 | 790 | 5 lifeline, không có actor. Một loop lớn và một self message. |
| 20 | `seq-tao-de-xuat` | 4 | Biểu đồ tuần tự trợ lý tạo đề xuất | 1 | 830 x 570 | 830 (*) | 6 lifeline. Khung loop chứa khung alt. |
| 21 | `seq-de-xuat` | 4 | Biểu đồ tuần tự người dùng duyệt hoặc từ chối đề xuất | 1 | 900 x 910 | 900 (*) | 6 lifeline. Khung alt ngoài chứa khung alt trong. |
| 22 | `state-de-xuat` | 4 | Biểu đồ trạng thái của đề xuất | 0.92 | 610 x 170 | 730 | Nằm ngang. Proposed bên trái, ba trạng thái kết quả xếp dọc bên phải. Có transition tự quay về Proposed. |
| 23 | `erd-cuoc-hop` | 4 | Biểu đồ thực thể liên kết nhóm tài khoản, dự án và phòng họp | 1 | 680 x 730 | 790 | meetings ở giữa, users và projects bên trái, bảng con bên phải. |
| 24 | `erd-noi-dung` | 4 | Biểu đồ thực thể liên kết nhóm nội dung, xử lý nền và lịch sử | 1 | 700 x 740 | 790 | meetings bên trái, bảng con hai cột bên phải. outbox_events đứng riêng, không quan hệ. |
| 25 | `erd-tro-ly` | 4 | Biểu đồ thực thể liên kết nhóm trợ lý, đầu việc và gói cước | 1 | 760 x 730 | 790 | users và meetings bên trái, nhóm agent ở giữa, nhóm gói cước dưới. |
| 26 | `deployment` | 4 | Biểu đồ triển khai | 0.62 | 810 x 480 | 810 (*) | Client và hai node external hàng trên, Application Server lớn ở dưới chứa 7 node. |
| 27 | `seq-xung-dot` | 5 | Biểu đồ tuần tự phát hiện xung đột khi hai người cùng sửa transcript | 0.84 | 830 x 780 | 830 (*) | 6 lifeline, hai actor. Note đầu hình ghi "Both users open revision 7". |
| 28 | `uc-khai-thac` | PL B | Biểu đồ use case phân rã UC-03, UC-07, UC-11, UC-12 và UC-13 | 0.95 | 776 x 555 | 790 | Use case chính có mã ở cột trái, use case con (include, extend, trường hợp cụ thể) ở cột phải. |
| 29 | `uc-tai-khoan` | PL B | Biểu đồ use case phân rã UC-01, UC-02, UC-09 và UC-10 | 0.95 | 776 x 511 | 790 | Use case chính có mã ở cột trái, use case con (include, extend, trường hợp cụ thể) ở cột phải. |
| 30 | `uc-du-an` | PL B | Biểu đồ use case phân rã UC-08 | 0.95 | 776 x 323 | 790 | Use case chính có mã ở cột trái, use case con (include, extend, trường hợp cụ thể) ở cột phải. |

(*) Hình hiện có đã vượt mức 7,5 pt. Cố thu hẹp; không được thì giữ cỡ đích và báo người dùng, có thể cần tăng tỉ lệ trong quyển.
