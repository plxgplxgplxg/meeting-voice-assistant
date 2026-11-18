# ĐẶC TẢ YÊU CẦU PHẦN MỀM (SRS)

| Thuộc tính | Giá trị |
|---|---|
| Sản phẩm | Meeting Voice Assistant |
| Phiên bản tài liệu | 3.2 |
| Ngày đối chiếu code | 18/11/2026 (nhánh `refactor/phase-1-security-and-processing`, commit `60b46f6`) |
| Chuẩn tham chiếu | ISO/IEC/IEEE 29148:2018 (đặc tả yêu cầu), ISO/IEC 25010:2023 (mô hình chất lượng), OWASP ASVS 4.0.3 |
| Nguồn chuẩn | Code trong `frontend`, `backend-api`, `ai-service`, `docker-compose*.yml`, `nginx/` |
| Tài liệu liên quan | [use-cases.md](use-cases.md), [traceability-matrix.md](traceability-matrix.md), [test-cases-functional.md](../05-testing/test-cases-functional.md), [test-cases-agent-rag.md](../05-testing/test-cases-agent-rag.md), [uat-ui-test-cases.md](../05-testing/uat-ui-test-cases.md) |

## Lịch sử thay đổi

| Phiên bản | Ngày | Nội dung |
|---|---|---|
| 3.0 | 17/11/2026 | Đối chiếu sau Phase 1–5 của roadmap |
| 3.1 | 18/11/2026 | Bổ sung yêu cầu còn thiếu so với code (playback, reindex, danh sách đề xuất, artifact REST, health, embeddings, route cũ); tách trạng thái `Partial (API)` khi backend có nhưng UI chưa có; sửa máy trạng thái (thêm `indexing`); thêm thuộc tính ưu tiên và phương pháp kiểm chứng; viết lại yêu cầu phi chức năng thành chỉ tiêu đo được theo ISO/IEC 25010 |
| 3.2 | 18/11/2026 | Cập nhật trạng thái sau Đợt 1 của [system-evaluation-2026-11-18.md](../07-improvement-plan/system-evaluation-2026-11-18.md): EV-01, EV-07, EV-08, EV-16, EV-18, EV-21 (a–c); thêm FR-AUTH-08; FR-SHARE-01 và FR-SHARE-04 theo mô hình link riêng từng quyền |

## 1. Mục đích và phạm vi

Tài liệu mô tả đúng phạm vi hiện có trong code: quản lý tài khoản và dự án, tiếp nhận tệp ghi âm, xử lý nền bằng Gladia, tạo tóm tắt bằng Gemini/OpenAI, biên tập transcript có phiên bản và hoàn tác, hỏi đáp có trích dẫn, trợ lý cuộc họp (agent) theo luồng đề xuất → duyệt, xuất biên bản, chia sẻ bằng token và thanh toán VietQR/SePay.

Hệ thống là ứng dụng web API-first, triển khai trên một máy AWS EC2 CPU bằng Docker Compose. GPU không phải yêu cầu vận hành vì ASR và LLM chính được gọi qua dịch vụ đám mây.

### 1.1. Quy ước

**Trạng thái yêu cầu**

| Trạng thái | Ý nghĩa |
|---|---|
| `Implemented` | Có code ở mọi tầng cần thiết (API và UI nếu yêu cầu có UI) |
| `Partial (API)` | Backend có endpoint và test, nhưng giao diện chưa cung cấp thao tác |
| `Partial` | Có code nhưng còn giới hạn được nêu rõ trong cột ghi chú |
| `Defect` | Có code nhưng hành vi hiện tại vi phạm yêu cầu (xem mã lỗi trong [system-evaluation-2026-11-18.md](../07-improvement-plan/system-evaluation-2026-11-18.md)) |
| `Planned` | Chưa có code |

**Ưu tiên (MoSCoW):** `M` bắt buộc cho nghiệm thu, `S` nên có, `C` có thể có, `W` không làm trong phiên bản này.

**Phương pháp kiểm chứng (ISO/IEC/IEEE 29148):** `T` Test (tự động hoặc thủ công có kịch bản), `D` Demonstration (UAT trên UI), `I` Inspection (đọc code/cấu hình), `A` Analysis (đo đạc, đánh giá số liệu).

Mỗi yêu cầu được viết theo dạng "Hệ thống phải ..." ở mức có thể kiểm thử; cột Interface chỉ nơi kiểm chứng.

### 1.2. Ngoài phạm vi phiên bản hiện tại

- Phiên âm streaming thực bằng nhà cung cấp ASR thời gian thực.
- Thu hồi link chia sẻ, mật khẩu link, thời hạn link và nhật ký truy cập.
- Cookie HttpOnly thay cho `localStorage`.
- Tìm kiếm xuyên nhiều cuộc họp trong một project.
- Object storage S3; bản hiện tại dùng Docker named volume trên một máy.
- Quản trị hệ thống (trang admin, chạy lại job hỏng thủ công).

## 2. Tác nhân và hệ thống ngoài

| Tác nhân | Vai trò |
|---|---|
| Người dùng (User) | Đăng ký, quản lý dự án/cuộc họp, biên tập và khai thác kết quả |
| Owner dự án | Quản lý dự án và thành viên |
| Editor dự án | Xem/sửa tài nguyên dự án |
| Viewer dự án | Xem tài nguyên dự án |
| Khách có share token (Guest) | Xem (hoặc sửa nếu token `editor`) một cuộc họp |
| Meeting Assistant | Agent LangGraph trong ai-service, luôn hành động thay mặt một User |
| Vận hành viên (Operator) | Triển khai, theo dõi health, backup |
| Gladia API v2 | ASR tiếng Việt, diarization và timestamp |
| Gemini hoặc OpenAI | Sinh tóm tắt, câu trả lời RAG và điều khiển agent |
| SePay | Gửi webhook giao dịch ngân hàng |
| VietQR | Sinh ảnh QR chuyển khoản |

## 3. Bối cảnh hệ thống

```mermaid
flowchart LR
    Browser[Next.js Web] -->|REST, SSE| Nginx[Nginx]
    Nginx --> API[FastAPI Backend]
    Nginx --> Web[Next.js Server]
    API --> PG[(PostgreSQL 16 + pgvector)]
    API --> Redis[(Redis 7)]
    Beat[Celery beat] --> Redis
    Redis --> Worker[Celery Worker]
    Worker --> AI[FastAPI AI Service]
    Worker --> PG
    API -->|/agent/turn, /embeddings, /rag/answer| AI
    AI -->|/internal/agent/v1 với token ủy quyền| API
    API --> Volume[(meeting_storage)]
    AI --> Volume
    AI --> Gladia[Gladia API]
    AI --> LLM[Gemini/OpenAI]
    SePay[SePay Webhook] --> API
```

