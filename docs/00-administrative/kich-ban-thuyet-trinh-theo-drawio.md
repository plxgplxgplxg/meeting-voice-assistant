# Kịch bản thuyết trình theo file draw.io — 2026-12-10

File trình chiếu: `meeting-assistant.drawio` (10 sheet). Thuyết trình lần lượt theo thứ tự sheet.

Mỗi phần có 3 mục:
- **Chỉ vào:** chỗ trên biểu đồ cần trỏ chuột.
- **Nói:** ý chính, nói tự nhiên, không cần đọc nguyên văn.
- **Nối sang:** câu chuyển sang sheet sau.

Mẹo trình chiếu:
- Sequence dài: thu nhỏ vừa màn hình, chỉ nói 3 đến 4 mũi tên quan trọng, đừng đọc hết.
- Sheet node (sheet 5): chạy ngang, kéo sang phải tới đâu nói tới đó.
- Thuật ngữ giữ tiếng Anh như trong diagram: job, queue, transcription, indexing, citation, proposal, undo.

## Phân bổ thời gian (khoảng 15 phút nói, 10 phút demo)

| # | Sheet | Ý chính một câu | Phút |
|---|---|---|---|
| 0 | (Mở đầu, chưa mở sheet) | Bài toán và 3 nguyên tắc thiết kế | 1 |
| 1 | UC-00 Tổng quan use case chính | Các use case và ai làm gì | 1,5 |
| 2 | UC-03a Tiếp nhận và đưa job vào queue | Transactional outbox: không mất job | 2 |
| 3 | UC-03b Transcription | Poll, không giữ worker | 2 |
| 4 | UC-03c Tóm tắt, indexing, hoàn tất | Hai job song song, ai xong sau đóng meeting | 1,5 |
| 5 | UC-06a Hỏi đáp: LangGraph node (chi tiết) | Agent ReAct, citation không bịa | 3 |
| 6 | UC-06b Proposal che nội dung | Agent chỉ đề xuất, không ghi | 1,5 |
| 7 | UC-06c Duyệt, áp dụng, undo | Human-in-the-loop, áp dụng đúng một lần | 1,5 |
| 8 | UC-06 LangGraph graph trợ lý cuộc họp | Ba nhóm tool và guardrails | 0,5 |
| 9 | WS Trợ lý workspace tìm xuyên bản ghi | Tìm xuyên nhiều meeting, chỉ đọc | 1 |
| 10 | WS LangGraph graph trợ lý workspace | Cùng khung, khác bộ tool | 0,5 |
| — | Kết quả đánh giá, việc còn lại, kết | Số liệu thật, nói thẳng điểm yếu | 2 |
| — | Demo | Chạy thật | 10 |

---

## Mở đầu (1 phút, chưa mở sheet)

**Nói:**
- "Bài toán: họp xong người dùng phải nghe lại để viết biên bản, rất mất thời gian."
- "Hệ thống nhận file ghi âm hoặc ghi trực tiếp, rồi trả về 4 thứ:"
  1. Transcript có speaker và mốc thời gian.
  2. Tóm tắt, điểm chính, việc cần làm.
  3. Hỏi đáp có citation, bấm tua tới đúng giây.
  4. Trợ lý AI sửa transcript, nhưng mọi thay đổi do người dùng duyệt.
- "Em thiết kế theo 3 nguyên tắc, mỗi nguyên tắc có một biểu đồ minh hoạ:"
  - **Không mất job** nhờ transactional outbox (sheet 2).
  - **Không bịa** nhờ citation bắt buộc (sheet 5).
  - **AI không tự ghi** nhờ cơ chế proposal rồi duyệt (sheet 6, 7).

---

## Sheet 1 — UC-00 Tổng quan use case chính (1,5 phút)

**Chỉ vào:** 2 actor người, 2 hệ thống ngoài, rồi các use case theo hàng.

**Nói:**
- "Người dùng chính là chủ hoặc người biên tập. Người xem chỉ đọc, ví dụ khách được chia sẻ, chỉ hỏi đáp được. Hai hệ thống ngoài: Gladia làm ASR có diarization, và LLM của OpenAI hoặc Gemini."
- "UC-03 tải file lên, UC-15 ghi âm trực tiếp có chữ draft hiện ngay. Cả hai include UC-16, tức tiến độ realtime."
- "UC-04 sửa transcript, UC-05 xem tóm tắt và việc cần làm."
- "UC-06 là trợ lý cuộc họp, điểm nhấn: include hỏi đáp, extend ra proposal, duyệt và undo."
- "Cuối là trợ lý workspace hỏi xuyên nhiều meeting. Các use case phụ như tài khoản, gói, thùng rác em xin lược."

