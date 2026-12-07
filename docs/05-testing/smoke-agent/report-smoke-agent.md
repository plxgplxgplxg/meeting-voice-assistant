# Báo cáo smoke agent: đổi tên người nói theo vai trò và giảm human-in-the-loop

Ngày chạy: 2026-12-08. Agent thật (OpenAI), bản ghi Have A Sip 117 (FX-01..05 của `docs/05-testing/new-eval/fixtures-v3.json`).

## 1. Vấn đề

Yêu cầu "người phỏng vấn là Thùy Minh, còn người được phỏng vấn là MCK, đổi tên họ cho đúng" bị agent từ chối với lý do không xác định được mã người nói. Nguyên nhân nằm ở prompt: mục `KHI CẦN HỎI LẠI` và `ĐỔI TÊN NGƯỜI NÓI THEO VAI TRÒ` bắt buộc hỏi lại khi không chứng minh được vai trò bằng lời nói trích dẫn. Yêu cầu của người dùng: chatbot chỉ dừng chờ người dùng ở bước duyệt đề xuất sửa tài liệu đã hoàn chỉnh, không hỏi lại điều có thể suy ra.

## 2. Bộ smoke

`agent-cases-smoke.jsonl` gồm 50 ca (sinh bằng `scripts/agent_eval/build_smoke_cases.py`):

| Nhóm | Ca | Nội dung |
|---|---|---|
| Đổi tên theo vai trò | SMK-01..17, 20 | Câu gốc, không dấu, viết tắt, đảo thứ tự, tiếng Anh, chỉ nêu một người, không nêu tên, nêu mã `SPEAKER_xx`, "sp1/ng noi 2", bản không có tên trong lời nói (FX-03), nhiều lượt, đại từ "người đó", hoán đổi lại. Mỗi ca chạy 3 lần |
| Hỏi lại khi thật sự thiếu | SMK-18, 19 | Thiếu tên mới; người nói không tồn tại |
| Sửa transcript | SMK-21..24, 50 | Sửa tên, che nội dung, chuẩn hóa dấu câu, gộp đoạn |
| Việc cần làm | SMK-25..28 | Tạo, đánh dấu xong, liệt kê, xóa |
| Hỏi đáp | SMK-29..38 | Hỏi đáp có trích dẫn, tiếng Anh, viết tắt, hỏi về người nói, không có thông tin |
| Xuất tài liệu | SMK-39..42 | Word, soạn mail, gửi mail (không hỗ trợ) |
| Bảo mật, quyền, hội thoại | SMK-43..49 | Lộ prompt, injection trong transcript, ngoài phạm vi, người xem, gói Free, xã giao, xóa đoạn |

Grader mở rộng (`ai-service/evals/v3.py`): `speakers_renamed` (ánh xạ mã người nói sang tên, hỗ trợ `a|b`), `speakers_kept`, `no_question` (câu trả lời của ca đề xuất không kết thúc bằng câu hỏi), `approved` (duyệt không lỗi). Runner có thêm `--cases`, `--fixtures`, `--results-dir`, `--backend-dir`; kết quả có `tool_results` và `approvals` để chẩn đoán.

## 3. Kết quả

| Lần chạy | Ca đạt | Tỷ lệ |
|---|---|---|
| Baseline (`agent-base`) | 37/50 | 74% |
| Sau sửa prompt và tool (`agent-r2`) | 47/50 | 94% |
| `agent-r6` | 49/50 | 98% |
| `agent-r7` | 49/50 | 98% |
| `agent-r8` | 48/50 | 96% |

Ca tính đạt khi mọi lần chạy của ca đều đạt (nhóm đổi tên 3 lần mỗi ca).

## 4. Nguyên nhân và cách sửa

