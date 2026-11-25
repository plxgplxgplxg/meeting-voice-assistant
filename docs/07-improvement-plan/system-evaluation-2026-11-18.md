# ĐÁNH GIÁ HỆ THỐNG VÀ YÊU CẦU SỬA ĐỔI

| Thuộc tính | Giá trị |
|---|---|
| Ngày | 18/11/2026 |
| Đối chiếu | Nhánh `refactor/phase-1-security-and-processing`, commit `60b46f6` (cộng thay đổi tài liệu chưa commit) |
| Người nhận | Agent lập trình thực hiện sửa đổi |
| Chuẩn đánh giá | ISO/IEC 25010:2023, ISO/IEC/IEEE 29148, OWASP ASVS 4.0.3, OWASP API Security Top 10 (2023), OWASP Top 10 for LLM Applications (2025), 12-Factor App, CIS Docker Benchmark; nguyên tắc SOLID, package principles (Martin), mẫu agent LangGraph và kỹ thuật RAG nâng cao |
| Tài liệu đi kèm | [SRS 3.1](../01-requirements/srs.md), [RTM](../01-requirements/traceability-matrix.md), [test case chức năng](../05-testing/test-cases-functional.md), [test case agent/RAG](../05-testing/test-cases-agent-rag.md), [UAT UI](../05-testing/uat-ui-test-cases.md), [architecture-audit-2026-11.md](architecture-audit-2026-11.md) (bản audit chi tiết ngày 17/11, các mục vẫn còn hiệu lực được gộp vào đây) |

---

## 0. Hướng dẫn cho agent thực hiện

Đọc toàn bộ mục 0–3 trước khi sửa code. Mỗi hạng mục `EV-xx` ở mục 4 là một đơn vị công việc độc lập, có vị trí code, thay đổi cần làm, tiêu chí chấp nhận (gắn với ID test case) và tài liệu phải cập nhật.

### 0.1. Quy tắc bắt buộc

1. Không đổi kiến trúc tổng thể (monorepo 3 service, backend sở hữu dữ liệu và phân quyền, ai-service không ghi DB nghiệp vụ, outbox + job table, `MeetingAccessPolicy` là seam phân quyền duy nhất, agent chỉ tạo đề xuất). Xem mục 8.
2. Theo code style của repo: type hints đầy đủ, Google-style docstring cho mọi public function/class/method, comment ít, không emoji trong code/log, lỗi nghiệp vụ là `DomainError` con trong `core/errors.py` (không `HTTPException` trong service).
3. Mỗi hạng mục phải kèm test. Test case có ID trong tài liệu test (`TC-*`, `AGT-*`, `RET-*`, `RAG-G*`) thì đặt tên test bám theo ý nghĩa test case và cập nhật cột "Tự động hóa" từ `TODO` thành `BE:/AI:/FE: file::test`.
4. Khi đổi endpoint công khai: chạy `python scripts/export_openapi.py` trong `backend-api`; `tests/test_openapi_contract.py` sẽ fail nếu `docs/04-design/api-specification.yaml` lệch.
5. Khi đổi model: tạo Alembic revision mới (`0006_...`), không sửa revision cũ; `alembic check` phải sạch.
6. Luôn dùng đường dẫn tuyệt đối trong lệnh shell; không chạy `ruff --fix` ngoài thư mục service.
7. Tài liệu viết tiếng Việt, đặt trong `docs/`. Cập nhật trạng thái yêu cầu trong `srs.md` và cột Phủ trong `traceability-matrix.md` khi một hạng mục xong.
8. Không commit/push nếu người dùng chưa yêu cầu.

### 0.2. Lệnh kiểm tra

```bash
# một lần: virtualenv ở gốc repo
python3 -m venv /Users/plxg/workspace/meeting-voice-assistant/.venv
/Users/plxg/workspace/meeting-voice-assistant/.venv/bin/pip install -r /Users/plxg/workspace/meeting-voice-assistant/backend-api/requirements-dev.txt -r /Users/plxg/workspace/meeting-voice-assistant/ai-service/requirements.txt

# backend nhanh (SQLite) và đầy đủ (PostgreSQL 14+ có pgvector, cổng 55432)
cd /Users/plxg/workspace/meeting-voice-assistant/backend-api && ../.venv/bin/python -m pytest tests -q
cd /Users/plxg/workspace/meeting-voice-assistant/backend-api && TEST_DATABASE_URL=postgresql+asyncpg://postgres@127.0.0.1:55432/meeting_test ../.venv/bin/python -m pytest tests -q

# ai-service
cd /Users/plxg/workspace/meeting-voice-assistant/ai-service && AGENT_TEST_PG_URL=postgresql://postgres@127.0.0.1:55432/meeting_test ../.venv/bin/python -m pytest -q

# lint, kiểu, migration
cd /Users/plxg/workspace/meeting-voice-assistant/backend-api && ../.venv/bin/ruff check . && ../.venv/bin/mypy --strict --follow-imports=silent app/domain app/services/access_policy.py
cd /Users/plxg/workspace/meeting-voice-assistant/backend-api && DATABASE_URL=postgresql+asyncpg://postgres@127.0.0.1:55432/meeting_test ../.venv/bin/alembic upgrade head && DATABASE_URL=postgresql+asyncpg://postgres@127.0.0.1:55432/meeting_test ../.venv/bin/alembic check

# frontend
cd /Users/plxg/workspace/meeting-voice-assistant/frontend && npm run lint && npm run typecheck && npm test && npm run build
```

PostgreSQL tạm: `initdb -D /tmp/mva_pg -U postgres --auth=trust`, `pg_ctl -D /tmp/mva_pg -o "-p 55432 -k /tmp -c listen_addresses=127.0.0.1" start`, `createdb -h 127.0.0.1 -p 55432 -U postgres meeting_test`, rồi `CREATE EXTENSION vector`.

Kết quả mốc (17/11/2026): backend 415 đạt + 7 bỏ qua (SQLite), 422 đạt (PostgreSQL); ai-service 75 đạt; frontend 12 đạt. Sau mỗi hạng mục, số test chỉ được tăng, không được giảm.

---

## 1. Kết luận tổng quan

Kiến trúc nền **đạt chuẩn tốt cho quy mô một máy chủ** và không cần viết lại: phân lớp rõ, domain error độc lập framework, phân quyền tập trung, transactional outbox, state machine, command layer có revision và hoàn tác, Protocol + adapter cho AI, agent human-in-the-loop với token ủy quyền phạm vi hẹp, CI chạy PostgreSQL thật, contract test OpenAPI.

Những gì chặn nghiệm thu thuộc bốn nhóm:

1. **Vi phạm yêu cầu cốt lõi "không bịa dữ liệu"**: RAG tự gắn citation khi mô hình không trích (EV-01).
2. **Lỗi bảo mật/toàn vẹn dữ liệu**: nâng quyền share link làm nâng mọi link cũ (EV-18), chỉnh sửa song song ghi đè nhau ở UI (EV-07), UI hiển thị thao tác theo `user !== null` thay vì quyền thật (EV-21), share token trên URL (EV-05), không rate limit (EV-06), thư viện có CVE (EV-08).
3. **Độ bền khi có tải**: giữ khóa hàng qua lời gọi mạng (EV-02), SSE giữ kết nối DB (EV-09), lịch sử agent không giới hạn (EV-03).
4. **Thiếu chức năng UI so với API** và **thiếu hạ tầng đánh giá AI** (EV-21, EV-25).

### 1.1. Bảng điểm theo ISO/IEC 25010:2023

Thang: 5 xuất sắc, 4 tốt, 3 đạt, 2 yếu, 1 không đạt.

| Đặc tính | Điểm | Căn cứ chính |
|---|---|---|
| Functional suitability | 3 | Backend đủ chức năng; UI thiếu đăng xuất, route guard, quản lý thành viên, sửa action item, đổi tên/xóa meeting; citation bịa (EV-01) |
| Performance efficiency | 2 | Khóa hàng qua I/O mạng, pool DB mặc định, embedding không giới hạn đồng thời, lịch sử agent tăng không giới hạn; chưa đo |
| Compatibility | 4 | API-first, OpenAPI, adapter provider; tên model hard-code |
| Interaction capability | 3 | UI tiếng Việt, trạng thái rõ; quyền UI sai, chưa đo truy cập |
| Reliability | 3 | Outbox, retry, idempotent tốt; thiếu time limit/dead-letter, health giả, không backup |
| Security | 3 | Nền tốt (policy, token ủy quyền, webhook); EV-05/06/08/10/18 và token trong `localStorage` |
| Maintainability | 4 | Module theo nghiệp vụ, test nhiều; vài file lớn, `services/` phẳng không đồng nhất, mypy hẹp, chưa có kiểm tra kiến trúc tự động |
| Flexibility | 4 | Docker Compose một lệnh; Node 20 EOL, image chạy root |
| Safety | 4 | Agent không ghi trực tiếp, đề xuất cần duyệt, hoàn tác được |

### 1.2. Thống kê hạng mục

| Mức | Ý nghĩa | Số lượng |
|---|---|---|
| P0 | Sửa trước khi demo/nghiệm thu | 9 |
| P1 | Vòng tiếp theo | 13 |
| P2 | Cải tiến chất lượng | 9 |

