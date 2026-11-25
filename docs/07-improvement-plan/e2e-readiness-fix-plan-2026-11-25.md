# KẾ HOẠCH SỬA CODE ĐỂ CHẠY END-TO-END ỔN ĐỊNH

Ngày lập: 25/11/2026. Nhánh: `refactor/phase-1-security-and-processing` (commit `dcd3849`).
Đối tượng đọc: agent code thực thi. Tài liệu này **bổ sung** cho `system-evaluation-2026-11-18.md` (danh sách EV-01..EV-31). Hạng mục ở đây đánh mã `E2E-xx`; khi trùng với một EV, ghi rõ "gộp với EV-xx" và làm theo cả hai tiêu chí chấp nhận.

Nguồn đánh giá: đọc code ba service, chạy bộ test hiện có, tra tài liệu nhà cung cấp (Gemini, Gladia, LangChain qua Context7) và thực hành tốt về outbox/Celery, health check, E2E test (nguồn ở mục 9). Áp dụng skill `langgraph-agent-patterns`, `advanced-rag-pipelines`, `clean-architecture-folder-structure`.

---

## 0. Hướng dẫn cho agent thực hiện

### 0.1. Quy tắc bắt buộc

Giữ nguyên toàn bộ mục 0.1 và mục 8 ("Không được thay đổi") của `system-evaluation-2026-11-18.md`. Tóm tắt:

1. Không đổi kiến trúc tổng thể: monorepo 3 service, backend sở hữu dữ liệu và phân quyền, ai-service không ghi DB nghiệp vụ, outbox + bảng job, `MeetingAccessPolicy` là seam phân quyền duy nhất, agent chỉ tạo đề xuất (human-in-the-loop).
2. Type hints đầy đủ, Google-style docstring cho mọi public function/class/method, comment ít, không emoji trong code/log, lỗi nghiệp vụ là lớp con `DomainError` (backend) hoặc `ServiceError` (ai-service).
3. Mọi tích hợp bên ngoài đi qua Protocol/port có sẵn (`AudioProcessorProtocol`, `LLMClientProtocol`, `EmbeddingProviderProtocol`, `AudioProbe`, `AIServiceClient`). Thêm adapter mới, không sửa nơi gọi.
4. Mỗi hạng mục phải có test. Số test chỉ được tăng.
5. Đổi endpoint công khai thì chạy `python scripts/export_openapi.py` trong `backend-api`. Đổi model thì tạo Alembic revision mới (`0008_...`), không sửa revision cũ.
6. Luôn dùng đường dẫn tuyệt đối trong lệnh shell. Không chạy `ruff --fix` ngoài thư mục service.
7. Tài liệu tiếng Việt trong `docs/`. Không commit/push khi người dùng chưa yêu cầu.

### 0.2. Thứ tự làm

Làm theo mục 7 (đợt). Đợt A là điều kiện để luồng E2E chạy được với nhà cung cấp thật; đợt B để chạy lặp lại không lỗi ngẫu nhiên; đợt C là bộ test E2E tự động; đợt D là chất lượng AI.

### 0.3. Lệnh kiểm tra

Dùng nguyên mục 0.2 của `system-evaluation-2026-11-18.md`. Bổ sung sau đợt C:

```bash
# E2E offline (mock ASR/LLM, fake embedding), cần Docker
docker compose -f /Users/plxg/workspace/meeting-voice-assistant/docker-compose.yml -f /Users/plxg/workspace/meeting-voice-assistant/docker-compose.e2e.yml up -d --build --wait
cd /Users/plxg/workspace/meeting-voice-assistant/frontend && pnpm exec playwright test

# E2E không cần Docker (máy dev hiện tại không có Docker daemon)
/Users/plxg/workspace/meeting-voice-assistant/scripts/dev-local.sh up
/Users/plxg/workspace/meeting-voice-assistant/.venv/bin/python /Users/plxg/workspace/meeting-voice-assistant/scripts/e2e_smoke.py --base-url http://127.0.0.1:8000
```

### 0.4. Mốc kiểm tra hiện tại (25/11/2026)

| Bộ test | Kết quả |
|---|---|
| backend-api (SQLite) | 458 đạt, 7 bỏ qua |
| ai-service | 83 đạt, 1 bỏ qua |
| frontend (`npm test`) | đạt |

Sau đợt B (25/11/2026): backend 518 đạt + 7 bỏ qua (SQLite) và 525 đạt (PostgreSQL); ai-service 125 đạt + 1 bỏ qua và 126 đạt (có PostgreSQL checkpointer); frontend 26 đạt; `ruff`, `eslint`, `tsc`, `mypy` sạch; `alembic upgrade head` và `alembic check` sạch trên DB trống ở revision `0008`.

Sau đợt A (25/11/2026): backend 468 đạt + 7 bỏ qua (SQLite) và 475 đạt (PostgreSQL); ai-service 109 đạt + 1 bỏ qua (SQLite/in-memory) và 110 đạt (có PostgreSQL checkpointer); frontend 25 đạt; `ruff`, `eslint`, `tsc`, `next build` sạch; `alembic upgrade head` + `alembic check` sạch trên DB trống.
| E2E trình duyệt / smoke API | **chưa có** |
| Docker trên máy dev | daemon không chạy; `ffprobe` và `pg_ctl` có sẵn qua Homebrew |

Unit/integration test xanh nhưng **chưa từng chạy luồng thật** với Gladia/Gemini và trình duyệt. Các lỗi dưới đây không bị test hiện có bắt vì test dùng fake.

---

## 1. Kết luận

Kiến trúc nền (outbox, job table, state machine, Protocol + adapter, agent HITL) đúng hướng, **không cần viết lại**. Luồng E2E hiện **không chạy được với cấu hình mặc định** vì bốn lỗi chặn:

1. **Model LLM đã bị khai tử.** `gemini-2.0-flash` bị Google tắt từ 01/06/2026, mà tên này hard-code ở hai nơi. Tóm tắt, hỏi đáp RAG và agent đều lỗi. (E2E-01)
2. **Đổi sang Gemini 3.x qua `ChatOpenAI` vẫn hỏng agent.** Gemini 3 bắt buộc gửi lại `thought_signature` ở lượt gọi tool thứ hai. `langchain-openai` (bản 1.8.0 đang cài) làm rơi trường này, nên lượt thứ hai trả 400. (E2E-02)
3. **Ghi âm trực tiếp ở trang `/live` bị FAILED.** Chrome MediaRecorder sinh WebM không có duration trong header; `FfprobeAudioProbe` báo "The recording duration could not be determined." (E2E-03)
4. **Chế độ mock không chạy offline được.** `AUDIO_PIPELINE_ENGINE=mock` thay ASR và LLM nhưng embedding vẫn phải tải `intfloat/multilingual-e5-small` từ Hugging Face. Không có mạng hoặc torch thì bước index lỗi, chat không truy hồi được. Vì vậy không dựng được E2E tự động trong CI. (E2E-04)

Ngoài ra có các vấn đề làm E2E chập chờn: ai-service khởi động chậm (torch CUDA, tải model mỗi lần), health check backend luôn `healthy`, Celery thiếu time limit, pipeline giữ khóa hàng qua lời gọi mạng, compose dev thiếu biến và healthcheck.

---

## 2. Luồng E2E mục tiêu

```
[Trình duyệt]
  1. Đăng ký / đăng nhập                      POST /api/v1/auth/register|login
  2. Tạo cuộc họp, tải tệp hoặc ghi âm /live   POST /api/v1/audio/upload  -> lưu STORAGE_ROOT, ghi outbox
[celery-beat] dispatch_outbox mỗi 2 giây    -> gửi task run_processing_job
[celery-worker]
  3. TRANSCRIBE: probe/chuẩn hóa audio -> ai-service POST /audio/transcribe (Gladia upload + job)
                 poll GET /audio/transcribe/{id} -> lưu segment, revision+1, phát TranscriptReplaced
  4. SUMMARIZE:  ai-service POST /summarize (LLM)       } chạy song song
  5. INDEX:      chunk -> ai-service POST /embeddings -> pgvector } -> meeting READY, trừ quota
[Trình duyệt] useMeeting poll trạng thái -> hiển thị transcript, summary, action items
  6. Sửa transcript (expected_revision), hoàn tác
  7. Hỏi đáp RAG                               POST chat
  8. Trợ lý agent (SSE)                         backend -> ai-service /agent/turn -> /internal/* -> đề xuất -> duyệt
  9. Xuất DOCX/SRT/VTT/TXT/JSON, chia sẻ link, nâng cấp gói (VietQR + webhook SePay)
```

