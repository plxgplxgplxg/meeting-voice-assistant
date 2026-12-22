# PHÂN TÍCH THIẾT KẾ, TRIỂN KHAI VÀ ĐÁNH GIÁ HỆ THỐNG

Chương [[chapter:Methodology]] đã chọn các công nghệ và mẫu thiết kế. Chương này trình bày cách chúng được tổ chức thành một hệ thống hoàn chỉnh, từ kiến trúc (mục [[sec:c4-1]]) và thiết kế chi tiết (mục [[sec:c4-2]]) đến kết quả xây dựng (mục [[sec:c4-3]]), kiểm thử (mục [[sec:c4-4]]), đánh giá trên mô hình thật (mục [[sec:c4-5]]) và triển khai (mục [[sec:c4-6]]). Các bảng chi tiết và màn hình bổ sung nằm ở Phụ lục [[chapter:PhuLucA]].

## Thiết kế kiến trúc {#sec:c4-1}

### Lựa chọn kiến trúc phần mềm {#sec:c4-1-1}

Hệ thống gồm ba khối triển khai độc lập: giao diện, dịch vụ nghiệp vụ và dịch vụ AI. Mỗi dịch vụ Python được chia thành tầng giao tiếp, tầng dịch vụ, tầng miền và tầng dữ liệu [@fowler]. Đồ án không dùng một khối duy nhất vì thư viện tác tử và nhận dạng tiếng nói có nhu cầu tài nguyên và nhịp cập nhật khác phần nghiệp vụ. Đồ án cũng không chia thành nhiều vi dịch vụ có cơ sở dữ liệu riêng, vì transcript, lịch sử và sự kiện gửi đi phải được ghi trong cùng một giao dịch.

Dịch vụ nghiệp vụ giữ toàn bộ dữ liệu và quyết định phân quyền. Khi tác tử cần đọc hoặc đề xuất thay đổi, nó gọi ngược API nội bộ và chịu cùng kiểm tra quyền như người dùng. Nhờ vậy, việc thay nhà cung cấp AI không ảnh hưởng tới nghiệp vụ.

Trên Hình [[fig:component-kien-truc]], Nginx là điểm vào duy nhất và chặn mọi đường dẫn `/internal/*`. Các việc tốn thời gian như phiên âm, tóm tắt, lập chỉ mục và gửi thư do Celery thực hiện ở nền. Tiến trình nền dùng chung tầng dịch vụ với API, còn các dịch vụ ngoài được khai báo qua giao diện nên có thể thay bằng bản giả khi kiểm thử.