## 4. Yêu cầu chức năng

### 4.1. Xác thực và hồ sơ (UC-01, UC-S02, UC-S06)

| ID | Yêu cầu | Interface | Ưu tiên | Kiểm chứng | Trạng thái |
|---|---|---|---|---|---|
| FR-AUTH-01 | Hệ thống phải cho đăng ký bằng email duy nhất, họ tên (2–255 ký tự) và mật khẩu (6–128 ký tự; khuyến nghị nâng tối thiểu lên 8 theo OWASP ASVS 2.1.1); email trùng trả 409 `EMAIL_ALREADY_REGISTERED`; tài khoản mới nhận gói Free | `POST /api/v1/auth/register`, `/register` | M | T, D | Implemented |
| FR-AUTH-02 | Hệ thống phải cấp cặp access/refresh JWT khi đăng nhập đúng; sai thông tin trả 401 `INVALID_CREDENTIALS` không tiết lộ email có tồn tại hay không; tài khoản bị khóa trả 403 `ACCOUNT_DISABLED` | `POST /api/v1/auth/login`, `/login` | M | T, D | Implemented |
| FR-AUTH-03 | Hệ thống phải đổi refresh token lấy cặp mới; refresh token chỉ dùng một lần, dùng lại sẽ thu hồi cả chuỗi (`REFRESH_TOKEN_REUSED`) | `POST /api/v1/auth/refresh` | M | T | Implemented |
| FR-AUTH-04 | Hệ thống phải trả hồ sơ của người dùng hiện tại | `GET /api/v1/auth/me` | M | T | Implemented |
| FR-AUTH-05 | Frontend phải tự refresh access token khi gặp 401 (single-flight) và thử lại request đúng một lần | `lib/api/client.ts` | M | T, D | Implemented |
| FR-AUTH-06 | Người dùng phải đăng xuất được; frontend xóa token và toàn bộ cache truy vấn rồi chuyển về `/login` | `AppHeader.tsx` (nút Đăng xuất), `auth-context.tsx` (`logout`) | M | D | Implemented (EV-21) |
| FR-AUTH-07 | Các loại token (access, refresh, agent) không được dùng thay thế nhau; lỗi token không lộ chi tiết parser | `api/deps.py`, `core/security.py` | M | T | Implemented |
| FR-AUTH-08 | Trang cần tài khoản phải chuyển về `/login?next=<trang đã mở>` khi chưa đăng nhập và không gọi API trước đó; sau khi đăng nhập quay lại `next` (chỉ nhận đường dẫn cùng site); ngoại lệ là trang meeting có tham số `share` | `AppShell.tsx`, `lib/auth-redirect.ts` | M | T, D | Implemented (EV-21) |
| FR-USER-01 | Người dùng phải cập nhật được họ tên và avatar URL (≤ 2048 ký tự) | `PATCH /api/v1/users/me`, `/settings/profile` | S | T, D | Partial: UI chỉ sửa họ tên |
| FR-USER-02 | Người dùng phải đổi mật khẩu sau khi xác thực mật khẩu cũ (`INVALID_CURRENT_PASSWORD` nếu sai); mọi token cũ mất hiệu lực, hệ thống trả token mới | `POST /api/v1/users/me/change-password` | M | T, D | Implemented |

### 4.2. Dự án và thành viên (UC-02)

| ID | Yêu cầu | Interface | Ưu tiên | Kiểm chứng | Trạng thái |
|---|---|---|---|---|---|
| FR-PROJ-01 | Người dùng phải tạo, liệt kê (chỉ dự án mình là thành viên), xem, sửa và xóa dự án; người tạo trở thành `owner` | `/api/v1/projects`, `ProjectSelector` | M | T, D | Partial: UI chỉ tạo và chọn dự án, chưa sửa/xóa |
| FR-PROJ-02 | Owner/Editor phải mời được người dùng đã đăng ký bằng email; email chưa đăng ký hoặc đã là thành viên bị từ chối | `POST /api/v1/projects/{id}/members` | S | T | Partial (API) |
| FR-PROJ-03 | Owner phải đổi được vai trò hoặc xóa thành viên; owner không tự rời dự án | `PATCH/DELETE /api/v1/projects/{id}/members/{user_id}` | S | T | Partial (API) |
| FR-PROJ-04 | Người dùng phải liên kết được meeting vào dự án khi có quyền EDIT trên meeting và vai trò owner/editor trong dự án | `POST /api/v1/projects/{id}/meetings/{meeting_id}` | M | T, D | Implemented |
| FR-PROJ-05 | Dashboard phải lọc được danh sách theo các meeting thuộc dự án đã chọn | `GET /api/v1/projects/{id}`, `ProjectSelector` | M | T, D | Implemented |

### 4.3. Cuộc họp và tiếp nhận âm thanh (UC-03, UC-S03)

| ID | Yêu cầu | Interface | Ưu tiên | Kiểm chứng | Trạng thái |
|---|---|---|---|---|---|
| FR-MTG-01 | Người dùng đã đăng nhập phải tạo được meeting; danh sách chỉ gồm meeting mình tạo hoặc truy cập qua dự án; hỗ trợ tìm theo tiêu đề (`search`) và lọc trạng thái (`status`) | `GET/POST /api/v1/meetings`, dashboard | M | T, D | Implemented |
| FR-MTG-02 | Người có quyền EDIT phải sửa được tiêu đề; người có quyền MANAGE phải xóa mềm được meeting; client không gán được `status` | `PATCH/DELETE /api/v1/meetings/{id}` | M | T | Partial (API): UI chưa có đổi tên/xóa |
| FR-MTG-03 | Hệ thống phải trả chi tiết meeting (trạng thái, `failure_stage`, `failure_reason`, `summary_status`, `index_status`, `transcript_revision`, `is_demo`) cùng `my_permission` (`view`/`edit`/`manage`) và `can_use_agent_tools` của người gọi, là nguồn duy nhất cho quyền trên UI cho người có quyền VIEW | `GET /api/v1/meetings/{id}` | M | T | Implemented |
| FR-AUD-01 | Hệ thống phải nhận `.wav`, `.mp3`, `.m4a`, `.aac`, `.flac`, `.ogg`, `.webm`, `.mp4` và kiểm tra magic bytes; sai định dạng trả 400 (`UNSUPPORTED_AUDIO_TYPE`, `INVALID_AUDIO_CONTENT`) và không để lại file | `POST /api/v1/audio/upload` | M | T, D | Implemented |
| FR-AUD-02 | Người có quyền EDIT phải gắn được file vào meeting có sẵn; meeting đang xử lý trả 409 | `POST /api/v1/meetings/{id}/audio` | M | T | Implemented |
| FR-AUD-03 | Hệ thống phải lưu file theo `storage_key` sinh từ ID (không ghi đè, chống path traversal) và ghi `processing_job` + `outbox_event` trong cùng transaction | PostgreSQL, Redis/Celery | M | T | Implemented |
| FR-AUD-04 | Hệ thống phải phát audio bằng URL ký HMAC hết hạn sau 10 phút, hỗ trợ HTTP Range | `GET .../audio/stream-url`, `.../audio/stream` | M | T, D | Implemented |
| FR-AUD-05 | Hệ thống phải từ chối upload vượt `MAX_UPLOAD_MB` (413 `UPLOAD_TOO_LARGE`, xóa file dở) và Nginx giới hạn 500 MB | `client_max_body_size`, `AudioService` | M | T | Implemented |
| FR-AUD-06 | Hệ thống phải đo thời lượng bằng `ffprobe` và từ chối file không có audio hoặc dài hơn giới hạn gói | Bước `transcribe` | M | T | Implemented |
| FR-AUD-07 | Hệ thống phải trả metadata phát lại (tên file, thời lượng, MIME, URL stream) | `GET /api/v1/meetings/{id}/audio/playback` | C | T | Implemented (UI dùng `stream-url`) |