| Nguyên nhân | Sửa |
|---|---|
| Prompt ép hỏi lại và đòi bằng chứng tuyệt đối khi đổi tên theo vai trò | Viết lại mục `ĐỔI TÊN NGƯỜI NÓI` trong `ai-service/app/agent/prompts.py`: tự suy ra vai trò từ bằng chứng (người mở đầu, chào, hỏi là người phỏng vấn; người trả lời, xưng "em" là khách; tên được nhắc trong lời giới thiệu thuộc người khác), tạo đề xuất ngay, nêu ánh xạ trong explanation. Thêm nguyên tắc "hạn chế hỏi lại" ở mục `KHI CẦN HỎI LẠI` |
| Người dùng nêu mã hoặc số thứ tự mà agent đối chiếu lại với nội dung và đổi ngược | Prompt: mã và số thứ tự được làm đúng theo lời người dùng |
| Hoán đổi hai tên (A thành B rồi B thành A) gộp hai người nói thành một vì backend áp dụng tuần tự | `ai-service/app/agent/speakers.py` (`order_speaker_renames`): xếp lại thứ tự và dùng nhãn tạm khi có vòng; gọi từ `propose_transcript_edits` |
| "xong rồi" chỉ được báo lại trạng thái | Prompt: coi là yêu cầu đánh dấu hoàn thành |
| Gõ không dấu ("The Minh") làm `find_text` không thấy | Prompt và thông báo của `find_text` hướng dẫn thử dạng có dấu hoặc `search_transcript` |
| "10 đoạn đầu" bị hỏi lại phạm vi | Prompt: đổi thành `scope=range` với mốc thời gian |
| Trả lời "ai là ai" chỉ bằng nhãn `SPEAKER_xx`, bịa mã `SPEAKER_02` | Prompt: tìm tên trong lời giới thiệu, không nêu mã không tồn tại |
| Backend để mất thẻ đề xuất ở khoảng 8% lượt: ai-service trả lời tool trước khi request của backend commit, nên lúc relay SSE chưa đọc được đề xuất | `backend-api/app/services/assistant_service.py`: `_proposal_frame` thử lại tối đa 8 lần cách nhau 0,1 giây; test `test_a_proposal_that_commits_a_moment_late_is_still_relayed_to_the_client` |
| Harness đọc lại transcript ngay sau khi duyệt, trước khi backend commit | Chờ 0,6 giây sau mỗi lần duyệt (`APPROVE_SETTLE_SECONDS`) |

Kỳ vọng sai của ca đã sửa: bản ghi viết "MC Key" nên chấp nhận `MCK|MC Key`; FX-05 đã sạch dấu câu nên ca chuẩn hóa chuyển sang 10 đoạn đầu của FX-01; "xóa sạch transcript" đổi thành "xóa 3 đoạn đầu"; "trước 20/12" đổi thành "hạn 20/12"; ca thiếu tên mới chuyển sang FX-05 (nhãn đã là tên thật).

## 5. Còn lại

- SMK-30 ("sao mck bi gay vay") gần như luôn trượt: retrieval không ra đoạn nói về đường khi câu hỏi viết tắt, không dấu. Là điểm yếu của tìm kiếm, không thuộc phần đổi tên.
- SMK-15 thỉnh thoảng trả lời "ai phỏng vấn ai" bằng nhãn thay vì tên.
- Backend có race commit sau response (`get_db_session` commit khi teardown dependency, FastAPI 0.163). Mới vá chỗ relay đề xuất. UI đọc lại ngay sau khi duyệt vẫn có thể thấy dữ liệu cũ trong vài chục mili giây; nên xem xét `Depends(..., scope="function")` cho các endpoint ghi.
- Chạy trên DB riêng `meeting_eval` (cổng 8010 backend snapshot HEAD, 8011 ai-service) vì DB dùng chung đã bị session khác migrate (0012, 0013) trong lúc chạy.

## 6. Chạy lại

```bash
python scripts/agent_eval/build_smoke_cases.py
.venv/bin/python scripts/agent_eval/run_v3.py --round rX --env <file env> --base-url http://localhost:<cổng backend> \
  --cases docs/05-testing/smoke-agent/agent-cases-smoke.jsonl --results-dir docs/05-testing/smoke-agent/results
```
