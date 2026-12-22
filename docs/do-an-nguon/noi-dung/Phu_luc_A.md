# THIẾT KẾ VÀ KẾT QUẢ BỔ SUNG

Phụ lục này bổ sung cho Chương [[chapter:Experiment]] danh sách công cụ của trợ lý, kết quả so sánh các mô hình nhận dạng cục bộ và một số màn hình của ứng dụng.

## Công cụ của trợ lý theo hồ sơ {#sec:cA-1}

Bảng [[tab:cong-cu]] liệt kê công cụ mà tác tử được dùng trong từng phạm vi hội thoại, theo thiết kế ở mục [[sec:c4-2-3]].

| Hồ sơ | Công cụ chỉ đọc | Công cụ tạo đề xuất hoặc tài liệu |
|---|---|---|
| Cuộc họp: transcript | `get_meeting_overview`, `search_transcript`, `read_segments`, `find_text`, `get_summary` | `propose_transcript_edits`, `propose_redaction`, `propose_redaction_scan`, `propose_proofread`, `request_summary_regeneration` |
| Cuộc họp: sau họp | Năm công cụ đọc của hồ sơ thư viện | `propose_action_item_changes`, `propose_tasks`, `propose_send_tasks`, `propose_follow_up_email`, `propose_follow_up_meeting`, `propose_tags`; `create_artifact`, `export_minutes` |
| Thư viện | `search_meetings`, `search_transcripts`, `list_action_items`, `aggregate_meetings`, `get_meeting_summary`, `search_deleted_recordings` | `propose_remind` |
| Phòng họp | `get_live_window`, `get_room_state`, `find_mentions`, `read_segments`, `search_transcript`, `search_transcripts` | `propose_tasks`, `propose_agenda` |

: Công cụ của trợ lý theo hồ sơ {#tab:cong-cu}

## So sánh mô hình nhận dạng cho bản nháp {#sec:cA-2}

Ba mô hình Zipformer streaming được chạy trên CPU Apple Silicon với một tệp hội thoại hai người dài 530 giây. Do không có bản chép tay, bản phiên âm của Gladia được dùng làm tham chiếu, nên WER trong Bảng [[tab:asr-local]] là độ lệch so với Gladia chứ không phải sai số tuyệt đối. RTF là thời gian giải mã chia cho thời lượng âm thanh.

| Mô hình | Dung lượng | WER so với Gladia | RTF |
|---|---|---|---|
| VietNote-Zipformer-78M, int8 | 87 MB | 13,8% | 0,027 |
| VietNote-Zipformer-78M, fp32 | 287 MB | 14,1% | 0,040 |
| Zipformer-30M-RNNT-6000h | 51 MB | 11,3% | 0,031 |

: Kết quả nhận dạng streaming cục bộ {#tab:asr-local}

Đồ án chọn bản int8 vì nhẹ, nhận được từ tiếng Anh xen trong câu và gần như không kém bản fp32. Mô hình thứ ba có WER thấp nhất nhưng xuất toàn chữ hoa và giấy phép không cho tạo bản phái sinh.

## Màn hình bổ sung {#sec:cA-3}

Hình [[fig:tl-trang-chu]] là trang chủ với cuộc họp sắp tới, cuộc họp gần đây và việc cần làm. Hình [[fig:tl-chuan-bi]] là tóm lược trước cuộc họp, được tạo từ các buổi liên quan. Hình [[fig:tl-viec-cua-toi]] tập hợp việc được giao cho người dùng từ nhiều cuộc họp.

![Trang chủ](Hinhve/man-hinh/tl-trang-chu.png){#fig:tl-trang-chu width=0.68}

![Tóm lược trước cuộc họp](Hinhve/man-hinh/tl-chuan-bi.png){#fig:tl-chuan-bi width=0.62}

![Danh sách việc của tôi](Hinhve/man-hinh/tl-viec-cua-toi.png){#fig:tl-viec-cua-toi width=0.68}

