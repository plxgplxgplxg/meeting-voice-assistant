# CHƯƠNG 4. PHÂN TÍCH THIẾT KẾ, TRIỂN KHAI VÀ ĐÁNH GIÁ HỆ THỐNG

Chương 3 đã trình bày nền tảng lý thuyết và các công nghệ được chọn. Chương này trình bày cách các công nghệ đó được tổ chức thành hệ thống hoàn chỉnh. Mục 4.1 trình bày thiết kế kiến trúc gồm lựa chọn kiến trúc, biểu đồ gói và thiết kế chi tiết các gói quan trọng. Mục 4.2 trình bày thiết kế giao diện, thiết kế lớp kèm biểu đồ tuần tự cho ba use case, và thiết kế cơ sở dữ liệu. Mục 4.3 trình bày công cụ, kết quả xây dựng và minh họa chức năng. Mục 4.4 và 4.5 lần lượt trình bày kiểm thử và triển khai.

## 4.1 Thiết kế kiến trúc

### 4.1.1 Lựa chọn kiến trúc phần mềm

<!-- Mẫu: 1-3 trang. Chọn kiến trúc, giải thích sơ bộ, rồi mô tả kiến trúc cụ thể của ứng dụng. -->

Hệ thống được thiết kế theo kiến trúc hướng dịch vụ ở mức độ vừa phải: ba khối triển khai độc lập là giao diện, dịch vụ nghiệp vụ và dịch vụ AI, cùng dùng chung một cơ sở dữ liệu do dịch vụ nghiệp vụ sở hữu. Bên trong mỗi dịch vụ Python, mã nguồn được tổ chức theo kiến trúc phân lớp gồm tầng giao tiếp, tầng dịch vụ, tầng miền và tầng dữ liệu [36]. Lựa chọn này cân bằng giữa hai phương án. Kiến trúc nguyên khối một dịch vụ đơn giản hơn nhưng buộc dịch vụ nghiệp vụ phụ thuộc vào các thư viện học máy nặng như PyTorch và LangGraph. Kiến trúc vi dịch vụ đầy đủ, mỗi dịch vụ một cơ sở dữ liệu, cho phép mở rộng độc lập nhưng làm phức tạp giao dịch, trong khi các yêu cầu như ghi transcript, lịch sử và sự kiện outbox trong một giao dịch là cốt lõi của đồ án.

Nguyên tắc phân chia trách nhiệm quan trọng nhất là **dịch vụ nghiệp vụ sở hữu dữ liệu và phân quyền, dịch vụ AI chỉ tính toán**. Dịch vụ AI gọi Gladia, tính vector nhúng, sinh văn bản và chạy tác tử, nhưng không bao giờ ghi vào cơ sở dữ liệu nghiệp vụ. Khi tác tử cần đọc hoặc đề xuất thay đổi, nó gọi ngược API nội bộ của dịch vụ nghiệp vụ và chịu cùng một kiểm tra quyền như người dùng. Nhờ đó có thể thay nhà cung cấp AI hoặc mô hình mà không chạm vào logic nghiệp vụ, và chỉ có một nơi quyết định "ai được làm gì".

Áp dụng kiến trúc phân lớp vào dịch vụ nghiệp vụ, tầng giao tiếp là các tệp trong `api/v1/endpoints`, chỉ đọc tham số, gọi dịch vụ và trả kết quả. Tầng dịch vụ (`services`) chứa logic nghiệp vụ và chỉ ném lỗi miền `DomainError`, không phụ thuộc FastAPI; một bộ xử lý lỗi duy nhất chuyển lỗi miền thành phản hồi HTTP thống nhất. Tầng miền (`domain`) chứa các kiểu thuần Python như quyền, tác nhân và sự kiện, không phụ thuộc SQLAlchemy hay FastAPI. Tầng dữ liệu (`models`) là các mô hình SQLAlchemy. So với kiến trúc phân lớp lý thuyết, đồ án bổ sung hai điểm. Một là tầng tác vụ nền (`workers`) dùng chung tầng dịch vụ với tầng giao tiếp, nên một bước xử lý chạy giống nhau dù được gọi từ API hay từ Celery. Hai là các phụ thuộc ra ngoài như dịch vụ AI và hàng đợi được khai báo bằng giao diện (Python `Protocol`) và tiêm vào qua hàm khởi tạo, nên kiểm thử thay bằng bản giả mà không cần mạng.

Hình 4.1 là biểu đồ thành phần mô tả kiến trúc tổng thể khi triển khai. Nginx là điểm vào duy nhất, chuyển `/api/*` tới dịch vụ nghiệp vụ và phần còn lại tới máy chủ Next.js, đồng thời chặn mọi đường dẫn `/internal/*`. Dịch vụ nghiệp vụ cung cấp API công khai `/api/v1` cho giao diện và API nội bộ `/internal/agent/v1` cho tác tử. Celery beat chuyển tiếp sự kiện outbox mỗi 2 giây sang Redis; Celery worker thực hiện các bước phiên âm, tóm tắt và lập chỉ mục bằng cách gọi dịch vụ AI. Tệp âm thanh nằm trên một ổ đĩa dùng chung, dịch vụ AI chỉ có quyền đọc.

![Hình 4.1: Biểu đồ thành phần kiến trúc tổng thể](diagrams/out/h4-01-component-kien-truc.png)

*Hình 4.1: Biểu đồ thành phần kiến trúc tổng thể*

### 4.1.2 Thiết kế tổng quan

Hình 4.2 là biểu đồ gói của dịch vụ nghiệp vụ. Các gói được xếp theo tầng từ trên xuống: `api` ở tầng giao tiếp, `workers` ở tầng tác vụ nền, `services` ở tầng dịch vụ, `domain` và `models` ở tầng dưới, `core` chứa cấu hình, kết nối cơ sở dữ liệu, bảo mật và định nghĩa lỗi dùng chung. Quy tắc phụ thuộc là gói tầng trên chỉ phụ thuộc gói tầng dưới, không có phụ thuộc vòng, và tầng giao tiếp không truy cập trực tiếp mô hình dữ liệu để thay đổi trạng thái mà phải đi qua tầng dịch vụ. Gói `domain` không phụ thuộc gói nào khác trong ứng dụng.

![Hình 4.2: Biểu đồ phụ thuộc gói của dịch vụ nghiệp vụ](diagrams/out/h4-02-package-backend.png)

*Hình 4.2: Biểu đồ phụ thuộc gói của dịch vụ nghiệp vụ*

