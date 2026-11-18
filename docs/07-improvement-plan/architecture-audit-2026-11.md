# ĐÁNH GIÁ KIẾN TRÚC VÀ CHẤT LƯỢNG CODE

**Ngày:** 17/11/2026 — đối chiếu code trên nhánh `refactor/phase-1-security-and-processing` (commit `60b46f6`).
**Phạm vi:** `backend-api`, `ai-service`, `frontend`, Docker/Nginx/CI, tài liệu trong `docs/03-architecture` và `docs/07-improvement-plan`.
**Tài liệu tham chiếu:** FastAPI docs (dependencies with yield, 0.118+), SQLAlchemy 2.x async, Celery 5 best practices, LangGraph 1.x (Runtime/context), Next.js security advisories, OWASP ASVS 4.0 / API Security Top 10 (2023), 12-Factor App, Docker/CIS benchmark.

> Ngày 18/11/2026: các mục của tài liệu này đã được kiểm lại trên code và gộp vào [system-evaluation-2026-11-18.md](system-evaluation-2026-11-18.md) (mã EV-xx). Dùng tài liệu mới làm danh sách công việc.

---

## 1. Kết luận tổng quan

Dự án **đã đạt mức kiến trúc tốt so với chuẩn quốc tế cho quy mô một máy chủ**: phân lớp `endpoints → services → models`, domain error không phụ thuộc FastAPI, một seam phân quyền duy nhất (`MeetingAccessPolicy`), transactional outbox + job table thay cho "fire and forget", state machine cho xử lý, command layer có revision và optimistic concurrency cho transcript, Protocol + adapter cho AI client/ASR/LLM/embedding, composition root rõ ràng (`api/deps.py`, `workers/container.py`, lifespan của ai-service), Alembic, structlog có `request_id`, CI chạy PostgreSQL thật.

Không cần viết lại hay đổi kiến trúc. Những gì còn thiếu chủ yếu thuộc **vận hành production và độ bền khi có tải**: giữ khóa/kết nối DB quá lâu, phụ thuộc lỗi thời có CVE, container chạy root, rò rỉ share token qua log, thiếu rate limit. Phần SOLID/coupling chỉ có một số điểm trùng lặp và vi phạm nhỏ.

| Tiêu chí | Đánh giá | Ghi chú ngắn |
|---|---|---|
| Single Responsibility | Tốt | Vài file lớn còn gom nhiều việc (`deps.py`, `transcript_editor.py`, `page.tsx`) |
| Open/Closed | Tốt | Export registry, job handler map, Protocol adapter |
| Liskov / Interface Segregation | Tốt | Protocol nhỏ; `TurnContext.backend: Any` làm mất kiểm tra kiểu |
| Dependency Inversion | Khá | Service phụ thuộc trực tiếp `AsyncSession` và ORM model, `settings` global được đọc bên trong adapter |
| Coupling | Khá | Hai ngăn xếp LLM song song trong ai-service; Law of Demeter ở `quota_service.subscriptions` |
| Cohesion | Tốt | Module theo nghiệp vụ (`processing/`, `billing/`, `export/`) |
| Bảo mật | Khá | Nền tốt; còn `python-jose`, Next 14.2.7, token trong `localStorage`, share token trên URL, không rate limit |
| Vận hành / độ bền | Trung bình | Khóa hàng giữ qua lời gọi mạng, SSE giữ kết nối DB, Node 20 đã EOL, không giới hạn tài nguyên |

Mức độ ưu tiên: **P0** sửa trước khi demo/triển khai thật, **P1** nên làm trong vòng tiếp theo, **P2** cải tiến chất lượng.

---

## 2. P0 — Sửa trước khi chạy production

### P0-1. Pipeline giữ `SELECT ... FOR UPDATE` trên meeting trong suốt lời gọi AI

**Vị trí:** `backend-api/app/services/processing/pipeline.py` (`run_job` khóa meeting, sau đó `_summarize` gọi `ai_client.summarize`, `_index` gọi embedding, `_transcribe` gọi submit/poll Gladia).