---

## 2. Đối chiếu use case trong code và tài liệu

Kết quả rà soát toàn bộ route (`backend-api/app/api/v1/endpoints/*.py`, `ai-service/app/routers/*.py`), trang và component frontend:

| Phát hiện | Trước 18/11 | Đã xử lý trong tài liệu |
|---|---|---|
| 6 endpoint có trong code nhưng không có trong SRS: `GET .../audio/playback`, `POST .../reindex`, `GET .../agent-actions`, `POST .../artifacts`, `GET .../change-sets/{id}`, `GET /health` cả hai service; ai-service `POST /embeddings` | Thiếu | Thêm FR-AUD-07, FR-PROC-05, FR-AGENT-09, FR-AGENT-10, FR-REV-04, FR-OPS-01, FR-AI-08 |
| Route cũ `deprecated` (6 router) | Không ghi | FR-OPS-04 |
| Máy trạng thái thiếu `indexing` | Sai | Sửa FR-PROC-01 và UC-03 |
| Mật khẩu tối thiểu ghi sai | — | FR-AUTH-01 ghi đúng 6–128 |
| Mã lỗi thiếu transaction ID ghi 400, thực tế 422 | Sai | Sửa UC-10 |
| Chức năng có API nhưng không có UI (thành viên dự án, sửa/xóa dự án, đổi tên/xóa meeting, sửa action item, thao tác hàng loạt, avatar, reindex, đăng xuất) | Ghi là Implemented | Đổi thành `Partial (API)`; thêm UC-S06, UC-S07, UC-S08 |
| Tạo/xóa action item thủ công chỉ làm được qua agent | Không ghi | FR-SUM-06 |
| Không có use case cho vận hành | Thiếu | UC-13 |
| Yêu cầu phi chức năng dạng mô tả, không đo được | — | Viết lại 56 NFR có chỉ tiêu và phương pháp kiểm chứng |
| Test case chỉ có 16 kịch bản E2E | — | 388 test case: 185 chức năng/phi chức năng, 121 agent/RAG/red team, 82 UAT |

Độ phủ sau rà soát (RTM mục 6): 101 FR gồm 54 Full, 26 Partial, 17 None, 4 Fail; 42 dòng NFR gồm 7 Full, 11 Partial, 16 None, 8 Fail.

---

## 3. Danh sách hạng mục

| ID | Mức | Nhóm | Tiêu đề | Vị trí chính | Ước lượng |
|---|---|---|---|---|---|
| EV-01 | P0 | AI correctness | RAG tự gắn citation khi mô hình không trích | `ai-service/app/rag/generator.py:197` | 0,5 ngày |
| EV-02 | P0 | Reliability | Pipeline giữ `FOR UPDATE` qua lời gọi AI/ffprobe | `backend-api/app/services/processing/pipeline.py:122` | 2 ngày |
| EV-03 | P1 | Agent | Lịch sử hội thoại agent không giới hạn | `ai-service/app/agent/graph.py` | 1 ngày |
| EV-04 | P1 | Agent | Nhãn trích dẫn `S#` trùng giữa các lượt | `ai-service/app/agent/tools.py:96` | 0,5 ngày |
| EV-05 | P1 | Security | Share token trên query string và access log | `frontend/src/lib/api/client.ts:108`, `backend-api/app/api/deps.py:127`, `nginx/nginx.conf` | 1 ngày |
| EV-06 | P0 | Security | Không rate limit | `nginx/nginx.conf`, `backend-api` | 1,5 ngày |
| EV-07 | P0 | Data integrity | UI không gửi `expected_revision`, sửa song song ghi đè | `frontend/src/lib/api/transcript.ts:22`, `endpoints/transcripts.py:41` | 1 ngày |
| EV-08 | P0 | Security | `python-jose`, Next 14.2.7, Node 20 EOL | `core/security.py:7`, `frontend/package.json`, `frontend/Dockerfile` | 1,5 ngày |
| EV-09 | P0 | Performance | SSE trợ lý giữ phiên DB; pool không cấu hình | `endpoints/assistant.py:58`, `core/database.py:30` | 1 ngày |
| EV-10 | P1 | Security | Container chạy root, migration trong `CMD` | 3 `Dockerfile`, `docker-compose.prod.yml` | 1 ngày |
| EV-11 | P1 | Design | Hai ngăn xếp LLM song song, tên model hard-code | `ai-service/app/rag/llm_client.py:63`, `core/config.py:65` | 1,5 ngày |
| EV-12 | P2 | RAG | Không viết lại câu hỏi nối tiếp trước khi truy hồi | `backend-api/app/services/chat_service.py:133` | 1 ngày |
| EV-13 | P2 | RAG | Full-text `simple` không xử lý tiếng Việt không dấu; `context_window` bị bỏ; không rerank | `models/transcript_chunk.py:52`, `services/chunking.py:77` | 2 ngày |
| EV-14 | P1 | Observability | Middleware log mất context khi stream | `backend-api/app/main.py:60` | 0,5 ngày |
| EV-15 | P1 | Reliability | `/health` backend luôn `healthy` | `backend-api/app/main.py:100` | 0,5 ngày |
| EV-16 | P0 | Security | `debug=True` mặc định; VietQR mặc định không bị chặn ở production | `backend-api/app/core/config.py:22,50` | 0,5 ngày |
| EV-17 | P1 | Reliability | Celery thiếu time limit, visibility timeout, dead-letter | `backend-api/app/workers/celery_app.py` | 1 ngày |
| EV-18 | P0 | Security | Một share token cho mọi quyền: tạo link editor nâng quyền mọi link viewer cũ | `backend-api/app/services/meeting_service.py:119` | 1 ngày |
| EV-19 | P1 | AI correctness | Kết quả tóm tắt không kiểm schema | `ai-service/app/rag/generator.py:85`, `routers/rag.py:52` | 0,5 ngày |
| EV-20 | P2 | RAG | Câu hỏi hiện tại bị lặp hai lần trong prompt | `chat_service.py:128-138` | 0,25 ngày |
| EV-21 | P0 | Functional / UI | UI thiếu chức năng và hiển thị thao tác sai quyền | `frontend/src/components/meeting/MeetingWorkspace.tsx:108,172`, `ActionItemsPanel.tsx`, `app/layout.tsx`, `lib/auth-context.tsx` | 3 ngày |
| EV-22 | P1 | Agent design | Dependency của lượt truyền qua `configurable`, `backend: Any` | `ai-service/app/agent/state.py`, `tools.py:15`, `runner.py:74` | 1 ngày |
| EV-23 | P2 | Security | Đăng nhập lộ email tồn tại qua thời gian phản hồi; email phân biệt hoa thường | `backend-api/app/services/auth_service.py:91` | 0,5 ngày |
| EV-24 | P2 | Structure | Gom `services/` theo nghiệp vụ, tách `deps.py`, `TranscriptEditor`, đổi tên thư mục ai-service | Xem mục 5 | 2 ngày |
| EV-25 | P1 | AI evaluation | Chưa có harness đánh giá RAG/agent trên mô hình thật | `evaluation/` (mới) | 3 ngày |
| EV-26 | P1 | Maintainability | ai-service dùng `>=`, có `pytest` trong runtime | `ai-service/requirements.txt` | 0,5 ngày |
| EV-27 | P2 | Security | Một superuser PostgreSQL cho mọi service, Redis không mật khẩu | `docker-compose.prod.yml` | 0,5 ngày |
| EV-28 | P2 | Security | Thiếu CSP, HSTS; refresh token trong `localStorage` | `nginx/nginx.conf`, `frontend/src/lib/api/client.ts` | 2 ngày |
| EV-29 | P2 | Maintainability | Route cũ và `POST /chat` song song, regex `MEETING_SCOPED_PATH` | 6 file endpoint, `client.ts` | 1 ngày |
| EV-30 | P1 | Test | Thiếu test tự động cho các test case `TODO` | `backend-api/tests`, `frontend/e2e` (mới) | 3 ngày |
| EV-31 | P2 | Maintainability | Mypy hẹp, chưa có kiểm tra kiến trúc tự động, chưa đo coverage | CI | 1 ngày |

### 3.1. Trạng thái thực hiện

Cập nhật 18/11/2026. Các thay đổi nằm trên nhánh `refactor/phase-1-security-and-processing`, chưa commit.

| Đợt | Hạng mục | Trạng thái |
|---|---|---|
| 1 | EV-01, EV-07, EV-08, EV-16, EV-18 | Đã xử lý |
| 1 | EV-21 (a, b, c) | Đã xử lý; EV-21 (d, e) thuộc Đợt 3, chưa làm |
| 2–5 | Các hạng mục còn lại | Chưa làm |

Kết quả kiểm tra sau Đợt 1: backend 458 đạt + 7 bỏ qua (SQLite) và 465 đạt (PostgreSQL); ai-service 84 đạt; frontend 21 đạt, `eslint`, `tsc`, `next build` sạch; `alembic upgrade head` và `alembic check` sạch; `pip-audit` và `pnpm audit --prod` không có lỗ hổng.

---

## 4. Chi tiết hạng mục

### EV-01 (P0) — RAG tự gắn citation khi mô hình không trích

