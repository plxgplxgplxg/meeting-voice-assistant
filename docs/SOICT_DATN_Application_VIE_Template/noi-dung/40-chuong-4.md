# PHÂN TÍCH THIẾT KẾ, TRIỂN KHAI VÀ ĐÁNH GIÁ HỆ THỐNG

Chương [[chapter:Methodology]] đã trình bày nền tảng lý thuyết và các công nghệ được chọn. Chương này trình bày cách các công nghệ đó được tổ chức thành hệ thống hoàn chỉnh. Mục [[sec:c4-1]] trình bày thiết kế kiến trúc gồm lựa chọn kiến trúc, biểu đồ gói và thiết kế chi tiết các gói quan trọng. Mục [[sec:c4-2]] trình bày thiết kế giao diện, thiết kế lớp kèm biểu đồ tuần tự cho các use case chính, và thiết kế cơ sở dữ liệu. Mục [[sec:c4-3]] trình bày công cụ, kết quả xây dựng và minh họa chức năng. Mục [[sec:c4-4]] trình bày kiểm thử, mục [[sec:c4-5]] trình bày các thực nghiệm đánh giá mô hình, và mục [[sec:c4-6]] trình bày triển khai.

## Thiết kế kiến trúc {#sec:c4-1}

### Lựa chọn kiến trúc phần mềm {#sec:c4-1-1}

Hệ thống được thiết kế theo kiến trúc hướng dịch vụ ở mức độ vừa phải: ba khối triển khai độc lập là giao diện, dịch vụ nghiệp vụ và dịch vụ AI, cùng dùng chung một cơ sở dữ liệu do dịch vụ nghiệp vụ sở hữu. Bên trong mỗi dịch vụ Python, mã nguồn được tổ chức theo kiến trúc phân lớp gồm tầng giao tiếp, tầng dịch vụ, tầng miền và tầng dữ liệu [@fowler]. Lựa chọn này cân bằng giữa hai phương án. Kiến trúc nguyên khối một dịch vụ đơn giản hơn nhưng buộc dịch vụ nghiệp vụ phụ thuộc vào các thư viện của tác tử như LangGraph và của nhận dạng cục bộ như sherpa-onnx, vốn có vòng đời cập nhật và yêu cầu tài nguyên khác nhau. Kiến trúc vi dịch vụ đầy đủ, mỗi dịch vụ một cơ sở dữ liệu, cho phép mở rộng độc lập nhưng làm phức tạp giao dịch, trong khi các yêu cầu như ghi transcript, lịch sử và sự kiện outbox trong một giao dịch là cốt lõi của đồ án.

Nguyên tắc phân chia trách nhiệm quan trọng nhất là **dịch vụ nghiệp vụ sở hữu dữ liệu và phân quyền, dịch vụ AI chỉ tính toán**. Dịch vụ AI gọi Gladia, gọi mô hình vector nhúng và mô hình ngôn ngữ, chạy nhận dạng cục bộ cho bản nháp và chạy tác tử, nhưng không bao giờ ghi vào cơ sở dữ liệu nghiệp vụ. Khi tác tử cần đọc hoặc đề xuất thay đổi, nó gọi ngược API nội bộ của dịch vụ nghiệp vụ và chịu cùng một kiểm tra quyền như người dùng. Nhờ đó có thể thay nhà cung cấp AI hoặc mô hình mà không chạm vào logic nghiệp vụ, và chỉ có một nơi quyết định "ai được làm gì".

Áp dụng kiến trúc phân lớp vào dịch vụ nghiệp vụ, tầng giao tiếp là các tệp trong `api/v1/endpoints`, chỉ đọc tham số, gọi dịch vụ và trả kết quả. Tầng dịch vụ (`services`) chứa logic nghiệp vụ và chỉ ném lỗi miền `DomainError`, không phụ thuộc FastAPI; một bộ xử lý lỗi duy nhất chuyển lỗi miền thành phản hồi HTTP thống nhất. Tầng miền (`domain`) chứa các kiểu thuần Python như quyền, tác nhân và sự kiện, không phụ thuộc SQLAlchemy hay FastAPI. Tầng dữ liệu (`models`) là các mô hình SQLAlchemy. So với kiến trúc phân lớp lý thuyết, đồ án bổ sung hai điểm. Một là tầng tác vụ nền (`workers`) dùng chung tầng dịch vụ với tầng giao tiếp, nên một bước xử lý chạy giống nhau dù được gọi từ API hay từ Celery. Hai là các phụ thuộc ra ngoài như dịch vụ AI và hàng đợi được khai báo bằng giao diện (Python `Protocol`) và tiêm vào qua hàm khởi tạo, nên kiểm thử thay bằng bản giả mà không cần mạng.

Hình [[fig:component-kien-truc]] là biểu đồ thành phần mô tả kiến trúc tổng thể khi triển khai. Nginx là điểm vào duy nhất, chuyển `/api/*` tới dịch vụ nghiệp vụ, hỗ trợ nâng cấp kết nối WebSocket cho ghi âm trực tiếp và chuyển phần còn lại tới máy chủ Next.js, đồng thời chặn mọi đường dẫn `/internal/*`. Dịch vụ nghiệp vụ cung cấp API công khai `/api/v1` cho giao diện và API nội bộ `/internal/agent/v1` cho tác tử. Celery beat chuyển tiếp sự kiện outbox mỗi 2 giây sang Redis; Celery worker thực hiện các bước phiên âm, tóm tắt và lập chỉ mục bằng cách gọi dịch vụ AI. Tệp âm thanh và các phần ghi âm trực tiếp nằm trong kho đối tượng MinIO mà dịch vụ nghiệp vụ, worker và dịch vụ AI cùng truy cập qua mạng. Dịch vụ AI chứa cả mô-đun nhận dạng cục bộ nhận âm thanh PCM từ dịch vụ nghiệp vụ.