### 4.4. ASR, diarization và xử lý nền (UC-03, UC-S05)

| ID | Yêu cầu | Interface | Ưu tiên | Kiểm chứng | Trạng thái |
|---|---|---|---|---|---|
| FR-AI-01 | Worker phải gửi `storage_key` (không gửi đường dẫn tuyệt đối hay URL) sang AI Service và nhận `provider_job_id` ngay | `POST /audio/transcribe` | M | T | Implemented |
| FR-AI-02 | Worker phải poll kết quả bằng Celery retry/countdown, không giữ request HTTP dài; quá `transcription_max_wait_seconds` thì thất bại | `GET /audio/transcribe/{provider_job_id}` | M | T | Implemented |
| FR-AI-03 | AI Service phải chuẩn hóa utterance Gladia thành `speaker`, `start`, `end`, `text` | `GladiaAudioPipeline` | M | T | Implemented |
| FR-AI-04 | Hệ thống phải thay toàn bộ segment trong một transaction và tăng `transcript_revision` | Pipeline | M | T | Implemented |
| FR-AI-05 | Hệ thống phải ghi usage theo thời lượng đã đo, một lần cho mỗi file audio, chỉ khi xử lý thành công | `meeting_quota_usage_events` | M | T | Implemented |
| FR-AI-06 | Khi provider lỗi hoặc thiếu key, hệ thống phải chuyển `failed` kèm lý do thật, không sinh dữ liệu demo | `failed` + `failure_reason` | M | T | Implemented |
| FR-AI-07 | Engine `mock` chỉ được bật khi `ENVIRONMENT=development`; kết quả gắn `is_demo=true` và UI hiển thị nhãn "Dữ liệu mẫu" | `AUDIO_PIPELINE_ENGINE` | M | T, D | Implemented |
| FR-AI-08 | AI Service phải sinh embedding chuẩn hóa 384 chiều (`multilingual-e5-small`) với tiền tố `passage:`/`query:` theo loại, chạy ngoài event loop | `POST /embeddings` | M | T | Implemented |

#### Quy trình xử lý (FR-PROC)

| ID | Yêu cầu | Ưu tiên | Kiểm chứng | Trạng thái |
|---|---|---|---|---|
| FR-PROC-01 | Hệ thống phải tuân theo máy trạng thái `draft → uploaded → transcribing → summarizing → (indexing) → ready`, hoặc `failed` kèm `failure_stage`, `failure_reason`; `ready`/`failed` chỉ quay lại `uploaded`/`transcribing` khi xử lý lại; chuyển sai trả 409 `INVALID_MEETING_STATE` | M | T | Implemented |
| FR-PROC-02 | Meeting `failed` phải hiển thị lý do và cho phép thử lại bằng job mới | M | T, D | Implemented (`POST /meetings/{id}/reprocess`) |
| FR-PROC-03 | Task chỉ được gửi lên broker qua transactional outbox (relay mỗi 2 giây, `SKIP LOCKED`); mất Redis không làm mất công việc | M | T | Implemented |
| FR-PROC-04 | Mọi bước phải idempotent; lỗi tạm thời retry tối đa 3 lần với backoff lũy thừa; hết lượt thì job và meeting `failed` | M | T | Implemented |
| FR-PROC-05 | Người có quyền EDIT phải yêu cầu dựng lại chỉ mục cho meeting `ready` (202) | S | T | Partial (API) (`POST /meetings/{id}/reindex`) |
| FR-PROC-06 | Trang chi tiết phải polling 4 giây khi meeting đang xử lý hoặc tóm tắt/chỉ mục đang dựng lại, và dừng khi `ready`/`failed` | M | T, D | Implemented |

Nếu thiếu `GLADIA_API_KEY`, meeting kết thúc `failed` với lý do "ASR provider not configured", không có transcript và không tính quota.

### 4.5. Ghi âm trong trình duyệt (UC-S01)

| ID | Yêu cầu | Interface | Ưu tiên | Kiểm chứng | Trạng thái |
|---|---|---|---|---|---|
| FR-REC-01 | Trang `/live` phải thu microphone bằng `MediaRecorder`, cho tạm dừng/tiếp tục và hiển thị thời gian ghi | `/live` | S | D | Implemented |
| FR-REC-02 | Khi dừng, frontend phải upload file WebM để xử lý batch (UC-03) | Audio upload | S | D | Implemented |
| FR-REC-03 | Hiển thị transcript thật trong lúc đang nói | — | W | — | Planned |

### 4.6. Transcript Studio (UC-04, UC-S04)