- **Đã xử lý ngày 18/11/2026 (chưa commit).** Hằng số `NOT_FOUND_ANSWER` và `is_not_found_answer` ở `ai-service/app/core/messages.py`, dùng chung cho prompt RAG, prompt agent và so khớp từ chối (so khớp toàn câu, không dùng chuỗi con). Không còn citation mặc định. `RAGAnswerResponse` có `grounded`; backend nhận qua DTO `RagAnswer` (thay cho tuple), lưu vào cột `agent_messages.grounded` (migration `0006`), trả trong `ChatMessageResponse` và trong sự kiện SSE `done` của đường hỏi đáp; UI hiển thị "Câu trả lời không có trích dẫn". Đường agent không đặt cờ (null).

- **Vị trí:** `ai-service/app/rag/generator.py:197-198`.
- **Vấn đề:** nếu câu trả lời không có nhãn `[S#]` và không chứa "không tìm thấy", code thêm citation trỏ vào đoạn truy hồi đầu tiên. Người dùng thấy một trích dẫn không hề hỗ trợ câu trả lời, vi phạm NFR-REL-06 và FR-RAG-07; đây là "misinformation" theo OWASP LLM09. Ngoài ra phát hiện từ chối bằng chuỗi con `"không tìm thấy"` rất dễ sai (câu trả lời hợp lệ có thể chứa cụm này).
- **Thay đổi:**
  1. Xóa nhánh fallback. Không có nhãn hợp lệ thì `citations=[]`.
  2. Thêm cờ `grounded: bool` vào kết quả (`RAGAnswerResponse`, `ChatMessageResponse` nếu cần): `False` khi không có citation và không phải câu từ chối chuẩn. Backend lưu cờ này vào `agent_messages` (cột JSON `citations` đã có; thêm `metadata` hoặc cột `grounded` qua migration) và UI hiển thị nhãn "Câu trả lời không có trích dẫn".
  3. So khớp câu từ chối bằng hằng số dùng chung `NOT_FOUND_ANSWER` (đã dùng trong prompt), không dùng chuỗi con.
- **Chấp nhận:** RAG-G07, TC-RAG-08 đạt; test cũ `test_answer_query_builds_citations_from_cited_excerpts` vẫn đạt.
- **Tài liệu:** SRS FR-RAG-07 → Implemented; RTM; `api-specification.yaml` nếu đổi schema.

### EV-02 (P0) — Giữ khóa hàng qua lời gọi mạng

- **Vị trí:** `backend-api/app/services/processing/pipeline.py:122` (`run_job` khóa meeting `FOR UPDATE`), các handler gọi `audio_probe` (subprocess), `ai_client.submit_transcription` (dòng 175), `ai_client.summarize` (dòng 230), `indexer.rebuild_index` (dòng 263, gọi embedding). Commit chỉ diễn ra ở caller sau khi handler xong.
- **Vấn đề:** transaction và khóa mở suốt 30–60 s gọi LLM/embedding. `TranscriptEditor.apply` và duyệt đề xuất (cũng `FOR UPDATE` meeting) bị chặn; mỗi job chiếm một kết nối pool. Anti-pattern "giữ khóa qua I/O" (PostgreSQL explicit locking; SQLAlchemy khuyến nghị transaction ngắn).
- **Thay đổi:** tách mỗi bước thành ba pha.
  1. Transaction ngắn: khóa, kiểm trạng thái, đọc snapshot (segment, `transcript_revision`, `storage_key`), đánh dấu job `running`, commit.
  2. Gọi ffprobe/AI ngoài transaction.
  3. Transaction ngắn: khóa lại; nếu `transcript_revision` khác snapshot thì bỏ kết quả (job `succeeded` với `outcome=superseded`; event `TranscriptEdited` đã xếp job mới), ngược lại ghi kết quả, `_finish_if_complete`, commit.
  `MeetingProcessingPipeline` nhận `async_sessionmaker` (hoặc một `UnitOfWork` nhỏ) thay vì một `AsyncSession`. Giữ chữ ký `run_job(job_id) -> StepOutcome` để test hiện có không đổi.
- **Chấp nhận:** TC-REL-01 (test mới: summarize bị chặn ở fake AI bằng `asyncio.Event`, đồng thời gọi `TranscriptEditor.apply`, apply xong trong < 1 s; kết quả summarize bị bỏ vì revision đổi); toàn bộ `test_processing.py` vẫn đạt trên PostgreSQL.
- **Tài liệu:** `docs/03-architecture/sequence-diagrams.md` (luồng xử lý), SRS NFR-REL-08.

### EV-03 (P1) — Lịch sử agent không giới hạn

- **Vị trí:** `ai-service/app/agent/graph.py` (node `agent` gửi `[SystemMessage, *state["messages"]]`), checkpoint giữ mọi `ToolMessage` tới 12.000 ký tự.
- **Vấn đề:** chi phí và độ trễ tăng tuyến tính theo số lượt; hội thoại dài sẽ vượt context window và lỗi. Checklist LangGraph "Managing context: trim, summarize, offload" chưa đạt.
- **Thay đổi:**
  1. Trước khi gọi model, áp `trim_messages` (langchain-core) theo ngân sách token cấu hình (`AGENT_MAX_CONTEXT_TOKENS`, mặc định 24.000), `strategy="last"`, `start_on="human"`, `include_system=False` (system prompt thêm sau), đảm bảo không cắt rời cặp AIMessage có `tool_calls` và các ToolMessage tương ứng.
  2. Rút gọn `ToolMessage` của các lượt trước (vd. chỉ giữ 500 ký tự đầu + "[đã rút gọn]") vì kết quả công cụ cũ hiếm khi cần nguyên văn.
  3. Ghi `prompt_tokens` theo lượt (đã có log LLM) để đo AEV-21.
- **Chấp nhận:** AGT-12 (test mới với `FakeAgentChatModel` ghi lại messages nhận được); AGT-09 vẫn đạt.
- **Tài liệu:** SRS FR-AGENT-11 → Implemented.

### EV-04 (P1) — Nhãn trích dẫn trùng giữa các lượt

- **Vị trí:** `ai-service/app/agent/tools.py:96` (`label = f"S{len(ctx.sources) + 1}"`), `runner.py` (`TurnContext` mới mỗi lượt).
- **Vấn đề:** `ctx.sources` bắt đầu lại từ S1 mỗi lượt, nhưng checkpoint vẫn chứa kết quả tìm kiếm của lượt trước cũng gắn S1.. . Mô hình có thể trích `[S2]` của lượt trước, runner tra `context.sources["S2"]` của lượt này và phát citation trỏ sai đoạn.
- **Thay đổi:** nhãn gắn với lượt, ví dụ `S{turn_index}.{n}` (lấy `turn_index` từ số `HumanMessage` trong state) hoặc đánh số tiếp nối bằng cách lưu bảng nguồn vào state (khóa `sources` có reducer merge dict). Cập nhật regex `CITATION_PATTERN` trong `runner.py` và hướng dẫn trích dẫn trong `prompts.py`.
- **Chấp nhận:** AGT-13; AGT-01, AGT-02 vẫn đạt; frontend vẫn parse được sự kiện `citation` (dữ liệu không đổi dạng).

### EV-05 (P1) — Share token trên URL

- **Vị trí:** `frontend/src/lib/api/client.ts:108-113` (`withShareToken` thêm `?share=`), `backend-api/app/api/deps.py:127` (`Query(alias="share")`), `nginx/nginx.conf` (log mặc định ghi query string).
- **Vấn đề:** bearer secret lọt vào access log nginx/uvicorn, lịch sử trình duyệt, header `Referer` (OWASP "Information exposure through query strings").
- **Thay đổi:** frontend đọc `?share=` từ URL trang một lần, lưu trong context, gửi header `X-Share-Token` cho mọi request API; backend nhận cả header (ưu tiên) và query (giữ tạm, đánh dấu deprecated). Audio dùng signed URL đã có. Thêm `log_format` ở nginx không ghi query string (`$uri` thay `$request_uri`). Thêm `Referrer-Policy: no-referrer` cho trang `/meetings/*`.
- **Chấp nhận:** TC-SHR-07; TC-ACL-01 vẫn đạt (bổ sung biến thể header).

### EV-06 (P0) — Không rate limit

- **Vị trí:** toàn bộ `/api/v1`, đặc biệt `auth/login`, `auth/register`, `auth/refresh`, `meetings/*/assistant/turns`, `meetings/*/chat`, upload, `payments/sepay/webhook`.
- **Vấn đề:** OWASP API4:2023. Brute-force đăng nhập; mỗi lượt trợ lý tốn tiền LLM.
- **Thay đổi:**
  1. Nginx: `limit_req_zone $binary_remote_addr zone=auth:10m rate=10r/m;` cho `/api/v1/auth/`, `zone=ai` cho `/api/v1/meetings/.*/(assistant|chat)`, trả 429.
  2. Backend: giới hạn theo người dùng bằng Redis (token bucket hoặc fixed window) cho lượt trợ lý và upload; lỗi `RateLimitedError(DomainError)` mặc định 429, header `Retry-After`, đi qua error envelope hiện có. Inject qua `Depends` để test thay bằng limiter trong bộ nhớ.