Nhiệm vụ của từng gói như sau. Gói `api` gồm các endpoint REST công khai, endpoint công cụ nội bộ cho tác tử và các dependency dùng chung như lấy người dùng hiện tại, dựng tác nhân và kiểm tra quyền theo cuộc họp. Gói `workers` gồm cấu hình Celery, gốc tổng hợp (composition root) dựng các dịch vụ cho tiến trình nền và hai tác vụ `run_processing_job`, `dispatch_outbox`. Gói `services` được chia thành các gói con theo năng lực: phân quyền và biên tập transcript, xử lý nền (`processing`), truy hồi và hỏi đáp, trợ lý, xuất biên bản (`export`) và gói cước (`billing`). Gói `clients` chứa giao diện và bộ chuyển đổi HTTP tới dịch vụ AI. Gói `domain` chứa liệt kê quyền và trạng thái, lớp `Actor` và các sự kiện miền. Gói `models` chứa mô hình SQLAlchemy.

Hình 4.3 là biểu đồ gói của dịch vụ AI. Gói `routers` cung cấp bốn nhóm endpoint là âm thanh, vector nhúng, RAG và tác tử. Gói `pipelines` chứa giao diện xử lý âm thanh và bộ chuyển đổi Gladia. Gói `rag` chứa bộ sinh tóm tắt, bộ sinh câu trả lời, ứng dụng khách LLM và mô hình vector nhúng. Gói `agent` chứa đồ thị LangGraph, chín công cụ, ứng dụng khách gọi ngược dịch vụ nghiệp vụ và bộ chạy lượt hội thoại. Gói `core` chứa cấu hình, xác thực bằng `X-Service-Token` và lỗi. Tệp `deps.py` là nơi duy nhất tạo các đối tượng phụ thuộc cho router.

![Hình 4.3: Biểu đồ phụ thuộc gói của dịch vụ AI](diagrams/out/h4-03-package-ai-service.png)

*Hình 4.3: Biểu đồ phụ thuộc gói của dịch vụ AI*

### 4.1.3 Thiết kế chi tiết gói

Mục này trình bày thiết kế của ba nhóm gói giải quyết các vấn đề trọng tâm của đồ án. Các biểu đồ chỉ nêu tên lớp và quan hệ giữa các lớp; thuộc tính và phương thức của các lớp quan trọng nhất được trình bày ở mục 4.2.2.

Hình 4.4 là thiết kế nhóm gói biên tập transcript. `TranscriptEditor` là lớp trung tâm, mọi thay đổi transcript từ giao diện, tác tử hay tác vụ nền đều đi qua lớp này. Lớp phụ thuộc vào `MeetingAccessPolicy` để kiểm tra quyền, vào `TranscriptPlanner` để lập kế hoạch thao tác và vào `EventBus` để phát sự kiện `TranscriptEdited`. `TranscriptPlanner` là hàm thuần chuyển danh sách thao tác thành danh sách `PlannedChange`, không truy cập cơ sở dữ liệu. `TranscriptOperation` là kiểu hợp có phân biệt (discriminated union) theo trường `op` của bảy lớp thao tác. Lỗi được biểu diễn bằng cây kế thừa gốc `DomainError`; `TranscriptEditor` ném `ConflictError` khi xung đột phiên bản và `PermissionDeniedError` khi thiếu quyền. Mỗi `TranscriptChangeSetModel` hợp thành từ nhiều `TranscriptSegmentChangeModel` và có thể tham chiếu tới change set mà nó hoàn tác. `TranscriptEventHandlers` đăng ký với `EventBus` để đánh dấu tóm tắt, chỉ mục là cũ và xếp lịch dựng lại chỉ mục, nhờ đó `TranscriptEditor` không biết gì về tóm tắt hay chỉ mục.

![Hình 4.4: Thiết kế nhóm gói biên tập transcript](diagrams/out/h4-04-class-goi-bien-tap.png)

*Hình 4.4: Thiết kế nhóm gói biên tập transcript*

Hình 4.5 là thiết kế gói xử lý nền. `MeetingProcessingPipeline` thực hiện một bước cho mỗi tác vụ và trả về `StepOutcome`, trong đó có thời gian chờ trước lần chạy tiếp theo khi cần thăm dò kết quả ASR hoặc thử lại. Lớp này phụ thuộc các giao diện `AIServiceClient`, `TranscriptIndexer`, `AudioProbe` thay vì lớp cụ thể; `HttpAIServiceClient` và `RetrievalService` là các lớp thực thi. `OutboxService` ghi sự kiện vào bảng outbox trong giao dịch hiện tại, còn `OutboxRelay` đọc sự kiện chưa gửi và gửi qua giao diện `TaskSender`, với lớp thực thi `CeleryTaskSender`. `WorkerRuntime` là gốc tổng hợp tạo các đối tượng này cho tiến trình nền.

![Hình 4.5: Thiết kế gói xử lý nền](diagrams/out/h4-05-class-goi-xu-ly-nen.png)

*Hình 4.5: Thiết kế gói xử lý nền*

Hình 4.6 là thiết kế nhóm gói trợ lý cuộc họp, trải trên hai dịch vụ. Ở dịch vụ nghiệp vụ, `AssistantService` điều phối một lượt hội thoại: kiểm tra quyền và gói, ký token ủy quyền, mở luồng tới dịch vụ AI qua giao diện `AgentStreamClient` và lưu tin nhắn; với gói Free và khách, lớp này chuyển sang `ChatService` để hỏi đáp thuần. `AgentToolService` thực thi các công cụ đọc, `AgentActionService` quản lý vòng đời đề xuất và dùng lại `TranscriptEditor` khi duyệt, `ArtifactService` sinh tài liệu. Ở dịch vụ AI, `AgentTurnRunner` chạy đồ thị LangGraph và chuyển sự kiện của đồ thị thành sự kiện SSE; các công cụ gọi `BackendToolClient`, lớp thực thi `HttpBackendToolClient` là nơi duy nhất giữ token ủy quyền.

![Hình 4.6: Thiết kế nhóm gói trợ lý cuộc họp](diagrams/out/h4-06-class-goi-tro-ly.png)

*Hình 4.6: Thiết kế nhóm gói trợ lý cuộc họp*

## 4.2 Thiết kế chi tiết

### 4.2.1 Thiết kế giao diện

<!-- Mẫu: 2-3 trang. Đặc tả màn hình mục tiêu, các chuẩn hóa thiết kế, và hình minh họa thiết kế (không nhầm với giao diện sản phẩm cuối). -->

