# PHÂN TÍCH THIẾT KẾ, TRIỂN KHAI VÀ ĐÁNH GIÁ HỆ THỐNG

Chương này trình bày hệ thống từ ngoài vào trong: kiến trúc chung, thiết kế chi tiết của các phần quan trọng, ứng dụng đã xây dựng, sau đó là kiểm thử và triển khai. Danh sách tool của trợ lý và một số màn hình khác nằm ở Phụ lục [[chapter:PhuLucA]].

## Thiết kế kiến trúc {#sec:c4-1}

### Lựa chọn kiến trúc phần mềm {#sec:c4-1-1}

Hệ thống gồm ba phần chạy độc lập là frontend, backend và AI service. Backend giữ toàn bộ dữ liệu và là nơi duy nhất quyết định quyền truy cập. Phần lớn công việc của AI service là gọi API của các dịch vụ bên ngoài như Gladia và OpenAI. Phần này được tách khỏi backend vì phần nghiệp vụ cập nhật thường xuyên; khi tách ra, mỗi bên có thể sửa và triển khai lại mà không ảnh hưởng tới bên kia. Khi agent cần đọc dữ liệu hoặc tạo đề xuất, nó gọi về backend và được kiểm tra quyền như chính người dùng đang hỏi.

Hệ thống không chia nhỏ tiếp thành các microservice có database riêng. Transcript, lịch sử sửa và thông điệp gửi đi phải được lưu trong cùng một transaction, nếu tách database thì việc này phức tạp hơn nhiều mà quy mô của đồ án chưa cần tới. Bên trong mỗi service, mã nguồn được chia theo kiến trúc phân lớp [@fowler].

Hình [[fig:component-kien-truc]] thể hiện các thành phần và cách chúng kết nối. Mọi request đi qua Nginx, trong đó các đường dẫn nội bộ `/internal/*` bị chặn từ bên ngoài. Những việc mất nhiều thời gian như phiên âm, tóm tắt, lập index và gửi email do Celery worker chạy nền.