**Vấn đề:** khóa hàng và transaction mở trong suốt lời gọi LLM (có thể 30–60 giây). Trong thời gian đó `TranscriptEditor.apply` (cũng khóa meeting `FOR UPDATE`) của người dùng bị treo, đề xuất của agent bị treo, và một kết nối pool bị chiếm. Đây là anti-pattern "giữ khóa qua I/O mạng" (xem tài liệu PostgreSQL về explicit locking và hướng dẫn SQLAlchemy "keep transactions short").

**Cách sửa:** tách mỗi bước thành 3 pha:
1. Transaction ngắn: khóa, kiểm tra trạng thái, đọc snapshot (segment + `transcript_revision`), đánh dấu job `running`, commit.
2. Gọi AI ngoài transaction.
3. Transaction ngắn: khóa lại, nếu `transcript_revision` đã đổi thì bỏ kết quả và để event `TranscriptEdited` xếp job mới; ngược lại ghi kết quả, `_finish_if_complete`, commit.

`MeetingProcessingPipeline` cần nhận `async_sessionmaker` (hoặc một `UnitOfWork` nhỏ) thay vì một `AsyncSession` để mở được nhiều transaction. Test hiện có vẫn giữ được vì giao diện `run_job(job_id) -> StepOutcome` không đổi.

### P0-2. SSE của trợ lý giữ phiên DB của request trong suốt lượt trả lời

**Vị trí:** `api/v1/endpoints/assistant.py` trả `StreamingResponse(service.run_turn(...))`; `AssistantService` dùng session của request khi stream.

**Vấn đề:** từ FastAPI 0.118 phần exit của dependency `yield` chạy **sau khi response gửi xong** (tài liệu FastAPI, "Dependencies with yield and StreamingResponse"). Với FastAPI 0.163 đang dùng, mỗi lượt agent giữ một kết nối DB cho tới khi stream kết thúc, trong khi chính agent lại gọi ngược `/internal/agent/v1` cần thêm kết nối. Engine không đặt `pool_size`/`max_overflow` (mặc định 5 + 10 cho mỗi worker uvicorn), nên khoảng 15 lượt trợ lý đồng thời trên một worker là đủ làm cạn pool và các request khác treo tới `pool_timeout`.

**Cách sửa:**
- Đóng session của request sau `prepare_turn` (dùng `Depends(..., scope="function")` cho phiên dùng trong pre-check, hoặc `session.close()` như ví dụ chính thức).
- Trong `run_turn`, mở session ngắn từ `async_session_factory` chỉ khi cần (đọc proposal, ghi tin nhắn assistant cuối lượt) và commit ngay.
- Cấu hình pool tường minh trong `core/database.py` (`pool_size`, `max_overflow`, `pool_timeout`, `pool_recycle`) qua `Settings`.

### P0-3. Thư viện JWT không còn bảo trì

**Vị trí:** `backend-api/app/core/security.py` (`from jose import JWTError, jwt`), `requirements.txt` (`python-jose`).

**Vấn đề:** `python-jose` gần như ngừng bảo trì, từng có CVE (algorithm confusion, DoS qua JWE). Tài liệu FastAPI đã chuyển sang PyJWT.

**Cách sửa:** thay bằng `PyJWT` (`jwt.encode/decode`, bắt `jwt.InvalidTokenError`), truyền `algorithms=[settings.algorithm]`, bật kiểm tra `aud` cho token agent (`audience="agent"`) và `require=["exp","sub","type"]`. Phạm vi thay đổi chỉ trong `core/security.py` và test token.

### P0-4. Next.js 14.2.7 có lỗ hổng đã công bố, Node 20 đã hết hỗ trợ

**Vị trí:** `frontend/package.json` (`next 14.2.7`, `eslint 8`), `frontend/Dockerfile` (`node:20-alpine`), CI dùng Node 22.