Ứng dụng hướng tới trình duyệt trên máy tính có độ rộng màn hình từ 1280 px trở lên, đồng thời đọc được trên điện thoại có độ rộng 375 px. Trên màn hình rộng, trang cuộc họp chia đôi theo chiều ngang; trên màn hình hẹp, các khối xếp dọc. Giao diện dùng hệ màu trung tính xám (slate) cho nền và chữ, một màu thương hiệu xanh lục (emerald, mã chính `#10b981`) cho nút hành động chính và trạng thái thành công, màu đỏ cho lỗi và màu hổ phách cho cảnh báo như "Tóm tắt đã cũ". Trạng thái không bao giờ chỉ được biểu diễn bằng màu mà luôn kèm nhãn chữ.

Các quy ước thống nhất khi thiết kế gồm: biểu tượng dùng bộ Lucide dạng SVG, không dùng emoji; nút chỉ có biểu tượng phải có `aria-label` và chú thích; chữ chính tối thiểu 14 px, nhãn trạng thái tối thiểu 12 px; nhãn tiếng Việt ngắn gọn; nút hành động chính đặt ở góc phải của khối; thông báo kết quả thao tác hiển thị ở góc dưới màn hình và tự ẩn, riêng thông báo sau khi duyệt đề xuất có nút "Hoàn tác"; lỗi luôn nêu hành động tiếp theo, ví dụ cuộc họp lỗi có nút "Thử lại"; tác vụ dài chạy nền và không khóa toàn bộ giao diện.

Hình 4.7 là thiết kế màn hình bảng điều khiển. Thanh trên cùng gồm tên ứng dụng, liên kết tới trang ghi âm, nhãn hạn mức và trình đơn tài khoản. Phía dưới là bộ chọn dự án, ô tìm kiếm, bộ lọc trạng thái và nút "Tải lên". Danh sách cuộc họp hiển thị dạng thẻ với tiêu đề, thời lượng, thời điểm tạo và nhãn trạng thái.

![Hình 4.7: Thiết kế màn hình bảng điều khiển](diagrams/out/h4-07-wireframe-dashboard.png)

*Hình 4.7: Thiết kế màn hình bảng điều khiển*

Hình 4.8 là thiết kế màn hình không gian làm việc của một cuộc họp, màn hình quan trọng nhất của ứng dụng. Phần đầu gồm tiêu đề, trạng thái, nút xuất biên bản và nút chia sẻ. Nửa trái là dòng thời gian người nói kèm trình phát âm thanh và danh sách đoạn transcript có ô tìm kiếm; đoạn đang phát được làm nổi bật và tự cuộn tới. Nửa phải có ba thẻ "Tóm Tắt & Việc Cần Làm", "Trợ Lý" và "Tài Liệu", cùng nút mở ngăn lịch sử thay đổi. Trong thẻ trợ lý, mỗi đề xuất hiển thị thành một thẻ có bảng so sánh trước và sau cùng ba nút "Áp dụng", "Sửa", "Bỏ qua".

![Hình 4.8: Thiết kế màn hình không gian làm việc của cuộc họp](diagrams/out/h4-08-wireframe-meeting.png)

*Hình 4.8: Thiết kế màn hình không gian làm việc của cuộc họp*

### 4.2.2 Thiết kế lớp

<!-- Mẫu: 3-4 trang. Thiết kế chi tiết 2-4 lớp chủ đạo, kèm biểu đồ tuần tự cho 2-3 use case. -->

Hình 4.9 trình bày thiết kế chi tiết bốn lớp chủ đạo của dịch vụ nghiệp vụ.

![Hình 4.9: Thiết kế chi tiết các lớp chủ đạo](diagrams/out/h4-09-class-chi-tiet.png)

*Hình 4.9: Thiết kế chi tiết các lớp chủ đạo*

Lớp `MeetingAccessPolicy` là điểm phân quyền duy nhất. Phương thức `require(actor, meetingId, permission)` nạp cuộc họp, tính quyền cao nhất mà tác nhân có và ném `PermissionDeniedError` nếu thấp hơn quyền yêu cầu; cuộc họp đã xóa mềm được coi như không tồn tại. Phương thức `grantedPermission` gộp các nguồn quyền: người tạo có quyền quản lý, chủ sở hữu hoặc biên tập viên của dự án liên kết có quyền sửa, người xem dự án có quyền xem, và liên kết chia sẻ cho quyền xem hoặc sửa nhưng không bao giờ cho quyền quản lý. Phương thức `visibleMeetingsClause` trả về điều kiện SQL để danh sách cuộc họp chỉ gồm cuộc họp người dùng được xem.

Lớp `TranscriptEditor` có ba phương thức công khai. `apply` kiểm tra quyền sửa, khóa dòng cuộc họp bằng `SELECT ... FOR UPDATE`, so sánh `expectedRevision` với phiên bản hiện tại, lập kế hoạch, ghi change set và các đoạn trong cùng giao dịch, rồi phát sự kiện. `preview` chỉ lập kế hoạch và trả bản so sánh, không ghi. `revert` tạo phép nghịch đảo của một change set và áp dụng như change set mới. Lớp `AgentActionService` lưu đề xuất qua `propose`, áp dụng qua `approve` bằng chính `TranscriptEditor` với tác nhân là trợ lý, và từ chối qua `reject`; hằng `PROPOSAL_TTL` bằng 30 phút. Lớp `RetrievalService` thực thi hai giao diện `TranscriptIndexer` và `TranscriptRetriever`: `rebuildIndex` chia transcript theo lượt nói, gọi dịch vụ AI để tính vector theo lô 64 đoạn và thay toàn bộ chỉ mục của cuộc họp; `search` chạy một câu SQL hợp nhất hai nhánh truy hồi với 30 ứng viên mỗi nhánh và $k = 60$.

Trạng thái xử lý của cuộc họp được kiểm soát bởi máy trạng thái ở Hình 4.10. Hàm `transition` trong gói `processing` là nơi duy nhất thay đổi trạng thái và từ chối mọi chuyển trạng thái không có trong bảng `ALLOWED_TRANSITIONS`. Bản tóm tắt và chỉ mục có trạng thái riêng `none`, `pending`, `ready`, `stale`, `failed`, nên lỗi của một trong hai không làm hỏng transcript.

![Hình 4.10: Biểu đồ trạng thái của cuộc họp](diagrams/out/h4-10-state-cuoc-hop.png)

*Hình 4.10: Biểu đồ trạng thái của cuộc họp*

Luồng thông điệp giữa các đối tượng được minh họa cho ba use case quan trọng. Hình 4.11 là biểu đồ tuần tự của use case "Tải lên và xử lý tệp ghi âm". Điểm đáng chú ý là yêu cầu tải lên kết thúc ngay sau khi giao dịch ghi cuộc họp, tác vụ và sự kiện outbox được xác nhận; mọi bước gọi dịch vụ ngoài đều diễn ra trong tiến trình nền, và việc chờ kết quả Gladia được thực hiện bằng cơ chế thử lại có hẹn giờ của Celery chứ không giữ tiến trình.

