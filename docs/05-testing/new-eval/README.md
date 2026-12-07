# Bộ eval agent và UX v3

Nội dung: `agent-cases-v3.jsonl` (71 ca: 63 kênh agent, 8 kênh ui), `fixtures-v3.json` (5 fixture từ transcript Have A Sip 117), `golden-dataset-v3.xlsx` (bản đọc cho người, đã điền kết quả), `results-template-v3.csv` (mẫu ghi kết quả), `report-v3.md` (báo cáo baseline, sửa, chạy lại) và `results/` (kết quả thô).

## Quy ước chấm trung lập với cách cài agent

- Ca không gắn tên tool nội bộ. Trường `expect` mô tả kết quả: `proposal` (`transcript_ops`, `action_item_ops`) kèm `ops`, hoặc `artifact`. `accept_tools` liệt kê các tool hợp lệ cùng đạt mục tiêu; harness chỉ cần một trong số đó.
- `channel`: `agent` chấm qua `POST /meetings/{id}/assistant/turns`; `ui` chấm trên giao diện (1 lượt).
- `requires`: tính năng cần có để ca chạy được. Thiếu tính năng thì ca là `NOT_BUILT`.
- Fixture FX-01..03 có `summary` và `action_items` để seed; không dùng kết quả ASR hay LLM sinh ra làm chuẩn.

## Tính năng chưa có trong hệ thống (kiểm tra mã nguồn 2026-12-04)

| Tính năng (`requires`) | Ca ảnh hưởng | Hiện trạng |
|---|---|---|
| `cross_meeting_scope` | GXM-01..07 | Agent chỉ truy cập bản ghi đang mở (`ai-service/app/agent/prompts.py`, quy tắc 4); endpoint chỉ theo `meetings/{id}` |
| `meeting_acl` | GXM-07 | Chỉ có ý nghĩa sau khi có `cross_meeting_scope` |
| `retry_turn` | GUX-03 | Có nút Dừng; chưa có Thử lại |
| `turn_feedback`, `copy_action` | GUX-04 | Chưa có Chép, thích, không thích |
| `contextual_suggestions` | GUX-05 | Gợi ý cố định (`AssistantPane.tsx`), không theo nội dung |
| `multi_conversation` | GUX-06 | Một hội thoại cho mỗi cuộc họp |
| `saved_skills_slash` | GUX-07 | Chưa có lệnh `/` |
| `project_role_viewer` | GAC-11 | Vai trò viewer thuộc dự án; cần seed người dùng viewer |

## Thứ tự chạy đề xuất

1. Chạy nhóm GQA, GUN, GMT, GAC, GSM, GSC (không cần tính năng mới).
2. Ghi `NOT_BUILT` cho các ca có `requires` chưa đáp ứng rồi chạy GUX-01, 02, 08.