**Vấn đề:**
- Next 14.2.7 nằm trong dải bị ảnh hưởng của nhiều advisory (ví dụ CVE-2025-29927 bỏ qua middleware, các lỗi cache poisoning/DoS của image optimizer). Hiện chưa có `middleware.ts` nên CVE-2025-29927 chưa bị khai thác trực tiếp, nhưng mọi bản vá khác vẫn thiếu.
- Node 20 hết hỗ trợ (EOL) tháng 4/2026. Image production và CI đang khác phiên bản (20 vs 22), vi phạm nguyên tắc dev/prod parity của 12-Factor.
- ESLint 8 đã EOL; `next lint` bị loại bỏ ở Next 15+.

**Cách sửa:** tối thiểu nâng lên bản vá cuối của dòng 14.2.x; tốt hơn lên Next 15/16 + React 19 (đọc migration guide trước). Đổi Dockerfile sang `node:22-alpine` (LTS), ESLint 9 flat config hoặc gọi `eslint` trực tiếp. Bật `pnpm audit` trong CI.

### P0-5. Share token nằm trên query string và bị ghi vào access log

**Vị trí:** `frontend/src/lib/api/client.ts` (`withShareToken` thêm `?share=`), `api/deps.py` (`Query(alias="share")`), `nginx/nginx.conf` dùng log mặc định (ghi cả query string).

**Vấn đề:** token chia sẻ là bearer secret. Đặt trên URL làm nó lọt vào access log của nginx/uvicorn, lịch sử trình duyệt và header `Referer` khi trang tải tài nguyên ngoài (OWASP: "Information exposure through query strings in URL"). Thêm vào đó chưa có thời hạn và thu hồi (đã ghi trong implementation-status).

**Cách sửa:**
- Gửi token qua header `X-Share-Token` cho mọi lời gọi API; chỉ giữ `?share=` ở URL trang người dùng mở, rồi frontend đọc và chuyển sang header.
- Cho audio dùng signed URL đã có (không cần share token trên URL).
- Định nghĩa `log_format` ở nginx loại bỏ query string, hoặc mask `share=`.
- Thêm `share_expires_at` và endpoint thu hồi (rotate token).

### P0-6. Container chạy bằng root và chứa công cụ build

**Vị trí:** cả ba `Dockerfile`.

**Vấn đề:** không có `USER`, image production còn `build-essential`; `alembic upgrade head` chạy trong `CMD` của mọi container dùng image backend (`backend-api` với 2 worker uvicorn). CIS Docker Benchmark 4.1 yêu cầu non-root user.

**Cách sửa:**
- Multi-stage build cho Python: stage build cài wheel, stage runtime chỉ có `ffmpeg`, `curl` và virtualenv; thêm `USER app` (UID cố định, quyền ghi trên volume storage).
- Frontend: `USER node`.
- Chạy migration bằng một service one-shot `migrate` (`depends_on: condition: service_completed_successfully`) thay vì trong `CMD`.
- Thêm `deploy.resources.limits` (đặc biệt ai-service với torch) và `restart: unless-stopped`.

### P0-7. Không có rate limiting

**Vị trí:** toàn bộ `/api/v1`, đặc biệt `auth/login`, `auth/register`, `auth/refresh`, `assistant/turns`, upload, webhook thanh toán.

**Vấn đề:** OWASP API4:2023 (Unrestricted Resource Consumption). Đăng nhập bị brute-force được; mỗi lượt trợ lý tốn tiền LLM.

**Cách sửa:** `limit_req_zone` ở nginx cho `/api/v1/auth/` và `/api/v1/meetings/*/assistant/` (lớp thô), cộng giới hạn theo user trong backend bằng Redis (token bucket) cho các thao tác tốn chi phí. Trả `429` với `Retry-After` qua error envelope hiện có.

---

## 3. P1 — Độ bền, bảo mật, thiết kế

### P1-1. Hai ngăn xếp LLM song song trong ai-service

**Vị trí:** `ai-service/app/agent/llm.py` (`ChatOpenAI`, model lấy từ `ai_settings.llm_model_name`) và `ai-service/app/rag/llm_client.py` (`OpenAICompatibleLLMClient` tự viết bằng httpx, **tên model hard-code** `gemini-2.0-flash` / `gpt-4o-mini`).

