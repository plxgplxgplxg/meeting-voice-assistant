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
| 1 | `uc-cuoc-hop` | 2 | Biểu đồ use case phân rã “Chuẩn bị và tham gia cuộc họp” | 1 | 740 x 670 | 790 | Hai cột use case. Chủ trì trên, Người dùng dưới. Bản thử trước rộng 1180 đơn vị là quá rộng: elip khoảng 170 x 44, thu hẹp khoảng cách cột. |
| 2 | `uc-tong-quat` | 2 | Biểu đồ use case tổng quát | 0.8 | 530 x 1020 | 630 | Một cột 14 use case theo thứ tự nguồn; Chủ trì, Người dùng, gói trả phí, Khách, Người vận hành bên trái; 5 hệ thống ngoài bên phải. |
| 3 | `uc-ban-ghi` | 2 | Biểu đồ use case phân rã “Xử lý bản ghi và biên tập transcript” | 1 | 700 x 510 | 790 | Hai cột. Người có quyền sửa trên, Người có quyền xem dưới. Ba use case sửa cùng include Kiểm tra phiên bản. |
| 4 | `uc-tro-ly` | 2 | Biểu đồ use case phân rã “Sử dụng trợ lý AI” | 1 | 830 x 460 | 830 (*) | Ba cột: hỏi và yêu cầu, sinh câu trả lời và duyệt, phần extend. Dịch vụ LLM bên phải. |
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
| 28 | `uc-khai-thac` | PL B | Biểu đồ use case phân rã “Khai thác kết quả cuộc họp” | 0.76 | 710 x 620 | 710 (*) | Hai cột. Người dùng nối 10 use case, Khách chỉ nối Xuất transcript và biên bản. |
| 29 | `uc-tai-khoan` | PL B | Biểu đồ use case phân rã “Tài khoản và gói cước” | 0.76 | 680 x 510 | 680 (*) | Hai cột, một tác nhân người. Ba hệ thống ngoài bên phải. |
| 30 | `uc-du-an` | PL B | Biểu đồ use case phân rã “Dự án và thành viên” | 0.6 | 550 x 700 | 550 (*) | Một cột chính 10 use case, Khôi phục dự án ở cột phải. Chủ sở hữu trên, Người dùng dưới. |

(*) Hình hiện có đã vượt mức 7,5 pt. Cố thu hẹp; không được thì giữ cỡ đích và báo người dùng, có thể cần tăng tỉ lệ trong quyển.