![Hình 4.11: Biểu đồ tuần tự use case "Tải lên và xử lý tệp ghi âm"](diagrams/out/h4-11-seq-tai-len-xu-ly.png)

*Hình 4.11: Biểu đồ tuần tự use case "Tải lên và xử lý tệp ghi âm"*

Hình 4.12 là biểu đồ tuần tự của use case "Hỏi đáp có trích dẫn". Dịch vụ nghiệp vụ tự thực hiện truy hồi và chỉ gửi 5 đoạn cho dịch vụ AI, nên kích thước yêu cầu tới mô hình không tăng theo độ dài cuộc họp. Trích dẫn được dựng từ nhãn mà mô hình thực sự dùng, ánh xạ ngược về đoạn và mốc thời gian đã biết, mô hình không tự tính mốc thời gian.

![Hình 4.12: Biểu đồ tuần tự use case "Hỏi đáp có trích dẫn"](diagrams/out/h4-12-seq-hoi-dap.png)

*Hình 4.12: Biểu đồ tuần tự use case "Hỏi đáp có trích dẫn"*

Hình 4.13 là biểu đồ tuần tự của use case "Yêu cầu trợ lý chỉnh sửa và duyệt đề xuất". Biểu đồ gồm hai giai đoạn tách biệt: giai đoạn trợ lý tạo đề xuất trong một luồng SSE, và giai đoạn người dùng duyệt qua một yêu cầu HTTP riêng. Giữa hai giai đoạn, đề xuất chỉ tồn tại trong bảng `agent_actions`, tiến trình tác tử không phải chờ. Chi tiết về cơ chế này được trình bày trong mục 5.1.

![Hình 4.13: Biểu đồ tuần tự use case "Yêu cầu trợ lý chỉnh sửa và duyệt đề xuất"](diagrams/out/h4-13-seq-tro-ly-de-xuat.png)

*Hình 4.13: Biểu đồ tuần tự use case "Yêu cầu trợ lý chỉnh sửa và duyệt đề xuất"*

### 4.2.3 Thiết kế cơ sở dữ liệu

<!-- Mẫu: 2-4 trang. Vẽ và giải thích biểu đồ thực thể liên kết, sau đó thiết kế CSDL theo hệ quản trị đã chọn. -->

Cơ sở dữ liệu được thiết kế theo mô hình thực thể liên kết [52] rồi ánh xạ sang lược đồ quan hệ trên PostgreSQL 16. Lược đồ gồm 25 bảng, chia thành sáu nhóm như Bảng 4.1. Do số bảng lớn, biểu đồ thực thể liên kết được tách thành hai hình theo ký pháp chân chim.

| Nhóm | Bảng |
|---|---|
| Người dùng và dự án | `users`, `refresh_tokens`, `projects`, `project_members`, `project_meetings` |
| Cuộc họp và nội dung | `meetings`, `meeting_share_links`, `audio_files`, `transcript_segments`, `meeting_summaries`, `action_items` |
| Lịch sử chỉnh sửa | `transcript_change_sets`, `transcript_segment_changes` |
| Xử lý nền và truy hồi | `processing_jobs`, `outbox_events`, `transcript_chunks` |
| Trợ lý | `agent_conversations`, `agent_messages`, `agent_actions`, `meeting_artifacts` |
| Gói cước và thanh toán | `plan_configs`, `subscriptions`, `meeting_quota_usage_events`, `payment_orders`, `sepay_webhook_events` |

*Bảng 4.1: Các nhóm bảng trong cơ sở dữ liệu*

Hình 4.14 trình bày nhóm người dùng, dự án, cuộc họp, nội dung và lịch sử chỉnh sửa. Một người dùng tạo nhiều cuộc họp và sở hữu nhiều dự án; quan hệ nhiều – nhiều giữa người dùng và dự án được tách thành bảng `project_members` có cột vai trò, giữa dự án và cuộc họp thành bảng `project_meetings`. Một cuộc họp có nhiều tệp âm thanh, nhiều đoạn transcript, tối đa một bản tóm tắt, nhiều đầu việc và nhiều liên kết chia sẻ. Mỗi lần chỉnh sửa là một dòng `transcript_change_sets` hợp thành từ nhiều dòng `transcript_segment_changes`.

![Hình 4.14: Biểu đồ thực thể liên kết nhóm người dùng, cuộc họp và lịch sử chỉnh sửa](diagrams/out/h4-14-erd-cuoc-hop.png)

*Hình 4.14: Biểu đồ thực thể liên kết nhóm người dùng, cuộc họp và lịch sử chỉnh sửa*

Hình 4.15 trình bày nhóm xử lý nền, truy hồi, trợ lý và gói cước. Mỗi cuộc họp có nhiều tác vụ xử lý và nhiều đoạn chỉ mục. Hội thoại trợ lý là duy nhất theo cặp cuộc họp và người dùng; mỗi hội thoại có nhiều tin nhắn và nhiều đề xuất; một đề xuất khi được áp dụng tham chiếu tới change set tạo ra. Bảng `outbox_events` không có khóa ngoại vì đó là hàng đợi gửi tác vụ, độc lập với dữ liệu nghiệp vụ.

![Hình 4.15: Biểu đồ thực thể liên kết nhóm xử lý nền, trợ lý và gói cước](diagrams/out/h4-15-erd-tro-ly-goi-cuoc.png)

*Hình 4.15: Biểu đồ thực thể liên kết nhóm xử lý nền, trợ lý và gói cước*

Các quyết định thiết kế cơ sở dữ liệu đáng chú ý được thể hiện qua cấu trúc ba bảng trong Bảng 4.2, Bảng 4.3 và Bảng 4.4. Cột `meetings.transcript_revision` là bộ đếm tăng sau mỗi thay đổi transcript, làm cơ sở cho khóa lạc quan và để vô hiệu hóa đề xuất cũ. Bảng `transcript_segment_changes` lưu trạng thái trước và sau của đoạn dạng JSONB, cột `segment_id` cố ý không có khóa ngoại vì đoạn đã bị xóa vẫn phải khôi phục được khi hoàn tác. Bảng `transcript_chunks` lưu vector 384 chiều với chỉ mục HNSW theo khoảng cách cosine, và cột `tsv` là cột sinh tự động kiểu `tsvector` với chỉ mục GIN.