**Vấn đề:** trùng lặp (DRY), hai cách cấu hình model, hai cách log token, hai chính sách retry/timeout. Đổi model ở `.env` chỉ ảnh hưởng agent, không ảnh hưởng tóm tắt và Q&A. Adapter đọc `ai_settings` toàn cục bên trong (vi phạm DIP, khó test).

**Cách sửa:** một factory duy nhất `build_chat_model(settings)` trả `BaseChatModel`; `MeetingSummaryGenerator` và `RAGAnswerGenerator` dùng `ainvoke` (structured output cho tóm tắt qua `with_structured_output`). Xóa `OpenAICompatibleLLMClient` hoặc giữ nó làm adapter mỏng nhận `model`, `api_key`, `base_url` qua constructor. Tên model từ env cho mọi đường.

### P1-2. Context theo lượt truyền qua `config["configurable"]`

**Vị trí:** `ai-service/app/agent/tools.py` (`turn_context(config)`), `agent/state.py` (`TurnContext`, `backend: Any`).

**Vấn đề:** LangGraph 1.x có `context_schema` và `Runtime` để inject phụ thuộc bất biến theo lượt (`graph.astream(..., context=TurnContext(...))`, tool nhận `runtime: ToolRuntime[TurnContext]`). Dùng `configurable` cho object có trạng thái làm mất kiểm tra kiểu và trộn cấu hình với dependency. `TurnContext` vừa là dependency vừa là nơi gom output (`sources`, `proposals`, `tool_calls`), tức hai trách nhiệm.

**Cách sửa:** khai báo `context_schema=TurnDeps` (dataclass frozen: backend client có kiểu `BackendToolClient`, meeting_id, conversation_id, base_revision). Output (nguồn trích dẫn, proposal) đưa vào state hoặc phát qua `stream_mode="custom"` (`get_stream_writer()`), để runner không phải đọc biến dùng chung.

### P1-3. Middleware ghi log và SSE

**Vị trí:** `backend-api/app/main.py` (`RequestIdMiddleware(BaseHTTPMiddleware)` gọi `clear_contextvars()` trong `finally` ngay khi `call_next` trả về), `ai-service/app/main.py` (`@app.middleware("http")`).

**Vấn đề:** với `StreamingResponse`, `call_next` trả về trước khi body được stream, nên log trong lúc stream mất `request_id`/`user_id`. `BaseHTTPMiddleware` cũng có hạn chế đã biết về contextvars và hiệu năng với streaming (Starlette docs).

**Cách sửa:** viết middleware ASGI thuần (bind contextvars trong `__call__`, thêm header trong `send` wrapper khi gặp `http.response.start`), hoặc dùng `asgi-correlation-id`. Không xóa contextvars cho tới khi `http.response.body` cuối (`more_body=False`) đã gửi.

### P1-4. `debug=True` mặc định, production không bắt buộc tắt

**Vị trí:** `backend-api/app/core/config.py` (`debug: bool = True`, dùng làm `echo=settings.debug` cho engine).

**Vấn đề:** nếu thiếu `APP_DEBUG=false`, production ghi toàn bộ SQL kèm tham số ra log (lộ dữ liệu người dùng). Compose prod đang đặt đúng, nhưng validator không bảo vệ.

**Cách sửa:** mặc định `False`; `validate_production_secrets` từ chối `debug=True` khi `environment=production`. Tách `sql_echo` khỏi `debug`. Đổi `environment: str` thành `Literal["development","test","production"]`.

### P1-5. Mặc định VietQR giả và cấu hình thừa cho từng container

**Vị trí:** `config.py` (`sepay_account_number="0987654321"`, `"DEMO ACCOUNT HOLDER"`), `docker-compose.prod.yml`.

**Vấn đề:**
- Production có thể hiển thị QR chuyển tiền vào số tài khoản mặc định nếu quên cấu hình. Compose prod còn đặt default `0987654321`.
- `celery-beat` và `celery-worker` nhận `SECRET_KEY`, `SEPAY_WEBHOOK_API_KEY` chỉ để vượt validator; ai-service nhận `DATABASE_URL` và `REDIS_URL` không dùng. Vi phạm least privilege.