- **Chấp nhận:** TC-SEC-04, TC-SEC-05.
- **Tài liệu:** SRS NFR-SEC-09; `security-threat-model.md`.

### EV-07 (P0) — Sửa song song ghi đè nhau ở UI

- **Đã xử lý ngày 18/11/2026 (chưa commit).** Ba route đơn lẻ nhận `expected_revision` và trả `transcript_revision` (có response model kiểu rõ ràng). `useTranscriptOperations` lấy revision từ cache meeting, cập nhật cache sau mỗi lần thành công (không lùi), và đổi lỗi 409 `TRANSCRIPT_REVISION_CONFLICT` thành thông báo "Transcript đã được thay đổi ở nơi khác, đã tải lại" kèm hoàn tác lạc quan và tải lại dữ liệu. Chưa làm: kiểm thử Playwright hai context (UAT-TR-07); chưa chuyển UI sang `POST .../transcript/operations` (thuộc EV-29).

- **Vị trí:** `frontend/src/lib/api/transcript.ts:22` (PATCH segment không gửi revision), `renameSpeaker`, `deleteTranscriptSegments`; backend `endpoints/transcripts.py:41-63` gọi `editor.apply(..., expected_revision=None)`.
- **Vấn đề:** command layer hỗ trợ optimistic concurrency nhưng UI bỏ qua. Hai tab sửa cùng segment: bản sau ghi đè âm thầm. Test case E2E-12 trong test plan cũ khẳng định có cảnh báo xung đột nhưng hành vi thật không có.
- **Thay đổi:**
  1. Backend: thêm trường tùy chọn `expected_revision: int | None` vào `TranscriptSegmentUpdate`, body của `rename-speaker`, `delete-segments`; truyền vào `editor.apply`. Response của các route này trả thêm `transcript_revision` mới.
  2. Frontend: `useTranscript` giữ `transcript_revision` (đã có trong meeting); mọi mutation gửi `expected_revision`; khi nhận 409 `TRANSCRIPT_REVISION_CONFLICT` hiển thị thông báo "Transcript đã được thay đổi ở nơi khác, đã tải lại" và invalidate query. Tốt hơn nữa: chuyển UI sang `POST .../transcript/operations` (một route) và bỏ dần các route đơn lẻ (EV-29).
- **Chấp nhận:** TC-TR-16, UAT-TR-07 (Playwright hai context); test frontend cho hook xử lý 409.
- **Tài liệu:** SRS FR-TR-08 → Implemented; OpenAPI.

### EV-08 (P0) — Phụ thuộc có lỗ hổng hoặc hết hỗ trợ

- **Đã xử lý ngày 18/11/2026 (chưa commit).** `python-jose` thay bằng PyJWT 2.15 (`algorithms` cố định, bắt buộc `exp`, `sub`, `type`, thêm `aud` cho token agent). Next 14.2.7 lên 16.4.6 cùng React 19 (không dừng ở 14.2.35 vì nhánh 14 đã hết hỗ trợ); ESLint 9 với cấu hình flat `eslint.config.mjs` và script `lint` là `eslint .` (Next 16 đã bỏ `next lint`); trang meeting dùng `useParams`; sửa ba lỗi lint mới của React 19 (`settings/profile`, `ShareTokenProvider`, `AuthProvider`). `frontend/Dockerfile` dùng `node:22-alpine`. CI cài frontend bằng `pnpm install --frozen-lockfile` và thêm bước `pip-audit` (hai service) và `pnpm audit --prod --audit-level=high`. Đã kiểm cục bộ: hai lệnh audit sạch, `next build` đạt, giao diện đăng nhập, route guard, trang meeting chạy đúng trên Next 16. Chưa kiểm: chạy CI thật, build image Docker.

- **Vị trí:** `backend-api/app/core/security.py:7` và `requirements.txt` (`python-jose[cryptography]~=3.5.0`); `frontend/package.json` (`next 14.2.7`, `eslint ^8`); `frontend/Dockerfile` (`node:20-alpine`), CI dùng Node 22.
- **Vấn đề:** `python-jose` gần như ngừng bảo trì, có lịch sử CVE; Next 14.2.7 nằm trong dải bị ảnh hưởng của nhiều advisory (ví dụ CVE-2025-29927); Node 20 hết hỗ trợ 04/2026; image và CI lệch phiên bản (vi phạm dev/prod parity).
- **Thay đổi:**
  1. Thay `python-jose` bằng `PyJWT` (`jwt.encode/decode`, bắt `jwt.InvalidTokenError`), truyền `algorithms=[settings.algorithm]`, `options={"require": ["exp", "sub", "type"]}`, `audience="agent"` cho token agent. Phạm vi: `core/security.py`, `api/internal_deps.py`, test token.
  2. Nâng Next lên bản vá mới nhất được hỗ trợ (đọc migration guide qua Context7 trước nếu nâng major), ESLint 9 (flat config) hoặc giữ `next lint` nếu còn hỗ trợ ở phiên bản chọn.
  3. `node:22-alpine` cho cả ba stage.
  4. CI: thêm `pip-audit` cho hai service và `pnpm audit --prod --audit-level=high`.
- **Chấp nhận:** TC-SEC-06; toàn bộ `test_tokens.py`, `test_agent_internal_api.py` đạt; `npm run build` đạt.

### EV-09 (P0) — SSE giữ phiên DB, pool không cấu hình

> **Trạng thái:** đã xử lý 25/11/2026 qua E2E-10 (trả kết nối ở mọi điểm chờ, pool cấu hình được, giữ kết nối SSE).

- **Vị trí:** `backend-api/app/api/v1/endpoints/assistant.py:44-62` trả `StreamingResponse(service.run_turn(...))` dùng session của request; `core/database.py:30` không đặt `pool_size`, `max_overflow`, `pool_timeout`, `pool_recycle`.
- **Vấn đề:** từ FastAPI 0.118, phần exit của dependency `yield` chạy sau khi response stream xong, nên mỗi lượt giữ một kết nối suốt thời gian stream, trong khi agent gọi ngược `/internal/agent/v1` cần thêm kết nối. Khoảng 15 lượt đồng thời trên một worker là cạn pool mặc định (5 + 10).
- **Thay đổi:**
  1. `AssistantService.prepare_turn` dùng session của request rồi commit; endpoint đóng session trước khi trả stream (dependency có `scope="function"` hoặc đóng tường minh).
  2. `run_turn` mở session ngắn từ `async_session_factory` chỉ khi cần (đọc lại đề xuất, ghi tin nhắn cuối lượt) và commit ngay.
  3. Thêm `db_pool_size`, `db_max_overflow`, `db_pool_timeout`, `db_pool_recycle` vào `Settings` và `create_async_engine`.
- **Chấp nhận:** TC-PERF-06 (test tích hợp: 15 lượt với agent giả chậm 2 s chạy đồng thời, request đọc khác hoàn tất < 1 s, không `TimeoutError` của pool); `test_assistant_turns.py` đạt.

### EV-10 (P1) — Container chạy root, migration trong `CMD`

> **Trạng thái:** một phần, 25/11/2026 (E2E-05, E2E-06). Đã xong: user không root cho backend, ai-service, frontend; migration tách thành service `migrate`. Còn lại: tách quyền PostgreSQL/Redis (EV-27), kiểm bằng build thật.

- **Vị trí:** `backend-api/Dockerfile:20` (`alembic upgrade head && exec uvicorn ...`), `ai-service/Dockerfile` (`build-essential` trong image runtime), `frontend/Dockerfile` (không `USER`).
- **Thay đổi:** multi-stage cho Python (stage build cài wheel, runtime chỉ có `ffmpeg`, `curl`, venv), `USER app` UID cố định có quyền ghi volume; frontend `USER node`; service one-shot `migrate` trong `docker-compose.prod.yml` (`depends_on: condition: service_completed_successfully`); `deploy.resources.limits` cho ai-service.
- **Chấp nhận:** TC-SEC-07; TC-OPS-04 (stack healthy, dữ liệu còn sau restart).

### EV-11 (P1) — Hai ngăn xếp LLM, tên model hard-code

> **Trạng thái:** một phần (25/11/2026, qua E2E-01 và E2E-02). Đã xong: tên model, timeout, mức suy luận đọc từ biến môi trường; model họ `gemini-2.0` bị từ chối khi khởi động; agent dùng `ChatGoogleGenerativeAI` cho Gemini. Còn lại: hợp nhất `OpenAICompatibleLLMClient` với agent thành một ngăn xếp, structured output cho tóm tắt (EV-19).

- **Vị trí:** `ai-service/app/agent/llm.py` (`ChatOpenAI`, model từ `ai_settings.llm_model_name`), `ai-service/app/rag/llm_client.py:63-64` (`OpenAICompatibleLLMClient` tự viết, model hard-code), `core/config.py:65`.
- **Vấn đề:** hai cách cấu hình model, retry, timeout, log token; đổi model chỉ ảnh hưởng một đường. Model `gemini-2.0-flash` đang trong lộ trình ngừng của Google; tên model phải đổi được bằng biến môi trường.
- **Thay đổi:** một factory `build_chat_model(settings) -> BaseChatModel` nhận model qua `LLM_MODEL` (env, bắt buộc ở production); `MeetingSummaryGenerator` dùng `with_structured_output(SummaryPayload)` (gộp với EV-19), `RAGAnswerGenerator` dùng `ainvoke`. Xóa `OpenAICompatibleLLMClient` hoặc giữ làm adapter mỏng nhận cấu hình qua constructor (không đọc `ai_settings` toàn cục bên trong).
- **Chấp nhận:** AGT-35 mở rộng cho summary và RAG; `test_protocols_and_di.py`, `test_llm_logging.py` cập nhật và đạt.
- **Tài liệu:** `.env.example`, runbook triển khai, SRS NFR-CMP-03.