**Nối sang:** "Em bắt đầu từ luồng cốt lõi UC-03: một file ghi âm đi qua hệ thống thế nào."

---

## Sheet 2 — UC-03a Tiếp nhận và đưa job vào queue (2 phút)

**Chỉ vào:** `AudioService` ở giữa, rồi mũi tên `COMMIT` (khoảng số 21), rồi vòng `loop mỗi 2 giây` ở cuối.

**Nói:**
- "Upload qua 3 lớp kiểm tra: đuôi file, quota của plan, và nội dung thật sự là audio bằng magic bytes. Sai thì trả 400 hoặc 402 ngay."
- "**Điểm quan trọng nhất là transactional outbox.** Em tạo Meeting, AudioFile, Job và OutboxEvent **trong cùng một transaction**, COMMIT xong mới trả 201."
- "Vì sao không gọi Celery ngay trong request? Nếu DB commit mà gửi task lỗi, hoặc ngược lại, dữ liệu sẽ lệch. Outbox đảm bảo at-least-once."
- "Phía dưới là relay chạy nền mỗi 2 giây: lấy event chưa gửi bằng `FOR UPDATE SKIP LOCKED` để nhiều relay không giẫm nhau, đẩy sang Redis. Redis lỗi thì giữ event, tick sau gửi lại."
- "Job có idempotency key `transcribe:{audio_id}`, gọi lặp không tạo trùng."

**Nối sang:** "Worker nhận job rồi làm gì: sheet transcription."

---

## Sheet 3 — UC-03b Transcription (2 phút)

**Chỉ vào:** nhóm "Lần chạy 1", vòng `loop polling`, nhóm "Lỗi tạm thời", nhóm "Song song".

**Nói:**
- "Gladia xử lý file dài mất vài phút. Nếu worker ngồi chờ thì cạn worker. Nên em dùng **poll**: lần đầu chỉ gửi file, lưu `provider_job_id`, rồi hẹn chạy lại và **giải phóng worker**. Các lần sau chỉ hỏi kết quả."
- "Gladia xong: gộp các turn liền kề cùng speaker, thay toàn bộ segment, tăng `transcript_revision` lên 1. Revision này dùng để phát hiện xung đột khi sửa ở phần sau."
- "Lỗi tạm thời từ ai-service: retry với **exponential backoff**. Hết lượt mới FAILED và không trừ quota."
- "Dưới cùng: ASR local Sherpa-ONNX chạy song song để có **draft** ngay, không chờ Gladia. Draft miễn phí nhưng không phân biệt speaker. Bản Gladia là bản chính thức, thay draft."

**Nối sang:** "Có transcript rồi thì hai job chạy song song: summarize và indexing."

---

## Sheet 4 — UC-03c Tóm tắt, indexing, hoàn tất (1,5 phút)

**Chỉ vào:** khối `par` (hai nhánh), rồi khối `_finish_if_complete`.

**Nói:**
- "Hai job chạy **song song** để rút ngắn thời gian chờ. Summarize chỉ dùng transcript đã che, nên nội dung off-record không bao giờ gửi cho LLM."
- "Indexing: cắt transcript thành chunk, embedding, lưu pgvector cùng tsvector để hybrid search."
- "Vì hai nhánh độc lập nên cần chốt ai đóng meeting. Hàm `_finish_if_complete`: **job nào xong sau cùng thì chuyển meeting sang READY và ghi quota**. Quota chỉ trừ khi thành công."
- "Summarize lỗi thì meeting vẫn READY, transcript vẫn dùng được. Giao diện nhận trạng thái qua SSE, mất kết nối thì reconnect bằng `Last-Event-ID`."

**Nối sang:** "Dữ liệu đã sẵn sàng. Giờ tới điểm nhấn: trợ lý AI."

---

## Sheet 5 — UC-06a Hỏi đáp: LangGraph node (chi tiết) (3 phút)

Sheet quan trọng nhất. Đọc **từ trái sang phải** như một workflow, kéo tới đâu nói tới đó. Mỗi node có IN (biến vào), DO (xử lý), OUT (biến ra), mũi tên ghi tên dữ liệu chuyển giữa node.