**Cách sửa:** đưa số tài khoản vào danh sách bắt buộc của validator production. Tách `Settings` thành nhóm (`ApiSettings`, `WorkerSettings`, `BillingSettings`) hoặc validator theo vai trò (`PROCESS_ROLE=api|worker|beat`) để mỗi container chỉ nhận secret cần thiết.

### P1-6. Một user PostgreSQL superuser cho mọi service

**Vị trí:** `docker-compose.prod.yml` (`postgres` user dùng cho backend, worker và checkpointer `langgraph`).

**Cách sửa:** tạo role riêng: `app_rw` (schema `public`), `agent_checkpoint` (chỉ schema `langgraph`), role migration riêng có quyền DDL. Đặt mật khẩu cho Redis (`requirepass`) và không publish cổng.

### P1-7. Celery: kết quả không dùng nhưng vẫn ghi, thiếu time limit và dead-letter

**Vị trí:** `backend-api/app/workers/celery_app.py`.

**Cách sửa:** `task_ignore_result=True` (hoặc bỏ `backend`), `task_time_limit`/`task_soft_time_limit` cho `run_processing_job`, `broker_transport_options={"visibility_timeout": ...}` lớn hơn time limit (bắt buộc khi dùng Redis + `acks_late`), và một bảng/trạng thái "dead" cho job thất bại vĩnh viễn kèm endpoint admin để chạy lại. Beat 2 giây nên có `expires` để không dồn task khi worker chết.

### P1-8. Health check chưa phản ánh phụ thuộc

**Vị trí:** `/health` của backend luôn trả `healthy`; ai-service không kiểm tra checkpointer.

**Cách sửa:** tách `GET /health/live` (process sống) và `GET /health/ready` (ping DB với `SELECT 1`, Redis `PING`, ai-service). Compose dùng `ready` cho `depends_on`.

### P1-9. Token lưu trong `localStorage`

**Vị trí:** `frontend/src/lib/api/client.ts`, `auth-context.tsx`.

**Vấn đề:** bất kỳ XSS nào cũng lấy được refresh token 30 ngày (OWASP ASVS V3). Hiện có rotation + reuse detection nên rủi ro giảm, nhưng chưa loại bỏ.

**Cách sửa:** refresh token chuyển sang cookie `HttpOnly; Secure; SameSite=Strict; Path=/api/v1/auth`, access token giữ trong bộ nhớ. Thêm Content-Security-Policy ở nginx (hiện chỉ có nosniff, X-Frame-Options, Referrer-Policy) và `Strict-Transport-Security` trong cấu hình HTTPS.

### P1-10. Không có giới hạn đồng thời cho model embedding

**Vị trí:** `ai-service/app/routers/embeddings.py` chạy `embedder.encode` trong thread pool mặc định của anyio (40 luồng).

**Vấn đề:** nhiều request đồng thời cùng encode trên CPU làm tranh chấp, tăng latency của cả `/agent/turn` (cùng process, 1 worker).

**Cách sửa:** `anyio.CapacityLimiter(1..2)` riêng cho encode, đặt `torch.set_num_threads` theo số core; về lâu dài cân nhắc tách embedding ra process riêng hoặc dùng ONNX/`fastembed` để bỏ torch (image nhẹ hơn nhiều GB).

### P1-11. Phụ thuộc ai-service không ghim phiên bản

**Vị trí:** `ai-service/requirements.txt` (`>=`), có cả `pytest` trong runtime.

**Cách sửa:** ghim như backend (`~=`) hoặc dùng lock file (`uv lock` / `pip-compile`), tách `requirements-dev.txt`. Bản build lại có thể kéo LangGraph/LangChain major mới làm hỏng agent.

---

## 4. P2 — Chất lượng code, SOLID, cohesion

### P2-1. Service phụ thuộc trực tiếp ORM và `AsyncSession`