### EV-12 (P2) — Câu hỏi nối tiếp không được viết lại

- **Vị trí:** `backend-api/app/services/chat_service.py:133-138` truy hồi bằng `query` thô; lịch sử chỉ dùng khi sinh câu trả lời.
- **Vấn đề:** "Hạn của người đó là khi nào?" truy hồi kém vì không có "người đó" là ai (kỹ thuật "conversational RAG: condense history into a standalone question").
- **Thay đổi:** thêm endpoint ai-service `POST /rag/condense` (hoặc tham số trong `/rag/answer`) dùng model nhỏ, nhiệt độ 0, chỉ chạy khi có lịch sử; backend truy hồi bằng câu đã viết lại và lưu cả hai vào tin nhắn để truy vết.
- **Chấp nhận:** RET-09; RGE-10 trên bộ đánh giá.

### EV-13 (P2) — Chất lượng truy hồi tiếng Việt

- **Vị trí:** `backend-api/app/models/transcript_chunk.py:52` và migration `0002` (`to_tsvector('simple', text)`), `services/chunking.py:77-86` (tính `context_window` nhưng `rebuild_index` không lưu), `retrieval_service.py` (không rerank).
- **Vấn đề:** người dùng Việt thường gõ không dấu; cấu hình `simple` không bỏ dấu nên nhánh lexical trượt. Sentence-window đã tính nhưng bị bỏ. Không có cross-encoder rerank (kỹ thuật có lợi lớn nhất sau hybrid theo khảo sát RAG).
- **Thay đổi (theo thứ tự, đo bằng EV-25 sau mỗi bước, chỉ giữ thứ làm tăng chỉ số):**
  1. Tạo text search configuration `vi_unaccent` (extension `unaccent` + `simple`), đổi cột computed `tsv` và truy vấn sang `websearch_to_tsquery('vi_unaccent', unaccent(:qtext))` qua migration `0006`.
  2. Lưu `context_window` (cột mới) và trả nó làm ngữ cảnh gửi LLM thay vì chỉ chunk (sentence-window retrieval).
  3. Tùy chọn: rerank top-20 bằng cross-encoder đa ngôn ngữ chạy CPU trong ai-service (`POST /rerank`), bật bằng cờ cấu hình; đo độ trễ (NFR-PERF-04).
- **Chấp nhận:** RET-08; RGE-01, RGE-09 tăng so với mốc.

### EV-14 (P1) — Middleware log mất context khi stream

- **Vị trí:** `backend-api/app/main.py:60-72` (`RequestIdMiddleware(BaseHTTPMiddleware)` gọi `clear_contextvars()` khi `call_next` trả về, trước khi body stream xong); ai-service dùng `@app.middleware("http")`.
- **Thay đổi:** middleware ASGI thuần: bind contextvars trong `__call__`, chèn header `X-Request-ID` ở `http.response.start`, chỉ xóa sau `http.response.body` cuối (`more_body=False`); áp dụng cho cả hai service.
- **Chấp nhận:** mở rộng `test_logging.py`: log phát ra trong generator SSE có `request_id`.

### EV-15 (P1) — Health check giả

> **Trạng thái:** đã xử lý 25/11/2026 qua E2E-07 (`/health/live`, `/health/ready`).

- **Vị trí:** `backend-api/app/main.py:100-103`.
- **Thay đổi:** `GET /health/live` (process sống) và `GET /health/ready` (`SELECT 1`, Redis `PING`, ai-service `/health` với timeout 2 s); giữ `/health` trỏ tới `live` cho tương thích. Compose dùng `ready` cho `depends_on` và healthcheck.
- **Chấp nhận:** TC-OPS-06; TC-OPS-01 vẫn đạt.

### EV-16 (P0) — Cấu hình mặc định nguy hiểm ở production

- **Đã xử lý ngày 18/11/2026 (chưa commit).** `debug` mặc định `false`; `sql_echo` (`SQL_ECHO`) tách riêng và là cờ duy nhất điều khiển `echo` của engine; `environment` là `Literal["development", "test", "production"]` (chuẩn hóa hoa thường); validator production từ chối `APP_DEBUG`, `SQL_ECHO`, số tài khoản và tên chủ tài khoản VietQR mặc định hoặc rỗng; `docker-compose.prod.yml` bắt buộc `SEPAY_ACCOUNT_NUMBER`; `.env.example` và hướng dẫn triển khai cập nhật. Cấu hình của ai-service giữ nguyên.

- **Vị trí:** `backend-api/app/core/config.py:22` (`debug=True` mặc định, dùng làm `echo` SQL), dòng 50–51 (`sepay_account_number="0987654321"`, `"DEMO ACCOUNT HOLDER"`); `docker-compose.prod.yml` cũng có default số tài khoản.
- **Vấn đề:** thiếu `APP_DEBUG=false` thì production ghi toàn bộ SQL kèm tham số (lộ dữ liệu); quên cấu hình thì QR chuyển tiền vào tài khoản mặc định.
- **Thay đổi:** `debug` mặc định `False`; tách `sql_echo`; `environment: Literal["development","test","production"]`; `validate_production_secrets` từ chối `debug=True`, số tài khoản/tên chủ tài khoản mặc định hoặc rỗng; bỏ default trong compose prod.
- **Chấp nhận:** TC-SEC-02, UAT-BIL-03; `test_config_and_errors.py` đạt.

### EV-17 (P1) — Celery thiếu giới hạn

> **Trạng thái:** đã xử lý 25/11/2026 qua E2E-08 (giới hạn thời gian, visibility timeout, bộ thu hồi job treo; chưa có dead-letter queue riêng).

- **Vị trí:** `backend-api/app/workers/celery_app.py` (có `backend=settings.redis_url` dù không dùng kết quả).
- **Thay đổi:** `task_ignore_result=True` (bỏ result backend), `task_time_limit`/`task_soft_time_limit` cho `run_processing_job`, `broker_transport_options={"visibility_timeout": ...}` lớn hơn time limit (bắt buộc với Redis + `acks_late`), `expires` cho task beat 2 s; trạng thái job `dead` sau khi hết lượt kèm lý do (đã có `failed`; thêm chỉ số đếm để giám sát).
- **Chấp nhận:** TC-REL-05; `test_worker_container.py` kiểm cấu hình.

### EV-18 (P0) — Nâng quyền share link nâng mọi link cũ

- **Đã xử lý ngày 18/11/2026 (chưa commit).** Bảng `meeting_share_links` (migration `0007`, đã chuyển token cũ thành một dòng đã băm theo quyền hiện tại rồi bỏ `meetings.share_token` và `share_permission`; đã kiểm hai chiều upgrade/downgrade và `alembic check` trên PostgreSQL). `ShareLinkService` tạo link mới mỗi lần gọi `POST .../share` (token chỉ trả lúc tạo, lưu SHA-256), hỗ trợ `expires_in_days`, `GET .../share-links` và `DELETE .../share-links/{id}`; `MeetingAccessPolicy` tra bảng, kiểm hết hạn và thu hồi. `MeetingResponse` không còn lộ token hay quyền link (trước đây người xem dự án đọc được token editor). `ShareDialog` có chọn quyền và nút tạo link; dialog không còn tự tạo link mỗi lần mở. Chưa làm: danh sách và nút thu hồi link trên UI.

- **Vị trí:** `backend-api/app/services/meeting_service.py:119-128`: một `share_token` cho mỗi meeting; gọi lại với `permission="editor"` chỉ đổi `share_permission`, token giữ nguyên.
- **Vấn đề:** creator gửi link xem cho 10 người, sau đó tạo link biên tập cho 1 người: cả 10 người lập tức có quyền sửa. Vi phạm nguyên tắc least privilege, OWASP API1:2023 (Broken Object Level Authorization theo nghĩa rộng).
- **Thay đổi:** hai token riêng (`share_token_viewer`, `share_token_editor`) hoặc bảng `meeting_share_links(id, meeting_id, token_hash, permission, created_by, created_at, expires_at, revoked_at)`. Bảng là lựa chọn khuyến nghị vì giải quyết luôn FR-SHARE-04 (hết hạn, thu hồi). Lưu hash (SHA-256) thay vì token rõ; so sánh hằng thời gian. Migration chuyển token hiện có thành một dòng với quyền hiện tại. `MeetingAccessPolicy` tra bảng.
- **Chấp nhận:** TC-SHR-06, UAT-SHR-05; TC-ACL-01, TC-SHR-04 vẫn đạt.
- **Tài liệu:** SRS FR-SHARE-01, FR-SHARE-04; `database-erd.md`; OpenAPI.

### EV-19 (P1) — Tóm tắt không kiểm schema