Tiêu chí "E2E chạy tốt": bước 1–9 chạy hết trong cả hai chế độ (offline mock và nhà cung cấp thật) bằng một lệnh, lặp lại 5 lần liên tiếp không lỗi, có test tự động cho chế độ offline trong CI.

---

## 3. Danh sách hạng mục

| ID | Ưu tiên | Nhóm | Vấn đề | Vị trí chính | Gộp với | Ước lượng |
|---|---|---|---|---|---|---|
| E2E-01 | P0 | Cấu hình AI | Tên model hard-code, `gemini-2.0-flash` đã bị tắt | `ai-service/app/core/config.py:65`, `app/rag/llm_client.py:63` | EV-11 | 0,5 ngày |
| E2E-02 | P0 | Agent | Gemini 3 qua `ChatOpenAI` mất `thought_signature` | `ai-service/app/agent/llm.py` | EV-11 | 1 ngày |
| E2E-03 | P0 | Audio | WebM từ trình duyệt không có duration | `backend-api/app/services/audio_probe.py:99`, `frontend/src/app/(app)/live/page.tsx` | — | 1 ngày |
| E2E-04 | P0 | Testability | Mock mode vẫn cần model embedding thật | `ai-service/app/main.py:38`, `app/deps.py`, `app/rag/` | — | 0,5 ngày |
| E2E-05 | P0 | Vận hành | ai-service khởi động chậm, image nặng | `ai-service/Dockerfile`, `requirements.txt`, compose | EV-26 | 1 ngày |
| E2E-06 | P0 | Vận hành | Hợp đồng biến môi trường và compose dev thiếu/lệch | `.env.example`, `docker-compose*.yml` | — | 0,5 ngày |
| E2E-07 | P1 | Reliability | Health check backend giả, không có readiness | `backend-api/app/main.py:100` | EV-15 | 0,5 ngày |
| E2E-08 | P1 | Reliability | Celery thiếu time limit, không có reaper job treo | `backend-api/app/workers/` | EV-17 | 1 ngày |
| E2E-09 | P1 | Reliability | Pipeline giữ `FOR UPDATE` qua lời gọi AI/ffprobe | `services/processing/pipeline.py:122` | EV-02 | 2 ngày |
| E2E-10 | P1 | Performance | SSE trợ lý giữ phiên DB; pool không cấu hình | `endpoints/assistant.py`, `core/database.py:30` | EV-09 | 1 ngày |
| E2E-11 | P1 | AI correctness | Tóm tắt không ép JSON, không kiểm schema, timeout ngắn với model có thinking | `ai-service/app/rag/generator.py:86`, `llm_client.py` | EV-19 | 0,5 ngày |
| E2E-12 | P1 | Dev experience | Không chạy được toàn hệ thống khi không có Docker | `scripts/` (mới) | — | 0,5 ngày |
| E2E-13 | P1 | Test | Không có smoke test API và E2E trình duyệt | `scripts/e2e_smoke.py`, `frontend/e2e/`, CI | EV-30 | 3 ngày |
| E2E-14 | P1 | Observability | Lỗi xử lý khó lần ra khi chạy E2E | `main.py` middleware, worker, UI banner | EV-14 | 0,5 ngày |
| E2E-15 | P2 | AI evaluation | Chưa có golden set và harness đo RAG/agent trên model thật | `evaluation/` (mới) | EV-25, EV-12, EV-13, EV-03, EV-04 | 3 ngày |

---

## 4. Chi tiết hạng mục

### E2E-01 (P0) — Tên model LLM cấu hình được, bỏ model đã khai tử

> **Trạng thái: Đã xử lý ngày 25/11/2026.** Test: `ai-service/tests/test_config.py`, `test_llm_client.py`, `test_health.py`.
> Khác kế hoạch: `LLM_MODEL` mặc định rỗng và được suy ra theo nhà cung cấp qua `AISettings.effective_llm_model` (`gemini-3.6-flash` hoặc `gpt-4o-mini`), vì một mặc định Gemini sẽ sai khi `LLM_PROVIDER=openai`. `LLM_REASONING_EFFORT` chỉ gửi cho Gemini (OpenAI từ chối tham số này với model không suy luận). `/health` trả thêm `llm_model`, `agent_llm_model`.

**Hiện trạng.** `AISettings.llm_model_name` (`ai-service/app/core/config.py:65`) và `OpenAICompatibleLLMClient.model_name` (`app/rag/llm_client.py:63`) cùng trả `"gemini-2.0-flash"` / `"gpt-4o-mini"`. Trang deprecations chính thức của Gemini API ghi `gemini-2.0-flash` và `gemini-2.0-flash-001` đã tắt từ 01/06/2026, thay bằng `gemini-3.6-flash`. `gemini-2.5-flash` cũng sẽ tắt từ 01/12/2026. `gemini-2.5-flash-lite` hiện chưa có ngày tắt.

**Thay đổi.**
1. Thêm vào `AISettings`:
   - `llm_model: str = "gemini-3.6-flash"` (env `LLM_MODEL`): model cho tóm tắt và RAG.
   - `agent_llm_model: str = ""` (env `AGENT_LLM_MODEL`): rỗng thì dùng `llm_model`.
   - `llm_timeout_seconds: float = 120.0` (env `LLM_TIMEOUT_SECONDS`).
   - `llm_reasoning_effort: Literal["none", "low", "medium", "high"] = "low"` (env `LLM_REASONING_EFFORT`). Gemini qua endpoint OpenAI-compatible nhận tham số `reasoning_effort`; mức thấp giữ độ trễ chấp nhận được cho tóm tắt.
2. Xóa property `llm_model_name` ở config và `model_name` cứng ở `OpenAICompatibleLLMClient`. Client nhận `model: str` qua constructor; `deps.build_llm_client` truyền `ai_settings.llm_model`. Chỉ còn **một** nguồn sự thật cho tên model.
3. Validator: nếu `llm_model` bắt đầu bằng `gemini-2.0` thì từ chối khởi động (mọi môi trường), thông báo đổi `LLM_MODEL`. Danh sách tiền tố bị chặn đặt thành hằng `RETIRED_MODEL_PREFIXES`.
4. Ghi model thực tế vào log `llm_call` (đã có trường `model`) và trả trong `/health` (`"llm_model": ...`) để soát khi chạy E2E.
5. Thêm `LLM_MODEL`, `AGENT_LLM_MODEL`, `LLM_TIMEOUT_SECONDS`, `LLM_REASONING_EFFORT` vào `.env.example`, `docker-compose.yml`, `docker-compose.prod.yml`, tài liệu triển khai mục 2.

**Chấp nhận.**
- Test: `llm_model` lấy từ env; client gửi đúng `model` trong payload (dùng `httpx.MockTransport`); `LLM_MODEL=gemini-2.0-flash` làm `AISettings()` raise `ValueError`.
- Smoke thật (thủ công, có key): `POST /summarize` trên ai-service trả 200 với transcript mẫu.

### E2E-02 (P0) — Adapter chat model cho agent giữ `thought_signature`

> **Trạng thái: Đã xử lý ngày 25/11/2026, chưa có smoke với key thật.** Test: `ai-service/tests/test_agent_router.py` (chọn adapter, nhiệt độ, mức suy luận, round-trip serializer).
> Khác kế hoạch: test round-trip chạy trên `JsonPlusSerializer` (bộ tuần tự hóa mà cả `InMemorySaver` lẫn `AsyncPostgresSaver` dùng) thay vì dựng đồ thị. `langchain-google-genai==4.5.2` đã ghim trong `requirements.txt`. `reasoning_effort` của `ChatGoogleGenerativeAI` không nhận `none`, nên `none` và rỗng nghĩa là không truyền. **Việc còn lại:** chạy một lượt agent có từ hai lần gọi công cụ với `GEMINI_API_KEY` thật và xác nhận streaming token qua `stream_mode="messages"` hoạt động với adapter mới.