Service (ví dụ `pipeline.py`, `assistant_service.py`, `project_service.py`) vừa chứa nghiệp vụ vừa viết truy vấn SQLAlchemy. Đây là kiểu "Transaction Script + Active Record" chấp nhận được với quy mô hiện tại và đã được ghi là quyết định trong `system-architecture.md`, **không cần thêm Repository cho mọi bảng**. Chỉ nên tách ở các chỗ có giá trị test thật:
- Truy vấn dùng chung lặp lại (`_load_segments` xuất hiện ở pipeline, export loader, agent tools) → một module `transcript_queries` hoặc `TranscriptReader`.
- `quota_service.subscriptions.get_current(...)` trong pipeline (vi phạm Law of Demeter) → thêm `QuotaService.plan_for(user_id)` hoặc `max_duration_seconds(user_id)`.
- Kết quả `ai_client.summarize` là `dict` không kiểu; pipeline phải `result.get(...)` → trả DTO `SummaryResult` (Pydantic/dataclass) từ `AIServiceClient`.

### P2-2. Composition root `api/deps.py` (335 dòng)

Gom xác thực, actor, policy và wiring của hơn 20 service. Tách thành `api/deps/auth.py` (user, actor, policy, `meeting_for`) và `api/deps/services.py` (factory service). Không đổi hành vi.

### P2-3. Tách `TranscriptEditor` (478 dòng)

`TranscriptPlanner` đã thuần. Phần còn lại gồm lock + revision, áp dụng thao tác, ghi change set, revert, parking `sequence_order`. Nên tách `ChangeSetRecorder` (ghi/đọc change set, tính phép nghịch đảo) khỏi `TranscriptEditor` (điều phối). Giao diện `apply/preview/revert` giữ nguyên.

### P2-4. Đường cũ và route deprecated

Có 5 route `deprecated=True` cùng `POST /meetings/{id}/chat` song song với `assistant/turns`; frontend còn regex `MEETING_SCOPED_PATH` cho `/transcripts|/summaries|/chat|/exports|/audio`. Đặt ngày gỡ bỏ, chuyển frontend sang route lồng nhau, sau đó xóa alias và regex (giảm bề mặt tấn công và code phân quyền phải test).

### P2-5. `ChatService` và `AssistantService` chồng chéo

`AssistantService` dùng `ChatService` cho cả Q&A, lưu hội thoại và kiểm tra quota; `ChatService` cũng là backend của endpoint chat cũ. Sau khi gỡ endpoint cũ (P2-4), gộp thành `ConversationStore` (lưu/đọc hội thoại) và `CitedAnswerService` (RAG Q&A), để `AssistantService` chỉ điều phối hai đường Free/agent.

### P2-6. Frontend

- Toàn bộ trang là `"use client"`: App Router đang dùng như SPA. Chấp nhận được, nhưng nên có `middleware.ts` (sau khi nâng Next) chuyển hướng trang cần đăng nhập, và dùng Server Component cho phần tĩnh (layout, pricing).
- `src/app/page.tsx` (365 dòng) trộn danh sách, bộ lọc và modal upload → tách `UploadMeetingDialog`, `MeetingList`, `MeetingFilters`; logic lọc thành hàm thuần có test.
- DTO viết tay trong `src/types/api.ts` dễ lệch với backend. Đã có `api-specification.yaml` sinh tự động → dùng `openapi-typescript` sinh type và kiểm tra trong CI (đổi spec mà quên frontend sẽ fail build).
- Chuỗi tiếng Việt hard-code rải rác trong component và API client → gom vào một module message (chưa cần i18n đầy đủ).
- Chỉ có 12 unit test cho hàm thuần; thêm test cho hook quan trọng (`useAssistant` parse SSE, `useTranscriptOperations` xử lý 409) bằng Vitest + Testing Library, và 2–3 kịch bản Playwright (đăng nhập → upload → xem transcript → hỏi trợ lý).

### P2-7. Quan sát hệ thống

Đã có log JSON + `request_id`. Bổ sung theo chuẩn OpenTelemetry: trace xuyên backend → worker → ai-service → LLM (hoặc Langfuse cho phần LLM, đã ghi là tùy chọn), metric Prometheus cơ bản (latency theo route, số job theo trạng thái, độ dài hàng đợi outbox, token/chi phí LLM). Nếu chỉ chọn một việc: metric "số outbox chưa gửi" và "job failed theo kind", vì đó là hai tín hiệu hỏng pipeline.