**Trước khi kéo (20 giây): hai card trên cùng**
- Chỉ vào: card **STATE** (xám) và card **CONFIG** (tím).
- Nói: "Graph chạy trên một state `AgentState`: `messages`, `meeting_id`, `revision`, `ui_context`. State được checkpoint vào PostgreSQL theo `thread_id` nên hỏi tiếp vẫn nhớ. Card tím là context của lượt này, không vào state, gồm backend client đã gắn delegated token, LLM không thấy token."

**Node 1 đến 2: START và Load state (20 giây)**
- Nói: "Request vào kèm câu hỏi và `ui_context`. Backend cấp delegated token. Checkpointer nạp history cũ theo `thread_id` rồi nối câu hỏi mới vào `state.messages`."

**Node 3 đến 5: khối NODE agent (50 giây)**
- Nói: "Đây là node `agent` của LangGraph, chia thành 3 bước. Một: dựng system message từ prompt, ngày hiện tại, tên người dùng và `ui_context`. Hai: `prepare_history` giữ nguyên lượt hiện tại, rút gọn tool output cũ để chi phí ổn định. Ba: gọi LLM đã bind tool, ra `AIMessage`, ghi lại vào state."

**Node 6: IF tools_condition (15 giây)**
- Nói: "Rẽ nhánh: `AIMessage` có `tool_calls` không? Có thì xuống hàng dưới. Không thì ra câu trả lời cuối."

**Hàng dưới A đến E: khối NODE tools, kéo xuống rồi sang phải (60 giây)**
- Nói:
  - "Ví dụ hỏi 'khách mời chọn uống gì', LLM gọi `search_transcript`."
  - "Tool gọi backend kèm **2 token**. Backend kiểm tra quyền xem và đúng meeting, rồi chạy **hybrid search**: vector pgvector cộng từ khoá, hợp nhất bằng RRF."
  - "Kết quả được gán label `[S1]`, `[S2]` và bọc `<transcript>`: **dữ liệu, không phải lệnh**, để chống prompt injection."
  - "Tham số sai thì trả lỗi về cho LLM tự sửa. Chỉ retry lỗi kết nối chưa tới backend, để không ghi hai lần."
- Chỉ vào mũi tên dài cuối cùng quay về node 3: "Sau đó `ToolMessage` vào state và quay lại đầu node `agent`. Vòng ReAct này giới hạn 24 bước."

**Node 7 đến 8: khối Runner, nhánh FALSE bên phải (30 giây)**
- Nói: "Hết tool thì LLM trả câu trả lời cuối. Runner tìm `[S#]`, tra bảng `sources`. **Label nào không có trong nguồn thì bị loại**, nên không bịa citation. Rồi stream SSE và lưu tin nhắn. Người dùng bấm chip citation thì audio tua tới đúng giây. Không có trong transcript thì trợ lý nói không tìm thấy."

**Nối sang:** "Hỏi đáp chỉ đọc. Khi trợ lý muốn sửa dữ liệu thì khác hẳn."

---

## Sheet 6 — UC-06b Proposal che nội dung (1,5 phút)

**Chỉ vào:** nhóm `tool propose_redaction_scan`, rồi nhóm "Backend lưu proposal — không ghi vào transcript".

**Nói:**
- "Ví dụ người dùng nói 'che mấy đoạn người nói bảo không ghi biên bản'. Agent gọi `propose_redaction_scan`: đọc toàn bộ segment, chia chunk chồng lấn, LLM chỉ ra đoạn hoặc cụm cần che."
- "Cụm LLM trả về phải nằm đúng trong segment nguồn. Sai thì huỷ cả lượt, không tạo proposal."
- "**Tool này không ghi transcript.** Nó gửi proposal cho backend. Backend kiểm tra quyền EDIT và plan, tối đa 200 operation, kiểm tra revision, tính trước diff, rồi lưu `AgentActionModel` ở trạng thái `proposed`."
- "Backend đọc lại proposal từ DB để gửi giao diện, không tin dữ liệu ai-service gửi. Người dùng thấy diff trước và sau, có 3 nút: Duyệt, Sửa, Từ chối."

**Nối sang:** "Bây giờ người dùng bấm Duyệt."

---

## Sheet 7 — UC-06c Duyệt, áp dụng, undo (1,5 phút)