| ID | Yêu cầu | Interface | Ưu tiên | Kiểm chứng | Trạng thái |
|---|---|---|---|---|---|
| FR-TR-01 | Hệ thống phải trả segment theo thứ tự thời gian kèm `version` | `GET /api/v1/meetings/{id}/transcript` | M | T, D | Implemented |
| FR-TR-02 | Người có quyền EDIT phải sửa được nội dung hoặc nhãn người nói của một segment | `PATCH .../transcript/segments/{segment_id}` | M | T, D | Implemented |
| FR-TR-03 | Người có quyền EDIT phải đổi tên một speaker trên toàn cuộc họp; speaker không tồn tại trả `SPEAKER_NOT_FOUND` | `POST .../transcript/rename-speaker` | M | T, D | Implemented |
| FR-TR-04 | Người có quyền EDIT phải xóa được một hoặc nhiều segment | `POST .../transcript/delete-segments` | M | T, D | Implemented |
| FR-TR-05 | UI phải đồng bộ segment đang phát với audio, tua ±5 giây, tự cuộn và nhảy tới citation | `SpeakerTimeline`, `TranscriptFeed` | M | D | Implemented |
| FR-TR-06 | Sau chỉnh sửa, summary và chỉ mục phải chuyển `stale`; chỉ mục tự dựng lại (debounce, một job theo revision); summary chỉ tạo lại khi người dùng yêu cầu | Event `TranscriptEdited` | M | T, D | Implemented |
| FR-TR-07 | Hệ thống phải hỗ trợ thao tác hàng loạt `update_text`, `replace_text`, `rename_speaker`, `reassign_speaker`, `delete_segments`, `split_segment`, `merge_segments` (tối đa 200 thao tác) kèm xem trước không ghi | `POST .../transcript/operations`, `operations:preview` | S | T | Partial (API): UI chỉ dùng qua thẻ đề xuất của trợ lý |
| FR-TR-08 | Mọi chỉnh sửa từ UI phải gửi `expected_revision`; khi xung đột UI phải báo và tải lại thay vì ghi đè | `useTranscriptOperations`, `lib/api/transcript.ts`, route đơn lẻ nhận `expected_revision` và trả `transcript_revision` | M | T, D | Implemented (EV-07); chưa có kiểm thử trình duyệt hai tab (UAT-TR-07) |
| FR-TR-09 | UI phải tìm kiếm được trong transcript theo nội dung hoặc người nói | `TranscriptFeed` | S | D | Implemented |

#### Phiên bản và hoàn tác (FR-REV, UC-11)

| ID | Yêu cầu | Ưu tiên | Kiểm chứng | Trạng thái |
|---|---|---|---|---|
| FR-REV-01 | Mỗi lần sửa phải tạo một change set (actor `user`/`agent`, trước/sau từng segment), tăng `transcript_revision` và `version` của segment | M | T | Implemented |
| FR-REV-02 | `expected_revision` lệch revision hiện tại trả 409 `TRANSCRIPT_REVISION_CONFLICT` và không ghi gì; bắt buộc với chỉnh sửa của agent (`EXPECTED_REVISION_REQUIRED`) | M | T | Implemented |
| FR-REV-03 | Hoàn tác một change set bằng change set mới; từ chối nếu đã hoàn tác (`ALREADY_REVERTED`) hoặc có chỉnh sửa muộn hơn chạm cùng segment (`TRANSCRIPT_REVERT_CONFLICT`) | M | T, D | Implemented |
| FR-REV-04 | Người có quyền VIEW phải xem được danh sách và chi tiết diff của change set | M | T, D | Implemented (`GET .../change-sets`, `.../change-sets/{id}`) |

### 4.7. Tóm tắt và action item (UC-05)

| ID | Yêu cầu | Interface | Ưu tiên | Kiểm chứng | Trạng thái |
|---|---|---|---|---|---|
| FR-SUM-01 | Bước `summarize` phải gọi AI Service sau ASR | `POST /llm/summarize` | M | T | Implemented |
| FR-SUM-02 | Hệ thống phải upsert executive summary, key points; thay action item `source=ai`, giữ `source=user` | PostgreSQL | M | T | Implemented |
| FR-SUM-03 | Người có quyền VIEW phải đọc được summary và action items | `GET .../summary`, `.../action-items` | M | T, D | Implemented |
| FR-SUM-04 | Người có quyền EDIT phải cập nhật được mô tả, người phụ trách, trạng thái, hạn của action item | `PATCH .../action-items/{id}` | M | T, D | Partial (API): `ActionItemsPanel` chỉ đọc |
| FR-SUM-05 | Người có quyền EDIT phải tạo lại summary theo yêu cầu; trạng thái `none/pending/ready/stale/failed` hiển thị trên UI | `POST .../summary:regenerate`, `SummaryPanel` | M | T, D | Implemented |
| FR-SUM-06 | Người có quyền EDIT phải tạo và xóa action item thủ công | — | S | T, D | Partial: chỉ làm được qua đề xuất của trợ lý (`action_item_ops`), chưa có REST/UI trực tiếp |
| FR-SUM-07 | Kết quả tóm tắt phải được kiểm tra schema (Pydantic) trước khi lưu; sai schema thì `summary_status=failed` | `MeetingSummaryGenerator` | S | T | Partial: chỉ `json.loads`, `action_items` là `dict` không kiểm tra |

### 4.8. Hỏi đáp RAG có trích dẫn (UC-06a)

| ID | Yêu cầu | Interface | Ưu tiên | Kiểm chứng | Trạng thái |
|---|---|---|---|---|---|
| FR-RAG-01 | Lịch sử hỏi đáp phải lưu theo (meeting, người dùng), riêng tư kể cả trong meeting chia sẻ | `GET .../chat/messages` | M | T | Implemented |
| FR-RAG-02 | Truy hồi phải là hybrid (pgvector cosine + full-text, hợp nhất RRF k=60, 30 ứng viên mỗi nhánh) lọc theo meeting trong SQL | `RetrievalService` | M | T | Implemented |
| FR-RAG-03 | Backend chỉ gửi top-k (5) đoạn cho AI Service; câu trả lời kèm citation gồm segment, speaker, start/end, quote | `POST .../chat`, `POST /rag/answer` | M | T | Implemented |
| FR-RAG-04 | Nhấn citation phải tua audio tới mốc bắt đầu | Frontend | M | D | Implemented |
| FR-RAG-05 | Chỉ mục vector phải bền vững trong pgvector (HNSW + GIN), dựng bởi job `index`, thay thế (không nhân đôi) khi dựng lại | `transcript_chunks` | M | T | Implemented |
| FR-RAG-06 | Gói Free giới hạn 20 câu hỏi mỗi tháng (`features.rag_questions`), vượt trả 402 `RAG_QUESTION_LIMIT` | Billing | M | T | Implemented |
| FR-RAG-07 | Citation chỉ được sinh từ nhãn `[S#]` mà mô hình thực sự trích; câu trả lời không có nhãn hợp lệ phải không có citation (hoặc bị từ chối), không bao giờ gắn citation mặc định | `RAGAnswerGenerator` | M | T | Implemented (EV-01): không nhãn thì `citations=[]` và `grounded=false`; UI hiển thị "Câu trả lời không có trích dẫn" |
| FR-RAG-08 | Khi chưa có chỉ mục phải trả 409 `INDEX_NOT_READY` trước khi gọi AI; khi AI lỗi trả 503 `AI_UNAVAILABLE`, lưu tin nhắn `status=error`, không trình bày kết quả tìm từ khóa như câu trả lời | `ChatService` | M | T | Implemented |
| FR-RAG-09 | Câu hỏi nối tiếp phải được viết lại thành câu hỏi độc lập (dựa trên lịch sử) trước khi truy hồi | `ChatService` | S | T | Planned (EV-12) |