### P2-8. Kiểm tra kiểu

`mypy --strict` mới chạy cho `app/domain` và `access_policy.py`. Mở rộng dần theo thư mục (`services/processing`, `services/export`, `clients`), và chạy `mypy` cho ai-service (`agent/`). `TurnContext.backend: Any` là chỗ đầu tiên nên sửa.

---

## 5. Những điểm đã đạt chuẩn, không nên thay đổi

- Transactional outbox + `FOR UPDATE SKIP LOCKED` + job idempotent: đúng mẫu "Transactional Outbox" (microservices.io) cho bài toán không mất việc khi Redis lỗi.
- Một seam phân quyền dùng chung cho REST, worker và agent; token ủy quyền cho agent có `aud`, `scope`, thời hạn 5 phút, không lọt vào state của model.
- Proposal của agent được đọc lại từ DB trước khi gửi cho client, edit phải qua người dùng duyệt: đúng nguyên tắc human-in-the-loop và chống prompt injection ở tầng ghi.
- Optimistic concurrency bằng `expected_revision` + change set có revert.
- Lifespan thay cho `on_event`, `Annotated[..., Depends()]`, Pydantic v2 settings có validator production.
- Hybrid retrieval pgvector + tsvector hợp nhất bằng RRF trong một câu SQL, lọc theo meeting.
- Contract test OpenAPI (`test_openapi_contract.py`) chống lệch tài liệu.

---

## 6. Lộ trình đề xuất

| Đợt | Hạng mục | Ước lượng |
|---|---|---|
| 1 (trước demo/triển khai) | P0-1, P0-2, P0-3, P0-4, P0-6, P1-4 | 3–4 ngày |
| 2 | P0-5, P0-7, P1-1, P1-3, P1-5, P1-7, P1-8, P1-11 | 4–5 ngày |
| 3 | P1-2, P1-6, P1-9, P1-10 | 3 ngày |
| 4 (chất lượng) | P2-1 … P2-8 | làm dần, mỗi mục 0,5–1 ngày |

Mỗi hạng mục cần kèm test hồi quy: P0-1 (sửa transcript trong khi job summarize đang chạy không bị chặn, kết quả cũ bị bỏ khi revision đổi), P0-2 (nhiều lượt SSE đồng thời không làm cạn pool), P0-5 (không request API nào chứa `share=`), P0-7 (vượt ngưỡng trả 429).

---

## 7. Cấu trúc thư mục

Tổng thể: monorepo ba service (`backend-api`, `ai-service`, `frontend`) + hạ tầng (`nginx`, compose) + `docs` là cách chia phổ biến và hợp lý cho quy mô này. Các điểm cần chỉnh:

### 7.1. Thiếu `.dockerignore` ở cả ba service (P0) — đã sửa 17/11/2026

Cả ba `Dockerfile` dùng `COPY . .` nhưng không có `.dockerignore`.
- `frontend`: stage `builder` chép `node_modules` cài trên macOS đè lên `node_modules` vừa cài trong Alpine, có thể làm hỏng binary native (SWC, sharp) và chép cả `.env.local`, `tsconfig.tsbuildinfo`, `.next`.
- `backend-api`, `ai-service`: chép `tests/`, `__pycache__`, `.pytest_cache`, `.ruff_cache`, `.env` cục bộ (nếu có) vào image production.

Thêm `.dockerignore` cho mỗi service (`node_modules`, `.next`, `.env*`, `tests`, `**/__pycache__`, `.pytest_cache`, `.ruff_cache`, `.mypy_cache`, `research`).

### 7.2. Thư mục gốc và `docs/` — đã sửa 17/11/2026, trừ việc gom `nginx/` và compose vào `deploy/`

