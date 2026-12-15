# Kịch bản thuyết trình: graph LangGraph tổng hợp của trợ lý AI

Hình: `thuyet-trinh-diagrams/langgraph-tro-ly-tong-hop.png` (nguồn `.puml`).

## Lưu ý trung thực (nói trước nếu bị hỏi)

- `input_guard` và `output_guard` là **thiết kế đích**, chưa cài thành node. Hiện các kiểm tra này nằm trong prompt, trong tool và trong `AgentTurnRunner`.
- Hiện có hai graph compile riêng từ cùng `build_graph` (profile meeting và workspace). Hình gộp thành một graph, khác nhau ở bộ tool.
- `orchestrator` là node `agent` hiện tại, chưa tách riêng.

## Nói theo hình (khoảng 3 phút)

1. **Vào:** HumanMessage, checkpointer nạp lịch sử theo `thread_id`.
2. **input_guard:** kiểm tra 5 điều trước khi tốn token LLM: phạm vi hợp lệ, injection, gửi dữ liệu ra ngoài, nội dung xúc phạm, UUID bản ghi khác. Vi phạm thì `reject`, trả lời từ chối ngắn, không gọi tool.
3. **orchestrator:** node LLM duy nhất quyết định. Mỗi lượt nhận prompt theo profile, ngày hiện tại, tên người dùng, đoạn đang chọn. Nó chọn tool bằng function calling.
4. **Chọn tool kiểu gì:**
   - Profile quyết định tool nào tồn tại: workspace không có nhóm đề xuất và tài liệu.
   - Prompt định hướng: mặc định bản ghi đang mở dùng nhóm 1; chỉ khi nói rõ bản ghi khác hoặc nhiều bản ghi mới dùng nhóm 2; muốn sửa thì tra cứu trước rồi mới `propose_*`; câu mơ hồ thì hỏi lại một câu, không gọi tool.
   - Có thể gọi nhiều tool nối tiếp, dừng khi đủ dữ kiện hoặc chạm `recursion_limit` 24.
5. **tools:** 4 nhóm. Nhóm 1 và 2 chỉ đọc; nhóm 3 chỉ tạo proposal chờ người dùng duyệt; nhóm 4 xuất tài liệu. Lỗi tham số trả lại LLM tự sửa; lỗi có thể đã ghi thì không retry.
6. **output_guard:** kiểm nhãn `[S#]` `[M#]` `[T#]` có trong nguồn đã đọc, không lộ `[đã ẩn]`, không khẳng định đã áp dụng thay đổi, giới hạn độ dài. Sai thì quay lại orchestrator sửa tối đa 1 lần.
7. **stream_events:** phát token, tool_start, tool_end, proposal, citation, card, done.

## Bảng khi nào gọi tool nào

| Nhóm | Tool | Gọi khi |
|---|---|---|
| 1 Hỏi đáp | get_meeting_overview | Hỏi ai nói, bao nhiêu người, thời lượng |
| 1 | search_transcript | Hỏi theo ý; truy vấn 1-3 từ khoá; gán [S#] |
| 1 | read_segments | Nêu phút/giây hoặc đoạn đang chọn |
| 1 | find_text | Tìm đúng chuỗi; lấy segment_id trước khi sửa |
| 1 | get_summary | Tóm tắt, ý chính, việc cần làm, hạn |
| 2 Xuyên bản ghi | search_meetings | Chọn bản ghi theo chủ đề, nhóm, người, ngày |
| 2 | search_transcripts | Tìm câu nói trong nhiều bản ghi |
| 2 | list_action_items | Việc theo người, hạn, quá hạn |
| 2 | aggregate_meetings | Đếm, tổng giờ, nhóm theo category |
| 2 | get_meeting_summary | Đọc tóm tắt một bản ghi đã chọn |
| 2 | search_deleted_recordings | Hỏi về thùng rác (chỉ workspace) |
| 3 Đề xuất | propose_transcript_edits | Sửa chữ, đổi tên người nói (tối đa 200 thao tác) |
| 3 | propose_proofread | Chuẩn hoá chính tả, dấu câu, viết hoa |
| 3 | propose_redaction | Người nói yêu cầu không ghi một đoạn |
| 3 | propose_redaction_scan | Che mọi chỗ phù hợp trong cả bản ghi |
| 3 | propose_action_item_changes | Thêm, sửa, xoá việc cần làm |
| 3 | request_summary_regeneration | Yêu cầu tóm tắt lại |
| 4 Tài liệu | export_minutes | Xin biên bản (mặc định docx) |
| 4 | create_artifact | Email hoặc tài liệu tự soạn |