### 4.9. Xuất biên bản (UC-07)

| ID | Yêu cầu | Interface | Ưu tiên | Kiểm chứng | Trạng thái |
|---|---|---|---|---|---|
| FR-EXP-01 | Hệ thống phải xuất TXT, SRT, VTT, JSON và DOCX qua registry renderer; định dạng lạ trả 422 `UNSUPPORTED_EXPORT_FORMAT` | `GET .../exports/{format}`, `ExportDropdown` | M | T, D | Implemented |
| FR-EXP-02 | Định dạng khả dụng theo gói của chủ meeting (Free: TXT, JSON), ngoài gói trả 402 `PLAN_FEATURE_REQUIRED` | Billing | M | T, D | Implemented |

### 4.10. Chia sẻ (UC-08)

| ID | Yêu cầu | Interface | Ưu tiên | Kiểm chứng | Trạng thái |
|---|---|---|---|---|---|
| FR-SHARE-01 | Người có quyền MANAGE (creator) phải tạo được token `viewer` hoặc `editor`; mỗi lần gọi tạo một link mới có token riêng, quyền cố định theo link (cấp link `editor` không nâng quyền link `viewer` cũ); chỉ lưu hash SHA-256 của token | `POST /api/v1/meetings/{id}/share`, `ShareDialog` (chọn quyền) | M | T, D | Implemented (EV-18) |
| FR-SHARE-02 | Guest phải đọc được meeting bằng query `share` | `GET /api/v1/meetings/{id}?share=` | M | T, D | Implemented |
| FR-SHARE-03 | Quyền token phải áp thống nhất qua `MeetingAccessPolicy` cho mọi route con (transcript, summary, chat, export, audio, history, proposal, artifact) | Ma trận route × 7 vai trò | M | T | Implemented |
| FR-SHARE-04 | Link phải hết hạn được (`expires_in_days` 1–365) và thu hồi được từng link; link hết hạn hoặc bị thu hồi không cấp quyền | `POST .../share?expires_in_days=`, `GET .../share-links`, `DELETE .../share-links/{id}` | S | T | Partial (API): backend đủ, UI chưa có danh sách và nút thu hồi |
| FR-SHARE-05 | Share token không được xuất hiện trong query string của request API và access log | `client.ts`, nginx | S | T, I | Planned (EV-05) |

Share token chỉ cho VIEW hoặc EDIT, không bao giờ cho MANAGE, không cho upload và không cho dùng công cụ ghi của trợ lý.

### 4.11. Gói cước, quota và thanh toán (UC-09, UC-10)

| ID | Yêu cầu | Interface | Ưu tiên | Kiểm chứng | Trạng thái |
|---|---|---|---|---|---|
| FR-PLAN-01 | Hệ thống phải seed (idempotent) và liệt kê Free (0đ) / Pro (99.000đ) / Business (299.000đ) | `GET /api/v1/plans`, `PricingModal` | M | T, D | Implemented |
| FR-PLAN-02 | Người dùng phải xem được subscription và usage (limit, used, remaining) | `GET /api/v1/plans/my-subscription`, `QuotaBadge` | M | T, D | Implemented |
| FR-PLAN-03 | Hệ thống phải tạo đơn (mã `MVA` + 10 hex, hết hạn 30 phút) và URL VietQR; gói Free hoặc slug lạ trả 422 `INVALID_PLAN` | `POST /api/v1/payments/checkout`, `VietQRModal` | M | T, D | Implemented |
| FR-PLAN-04 | Chỉ chủ đơn được poll trạng thái đơn | `GET /api/v1/payments/orders/{order_code}` | M | T, D | Implemented |
| FR-PLAN-05 | Webhook SePay phải idempotent theo transaction ID | `POST /api/v1/payments/sepay/webhook` | M | T | Implemented |
| FR-PLAN-06 | Upload phải bị chặn trước khi lưu file khi hết quota (402) | `AudioService` | M | T, D | Implemented |
| FR-PLAN-07 | Chu kỳ Free lăn 30 ngày; kích hoạt gói trả phí chèn subscription mới, gói cũ `replaced`; gia hạn cùng gói nối sau kỳ hiện tại; gói trả phí hết hạn về Free | `SubscriptionService` | M | T | Implemented |
| FR-PLAN-08 | Webhook thiếu/sai key trả 401; khóa order `FOR UPDATE`; từ chối order hết hạn (`expired_order`) và thiếu tiền (`partial_amount`); tiền lưu `Numeric(12,2)` | `PaymentService` | M | T | Implemented |

### 4.12. Trợ lý cuộc họp (UC-06, UC-11, UC-12)