**Hiện trạng.** `app/agent/llm.py` dựng `ChatOpenAI(base_url=<Gemini OpenAI-compatible>)`. Với Gemini 3, lượt sau khi gọi tool phải gửi lại `extra_content.google.thought_signature` của từng tool call; `langchain-openai` không parse và không serialize trường này (issue langchain-ai/langchain #37347, #34056), nên vòng ReAct của agent gặp `400 Function call is missing a thought_signature`. `ChatGoogleGenerativeAI` (gói `langchain-google-genai`) lưu chữ ký trong `additional_kwargs` và gắn lại khi replay lịch sử (đã kiểm qua Context7), nên đi qua checkpointer vẫn giữ được.

**Thay đổi.**
1. Thêm `langchain-google-genai` (ghim phiên bản cụ thể, xem E2E-05) vào `ai-service/requirements.txt`.
2. Sửa `build_chat_model()` thành factory chọn adapter theo `llm_provider`:
   - `gemini` → `ChatGoogleGenerativeAI(model=agent_model, api_key=SecretStr(...), timeout=..., max_retries=1)`. **Không** truyền `temperature` cho model Gemini 3 trở lên (thư viện tự đặt `None`; nhiệt độ thấp với Gemini 3 có thể gây lặp vô hạn và suy luận kém).
   - `openai` → giữ `ChatOpenAI` như cũ, model lấy từ config.
   - Mock → `FakeAgentChatModel` như cũ.
3. Giữ chữ ký hàm `build_chat_model() -> BaseChatModel`; `graph.py`, `runner.py` không đổi.
4. Kiểm tra serializer của checkpointer Postgres giữ nguyên `additional_kwargs` của `AIMessage` (mặc định `JsonPlusSerializer` có giữ). Viết test round-trip: lưu một `AIMessage` có `additional_kwargs["__gemini_function_call_thought_signatures__"]` qua checkpointer rồi đọc lại.
5. Phương án tạm nếu chưa kịp đổi adapter: đặt `AGENT_LLM_MODEL=gemini-2.5-flash-lite` (dòng 2.5 không bắt buộc chữ ký). Ghi rõ trong `.env.example` đây là phương án tạm.

**Chấp nhận.**
- Unit: factory trả đúng lớp theo provider; không truyền `temperature` cho Gemini 3.
- Test round-trip checkpointer (dùng `AGENT_TEST_PG_URL` khi có, không thì `InMemorySaver`).
- Smoke thật: một lượt agent cần ít nhất 2 lần gọi tool (ví dụ "tìm đoạn nói về ngân sách rồi đề xuất action item") chạy hết, sinh đề xuất, duyệt được.
- Cập nhật `docs/05-testing/test-cases-agent-rag.md` (AGT-*) cột Tự động hóa.

### E2E-03 (P0) — Chuẩn hóa audio từ trình duyệt

> **Trạng thái: Đã xử lý ngày 25/11/2026** (UAT thủ công trên Chrome và Safari ở `/live` chưa làm). Test: `backend-api/tests/test_audio_normalizer.py`, `test_audio_probe.py`, `test_processing.py`; `frontend/tests/recording-format.test.ts`.
> Khác kế hoạch: (1) không làm nhánh dự phòng giải mã để đo duration; file không sửa được thì meeting `failed` ở bước `probe` với thông báo rõ. (2) `UnknownDurationError` (lớp con của `ValidationFailedError`) mang tên container; `AudioNormalizer.normalize` trả kích thước mới hoặc `None`, và pipeline cập nhật `audio_files.file_size_bytes`. (3) File WebM kiểu Chrome được sinh lúc chạy test bằng `ffmpeg -live 1`, không commit file nhị phân. (4) Sửa thêm hai lỗi ở `/live`: chờ sự kiện `stop` của `MediaRecorder` thay vì `setTimeout(600)` (mất đoạn cuối khi máy chậm) và tắt các track micro sau khi dừng.
> Đã kiểm chứng thủ công: WebM kiểu Chrome qua toàn luồng thật (xem mục 10) được remux, file lưu có duration 3,008 giây.

**Hiện trạng.** Trang `/live` ghi bằng `MediaRecorder.start(1000)` (chế độ chia chunk) và luôn đóng gói `new Blob(chunks, { type: "audio/webm" })`. Chrome ghi WebM dạng stream: không có `Duration`, không có `Cues`. `FfprobeAudioProbe` đọc `format.duration` hoặc `stream.duration`, cả hai rỗng → `INVALID_AUDIO_CONTENT` → meeting FAILED ở stage `probe`. Safari ghi `audio/mp4` nhưng bị gán nhãn webm. Ngoài ra file thiếu `Cues` thì thanh tua của `SpeakerTimeline` không tua được.

**Thay đổi (backend).**
1. Thêm port `AudioNormalizer` cạnh `AudioProbe` trong `app/services/audio_probe.py` (hoặc file mới `audio_normalizer.py`):
   ```python
   class AudioNormalizer(Protocol):
       async def normalize(self, path: Path) -> None: ...
   ```
   Adapter `FfmpegAudioNormalizer`: chạy `ffmpeg -nostdin -v error -i <in> -c copy -cues_to_front 1 -f webm <tmp>` (remux không mã hóa lại), rồi `os.replace(tmp, in)` để giữ nguyên `storage_key`. Chỉ chạy khi container là WebM/Matroska. Chạy subprocess bằng `asyncio.create_subprocess_exec`, có timeout (ví dụ 120 giây), lỗi thì raise `ValidationFailedError`.
2. Trong `MeetingProcessingPipeline._probe_audio`: probe lần đầu; nếu thiếu duration và là WebM thì gọi `normalizer.normalize(...)` rồi probe lại. Inject normalizer qua constructor và `workers/container.build_pipeline`.
3. Fallback cuối trong `FfprobeAudioProbe`: nếu vẫn thiếu duration, chạy `ffprobe -v error -count_packets -show_entries stream=duration_ts,time_base,nb_read_packets` hoặc giải mã `ffmpeg -i <f> -f null -` và đọc `time=` cuối cùng. Chọn một cách, có test.
4. Lưu ý quyền ghi: ai-service mount storage `:ro`, nên remux phải ở backend worker (đã mount rw).

**Thay đổi (frontend).**
1. Chọn MIME khi ghi: thử lần lượt `audio/webm;codecs=opus`, `audio/mp4`, `audio/ogg;codecs=opus` bằng `MediaRecorder.isTypeSupported`; truyền `{ mimeType }`.
2. Blob dùng `mediaRecorder.mimeType`; tên file có đuôi đúng (`.webm`, `.m4a`, `.ogg`) để qua `ALLOWED_AUDIO_EXTENSIONS`.
3. Không dùng thư viện vá duration phía client (chỉ ghi Duration, không có Cues, và làm hỏng MP4 của Safari).

**Chấp nhận.**
- Fixture `backend-api/tests/fixtures/chrome_stream.webm` (vài giây, sinh bằng `ffmpeg -f lavfi -i sine=d=3 -c:a libopus -live 1 -f webm` để mô phỏng thiếu duration). Test: probe thất bại trước normalize, thành công sau normalize, `duration_seconds > 0`. Đánh dấu skip khi không có ffmpeg.
- Test pipeline: meeting đi tới `TRANSCRIBING` thay vì `FAILED` với file này (fake AI client).
- UAT thủ công: ghi 30 giây trên Chrome và Safari ở `/live`, meeting về READY, thanh tua hoạt động.

### E2E-04 (P0) — Chế độ mock chạy offline hoàn toàn

> **Trạng thái: Đã xử lý ngày 25/11/2026.** Test: `ai-service/tests/test_fake_embeddings.py`, `test_config.py`.
> Khác kế hoạch: `EMBEDDING_ENGINE` nhận `auto|local|fake`; `auto` (mặc định) chọn vector giả khi `AUDIO_PIPELINE_ENGINE=mock`. Bản mock của ASR trả 10 lượt nói có "ngân sách", "hạn chót". Kiểm chứng thật: ai-service khởi động với `HF_HUB_OFFLINE=1` ở chế độ mock, `/embeddings` trả `fake-hash-384`, truy hồi trên pgvector cho câu hỏi không dấu trả đúng đoạn nói về hạn chót.

**Hiện trạng.** `main.lifespan` bỏ qua `embedder.load()` khi mock, nhưng `get_embedder` vẫn trả `EmbeddingModelWrapper`, và `encode()` gọi `load()` lười → tải model từ Hugging Face trong request `/embeddings`. Không mạng thì bước INDEX lỗi, `index_status=FAILED`, chat không có ngữ cảnh.

**Thay đổi.**
1. Thêm `FakeEmbeddingProvider` trong `ai-service/app/rag/fake.py`: vector 384 chiều xác định từ hash token (ví dụ băm từng từ vào bucket, cộng dồn, chuẩn hóa L2). Câu có nhiều từ chung cho cosine cao, đủ để test truy hồi có nghĩa.
2. Thêm `embedding_engine: Literal["local", "fake"] = "local"` (env `EMBEDDING_ENGINE`). Validator: `fake` bị chặn ở production. Mặc định khi `AUDIO_PIPELINE_ENGINE=mock` và không đặt `EMBEDDING_ENGINE` thì dùng `fake`.
3. `lifespan` chọn adapter qua một hàm factory `build_embedder()` (đặt cùng `deps.py`), không rẽ nhánh rải rác.
4. `FakeAudioProcessor` trả segment có nội dung tiếng Việt đủ dài (ít nhất 2 người nói, 8–10 câu, có cụm "ngân sách", "hạn chót") để test RAG/agent có dữ liệu thật để truy hồi.

**Chấp nhận.**
- Test: với mock, `/embeddings` không import `sentence_transformers` (patch `sys.modules` để import lỗi vẫn pass).
- Test: hai câu chung từ có cosine lớn hơn hai câu khác hẳn.
- Toàn bộ luồng ở mục 2 chạy với mạng tắt (E2E-13).

### E2E-05 (P0) — ai-service khởi động nhanh, image gọn

> **Trạng thái: Đã xử lý ngày 25/11/2026, image chưa được build** (máy này không có Docker daemon). Đã kiểm: `pip check` sạch với bộ ghim, `pip install --dry-run -r requirements-dev.txt` không xung đột, wheel `torch 2.15.0+cpu` có cho cp312 trên x86_64 và aarch64, `docker compose config` đạt.
> Khác kế hoạch: (1) ghim bằng `~=X.Y.Z` như backend thay vì `==`. (2) Bỏ khỏi runtime các gói ai-service không import (`sqlalchemy`, `asyncpg`, `pgvector`), `numpy` chỉ còn ở `requirements-dev.txt`, và bỏ `ffmpeg` khỏi image ai-service (không có chỗ nào gọi). (3) Dockerfile nhiều tầng: tầng build cài torch CPU, tải sẵn model vào `/opt/hf` (build arg `EMBEDDING_MODEL_NAME`), tầng chạy chỉ có curl, venv và model; `HF_HUB_OFFLINE=1`. (4) Chạy bằng user `app` uid 10001 ở cả backend và ai-service (cùng uid để volume `meeting_storage` ghi được ở backend, đọc được ở ai-service), frontend dùng user `node`. (5) `celery-beat` ghi lịch ra `/tmp/celerybeat-schedule`. (6) CI cài torch CPU rồi `requirements-dev.txt`, nên `pip-audit` kiểm đúng bộ phụ thuộc thật. (7) Prod: `start_period: 180s` cho ai-service và truyền build arg model.
> **Cần làm khi có Docker:** build ba image, kiểm tra kích thước và thời gian khởi động ai-service khi không có mạng, và chạy `docker compose up`. **Volume đã tồn tại thuộc root** sẽ không ghi được sau khi nâng cấp image: chạy một lần `docker run --rm -v <project>_meeting_storage:/data alpine chown -R 10001:10001 /data` (xem runbook mục 13).

**Hiện trạng.** `torch>=2.2.0` cài từ PyPI trên Linux amd64 kéo bản CUDA (vài GB). Model embedding tải lúc khởi động, không có volume cache, nên mỗi lần tạo lại container tải lại. `docker-compose.prod.yml` đặt `start_period: 20s` và `celery-worker` chờ `ai-service: service_healthy`, nên lần đầu worker có thể không lên. `requirements.txt` dùng `>=` và có `pytest` trong runtime (EV-26).

**Thay đổi.**
1. Tách `requirements.txt` (runtime, ghim `==`) và `requirements-dev.txt` (pytest, pytest-asyncio, pytest-mock). Dockerfile chỉ cài runtime.
2. Cài torch bản CPU: `pip install --index-url https://download.pytorch.org/whl/cpu torch==<ver>` trước khi cài phần còn lại.
3. Tải sẵn model trong image ở một stage riêng: `RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('intfloat/multilingual-e5-small')"` với `HF_HOME=/opt/hf`. Đặt `HF_HUB_OFFLINE=1` ở runtime để không gọi mạng. Nếu không muốn image to, dùng volume `hf_cache:/opt/hf` thay thế.
4. Healthcheck ai-service: `start_period: 180s`. `/health` trả 200 cả khi `degraded` (đúng, để worker vẫn lên và job lỗi rõ ràng), nhưng compose của worker chỉ cần `service_started` cho ai-service; readiness thật xem E2E-07.
5. Chạy container bằng user không root (gộp với EV-10).

**Chấp nhận.**
- `docker compose build ai-service` không tải gói `nvidia-*`. Kích thước image ghi vào tài liệu triển khai.
- Khởi động lại container ai-service tới `healthy` dưới 60 giây khi không có mạng (model đã có trong image).
- CI cài `requirements-dev.txt` cho ai-service.

### E2E-06 (P0) — Hợp đồng biến môi trường và compose

> **Trạng thái: Đã xử lý ngày 25/11/2026** (không gồm phần E2E-05 và E2E-07 nêu bên dưới). Kiểm tra: `docker compose config -q` đạt cho cả hai compose với `.env.example`; test `test_settings_read_the_repository_root_env_file_and_let_the_local_one_win` ở cả hai service.
> Đã làm: `env_file=("../.env", ".env")`; `.env.development.example` (chạy local, mock offline); compose dev dùng YAML anchor, có healthcheck và truyền đủ biến AI; service `migrate` một lần ở cả hai compose, bỏ `alembic upgrade head` khỏi `CMD` image backend; healthcheck postgres theo biến; build arg `NEXT_PUBLIC_BACKEND_API_URL` cho image frontend; `.env.development` vào `.gitignore`.
> Thêm so với kế hoạch: `tests/__init__.py` của hai service ép `ENVIRONMENT=test` để một `.env` ở gốc repo (ví dụ bản production) không làm test lỗi khi khởi tạo settings.
> Để lại: healthcheck vẫn gọi `/health` (đổi sang `/health/live` khi làm E2E-07); `start_period` 180 giây của ai-service production và CPU-only torch thuộc E2E-05 (dev compose đã đặt `start_period: 120s`). **Chưa chạy `docker compose up`** vì máy này không có Docker daemon.

**Hiện trạng.**
- `docker-compose.yml` (dev) không truyền cho ai-service: `GLADIA_BASE_URL`, `EMBEDDING_MODEL_NAME`, `DEVICE`, `AGENT_RECURSION_LIMIT`, và các biến mới ở E2E-01/E2E-04.
- `AISettings` đọc `env_file=".env"` trong thư mục service, còn `.env` nằm ở gốc repo. Chạy ngoài Docker thì không đọc được key.
- `BACKEND_API_URL` mặc định `http://backend-api:8000`: chạy local ngoài Docker thì agent không gọi lại được backend.
- Dev compose: backend-api, ai-service không có healthcheck; `celery-worker` chỉ chờ `backend-api: service_started` nên có thể chạy trước khi `alembic upgrade head` xong.
- Healthcheck postgres hard-code `pg_isready -U postgres`, sai khi đổi `POSTGRES_USER`.
- `.env.example` để `ENVIRONMENT=production`, người dùng copy chạy local bị validator production chặn.
- Frontend production build không nhận `NEXT_PUBLIC_BACKEND_API_URL` qua build arg (chỉ đúng khi đi qua Nginx cùng origin).

**Thay đổi.**
1. Cả hai settings (backend, ai-service) đọc `env_file=(".env", "../.env")` để chạy local từ thư mục service vẫn thấy `.env` gốc.
2. Tạo `.env.development.example` (mock mode, `ENVIRONMENT=development`, `BACKEND_API_URL=http://127.0.0.1:8000`, `AI_SERVICE_URL=http://127.0.0.1:8001`, `CORS_ORIGINS=http://localhost:3100`) và giữ `.env.example` cho production. Ghi hướng dẫn trong `docs/08-deployment/...` mục 3.
3. Dev compose: thêm healthcheck cho backend-api (`/health/live`) và ai-service; `celery-worker` chờ `backend-api: service_healthy`; truyền đủ biến AI. Dùng YAML anchor (`x-backend-env: &backend-env`) để backend-api, celery-worker, celery-beat dùng chung một khối env, tránh lệch.
4. Healthcheck postgres: `pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}`.
5. Frontend Dockerfile: `ARG NEXT_PUBLIC_BACKEND_API_URL=""` và `ENV` tương ứng trước `pnpm run build`; prod compose truyền `build.args`.
6. Tách migration khỏi `CMD` của backend thành service một lần `migrate` (`command: alembic upgrade head`, `restart: "no"`); backend-api và worker `depends_on: migrate: condition: service_completed_successfully` (gộp với EV-10).

**Chấp nhận.**
- `docker compose config` không cảnh báo biến thiếu với `.env.development.example`.
- Test settings: đọc được biến từ `../.env` (dùng `tmp_path` + `monkeypatch.chdir`).
- Khởi động sạch từ volume rỗng: worker không lỗi bảng chưa tồn tại.

### E2E-07 (P1) — Liveness và readiness (gộp EV-15)

> **Trạng thái: Đã xử lý ngày 25/11/2026.** Test: `backend-api/tests/test_health.py`, `ai-service/tests/test_health.py`; OpenAPI đã export lại.
> Backend: `/health` (alias) và `/health/live` không chạm phụ thuộc; `/health/ready` kiểm song song (timeout 3 giây mỗi probe) PostgreSQL, Redis và ai-service, trả 503 khi PostgreSQL hoặc Redis lỗi, ai-service lỗi/`degraded` chỉ được báo; lỗi chỉ ghi tên loại exception để không lộ chuỗi kết nối. ai-service: `/health/live`, `/health/ready` (503 khi model embedding chưa tải hoặc agent chưa dựng, kèm lý do). Healthcheck của cả hai compose dùng `/health/live`; `scripts/dev-local.sh` chờ `/health/ready`.

**Thay đổi.**
1. Backend: `/health/live` trả 200 không kiểm phụ thuộc; `/health/ready` kiểm song song (`asyncio.gather`, timeout 3 giây mỗi kiểm tra) `SELECT 1`, `redis.ping()`, `GET {AI_SERVICE_URL}/health`. Trả 503 khi DB hoặc Redis lỗi; ai-service lỗi hoặc `degraded` thì vẫn 200 nhưng ghi `"ai_service": "degraded"` (không để nhà cung cấp ngoài kéo backend khỏi tải). Không lộ chuỗi kết nối trong lỗi.
2. Giữ `/health` làm alias của `/health/live` để không phá healthcheck cũ.
3. ai-service: `/health/ready` trả 503 khi embedder chưa load (với engine `local`) hoặc agent runner chưa dựng; `/health` giữ như cũ.
4. Compose dùng `/health/live` cho healthcheck container; script E2E chờ `/health/ready`.

**Chấp nhận.** Test cho 200/503 với DB giả lỗi, Redis giả lỗi, ai-service giả degraded. Cập nhật OpenAPI.

### E2E-08 (P1) — Celery có giới hạn và tự phục hồi job treo (gộp EV-17)

> **Trạng thái: Đã xử lý ngày 25/11/2026.** Test: `test_job_reaper.py`, `test_worker_container.py`, `test_processing.py`, `test_config_and_errors.py`. Alembic `0008` thêm `processing_jobs.heartbeat_at`.
> Khác kế hoạch: không dùng `task_soft_time_limit` của Celery vì nó phát ngoại lệ bằng tín hiệu ngay giữa vòng lặp asyncio. Giới hạn mềm được thực thi bên trong vòng lặp: `asyncio.timeout(JOB_STEP_TIMEOUT_SECONDS=300)` hủy sạch lượt chạy (session rollback), rồi `Pipeline.record_timeout` tính như một lỗi AI tạm thời (retry theo backoff, hết lượt thì `failed` đúng theo loại job). `task_time_limit=360` là chốt chặn cứng; `visibility_timeout=900`; `Settings` từ chối cấu hình vi phạm thứ tự bước < giới hạn cứng < visibility và countdown lớn nhất < visibility. `task_ignore_result=True`, `result_expires=3600`. `StaleJobReaper` (beat mỗi 60 giây): job `pending`/`running` có `heartbeat_at` cũ hơn `job_stale_after_seconds` (mặc định 460 giây) được đưa lại outbox, hết `job_max_attempts` thì `failed` cùng meeting (dùng chung `fail_job_and_meeting` với trường hợp crash). Outbox relay đã dùng `FOR UPDATE SKIP LOCKED` nên không đổi. Chỉ chạy **một** `celery-beat`.
> Đã kiểm chứng thật: đặt một job về `running` với heartbeat cũ một giờ, beat/worker đưa lại hàng đợi trong 60 giây (`stalled_job_requeued`, `attempts=1`).

**Hiện trạng.** `celery_app.conf` đã có `task_acks_late`, `task_reject_on_worker_lost`, `worker_prefetch_multiplier=1`, nhưng thiếu `task_time_limit`, `task_soft_time_limit`, `broker_transport_options.visibility_timeout`, `result_expires`. Với `acks_late`, Redis broker giao lại task sau `visibility_timeout` (mặc định 3600 giây); task treo vô hạn trên socket sẽ chiếm worker mãi. Job ở trạng thái `RUNNING` khi worker chết không có ai đưa lại hàng đợi.

**Thay đổi.**
1. Thêm vào config (đọc từ settings để test và chỉnh được):
   - `task_soft_time_limit=300`, `task_time_limit=360` (mỗi lần chạy một bước; poll Gladia là nhiều lần chạy ngắn nên không cần giới hạn dài).
   - `broker_transport_options={"visibility_timeout": 900}`: lớn hơn `task_time_limit` + thời gian chờ hàng đợi, và lớn hơn mọi `countdown` dùng trong `self.retry` (tối đa `retry_base_seconds * 2**(max_attempts-1)`; thêm assert khi khởi động).
   - `result_expires=3600`, `task_ignore_result=True` cho hai task hiện có (không ai đọc kết quả).
   - `broker_connection_retry_on_startup=True`.
2. Bắt `SoftTimeLimitExceeded` trong `run_processing_job_task`: đánh job về `PENDING`, tăng `attempts`, retry với backoff; quá `max_attempts` thì FAILED (dùng lại `_handle_ai_failure` hoặc hàm tương đương, không lặp logic).
3. Task beat mới `reap_stale_jobs` (mỗi 60 giây): job `RUNNING` có `updated_at` cũ hơn `task_time_limit + 60` giây thì đưa về `PENDING` và ghi lại outbox. Cần cột `updated_at` hoặc `heartbeat_at` trên `processing_jobs` nếu chưa có (Alembic `0008_...`). Dùng `SELECT ... FOR UPDATE SKIP LOCKED`.
4. Outbox relay: kiểm tra đang dùng `FOR UPDATE SKIP LOCKED` khi lấy lô (để chạy nhiều beat/worker không gửi trùng); nếu chưa thì thêm. Handler phải idempotent (đã có: job terminal thì bỏ qua).
5. Chạy beat duy nhất một instance (ghi chú trong compose và tài liệu).

**Chấp nhận.** Test cấu hình (giá trị, ràng buộc visibility > time limit > countdown lớn nhất); test reaper đưa job treo về PENDING và tạo outbox; test soft time limit chuyển job đúng trạng thái.

### E2E-09 (P1) — Không giữ khóa hàng qua lời gọi mạng (gộp EV-02)

**Hiện trạng.** `run_job` khóa meeting bằng `with_for_update()` rồi gọi ffprobe, Gladia, LLM, embedding trong cùng transaction. Với Gemini 3 có thinking, tóm tắt có thể mất 30–120 giây; INDEX của cùng meeting phải chờ, mỗi job giữ một kết nối DB suốt thời gian đó. Hai worker (`-c 2`) dễ cạn pool và job xếp hàng tuần tự.

**Thay đổi.** Tách mỗi bước thành ba pha, giữ nguyên hành vi idempotent:
1. **Claim** (transaction ngắn, có khóa): kiểm tra trạng thái, đặt job `RUNNING`, đọc dữ liệu cần thiết (storage key, revision, segments), commit.
2. **Call** (không transaction): gọi ffprobe/normalize/AI.
3. **Finalize** (transaction ngắn, có khóa): khóa lại meeting, kiểm tra `meeting.transcript_revision` vẫn bằng revision lúc claim và job vẫn `RUNNING`; nếu lệch thì bỏ kết quả (job SUCCEEDED với ghi chú "stale" hoặc để handler TranscriptReplaced tạo job mới); nếu khớp thì ghi kết quả và gọi `_finish_if_complete`.

`run_processing_job` trong `workers/container.py` mở session riêng cho từng pha. Pipeline nhận `session_factory` thay vì một `session` (cập nhật test dùng factory trên SQLite/PG).

**Chấp nhận.** Test: sửa transcript giữa claim và finalize của SUMMARIZE thì kết quả cũ không ghi đè; SUMMARIZE và INDEX của cùng meeting chạy chồng thời gian (dùng fake client có `asyncio.Event`) và meeting về READY đúng một lần, quota trừ đúng một lần. Chạy cả trên PostgreSQL.

### E2E-10 (P1) — SSE không giữ phiên DB, cấu hình pool (gộp EV-09)

> **Trạng thái: Đã xử lý ngày 25/11/2026.** Test: `test_assistant_turns.py` (3 test mới), `test_sse.py`, `test_database_pool.py`, `frontend/tests/assistant-events.test.ts`. Hai test giữ kết nối được kiểm bằng đột biến: bỏ `release_connection` thì chúng thất bại.
> Khác kế hoạch: thay vì mở phiên mới trong generator, dùng `release_connection(session)` (commit để trả kết nối về pool) ở các điểm chờ: cuối `prepare_turn` (Q&A), trước lời gọi embedding, trước lời gọi mô hình trong `ChatService.ask_question`, và sau mỗi lần đọc đề xuất của agent. Tin nhắn trợ lý được commit **trước** sự kiện `done`/`error`, nên UI tải lại lịch sử không còn chạy đua với commit. Giữ kết nối SSE bằng khung chú thích `: keep-alive` mỗi 15 giây (`SSE_KEEPALIVE_SECONDS`) thay vì sự kiện tên `ping`, vì parser frontend hiện tại bỏ qua khung không có `event:`/`data:`. Pool đọc từ `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT_SECONDS`, `DB_POOL_RECYCLE_SECONDS` (không áp cho SQLite).

**Thay đổi.**
1. `endpoints/assistant.py`: kiểm quyền, tạo/tải hội thoại, cấp token ủy quyền trong một session ngắn rồi commit và đóng **trước** khi trả `StreamingResponse`. Trong generator, mỗi lần cần ghi (lưu tin nhắn cuối, đề xuất) mở session mới từ `async_session_factory`.
2. `core/database.py`: `pool_size`, `max_overflow`, `pool_timeout`, `pool_recycle` lấy từ settings (`DB_POOL_SIZE=10`, `DB_MAX_OVERFLOW=10`, `DB_POOL_TIMEOUT=10`, `DB_POOL_RECYCLE=1800`). Bỏ qua các tham số này khi URL là SQLite.
3. Gửi sự kiện `ping` SSE mỗi 15 giây khi chờ agent, để proxy không cắt kết nối (Nginx đang `proxy_read_timeout 300s`).

**Chấp nhận.** Test: mở 20 stream giả đồng thời với `pool_size=2` không bị `TimeoutError` lấy kết nối; test có sự kiện ping khi agent chậm.

### E2E-11 (P1) — Tóm tắt ép JSON và kiểm schema (gộp EV-19)

> **Trạng thái: Đã xử lý ngày 25/11/2026.** Test: `ai-service/tests/test_summary_generator.py`, `test_llm_client.py`; `backend-api/tests/test_ai_client.py`.
> Đã làm: `response_format={"type": "json_object"}` (thêm vào `LLMClientProtocol`, `OpenAICompatibleLLMClient`, `FakeLLMClient`); `MeetingSummaryPayload` (Pydantic, bỏ qua khóa lạ, từ chối tóm tắt rỗng) và đúng một lần thử lại có thông báo sửa lỗi trước khi trả `ProviderError`; transcript dài hơn `SUMMARY_MAX_INPUT_CHARS` (60000) được tóm tắt theo phần rồi gộp. Timeout phía backend: tóm tắt 120 → 270 giây (luôn nhỏ hơn `JOB_STEP_TIMEOUT_SECONDS`, có test), hỏi đáp 60 → 90 giây.

**Thay đổi.**
1. `OpenAICompatibleLLMClient.generate_chat_completion` nhận thêm `response_format: dict | None` và `reasoning_effort: str | None`; tóm tắt gửi `{"type": "json_object"}`.
2. Định nghĩa `MeetingSummaryPayload` (Pydantic: `executive_summary: str`, `key_points: list[str]`, `action_items: list[ActionItemPayload]`) trong ai-service; `MeetingSummaryGenerator` validate, sai schema thì thử lại một lần với thông điệp sửa lỗi, vẫn sai thì raise `ProviderError` (backend coi là lỗi có thể retry). Bỏ xử lý cắt chuỗi "```json" thủ công hoặc giữ làm bước làm sạch trước validate.
3. Transcript dài: nếu vượt ngưỡng ký tự cấu hình (`SUMMARY_MAX_INPUT_CHARS`), tóm tắt theo đoạn rồi gộp (map-reduce), thay vì cắt cụt.
4. Timeout lấy từ `LLM_TIMEOUT_SECONDS` (E2E-01). Timeout phía backend `HttpAIServiceClient.summarize` phải lớn hơn timeout của ai-service.

**Chấp nhận.** Test: JSON hợp lệ; JSON thiếu trường → thử lại → thành công; hai lần sai → lỗi rõ ràng; transcript dài đi nhánh map-reduce.

### E2E-12 (P1) — Chạy toàn hệ thống không cần Docker

> **Trạng thái: Đã xử lý ngày 25/11/2026.** Đã chạy thật: `scripts/dev-local.sh up` dựng toàn bộ trong khoảng 10 giây (PostgreSQL UTF-8 mới, Redis, migration, ai-service, backend, worker, beat, frontend); `status`; luồng upload WebM kiểu Chrome tới chat đạt `ready` sau 5 giây; `down` dừng sạch và chờ tiến trình thoát (SIGKILL sau 20 giây).
> Khác kế hoạch: mọi trạng thái nằm dưới `MVA_DEV_ROOT` (mặc định `/tmp/mva_dev`: `pg`, `redis`, `logs`, `pids`); script không bao giờ xóa dữ liệu, muốn làm lại từ đầu thì `down` rồi tự xóa thư mục đó. `MVA_SKIP_FRONTEND=1` bỏ qua frontend (dùng cho smoke test API). Script kiểm cluster là UTF8 và dừng với hướng dẫn nếu không. Không dùng `Procfile.dev`.

**Hiện trạng.** Máy dev không có Docker daemon. Cổng 3000 bị một tiến trình khác chiếm. Chưa có script chạy cùng lúc postgres tạm, redis, backend, worker, beat, ai-service, frontend.

**Thay đổi.**
1. `scripts/dev-local.sh` với lệnh `up|down|status|logs`:
   - Postgres: dùng `initdb`/`pg_ctl` tại `/tmp/mva_pg`, cổng 55432, tạo DB và `CREATE EXTENSION vector` nếu chưa có.
   - Redis: `redis-server --port 6380 --daemonize yes` (báo lỗi hướng dẫn `brew install redis` nếu thiếu).
   - `alembic upgrade head`, rồi chạy backend (8000), celery worker, celery beat, ai-service (8001), frontend `next dev -p 3100`, mỗi tiến trình ghi log vào `/tmp/mva_logs/<name>.log`, PID vào `/tmp/mva_pids/`.
   - Nạp `.env.development` (copy từ `.env.development.example` nếu chưa có).
   - Mọi đường dẫn tuyệt đối tính từ vị trí script (`SCRIPT_DIR`), `set -euo pipefail`, không dùng biến chưa đặt cho `cd`.
2. Tùy chọn `Procfile.dev` cho `honcho` nếu muốn một cửa sổ log.

**Chấp nhận.** `scripts/dev-local.sh up` rồi `curl http://127.0.0.1:8000/health/ready` trả 200; `down` dừng hết tiến trình và không xóa dữ liệu ngoài `/tmp/mva_*`.

### E2E-13 (P1) — Smoke test API và E2E trình duyệt (gộp EV-30)

Nguyên tắc (theo thực hành phổ biến): chạy thật toàn bộ hệ thống của mình, chỉ thay nhà cung cấp bên ngoài (Gladia, Gemini, SePay) bằng mock; không mock API của chính mình trong E2E; test chạy trên production build của Next (`next build && next start`).

**Thay đổi.**
1. `docker-compose.e2e.yml` (override): `AUDIO_PIPELINE_ENGINE=mock`, `EMBEDDING_ENGINE=fake`, `TRANSCRIPTION_POLL_SECONDS=1`, frontend build production, không mount source. Healthcheck đủ để `docker compose up --wait` dùng được.
2. `scripts/e2e_smoke.py` (httpx, chạy được cả với Docker và `dev-local.sh`), từng bước có assert và in thời gian:
   1. Đăng ký người dùng ngẫu nhiên, đăng nhập, refresh token.
   2. Tạo meeting, upload `data/sample_audio/e2e_short.wav` (3–5 giây, sinh bằng ffmpeg trong script nếu thiếu; không commit file lớn).
   3. Poll tới `READY` (timeout 120 giây), kiểm tra có segment, summary, action item, `index_status=ready`.
   4. Sửa một segment với `expected_revision`, gửi lại revision cũ nhận 409, hoàn tác.
   5. Hỏi chat một câu có trong transcript mock, có citation và `grounded=true`.
   6. Gọi assistant SSE, nhận sự kiện kết thúc; nếu có đề xuất thì duyệt.
   7. Xuất đủ 5 định dạng, kiểm tra content-type và kích thước > 0.
   8. Tạo share link viewer, gọi transcript bằng token, gọi thao tác sửa bằng token viewer nhận 403; thu hồi link nhận 403/404.
   9. Tạo đơn VietQR, gửi webhook SePay giả với API key dev, gói được nâng.
   10. Chạy thêm một meeting với `chrome_stream.webm` (E2E-03).
   Có cờ `--real-providers` để bỏ các assert phụ thuộc nội dung mock khi chạy với Gladia/Gemini thật.
3. Playwright trong `frontend/e2e/` (thêm `@playwright/test` vào devDependencies, `playwright.config.ts` với `webServer` khi chạy local, `reuseExistingServer: !process.env.CI`, `retries` chỉ ở CI, `forbidOnly` ở CI, lưu trace khi lỗi). Kịch bản tối thiểu, bám `docs/05-testing/uat-ui-test-cases.md`:
   - Đăng ký → đăng nhập → đăng xuất → route guard.
   - Upload file → banner trạng thái → workspace hiển thị transcript/summary.
   - Sửa transcript, hoàn tác, hai tab sửa song song nhận cảnh báo xung đột (UAT-TR-07).
   - Hỏi trợ lý, thấy đề xuất, duyệt, action item xuất hiện.
   - Mở link share viewer ở context ẩn danh: không thấy nút sửa (EV-21).
   - Ghi âm `/live` bằng `--use-fake-device-for-media-stream --use-fake-ui-for-media-stream` (Chromium), meeting về READY.
   Dùng `data-testid` cho phần tử cần chọn; thêm vào component nơi thiếu.
4. CI (`.github/workflows/ci.yml`): job `e2e` chạy sau các job unit: `docker compose -f docker-compose.yml -f docker-compose.e2e.yml up -d --build --wait`, chạy `e2e_smoke.py`, rồi `pnpm exec playwright install --with-deps chromium && pnpm exec playwright test`; khi lỗi upload `playwright-report/` và `docker compose logs` làm artifact.
5. Workflow riêng `e2e-real.yml` chạy tay (`workflow_dispatch`) hoặc hằng đêm với secret `GLADIA_API_KEY`, `GEMINI_API_KEY`, chạy `e2e_smoke.py --real-providers`. Không chạy trên PR.

**Chấp nhận.** Job `e2e` xanh 5 lần liên tiếp; cập nhật cột Tự động hóa trong `test-cases-functional.md`, `uat-ui-test-cases.md`; ghi số test mới vào mục 0.4 tài liệu này.

### E2E-14 (P1) — Dễ lần lỗi khi chạy E2E (gộp EV-14)

**Thay đổi.**
1. Thay `RequestIdMiddleware` (BaseHTTPMiddleware) bằng pure ASGI middleware để context log không mất khi stream (đúng như EV-14).
2. Ghi `request_id` của request upload vào payload outbox; worker bind `request_id` đó cùng `job_id`, và `HttpAIServiceClient` gửi `X-Request-ID` (đã có cơ chế) để một upload lần được qua backend → worker → ai-service.
3. Log có cấu trúc ở mỗi chuyển trạng thái meeting/job: `meeting_id`, `job_id`, `kind`, `from`, `to`, `attempt`, `duration_ms`.
4. Thêm `GET /api/v1/meetings/{id}/jobs` (chỉ owner/editor) trả danh sách job với `kind`, `status`, `attempts`, `error`, mốc thời gian; `MeetingStatusBanner` hiển thị `failure_reason` và bước lỗi, kèm nút "Xử lý lại" gọi `/reprocess` đã có. Cập nhật OpenAPI.

**Chấp nhận.** Test middleware giữ `request_id` trong log của endpoint stream; test endpoint jobs và phân quyền (viewer qua share link không thấy).

### E2E-15 (P2) — Đo chất lượng RAG và agent trên model thật

Sau khi E2E xanh mới làm. Theo skill `advanced-rag-pipelines` mục 0 và 10: đo trước, sửa sau, mỗi lần thêm một kỹ thuật.

1. `evaluation/` ở gốc repo (gộp EV-25): golden set 50–100 câu hỏi tiếng Việt trên 5–10 transcript thật đã gán nhãn (câu hỏi, đoạn nguồn, câu trả lời tham chiếu), gồm câu không trả lời được, câu nối tiếp, câu không dấu, câu nhiều bước.
2. Chỉ số: Recall@5, MRR cho truy hồi; faithfulness, answer relevancy, context precision/recall (kiểu RAGAS) cho sinh câu trả lời; với agent đo cả quỹ đạo (đúng tool, số bước, tỉ lệ đề xuất được duyệt). Ghim model judge và prompt judge.
3. Thứ tự cải tiến khi số liệu cho thấy cần (đã có trong EV): viết lại câu hỏi nối tiếp thành câu độc lập (EV-12) → bỏ lặp câu hỏi trong prompt (EV-20) → full-text bỏ dấu tiếng Việt (`unaccent`) + hybrid RRF đã có + mở rộng cửa sổ ngữ cảnh lân cận (EV-13) → rerank cross-encoder đa ngữ trên 30–50 ứng viên → giới hạn lịch sử agent bằng tóm tắt/trim (EV-03) và nhãn trích dẫn duy nhất giữa các lượt (EV-04).
4. Ngưỡng tạm để nghiệm thu: faithfulness ≥ 0,85, Recall@5 ≥ 0,8, tỉ lệ từ chối đúng với câu không có trong transcript ≥ 0,9. Ghi kết quả vào `docs/05-testing/evaluation-metrics.md`.

---

## 5. Thiết kế đích (tham chiếu, không đổi kiến trúc)

- **Cấu hình AI một nguồn**: mọi tên model, timeout, engine nằm trong `AISettings`, adapter nhận qua constructor. Factory trong `deps.py`/`agent/llm.py` là nơi duy nhất biết lớp cụ thể (composition root). Thêm nhà cung cấp mới chỉ cần thêm adapter và một nhánh factory (Open/Closed).
- **Job pipeline**: outbox (giao ít nhất một lần) → task idempotent → claim/call/finalize với kiểm tra revision (optimistic) → reaper cho job treo. Thời gian: `countdown` lớn nhất < `task_time_limit` < `visibility_timeout`.
- **Health**: liveness không phụ thuộc gì; readiness kiểm DB, Redis; nhà cung cấp ngoài chỉ làm `degraded`, không làm service ngừng nhận tải.
- **Test pyramid**: unit với fake (đã có) → integration với PostgreSQL thật (đã có) → smoke API + Playwright trên compose với mock nhà cung cấp (mới) → smoke nhà cung cấp thật chạy tay/hằng đêm (mới) → đánh giá AI theo golden set (mới).

---

## 6. Tài liệu phải cập nhật

| Hạng mục | Tài liệu |
|---|---|
| E2E-01, 02, 04, 05, 06 | `.env.example`, `.env.development.example`, `docs/08-deployment/huong-dan-trien-khai-ec2-va-chay-end-to-end.md` (mục 2, 3, 4, 11, 13), `docs/02-research-tech/cloud-api-models-evaluation.md` (model hiện hành) |
| E2E-07, 14 | `docs/04-design/api-specification.yaml` (qua script export), `docs/03-architecture/system-architecture.md` |
| E2E-08, 09 | `docs/03-architecture/sequence-diagrams.md` (luồng xử lý), `docs/04-design/database-erd.md` nếu thêm cột |
| E2E-12, 13 | `README.md` (cách chạy), `docs/05-testing/test-plan.md`, các file test case |
| Mọi hạng mục | `system-evaluation-2026-11-18.md` mục 3.1 (trạng thái EV gộp), `docs/01-requirements/traceability-matrix.md` |

---

## 7. Kế hoạch thực hiện theo đợt

| Đợt | Hạng mục | Kết quả khi xong |
|---|---|---|
| A | E2E-01, E2E-02, E2E-03, E2E-04, E2E-06 | Luồng mục 2 chạy tay được với nhà cung cấp thật và với mock offline |
| B | E2E-05, E2E-07, E2E-08, E2E-10, E2E-11, E2E-12 | Khởi động nhanh, ổn định, chạy lặp không lỗi ngẫu nhiên, chạy được không cần Docker |
| C | E2E-13, E2E-14 | E2E tự động trong CI, lỗi lần được theo `request_id` |
| D | E2E-09, E2E-15 | Thông lượng tốt hơn, chất lượng AI có số đo |

E2E-09 xếp đợt D vì thay đổi lớn và hệ thống vẫn đúng khi chưa làm (chỉ chậm); nếu E2E ở đợt C lộ timeout pool DB thì kéo lên đợt B.

---

## 7.1. Kết quả đợt A và phát hiện khi chạy thật

Đã chạy một lần toàn luồng thật ở chế độ mock offline: PostgreSQL 14 + pgvector, Redis, backend, Celery worker, Celery beat, ai-service (`HF_HUB_OFFLINE=1`). Một cuộc họp tải lên WebM kiểu Chrome (không duration) đi tới `ready` sau 3 giây với `summary_status=ready`, `index_status=ready`; hỏi đáp RAG trả `grounded=true` kèm citation đúng đoạn "hạn chót".

Phát hiện cần đưa vào E2E-12 (`scripts/dev-local.sh`):

1. `initdb` phải truyền `-E UTF8 --locale=en_US.UTF-8`. Với locale `C` của shell, cluster mặc định là SQL_ASCII và `POST /auth/register` trả 500 (`conversion between UTF8 and SQL_ASCII is not supported`) vì dữ liệu tiếng Việt.
2. Thư mục `/tmp/mva_pg` từ phiên trước còn sót, không phải cluster dùng được; script phải kiểm `PG_VERSION` và dùng thư mục riêng, không xóa thư mục có sẵn.
3. Test Alembic cần DB trống riêng: DB `meeting_test` đã có bảng do `create_all` của bộ test nên `alembic upgrade head` lỗi `relation already exists`.

Chưa kiểm chứng ở đợt A: Docker build/compose up, Gladia và Gemini thật (cần key), agent nhiều lượt gọi công cụ với Gemini 3, UAT ghi âm trên Chrome và Safari.

---

## 7.2. Kết quả đợt B

Hoàn thành E2E-05, 07, 08, 10, 11, 12. Chưa kiểm chứng: build ba image Docker và `docker compose up` (không có Docker daemon), nhà cung cấp thật, chạy chồng nhiều lượt trợ lý đồng thời trên PostgreSQL thật để đo áp lực pool.

Việc để lại cho đợt sau: E2E-09 (tách claim/call/finalize, hiện pipeline vẫn giữ khóa hàng trong lúc gọi AI nên job cùng meeting chạy tuần tự), E2E-13 (smoke test API, Playwright, CI; `dev-local.sh` với `MVA_SKIP_FRONTEND=1` là nền để chạy), E2E-14, E2E-15.

---

## 8. Definition of Done cho mỗi hạng mục

1. Code theo mục 0.1; `ruff check`, `mypy` phạm vi hiện có, `eslint`, `tsc`, `next build` sạch.
2. Test mới cho tiêu chí chấp nhận; toàn bộ bộ test cũ vẫn xanh trên SQLite và PostgreSQL; số test không giảm.
3. `alembic upgrade head` và `alembic check` sạch nếu đổi model; OpenAPI được export lại nếu đổi endpoint.
4. Tài liệu ở mục 6 được cập nhật; trạng thái hạng mục ghi ngay dưới tiêu đề hạng mục trong tài liệu này ("Trạng thái: Đã xử lý ngày ..., test: ...").
5. Sau đợt A và mỗi đợt tiếp theo: chạy `e2e_smoke.py` (mock) thành công; sau đợt A chạy thêm một lần `--real-providers` nếu có key và ghi kết quả.

---

## 9. Nguồn tham khảo

- Gemini API, model deprecations: https://aistudio.google.com/docs/deprecations
- Gemini thought signatures (định dạng OpenAI-compatible): https://ai.google.dev/gemini-api/docs/thought-signatures#openai
- LangChain issue: ChatOpenAI không gửi thought signature với Gemini: https://github.com/langchain-ai/langchain/issues/37347 ; https://github.com/langchain-ai/langchain/issues/34056
- langchain-google-genai, `ChatGoogleGenerativeAI` giữ chữ ký khi replay tool call (qua Context7): https://github.com/langchain-ai/langchain-google
- Gladia pre-recorded API v2 (trường `model`, `diarization_config`, `language_config` vẫn hợp lệ; `callback_url` đã deprecated): https://docs.gladia.io/api-reference/v2/pre-recorded/init
- WebM của Chrome thiếu duration và cách remux: https://blog.addpipe.com/duration-in-webm-videos-produced-by-chrome/ ; https://github.com/yusitnikov/fix-webm-duration
- Celery `visibility_timeout`, `acks_late`, time limit: https://dev.to/ji_ai/celery-visibilitytimeout-214-llm-jobs-ran-twice-on-redis-4f53 ; https://tomodahinata.com/en/blog/celery-redis-production-async-task-queue-guide ; https://cptoplaybook.substack.com/p/celery-best-practices
- Liveness/readiness cho FastAPI: https://patrykgolabek.dev/guides/fastapi-production/health-checks/ ; https://learnixo.io/blog/fapi-health-checks
- E2E với Docker Compose và Playwright, chỉ mock bên thứ ba: https://github.com/codelady-ship/jeparla/pull/280 ; https://tomodahinata.com/en/blog/playwright-e2e-testing-production-design-guide ; https://eastondev.com/blog/en/posts/dev/20260107-nextjs-playwright-e2e/