![Biểu đồ thành phần kiến trúc tổng thể](Hinhve/so-do/component-kien-truc.png){#fig:component-kien-truc width=1.00}

### Thiết kế tổng quan {#sec:c4-1-2}

Hình [[fig:package-backend]] thể hiện các package chính của backend. Package `api` nhận request, `workers` chạy tác vụ nền, `services` chứa nghiệp vụ và được chia theo chức năng như phòng họp, transcript, trợ lý, gói cước. Các quy tắc tính toán thuần nằm trong `domain`. Package này không phụ thuộc FastAPI hay SQLAlchemy nên kiểm thử được mà không cần database.

![Biểu đồ phụ thuộc gói của backend](Hinhve/so-do/package-backend.png){#fig:package-backend width=0.46}

AI service (Hình [[fig:package-ai-service]]) nhỏ hơn. Package `pipelines` gọi Gladia để phiên âm, `live_asr` tạo bản nháp trong lúc họp, `rag` sinh câu trả lời và tóm tắt, còn `agent` chứa vòng lặp của trợ lý cùng các tool. Chỉ `backend_client` được gọi về backend.

![Biểu đồ phụ thuộc gói của AI service](Hinhve/so-do/package-ai-service.png){#fig:package-ai-service width=0.44}

### Thiết kế chi tiết gói {#sec:c4-1-3}

Phần này đi vào ba nhóm class quan trọng nhất là trợ lý, phòng họp và biên tập transcript.

Hình [[fig:class-tro-ly]] là nhóm trợ lý. `AssistantService` chạy một lượt hội thoại. `AgentActionService` tạo, duyệt và từ chối đề xuất. Khi đề xuất liên quan tới transcript, class này gọi `TranscriptEditor` giống như khi người dùng tự sửa. Ở phía AI service, `AgentTurnRunner` chạy agent và mọi tool đều đi qua interface `BackendToolClient`.

![Thiết kế nhóm gói trợ lý AI](Hinhve/so-do/class-tro-ly.png){#fig:class-tro-ly width=1.00}

Hình [[fig:class-phong-hop]] là nhóm phòng họp. `MeetingLifecycleService` tạo, bắt đầu và kết thúc cuộc họp. `ParticipantService` quản lý lời mời, phòng chờ và sự đồng ý ghi âm. `TurnService` bảo đảm mỗi lúc chỉ có một lượt ghi, còn `LiveSessionService` lưu và ghép âm thanh. Mỗi khi có thay đổi, `RoomEvents` báo cho cả phòng qua SSE.

![Thiết kế nhóm gói phòng họp và ghi âm theo lượt](Hinhve/so-do/class-phong-hop.png){#fig:class-phong-hop width=0.80}

Hình [[fig:class-bien-tap]] là nhóm biên tập transcript. Dù người dùng hay trợ lý sửa, thay đổi đều đi qua `TranscriptEditor` với ba method `preview`, `apply` và `revert`. Sau mỗi lần sửa, event `TranscriptEdited` được phát ra để đánh dấu tóm tắt và index đã cũ.

![Thiết kế nhóm gói biên tập transcript](Hinhve/so-do/class-bien-tap.png){#fig:class-bien-tap width=0.85}

## Thiết kế chi tiết {#sec:c4-2}

### Thiết kế giao diện {#sec:c4-2-1}

Các trang sau khi đăng nhập dùng chung một bố cục. Bên trái là thanh điều hướng gồm "Trang chủ", "Cuộc họp", "Dự án", "Việc của tôi" và "Trợ lý". Phía trên là ô tìm kiếm, số phút ghi âm đã dùng và tài khoản. Trên điện thoại, thanh điều hướng chuyển xuống cạnh dưới màn hình.

Trang chủ (Hình [[fig:wf-trang-chu]]) đặt cuộc họp đang diễn ra lên đầu để người dùng vào phòng ngay, sau đó là cuộc họp sắp tới, việc đến hạn và các cuộc họp gần đây.

![Wireframe trang chủ](Hinhve/so-do/wf-trang-chu.png){#fig:wf-trang-chu width=0.78}

Phòng họp (Hình [[fig:wf-phong-hop]]) có thanh ghi âm ở trên cùng, cho biết ai đang ghi và ai đang xin lượt. Bên dưới, cột trái là bản nháp, cột phải là các tab để hỏi trợ lý, trò chuyện, ghi chú, xem chương trình họp và danh sách thành viên.

![Wireframe phòng họp](Hinhve/so-do/wf-phong-hop.png){#fig:wf-phong-hop width=0.78}

Trang chi tiết cuộc họp (Hình [[fig:wf-chi-tiet]]) đặt transcript bên trái, bốn tab "Tóm tắt", "Trợ lý", "Tài liệu" và "Chi tiết" bên phải, thanh phát âm thanh ở dưới cùng. Trên các trang, màu trạng thái luôn đi kèm chữ để người khó phân biệt màu vẫn đọc được [@wcag].

![Wireframe trang chi tiết cuộc họp](Hinhve/so-do/wf-chi-tiet.png){#fig:wf-chi-tiet width=0.78}

### Thiết kế lớp {#sec:c4-2-2}

Ngoài các class đã nêu, `MeetingAccessPolicy` là nơi duy nhất kiểm tra quyền trên cuộc họp. Mọi API đọc, sửa hay tìm kiếm đều gọi tới class này.

Phiên đăng nhập dùng access token ngắn hạn, còn refresh token nằm trong cookie `HttpOnly`. Nginx gắn thêm header CSP và HSTS để hạn chế script lạ và bắt buộc dùng HTTPS. Khi mở lượt ghi, `TurnService` kiểm tra người ghi đã đồng ý ghi âm hay chưa. Nếu chưa, server từ chối và không nhận âm thanh.

Hình [[fig:state-cuoc-hop]] là các trạng thái của một cuộc họp. Trạng thái này được tính ra từ tiến độ xử lý và các mốc thời gian thay vì lưu thành một cột riêng, nhờ vậy trạng thái hiển thị luôn khớp với dữ liệu thật. Tóm tắt và lập index chạy song song, một bên lỗi thì người dùng vẫn đọc được transcript.

![Biểu đồ trạng thái của cuộc họp](Hinhve/so-do/state-cuoc-hop.png){#fig:state-cuoc-hop width=0.58}

Hình [[fig:seq-chuyen-luot]] mô tả lúc A chuyển lượt ghi cho B. Lượt cũ đóng và lượt mới mở trong cùng một transaction, nên không có lúc nào hai người cùng ghi. Trình duyệt của B nhận event `turn.changed`, mở WebSocket và ghi tiếp từ đúng frame mà server chỉ định.

![Biểu đồ tuần tự chuyển lượt ghi âm trong phòng họp](Hinhve/so-do/seq-chuyen-luot.png){#fig:seq-chuyen-luot width=1.00}

Hình [[fig:seq-xu-ly-nen]] mô tả việc xử lý một tệp tải lên. API trả kết quả ngay sau khi lưu tệp, phần còn lại do worker làm. Gladia cần vài phút để phiên âm, trong thời gian đó job tự hẹn giờ quay lại kiểm tra chứ không chiếm worker.

![Biểu đồ tuần tự tiếp nhận và xử lý nền một bản ghi](Hinhve/so-do/seq-xu-ly-nen.png){#fig:seq-xu-ly-nen width=0.92}

### Thiết kế agent của trợ lý {#sec:c4-2-3}

Mỗi nơi hỏi trợ lý có một bộ tool và system prompt riêng (Bảng [[tab:cong-cu]]). Khi chưa kết thúc cuộc họp, agent không được gọi tool sửa transcript vì bản transcript lúc đó là bản nháp, không phải bản chính thức. Agent ở trang chủ thì gọi được ít tool hơn agent ở trang chi tiết cuộc họp.

Hình [[fig:seq-hoi-dap]] mô tả một lượt hỏi đáp. Khi người dùng gửi câu hỏi, backend kiểm tra người này có quyền xem cuộc họp không và còn lượt hỏi không. Nếu không đạt, backend báo lỗi và dừng lại. Nếu đạt, backend lưu câu hỏi rồi chuyển cho agent, kèm một token ngắn hạn để agent đọc dữ liệu bằng quyền của người hỏi. Agent viết tới đâu, câu trả lời hiện trên màn hình tới đó nhờ SSE. Khi agent trả lời xong, backend lưu câu trả lời cùng các trích dẫn.

![Biểu đồ tuần tự một lượt hội thoại với trợ lý](Hinhve/so-do/seq-hoi-dap.png){#fig:seq-hoi-dap width=1.00}

Để trả lời một câu hỏi, agent gọi tool, đọc kết quả rồi lặp lại cho tới khi đủ thông tin, như Hình [[fig:seq-vong-lap]]. Mỗi lần agent gọi tool, backend đều kiểm tra lại quyền của người hỏi.

![Biểu đồ tuần tự vòng lặp gọi tool của agent](Hinhve/so-do/seq-vong-lap.png){#fig:seq-vong-lap width=1.00}

Câu trả lời của agent phải chỉ ra được nguồn. Vì vậy, mỗi kết quả tìm được đều có một mã, ví dụ `[S1]` là một đoạn transcript, `[M1]` là một cuộc họp và `[T1]` là một đầu việc. LLM lấy ý từ kết quả nào thì ghi mã của kết quả đó ngay sau ý. `AgentTurnRunner` đổi mã thành trích dẫn để người dùng bấm vào xem lại đúng chỗ. Mã nào không khớp với kết quả đã tìm được thì bị xóa, nên câu trả lời không dẫn tới nguồn không có thật.

Khi người dùng nhờ sửa dữ liệu, công việc tách thành hai bước. Ở bước đầu (Hình [[fig:seq-tao-de-xuat]]), agent gửi danh sách thao tác, backend tạo bản đề xuất chỉnh sửa gồm nội dung trước và sau rồi lưu ở trạng thái chờ duyệt. Lúc này dữ liệu chưa thay đổi.

![Biểu đồ tuần tự trợ lý tạo đề xuất](Hinhve/so-do/seq-tao-de-xuat.png){#fig:seq-tao-de-xuat width=1.00}

Ở bước hai (Hình [[fig:seq-de-xuat]]), người dùng xem bản đề xuất chỉnh sửa từ trợ lý AI rồi duyệt hoặc từ chối. Khi người dùng duyệt, backend kiểm tra đề xuất còn hạn và transcript chưa bị ai sửa thêm rồi mới áp dụng.

![Biểu đồ tuần tự người dùng duyệt hoặc từ chối đề xuất](Hinhve/so-do/seq-de-xuat.png){#fig:seq-de-xuat width=0.70}

Hình [[fig:state-de-xuat]] là các trạng thái của một đề xuất. Đề xuất đã duyệt, bị từ chối hoặc hết hạn thì không đổi trạng thái nữa. Nếu duyệt nhầm, người dùng bấm "Hoàn tác" để lấy lại bản cũ.

![Biểu đồ trạng thái của đề xuất](Hinhve/so-do/state-de-xuat.png){#fig:state-de-xuat width=0.76}

### Thiết kế cơ sở dữ liệu {#sec:c4-2-4}

Database được thiết kế theo mô hình thực thể liên kết [@chen] và cài đặt trên PostgreSQL 16, gồm 50 bảng chia thành tám nhóm như Bảng [[tab:nhom-bang]].

| Nhóm | Bảng |
|---|---|
| Tài khoản | `users`, `auth_sessions`, `refresh_tokens`, `login_history`, `oauth_accounts` |
| Dự án | `projects`, `project_members`, `project_invitations`, `project_activities`, `project_meetings` |
| Cuộc họp và nội dung | `meetings`, `meeting_participants`, `audio_files`, `transcript_segments`, `transcript_chunks`, `meeting_summaries`, `action_items`, `meeting_digests`, `tags`, `meeting_tags`, `meeting_share_links` |
| Phòng họp và ghi âm | `live_sessions`, `draft_segments`, `recording_turns`, `turn_requests`, `meeting_room_events`, `meeting_messages`, `meeting_notes`, `agenda_items`, `transcript_highlights` |
| Lịch sử và xử lý nền | `transcript_change_sets`, `transcript_segment_changes`, `processing_jobs`, `outbox_events` |
| Trợ lý | `agent_conversations`, `agent_messages`, `agent_actions`, `meeting_artifacts`, `agent_recipes`, `meeting_briefs`, `agent_room_cards`, `agent_card_dismissals` |
| Tích hợp | `external_task_links`, `integration_accounts`, `email_deliveries` |
| Gói cước | `plan_configs`, `subscriptions`, `meeting_quota_usage_events`, `payment_orders`, `sepay_webhook_events` |

: Các nhóm bảng trong cơ sở dữ liệu {#tab:nhom-bang}

Hình [[fig:erd-cuoc-hop]] là nhóm tài khoản, dự án và phòng họp. Cột `follows_meeting_id` nối một cuộc họp với buổi trước để trợ lý biết lần trước đã chốt gì. Bảng `recording_turns` có unique index theo điều kiện, nhờ đó mỗi cuộc họp chỉ có tối đa một lượt ghi đang mở.

![Biểu đồ thực thể liên kết nhóm tài khoản, dự án và phòng họp](Hinhve/so-do/erd-cuoc-hop.png){#fig:erd-cuoc-hop width=1.00}

Hình [[fig:erd-noi-dung]] là nhóm nội dung. Cột `transcript_revision` tăng lên sau mỗi lần sửa, dùng để phát hiện hai người cùng sửa. Bảng `transcript_segment_changes` lưu nội dung trước và sau của từng đoạn để hoàn tác. Bảng `transcript_chunks` lưu vector và dữ liệu cho full-text search.

![Biểu đồ thực thể liên kết nhóm nội dung, xử lý nền và lịch sử](Hinhve/so-do/erd-noi-dung.png){#fig:erd-noi-dung width=0.92}

Hình [[fig:erd-tro-ly]] là nhóm trợ lý, đầu việc và gói cước. Mỗi đề xuất là một dòng trong `agent_actions`, gồm danh sách thao tác, bản đề xuất chỉnh sửa và phiên bản transcript mà đề xuất dựa vào.

![Biểu đồ thực thể liên kết nhóm trợ lý, đầu việc và gói cước](Hinhve/so-do/erd-tro-ly.png){#fig:erd-tro-ly width=0.71}

## Xây dựng ứng dụng {#sec:c4-3}

### Thư viện và công cụ sử dụng {#sec:c4-3-1}

Các thư viện và công cụ chính được liệt kê ở Bảng [[tab:thu-vien]].

| Mục đích | Công cụ | Phiên bản | Địa chỉ URL |
|---|---|---|---|
| Ngôn ngữ backend | Python | 3.12 | <https://www.python.org> |
| API framework | FastAPI, Pydantic | 0.163.1, 2.14.3 | <https://fastapi.tiangolo.com> |
| ORM, migration | SQLAlchemy, Alembic | 2.1.8, 1.20.1 | <https://www.sqlalchemy.org> |
| Task queue | Celery, redis-py | 5.7.0, 8.1.0 | <https://docs.celeryq.dev> |
| Xác thực | PyJWT, bcrypt | 2.15.1, 5.0.0 | <https://pyjwt.readthedocs.io> |
| Sinh tệp Word | python-docx | 1.2.0 | <https://python-docx.readthedocs.io> |
| Agent | LangGraph, checkpoint-postgres | 1.2.22, 3.2.1 | <https://github.com/langchain-ai/langgraph> |
| LLM | langchain-openai, langchain-google-genai | 1.8.0, 4.5.2 | <https://python.langchain.com> |
| Nhận dạng tiếng nói cho bản nháp | sherpa-onnx | 2.0.3 | <https://github.com/k2-fsa/sherpa-onnx> |
| Frontend | Next.js, React, TypeScript | 16.4.6, 19.3.1, 5.9.3 | <https://nextjs.org> |
| Server state, CSS | TanStack Query, Tailwind CSS | 5.107.1, 3.4.10 | <https://tanstack.com/query> |
| Database | PostgreSQL, pgvector | 16 | <https://github.com/pgvector/pgvector> |
| Message broker, object storage | Redis, MinIO | 7, bản container | <https://redis.io> |
| Đóng gói, reverse proxy | Docker Compose, Nginx | v2, bản alpine | <https://docs.docker.com/compose> |
| Kiểm thử, static analysis | pytest, ruff, mypy, ESLint | 9.2.0, 0.17.5, 2.4.1, 9.39.5 | <https://docs.pytest.org> |

: Danh sách thư viện và công cụ sử dụng {#tab:thu-vien}

### Kết quả đạt được {#sec:c4-3-2}

Sản phẩm là một ứng dụng web gồm ba phần, đóng gói bằng Docker. Backend có 194 REST endpoint công khai, 18 endpoint nội bộ cho agent và một WebSocket endpoint. Frontend có 26 trang. Bảng [[tab:ma-nguon]] thống kê mã nguồn.

| Thành phần | Số tệp | Số dòng |
|---|---|---|
| Backend (`backend-api/app`) | 247 | 32.062 |
| Database migration (`backend-api/alembic`) | 28 | 2.385 |
| Test của backend | 71 | 12.587 |
| AI service (`ai-service/app`) | 56 | 6.555 |
| Test của AI service | 30 | 4.262 |
| Frontend (`frontend/src`) | 247 | 22.713 |
| Test của frontend | 32 | 1.421 |
| **Tổng** | **711** | **81.985** |

: Thống kê mã nguồn {#tab:ma-nguon}

### Minh họa các chức năng chính {#sec:c4-3-3}

Các màn hình dưới đây đi theo thứ tự sử dụng của một người dùng mới. Dữ liệu trong ảnh là cuộc họp của một nhóm hư cấu.

Người chưa có tài khoản bắt đầu từ landing page (Hình [[fig:tl-landing]]), nơi giới thiệu sản phẩm, quy trình sử dụng và bảng giá.

![Landing page](Hinhve/man-hinh/tl-landing.png){#fig:tl-landing width=0.7}

Từ đây, người dùng đăng nhập bằng tài khoản Google hoặc bằng email và mật khẩu (Hình [[fig:tl-dang-nhap]]).

![Màn hình đăng nhập](Hinhve/man-hinh/tl-dang-nhap.png){#fig:tl-dang-nhap width=0.7}

Khi vào phòng họp (Hình [[fig:tl-phong-hop]]), phía trên cho biết ai đang ghi và ai đang xin lượt. Bên trái là bản nháp chạy theo lời nói, bên phải là trò chuyện, ghi chú và chương trình họp.

![Phòng họp với lượt ghi và bản nháp](Hinhve/man-hinh/tl-phong-hop.png){#fig:tl-phong-hop width=0.8}

Người vào muộn có thể mở tab "Trợ lý" để hỏi nhóm vừa bàn gì (Hình [[fig:tl-tro-ly-phong]]). Bấm vào mốc thời gian cạnh câu trả lời sẽ về đúng đoạn được dẫn.

![Trợ lý AI trong phòng họp](Hinhve/man-hinh/tl-tro-ly-phong.png){#fig:tl-tro-ly-phong width=0.8}

Sau cuộc họp, trang chi tiết (Hình [[fig:tl-tom-tat]]) đặt transcript cạnh phần tóm tắt, quyết định và đầu việc để tiện đối chiếu.

![Trang chi tiết cuộc họp](Hinhve/man-hinh/tl-tom-tat.png){#fig:tl-tom-tat width=0.8}

Hình [[fig:tl-de-xuat]] là lúc người dùng nhờ trợ lý thay cụm "bộ nhớ đệm" bằng "cache". Trợ lý đưa ra bản đề xuất chỉnh sửa, người dùng bấm duyệt thì transcript mới đổi.

![Thẻ đề xuất chỉnh sửa của trợ lý](Hinhve/man-hinh/tl-de-xuat.png){#fig:tl-de-xuat width=0.8}

Ở trang trợ lý chung (Hình [[fig:tl-tro-ly-thu-vien]]), người dùng hỏi trên nhiều cuộc họp cùng lúc, ví dụ so sánh nội dung hai buổi.

![Trợ lý hỏi đáp trên nhiều cuộc họp](Hinhve/man-hinh/tl-tro-ly-thu-vien.png){#fig:tl-tro-ly-thu-vien width=0.8}

Khi mua gói (Hình [[fig:tl-thanh-toan]]), người dùng quét mã VietQR đã điền sẵn số tiền và nội dung chuyển khoản. SePay báo giao dịch về backend, gói được kích hoạt và màn hình tự cập nhật.

![Màn hình thanh toán bằng VietQR](Hinhve/man-hinh/tl-thanh-toan.png){#fig:tl-thanh-toan width=0.8}

## Kiểm thử {#sec:c4-4}

<!-- Số liệu test và thực nghiệm đã tách ra docs/do-an-nguon/thuc-nghiem-luu.md. Sau lần test cuối, thêm lại vào mục này. -->

Mục này kiểm tra hệ thống có hoạt động đúng hay không, chưa đánh giá chất lượng câu trả lời của agent. Vì vậy, trong các test cần gọi LLM, LLM được thay bằng một mô hình giả luôn trả về câu trả lời định sẵn. Nhờ đó, kết quả test giống nhau ở mọi lần chạy và chỉ phụ thuộc vào phần do hệ thống xử lý như phân quyền, lưu dữ liệu và duyệt đề xuất.

Hệ thống được kiểm thử ở bốn mức. Unit test kiểm tra từng hàm, integration test kiểm tra API cùng database, security test thử từng vai trò trên từng API, còn end-to-end test chạy cả luồng trên trình duyệt. Các test case được thiết kế bằng phân hoạch tương đương, phân tích giá trị biên [@myers] và chuyển trạng thái.

Việc kiểm thử ưu tiên những chỗ dễ làm hỏng dữ liệu. Với phòng họp (Bảng [[tab:tc-phong]]), đó là hai người cùng ghi, người lạ vào phòng và mất kết nối giữa chừng.

| Mã | Đầu vào và điều kiện | Kết quả mong đợi |
|---|---|---|
| PH-01 | Mở lượt khi đã có lượt đang mở | Từ chối, vẫn chỉ một lượt mở |
| PH-02 | Mở, chuyển rồi dừng lượt | Luôn có tối đa một lượt mở |
| PH-03 | Người ngoài nhập đúng mã | Chờ ở phòng chờ tới khi được duyệt |
| PH-04 | Người bị từ chối nhập lại mã | Không vào được, không thấy cuộc họp |
| PH-05 | Nhập sai mã lần thứ 11 trong một phút (giá trị biên) | Bị giới hạn tần suất |
| PH-06 | Người xem ghi âm, trò chuyện, sửa ghi chú | Bị từ chối |
| PH-07 | Frame trùng, frame bị thiếu | Bỏ frame trùng, yêu cầu gửi lại khi thiếu |
| PH-08 | Mất kết nối rồi nối lại | Giữ âm thanh, tiếp tục từ frame đã lưu |

: Ca kiểm thử phòng họp và ghi âm theo lượt {#tab:tc-phong}

Với phần xử lý bản ghi và transcript (Bảng [[tab:tc-transcript]]), các test case tập trung vào việc không mất job, không ghi đè và hoàn tác đúng.

| Mã | Đầu vào và điều kiện | Kết quả mong đợi |
|---|---|---|
| TR-01 | Tệp vượt giới hạn kích thước | 413, xóa phần đã ghi |
| TR-02 | Hạn mức còn lại bằng 0 | 402 trước khi lưu tệp |
| TR-03 | Tải lên thành công | Job và outbox event ghi trong cùng transaction |
| TR-04 | Redis ngừng rồi hoạt động lại | Event chờ và được gửi sau đó |
| TR-05 | Mỗi loại thao tác, áp dụng rồi hoàn tác | Trở về đúng trạng thái trước |
| TR-06 | Phiên bản gửi lên đã cũ | 409, không thay đổi gì |
| TR-07 | Hoàn tác khi có lần sửa muộn hơn cùng đoạn | Từ chối |

: Ca kiểm thử xử lý bản ghi và biên tập transcript {#tab:tc-transcript}

Với trợ lý AI (Bảng [[tab:tc-tro-ly]]), các test case kiểm tra rằng agent không thể vượt quyền hoặc tự sửa dữ liệu, kể cả khi bị prompt injection.

| Mã | Đầu vào và điều kiện | Kết quả mong đợi |
|---|---|---|
| AG-01 | Duyệt đề xuất hợp lệ | Áp dụng, lịch sử ghi tác nhân là trợ lý |
| AG-02 | Chỉ duyệt một phần thao tác | Chỉ áp dụng phần được chọn |
| AG-03 | Duyệt sau 30 phút (giá trị biên) | Từ chối do hết hạn |
| AG-04 | Agent bị chiếm quyền cố sửa trực tiếp | Chỉ tạo được đề xuất, dữ liệu không đổi |
| AG-05 | Token của cuộc họp A gọi tool trên cuộc họp B | Từ chối |
| AG-06 | Model lặp gọi tool không dừng | Dừng ở giới hạn, phát event lỗi |
| AG-07 | Model ghi mã nguồn không có thật | Mã bị xóa, không thành trích dẫn |
| AG-08 | Thử lại lượt sau khi tool đã ghi | Không lặp thao tác ghi |
| AG-09 | Chia sẻ câu trả lời khi có thành viên không xem được nguồn | Nội dung bị che |
| AG-10 | Token của agent trong tin nhắn gửi model | Không xuất hiện |

: Ca kiểm thử phân quyền và an toàn dữ liệu của trợ lý AI {#tab:tc-tro-ly}

## Triển khai {#sec:c4-6}

Hệ thống được triển khai bằng Docker Compose trên một server Ubuntu của AWS EC2, có domain trỏ về địa chỉ IP cố định. Như trên Hình [[fig:deployment]], chín container chạy trong một mạng nội bộ và chỉ Nginx mở cổng ra ngoài. Ngoài ra còn hai container phụ là `migrate` dùng để cập nhật cấu trúc database và `certbot` dùng để cấp chứng chỉ HTTPS.

![Biểu đồ triển khai](Hinhve/so-do/deployment.png){#fig:deployment width=0.68}

Server có 4 vCPU, 8 GB RAM và 40 đến 80 GB ổ đĩa, không cần GPU. Trước mỗi lần cập nhật phiên bản, database được sao lưu bằng `pg_dump`, còn tệp âm thanh trong MinIO được sao lưu bằng snapshot ổ đĩa. Cổng SSH chỉ mở cho địa chỉ IP của người quản trị.