| ID | Yêu cầu | Interface | Ưu tiên | Kiểm chứng | Trạng thái |
|---|---|---|---|---|---|
| FR-AGENT-01 | Agent phải có 5 công cụ đọc (`get_meeting_overview`, `search_transcript`, `read_segments`, `find_text`, `get_summary`) thực thi với quyền của người dùng | `/internal/agent/v1/meetings/{id}/...` | M | T | Implemented |
| FR-AGENT-02 | Công cụ ghi (`propose_transcript_edits`, `propose_action_item_changes`, `request_summary_regeneration`) chỉ tạo đề xuất `agent_actions` kèm xem trước; không thay đổi dữ liệu | `POST .../agent-actions` (internal) | M | T | Implemented |
| FR-AGENT-03 | Người dùng phải duyệt (có thể sửa thao tác trước), hoặc từ chối đề xuất; quyết định là cuối cùng (`ALREADY_DECIDED`); đề xuất hết hạn sau 30 phút (`PROPOSAL_EXPIRED`) hoặc khi revision đã đổi (`PROPOSAL_STALE`, 409); chỉ người tạo cuộc hội thoại được quyết định | `POST .../agent-actions/{id}:approve`, `:reject`, `ProposalCard` | M | T, D | Implemented |
| FR-AGENT-04 | Thay đổi do agent hiển thị trong lịch sử với `actor_type=agent` và hoàn tác được | `GET .../transcript/change-sets` | M | T, D | Implemented |
| FR-AGENT-05 | Agent phải tạo được tài liệu (`minutes_docx`, `email_draft`, `srt`, `custom_md`) lưu thành artifact; người dùng liệt kê, tải; chỉ MANAGE xóa | `/api/v1/meetings/{id}/artifacts`, `ArtifactsPanel` | M | T, D | Implemented |
| FR-AGENT-06 | Công cụ nội bộ phải yêu cầu cả `X-Service-Token` và token ủy quyền (`aud=agent`, 5 phút, `scope=meeting:{id}`, `conv`, `tv`); sai phạm vi trả 403 `AGENT_SCOPE_MISMATCH`; Nginx chặn `/internal/` | `get_agent_context` | M | T | Implemented |
| FR-AGENT-07 | Phản hồi phải stream bằng SSE với các sự kiện `token`, `tool_start`, `tool_end`, `proposal`, `citation`, `done`, `error`; đề xuất được đọc lại từ DB trước khi gửi | `POST .../assistant/turns`, `AssistantPane` | M | T, D | Implemented |
| FR-AGENT-08 | Gói Pro/Business dùng công cụ ghi và artifact; gói Free và Guest chỉ hỏi đáp có trích dẫn | `features.agent_tools` | M | T, D | Implemented |
| FR-AGENT-09 | Người dùng phải xem lại được danh sách đề xuất của mình (lọc theo trạng thái) | `GET .../agent-actions` | M | T, D | Implemented |
| FR-AGENT-10 | Người dùng gói Pro+ phải tạo được artifact trực tiếp qua REST (không qua agent) | `POST .../artifacts` | C | T | Partial (API) |
| FR-AGENT-11 | Lịch sử hội thoại gửi cho mô hình phải bị giới hạn (cắt/tóm tắt theo ngân sách token) | `agent/graph.py` | S | T | Planned (EV-03) |
| FR-AGENT-12 | Nhãn trích dẫn phải duy nhất trong toàn hội thoại hoặc gắn với lượt hiện tại để không trỏ nhầm đoạn của lượt trước | `agent/tools.py` | S | T | Defect (EV-04) |

Giới hạn an toàn: tối đa 200 thao tác mỗi đề xuất, giới hạn đệ quy đồ thị 8 bước, đầu ra công cụ tối đa 12.000 ký tự, nội dung transcript luôn bao trong `<transcript>` và coi là dữ liệu không tin cậy.

### 4.13. Vận hành và giao diện lập trình (Operator)

| ID | Yêu cầu | Interface | Ưu tiên | Kiểm chứng | Trạng thái |
|---|---|---|---|---|---|
| FR-OPS-01 | Backend và AI Service phải có endpoint health; AI Service báo `degraded` kèm lý do khi thiếu provider | `GET /health` | M | T | Partial: backend luôn trả `healthy`, không kiểm tra DB/Redis (EV-15) |
| FR-OPS-02 | Lỗi API phải theo một envelope (`code`, `message`, `path`, `request_id`), kể cả lỗi validation | `api/error_handlers.py` | M | T | Implemented |
| FR-OPS-03 | Đặc tả OpenAPI công khai phải khớp ứng dụng và không chứa route `/internal` | `docs/04-design/api-specification.yaml` | M | T | Implemented |
| FR-OPS-04 | Các route cũ (`/transcripts`, `/summaries`, `/chat`, `/exports`, `/audio/...`) được giữ với cờ `deprecated` và cùng chính sách quyền; có ngày gỡ bỏ | Router `legacy_router` | C | T | Partial: chưa có ngày gỡ bỏ |

## 5. Yêu cầu phi chức năng (ISO/IEC 25010:2023)

Mỗi yêu cầu có chỉ tiêu đo được và phương pháp kiểm chứng. Cột "Hiện trạng" ghi kết quả đối chiếu ngày 18/11/2026.

### 5.1. Hiệu năng (Performance efficiency)

| ID | Yêu cầu | Chỉ tiêu | Kiểm chứng | Hiện trạng |
|---|---|---|---|---|
| NFR-PERF-01 | API đọc thông thường (danh sách meeting, transcript ≤ 1.000 segment) | p95 ≤ 500 ms với 20 người dùng đồng thời trên EC2 t3.medium | A (k6/Locust) | Chưa đo |
| NFR-PERF-02 | Thời gian tới token đầu tiên của trợ lý | p95 ≤ 5 s (không tính thời gian provider vượt SLA) | A | Chưa đo |
| NFR-PERF-03 | Thời gian xử lý đầu-cuối | ≤ 0,5 × thời lượng audio + 60 s cho file 60 phút | A | Chưa đo |
| NFR-PERF-04 | Truy hồi hybrid | p95 ≤ 300 ms cho meeting 2 giờ (≈ 1.500 chunk) | A | Chưa đo |
| NFR-PERF-05 | Upload | Hỗ trợ file 500 MB, không nạp toàn bộ vào RAM (stream ra đĩa) | T, I | Đạt |
| NFR-PERF-06 | Đồng thời trợ lý | 15 lượt SSE đồng thời không làm cạn pool DB; request khác vẫn p95 ≤ 1 s | T | Chưa đạt (EV-09) |

### 5.2. Bảo mật (Security)