> **Trạng thái:** đã xử lý 25/11/2026 qua E2E-11 (JSON mode, schema Pydantic, một lần sửa lỗi, tóm tắt theo phần).

- **Vị trí:** `ai-service/app/rag/generator.py:85-100` (`json.loads` rồi `.get`), `routers/rag.py:52` (`action_items: list[dict[str, Any]]`), backend `pipeline.py` đọc `result.get(...)`.
- **Thay đổi:** model Pydantic `SummaryPayload(executive_summary: str, key_points: list[str], action_items: list[ActionItemPayload])` với `ActionItemPayload(description: str (min 1), assignee: str | None, due_date: date | None)`; dùng `with_structured_output` (EV-11) hoặc `model_validate_json`; sai schema thì `ProviderError`. `AIServiceClient.summarize` trả DTO có kiểu thay vì `dict`.
- **Chấp nhận:** TC-SUM-09; TC-SUM-08 vẫn đạt.

### EV-20 (P2) — Câu hỏi lặp trong prompt

- **Vị trí:** `chat_service.py:128-138`: tin nhắn user được flush trước `_fetch_recent_history`, nên câu hỏi hiện tại nằm trong `history` và lại được thêm vào `user_content` ở `generator.py`.
- **Thay đổi:** lấy lịch sử trước khi thêm tin nhắn mới, hoặc loại tin nhắn vừa thêm.
- **Chấp nhận:** RAG-G08.

### EV-21 (P0) — UI thiếu chức năng và hiển thị sai quyền

- **Đã xử lý một phần ngày 18/11/2026 (chưa commit): mục a, b, c.** `MeetingDetailResponse` có `my_permission` và `can_use_agent_tools` (policy tính theo lô, một truy vấn thành viên cho cả danh sách). Route group `(app)` với `AppShell`: header có tên người dùng và "Đăng xuất" (xóa token và cache truy vấn), guard chuyển về `/login?next=...` (chỉ nhận đường dẫn cùng site), trừ trang meeting có `share`; khách thấy liên kết "Đăng nhập". `MeetingWorkspace` truyền `readOnly`, `canEdit`, `canDelete` theo `my_permission`; nút "Chia Sẻ" chỉ khi `manage`; trợ lý ẩn gợi ý và truy vấn đề xuất nếu gói không có công cụ. Chưa làm: mục d (sửa, thêm, xóa action item trên UI) và e (đổi tên/xóa meeting, quản lý dự án và thành viên, avatar), thuộc Đợt 3.

- **Vị trí và vấn đề:**

| # | Vấn đề | Vị trí |
|---|---|---|
| a | Không có nút đăng xuất (hàm `logout` có nhưng không dùng) | `frontend/src/lib/auth-context.tsx:69`, `app/layout.tsx` |
| b | Không có route guard: trang cần đăng nhập không chuyển về `/login`, sự kiện hết phiên chỉ `setUser(null)` | `auth-context.tsx:47-50`, các trang trong `app/` |
| c | Quyền UI suy ra từ `user !== null`: viewer dự án thấy nút sửa, xóa, đổi tên, "Hoàn tác"; guest editor không thấy "Hoàn tác" dù có quyền; `TranscriptFeed` có prop `readOnly` nhưng không được truyền | `components/meeting/MeetingWorkspace.tsx:108,172` |
| d | `ActionItemsPanel` chỉ đọc (FR-SUM-04) | `components/meeting/ActionItemsPanel.tsx` |
| e | Không có UI đổi tên/xóa meeting (FR-MTG-02), quản lý thành viên và sửa/xóa dự án (FR-PROJ-01..03), avatar (FR-USER-01) | `app/page.tsx`, `components/project/ProjectSelector.tsx`, `app/settings/profile/page.tsx` |

- **Thay đổi:**
  1. Backend: thêm `my_permission: Literal["view","edit","manage"]` và `can_use_agent_tools: bool` vào `MeetingResponse` (tính bằng `MeetingAccessPolicy` cho actor hiện tại, kể cả guest). Đây là nguồn duy nhất cho quyền trên UI.
  2. Frontend: `MeetingWorkspace` truyền `readOnly={meeting.my_permission === "view"}`; `ChangeHistoryDrawer canEdit` và `ArtifactsPanel canDelete` dựa trên `my_permission`; nút "Chia Sẻ" chỉ khi `manage`.
  3. Route group `(app)` với `layout.tsx` chung: header có tên người dùng và "Đăng xuất", chuyển hướng về `/login?next=...` khi chưa đăng nhập (trừ khi có `share` hợp lệ trên trang meeting). Sau khi nâng Next (EV-08) có thể dùng `middleware.ts`.
  4. `ActionItemsPanel`: sửa trạng thái/người phụ trách/mô tả (PATCH có sẵn), thêm và xóa (thêm `POST`/`DELETE /meetings/{id}/action-items` dùng lại logic `action_item_ops` trong `agent_actions.py` bằng cách tách ra `ActionItemEditor` dùng chung).
  5. Menu trên thẻ meeting: đổi tên, xóa (xác nhận). Trang quản lý dự án: thành viên (mời, đổi vai trò, xóa), sửa/xóa dự án.
- **Chấp nhận:** UAT-AUTH-05, 07, UAT-DASH-05, UAT-PROJ-04, UAT-TR-08, UAT-SUM-03, 04, UAT-SHR-02 chuyển `Ready` và đạt (Playwright); TC-SUM-02, 03, TC-PROJ-04..07, TC-MTG-05 có test backend.
- **Tài liệu:** SRS đổi các mục `Partial (API)` tương ứng; `use-cases.md` bỏ ghi chú "Hiện trạng UI"; OpenAPI.

### EV-22 (P1) — Dependency của lượt agent qua `configurable`

- **Vị trí:** `ai-service/app/agent/state.py` (`TurnContext`, `backend: Any`), `tools.py:15` (`config["configurable"]["turn"]`), `runner.py:74`.
- **Vấn đề:** LangGraph 1.x có `context_schema` và `Runtime` cho dependency bất biến theo lượt; dùng `configurable` cho object có trạng thái làm mất kiểm tra kiểu. `TurnContext` vừa là dependency vừa gom đầu ra (`sources`, `proposals`, `tool_calls`): hai trách nhiệm.
- **Thay đổi:** đọc tài liệu LangGraph hiện hành qua Context7 trước. `TurnDeps` (dataclass frozen: `backend: BackendToolClient`, `meeting_id`, `conversation_id`, `base_revision`) qua `context_schema`; tool nhận `runtime: ToolRuntime[TurnDeps]`. Đầu ra (nguồn trích dẫn, đề xuất) đưa vào state (khóa có reducer) hoặc phát bằng `get_stream_writer()` với `stream_mode="custom"`, runner không đọc biến dùng chung. Gộp với EV-04.
- **Chấp nhận:** toàn bộ `test_agent_graph.py`, `test_agent_tools.py`, `test_agent_router.py` đạt; `mypy --strict app/agent` đạt.

### EV-23 (P2) — Lộ email qua thời gian phản hồi, email phân biệt hoa thường

- **Vị trí:** `backend-api/app/services/auth_service.py:91` (`if not user or not verify_password(...)`: email không tồn tại bỏ qua bcrypt nên phản hồi nhanh hơn rõ rệt); đăng ký so `UserModel.email == payload.email` nguyên văn.
- **Thay đổi:** khi không có user vẫn gọi `verify_password` với một hash giả cố định; chuẩn hóa email `strip().lower()` ở schema; migration thêm unique index trên `lower(email)` (kiểm trùng trước khi tạo).
- **Chấp nhận:** TC-AUTH-06 (thêm khẳng định cùng message), test mới đăng ký `A@x.com` sau `a@x.com` trả 409.

### EV-24 (P2) — Cấu trúc thư mục

Xem mục 5. Làm sau cùng, mỗi bước một commit chỉ di chuyển file và sửa import, không đổi hành vi; toàn bộ test phải đạt sau mỗi bước.

### EV-25 (P1) — Harness đánh giá AI

- **Vấn đề:** không có số đo nào cho WER, DER, Recall@k, faithfulness, citation precision, độ đúng công cụ của agent, kháng injection. Mọi test agent hiện dùng mô hình kịch bản, nên chất lượng thật chưa được chứng minh (chương 5 luận văn cần số liệu).
- **Thay đổi:** dựng `evaluation/` theo [test-cases-agent-rag.md](../05-testing/test-cases-agent-rag.md) mục 9: bộ dữ liệu GS-QA (≥ 100 câu, ≥ 5 meeting đã ẩn danh), kịch bản AEV và INJ dạng YAML, runner gọi API thật, metric Recall@5/MRR, RAGAS faithfulness, citation precision bằng LLM judge đã hiệu chỉnh, báo cáo Markdown. Workflow CI thủ công/hằng đêm.
- **Chấp nhận:** chạy được `run_rag_eval.py` và `run_agent_eval.py` ra báo cáo; ghi mốc đầu tiên vào `docs/05-testing/` (file kết quả mới) và cập nhật cột Hiện trạng của NFR-AIQ trong SRS.

### EV-26 (P1) — Phụ thuộc ai-service không ghim

> **Trạng thái:** đã xử lý 25/11/2026 qua E2E-05 (`~=` ghim, `pytest` chuyển sang `requirements-dev.txt`).