| Cột | Kiểu | Ràng buộc | Mô tả |
|---|---|---|---|
| `id` | UUID | PK | Mã cuộc họp |
| `title` | VARCHAR | NOT NULL | Tiêu đề |
| `status` | VARCHAR | CHECK | `draft`, `uploaded`, `transcribing`, `summarizing`, `indexing`, `ready`, `failed` |
| `summary_status`, `index_status` | VARCHAR | CHECK | `none`, `pending`, `ready`, `stale`, `failed` |
| `transcript_revision` | INTEGER | NOT NULL, mặc định 0 | Phiên bản transcript, tăng sau mỗi thay đổi |
| `failure_stage`, `failure_reason` | VARCHAR, TEXT | NULL | Giai đoạn và lý do lỗi hiển thị cho người dùng |
| `is_demo` | BOOLEAN | NOT NULL | Đánh dấu dữ liệu mẫu, chỉ có ở môi trường phát triển |
| `duration_seconds` | FLOAT | | Thời lượng đo bằng `ffprobe` |
| `created_by` | UUID | FK → `users.id`, có chỉ mục | Người tạo, có quyền quản lý |
| `is_deleted` | BOOLEAN | NOT NULL | Xóa mềm |
| `created_at`, `updated_at` | TIMESTAMPTZ | mặc định `now()` | Thời điểm tạo, cập nhật |

*Bảng 4.2: Cấu trúc bảng `meetings`*

| Bảng | Cột | Kiểu | Mô tả |
|---|---|---|---|
| `transcript_change_sets` | `id` | UUID, PK | Mã lần thay đổi |
| | `meeting_id`, `revision` | UUID FK, INTEGER | Duy nhất theo cặp; phiên bản sau khi áp dụng |
| | `actor_type` | VARCHAR | `user`, `share`, `agent` |
| | `actor_user_id`, `agent_run_id` | UUID, NULL | Người thực hiện, lượt trợ lý tạo ra thay đổi |
| | `reverts_change_set_id` | UUID FK, NULL | Lần thay đổi bị hoàn tác (mỗi lần chỉ hoàn tác được một lần) |
| | `summary`, `operations` | TEXT, JSONB | Mô tả ngắn và danh sách thao tác gốc |
| `transcript_segment_changes` | `change_set_id` | UUID FK | Thuộc lần thay đổi nào |
| | `segment_id` | UUID, không FK | Đoạn bị tác động |
| | `op` | VARCHAR | `insert`, `update`, `delete` |
| | `before`, `after` | JSONB | Trạng thái đoạn trước và sau, đủ để đảo ngược |

*Bảng 4.3: Cấu trúc các bảng lịch sử chỉnh sửa*

| Cột | Kiểu | Mô tả |
|---|---|---|
| `id` | UUID, PK | Mã đề xuất |
| `conversation_id`, `meeting_id`, `user_id` | UUID FK | Hội thoại, cuộc họp và người dùng sở hữu đề xuất |
| `kind` | VARCHAR | `transcript_ops`, `action_item_ops`, `summary_regenerate` |
| `payload`, `preview` | JSONB | Danh sách thao tác và bản so sánh đã tính |
| `base_revision` | INTEGER | Phiên bản transcript mà đề xuất dựa trên |
| `status` | VARCHAR | `proposed`, `approved`, `rejected`, `applied`, `failed`, `expired` |
| `result` | JSONB, NULL | Kết quả khi áp dụng |
| `change_set_id` | UUID FK, NULL | Lần thay đổi được tạo khi áp dụng |
| `created_at`, `decided_at` | TIMESTAMPTZ | Thời điểm tạo và quyết định |

*Bảng 4.4: Cấu trúc bảng `agent_actions`*

Lược đồ được quản lý bằng Alembic với bảy phiên bản di chuyển (`0001` tới `0007`), container `migrate` chạy `alembic upgrade head` trước khi dịch vụ nghiệp vụ khởi động và CI chạy `alembic check` để bảo đảm mô hình và lược đồ không lệch nhau. Mọi cột thời gian dùng kiểu `timestamptz`, tiền dùng `NUMERIC(12,2)`, các cột trạng thái có ràng buộc CHECK. Trạng thái hội thoại nội bộ của LangGraph được lưu ở lược đồ riêng `langgraph`, tách khỏi lược đồ nghiệp vụ.

## 4.3 Xây dựng ứng dụng

### 4.3.1 Thư viện và công cụ sử dụng

Bảng 4.5 liệt kê ngôn ngữ, thư viện và công cụ chính cùng phiên bản lấy từ `requirements.txt`, `package.json`, `Dockerfile` và tệp Compose của dự án. Ký hiệu `~=` là phiên bản tương thích, `>=` là phiên bản tối thiểu.

| Mục đích | Công cụ | Phiên bản | Địa chỉ URL |
|---|---|---|---|
| Ngôn ngữ dịch vụ | Python | 3.12 (`python:3.12-slim`) | https://www.python.org |
| Khung API | FastAPI | ~=0.163.1 | https://fastapi.tiangolo.com |
| Kiểm tra dữ liệu | Pydantic | ~=2.14.3 | https://docs.pydantic.dev |
| ORM | SQLAlchemy (asyncio), asyncpg | ~=2.1.8, ~=0.32.0 | https://www.sqlalchemy.org |
| Di chuyển lược đồ | Alembic | ~=1.20.1 | https://alembic.sqlalchemy.org |
| Hàng đợi tác vụ | Celery, redis-py | ~=5.7.0, ~=8.1.0 | https://docs.celeryq.dev |
| Xác thực | PyJWT, bcrypt | ~=2.15.1, ~=5.0.0 | https://pyjwt.readthedocs.io |
| Sinh tệp Word | python-docx | ~=1.2.0 | https://python-docx.readthedocs.io |
| Ghi nhật ký | structlog | ~=26.1.0 | https://www.structlog.org |
| Tác tử | LangGraph, langgraph-checkpoint-postgres | >=1.0, >=3.0 | https://github.com/langchain-ai/langgraph |
| Vector nhúng | sentence-transformers, PyTorch | >=3.0.1, >=2.2.0 | https://www.sbert.net |
| Mô hình vector nhúng | intfloat/multilingual-e5-small | 384 chiều | https://huggingface.co/intfloat/multilingual-e5-small |
| Giao diện | Next.js, React | 16.4.6, ^19.3.1 | https://nextjs.org |
| Quản lý trạng thái máy chủ | TanStack Query | ^5.107.1 | https://tanstack.com/query |
| CSS | Tailwind CSS | ^3.4.10 | https://tailwindcss.com |
| Ngôn ngữ giao diện | TypeScript, Node.js | ^5.9.3, 22 (`node:22-alpine`) | https://www.typescriptlang.org |
| Cơ sở dữ liệu | PostgreSQL với pgvector | 16 (`pgvector/pgvector:pg16`) | https://github.com/pgvector/pgvector |
| Bộ trung gian thông điệp | Redis | 7 (`redis:7-alpine`) | https://redis.io |
| Cổng vào | Nginx | `nginx:alpine` | https://nginx.org |
| Đóng gói | Docker Compose | v2 | https://docs.docker.com/compose |
| Kiểm thử | pytest, Node test runner | — | https://docs.pytest.org |
| Kiểm tra tĩnh | ruff, mypy, ESLint, tsc | — | https://docs.astral.sh/ruff |
| Tích hợp liên tục | GitHub Actions | — | https://docs.github.com/actions |