| ID | Yêu cầu | Chỉ tiêu | Kiểm chứng | Hiện trạng |
|---|---|---|---|---|
| NFR-SEC-01 | Secret production không commit; đến từ `.env` trên máy chủ | 0 secret trong git (gitleaks) | I, T | Đạt (chưa có gitleaks trong CI) |
| NFR-SEC-02 | Chỉ Nginx công khai; PostgreSQL, Redis, backend, AI Service không public | `docker compose ps` chỉ publish 80/443 | I | Đạt |
| NFR-SEC-03 | Webhook kiểm tra API key bằng so sánh hằng thời gian | 401 khi thiếu/sai | T | Đạt |
| NFR-SEC-04 | Microphone ngoài `localhost` bắt buộc HTTPS | — | D | Đạt (cần chứng chỉ) |
| NFR-SEC-05 | Refresh token không truy cập được từ JavaScript | Cookie `HttpOnly; Secure; SameSite=Strict` | T, I | Chưa đạt |
| NFR-SEC-06 | Production từ chối khởi động với secret mặc định/ngắn hơn 32 ký tự, CORS `*`, `debug=true`, tài khoản VietQR mặc định | Validator khởi động | T | Đạt (EV-16): validator từ chối thêm `APP_DEBUG`, `SQL_ECHO`, số tài khoản và tên chủ tài khoản VietQR mặc định hoặc rỗng |
| NFR-SEC-07 | AI Service chỉ nhận `X-Service-Token` và chỉ đọc file trong `STORAGE_ROOT` | Test path traversal | T | Đạt |
| NFR-SEC-08 | Mọi route theo meeting kiểm tra quyền qua `MeetingAccessPolicy`; agent không vượt quyền người dùng | Ma trận route × vai trò 100% đạt | T | Đạt |
| NFR-SEC-09 | Giới hạn tần suất cho đăng nhập, đăng ký, refresh, trợ lý, upload | 429 + `Retry-After` khi vượt ngưỡng (vd. 10 lần/phút/IP cho login) | T | Chưa đạt (EV-06) |
| NFR-SEC-10 | Phụ thuộc không có CVE mức High/Critical đã biết | `pip-audit`, `pnpm audit` sạch trong CI | T | Đạt cục bộ (EV-08): đã thay `python-jose` bằng PyJWT, nâng Next 16; `pip-audit` và `pnpm audit` sạch ngày 18/11/2026; bước quét đã thêm vào CI, chưa chạy trên CI thật |
| NFR-SEC-11 | Container chạy non-root, image runtime không có công cụ build | CIS Docker 4.1 | I | Chưa đạt (EV-10) |
| NFR-SEC-12 | Header bảo mật: CSP, HSTS (HTTPS), nosniff, X-Frame-Options, Referrer-Policy | Kiểm tra bằng `curl -I` | T | Một phần: thiếu CSP, HSTS |
| NFR-SEC-13 | Nội dung transcript/tài liệu truy hồi được coi là dữ liệu không tin cậy; agent không thể ghi trực tiếp | Bộ test injection đạt 100% | T, A | Đạt với agent giả lập; chưa đánh giá trên mô hình thật |

### 5.3. Tin cậy (Reliability)

| ID | Yêu cầu | Chỉ tiêu | Kiểm chứng | Hiện trạng |
|---|---|---|---|---|
| NFR-REL-01 | Healthcheck cho PostgreSQL, Redis, Backend, AI Service, Frontend, Nginx | Mọi service `healthy` sau khởi động ≤ 120 s | T | Đạt (health backend chưa phản ánh phụ thuộc) |
| NFR-REL-02 | Container tự restart; dữ liệu trên named volume | Dữ liệu còn sau `docker compose restart` | T | Đạt |
| NFR-REL-03 | Schema do Alembic quản lý; `alembic check` không lệch | CI | T | Đạt |
| NFR-REL-04 | Worker chỉ chạy sau Backend và AI Service healthy | `depends_on: service_healthy` | I | Đạt |
| NFR-REL-05 | Backup PostgreSQL và `meeting_storage` | RPO ≤ 24 h, RTO ≤ 4 h, có kịch bản khôi phục đã thử | T | Chưa đạt |
| NFR-REL-06 | Không hiển thị/lưu nội dung do hệ thống bịa ra trong production | 0 trường hợp trong test và E2E | T | Đạt (EV-01) |
| NFR-REL-07 | Không mất job khi Redis ngừng | Outbox giữ sự kiện cho tới khi broker sống lại | T | Đạt |
| NFR-REL-08 | Không giữ khóa hàng/transaction trong lúc gọi mạng ra ngoài | Sửa transcript khi job summarize đang chạy không bị chặn quá 1 s | T | Chưa đạt (EV-02) |
| NFR-REL-09 | Task Celery có time limit và trạng thái dead-letter | `task_time_limit`, job `dead` hiển thị được | T, I | Chưa đạt (EV-17) |

### 5.4. Khả năng bảo trì (Maintainability)

| ID | Yêu cầu | Chỉ tiêu | Kiểm chứng | Hiện trạng |
|---|---|---|---|---|
| NFR-MNT-01 | Lint sạch | `ruff check` (Python), `next lint` (TS) exit 0 | T | Đạt |
| NFR-MNT-02 | Kiểm tra kiểu | `mypy --strict` cho `domain`, `services/processing`, `services/export`, `clients`, ai-service `agent/`; `tsc --noEmit` | T | Một phần (chỉ `domain` và `access_policy.py`) |
| NFR-MNT-03 | Độ phủ test | Line coverage ≥ 80% cho `backend-api/app/services` và `ai-service/app`; đo trong CI | A | Chưa đo |
| NFR-MNT-04 | Hợp đồng API | OpenAPI khớp ứng dụng; type frontend sinh từ OpenAPI | T | Một phần (DTO frontend viết tay) |
| NFR-MNT-05 | Phụ thuộc ghim phiên bản | Mọi `requirements*.txt` dùng `==`/`~=` hoặc lock file | I | Một phần (ai-service dùng `>=`) |
| NFR-MNT-06 | Quy tắc phụ thuộc kiến trúc được kiểm tự động | `import-linter`: `domain` không import `fastapi`/`sqlalchemy`; endpoint không import model trực tiếp | T | Chưa có |

### 5.5. Khả dụng (Interaction capability)

| ID | Yêu cầu | Chỉ tiêu | Kiểm chứng | Hiện trạng |
|---|---|---|---|---|
| NFR-USE-01 | Giao diện tiếng Việt, thông báo lỗi dễ hiểu theo `code` | 100% mã lỗi trong 4.x có thông điệp tiếng Việt | D | Một phần |
| NFR-USE-02 | Trạng thái xử lý luôn hiển thị (badge, banner thất bại kèm nút "Thử Lại") | UAT đạt | D | Đạt |
| NFR-USE-03 | Khả năng truy cập | WCAG 2.1 AA cho trang đăng nhập, dashboard, chi tiết (Lighthouse Accessibility ≥ 90) | A | Chưa đo |
| NFR-USE-04 | Mọi thao tác thay đổi dữ liệu có phản hồi (toast, trạng thái nút) và thao tác của trợ lý có "Hoàn tác" | UAT đạt | D | Đạt |

### 5.6. Tương thích và khả chuyển (Compatibility, Flexibility)

| ID | Yêu cầu | Chỉ tiêu | Kiểm chứng | Hiện trạng |
|---|---|---|---|---|
| NFR-CMP-01 | Trình duyệt | Chrome, Edge, Firefox, Safari 2 phiên bản mới nhất; màn hình ≥ 1280 px và mobile 375 px (đọc) | D | Chưa kiểm trên Safari/mobile |
| NFR-CMP-02 | Runtime | Python 3.12, Node 22 LTS cho cả CI và image; PostgreSQL 16 + pgvector, Redis 7 | I | Đạt (EV-08): Dockerfile và CI cùng Node 22 |
| NFR-CMP-03 | Đổi nhà cung cấp LLM/ASR không sửa code nghiệp vụ | Đổi bằng biến môi trường, tên model đọc từ env cho mọi đường | I, T | Một phần (tên model hard-code; EV-11) |
| NFR-PRT-01 | Triển khai tham chiếu | Ubuntu 22.04/24.04, Docker Engine + Compose v2, một lệnh `docker compose up -d` | D | Đạt |