![Biểu đồ thành phần kiến trúc tổng thể](Hinhve/so-do/component-kien-truc.png){#fig:component-kien-truc width=0.95}

### Thiết kế tổng quan {#sec:c4-1-2}

Hình [[fig:package-backend]] là biểu đồ gói của dịch vụ nghiệp vụ. Các gói được xếp theo tầng từ trên xuống: `api` ở tầng giao tiếp, `workers` ở tầng tác vụ nền, `services` ở tầng dịch vụ, `domain` và `models` ở tầng dưới, `core` chứa cấu hình, kết nối cơ sở dữ liệu, bảo mật và định nghĩa lỗi dùng chung. Quy tắc phụ thuộc là gói tầng trên chỉ phụ thuộc gói tầng dưới, không có phụ thuộc vòng, và tầng giao tiếp không truy cập trực tiếp mô hình dữ liệu để thay đổi trạng thái mà phải đi qua tầng dịch vụ. Gói `domain` không phụ thuộc gói nào khác trong ứng dụng.

![Biểu đồ phụ thuộc gói của dịch vụ nghiệp vụ](Hinhve/so-do/package-backend.png){#fig:package-backend width=0.95}

Nhiệm vụ của từng gói như sau. Gói `api` gồm các endpoint REST công khai, endpoint công cụ nội bộ cho tác tử, endpoint WebSocket cho ghi âm trực tiếp và endpoint SSE, cùng các dependency dùng chung như lấy người dùng hiện tại, dựng tác nhân và kiểm tra quyền theo cuộc họp. Gói `workers` gồm cấu hình Celery, gốc tổng hợp (composition root) dựng các dịch vụ cho tiến trình nền và các tác vụ xử lý, chuyển tiếp outbox và dọn dẹp phiên ghi âm treo. Gói `services` được chia thành các gói con theo năng lực: phân quyền và biên tập transcript, xử lý nền (`processing`), ghi âm trực tiếp (`live`), truy hồi và hỏi đáp, trợ lý, xuất biên bản (`export`) và gói cước (`billing`). Gói `clients` chứa giao diện và bộ chuyển đổi HTTP tới dịch vụ AI. Gói `domain` chứa liệt kê quyền và trạng thái, lớp `Actor` và các sự kiện miền. Gói `models` chứa mô hình SQLAlchemy.

Hình [[fig:package-ai-service]] là biểu đồ gói của dịch vụ AI. Gói `routers` cung cấp năm nhóm endpoint là âm thanh, vector nhúng, RAG, tác tử và nhận dạng trực tiếp. Gói `pipelines` chứa giao diện xử lý âm thanh và bộ chuyển đổi Gladia. Gói `rag` chứa bộ sinh tóm tắt, bộ sinh câu trả lời, ứng dụng khách LLM và ứng dụng khách vector nhúng. Gói `agent` chứa đồ thị LangGraph, các công cụ được chọn theo phạm vi hội thoại, ứng dụng khách gọi ngược dịch vụ nghiệp vụ và bộ chạy lượt hội thoại. Gói `live_asr` bọc mô hình sherpa-onnx thành phiên nhận dạng streaming. Gói `core` chứa cấu hình, xác thực bằng `X-Service-Token` và lỗi. Tệp `deps.py` là nơi duy nhất tạo các đối tượng phụ thuộc cho router.

![Biểu đồ phụ thuộc gói của dịch vụ AI](Hinhve/so-do/package-ai-service.png){#fig:package-ai-service width=0.95}

### Thiết kế chi tiết gói {#sec:c4-1-3}

Mục này trình bày thiết kế của ba nhóm gói giải quyết các vấn đề trọng tâm của đồ án. Các biểu đồ chỉ nêu tên lớp và quan hệ giữa các lớp; thuộc tính và phương thức của các lớp quan trọng nhất được trình bày ở mục [[sec:c4-2-2]].

Hình [[fig:class-bien-tap]] là thiết kế nhóm gói biên tập transcript. `TranscriptEditor` là lớp trung tâm, mọi thay đổi transcript từ giao diện, tác tử hay tác vụ nền đều đi qua lớp này. Lớp phụ thuộc vào `MeetingAccessPolicy` để kiểm tra quyền, vào `TranscriptPlanner` để lập kế hoạch thao tác và vào `EventBus` để phát sự kiện `TranscriptEdited`. `TranscriptPlanner` là hàm thuần chuyển danh sách thao tác thành danh sách thay đổi dự kiến, không truy cập cơ sở dữ liệu. `TranscriptOperation` là kiểu hợp có phân biệt (discriminated union) theo trường `op`. Lỗi được biểu diễn bằng cây kế thừa gốc `DomainError`; `TranscriptEditor` ném `ConflictError` khi xung đột phiên bản và `PermissionDeniedError` khi thiếu quyền. Mỗi lần thay đổi được lưu thành một change set hợp thành từ nhiều thay đổi đoạn và có thể tham chiếu tới change set mà nó hoàn tác. Các bộ xử lý sự kiện đăng ký với `EventBus` để đánh dấu tóm tắt, chỉ mục là cũ và xếp lịch dựng lại chỉ mục, nhờ đó `TranscriptEditor` không biết gì về tóm tắt hay chỉ mục.

![Thiết kế nhóm gói biên tập transcript](Hinhve/so-do/class-bien-tap.png){#fig:class-bien-tap width=0.95}

Hình [[fig:class-xu-ly-nen]] là thiết kế gói xử lý nền. `ProcessingPipeline` thực hiện một bước cho mỗi tác vụ và trả về kết quả bước, trong đó có thời gian chờ trước lần chạy tiếp theo khi cần thăm dò kết quả ASR hoặc thử lại. Lớp này phụ thuộc các giao diện `AIServiceClient` và `TranscriptIndexer` thay vì lớp cụ thể; `HttpAIServiceClient` và `RetrievalService` là các lớp thực thi. `OutboxService` ghi sự kiện vào bảng outbox trong giao dịch hiện tại, còn `OutboxRelay` đọc sự kiện chưa gửi và gửi qua giao diện `TaskSender`, với lớp thực thi `CeleryTaskSender`. `JobService` quản lý vòng đời tác vụ, và `QuotaService` ghi nhận phút đã dùng đúng một lần khi cuộc họp hoàn tất.

![Thiết kế gói xử lý nền](Hinhve/so-do/class-xu-ly-nen.png){#fig:class-xu-ly-nen width=0.95}

Hình [[fig:class-tro-ly]] là thiết kế nhóm gói trợ lý cuộc họp, trải trên hai dịch vụ. Ở dịch vụ nghiệp vụ, `AssistantService` điều phối một lượt hội thoại: kiểm tra quyền và gói, ký token ủy quyền, mở luồng tới dịch vụ AI qua giao diện `AgentStreamClient` và lưu tin nhắn; với gói Free và khách, lớp này chuyển sang `ChatService` để hỏi đáp thuần. `AgentActionService` quản lý vòng đời đề xuất và dùng lại `TranscriptEditor` khi duyệt. Ở dịch vụ AI, `AgentTurnRunner` chạy đồ thị LangGraph và chuyển sự kiện của đồ thị thành sự kiện SSE; các công cụ gọi `BackendToolClient`, lớp thực thi `HttpBackendToolClient` là nơi duy nhất giữ token ủy quyền.

![Thiết kế nhóm gói trợ lý cuộc họp](Hinhve/so-do/class-tro-ly.png){#fig:class-tro-ly width=0.95}

## Thiết kế chi tiết {#sec:c4-2}

### Thiết kế giao diện {#sec:c4-2-1}

Ứng dụng hướng tới trình duyệt trên máy tính có độ rộng màn hình từ 1280 px trở lên, đồng thời đọc được trên điện thoại có độ rộng 375 px. Thanh điều hướng bên trái có bốn mục là "Bản Ghi", "Dự Án", "Thu Âm Trực Tiếp" và "Thùng Rác"; thanh trên cùng hiển thị gói cước kèm số phút đã dùng và trình đơn tài khoản. Trên màn hình rộng, trang cuộc họp chia đôi theo chiều ngang; trên màn hình hẹp, các khối xếp dọc. Giao diện dùng hệ màu trung tính cho nền và chữ, một màu thương hiệu xanh lục cho trạng thái thành công, màu đỏ cho lỗi và ghi âm, màu hổ phách cho cảnh báo như "Tóm tắt đã cũ". Trạng thái không bao giờ chỉ được biểu diễn bằng màu mà luôn kèm nhãn chữ.

Các quy ước thống nhất khi thiết kế gồm: biểu tượng dùng bộ Lucide dạng SVG; nút chỉ có biểu tượng phải có `aria-label` và chú thích; nhãn tiếng Việt ngắn gọn; thông báo kết quả thao tác hiển thị ở góc màn hình và tự ẩn, riêng thông báo sau khi duyệt đề xuất có nút "Hoàn tác"; lỗi luôn nêu hành động tiếp theo, ví dụ cuộc họp lỗi có nút "Thử lại"; tác vụ dài chạy nền và không khóa toàn bộ giao diện; nội dung nháp luôn có nhãn "Bản nháp — chưa phân biệt người nói" để người dùng không nhầm với transcript chính thức. Không gian làm việc của một cuộc họp là màn hình quan trọng nhất: nửa trái là danh sách đoạn transcript có ô tìm kiếm, nút cuộn theo đoạn đang phát và nút chọn đoạn làm ngữ cảnh cho trợ lý; nửa phải có bốn thẻ "Chi Tiết", "Tóm Tắt & Việc Cần Làm", "Trợ Lý" và "Tài Liệu", cùng nút mở ngăn lịch sử thay đổi; phía dưới là trình phát âm thanh kèm dòng thời gian theo từng người nói. Các màn hình thực tế được minh họa ở mục [[sec:c4-3-3]].

### Thiết kế lớp {#sec:c4-2-2}

Lớp `MeetingAccessPolicy` là điểm phân quyền duy nhất. Phương thức `require(actor, meetingId, permission)` nạp cuộc họp, tính quyền cao nhất mà tác nhân có và ném `PermissionDeniedError` nếu thấp hơn quyền yêu cầu; cuộc họp trong thùng rác được coi như không tồn tại với các thao tác thông thường. Phương thức `grantedPermission` gộp các nguồn quyền: người tạo có quyền quản lý, chủ sở hữu hoặc biên tập viên của dự án liên kết có quyền sửa, người xem dự án có quyền xem, và liên kết chia sẻ cho quyền xem hoặc sửa nhưng không bao giờ cho quyền quản lý. Phương thức `visibleMeetingsClause` trả về điều kiện SQL để danh sách cuộc họp chỉ gồm cuộc họp người dùng được xem.

Lớp `TranscriptEditor` có ba phương thức công khai. `apply` kiểm tra quyền sửa, khóa dòng cuộc họp bằng `SELECT ... FOR UPDATE`, so sánh `expectedRevision` với phiên bản hiện tại, lập kế hoạch, ghi change set và các đoạn trong cùng giao dịch, rồi phát sự kiện. `preview` chỉ lập kế hoạch và trả bản so sánh, không ghi. `revert` tạo phép nghịch đảo của một change set và áp dụng như change set mới. Lớp `AgentActionService` lưu đề xuất qua `propose`, áp dụng qua `approve` bằng chính `TranscriptEditor` với tác nhân là trợ lý, và từ chối qua `reject`; hằng `PROPOSAL_TTL` bằng 30 phút. Lớp `RetrievalService` thực thi hai giao diện `TranscriptIndexer` và `TranscriptRetriever`: `rebuildIndex` chia transcript theo lượt nói, gọi dịch vụ AI để tính vector theo lô và thay toàn bộ chỉ mục của cuộc họp; `search` chạy một câu SQL hợp nhất hai nhánh truy hồi với 30 ứng viên mỗi nhánh và $k = 60$. Việc che nội dung dùng danh sách khoảng ký tự `redacted_spans` trên mỗi đoạn; bản gốc chỉ trả về cho người có quyền quản lý, còn người xem, khách, tóm tắt, chỉ mục và tệp xuất chỉ thấy văn bản đã che.

Trạng thái xử lý của cuộc họp được kiểm soát bởi máy trạng thái ở Hình [[fig:state-ban-ghi]]. Hàm `transition` trong gói `processing` là nơi duy nhất thay đổi trạng thái và từ chối mọi chuyển trạng thái không có trong bảng `ALLOWED_TRANSITIONS`. Trạng thái `recording` được thêm cho cuộc họp đang ghi âm trực tiếp. Bản tóm tắt và chỉ mục có trạng thái riêng `none`, `pending`, `ready`, `stale`, `failed`, nên lỗi của một trong hai không làm hỏng transcript.

![Biểu đồ trạng thái của cuộc họp](Hinhve/so-do/state-ban-ghi.png){#fig:state-ban-ghi width=0.9}

Luồng thông điệp giữa các đối tượng được minh họa bằng biểu đồ tuần tự theo ký pháp UML 2.5.1 [@uml], trong đó biên giao tiếp, bộ điều khiển, dịch vụ, cơ sở dữ liệu và hệ thống ngoài được phân biệt bằng ký hiệu và khuôn mẫu (stereotype) tương ứng. Hình [[fig:seq-tai-len]] là biểu đồ tuần tự phần tiếp nhận của use case "Tải lên và xử lý tệp ghi âm". Điểm đáng chú ý là yêu cầu tải lên kết thúc ngay sau khi giao dịch ghi cuộc họp, tác vụ và sự kiện outbox được xác nhận; mọi bước gọi dịch vụ ngoài diễn ra trong tiến trình nền. Hình [[fig:seq-xu-ly-nen]] là phần xử lý nền: việc chờ kết quả Gladia được thực hiện bằng cơ chế thử lại có hẹn giờ của Celery chứ không giữ tiến trình, sau đó hai tác vụ tóm tắt và lập chỉ mục chạy song song.

![Biểu đồ tuần tự tiếp nhận tệp ghi âm](Hinhve/so-do/seq-tai-len.png){#fig:seq-tai-len width=0.95}

![Biểu đồ tuần tự xử lý nền một bản ghi](Hinhve/so-do/seq-xu-ly-nen.png){#fig:seq-xu-ly-nen width=0.95}

Hình [[fig:seq-ghi-am]] là biểu đồ tuần tự của use case "Ghi âm trực tiếp có transcript nháp". Âm thanh đi theo hai nhánh độc lập tại backend: nhánh ghi bền xuống kho đối tượng theo phần năm giây và nhánh chuyển tiếp tới mô hình nhận dạng cục bộ để lấy bản nháp, nên lỗi hay quá tải của nhận dạng không làm mất âm thanh. Khi kết thúc, backend ghép các phần và đưa bản ghi vào cùng quy trình xử lý như tệp tải lên.

![Biểu đồ tuần tự ghi âm trực tiếp](Hinhve/so-do/seq-ghi-am.png){#fig:seq-ghi-am width=0.95}

Hình [[fig:seq-hoi-dap]] là biểu đồ tuần tự của use case "Hỏi đáp có trích dẫn". Dịch vụ nghiệp vụ tự thực hiện truy hồi và chỉ gửi 5 đoạn cho dịch vụ AI, nên kích thước yêu cầu tới mô hình không tăng theo độ dài cuộc họp. Trích dẫn được dựng từ nhãn mà mô hình thực sự dùng, ánh xạ ngược về đoạn và mốc thời gian đã biết, mô hình không tự tính mốc thời gian.

![Biểu đồ tuần tự hỏi đáp có trích dẫn](Hinhve/so-do/seq-hoi-dap.png){#fig:seq-hoi-dap width=0.95}

Hình [[fig:seq-de-xuat]] và Hình [[fig:seq-duyet-de-xuat]] là biểu đồ tuần tự của use case "Yêu cầu trợ lý chỉnh sửa và duyệt đề xuất". Quy trình gồm hai giai đoạn tách biệt: giai đoạn trợ lý tạo đề xuất trong một luồng SSE, và giai đoạn người dùng duyệt qua một yêu cầu HTTP riêng. Giữa hai giai đoạn, đề xuất chỉ tồn tại trong bảng `agent_actions`, tiến trình tác tử không phải chờ. Chi tiết về cơ chế này được trình bày trong mục [[sec:c5-1]].

![Biểu đồ tuần tự trợ lý tạo đề xuất](Hinhve/so-do/seq-de-xuat.png){#fig:seq-de-xuat width=0.95}

![Biểu đồ tuần tự duyệt đề xuất](Hinhve/so-do/seq-duyet-de-xuat.png){#fig:seq-duyet-de-xuat width=0.95}

Hình [[fig:seq-thu-vien]] mô tả lượt tìm bản ghi đã xóa. Máy chủ kiểm tra chủ sở hữu hội thoại và hạn mức câu hỏi. Tác tử thư viện có sáu công cụ: tìm cuộc họp, tìm đoạn phiên âm, liệt kê đầu việc, thống kê, đọc tóm tắt và tìm trong thùng rác. Tác tử trong cuộc họp dùng được năm công cụ thư viện đầu tiên cùng các công cụ của bản ghi. Khi tìm ở cấp cuộc họp, dịch vụ có thể đối chiếu tiêu đề và dữ liệu tổng hợp trong `meeting_digests`, gồm chủ đề, phân loại, người nói và tóm tắt.

![Biểu đồ tuần tự tìm bản ghi trong thùng rác từ hội thoại thư viện](Hinhve/so-do/seq-thu-vien.png){#fig:seq-thu-vien width=0.95}

### Thiết kế cơ sở dữ liệu {#sec:c4-2-3}

Cơ sở dữ liệu được thiết kế theo mô hình thực thể liên kết [@chen] rồi ánh xạ sang lược đồ quan hệ trên PostgreSQL 16. Lược đồ gồm 33 bảng, chia thành bảy nhóm như Bảng [[tab:t4-1]]. Do số bảng lớn, biểu đồ thực thể liên kết được tách thành ba hình theo ký pháp chân chim.

| Nhóm | Bảng |
|---|---|
| Tài khoản và phiên đăng nhập | `users`, `auth_sessions`, `refresh_tokens`, `login_history`, `oauth_accounts` |
| Dự án | `projects`, `project_members`, `project_invitations`, `project_activities`, `project_meetings` |
| Cuộc họp và nội dung | `meetings`, `audio_files`, `transcript_segments`, `meeting_summaries`, `action_items`, `meeting_share_links` |
| Ghi âm trực tiếp | `live_sessions`, `draft_segments` |
| Lịch sử chỉnh sửa | `transcript_change_sets`, `transcript_segment_changes` |
| Xử lý nền và truy hồi | `processing_jobs`, `outbox_events`, `transcript_chunks`, `meeting_digests` |
| Trợ lý, gói cước và thanh toán | `agent_conversations`, `agent_messages`, `agent_actions`, `meeting_artifacts`, `plan_configs`, `subscriptions`, `meeting_quota_usage_events`, `payment_orders`, `sepay_webhook_events` |

: Các nhóm bảng trong cơ sở dữ liệu {#tab:t4-1}

Hình [[fig:erd-tai-khoan-du-an]] trình bày nhóm tài khoản và dự án. Một người dùng có nhiều phiên đăng nhập (`auth_sessions`) gắn với các refresh token, lịch sử đăng nhập và các tài khoản Google đã liên kết. Quan hệ nhiều – nhiều giữa người dùng và dự án được tách thành bảng `project_members` có cột vai trò, giữa dự án và cuộc họp thành bảng `project_meetings`; lời mời và nhật ký hoạt động của dự án có bảng riêng.

![Biểu đồ thực thể liên kết nhóm tài khoản và dự án](Hinhve/so-do/erd-tai-khoan-du-an.png){#fig:erd-tai-khoan-du-an width=0.95}

Hình [[fig:erd-ban-ghi]] trình bày nhóm cuộc họp, ghi âm trực tiếp, xử lý nền và lịch sử chỉnh sửa. Một cuộc họp có nhiều tệp âm thanh, nhiều đoạn transcript, tối đa một bản tóm tắt, nhiều đầu việc, nhiều tác vụ xử lý và nhiều đoạn chỉ mục. Phiên ghi âm trực tiếp và các đoạn nháp của nó có bảng riêng; đoạn nháp bị xóa khi transcript chính thức thay thế. Mỗi lần chỉnh sửa là một dòng `transcript_change_sets` hợp thành từ nhiều dòng `transcript_segment_changes`. Bảng `outbox_events` không có khóa ngoại vì đó là hàng đợi gửi tác vụ, độc lập với dữ liệu nghiệp vụ.

![Biểu đồ thực thể liên kết nhóm cuộc họp, ghi âm trực tiếp và lịch sử chỉnh sửa](Hinhve/so-do/erd-ban-ghi.png){#fig:erd-ban-ghi width=0.95}

Hình [[fig:erd-tro-ly-thanh-toan]] trình bày nhóm chia sẻ, trợ lý, gói cước và thanh toán. Một người dùng có thể mở nhiều hội thoại cho cùng cuộc họp; mỗi hội thoại có nhiều tin nhắn và nhiều đề xuất; một đề xuất khi được áp dụng tham chiếu tới change set tạo ra. Đơn thanh toán tham chiếu tới gói và người dùng, còn thông báo giao dịch của SePay được lưu riêng với khóa chống xử lý trùng.

![Biểu đồ thực thể liên kết nhóm trợ lý, gói cước và thanh toán](Hinhve/so-do/erd-tro-ly-thanh-toan.png){#fig:erd-tro-ly-thanh-toan width=0.95}

Các quyết định thiết kế cơ sở dữ liệu đáng chú ý được thể hiện qua cấu trúc ba bảng trong Bảng [[tab:t4-2]], Bảng [[tab:t4-3]] và Bảng [[tab:t4-4]]. Cột `meetings.transcript_revision` là bộ đếm tăng sau mỗi thay đổi transcript, làm cơ sở cho khóa lạc quan và để vô hiệu hóa đề xuất cũ. Bảng `transcript_segment_changes` lưu trạng thái trước và sau của đoạn dạng JSONB, cột `segment_id` cố ý không có khóa ngoại vì đoạn đã bị xóa vẫn phải khôi phục được khi hoàn tác. Bảng `transcript_chunks` lưu vector 384 chiều với chỉ mục HNSW theo khoảng cách cosine, và cột `tsv` là cột sinh tự động kiểu `tsvector` với chỉ mục GIN.

| Cột | Kiểu | Ràng buộc | Mô tả |
|---|---|---|---|
| `id` | UUID | PK | Mã cuộc họp |
| `title` | VARCHAR | NOT NULL | Tiêu đề |
| `status` | VARCHAR | CHECK | `draft`, `recording`, `uploaded`, `transcribing`, `summarizing`, `indexing`, `ready`, `failed` |
| `summary_status`, `index_status` | VARCHAR | CHECK | `none`, `pending`, `ready`, `stale`, `failed` |
| `transcript_revision` | INTEGER | NOT NULL, mặc định 0 | Phiên bản transcript, tăng sau mỗi thay đổi |
| `failure_stage`, `failure_reason` | VARCHAR, TEXT | NULL | Giai đoạn và lý do lỗi hiển thị cho người dùng |
| `is_demo` | BOOLEAN | NOT NULL | Đánh dấu dữ liệu mẫu, chỉ có ở môi trường phát triển |
| `duration_seconds` | FLOAT | | Thời lượng đo bằng `ffprobe` |
| `created_by` | UUID | FK → `users.id`, có chỉ mục | Người tạo, có quyền quản lý |
| `deleted_at` | TIMESTAMPTZ | NULL | Thời điểm đưa vào thùng rác; NULL nếu chưa xóa |
| `created_at`, `updated_at` | TIMESTAMPTZ | mặc định `now()` | Thời điểm tạo, cập nhật |


: Cấu trúc bảng `meetings` {#tab:t4-2}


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


: Cấu trúc các bảng lịch sử chỉnh sửa {#tab:t4-3}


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


: Cấu trúc bảng `agent_actions` {#tab:t4-4}


Bảng `agent_conversations` lưu phạm vi và tiêu đề hội thoại. Hội thoại thư viện có thể gắn với dự án và không cần khóa ngoại tới một cuộc họp. Với tài liệu tạo từ mẫu, `meeting_artifacts` lưu nguồn tạo, mã mẫu và dấu băm của nội dung nguồn. Người dùng có thể xuất danh sách đầu việc thành bảng tính hoặc tạo bản phiên âm dạng DOCX.

Lược đồ được quản lý bằng Alembic với 19 phiên bản di chuyển (`0001` tới `0019`), container `migrate` chạy `alembic upgrade head` trước khi dịch vụ nghiệp vụ khởi động và CI chạy `alembic check` để bảo đảm mô hình và lược đồ không lệch nhau. Mọi cột thời gian dùng kiểu `timestamptz`, tiền dùng `NUMERIC(12,2)`, các cột trạng thái có ràng buộc CHECK. Trạng thái hội thoại nội bộ của LangGraph được lưu ở lược đồ riêng `langgraph`, tách khỏi lược đồ nghiệp vụ.

## Xây dựng ứng dụng {#sec:c4-3}

### Thư viện và công cụ sử dụng {#sec:c4-3-1}

Bảng [[tab:t4-5]] liệt kê ngôn ngữ, thư viện và công cụ chính cùng phiên bản lấy từ `requirements.txt`, `package.json`, `Dockerfile` và tệp Compose của dự án. Ký hiệu `~=` là phiên bản tương thích, `>=` là phiên bản tối thiểu.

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
| Kho đối tượng | MinIO (máy chủ), thư viện `minio` | thư viện ~=7.2.20 | https://min.io |
| Tác tử | LangGraph, langgraph-checkpoint-postgres | ~=1.2.22, ~=3.2.1 | https://github.com/langchain-ai/langgraph |
| Mô hình ngôn ngữ | langchain-openai, langchain-google-genai | ~=1.8.0, ~=4.5.2 | https://python.langchain.com |
| Nhận dạng cục bộ | sherpa-onnx | ~=2.0.3 | https://github.com/k2-fsa/sherpa-onnx |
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

: Danh sách thư viện và công cụ sử dụng {#tab:t4-5}


### Kết quả đạt được {#sec:c4-3-2}

Sản phẩm của đồ án gồm ba ứng dụng được đóng gói thành ảnh Docker và hai tệp Compose cho môi trường production và cho hạ tầng chạy cục bộ. Ứng dụng giao diện Next.js cung cấp các nhóm trang: danh sách bản ghi, dự án, thu âm trực tiếp, thùng rác, không gian làm việc của cuộc họp, xác thực, hồ sơ và bảo mật tài khoản, bảng giá và trang xem liên kết chia sẻ. Dịch vụ nghiệp vụ cung cấp 101 điểm cuối REST công khai, 7 điểm cuối công cụ nội bộ cho tác tử, một điểm cuối WebSocket cho ghi âm trực tiếp và các tác vụ nền. Dịch vụ AI cung cấp các điểm cuối phiên âm, vector nhúng, tóm tắt, trả lời RAG, lượt tác tử và nhận dạng trực tiếp. Kèm theo là đặc tả OpenAPI sinh tự động từ ứng dụng và bộ tài liệu yêu cầu, kiến trúc, kiểm thử, triển khai. Bảng [[tab:t4-6]] thống kê mã nguồn, đếm bằng `git ls-files` và `wc -l` trên các tệp `.py`, `.ts`, `.tsx` thuộc kho mã ngày 09/12/2026.

| Thành phần | Số tệp | Số dòng |
|---|---|---|
| Dịch vụ nghiệp vụ (`backend-api/app`) | 154 | 18.328 |
| Di chuyển lược đồ (`backend-api/alembic`) | 16 | 1.321 |
| Kiểm thử dịch vụ nghiệp vụ (`backend-api/tests`) | 51 | 9.218 |
| Dịch vụ AI (`ai-service/app`) | 51 | 5.223 |
| Kiểm thử dịch vụ AI (`ai-service/tests`) | 28 | 3.769 |
| Giao diện (`frontend/src`) | 188 | 17.219 |
| Kiểm thử giao diện (`frontend/tests`) | 23 | 1.081 |
| **Tổng** | **511** | **56.159** |

: Thống kê mã nguồn {#tab:t4-6}


### Minh họa các chức năng chính {#sec:c4-3-3}

Mục này minh họa các chức năng chính trên bản chạy thật của hệ thống. Dữ liệu trong các ảnh là cuộc họp giả lập do sinh viên tạo ra, gồm ba người nói hư cấu và nội dung họp lập kế hoạch sprint; không có dữ liệu của người thật hay bản ghi của bên thứ ba. Tệp ghi âm được sinh bằng công cụ chuyển văn bản thành giọng nói, nên transcript bản nháp ở Hình [[fig:m21]] còn lỗi nhận dạng.

Hình [[fig:m03]] là màn hình danh sách bản ghi và Hình [[fig:m04]] là hộp thoại tải lên, nơi người dùng chọn dự án, nhập tiêu đề và chọn tệp; cuộc họp đang xử lý hiển thị nhãn trạng thái theo từng giai đoạn.

![Màn hình danh sách bản ghi](Hinhve/man-hinh/m03-bang-dieu-khien.png){#fig:m03 width=0.75}

![Hộp thoại tải lên tệp ghi âm](Hinhve/man-hinh/m04-tai-len.png){#fig:m04 width=0.75}

Hình [[fig:m07]] là không gian làm việc của một cuộc họp đã xử lý xong, với danh sách đoạn theo người nói, bảng thông tin người nói, thẻ tóm tắt và việc cần làm, trình phát âm thanh và dòng thời gian từng người. Hình [[fig:m09]] là câu trả lời có trích dẫn trong thẻ trợ lý; nhấn vào trích dẫn sẽ tua âm thanh tới đoạn tương ứng.

![Không gian làm việc của cuộc họp](Hinhve/man-hinh/m07-khong-gian-lam-viec.png){#fig:m07 width=0.75}

![Câu trả lời có trích dẫn](Hinhve/man-hinh/m09-hoi-dap-trich-dan.png){#fig:m09 width=0.75}

Hình [[fig:m10]] là thẻ đề xuất khi người dùng gói trả phí yêu cầu trợ lý chỉnh sửa, gồm bảng so sánh trước và sau cùng các nút "Áp dụng", "Sửa", "Bỏ qua". Hình [[fig:m12]] là đề xuất che nội dung theo yêu cầu, và Hình [[fig:m14]] là ngăn lịch sử thay đổi, phân biệt thay đổi của người dùng và của trợ lý, có nút "Hoàn tác".

![Thẻ đề xuất chỉnh sửa của trợ lý](Hinhve/man-hinh/m10-de-xuat-tro-ly.png){#fig:m10 width=0.75}

![Đề xuất che nội dung nhạy cảm](Hinhve/man-hinh/m12-de-xuat-che-noi-dung.png){#fig:m12 width=0.75}

![Ngăn lịch sử thay đổi](Hinhve/man-hinh/m14-lich-su-thay-doi.png){#fig:m14 width=0.75}

Hình [[fig:m21]] là màn hình thu âm trực tiếp với đồng hồ, thanh mức âm lượng, nút tạm dừng và khung bản nháp hiện dần. Hình [[fig:m18b]] là không gian của một dự án, nơi gom các cuộc họp và quản lý thành viên theo vai trò, và Hình [[fig:m19]] là thùng rác với thao tác khôi phục và xóa vĩnh viễn.

![Thu âm trực tiếp với bản nháp hiện dần](Hinhve/man-hinh/m21-ghi-am-truc-tiep.png){#fig:m21 width=0.75}

![Không gian dự án](Hinhve/man-hinh/m18b-khong-gian-du-an.png){#fig:m18b width=0.75}

![Thùng rác](Hinhve/man-hinh/m19-thung-rac.png){#fig:m19 width=0.75}

Hình [[fig:m17]] là bảng gói cước với hạn mức từng gói và mã VietQR khi mua gói, Hình [[fig:m20]] là màn hình bảo mật tài khoản liệt kê các thiết bị đang đăng nhập, và Hình [[fig:m23]] là giao diện trên điện thoại.

![Bảng gói cước và thanh toán](Hinhve/man-hinh/m17-bang-gia.png){#fig:m17 width=0.75}

![Bảo mật tài khoản và thiết bị đăng nhập](Hinhve/man-hinh/m20-bao-mat-tai-khoan.png){#fig:m20 width=0.75}

![Giao diện trên điện thoại](Hinhve/man-hinh/m23-giao-dien-di-dong.png){#fig:m23 width=0.3}

## Kiểm thử {#sec:c4-4}

Kiểm thử được tổ chức thành các tầng: kiểm thử đơn vị cho các hàm thuần như bộ lập kế hoạch thao tác, chia đoạn, máy trạng thái và bộ phân tích sự kiện SSE; kiểm thử tích hợp API chạy ứng dụng FastAPI trong tiến trình với cơ sở dữ liệu thật; kiểm thử bảo mật bằng ma trận phân quyền; và kiểm thử hợp đồng giữa đặc tả OpenAPI với ứng dụng. Các ca kiểm thử được thiết kế bằng kỹ thuật hộp đen, cụ thể là phân hoạch tương đương và phân tích giá trị biên [@myers], kết hợp kiểm thử chuyển trạng thái cho máy trạng thái và vòng đời đề xuất. Tài liệu ca kiểm thử theo cấu trúc của ISO/IEC/IEEE 29119-3 [@iso29119]. Các dịch vụ ngoài (Gladia, LLM, ffprobe, mô hình nhận dạng cục bộ) được thay bằng bản giả tiêm qua giao diện; tác tử trong kiểm thử là mô hình giả có kịch bản. Mục này trình bày ca kiểm thử của bốn chức năng quan trọng nhất; mỗi ca được ánh xạ tới hàm kiểm thử tự động tương ứng trong kho mã, và tất cả các ca trong các bảng này đều đạt ở lần chạy cuối.

Bảng [[tab:t4-7]] là các ca kiểm thử cho chức năng tải lên tệp ghi âm, phân hoạch theo định dạng, nội dung, kích thước, hạn mức và quyền.

| Mã | Đầu vào và điều kiện | Kết quả mong đợi | Hàm kiểm thử |
|---|---|---|---|
| TC-UPL-01 | Chưa đăng nhập, tải tệp hợp lệ | 401, không tạo cuộc họp | `test_anonymous_upload_is_rejected` |
| TC-UPL-02 | Đã đăng nhập, tệp hợp lệ | Cuộc họp ở `uploaded`, thuộc người tải | `test_upload_creates_owned_meeting_in_uploaded_state` |
| TC-UPL-03 | Hai lần tải tệp cùng tên | Hai khóa lưu trữ khác nhau, không ghi đè | `test_same_filename_twice_never_overwrites` |
| TC-UPL-04 | Phần mở rộng không hỗ trợ; nội dung không khớp phần mở rộng | 400, không để lại tệp | `test_invalid_uploads_are_rejected_and_leave_no_file` |
| TC-UPL-05 | Tệp vượt giới hạn kích thước (giá trị biên) | 413 `UPLOAD_TOO_LARGE`, xóa phần đã ghi | `test_oversized_upload_returns_413_and_deletes_partial_file` |
| TC-UPL-06 | Hạn mức còn lại bằng 0 (giá trị biên) | 402 trước khi lưu tệp | `test_upload_is_blocked_when_quota_is_exhausted` |
| TC-UPL-07 | Tải lên thành công | Tác vụ và sự kiện outbox được ghi trong cùng giao dịch | `test_upload_queues_the_job_through_the_outbox_in_the_same_transaction` |
| TC-UPL-08 | Người chỉ có quyền xem tải vào cuộc họp | 403 | `test_cannot_upload_into_meeting_without_edit_access` |
| TC-UPL-09 | Tải vào cuộc họp đang xử lý | 409 | `test_upload_into_meeting_being_processed_conflicts` |
| TC-UPL-10 | Khóa lưu trữ chứa `../` | Bị từ chối, không thoát khỏi thư mục gốc | `test_storage_resolve_rejects_path_traversal` |
| TC-UPL-11 | Cuộc họp `failed`, yêu cầu xử lý lại | Tạo tác vụ mới | `test_failed_meeting_can_be_reprocessed_with_a_new_job` |


: Ca kiểm thử chức năng tải lên tệp ghi âm {#tab:t4-7}


Bảng [[tab:t4-8]] là các ca kiểm thử cho tầng lệnh biên tập transcript, tập trung vào phiên bản, tương tranh và hoàn tác.

| Mã | Đầu vào và điều kiện | Kết quả mong đợi | Hàm kiểm thử |
|---|---|---|---|
| TC-TR-01 | Mỗi loại trong bảy thao tác, áp dụng rồi hoàn tác | Transcript trở về đúng trạng thái trước | `test_every_operation_applies_and_reverts_to_the_exact_previous_state` |
| TC-TR-02 | Áp dụng một thao tác | Ghi lịch sử, tăng phiên bản đoạn và transcript, ghi tác nhân | `test_apply_records_history_versions_and_actor` |
| TC-TR-03 | `expected_revision` nhỏ hơn phiên bản hiện tại | 409 `TRANSCRIPT_REVISION_CONFLICT`, không thay đổi gì | `test_stale_expected_revision_is_a_conflict_and_changes_nothing` |
| TC-TR-04 | Tác nhân là trợ lý, không gửi phiên bản | Bị từ chối (`EXPECTED_REVISION_REQUIRED`) | `test_agent_edits_must_state_their_base_revision` |
| TC-TR-05 | Người chỉ có quyền xem gọi áp dụng, xem trước, hoàn tác | 403 cho cả ba | `test_viewers_cannot_edit_preview_or_revert` |
| TC-TR-06 | Gọi xem trước | Không ghi dữ liệu | `test_preview_never_writes` |
| TC-TR-07 | Thao tác không làm thay đổi gì | Bị từ chối | `test_operations_that_change_nothing_are_rejected` |
| TC-TR-08 | Hoàn tác khi có lần sửa muộn hơn cùng đoạn; hoàn tác hai lần | 409 cho cả hai trường hợp | `test_revert_refuses_to_overwrite_a_later_edit_and_cannot_run_twice` |
| TC-TR-09 | Sửa transcript khi tóm tắt và chỉ mục đang `ready` | Cả hai chuyển `stale`, xếp đúng một lần dựng lại chỉ mục | `test_edit_marks_summary_and_index_stale_and_queues_one_delayed_reindex` |

: Ca kiểm thử tầng lệnh biên tập transcript {#tab:t4-8}


Bảng [[tab:t4-9]] là các ca kiểm thử cho vòng đời đề xuất của trợ lý, thiết kế theo kỹ thuật kiểm thử chuyển trạng thái giữa các trạng thái `proposed`, `applied`, `rejected` và `expired`.

| Mã | Đầu vào và điều kiện | Kết quả mong đợi | Hàm kiểm thử |
|---|---|---|---|
| TC-AG-01 | Duyệt đề xuất hợp lệ | Áp dụng qua tầng lệnh, lịch sử ghi tác nhân là trợ lý | `test_approve_applies_through_the_command_layer_and_records_the_agent` |
| TC-AG-02 | Hoàn tác thay đổi do trợ lý tạo | Văn bản trở về đúng như trước | `test_approved_agent_edit_can_be_reverted_to_the_exact_previous_text` |
| TC-AG-03 | Transcript đã đổi sau khi tạo đề xuất | 409, đề xuất chuyển `expired` | `test_stale_proposals_return_409_and_are_marked_expired` |
| TC-AG-04 | Duyệt sau 30 phút (giá trị biên) | Bị từ chối do hết hạn | `test_proposals_expire_after_thirty_minutes` |
| TC-AG-05 | Từ chối rồi duyệt lại | Quyết định là cuối cùng | `test_reject_discards_and_a_decision_is_final` |
| TC-AG-06 | Người khác duyệt đề xuất | Bị từ chối | `test_only_the_owner_of_a_proposal_can_decide_it` |
| TC-AG-07 | Sửa thao tác trước khi duyệt | Áp dụng thao tác đã sửa | `test_user_can_edit_the_operations_before_approving` |
| TC-AG-08 | Đề xuất tạo lại tóm tắt | Chỉ xếp tác vụ sau khi duyệt | `test_summary_regeneration_proposal_queues_a_job_only_after_approval` |

: Ca kiểm thử vòng đời đề xuất của trợ lý {#tab:t4-9}


Bảng [[tab:t4-10]] là các ca kiểm thử cho ghi âm trực tiếp, tập trung vào giao thức khung có số thứ tự, mất kết nối và hết hạn mức.

| Mã | Đầu vào và điều kiện | Kết quả mong đợi | Hàm kiểm thử |
|---|---|---|---|
| TC-LIV-01 | Bắt đầu ghi | Tạo cuộc họp `recording` và phiên ghi | `test_start_creates_a_recording_meeting_and_session` |
| TC-LIV-02 | Gửi các khung âm thanh | Lưu theo phần và xác nhận (ack) | `test_frames_are_stored_in_parts_and_acknowledged` |
| TC-LIV-03 | Khung trùng; khung bị thiếu | Bỏ qua khung trùng; yêu cầu gửi lại khi thiếu | `test_duplicate_frames_are_ignored_and_gaps_ask_for_resend` |
| TC-LIV-04 | Mất kết nối rồi nối lại | Giữ âm thanh, tiếp tục từ khung đã lưu | `test_disconnect_keeps_audio_and_a_reconnect_resumes_from_the_stored_frame` |
| TC-LIV-05 | Kết thúc phiên | Ghép các phần và xếp xử lý chính thức | `test_finalize_joins_parts_and_queues_official_processing` |
| TC-LIV-06 | Kết thúc phiên không có âm thanh | Hủy cuộc họp | `test_finalize_without_audio_discards_the_meeting` |
| TC-LIV-07 | Nhận dạng cục bộ không sẵn sàng | Tiếp tục ghi, không có bản nháp | `test_recording_continues_audio_only_when_the_recogniser_is_unavailable` |
| TC-LIV-08 | Hết hạn mức khi đang ghi | Kết thúc phiên | `test_exhausted_quota_ends_the_recording` |
| TC-LIV-09 | Phiên treo quá hạn | Tiến trình dọn dẹp kết thúc phiên; phiên mới không bị động tới | `test_reaper_finishes_stale_sessions_and_leaves_fresh_ones` |
| TC-LIV-10 | Máy khách nối lại SSE với `Last-Event-ID` | Chỉ nhận phần chưa có | `test_reconnect_with_last_event_id_skips_what_the_client_has` |

: Ca kiểm thử ghi âm trực tiếp và luồng sự kiện {#tab:t4-10}


Ngoài bốn nhóm trên, ma trận phân quyền `test_route_authorization_matrix` kiểm tra các API theo cuộc họp với bảy vai trò: người tạo cuộc họp, biên tập viên và người xem của dự án liên kết, khách có liên kết xem, khách có liên kết sửa, người dùng khác và người chưa đăng nhập; mỗi vai trò thấp hơn quyền yêu cầu phải nhận mã lỗi `MEETING_FORBIDDEN`. Bộ kiểm thử `test_assistant_turns.py` mô phỏng tác tử bị chiếm quyền bởi lệnh chèn trong transcript và xác nhận tác tử vẫn chỉ tạo được đề xuất, không đọc được cuộc họp khác. Bộ kiểm thử `test_redaction.py` kiểm tra rằng văn bản đã che không lọt vào bản xuất, tóm tắt, chỉ mục hay lịch sử của khách.

Bảng [[tab:t4-11]] tổng hợp kết quả lần chạy toàn bộ bộ kiểm thử tự động khi hoàn thiện đồ án.

| Bộ kiểm thử | Đạt | Bỏ qua | Không đạt |
|---|---|---|---|
| Dịch vụ nghiệp vụ | 688 | 9 | 0 |
| Dịch vụ AI | 277 | 1 | 0 |
| Giao diện (Node test runner) | 102 | 0 | 0 |
| **Tổng** | **1.067** | **10** | **0** |

: Tổng hợp kết quả kiểm thử tự động {#tab:t4-11}


Các ca bị bỏ qua không phải ca không đạt: chúng cần PostgreSQL có pgvector (truy hồi vector, khóa dòng, thanh toán đồng thời, checkpoint của tác tử) và được đánh dấu bỏ qua khi chạy trên SQLite; các ca này chạy được trên PostgreSQL. Hạn chế của bộ kiểm thử tự động là hành vi của mô hình ngôn ngữ thật, như chọn đúng công cụ và kháng chèn lệnh, không được kiểm tra vì kiểm thử dùng tác tử giả; phần này được đánh giá riêng ở mục [[sec:c4-5-2]]. Luồng giao diện cũng được kiểm tra thủ công trên trình duyệt thật trong quá trình chụp ảnh minh họa ở mục [[sec:c4-3-3]].

## Đánh giá thực nghiệm mô hình {#sec:c4-5}

Mục này trình bày các thực nghiệm chạy trên mô hình và dịch vụ thật: chọn mô hình nhận dạng cục bộ cho bản nháp, đo chất lượng nhận dạng và phân tách người nói của Gladia, đo chất lượng truy hồi, đo chất lượng hỏi đáp có trích dẫn và đánh giá trợ lý cuộc họp trên bộ ca hỏi đáp và chỉnh sửa. Các chỉ số tương ứng với nhóm yêu cầu NFR-AIQ ở mục [[sec:c2-4]]. Toàn bộ mã đo nằm trong thư mục `scripts/benchmark/` và kết quả thô trong `docs/05-testing/benchmark/`.

### Nhận dạng tiếng nói cục bộ cho bản nháp {#sec:c4-5-1}

Thực nghiệm chạy ba mô hình Zipformer streaming tiếng Việt qua `sherpa-onnx` 2.0.3 trên CPU Apple Silicon, 2 luồng, giải mã `greedy_search`. Dữ liệu là một tệp hội thoại hai người dài 530 giây, 1.723 từ. Do không có bản chép tay do người duyệt, bản phiên âm của Gladia trên cùng tệp được dùng làm tham chiếu, nên WER trong Bảng [[tab:t4-12]] là độ lệch so với Gladia chứ không phải sai số tuyệt đối. RTF là thời gian giải mã chia cho thời lượng âm thanh khi cấp dữ liệu nhanh hơn thời gian thực.

| Mô hình | Dung lượng | WER so với Gladia | RTF | Giấy phép |
|---|---|---|---|
| VietNote-Zipformer-78M-Streaming, int8 | 87 MB | 13,8% | 0,027 | CC BY-NC-SA 4.0 |
| VietNote-Zipformer-78M-Streaming, fp32 | 287 MB | 14,1% | 0,040 | CC BY-NC-SA 4.0 |
| Zipformer-30M-RNNT-Streaming-6000h, chunk 32 fp16 | 51 MB | 11,3% | 0,031 | CC BY-NC-ND 4.0 |

: Kết quả thực nghiệm nhận dạng streaming cục bộ {#tab:t4-12}

Cả ba mô hình đạt chỉ tiêu WER không quá 30% và RTF không quá 0,3 đặt ra ở mục [[sec:c2-4]]. Đồ án chọn bản int8 của VietNote làm mặc định vì nhẹ, nhận được từ tiếng Anh xen trong câu, và chênh lệch WER với bản fp32 không đáng kể; mô hình thứ ba có WER thấp nhất nhưng xuất chữ in hoa toàn bộ và giấy phép không cho tạo bản phái sinh. Kết quả có ba hạn chế: chỉ một tệp thử với hai người nói; đo trên Apple Silicon nên máy chủ x86 cần đo lại; cả hai mô hình có giấy phép phi thương mại nên cần thay thế nếu triển khai thu phí. Vì bản nháp luôn bị thay bằng transcript chính thức của Gladia, sai số của bản nháp không ảnh hưởng tới biên bản cuối.

### Dữ liệu và chỉ số đánh giá chất lượng AI {#sec:c4-5-3}

Để đo các chỉ tiêu ở mục [[sec:c2-4]], đồ án dùng ba bộ dữ liệu. Bộ thứ nhất là FLEURS tiếng Việt [@fleurs], tập test, lấy ngẫu nhiên 150 câu đọc (31,4 phút, 4.672 từ) kèm văn bản chuẩn do người gán nhãn. Bộ này là giọng người thật nhưng là câu đọc, không phải hội thoại, và toàn bộ người đọc là nam. Bộ thứ hai là một cuộc họp kịch bản do sinh viên viết: 95 lượt nói của năm người (2.039 từ) về tiến độ một dự án phần mềm, được đọc bằng năm giọng của dịch vụ tổng hợp tiếng nói OpenAI [@openai-tts] và ghép thành tệp dài 579 giây, trong đó có sáu chỗ nói chồng ngắn tổng cộng 2,7 giây. Lời, người nói và mốc thời gian của từng lượt được biết chính xác nhờ cách dựng, nên có thể tính WER, DER và gán nhãn bằng chứng cho câu hỏi. Hạn chế của bộ này là âm thanh sạch, giọng tổng hợp có âm sắc khác người thật và gần như không có nói chồng, nên DER đo được là con số lạc quan. Bộ thứ ba là transcript podcast thật của dự án, dùng cho 25 câu hỏi truy hồi viết tay.

WER và CER được tính sau khi chuẩn hóa văn bản ở cả hai phía: chữ thường, đọc số thành chữ, thống nhất vị trí dấu thanh (hoà và hòa) và bỏ dấu câu. DER tính theo khung 10 ms với ánh xạ tối ưu một-một giữa nhãn người nói của hệ thống và nhãn chuẩn, bỏ qua khoảng 0,25 giây quanh ranh giới chuẩn theo quy ước của chương trình đánh giá NIST RT [@fiscus]. Với truy hồi dùng Hit@$k$ (tỷ lệ câu hỏi tìm được ít nhất một khối chứa bằng chứng trong $k$ kết quả đầu), Recall@$k$ (tỷ lệ khối bằng chứng tìm được, lấy trung bình theo câu hỏi), MRR và nDCG@5. Với hỏi đáp dùng độ chính xác trích dẫn (trích dẫn có trùng thời gian với lượt nói chứa đáp án), tỷ lệ trả lời đúng do giám khảo mô hình ngôn ngữ và do khớp từ khóa chấm, độ trung thực (câu trả lời có căn cứ trong đúng các đoạn được trích, theo tinh thần của khung RAGAS [@ragas] nhưng chấm theo cả câu chứ không theo từng khẳng định), và tỷ lệ từ chối đúng với 10 câu không có đáp án. Khoảng tin cậy 95% của tỷ lệ tính theo Wilson [@wilson]; của WER tính bằng bootstrap theo câu.

### Chất lượng nhận dạng và phân tách người nói của Gladia {#sec:c4-5-4}

Số liệu dưới đây lấy từ đợt benchmark ngày 09/12/2026. Cả hai bộ được xử lý qua đúng bộ chuyển đổi Gladia của sản phẩm (mô hình Solaria-1, bật phân tách người nói). Bảng [[tab:t4-bench-asr]] cho kết quả. Cuộc họp tổng hợp được chạy ba lần độc lập trên cùng tệp.

| Chỉ số | FLEURS (150 câu) | Cuộc họp tổng hợp (3 lần chạy) |
|---|---|---|
| WER | 8,6% (CI 7,3 đến 10,0%) | 13,5% (13,3 đến 13,6%) |
| CER | 4,7% | 11,7% |
| DER, khoảng đệm 0,25 s | không áp dụng | 11,6% (10,2 đến 12,2%) |
| DER không khoảng đệm | không áp dụng | 15,4% |
| Số người nói phát hiện | không áp dụng | 5 trên 5 |

: Chất lượng nhận dạng và phân tách người nói của Gladia {#tab:t4-bench-asr}

WER trên giọng thật là 8,6%, đạt chỉ tiêu không quá 20% (NFR-AIQ-01). Các câu sai nhiều nhất là câu chứa tên riêng nước ngoài ("Raju Khandelwal", "Northern Arizona University") bị phiên âm sai. Trên cuộc họp tổng hợp WER cao hơn chủ yếu vì Gladia bỏ hẳn hoặc nhận sai nặng một số lượt nói (124 từ bị xóa trên 2.039 từ), tập trung ở hai trong năm giọng (WER theo giọng từ 4,2% đến 32,1%), nên giá trị này phụ thuộc giọng tổng hợp và không nên đọc như WER trên cuộc họp thật. DER là 11,6%, trong đó 7,5% là tiếng nói bị bỏ sót, 3,7% là nhầm người và 0,4% là báo nhầm; hệ thống phát hiện đúng cả năm người nói. Mẫu năm người này nằm ngoài phạm vi hai đến bốn người của NFR-AIQ-02. Chỉ tiêu cho tập có nhiễu (không quá 30%) chưa được kiểm vì chưa có dữ liệu nhiễu.

### Chất lượng truy hồi {#sec:c4-5-5}

Chỉ mục được dựng đúng như sản phẩm: chia khối theo lượt nói, embedding `text-embedding-3-small` 384 chiều, chỉ mục HNSW và GIN, truy vấn lai dùng nguyên câu SQL của sản phẩm với RRF $k=60$. Cuộc họp tổng hợp có 69 khối và 47 câu hỏi (ba câu bị loại vì lượt nói chứa đáp án không có trong transcript của Gladia); podcast có 50 khối và 25 câu hỏi. Bảng [[tab:t4-bench-ret]] cho kết quả với câu hỏi nguyên văn.

| Bộ dữ liệu | Hit@1 | Hit@3 | Hit@5 | MRR | nDCG@5 |
|---|---|---|---|---|---|
| Cuộc họp tổng hợp (47 câu) | 0,511 | 0,766 | 0,809 | 0,641 | 0,641 |
| Podcast thật (25 câu) | 0,600 | 0,880 | 0,960 | 0,750 | 0,759 |

: Chất lượng truy hồi lai với câu hỏi nguyên văn {#tab:t4-bench-ret}

Khi tính đủ các khối bằng chứng của mỗi câu hỏi, Recall@5 là 0,752 trên cuộc họp tổng hợp và 0,900 trên podcast. Chỉ bộ podcast đạt ngưỡng 0,80 của NFR-AIQ-03. Thực nghiệm cũng làm lộ một hạn chế của cài đặt hiện tại: luồng toàn văn dùng `websearch_to_tsquery` nối mọi từ bằng toán tử AND nên một câu hỏi đầy đủ gần như không bao giờ khớp, và với câu hỏi nguyên văn kết quả lai trùng hoàn toàn với kết quả chỉ dùng vector. Trong thực tế tác tử không truy vấn bằng nguyên câu hỏi mà tự sinh trung bình 1,68 lượt tìm kiếm, mỗi lượt vài từ khóa. Với các truy vấn này (cuộc họp tổng hợp), tỷ lệ trúng ở lượt tìm đầu tiên với 8 kết quả là 0,851 cho truy hồi lai, 0,809 cho chỉ dùng vector và 0,511 cho chỉ dùng toàn văn; nếu tính mọi lượt tìm của một câu hỏi thì lần lượt là 0,957, 0,894 và 0,745. Truy hồi lai tốt hơn từng luồng riêng với truy vấn ngắn, nhưng với 47 câu hỏi chênh lệch vài điểm phần trăm chưa đủ để kết luận có ý nghĩa thống kê.

### Chất lượng hỏi đáp có trích dẫn {#sec:c4-5-6}

Trợ lý (gói Pro, mô hình ngôn ngữ cấu hình của dịch vụ AI) được hỏi 50 câu có đáp án và 10 câu không có đáp án về cuộc họp tổng hợp. Mỗi câu chạy trên một cuộc họp mới dựng từ transcript của Gladia để các câu hỏi không ảnh hưởng nhau; tóm tắt để trống nên chỉ đo hỏi đáp dựa trên truy hồi. Bảng [[tab:t4-bench-qa]] cho kết quả.

| Chỉ số | Kết quả | Khoảng tin cậy 95% |
|---|---|---|
| Câu trả lời có trích dẫn | 47/50 (94,0%) | 83,8 đến 97,9% |
| Độ chính xác trích dẫn | 44/54 (81,5%) | 69,2 đến 89,6% |
| Có ít nhất một trích dẫn đúng | 43/50 (86,0%) | 73,8 đến 93,0% |
| Trả lời đúng (giám khảo) | 39/50 (78,0%) | 64,8 đến 87,2% |
| Trả lời đúng (khớp từ khóa) | 44/50 (88,0%) | 76,2 đến 94,4% |
| Có căn cứ đầy đủ trong đoạn được trích | 36/47 (76,6%) | 62,8 đến 86,4% |
| Từ chối nhầm câu có đáp án | 3/50 (6,0%) | 2,1 đến 16,2% |
| Từ chối đúng câu không có đáp án | 10/10 | không trích dẫn, không bịa |

: Chất lượng hỏi đáp có trích dẫn của trợ lý {#tab:t4-bench-qa}

Từ chối đúng đạt 10/10 (NFR-AIQ-06), nhưng với 10 câu thì cận dưới của khoảng tin cậy chỉ khoảng 72%. Độ chính xác trích dẫn 81,5% chưa đạt chỉ tiêu 0,90 (NFR-AIQ-05), và độ trung thực đầy đủ 76,6% chưa đạt chỉ tiêu 0,85 (NFR-AIQ-04); tuy vậy không câu trả lời nào bị giám khảo đánh giá là vô căn cứ hoàn toàn, các trường hợp bị trừ điểm chủ yếu là đoạn trích thiếu từ ngữ ngữ cảnh. Nguyên nhân sai chia làm hai nhóm. Nhóm thứ nhất thuộc tầng nhận dạng: 6 trong 50 câu có thông tin bị mất hoặc nhận sai trong transcript của Gladia (hai lượt nói bị bỏ hẳn, một lượt bị nhận thành câu khác khiến trợ lý nêu nhầm người phụ trách). Nhóm thứ hai thuộc tầng truy hồi: ở hai câu thông tin có trong transcript nhưng trợ lý không tìm ra, một câu vì từ "chờ" bị nhận thành "trở" nên luồng toàn văn không khớp, một câu vì đoạn chứa đáp án không nằm trong kết quả của các từ khóa mà tác tử chọn. Khi chỉ tính 44 câu có thông tin trong transcript, có ít nhất một trích dẫn đúng ở 42 câu (95,5%), trả lời đúng theo giám khảo ở 37 câu (84,1%) và theo khớp từ khóa ở 42 câu (95,5%), còn độ chính xác trích dẫn là 43/49 (87,8%). Ở một số câu trợ lý nêu rõ con số bị nhận sai là không chắc chắn thay vì đoán, là hành vi mong muốn. Giám khảo thuộc cùng họ mô hình với trợ lý và chấm nghiêm hơn khớp từ khóa nên cả hai số đều được báo cáo. Thời gian trả lời trung bình là 10,8 giây mỗi câu.

Kết quả có các hạn chế sau: dữ liệu tổng hợp; câu hỏi do sinh viên tự viết với mẫu 25 đến 50 câu nên khoảng tin cậy rộng; mỗi câu chỉ chạy một lần nên chưa đo độ biến thiên giữa các lần chạy của mô hình ngôn ngữ; kháng chèn lệnh và chất lượng tóm tắt không nằm trong lần đo này.

### Đánh giá trợ lý cuộc họp {#sec:c4-5-2}

Trợ lý được đánh giá bằng hai bộ ca chạy trên mô hình ngôn ngữ thật. Bộ thứ nhất gồm 63 ca tác tử dựng từ transcript một tệp podcast hội thoại thực, mỗi ca có yêu cầu và tiêu chí đạt hoặc không đạt về công cụ được gọi, nội dung đề xuất và trích dẫn. Lần chạy đầu cho 32 ca đạt; sau khi sửa câu lệnh hệ thống, cách xử lý đoạn bị che và lỗi mất thẻ đề xuất, kết quả mới nhất của từng ca là 56 ca đạt, 7 ca thuộc nhóm liên quan nhiều cuộc họp chưa được xây dựng nên không chạy. Bộ thứ hai là bộ chạy nhanh 50 ca tập trung vào đổi tên người nói theo vai trò mà không hỏi lại: lần chạy đầu đạt 37 trên 50 ca, sau khi sửa câu lệnh hệ thống, thứ tự đổi tên an toàn khi hoán đổi hai người nói và cơ chế thử lại khi tạo thẻ đề xuất, ba lần chạy cuối đạt 48 hoặc 49 trên 50 ca. Hai kết quả có ba hạn chế. Các ca do sinh viên tự viết nên không thay thế đánh giá độc lập. Chỉ các ca chạy nhanh được chạy lại sau lần sửa cuối, nên các ca còn lại có thể bị ảnh hưởng. Thời gian tới chữ đầu tiên của câu trả lời còn dài do trợ lý gọi công cụ trước khi sinh chữ.

## Triển khai {#sec:c4-6}

Hệ thống được thiết kế để triển khai trên một máy chủ chạy Ubuntu với Docker Engine và Docker Compose v2. Hình [[fig:deployment]] là biểu đồ triển khai. Nhóm bảo mật của máy chủ chỉ mở cổng 22, 80 và 443. Trên máy chủ, chín container chạy thường trực trong một mạng Docker: Nginx, giao diện Next.js, dịch vụ nghiệp vụ, Celery worker, Celery beat, dịch vụ AI, PostgreSQL, Redis và MinIO; ngoài ra container `migrate` chạy `alembic upgrade head` một lần sau khi PostgreSQL sẵn sàng, và container `certbot` dùng để cấp, gia hạn chứng chỉ. Chỉ Nginx công bố cổng ra ngoài; PostgreSQL, Redis, MinIO và dịch vụ AI không công bố cổng. Dữ liệu PostgreSQL, Redis và MinIO nằm trên các ổ dữ liệu có tên (named volume) nên tồn tại qua các lần khởi động lại. Chứng chỉ HTTPS được cấp bằng Certbot qua webroot, là điều kiện để trình duyệt cho phép ghi âm trên tên miền thật.

![Biểu đồ triển khai](Hinhve/so-do/deployment.png){#fig:deployment width=0.95}

Với máy phát triển, kịch bản `scripts/run-local.sh` chỉ chạy PostgreSQL và MinIO bằng Docker, còn các dịch vụ Python và giao diện chạy trực tiếp trên máy để tiện gỡ lỗi. Bảng [[tab:t4-13]] là cấu hình khuyến nghị cho môi trường thử nghiệm. Đây là khuyến nghị vận hành, không phải kết quả đo tải.

| Thành phần | Cấu hình |
|---|---|
| Máy chủ | 4 vCPU, 8 GB RAM, thêm 4 GB bộ nhớ hoán đổi |
| Lưu trữ | 40–80 GB |
| Hệ điều hành | Ubuntu 22.04 hoặc 24.04, Docker Engine, Docker Compose v2 |
| Cổng mở | 22 (SSH), 80, 443 |
| Dịch vụ ngoài | Gladia API, Gemini API hoặc OpenAI API (mô hình ngôn ngữ và vector nhúng), SePay |
| Kiểm tra sức khỏe | `/health` của hai dịch vụ FastAPI, `pg_isready`, `redis-cli ping`, `/healthz` của Nginx |

: Cấu hình triển khai khuyến nghị {#tab:t4-13}


Tại thời điểm viết đồ án, cấu hình Compose đã được kiểm tra bằng `docker compose config` và toàn bộ hệ thống đã chạy đầu cuối trên máy phát triển với Gladia và các mô hình ngôn ngữ thật; hệ thống chưa được triển khai và đo tải trên máy chủ công khai.

Chương này đã trình bày kiến trúc ba khối với nguyên tắc dịch vụ nghiệp vụ sở hữu dữ liệu và phân quyền, thiết kế gói theo tầng, thiết kế chi tiết các lớp chủ đạo, các biểu đồ tuần tự, thiết kế cơ sở dữ liệu 33 bảng, kết quả xây dựng, 1.067 ca kiểm thử tự động đạt, các thực nghiệm mô hình và mô hình triển khai. Một số thiết kế được nhắc tới ngắn gọn ở đây, như cơ chế đề xuất của trợ lý, mô hình phiên bản transcript, quy trình outbox, điểm phân quyền tập trung và giao thức ghi âm trực tiếp, sẽ được phân tích chi tiết như những đóng góp của đồ án trong Chương [[chapter:SolutionAndContribution]].