*Bảng 4.5: Danh sách thư viện và công cụ sử dụng*

### 4.3.2 Kết quả đạt được

Sản phẩm của đồ án gồm ba ứng dụng được đóng gói thành ảnh Docker và một tệp Compose cho môi trường production. Ứng dụng giao diện Next.js cung cấp năm nhóm trang: bảng điều khiển, ghi âm, không gian làm việc của cuộc họp, xác thực và hồ sơ. Dịch vụ nghiệp vụ cung cấp 66 điểm cuối REST công khai, API công cụ nội bộ cho tác tử và hai tác vụ nền. Dịch vụ AI cung cấp các điểm cuối phiên âm, vector nhúng, tóm tắt, trả lời RAG và lượt tác tử. Kèm theo là đặc tả OpenAPI sinh tự động từ ứng dụng và bộ tài liệu yêu cầu, kiến trúc, kiểm thử, triển khai. Bảng 4.6 thống kê mã nguồn, đếm bằng `git ls-files` và `wc -l` trên các tệp `.py`, `.ts`, `.tsx` được quản lý trong kho mã ngày 25/11/2026.

| Thành phần | Số tệp | Số dòng |
|---|---|---|
| Dịch vụ nghiệp vụ (`backend-api/app`) | 118 | 10.993 |
| Di chuyển lược đồ (`backend-api/alembic`) | 8 | 877 |
| Kiểm thử dịch vụ nghiệp vụ (`backend-api/tests`) | 32 | 4.992 |
| Dịch vụ AI (`ai-service/app`) | 35 | 2.709 |
| Kiểm thử dịch vụ AI (`ai-service/tests`) | 13 | 1.455 |
| Giao diện (`frontend/src`) | 68 | 7.058 |
| Kiểm thử giao diện (`frontend/tests`) | 4 | 245 |
| **Tổng** | **278** | **28.329** |

*Bảng 4.6: Thống kê mã nguồn*

<!-- TODO: bổ sung dung lượng ảnh Docker sau khi build (docker image ls) nếu muốn đưa vào bảng. -->

### 4.3.3 Minh họa các chức năng chính

<!--
TODO: Sinh viên chạy hệ thống với khóa Gladia/LLM thật và chụp các màn hình dưới đây, lưu đúng tên tệp vào images/chuong-4/.
Không dùng dữ liệu mẫu (nhãn "Dữ liệu mẫu") để minh họa kết quả xử lý thật.
-->

Mục này minh họa các chức năng chính trên bản chạy thật của hệ thống.

Hình 4.16 là màn hình bảng điều khiển sau khi người dùng đã tải lên một số cuộc họp trong một dự án; các cuộc họp đang xử lý hiển thị nhãn trạng thái tương ứng. [cần bổ sung mô tả theo ảnh chụp thực tế]

![Hình 4.16: Màn hình bảng điều khiển](images/chuong-4/h4-16-bang-dieu-khien.png)

*Hình 4.16: Màn hình bảng điều khiển*

Hình 4.17 là không gian làm việc của một cuộc họp đã xử lý xong, với dòng thời gian người nói, transcript và bản tóm tắt. [cần bổ sung mô tả theo ảnh chụp thực tế]

![Hình 4.17: Màn hình không gian làm việc của cuộc họp](images/chuong-4/h4-17-khong-gian-lam-viec.png)

*Hình 4.17: Màn hình không gian làm việc của cuộc họp*

Hình 4.18 là câu trả lời có trích dẫn trong thẻ trợ lý; nhấn vào trích dẫn sẽ tua âm thanh tới đoạn tương ứng. [cần bổ sung mô tả theo ảnh chụp thực tế]

![Hình 4.18: Màn hình hỏi đáp có trích dẫn](images/chuong-4/h4-18-hoi-dap-trich-dan.png)

*Hình 4.18: Màn hình hỏi đáp có trích dẫn*

Hình 4.19 là thẻ đề xuất của trợ lý khi người dùng yêu cầu đổi tên người nói, gồm bảng so sánh trước và sau cùng các nút "Áp dụng", "Sửa", "Bỏ qua". [cần bổ sung mô tả theo ảnh chụp thực tế]

![Hình 4.19: Màn hình thẻ đề xuất của trợ lý](images/chuong-4/h4-19-the-de-xuat.png)

*Hình 4.19: Màn hình thẻ đề xuất của trợ lý*

Hình 4.20 là ngăn lịch sử thay đổi, phân biệt thay đổi của người dùng và của trợ lý, có nút "Hoàn tác". [cần bổ sung mô tả theo ảnh chụp thực tế]

![Hình 4.20: Màn hình lịch sử thay đổi](images/chuong-4/h4-20-lich-su-thay-doi.png)

*Hình 4.20: Màn hình lịch sử thay đổi*

## 4.4 Kiểm thử

<!-- Mẫu: 2-3 trang. Thiết kế ca kiểm thử cho 2-3 chức năng quan trọng, nêu kỹ thuật kiểm thử, tổng kết số lượng và kết quả, phân tích nếu không đạt. -->

Kiểm thử được tổ chức thành các tầng: kiểm thử đơn vị cho các hàm thuần như bộ lập kế hoạch thao tác, chia đoạn, máy trạng thái và bộ phân tích sự kiện SSE; kiểm thử tích hợp API chạy ứng dụng FastAPI trong tiến trình với cơ sở dữ liệu thật; kiểm thử bảo mật bằng ma trận phân quyền; và kiểm thử hợp đồng giữa đặc tả OpenAPI với ứng dụng. Các ca kiểm thử được thiết kế bằng kỹ thuật hộp đen, cụ thể là phân hoạch tương đương và phân tích giá trị biên [53], kết hợp kiểm thử chuyển trạng thái cho máy trạng thái và vòng đời đề xuất. Tài liệu ca kiểm thử theo cấu trúc của ISO/IEC/IEEE 29119-3 [54]. Các dịch vụ ngoài (Gladia, LLM, ffprobe) được thay bằng bản giả tiêm qua giao diện; tác tử trong kiểm thử là mô hình giả có kịch bản. Mục này trình bày ca kiểm thử của ba chức năng quan trọng nhất; mỗi ca được ánh xạ tới hàm kiểm thử tự động tương ứng trong kho mã.