- **Vị trí:** `ai-service/requirements.txt` dùng `>=`, có `pytest` trong runtime.
- **Thay đổi:** ghim `~=` theo phiên bản đang chạy được (lấy từ `.venv`), tách `requirements-dev.txt`; Dockerfile chỉ cài runtime; CI cài cả hai.
- **Chấp nhận:** TC-MNT-05; test ai-service đạt.

### EV-27 (P2) — Quyền PostgreSQL và Redis

- **Thay đổi:** role `app_rw` (schema `public`), `agent_checkpoint` (chỉ schema `langgraph`), role migration có DDL; Redis `requirepass` và URL có mật khẩu; tách biến môi trường theo container để worker/beat không nhận secret không cần (`SEPAY_WEBHOOK_API_KEY`), ai-service không nhận `DATABASE_URL` nghiệp vụ.
- **Chấp nhận:** TC-OPS-04 đạt với role mới; script khởi tạo role trong `deploy/` hoặc `docker-entrypoint-initdb.d`.

### EV-28 (P2) — Header bảo mật và lưu token

- **Thay đổi:** CSP ở nginx (`default-src 'self'; img-src 'self' data: https://img.vietqr.io; connect-src 'self'; frame-ancestors 'none'` và điều chỉnh theo nhu cầu Next), HSTS trong cấu hình HTTPS. Refresh token chuyển sang cookie `HttpOnly; Secure; SameSite=Strict; Path=/api/v1/auth`, access token giữ trong bộ nhớ; CSRF không cần cho API Bearer nhưng cần cho endpoint refresh dùng cookie (kiểm `Origin`).
- **Chấp nhận:** TC-SEC-08; NFR-SEC-05.

### EV-29 (P2) — Route cũ

- **Thay đổi:** frontend chuyển hết sang route lồng nhau (đang còn dùng `/meetings/{id}/chat` cho lịch sử); thêm header `Deprecation` và `Sunset` cho `legacy_router`; sau một phiên bản thì xóa route cũ, `POST /meetings/{id}/chat` (đường Free đi qua `assistant/turns`) và regex `MEETING_SCOPED_PATH`.
- **Chấp nhận:** TC-OPS-03 (spec không còn route cũ); TC-ACL-01 cập nhật.

### EV-30 (P1) — Viết test cho test case `TODO`

- **Phạm vi tối thiểu (mức P1 trong tài liệu test):** TC-AUTH-02, 06, 12; TC-USER-04; TC-PROJ-01, 04..07; TC-MTG-04, 06; TC-AUD-12; TC-PROC-13, 14 (bảng chuyển trạng thái tham số hóa); TC-SUM-01..03; TC-SHR-01; TC-PLAN-02; TC-ACL-04; TC-SEC-12.
- **Frontend:** Vitest + Testing Library cho `useAssistant` (parse SSE), `useTranscriptOperations` (409); Playwright cho các UAT có `PW = Y` và mức `M` (mục 4 của UAT).
- **Chấp nhận:** cột Tự động hóa trong tài liệu test cập nhật; RTM cột Phủ cập nhật.

### EV-31 (P2) — Kiểm tra chất lượng tự động

- **Thay đổi:** mở rộng `mypy --strict` cho `app/services/processing`, `app/services/export`, `app/clients` (backend) và `app/agent` (ai-service); `pytest --cov --cov-fail-under=80` cho `services` và ai-service `app`; `import-linter` với hợp đồng ở mục 5.4; `gitleaks` trong CI.
- **Chấp nhận:** TC-MNT-02..04, TC-SEC-09.

---

## 5. Đánh giá cấu trúc code

Đánh giá theo bộ kiểm tra cấu trúc (dependency rule, cohesion/coupling, package principles, ISO/IEC 25010 maintainability) và mẫu tham chiếu cho FastAPI hexagonal và ứng dụng LangGraph + RAG.

### 5.1. Kết quả bộ kiểm tra

| # | Câu hỏi | backend-api | ai-service | frontend |
|---|---|---|---|---|
| 1 | Tầng trong import tầng ngoài? | Không: `domain/` thuần Python, service không dùng `HTTPException` | Không | Không áp dụng |
| 2 | Vòng import? | Không phát hiện | Không | Không |
| 3 | Sửa một tính năng chủ yếu trong một thư mục? | Một phần: tính năng rải ở `models/`, `schemas/`, `services/`, `endpoints/` (package by layer) | Có | Có cho component; hook và API phẳng |
| 4 | Gọi vào nội bộ module khác? | Một ít: `quota_service.subscriptions.get_current` trong pipeline (Law of Demeter) | `rag/` chứa cả tóm tắt | Không |
| 5 | Module ổn định có trừu tượng? | Tốt: Protocol cho AI client, indexer, retriever, probe | Tốt: Protocol cho ASR, LLM, embedder | — |
| 6 | Core test được không cần DB/mạng/LLM? | Phần lớn (fake AI, fake probe); service vẫn gắn `AsyncSession` | Có (fake model) | Hàm thuần có test |
| 7 | Một composition root? | `api/deps.py` (335 dòng, gom xác thực và wiring), `workers/container.py` | Lifespan + `deps.py` | `AppProviders` |
| 8 | God module? | `transcript_editor.py` (478 dòng), `deps.py` | Không | `app/page.tsx` (365 dòng), `AssistantPane.tsx`, `SpeakerTimeline.tsx`, `TranscriptFeed.tsx` (> 300 dòng) |
| 9 | Interface nhỏ, đặt phía consumer? | Có | `TurnContext.backend: Any` (EV-22) | DTO viết tay |
| 10 | Quy tắc được kiểm tự động? | Chưa (EV-31) | Chưa | Chưa |
| 11 | Tương xứng quy mô? | Có, không over-engineering | Có | Có |

Kết luận: không cần chuyển sang Clean Architecture đầy đủ hay chia theo feature module trong giai đoạn đồ án (chi phí sửa import, migration autogenerate, tài liệu chương 3–4 lớn hơn lợi ích). Chỉ làm mức gom nhóm dưới đây.

### 5.2. backend-api — mức đề xuất

```
app/
  api/
    deps/          auth.py (user, actor, policy, meeting_for), services.py (factory)   # tách deps.py
    internal_deps.py, error_handlers.py, v1/
  services/
    access_policy.py, event_bus.py                    # dùng chung
    assistant/     assistant_service, chat_service, agent_actions, agent_tools, artifact_service
    audio/         audio_service, audio_probe, audio_validation, storage_service
    transcript/    transcript_service, transcript_editor, change_set_recorder (tách từ editor), planner (đổi tên transcript_ops)
    retrieval/     retrieval_service, chunking
    identity/      auth_service, user_service
    action_items/  action_item_editor (dùng chung REST và agent, EV-21)
    meeting_service.py, project_service.py, summary_service.py
    billing/ export/ processing/                      # giữ nguyên
  clients/         ai_service_client.py, agent_stream.py (tách AgentStreamClient)
```

Đổi tên `services/transcript_ops.py` thành `services/transcript/planner.py` để không trùng tên với `schemas/transcript_ops.py`. Thêm module `transcript_queries` cho truy vấn segment lặp lại ở pipeline, export loader và agent tools.

### 5.3. ai-service — mức đề xuất (theo mẫu LangGraph + RAG hexagonal)

```
app/
  core/            config, auth, errors, logging
  llm/             factory.py (build_chat_model, EV-11), logging callback
  asr/             gladia.py, fake.py, protocols.py           # đổi tên từ pipelines/
  generation/      summary.py, answer.py, prompts.py           # tách từ rag/generator.py
  retrieval/       embeddings.py, protocols.py                 # phần còn lại của rag/
  agent/           state.py, graph.py, runner.py, tools.py, prompts.py, backend_client.py, checkpoint.py
  routers/         audio, embeddings, rag, agent
evaluation/        (mới, EV-25; không đóng gói vào image)
```

`research/vad.py` và test của nó chuyển ra `research/` ở gốc repo (đã có `research/asr-experiments/`) và thêm vào `.dockerignore`.

### 5.4. Hợp đồng kiến trúc cho `import-linter` (EV-31)

```ini
[importlinter:contract:domain-pure]
name = Domain không phụ thuộc framework
type = forbidden
source_modules = app.domain
forbidden_modules = fastapi, sqlalchemy, starlette, httpx

[importlinter:contract:services-no-http]
name = Service không import tầng API
type = forbidden
source_modules = app.services
forbidden_modules = app.api, fastapi

[importlinter:contract:layers]
name = Phân lớp
type = layers
layers =
    app.api
    app.services
    app.models
    app.domain
```

ai-service: `app.agent` không import `app.routers`; `app.generation` và `app.retrieval` không import `app.agent`.

### 5.5. frontend — mức đề xuất

- Route group `(app)` với layout chung (header, đăng xuất, guard) cho `/`, `/meetings`, `/live`, `/settings` (EV-21).
- Chuyển `lib/auth-context.tsx`, `lib/share-token.tsx` sang `components/providers/`.
- Tách `app/page.tsx` thành `UploadMeetingDialog`, `MeetingList`, `MeetingFilters`; logic lọc thành hàm thuần có test.
- Sinh type từ `docs/04-design/api-specification.yaml` bằng `openapi-typescript` vào `src/types/generated.ts`, kiểm trong CI (spec đổi mà frontend không đổi thì build fail); giữ `src/types/api.ts` chỉ cho kiểu UI.
- Gom chuỗi tiếng Việt thông báo lỗi theo `code` vào `lib/messages.ts` (NFR-USE-01).