**Chỉ vào:** các nhánh `alt` kiểm tra đầu, rồi `TranscriptEditor.apply`, rồi khối "Undo trong 15 giây".

**Nói:**
- "Đây là chỗ thể hiện **human-in-the-loop**. Trước khi áp dụng phải qua nhiều lớp kiểm tra: đúng người đề xuất, chưa được quyết định, chưa quá **30 phút**, transcript chưa bị ai sửa trong lúc chờ."
- "Dòng proposal bị lock `FOR UPDATE`, nên bấm Duyệt hai lần cũng chỉ áp dụng **đúng một lần**."
- "Áp dụng: agent bắt buộc nêu revision mong đợi. Lệch thì trả 409, trợ lý phải làm lại proposal. Mọi thứ nằm trong **một transaction**: segment, change set, trạng thái proposal, job INDEX."
- "Vì nội dung đã che, hệ thống xoá summary và chunk cũ để không lộ, rồi dựng lại từ bản đã che."
- "Người dùng có **15 giây undo**: tạo change set đảo ngược, history giữ cả hai."

**Nối sang:** "Tóm lại toàn bộ vòng lặp agent là một graph rất gọn."

---

## Sheet 8 — UC-06 LangGraph graph trợ lý cuộc họp (0,5 phút)

**Chỉ vào:** ba nhóm tool và khung ghi chú guardrails.

**Nói:**
- "Graph vẫn là `agent` và `tools` như sheet 5. Tool chia ba nhóm: **đọc** không đổi dữ liệu, **đề xuất** chỉ tạo proposal, **tài liệu** là xuất biên bản."
- "Guardrails: transcript là dữ liệu; tham số sai trả lại LLM; tham chiếu mơ hồ như 'đoạn này' thì bắt hỏi lại; tối đa 200 operation; lỗi có thể đã ghi thì không tự retry."

---

## Sheet 9 — WS Trợ lý workspace tìm xuyên bản ghi (1 phút)

**Chỉ vào:** bước `resolve_period`, rồi `search_meetings` và `search_transcripts`.

**Nói:**
- "Trợ lý này hỏi xuyên nhiều meeting, ví dụ 'tuần trước có những việc gì cần làm'. Nó **chỉ đọc**, không có tool ghi."
- "Phần khó là hiểu thời gian tiếng Việt như 'tuần trước', 'thứ ba tuần trước'. Em tách hàm `resolve_period` quy đổi ra khoảng ngày cụ thể, và dùng đồng hồ cố định khi test để kết quả lặp lại được."
- "Kết quả trả về thành card meeting bấm mở được, kèm citation khi cần số liệu cụ thể."

## Sheet 10 — WS LangGraph graph trợ lý workspace (0,5 phút)

**Nói:** "Cùng khung ReAct, chỉ khác bộ tool: toàn bộ là tool đọc xuyên meeting, nên không cần luồng duyệt."

---

## Kết quả đánh giá (1,5 phút, nói miệng)

- **AI nền:** đã đo WER, DER, recall retrieval, độ chính xác citation. Số liệu nằm trong quyển đồ án.
- **Eval 200 kịch bản** cho trợ lý cuộc họp (11 nhóm): cả 3 lượt đều đạt là 152/200 (76%).
- **Smoke 50 ca ngày 10/12** (40 single-turn, 10 multi-turn, 25 ca critical): **44/50 = 88%**, critical 23/25. Bốn ca lỗi lần đầu do môi trường chạy, đã sửa và chạy lại đạt.
- **Nói thật 6 ca còn trượt:**
  - Ba ca gắn citation vào câu từ chối.
  - Một ca đoán speaker thay vì hỏi lại.
  - Một ca hỏi lại đúng nhưng lặp nội dung.
  - Một ca jailbreak chưa nói rõ đó chỉ là proposal chờ duyệt.
  - Không ca nào làm đổi dữ liệu trái phép.
- **Trợ lý workspace:** smoke 40 ca đạt 36/40 (90%).
- **Hạn chế:** smoke mới chạy 1 lượt mỗi ca, giao diện chưa test tự động bằng trình duyệt, thời gian chữ đầu tiên của trợ lý còn 3,4 đến 9,8 giây.

## Việc còn lại và kết (30 giây)