Bảng 4.7 là các ca kiểm thử cho chức năng tải lên tệp ghi âm, phân hoạch theo định dạng, nội dung, kích thước, hạn mức và quyền.

| Mã | Đầu vào và điều kiện | Kết quả mong đợi | Hàm kiểm thử | Kết quả |
|---|---|---|---|---|
| TC-UPL-01 | Chưa đăng nhập, tải tệp hợp lệ | 401, không tạo cuộc họp | `test_anonymous_upload_is_rejected` | Đạt |
| TC-UPL-02 | Đã đăng nhập, tệp hợp lệ | Cuộc họp ở `uploaded`, thuộc người tải | `test_upload_creates_owned_meeting_in_uploaded_state` | Đạt |
| TC-UPL-03 | Hai lần tải tệp cùng tên | Hai khóa lưu trữ khác nhau, không ghi đè | `test_same_filename_twice_never_overwrites` | Đạt |
| TC-UPL-04 | Phần mở rộng không hỗ trợ; nội dung không khớp phần mở rộng | 400, không để lại tệp | `test_invalid_uploads_are_rejected_and_leave_no_file` | Đạt |
| TC-UPL-05 | Tệp vượt giới hạn kích thước (giá trị biên) | 413 `UPLOAD_TOO_LARGE`, xóa phần đã ghi | `test_oversized_upload_returns_413_and_deletes_partial_file` | Đạt |
| TC-UPL-06 | Hạn mức còn lại bằng 0 (giá trị biên) | 402 trước khi lưu tệp | `test_upload_is_blocked_when_quota_is_exhausted` | Đạt |
| TC-UPL-07 | Tải lên thành công | Tác vụ và sự kiện outbox được ghi trong cùng giao dịch | `test_upload_queues_the_job_through_the_outbox_in_the_same_transaction` | Đạt |
| TC-UPL-08 | Người chỉ có quyền xem tải vào cuộc họp | 403 | `test_cannot_upload_into_meeting_without_edit_access` | Đạt |
| TC-UPL-09 | Tải vào cuộc họp đang xử lý | 409 | `test_upload_into_meeting_being_processed_conflicts` | Đạt |
| TC-UPL-10 | Khóa lưu trữ chứa `../` | Bị từ chối, không thoát khỏi thư mục gốc | `test_storage_resolve_rejects_path_traversal` | Đạt |
| TC-UPL-11 | Cuộc họp `failed`, yêu cầu xử lý lại | Tạo tác vụ mới | `test_failed_meeting_can_be_reprocessed_with_a_new_job` | Đạt |

*Bảng 4.7: Ca kiểm thử chức năng tải lên tệp ghi âm*

Bảng 4.8 là các ca kiểm thử cho tầng lệnh biên tập transcript, tập trung vào phiên bản, tương tranh và hoàn tác.

| Mã | Đầu vào và điều kiện | Kết quả mong đợi | Hàm kiểm thử | Kết quả |
|---|---|---|---|---|
| TC-TR-01 | Mỗi loại trong bảy thao tác, áp dụng rồi hoàn tác | Transcript trở về đúng trạng thái trước | `test_every_operation_applies_and_reverts_to_the_exact_previous_state` | Đạt |
| TC-TR-02 | Áp dụng một thao tác | Ghi lịch sử, tăng phiên bản đoạn và transcript, ghi tác nhân | `test_apply_records_history_versions_and_actor` | Đạt |
| TC-TR-03 | `expected_revision` nhỏ hơn phiên bản hiện tại | 409 `TRANSCRIPT_REVISION_CONFLICT`, không thay đổi gì | `test_stale_expected_revision_is_a_conflict_and_changes_nothing` | Đạt |
| TC-TR-04 | Tác nhân là trợ lý, không gửi phiên bản | Bị từ chối (`EXPECTED_REVISION_REQUIRED`) | `test_agent_edits_must_state_their_base_revision` | Đạt |
| TC-TR-05 | Người chỉ có quyền xem gọi áp dụng, xem trước, hoàn tác | 403 cho cả ba | `test_viewers_cannot_edit_preview_or_revert` | Đạt |
| TC-TR-06 | Gọi xem trước | Không ghi dữ liệu | `test_preview_never_writes` | Đạt |
| TC-TR-07 | Thao tác không làm thay đổi gì | Bị từ chối | `test_operations_that_change_nothing_are_rejected` | Đạt |
| TC-TR-08 | Hoàn tác khi có lần sửa muộn hơn cùng đoạn; hoàn tác hai lần | 409 cho cả hai trường hợp | `test_revert_refuses_to_overwrite_a_later_edit_and_cannot_run_twice` | Đạt |
| TC-TR-09 | Sửa transcript khi tóm tắt và chỉ mục đang `ready` | Cả hai chuyển `stale`, xếp đúng một lần dựng lại chỉ mục | `test_edit_marks_summary_and_index_stale_and_queues_one_delayed_reindex` | Đạt |

*Bảng 4.8: Ca kiểm thử tầng lệnh biên tập transcript*

Bảng 4.9 là các ca kiểm thử cho vòng đời đề xuất của trợ lý, thiết kế theo kỹ thuật kiểm thử chuyển trạng thái giữa các trạng thái `proposed`, `applied`, `rejected` và `expired`.

| Mã | Đầu vào và điều kiện | Kết quả mong đợi | Hàm kiểm thử | Kết quả |
|---|---|---|---|---|
| TC-AG-01 | Duyệt đề xuất hợp lệ | Áp dụng qua tầng lệnh, lịch sử ghi tác nhân là trợ lý | `test_approve_applies_through_the_command_layer_and_records_the_agent` | Đạt |
| TC-AG-02 | Hoàn tác thay đổi do trợ lý tạo | Văn bản trở về đúng như trước | `test_approved_agent_edit_can_be_reverted_to_the_exact_previous_text` | Đạt |
| TC-AG-03 | Transcript đã đổi sau khi tạo đề xuất | 409, đề xuất chuyển `expired` | `test_stale_proposals_return_409_and_are_marked_expired` | Đạt |
| TC-AG-04 | Duyệt sau 30 phút (giá trị biên) | Bị từ chối do hết hạn | `test_proposals_expire_after_thirty_minutes` | Đạt |
| TC-AG-05 | Từ chối rồi duyệt lại | Quyết định là cuối cùng | `test_reject_discards_and_a_decision_is_final` | Đạt |
| TC-AG-06 | Người khác duyệt đề xuất | Bị từ chối | `test_only_the_owner_of_a_proposal_can_decide_it` | Đạt |
| TC-AG-07 | Sửa thao tác trước khi duyệt | Áp dụng thao tác đã sửa | `test_user_can_edit_the_operations_before_approving` | Đạt |
| TC-AG-08 | Đề xuất tạo lại tóm tắt | Chỉ xếp tác vụ sau khi duyệt | `test_summary_regeneration_proposal_queues_a_job_only_after_approval` | Đạt |