| Hiện tại | Đề xuất |
|---|---|
| `NguyenPhuongLinh_PGNV_ĐATN.xlsx` (885 KB, có tên cá nhân) ở gốc và đã commit | Chuyển vào `docs/00-administrative/` hoặc bỏ khỏi git; tên file không dấu |
| `de-xuat-de-tai-...md`, `ke-hoach-nuoc-rut-...md`, `bien-ban-hop-...md` ở gốc | Chuyển vào `docs/00-administrative/` (hai file đầu đã có bản trong đó, cần gộp để tránh lệch nội dung) |
| `docs/bao-cao-tien-do-*.md`, `docs/huong-dan-thuyet-trinh-...md` nằm lẻ | `docs/00-administrative/` |
| `docs/deployment/`, `docs/diagrams/` không đánh số | `docs/08-deployment/`; `diagrams/` thành `docs/assets/diagrams/` |
| Notebook, JSON output, file wav trong `docs/02-research-tech/` | Chuyển sang `research/` ở gốc (notebook + dữ liệu thử), `docs` chỉ giữ markdown kết luận |
| `docs/04-design/migration-*-techtack-*.md` (lịch sử chuyển dự án) | `docs/99-archive/` |
| `nginx/` + `docker-compose.prod.yml` | Có thể gom vào `deploy/` (`deploy/nginx`, `deploy/compose.prod.yml`); không bắt buộc |

### 7.3. backend-api

Đang chia theo **lớp kỹ thuật** (`models/`, `schemas/`, `services/`, `api/v1/endpoints/`): một tính năng nằm rải ở bốn thư mục. Với khoảng 15 nhóm nghiệp vụ thì vẫn chấp nhận được, nhưng `services/` đang **không nhất quán**: `billing/`, `export/`, `processing/` là package, còn 22 file khác nằm phẳng.

Đề xuất mức trung bình (không đổi kiến trúc, chỉ gom nhóm trong `services/`):

```
services/
  access_policy.py, event_bus.py          # dùng chung
  assistant/   assistant_service, chat_service, agent_actions, agent_tools, artifact_service
  audio/       audio_service, audio_probe, audio_validation, storage_service
  transcript/  transcript_service, transcript_editor, transcript_ops
  retrieval/   retrieval_service, chunking
  identity/    auth_service, user_service
  meeting_service.py, project_service.py, summary_service.py
  billing/ export/ processing/            # giữ nguyên
```

Mức đầy đủ là chia theo **module nghiệp vụ** (mỗi module có `router.py`, `schemas.py`, `models.py`, `service.py`), như hướng dẫn "FastAPI best practices" phổ biến (zhanymkanov) và Netflix Dispatch. Không khuyến nghị làm ngay trong giai đoạn đồ án vì phải sửa toàn bộ import, migration autogenerate và tài liệu chương 3–4, lợi ích chưa tương xứng.

Điểm nhỏ: `schemas/transcript_ops.py` và `services/transcript_ops.py` trùng tên gây nhầm; `clients/ai_service_client.py` chứa cả `AgentStreamClient` nên tách thành `clients/agent_stream.py`.

### 7.4. ai-service

- `rag/` đang chứa cả `llm_client.py` và `MeetingSummaryGenerator` (tóm tắt không phải RAG). Đổi thành `llm/` (client/factory) và `generation/` (summary, answer); `rag/` chỉ còn embedding nếu cần.
- `research/` (VAD thử nghiệm) nằm trong service và bị đóng gói vào image. Chuyển ra `research/` ở gốc repo cùng notebook ở mục 7.2.
- `pipelines/` chỉ chứa adapter ASR, nên đổi tên `asr/` cho đúng nghĩa.

### 7.5. frontend

Cấu trúc `app/`, `components/<domain>/`, `hooks/`, `lib/api/`, `types/` là chuẩn Next.js. Cần chỉnh:
- `lib/` trộn API client, React context (`auth-context.tsx`, `share-token.tsx`) và tiện ích nghiệp vụ. Chuyển context sang `components/providers/` (đã có thư mục này).
- `hooks/` phẳng cho mọi tính năng. Khi số hook tăng, nhóm theo tính năng: `features/meeting/{components,hooks,api}`, `features/billing/...`.
- Chỉ có route group `(auth)`. Thêm group `(app)` với `layout.tsx` chung (header, kiểm tra đăng nhập) cho `/`, `/meetings`, `/live`, `/settings`, thay cho việc mỗi trang tự kiểm tra.