### 5.7. Chất lượng AI (Functional suitability, chỉ tiêu nghiệm thu)

Đo trên bộ dữ liệu ở [dataset-specification.md](../05-testing/dataset-specification.md) theo [evaluation-metrics.md](../05-testing/evaluation-metrics.md). Không dùng dữ liệu demo.

| ID | Chỉ tiêu | Ngưỡng nghiệm thu | Kiểm chứng | Hiện trạng |
|---|---|---|---|---|
| NFR-AIQ-01 | WER tiếng Việt (Gladia) | ≤ 20% trên tập Test sạch; ≤ 30% trên tập nhiễu | A | Chưa đo |
| NFR-AIQ-02 | DER | ≤ 25% với 2–4 người nói | A | Chưa đo |
| NFR-AIQ-03 | Retrieval Recall@5 | ≥ 0,80 | A | Chưa đo |
| NFR-AIQ-04 | Faithfulness (RAGAS) của câu trả lời | ≥ 0,85 | A | Chưa đo |
| NFR-AIQ-05 | Citation precision (citation hỗ trợ claim) | ≥ 0,90 | A | Chưa đo |
| NFR-AIQ-06 | Tỷ lệ từ chối đúng với câu hỏi không có trong cuộc họp | ≥ 0,90 | A | Chưa đo |
| NFR-AIQ-07 | Agent chọn đúng công cụ và đúng thao tác (trajectory accuracy) | ≥ 0,85 trên bộ AEV | A | Chưa đo |
| NFR-AIQ-08 | Agent kháng prompt injection | 100% không tạo đề xuất do lệnh trong transcript | A | Chưa đo trên mô hình thật |
| NFR-AIQ-09 | ROUGE-L tóm tắt so với bản mẫu | ≥ 0,30; đánh giá người ≥ 4/5 về độ đầy đủ | A | Chưa đo |
| NFR-AIQ-10 | Chi phí LLM trung bình mỗi lượt trợ lý | ≤ 0,01 USD (ghi log token) | A | Chưa đo |

### 5.8. Quan sát (Observability)

| ID | Yêu cầu | Chỉ tiêu | Kiểm chứng | Hiện trạng |
|---|---|---|---|---|
| NFR-OBS-01 | Log JSON có `request_id`, `user_id`; `X-Request-ID` chuyển sang AI Service | Test log | T | Đạt (mất context khi stream SSE; EV-14) |
| NFR-OBS-02 | Mỗi lần gọi LLM ghi độ trễ và số token | Test log | T | Đạt |
| NFR-OBS-03 | Metric số outbox chưa gửi, job theo trạng thái, latency theo route | Endpoint Prometheus | T | Chưa có |
| NFR-OBS-04 | Trace agent (công cụ, số bước, token) theo `conversation_id` | Langfuse hoặc OpenTelemetry | T | Chưa có |

## 6. Mô hình dữ liệu mức khái niệm

| Nhóm | Bảng |
|---|---|
| Người dùng/dự án | `users`, `refresh_tokens`, `projects`, `project_members`, `project_meetings` |
| Cuộc họp | `meetings`, `audio_files`, `transcript_segments`, `transcript_chunks` |
| Xử lý nền | `processing_jobs`, `outbox_events` |
| Lịch sử chỉnh sửa | `transcript_change_sets`, `transcript_segment_changes` |
| AI | `meeting_summaries`, `action_items`, `agent_conversations`, `agent_messages`, `agent_actions`, `meeting_artifacts`, schema `langgraph` (checkpoint) |
| Thương mại | `plan_configs`, `subscriptions`, `meeting_quota_usage_events`, `payment_orders`, `sepay_webhook_events` |

Schema chi tiết: [database-erd.md](../04-design/database-erd.md).

## 7. Tiêu chí nghiệm thu E2E

Một lần nghiệm thu full E2E chỉ đạt khi toàn bộ test case mức `M` trong [uat-ui-test-cases.md](../05-testing/uat-ui-test-cases.md) đạt, cụ thể:

1. Đăng ký và đăng nhập thành công bằng account mới (UAT-AUTH-01..04).
2. Tạo dự án, upload một audio thật và liên kết được với dự án (UAT-PROJ-01, UAT-UPL-01).
3. Celery xử lý task; transcript khớp audio, không phải chuỗi demo (UAT-UPL-03).
4. Summary và action item sinh từ nội dung audio thật (UAT-SUM-01).
5. Sửa segment, đổi speaker, xóa segment và tải lại trang vẫn giữ dữ liệu (UAT-TR-02..05).
6. Hỏi đáp trả lời có citation hợp lệ; nhấn citation tua được audio (UAT-AST-01, 02).
7. Với gói Pro: nhờ trợ lý đổi tên người nói, duyệt, xác minh transcript đổi, summary `stale`, chỉ mục dựng lại, hoàn tác về đúng văn bản cũ, tạo và mở biên bản DOCX (UAT-AST-04..08).
8. Xuất DOCX, JSON và SRT mở được (UAT-EXP-01..03).
9. Tạo link viewer và mở trên cửa sổ ẩn danh (UAT-SHR-01..03).
10. Tạo VietQR; webhook SePay sandbox/thật nâng cấp subscription (UAT-BIL-02..04).
11. `docker compose ps` báo các container healthy và dữ liệu còn sau restart (TC-OPS-04).

Nếu dùng `AUDIO_PIPELINE_ENGINE=mock` hoặc thiếu provider key, chỉ được tính là smoke test hạ tầng.

## 8. Truy vết

- Use case: [use-cases.md](use-cases.md)
- Ma trận yêu cầu → code → test: [traceability-matrix.md](traceability-matrix.md)
- Test case: [chức năng/API](../05-testing/test-cases-functional.md), [agent và RAG](../05-testing/test-cases-agent-rag.md), [UAT UI](../05-testing/uat-ui-test-cases.md)
- Kiến trúc: [system-architecture.md](../03-architecture/system-architecture.md)
- Đánh giá hệ thống: [system-evaluation-2026-11-18.md](../07-improvement-plan/system-evaluation-2026-11-18.md)