*Bảng 4.9: Ca kiểm thử vòng đời đề xuất của trợ lý*

Ngoài ba nhóm trên, ma trận phân quyền `test_route_authorization_matrix` kiểm tra các API theo cuộc họp với bảy vai trò: người tạo cuộc họp, biên tập viên và người xem của dự án liên kết, khách có liên kết xem, khách có liên kết sửa, người dùng khác và người chưa đăng nhập; mỗi vai trò thấp hơn quyền yêu cầu phải nhận mã lỗi `MEETING_FORBIDDEN`. Bộ kiểm thử `test_assistant_turns.py` mô phỏng tác tử bị chiếm quyền bởi lệnh chèn trong transcript và xác nhận tác tử vẫn chỉ tạo được đề xuất, không đọc được cuộc họp khác.

Bảng 4.10 tổng hợp kết quả lần chạy toàn bộ bộ kiểm thử ngày 25/11/2026 trên máy phát triển.

| Bộ kiểm thử | Môi trường | Đạt | Bỏ qua | Không đạt |
|---|---|---|---|---|
| Dịch vụ nghiệp vụ | SQLite | 458 | 7 | 0 |
| Dịch vụ AI | Không có PostgreSQL | 99 | 1 | 0 |
| Giao diện | Node test runner | 21 | 0 | 0 |
| **Tổng** | | **578** | **8** | **0** |

*Bảng 4.10: Tổng hợp kết quả kiểm thử tự động*

Tám ca bị bỏ qua không phải ca không đạt: chúng cần PostgreSQL có pgvector (truy hồi vector, khóa dòng, thanh toán đồng thời, checkpoint của tác tử) và được đánh dấu bỏ qua khi chạy trên SQLite. Các ca này chạy trong CI trên dịch vụ PostgreSQL. <!-- TODO: chạy lại với TEST_DATABASE_URL và AGENT_TEST_PG_URL trỏ tới PostgreSQL có pgvector để có kết quả 0 ca bỏ qua, cập nhật bảng. --> Hạn chế của bộ kiểm thử hiện tại là chưa có kiểm thử tự động trên trình duyệt cho luồng tải lên, duyệt đề xuất và hoàn tác, và hành vi của mô hình ngôn ngữ thật (chọn đúng công cụ, kháng chèn lệnh) chưa được đánh giá do kiểm thử dùng tác tử giả.

## 4.5 Triển khai

Hệ thống được thiết kế để triển khai trên một máy chủ AWS EC2 chạy Ubuntu với Docker Engine và Docker Compose v2. Hình 4.21 là biểu đồ triển khai. Nhóm bảo mật của máy chủ chỉ mở cổng 22, 80 và 443. Trên máy chủ, tám container chạy thường trực trong một mạng Docker: Nginx, giao diện Next.js, dịch vụ nghiệp vụ, Celery worker, Celery beat, dịch vụ AI, PostgreSQL và Redis; ngoài ra container `migrate` chạy `alembic upgrade head` một lần sau khi PostgreSQL sẵn sàng, và container `certbot` (hồ sơ `tls`) dùng để cấp, gia hạn chứng chỉ. Chỉ Nginx công bố cổng ra ngoài; PostgreSQL, Redis và dịch vụ AI không công bố cổng. Dữ liệu PostgreSQL, Redis và tệp âm thanh nằm trên các ổ dữ liệu có tên (named volume) nên tồn tại qua các lần khởi động lại. Chứng chỉ HTTPS được cấp bằng Certbot qua webroot, là điều kiện để trình duyệt cho phép ghi âm trên tên miền thật.

![Hình 4.21: Biểu đồ triển khai](diagrams/out/h4-21-deployment.png)

*Hình 4.21: Biểu đồ triển khai*

Bảng 4.11 là cấu hình khuyến nghị cho môi trường thử nghiệm. Đây là khuyến nghị vận hành dựa trên thành phần tiêu tốn tài nguyên lớn nhất là mô hình vector nhúng trong dịch vụ AI, không phải kết quả đo tải.

| Thành phần | Cấu hình |
|---|---|
| Máy chủ | AWS EC2, 4 vCPU, 8 GB RAM, thêm 4 GB bộ nhớ hoán đổi |
| Lưu trữ | 40–80 GB gp3 |
| Hệ điều hành | Ubuntu 22.04 hoặc 24.04, Docker Engine, Docker Compose v2 |
| Cổng mở | 22 (SSH), 80, 443 |
| Dịch vụ ngoài | Gladia API v2, Gemini API hoặc OpenAI API, SePay |
| Kiểm tra sức khỏe | `/health` của hai dịch vụ FastAPI, `pg_isready`, `redis-cli ping`, `/healthz` của Nginx |

*Bảng 4.11: Cấu hình triển khai khuyến nghị*

<!-- TODO: sau khi triển khai thật, bổ sung đoạn kết quả: ngày triển khai, loại máy, số người dùng thử, số cuộc họp đã xử lý, độ trễ p95 của API và lượt trợ lý, thời gian xử lý so với thời lượng âm thanh, WER/DER trên bộ dữ liệu có nhãn, phản hồi người dùng. Hiện tại chưa có số đo thật nên không ghi số. -->

Tại thời điểm viết báo cáo, hệ thống đã được kiểm tra cấu hình bằng `docker compose config` cho cả hai tệp Compose; kết quả triển khai thử nghiệm và số liệu đo trên dữ liệu thật [cần bổ sung sau khi triển khai].

Chương này đã trình bày kiến trúc ba khối với nguyên tắc dịch vụ nghiệp vụ sở hữu dữ liệu và phân quyền, thiết kế gói theo tầng, thiết kế chi tiết các lớp chủ đạo, ba biểu đồ tuần tự, thiết kế cơ sở dữ liệu 25 bảng, kết quả xây dựng, 578 ca kiểm thử tự động đạt và mô hình triển khai trên một máy chủ. Một số thiết kế được nhắc tới ngắn gọn ở đây, như cơ chế đề xuất của trợ lý, mô hình phiên bản transcript, quy trình outbox và điểm phân quyền tập trung, sẽ được phân tích chi tiết như những đóng góp của đồ án trong Chương 5.

---

[Trang trước: Chương 3](30-chuong-3-nen-tang-ly-thuyet-va-cong-nghe-su-dung.md) | [Trang sau: Chương 5](50-chuong-5-cac-giai-phap-va-dong-gop-noi-bat.md)