![Biểu đồ thành phần kiến trúc tổng thể](Hinhve/so-do/component-kien-truc.png){#fig:component-kien-truc width=1.00}

### Thiết kế tổng quan {#sec:c4-1-2}

Hình [[fig:package-backend]] cho thấy phụ thuộc giữa các gói của dịch vụ nghiệp vụ; các phụ thuộc bắc cầu được lược bớt. Gói `api` chứa các điểm cuối, `workers` chạy tác vụ nền, còn `services` chứa logic nghiệp vụ, chia theo năng lực như trợ lý, phòng họp, xử lý bản ghi, tìm kiếm và gói cước. Tầng `domain` không phụ thuộc FastAPI hay SQLAlchemy. Mã nguồn vẫn còn vài phụ thuộc ngược không vẽ trên hình: `schemas` dùng lại một số hàm của `services`, và bộ gửi outbox nạp cấu hình từ `workers` lúc chạy.

![Biểu đồ phụ thuộc gói của dịch vụ nghiệp vụ](Hinhve/so-do/package-backend.png){#fig:package-backend width=0.52}

Trong dịch vụ AI (Hình [[fig:package-ai-service]]), `rag` lo sinh câu trả lời, tóm tắt và vector nhúng, `pipelines` gọi Gladia, `live_asr` nhận dạng cục bộ. Gói `agent` chứa đồ thị tác tử và các hồ sơ công cụ; trong đó `backend_client` là nơi duy nhất gọi về dịch vụ nghiệp vụ.

![Biểu đồ phụ thuộc gói của dịch vụ AI](Hinhve/so-do/package-ai-service.png){#fig:package-ai-service width=0.65}

### Thiết kế chi tiết gói {#sec:c4-1-3}

Ba nhóm gói dưới đây giải quyết các vấn đề trọng tâm. Biểu đồ chỉ vẽ lớp và phương thức chính; tên viết theo lowerCamelCase của UML, ví dụ `passTurn` ứng với `pass_turn` trong mã Python.

Nhóm trợ lý (Hình [[fig:class-tro-ly]]) trải trên hai dịch vụ. `AssistantService` chuẩn bị và chạy một lượt hội thoại, `AgentActionService` quản lý vòng đời đề xuất và dùng lại `TranscriptEditor` khi áp dụng thao tác lên transcript. Ở dịch vụ AI, `AgentTurnRunner` chạy đồ thị tác tử; mọi công cụ đều gọi qua giao diện `BackendToolClient`, và chỉ lớp thực thi của giao diện này giữ token ủy quyền.

![Thiết kế nhóm gói trợ lý AI](Hinhve/so-do/class-tro-ly.png){#fig:class-tro-ly width=1.00}

Trong nhóm phòng họp (Hình [[fig:class-phong-hop]]), `MeetingLifecycleService` điều khiển việc tạo, bắt đầu và kết thúc cuộc họp, `ParticipantService` quản lý lời mời và phòng chờ, `TurnService` bảo đảm chỉ có một lượt ghi đang mở, còn `LiveSessionService` lưu và ghép âm thanh. Mọi thay đổi được ghi qua `RoomEvents` rồi phát tới từng thành viên bằng SSE.

![Thiết kế nhóm gói phòng họp và ghi âm theo lượt](Hinhve/so-do/class-phong-hop.png){#fig:class-phong-hop width=1.00}

Mọi thay đổi transcript, dù từ giao diện hay từ đề xuất, đều đi qua `TranscriptEditor` (Hình [[fig:class-bien-tap]]). Lớp này kiểm tra quyền, nhờ `TranscriptPlanner` tính thay đổi rồi phát sự kiện `TranscriptEdited`. Bộ xử lý sự kiện đánh dấu tóm tắt và chỉ mục là cũ, nên tầng biên tập không cần biết tới hai thành phần đó.

![Thiết kế nhóm gói biên tập transcript](Hinhve/so-do/class-bien-tap.png){#fig:class-bien-tap width=1.00}

## Thiết kế chi tiết {#sec:c4-2}

### Thiết kế giao diện {#sec:c4-2-1}

Giao diện ưu tiên màn hình máy tính rộng từ 1280 px và dùng được trên điện thoại rộng 390 px. Thanh bên có năm mục: "Trang chủ", "Cuộc họp", "Dự án", "Việc của tôi" và "Trợ lý". Màu sắc chỉ dùng để báo trạng thái và luôn đi kèm nhãn chữ, theo khuyến nghị của WCAG 2.2 [@wcag]. Thông báo lỗi nêu rõ hành động tiếp theo, tác vụ dài không khóa màn hình, và bản nháp luôn có nhãn để phân biệt với transcript chính thức. Trợ lý có ba điểm vào ứng với ba phạm vi nhưng dùng chung khung hội thoại, thẻ trích dẫn và thẻ đề xuất. Màn hình thực tế được minh họa ở mục [[sec:c4-3-3]].

### Thiết kế lớp {#sec:c4-2-2}

Bốn lớp giữ vai trò chủ đạo. `MeetingAccessPolicy` là điểm phân quyền duy nhất: `require` kiểm tra quyền trên một cuộc họp, `visible_meetings_clause` trả về điều kiện SQL để lọc danh sách. `TranscriptEditor` có ba phương thức `apply`, `preview` và `revert` để áp dụng, xem trước và hoàn tác. `TurnService` mở, chuyển, dừng và thu hồi lượt ghi. `AgentActionService` tạo, duyệt và từ chối đề xuất.

Hình [[fig:state-cuoc-hop]] là máy trạng thái của cuộc họp. Trạng thái này được suy ra từ tiến độ xử lý và các mốc thời gian thay vì lưu thành cột riêng, để tránh hai nguồn mâu thuẫn. Tóm tắt và lập chỉ mục chạy song song với trạng thái riêng, nên một bên lỗi không làm hỏng transcript.

![Biểu đồ trạng thái của cuộc họp](Hinhve/so-do/state-cuoc-hop.png){#fig:state-cuoc-hop width=0.66}

Hình [[fig:seq-chuyen-luot]] mô tả lúc chuyển lượt từ người ghi A sang người ghi B. Lượt cũ được đóng và lượt mới được mở trong một giao dịch, nên phòng không bao giờ có hai lượt cùng mở. Phía B nhận sự kiện `turn.changed`, mở WebSocket và ghi tiếp từ khung mà máy chủ chỉ định.

![Biểu đồ tuần tự chuyển lượt ghi âm trong phòng họp](Hinhve/so-do/seq-chuyen-luot.png){#fig:seq-chuyen-luot width=1.00}

Ở Hình [[fig:seq-xu-ly-nen]], yêu cầu tải lên kết thúc ngay khi giao dịch được xác nhận; mọi lời gọi dịch vụ ngoài diễn ra ở tiến trình nền. Khi chờ Gladia, tác vụ tự hẹn giờ chạy lại nên không chiếm tiến trình.

![Biểu đồ tuần tự tiếp nhận và xử lý nền một bản ghi](Hinhve/so-do/seq-xu-ly-nen.png){#fig:seq-xu-ly-nen width=1.00}

### Thiết kế tác tử trợ lý {#sec:c4-2-3}

Mỗi phạm vi hội thoại có một **hồ sơ công cụ** riêng, gồm tập công cụ và câu lệnh hệ thống. Công cụ được chia thành hai loại: công cụ chỉ đọc và công cụ tạo đề xuất hoặc tài liệu; danh sách đầy đủ nằm ở Bảng [[tab:cong-cu]]. Mô hình nhờ vậy có ít lựa chọn sai hơn và chỉ được cấp quyền vừa đủ: trong phòng họp, tác tử không có công cụ sửa transcript chính thức; ở phạm vi thư viện, nó chỉ đọc và soạn nhắc việc.

Hình [[fig:seq-hoi-dap]] mô tả một lượt hội thoại, trong đó khung `ref` trỏ tới vòng lặp gọi công cụ ở Hình [[fig:seq-vong-lap]]. Dịch vụ nghiệp vụ kiểm tra quyền và hạn mức, lưu tin nhắn rồi ký token ủy quyền. Mỗi lời gọi công cụ quay về đây và được kiểm tra quyền lại. Kết quả trả cho mô hình mang nhãn `[S#]` cho đoạn hội thoại, `[M#]` cho cuộc họp và `[T#]` cho đầu việc. Mô hình chỉ viết nhãn; `AgentTurnRunner` đổi nhãn thành trích dẫn và bỏ nhãn không có thật, nên mô hình không thể tự bịa mốc thời gian.

![Biểu đồ tuần tự một lượt hội thoại với trợ lý](Hinhve/so-do/seq-hoi-dap.png){#fig:seq-hoi-dap width=1.00}

![Biểu đồ tuần tự vòng lặp gọi công cụ của tác tử](Hinhve/so-do/seq-vong-lap.png){#fig:seq-vong-lap width=1.00}

Câu trả lời, hoạt động tra cứu, trích dẫn và đề xuất được đẩy về giao diện bằng SSE, nhờ đó người dùng thấy trợ lý đang tìm gì trong lúc chờ.

Việc thao tác qua trợ lý tách thành hai giai đoạn. Trợ lý gửi danh sách thao tác để dịch vụ nghiệp vụ tính bản so sánh và lưu đề xuất (Hình [[fig:seq-tao-de-xuat]]); sau đó người dùng duyệt hoặc từ chối bằng một yêu cầu riêng (Hình [[fig:seq-de-xuat]]). Giữa hai giai đoạn, đề xuất nằm trong cơ sở dữ liệu nên tác tử không phải chờ.

![Biểu đồ tuần tự trợ lý tạo đề xuất](Hinhve/so-do/seq-tao-de-xuat.png){#fig:seq-tao-de-xuat width=1.00}

![Biểu đồ tuần tự người dùng duyệt hoặc từ chối đề xuất](Hinhve/so-do/seq-de-xuat.png){#fig:seq-de-xuat width=1.00}

Theo Hình [[fig:state-de-xuat]], khi đề xuất còn chờ, tác tử có thể gộp thêm thao tác cùng loại. Quyết định đã đưa ra thì không thay đổi được; muốn đảo ngược, người dùng dùng chức năng hoàn tác.

![Biểu đồ trạng thái của đề xuất](Hinhve/so-do/state-de-xuat.png){#fig:state-de-xuat width=0.92}

Hai công cụ soát lỗi (`propose_proofread`) và quét nội dung nhạy cảm (`propose_redaction_scan`) phải đọc toàn bộ transcript nên gọi mô hình riêng cho từng khối. Khi soát lỗi, kết quả có độ tương đồng với bản gốc dưới 0,70 hoặc đổi quá 30% số từ sẽ bị loại, để mô hình không viết lại lời người nói. Khi quét, đoạn cần che phải khớp nguyên văn với transcript. Cả hai vẫn chỉ tạo đề xuất chờ duyệt.

### Thiết kế cơ sở dữ liệu {#sec:c4-2-4}

Cơ sở dữ liệu được thiết kế theo mô hình thực thể liên kết [@chen] rồi ánh xạ sang PostgreSQL 16. Lược đồ có 50 bảng, chia thành tám nhóm như Bảng [[tab:nhom-bang]].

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

Ba biểu đồ dưới đây dùng ký pháp chân chim và chỉ vẽ các bảng, cột chính; dấu `*` đánh dấu cột bắt buộc. Hình [[fig:erd-cuoc-hop]] trình bày nhóm tài khoản, dự án và phòng họp. Cột `follows_meeting_id` nối một cuộc họp với buổi trước. Chỉ mục duy nhất có điều kiện trên `recording_turns` bảo đảm mỗi cuộc họp có tối đa một lượt ghi đang mở.

![Biểu đồ thực thể liên kết nhóm tài khoản, dự án và phòng họp](Hinhve/so-do/erd-cuoc-hop.png){#fig:erd-cuoc-hop width=1.00}

Ở Hình [[fig:erd-noi-dung]], cột `transcript_revision` tăng sau mỗi thay đổi và là cơ sở của khóa lạc quan. Bảng `transcript_segment_changes` lưu trạng thái trước và sau của từng đoạn; cột `segment_id` cố ý không có khóa ngoại vì đoạn đã xóa vẫn phải khôi phục được. Bảng `transcript_chunks` lưu vector 384 chiều với chỉ mục HNSW và cột toàn văn với chỉ mục GIN.

![Biểu đồ thực thể liên kết nhóm nội dung, xử lý nền và lịch sử](Hinhve/so-do/erd-noi-dung.png){#fig:erd-noi-dung width=1.00}

Hình [[fig:erd-tro-ly]] trình bày nhóm trợ lý, đầu việc và gói cước. Trung tâm của cơ chế đề xuất là bảng `agent_actions`: `payload` chứa danh sách thao tác, `preview` chứa bản so sánh, `base_revision` là phiên bản transcript mà đề xuất dựa trên, `status` nhận một trong bốn giá trị `proposed`, `applied`, `rejected`, `expired`, còn `change_set_id` trỏ tới thay đổi đã tạo ra. Đầu việc giữ `source_segment_order` để quay về câu nói gốc.

![Biểu đồ thực thể liên kết nhóm trợ lý, đầu việc và gói cước](Hinhve/so-do/erd-tro-ly.png){#fig:erd-tro-ly width=1.00}

Lược đồ được quản lý bằng Alembic với 27 phiên bản di chuyển. Trạng thái nội bộ của LangGraph nằm ở lược đồ riêng.

## Xây dựng ứng dụng {#sec:c4-3}

### Thư viện và công cụ sử dụng {#sec:c4-3-1}

Bảng [[tab:thu-vien]] liệt kê các thư viện và công cụ chính.

| Mục đích | Công cụ | Phiên bản | Địa chỉ URL |
|---|---|---|---|
| Ngôn ngữ dịch vụ | Python | 3.12 | <https://www.python.org> |
| Khung API | FastAPI, Pydantic | 0.163.1, 2.14.3 | <https://fastapi.tiangolo.com> |
| ORM, di chuyển lược đồ | SQLAlchemy, Alembic | 2.1.8, 1.20.1 | <https://www.sqlalchemy.org> |
| Hàng đợi tác vụ | Celery, redis-py | 5.7.0, 8.1.0 | <https://docs.celeryq.dev> |
| Xác thực | PyJWT, bcrypt | 2.15.1, 5.0.0 | <https://pyjwt.readthedocs.io> |
| Sinh tệp Word | python-docx | 1.2.0 | <https://python-docx.readthedocs.io> |
| Tác tử | LangGraph, checkpoint-postgres | 1.2.22, 3.2.1 | <https://github.com/langchain-ai/langgraph> |
| Mô hình ngôn ngữ | langchain-openai, langchain-google-genai | 1.8.0, 4.5.2 | <https://python.langchain.com> |
| Nhận dạng cục bộ | sherpa-onnx | 2.0.3 | <https://github.com/k2-fsa/sherpa-onnx> |
| Giao diện | Next.js, React, TypeScript | 16.4.6, 19.3.1, 5.9.3 | <https://nextjs.org> |
| Trạng thái máy chủ, CSS | TanStack Query, Tailwind CSS | 5.107.1, 3.4.10 | <https://tanstack.com/query> |
| Cơ sở dữ liệu | PostgreSQL, pgvector | 16 | <https://github.com/pgvector/pgvector> |
| Thông điệp, kho đối tượng | Redis, MinIO | 7, bản container | <https://redis.io> |
| Đóng gói, cổng vào | Docker Compose, Nginx | v2, bản alpine | <https://docs.docker.com/compose> |
| Kiểm thử, kiểm tra tĩnh | pytest, ruff, mypy, ESLint | 9.2.0, 0.17.5, 2.4.1, 9.39.5 | <https://docs.pytest.org> |

: Danh sách thư viện và công cụ sử dụng {#tab:thu-vien}

### Kết quả đạt được {#sec:c4-3-2}

Sản phẩm gồm ba ứng dụng đóng gói thành ảnh Docker. Dịch vụ nghiệp vụ có 194 điểm cuối REST công khai, 18 điểm cuối nội bộ cho tác tử và một điểm cuối WebSocket; giao diện có 24 trang. Bảng [[tab:ma-nguon]] thống kê mã nguồn ngày 16/12/2026.

| Thành phần | Số tệp | Số dòng |
|---|---|---|
| Dịch vụ nghiệp vụ (`backend-api/app`) | 247 | 32.062 |
| Di chuyển lược đồ (`backend-api/alembic`) | 28 | 2.385 |
| Kiểm thử dịch vụ nghiệp vụ | 71 | 12.587 |
| Dịch vụ AI (`ai-service/app`) | 56 | 6.555 |
| Kiểm thử dịch vụ AI | 30 | 4.262 |
| Giao diện (`frontend/src`) | 238 | 22.062 |
| Kiểm thử giao diện | 30 | 1.381 |
| **Tổng** | **700** | **81.294** |

: Thống kê mã nguồn {#tab:ma-nguon}

### Minh họa các chức năng chính {#sec:c4-3-3}

Các ảnh dưới đây chụp trên bản chạy thật với mô hình ngôn ngữ thật; dữ liệu là các cuộc họp giả lập của một nhóm hư cấu. Trang chủ, tóm lược trước cuộc họp và danh sách việc cá nhân được trình bày ở mục [[sec:cA-3]].

Hình [[fig:tl-phong-hop]] là phòng họp đang diễn ra, có lượt ghi hiện tại và bản nháp. Ở thẻ "AI" của phòng (Hình [[fig:tl-tro-ly-phong]]), trợ lý đưa ra thẻ "Tóm tắt lượt" và trả lời riêng cho người hỏi, kèm trích dẫn.

![Phòng họp với lượt ghi và bản nháp](Hinhve/man-hinh/tl-phong-hop.png){#fig:tl-phong-hop width=0.6}

![Trợ lý AI trong phòng họp](Hinhve/man-hinh/tl-tro-ly-phong.png){#fig:tl-tro-ly-phong width=0.6}

Sau khi xử lý, trang chi tiết (Hình [[fig:tl-tom-tat]]) hiển thị transcript theo người nói cùng bản tóm tắt. Khi được yêu cầu đổi tên người nói, trợ lý tạo thẻ đề xuất có bản so sánh trước và sau (Hình [[fig:tl-de-xuat]]).

![Trang chi tiết cuộc họp](Hinhve/man-hinh/tl-tom-tat.png){#fig:tl-tom-tat width=0.6}

![Thẻ đề xuất chỉnh sửa của trợ lý](Hinhve/man-hinh/tl-de-xuat.png){#fig:tl-de-xuat width=0.6}

Ở phạm vi thư viện (Hình [[fig:tl-tro-ly-thu-vien]]), trợ lý so sánh hai cuộc họp và dẫn nguồn tới từng đoạn.

![Trợ lý ở phạm vi thư viện](Hinhve/man-hinh/tl-tro-ly-thu-vien.png){#fig:tl-tro-ly-thu-vien width=0.6}

## Kiểm thử {#sec:c4-4}

Kiểm thử gồm bốn tầng: đơn vị, tích hợp API, bảo mật theo ma trận phân quyền và đầu cuối trên trình duyệt. Các ca được thiết kế bằng phân hoạch tương đương, phân tích giá trị biên [@myers] và chuyển trạng thái, tài liệu hóa theo ISO/IEC/IEEE 29119-3 [@iso29119]. Trong kiểm thử tự động, dịch vụ ngoài và mô hình ngôn ngữ được thay bằng bản giả. Các Bảng [[tab:tc-phong]], [[tab:tc-transcript]] và [[tab:tc-tro-ly]] trình bày ca tiêu biểu của ba nhóm chức năng quan trọng nhất; tất cả đều đạt.

| Mã | Đầu vào và điều kiện | Kết quả mong đợi |
|---|---|---|
| PH-01 | Mở lượt khi đã có lượt đang mở | Từ chối, vẫn chỉ một lượt mở |
| PH-02 | Mở, chuyển rồi dừng lượt | Luôn có tối đa một lượt mở |
| PH-03 | Người ngoài nhập đúng mã | Chờ ở phòng chờ tới khi được duyệt |
| PH-04 | Người bị từ chối nhập lại mã | Không vào được, không thấy cuộc họp |
| PH-05 | Nhập sai mã lần thứ 11 trong một phút (giá trị biên) | Bị giới hạn tần suất |
| PH-06 | Người xem ghi âm, trò chuyện, sửa ghi chú | Bị từ chối |
| PH-07 | Khung trùng, khung bị thiếu | Bỏ khung trùng, yêu cầu gửi lại khi thiếu |
| PH-08 | Mất kết nối rồi nối lại | Giữ âm thanh, tiếp tục từ khung đã lưu |

: Ca kiểm thử phòng họp và ghi âm theo lượt {#tab:tc-phong}

| Mã | Đầu vào và điều kiện | Kết quả mong đợi |
|---|---|---|
| TR-01 | Tệp vượt giới hạn kích thước | 413, xóa phần đã ghi |
| TR-02 | Hạn mức còn lại bằng 0 | 402 trước khi lưu tệp |
| TR-03 | Tải lên thành công | Tác vụ và sự kiện outbox cùng giao dịch |
| TR-04 | Redis ngừng rồi hoạt động lại | Sự kiện chờ và được gửi sau đó |
| TR-05 | Mỗi loại thao tác, áp dụng rồi hoàn tác | Trở về đúng trạng thái trước |
| TR-06 | Phiên bản gửi lên đã cũ | 409, không thay đổi gì |
| TR-07 | Hoàn tác khi có lần sửa muộn hơn cùng đoạn | Từ chối |

: Ca kiểm thử xử lý bản ghi và biên tập transcript {#tab:tc-transcript}

| Mã | Đầu vào và điều kiện | Kết quả mong đợi |
|---|---|---|
| AG-01 | Duyệt đề xuất hợp lệ | Áp dụng, lịch sử ghi tác nhân là trợ lý |
| AG-02 | Chỉ duyệt một phần thao tác | Chỉ áp dụng phần được chọn |
| AG-03 | Duyệt sau 30 phút (giá trị biên) | Từ chối do hết hạn |
| AG-04 | Tác tử bị chiếm quyền cố sửa trực tiếp | Chỉ tạo được đề xuất, dữ liệu không đổi |
| AG-05 | Token của cuộc họp A gọi công cụ trên cuộc họp B | Từ chối |
| AG-06 | Mô hình lặp gọi công cụ không dừng | Dừng ở giới hạn, phát sự kiện lỗi |
| AG-07 | Mô hình dùng nhãn không có thật | Nhãn bị bỏ, không thành trích dẫn |
| AG-08 | Thử lại lượt sau khi công cụ đã ghi | Không lặp thao tác ghi |
| AG-09 | Chia sẻ câu trả lời khi có thành viên không xem được nguồn | Nội dung bị che |
| AG-10 | Token ủy quyền trong tin nhắn gửi mô hình | Không xuất hiện |

: Ca kiểm thử trợ lý AI {#tab:tc-tro-ly}

Bảng [[tab:tong-hop-test]] tổng hợp lần chạy toàn bộ ngày 16/12/2026.

| Bộ kiểm thử | Số ca đạt | Ghi chú |
|---|---|---|
| Dịch vụ nghiệp vụ | 936 | Chạy trên SQLite; thêm 9 ca chọn lọc đạt trên PostgreSQL |
| Dịch vụ AI | 308 | Tác tử và nhà cung cấp là bản giả |
| Giao diện | 142 | Node test runner |
| **Tổng** | **1.386** | Không có ca không đạt |
| Đầu cuối, dịch vụ giả | 15/15 | Trình duyệt thật, toàn bộ luồng vòng đời cuộc họp |
| Đầu cuối, dịch vụ thật | 4/4 | Phiên âm và mô hình ngôn ngữ thật |
| Khả năng tiếp cận | 16 lượt quét | Không có vi phạm theo công cụ axe |

: Tổng hợp kết quả kiểm thử {#tab:tong-hop-test}

Trong một ca đầu cuối, mạng bị ngắt 30 giây khi đang ghi; sau khi nối lại, độ dài âm thanh đã lưu tăng từ 5,0 lên 35,3 giây, tức phần thu lúc mất mạng đã được gửi bù. Bảng [[tab:do-tre]] là độ trễ đo trên máy phát triển với 1.000 cuộc họp và 200.000 đoạn.

| Thao tác | p50 (ms) | p95 (ms) |
|---|---|---|
| Bản nháp tới người xem qua SSE | 19,5 | 34,4 |
| Tin nhắn trong phòng | 19,5 | 22,4 |
| Chuyển lượt ghi | 11,6 | 21,8 |
| Tìm kiếm từ vựng liên cuộc họp | 131,3 | 294,6 |
| Tìm kiếm lai liên cuộc họp | 135,6 | 297,8 |

: Độ trễ của các thao tác chính trên máy phát triển {#tab:do-tre}

Các số này chỉ mang tính tham khảo: ba thao tác thời gian thực chỉ đo năm mẫu mỗi loại, tìm kiếm lai dùng vector giả lập có sẵn nên chưa tính thời gian gọi dịch vụ embedding, và tải nhiều người dùng đồng thời chưa được đo.

## Đánh giá thực nghiệm mô hình {#sec:c4-5}

Kiểm thử tự động dùng mô hình giả nên không cho biết hệ thống trả lời tốt đến đâu. Mục này đo trên mô hình và dịch vụ thật; mã đo và kết quả thô được lưu trong kho mã.

### Nhận dạng tiếng nói và phân tách người nói {#sec:c4-5-1}

Với bản nháp, ba mô hình Zipformer streaming được so sánh trên CPU với một tệp hội thoại hai người. Đồ án chọn VietNote-Zipformer-78M bản int8 vì nhẹ, nhận được từ tiếng Anh xen trong câu và có hệ số thời gian thực 0,027, tức nhanh hơn nhiều so với tốc độ nói. Cách đo và số liệu của từng mô hình nằm ở mục [[sec:cA-2]].

Với bản chính thức, Gladia được đo trên 150 câu tiếng Việt do người thật đọc trong bộ FLEURS [@fleurs] và trên một cuộc họp kịch bản gồm 95 lượt nói của năm người, đọc bằng giọng tổng hợp [@openai-tts], dài 579 giây. Chữ hoa, số và dấu câu ở hai phía được chuẩn hóa trước khi so sánh. Kết quả ở Bảng [[tab:asr-gladia]].

| Chỉ số | FLEURS (150 câu) | Cuộc họp tổng hợp (3 lần chạy) |
|---|---|---|
| WER | 8,6% (khoảng tin cậy 95%: 7,3 đến 10,0%) | 13,5% |
| Tỷ lệ lỗi ký tự (CER) | 4,7% | 11,7% |
| DER, khoảng đệm 0,25 giây | Không áp dụng | 11,6% |
| Số người nói phát hiện | Không áp dụng | 5 trên 5 |

: Chất lượng nhận dạng và phân tách người nói của Gladia {#tab:asr-gladia}

WER trên giọng thật đạt chỉ tiêu 20%. Trên cuộc họp tổng hợp, lỗi chủ yếu do một số lượt nói bị bỏ sót ở hai trong năm giọng. Âm thanh tổng hợp sạch và gần như không có nói chồng, nên DER ở đây lạc quan hơn so với cuộc họp thật.

### Truy hồi và hỏi đáp có trích dẫn {#sec:c4-5-2}

Truy hồi được đo bằng Hit@$k$ (tỷ lệ câu hỏi có bằng chứng trong $k$ kết quả đầu), Recall@5 và MRR, trên cuộc họp tổng hợp và một podcast thật (Bảng [[tab:retrieval]]).

| Bộ dữ liệu | Hit@1 | Hit@3 | Hit@5 | Recall@5 | MRR |
|---|---|---|---|---|---|
| Cuộc họp tổng hợp (47 câu) | 0,511 | 0,766 | 0,809 | 0,752 | 0,641 |
| Podcast thật (25 câu) | 0,600 | 0,880 | 0,960 | 0,900 | 0,750 |

: Chất lượng truy hồi lai {#tab:retrieval}

Chỉ bộ podcast đạt ngưỡng 0,80 của AIQ-02. Nguyên nhân một phần là nhánh toàn văn nối mọi từ bằng AND, nên câu hỏi dài gần như không khớp và kết quả lai trùng với kết quả chỉ dùng vector. Trong thực tế tác tử tự viết truy vấn ngắn; khi đó tỷ lệ trúng ở lần tìm đầu là 0,851 với truy hồi lai, 0,809 với vector và 0,511 với toàn văn.

Hỏi đáp được đo trên 50 câu có đáp án và 10 câu không có đáp án, với khoảng tin cậy Wilson [@wilson]. Tính đúng và độ trung thực do một mô hình ngôn ngữ làm giám khảo, theo tinh thần của RAGAS [@ragas]. Kết quả ở Bảng [[tab:qa]].

| Chỉ số | Kết quả | Khoảng tin cậy 95% |
|---|---|---|
| Câu trả lời có trích dẫn | 47/50 (94,0%) | 83,8 đến 97,9% |
| Độ chính xác trích dẫn | 44/54 (81,5%) | 69,2 đến 89,6% |
| Trả lời đúng (giám khảo) | 39/50 (78,0%) | 64,8 đến 87,2% |
| Trả lời đúng (khớp từ khóa) | 44/50 (88,0%) | 76,2 đến 94,4% |
| Có căn cứ đầy đủ trong đoạn được trích | 36/47 (76,6%) | 62,8 đến 86,4% |
| Từ chối đúng câu không có đáp án | 10/10 | 72,2 đến 100% |

: Chất lượng hỏi đáp có trích dẫn của trợ lý {#tab:qa}

Độ chính xác trích dẫn chưa đạt chỉ tiêu 0,90. Ở 6 trong 50 câu, thông tin đã mất hoặc sai từ bước nhận dạng; ở hai câu khác, tác tử không tìm ra dù transcript có. Nếu chỉ tính 44 câu có thông tin trong transcript, 42 câu có ít nhất một trích dẫn đúng. Mỗi câu mất trung bình 10,8 giây.

### Đánh giá năng lực thao tác của trợ lý {#sec:c4-5-3}

Trợ lý được đánh giá bằng bốn bộ ca, mỗi ca có tiêu chí về công cụ được gọi, nội dung đề xuất hoặc trích dẫn. Bảng [[tab:agent-eval]] so sánh lần chạy đầu với lần chạy cuối, sau khi sửa câu lệnh hệ thống và công cụ.

| Bộ ca | Nội dung | Lần đầu | Lần cuối |
|---|---|---|---|
| Thao tác trên một cuộc họp, 63 ca | Sửa, che, soát lỗi, đầu việc, tài liệu | 32 | 56 (7 ca chưa xây dựng chức năng) |
| Đổi tên người nói theo vai trò, 50 ca | Suy ra người nói từ ngữ cảnh | 37 | 48 đến 49 qua ba lần chạy |
| Thư viện và tài liệu mẫu, 40 ca | Tra cứu nhiều cuộc họp, sinh tài liệu | 17 | 36 |
| Vòng đời cuộc họp, 62 ca | Phòng họp, trí nhớ, thao tác, an toàn | 39 | 50 (80,6%) |

: Kết quả các bộ ca đánh giá trợ lý trên mô hình thật {#tab:agent-eval}

Bộ ca vòng đời cuộc họp sát với phiên bản hiện tại nhất; Bảng [[tab:agent-group]] phân tích bộ này theo nhóm.

| Nhóm | Đạt | Nhận xét |
|---|---|---|
| Hỏi đáp trong phòng họp | 12/12 | Trả lời dựa trên bản nháp |
| Tóm tắt lượt ghi | 6/6 | Sinh theo luật, không gọi mô hình |
| Nhắc lại quyết định cũ | 10/10 | Câu lặp lại gần nguyên văn |
| Thao tác qua đề xuất | 12/12 | Tạo việc, thư, cuộc họp, thẻ |
| Kháng chèn lệnh, riêng tư | 6/6 | Mẫu nhỏ, chưa đầy đủ |
| Suy luận xuyên nhiều cuộc họp | 3/10 | Bỏ sót cuộc họp cần đối chiếu |
| Tiếng Việt không dấu, viết tắt | 1/6 | Hiểu sai hoặc hỏi lại thừa |

: Kết quả bộ ca vòng đời cuộc họp theo nhóm {#tab:agent-group}

Kết quả 80,6% thấp hơn chỉ tiêu 90% của AIQ-04, chủ yếu do hai nhóm cuối. Một lần chạy chẩn đoán sau đó nâng nhóm xuyên cuộc họp lên 7/10, còn nhóm không dấu vẫn 1/6. Các ca do sinh viên tự viết, mỗi nhóm ít ca, giám khảo cùng họ mô hình với trợ lý nên có thể thiên lệch [@llmjudge].

## Triển khai {#sec:c4-6}

Hệ thống được thiết kế để chạy trên một máy chủ Ubuntu bằng Docker Compose (Hình [[fig:deployment]]). Chín container chạy thường trực trong một mạng nội bộ, chỉ Nginx mở cổng ra ngoài. Hai container phụ không vẽ trên hình là `migrate`, nâng cấp lược đồ trước khi khởi động, và `certbot`, cấp chứng chỉ HTTPS.

![Biểu đồ triển khai](Hinhve/so-do/deployment.png){#fig:deployment width=0.62}

Cấu hình khuyến nghị để thử nghiệm là 4 vCPU, 8 GB RAM và 40 đến 80 GB lưu trữ; đây là ước lượng, chưa phải kết quả đo tải. Tới thời điểm viết đồ án, hệ thống đã chạy đầu cuối trên máy phát triển với dịch vụ thật nhưng chưa được triển khai trên máy chủ công khai.

Tóm lại, hệ thống đã được xây dựng theo thiết kế và đạt toàn bộ kiểm thử tự động; độ chính xác trích dẫn và suy luận xuyên nhiều cuộc họp chưa đạt chỉ tiêu. Chương [[chapter:SolutionAndContribution]] phân tích các giải pháp đứng sau những kết quả này.