---

## 6. Đánh giá agent (theo mẫu LangGraph)

### 6.1. Lựa chọn mẫu

Agent hiện là **ReAct một tác tử** (L4: `agent → tools → agent`, `tools_condition`) kết hợp **human-in-the-loop** (L10) thực hiện bằng bảng `agent_actions` thay vì `interrupt()`. Đây là lựa chọn **đúng và tối thiểu** cho bài toán:

- Đường đi không biết trước (hỏi đáp, tra id rồi đề xuất, tạo tài liệu) nên cần L4, chưa cần plan-and-execute hay multi-agent (chi phí token gấp nhiều lần mà không có lợi ích đo được).
- HITL qua DB tốt hơn `interrupt()` trong kiến trúc này: đề xuất được backend kiểm tra, xem trước, có hạn, bị vô hiệu khi revision đổi, và duyệt chạy đúng command layer như UI. Không cần giữ thread LangGraph mở chờ người dùng.
- Đường Free/Guest không dùng agent mà dùng RAG một lượt (L0), hợp lý về chi phí.

Không khuyến nghị đổi mẫu. Nếu sau này cần thêm tìm kiếm xuyên meeting, thêm công cụ `search_project` chứ không thêm agent con.

### 6.2. Bảng kiểm production hardening

| Hạng mục | Hiện trạng | Đánh giá |
|---|---|---|
| Checkpointer bền vững | `AsyncPostgresSaver`, schema riêng `langgraph`, `setup()` khi khởi động | Đạt; thiếu TTL/dọn checkpoint khi xóa meeting |
| Giới hạn vòng lặp | `recursion_limit=8` | Đạt; thiếu ngân sách token/thời gian mỗi lượt (AGT-14) |
| Quản lý ngữ cảnh | Không cắt/tóm tắt lịch sử | Chưa đạt (EV-03) |
| Retry | `RetryPolicy` cho lỗi kết nối, không retry ghi | Đạt (thiết kế đúng: không retry khi ghi có thể đã xảy ra) |
| Structured output, kiểm tra | Tham số công cụ Pydantic, lỗi trả về model | Đạt |
| Least privilege | Token ủy quyền 5 phút, một meeting, `aud=agent`; công cụ không nhận meeting id | Đạt (điểm mạnh) |
| Dữ liệu không tin cậy | Bao `<transcript>`, notice, system prompt | Đạt ở mức prompt; tầng ghi được bảo vệ bằng code |
| Duyệt hành động rủi ro | Mọi ghi là đề xuất | Đạt |
| Inject dependency | `configurable` + `Any` | Cần sửa (EV-22) |
| Truy vết | Log LLM có token, độ trễ | Một phần; chưa có trace theo `conversation_id` (NFR-OBS-04: Langfuse hoặc OpenTelemetry) |
| Đánh giá trajectory | Chỉ test luồng với mô hình kịch bản | Chưa đạt (EV-25, AEV) |
| Trích dẫn | Chỉ nhãn được trích mới thành citation | Đạt ở agent; nhãn trùng giữa lượt (EV-04) |
| Streaming | `messages` + `updates` | Đạt |

## 7. Đánh giá RAG (theo kỹ thuật RAG nâng cao)

### 7.1. Hiện trạng so với "production default"

| Bước | Production default | Hiện trạng | Đánh giá |
|---|---|---|---|
| Parsing | Giữ cấu trúc | Segment ASR có speaker, thời gian | Đạt (dữ liệu đã có cấu trúc) |
| Chunking | Structure-aware + metadata | Theo lượt nói, ≤ 512 token, metadata speaker/thời gian/segment ids | Đạt |
| Contextual enrichment | Header ngữ cảnh / contextual retrieval | Tiền tố `speaker:`; `context_window` tính nhưng bỏ | Một phần (EV-13) |
| Hybrid + RRF | BM25 + dense, k=60 | pgvector cosine + `ts_rank` `simple`, RRF k=60, một câu SQL, lọc meeting | Đạt; FTS không bỏ dấu (EV-13) |
| Rerank | Cross-encoder top 50–100 → 5–10 | Không | Chưa có (tùy chọn, đo trước khi bật) |
| Grounded generation | Chỉ từ ngữ cảnh, trích dẫn, cho phép từ chối | Prompt có, từ chối chuẩn | Đạt, trừ citation bịa (EV-01) |
| Query transform | Condense câu hỏi nối tiếp | Không | Chưa có (EV-12) |
| Kiểm tra faithfulness | Kiểm claim–nguồn | Không | Tùy chọn sau khi có đánh giá |
| Đánh giá | Golden set, RAGAS, CI | Không | Chưa có (EV-25) |
| Bảo mật | Lọc ACL trong truy vấn, dữ liệu không tin cậy | Lọc `meeting_id` trong SQL, backend kiểm quyền trước | Đạt (điểm mạnh) |
| Embedding | Model phù hợp ngôn ngữ, đúng prefix | `multilingual-e5-small` 384 chiều, prefix `query:`/`passage:` | Đạt cho CPU; cân nhắc `multilingual-e5-base` nếu Recall@5 < 0,8 |

### 7.2. Thứ tự cải tiến

Theo nguyên tắc "chẩn đoán trước, thêm kỹ thuật sau": (1) EV-01 sửa đúng; (2) EV-25 dựng bộ đo và lấy mốc; (3) EV-13 bước 1 (unaccent) và EV-12 (condense) — hai lỗi có nguyên nhân rõ với tiếng Việt và hội thoại; (4) EV-13 bước 2 (sentence-window); (5) chỉ khi Recall@5 hoặc citation precision dưới ngưỡng mới thử rerank hoặc embedding lớn hơn. Không cần GraphRAG/RAPTOR: phạm vi truy hồi là một cuộc họp (vài trăm đến vài nghìn chunk).

---

## 8. Không được thay đổi

- Transactional outbox + `FOR UPDATE SKIP LOCKED` + job idempotent.
- `MeetingAccessPolicy` là seam phân quyền duy nhất cho REST, worker và agent.
- Token ủy quyền cho agent (`aud`, `scope`, 5 phút) và việc token không bao giờ vào state của model.
- Đề xuất được đọc lại từ DB trước khi gửi client; mọi ghi của agent phải qua người dùng duyệt và `TranscriptEditor.apply`.
- Optimistic concurrency bằng `expected_revision` + change set có revert.
- Hybrid retrieval trong một câu SQL lọc theo meeting; ai-service chỉ embedding, không giữ transcript.
- Error envelope thống nhất, domain error không phụ thuộc FastAPI.
- Contract test OpenAPI.
- Không bao giờ sinh dữ liệu demo ngoài `ENVIRONMENT=development` + engine mock.

## 9. Kế hoạch thực hiện

| Đợt | Hạng mục | Điều kiện hoàn thành |
|---|---|---|
| 1 — Đúng và an toàn (trước demo) | EV-01, EV-07, EV-16, EV-18, EV-08, EV-21 (a, b, c) | Test case liên quan đạt; UAT-AUTH-05, 07, UAT-TR-07, 08, UAT-SHR-05 chuyển Ready |
| 2 — Bền khi có tải | EV-02, EV-09, EV-06, EV-17, EV-15, EV-14 | TC-REL-01, TC-PERF-06, TC-SEC-04, TC-OPS-06 đạt |
| 3 — Chức năng UI còn thiếu và test | EV-21 (d, e), EV-30, EV-19, EV-11, EV-26 | UAT mức M Ready 100%; Playwright chạy trong CI |
| 4 — Chất lượng AI | EV-25, EV-03, EV-04, EV-22, EV-12, EV-13, EV-20 | Báo cáo đánh giá đầu tiên; NFR-AIQ có số đo |
| 5 — Vận hành và cấu trúc | EV-10, EV-05, EV-27, EV-28, EV-29, EV-24, EV-31, EV-23 | TC-SEC-07, 08; import-linter, coverage trong CI |

## 10. Definition of Done cho mỗi hạng mục

1. Code theo quy tắc mục 0.1; không còn `TODO` hay code chết do thay đổi để lại.
2. Test mới cho mọi test case được nêu trong "Chấp nhận" đạt; toàn bộ test backend (SQLite và PostgreSQL), ai-service, frontend đạt; số test không giảm.
3. `ruff`, `mypy` (phạm vi hiện tại và phạm vi mở rộng nếu hạng mục yêu cầu), `next lint`, `tsc`, `next build`, `alembic check` sạch.
4. `api-specification.yaml` được sinh lại nếu đổi API.
5. Tài liệu: trạng thái yêu cầu trong `srs.md`, cột Phủ trong `traceability-matrix.md`, cột Tự động hóa/Sẵn sàng trong tài liệu test, và mục tương ứng của file này (ghi "Đã xử lý ngày ..., commit ...") được cập nhật.
6. Báo cáo ngắn cho người dùng: đã làm gì, test nào chạy, test nào chưa chạy được và vì sao.