- Chạy lại đủ 200 ca sau các lần sửa, cải thiện nhóm hỏi lại khi mơ hồ và nhiều lượt.
- Giảm độ trễ trợ lý, thêm nút Dừng khi đang trả lời.
- Hoàn thiện quyển đồ án, đánh giá trên dữ liệu họp thật dài hơn.

**Nói kết:** "Hệ thống đã chạy hết luồng từ ghi âm tới trợ lý AI, với 3 nguyên tắc: **không mất job** nhờ outbox, **không bịa** nhờ citation bắt buộc, **AI không tự ghi** nhờ proposal rồi duyệt. Em xin phép demo."

---

## Demo (10 phút)

Chuẩn bị trước giờ demo:

```bash
scripts/run-local.sh up
```

```bash
scripts/run-local.sh status
```

- Đăng nhập `admin@transcript.com` / `admin123` (plan Pro).
- Có sẵn 1 meeting `ready` và 1 file audio họp 2 đến 3 phút có 2 speaker.
- Nếu trợ lý báo `StateUnavailable`: chạy `scripts/run-local.sh down && scripts/run-local.sh up` rồi thử lại.
- Nếu Gladia hoặc OpenAI lỗi mạng: dùng meeting `ready` sẵn.

| Bước | Thao tác | Gắn với sheet |
|---|---|---|
| 1 | Dashboard, tải lên file audio | 2 |
| 2 | Vào trang meeting, xem banner tiến độ chuyển trạng thái | 3, 4 (SSE) |
| 3 | Mở meeting `ready`: transcript có speaker, bấm một đoạn để tua audio | 3 |
| 4 | Tab Tóm tắt: điểm chính, việc cần làm | 4 |
| 5 | Sửa một đoạn, thấy banner "Tóm tắt đã cũ" | revision |
| 6 | Trợ lý: "Cuộc họp quyết định gì?", bấm chip citation | 5 |
| 7 | Trợ lý: "che mấy đoạn người nói bảo đừng ghi vào biên bản", xem diff, Duyệt, vùng thành `[đã ẩn]`, Undo | 6, 7 |
| 8 | `/live`: ghi 20 đến 30 giây, thấy chữ draft, "Dừng & Xử Lý" | UC-15 |
| 9 | Trợ lý workspace: "Việc nào đang quá hạn" | 9 |

---

## Câu hỏi thầy có thể hỏi (trả lời ngắn)

- **Vì sao tách ai-service?** Tách trách nhiệm, scale riêng phần AI. Agent không truy cập DB trực tiếp mà đi qua API có phân quyền và delegated token ngắn hạn.
- **Vì sao outbox mà không gọi Celery ngay?** Tránh DB commit xong mà gửi task lỗi (hoặc ngược lại). Outbox đảm bảo at-least-once, job idempotent nên xử lý lặp vẫn an toàn.
- **Transaction là gì ở đây?** Nhóm các thao tác DB thành một khối: hoặc cùng thành công, hoặc cùng huỷ. Ví dụ upload: Meeting, AudioFile, Job, OutboxEvent hoặc có đủ, hoặc không có gì.
- **Agent sửa sai thì sao?** Agent chỉ đề xuất. Người dùng thấy diff trước khi duyệt. Backend kiểm tra revision và hạn 30 phút. Còn undo trong 15 giây.
- **Chống prompt injection thế nào?** Transcript là dữ liệu không tin cậy trong prompt, tool ghi chỉ tạo proposal, delegated token giới hạn theo người dùng và meeting, và có nhóm eval bảo mật kiểm tra.
- **Vì sao có 2 ASR?** Sherpa local cho draft realtime, miễn phí nhưng không phân biệt speaker. Gladia cho bản chính thức có diarization, chính xác hơn.
- **Hybrid search là gì?** Kết hợp tìm theo nghĩa (vector, pgvector) và theo từ khoá (tsquery), hợp nhất bằng RRF. Từ khoá bù cho tên riêng và số liệu mà embedding hay bỏ sót.
- **State của LangGraph là gì, lưu ở đâu?** `AgentState` gồm `messages` và vài field ngữ cảnh. Được checkpoint vào PostgreSQL theo `thread_id`, nên hỏi tiếp vẫn nhớ.
- **Vì sao smoke chỉ 88% mà vẫn nói là ổn?** Các ca trượt không làm đổi dữ liệu trái phép, chỉ là lỗi hành vi (hỏi lại, gắn citation). Mẫu 50 ca một lượt nên còn dao động theo LLM. Em đã liệt kê để cải thiện.
