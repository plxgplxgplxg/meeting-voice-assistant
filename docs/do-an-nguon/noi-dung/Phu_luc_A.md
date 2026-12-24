# CÔNG CỤ VÀ MÀN HÌNH BỔ SUNG

Phụ lục này bổ sung cho Chương [[chapter:Experiment]] danh sách tool của trợ lý và một số màn hình khác của ứng dụng.

## Tool của trợ lý theo từng nơi sử dụng {#sec:cA-1}

Bảng [[tab:cong-cu]] liệt kê tool mà trợ lý được gọi ở từng nơi, theo thiết kế ở mục [[sec:c4-2-3]].

| Nơi sử dụng | Tool chỉ đọc | Tool tạo đề xuất hoặc tài liệu |
|---|---|---|
| Trang chi tiết cuộc họp, phần transcript | `get_meeting_overview`, `search_transcript`, `read_segments`, `find_text`, `get_summary` | `propose_transcript_edits`, `propose_redaction`, `propose_redaction_scan`, `propose_proofread`, `request_summary_regeneration` |
| Trang chi tiết cuộc họp, phần sau họp | Các tool chỉ đọc của trang chủ, trừ `search_deleted_recordings` | `propose_action_item_changes`, `propose_tasks`, `propose_send_tasks`, `propose_follow_up_email`, `propose_follow_up_meeting`, `propose_tags`; `create_artifact`, `export_minutes` |
| Trang chủ, trang trợ lý chung | `search_meetings`, `search_transcripts`, `list_action_items`, `aggregate_meetings`, `get_meeting_summary`, `search_deleted_recordings` | `propose_remind` |
| Phòng họp | `get_live_window`, `get_room_state`, `find_mentions`, `read_segments`, `search_transcript`, `search_transcripts` | `propose_tasks`, `propose_agenda` |

: Tool của trợ lý theo từng nơi sử dụng {#tab:cong-cu}

## Màn hình bổ sung {#sec:cA-3}

Hình [[fig:tl-trang-chu]] là trang chủ, nơi người dùng thấy cuộc họp sắp tới, cuộc họp gần đây và việc cần làm.

![Trang chủ](Hinhve/man-hinh/tl-trang-chu.png){#fig:tl-trang-chu width=0.7}

Trước mỗi buổi họp, trang chuẩn bị (Hình [[fig:tl-chuan-bi]]) nhắc lại việc còn mở, nội dung buổi trước và gợi ý chương trình.

![Trang chuẩn bị cuộc họp](Hinhve/man-hinh/tl-chuan-bi.png){#fig:tl-chuan-bi width=0.7}

Hình [[fig:tl-viec-cua-toi]] gom việc được giao cho người dùng từ nhiều cuộc họp.

![Danh sách việc của tôi](Hinhve/man-hinh/tl-viec-cua-toi.png){#fig:tl-viec-cua-toi width=0.7}
