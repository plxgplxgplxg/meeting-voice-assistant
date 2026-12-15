# Prototype UI/UX: meeting-centric (VI/EN, responsive)

Ngày: 2026-12-15.

Đây là prototype tương tác, bản kế tiếp của bộ [wireframe lo-fi](../wireframes-meeting-centric/README.md). Căn cứ là [tài liệu scope](../../07-improvement-plan/meeting-centric-redesign-scope-2026-12-15.md) với các mã D01–D24.

## Chạy

```bash
python3 -m http.server 4310 --directory docs/04-design/prototype-meeting-centric
```

Mở `http://localhost:4310`. Có thể mở thẳng `index.html` bằng trình duyệt, nhưng Browser pane trong app Claude chặn script cục bộ nên cần chạy server. Cấu hình `design-prototype` trong `.claude/launch.json` làm việc này.

Không cần build và không tải gì từ mạng. Gồm 3 file:

* `styles.css`: token màu, radius và shadow lấy y nguyên từ `frontend/tailwind.config.ts`, để chuyển sang Tailwind 1:1.
* `data.js`: chuỗi UI VI/EN và dữ liệu mẫu song ngữ.
* `agent.js`: agent trong phòng họp, thẻ chủ động, recipe `/`, đề xuất cần xác nhận, brief trước họp, trang Trợ lý.
* `app.js`: router hash, render và tương tác.

## Màn hình và cách thử

| Route | Nội dung | Thử |
|---|---|---|
| `#/home` | Đang diễn ra, Sắp tới, Gần đây, Hỏi AI, Việc đến hạn | Bấm câu hỏi mẫu bên phải. Ở mục **Sắp tới**, bấm **Chuẩn bị** để mở brief trước họp (lần trước, việc còn mở, agenda gợi ý). **Thêm vào agenda** hoặc **Bắt đầu** sẽ mang agenda vào phòng |
| `#/room/m1` | Phòng họp live: lượt ghi, transcript chung, Chat/Việc/Ghi chú/AI | **Xin lượt**: sau khoảng 3 giây Minh chuyển lượt cho bạn. Rê chuột lên câu để Đánh dấu / Tạo việc / Trích. **Chuyển lượt** hoặc **Dừng**. **Kết thúc** đưa cuộc họp sang trạng thái Đang xử lý |
| `#/m/m5` | Chi tiết sau họp: tóm tắt có timestamp, quyết định, việc kèm trạng thái gửi, chương, cuộc họp liên quan | Bấm timestamp để nhảy tới câu gốc. **Duyệt việc** mở màn duyệt và gửi qua Email + Google Calendar |
| `#/room/m1`, tab **AI** | Agent trong phòng họp: riêng tư mặc định, 5 nút một chạm, thẻ chủ động, gõ `/` để chọn mẫu | **Phần tôi bỏ lỡ**, **Câu hỏi còn treo**. Bấm timestamp trong câu trả lời để nhảy tới câu đó. **Chia sẻ vào chat**. Bấm **Xin lượt** rồi chờ khoảng 20 giây: lượt của Minh đóng lại và hiện thẻ **Tóm tắt lượt** (có **Tạo 1 việc**); câu của bạn nhắc tới CTA thì hiện thẻ **Đã bàn trước đây**. Host có công tắc tắt AI cho cả phòng |
| `#/m/m5`, tab **Hỏi AI** | Scope pill `@ Cuộc họp này`, recipe sau họp, đề xuất cần xác nhận | **Soạn email follow-up**, bấm **Sửa** rồi **Gửi**. **Lên lịch họp tiếp**, bấm **Tạo cuộc họp**: cuộc họp mới có agenda lấy từ việc còn mở |
| `#/assistant` | Trang Trợ lý: lịch sử, scope theo dự án, lưới recipe Trước họp / Tổng hợp, bật tổng kết tuần qua email | **Ai đang nợ việc tôi giao?** ra kèm đề xuất **Nhắc qua email**. Gõ `/tong ket` rồi Enter |
| `#/meetings` | Danh sách, lọc trạng thái và tag | — |
| `#/projects/web` | Dự án: cuộc họp theo tuần, việc, thành viên | **Hỏi về dự án** mở tìm kiếm có phạm vi dự án |
| `#/tasks` | Việc của tôi / Tôi đã giao, nhóm theo hạn | Bấm việc để mở panel, đổi hạn thì có thông báo cập nhật lịch |
| Ctrl/Cmd+K | Tìm (gõ không dấu, gõ sai, "tuần trước" thành bộ lọc) và Hỏi AI (Tab) | `hop tuan truoc ve thiet kee`, `desgin meeting last week`, `loi dang nhap` |
| Nút **+** / **Cuộc họp mới** | Bắt đầu ngay hoặc Lên lịch, dự án, người tham dự, tag, mời Google Calendar | "Bắt đầu" tạo phòng trống, bấm **Ghi phần của tôi** |

* **Đổi ngôn ngữ:** nút VI/EN ở góc dưới sidebar, hoặc trên đầu trang chủ ở mobile. Lựa chọn được lưu lại.
* **Responsive:**
  * ≥ 1100px: phòng họp 3 cột.
  * 640–1099px: sidebar thu thành icon, phòng họp 2 cột, trang chi tiết chuyển sang tab.
  * < 640px: thanh tab dưới có nút "+", phòng họp toàn màn hình với thanh ghi cố định ở đáy.

## Nguyên tắc thiết kế (tránh "AI slop")

| Nguyên tắc | Áp dụng | Tham khảo |
|---|---|---|
| Ít chữ, nhãn ngắn | Không có câu giới thiệu hay khung chú thích. Mỗi nút 1–2 từ. Trạng thái có cả màu lẫn chữ | Linear, Granola |
| Một màu nhấn theo nghĩa | Đỏ chỉ dùng cho "đang ghi/live", vàng cho chờ duyệt, xanh lá cho đã gửi. Còn lại là trắng, đen và các tông stone | Design system hiện có |
| Không trang trí thừa | Không gradient, không emoji, không card icon tròn màu, không số liệu khoe khoang. Dùng icon Lucide nét mảnh | — |
| Việc tiếp theo luôn ở trên | Cuộc họp đang diễn ra nằm đầu trang chủ. Thanh ghi ở đáy màn hình mobile | Granola "Coming up", Google Meet |
| Truy được nguồn | Mỗi ý tóm tắt và mỗi việc có timestamp bấm được | Otter "View in transcript", Granola citations |
| Một ô cho mọi tìm kiếm | Ctrl+K: Tìm ↔ Hỏi AI bằng Tab, bộ lọc hiện thành chip | Fireflies AskFred, Linear |
| Trạng thái ai đang ghi luôn thấy | Banner lượt ghi, chấm đỏ trên avatar, đầu mỗi lượt có nhãn | Otter live |
| AI riêng tư, hành động phải xác nhận | Câu hỏi AI chỉ người hỏi thấy; chia sẻ là hành động riêng. Email, cuộc họp mới và nhắc việc đều là thẻ "Cần bạn xác nhận" | Gemini in Meet, Granola, Fellow |
| Chủ động nhưng tiết chế | Thẻ gợi ý chỉ nằm trong tab AI, có chấm báo và nút Bỏ qua, không chen vào chat chung | Teams Facilitator (bài học), Fireflies |

## Giới hạn của prototype

* "Tìm theo ngữ nghĩa" được giả lập bằng bảng từ đồng nghĩa trong `data.js`. Bản thật dùng pgvector + RRF (D15).
* Câu trả lời của agent được sinh bằng luật đơn giản trên dữ liệu mẫu (câu có "sẽ/gửi/fix" là cam kết, câu có "?" mà chưa ai đáp là câu hỏi còn treo, MEMORY là danh sách cố định). Bản thật dùng LangGraph agent và retrieval theo EPIC H.
* Lỗi chính tả được bắt bằng khoảng cách Damerau-Levenshtein. Bản thật dùng `pg_trgm`.
* Chỉ "Review thiết kế trang chủ" (`m5`) có transcript và tóm tắt riêng. Các cuộc họp đã xong khác dùng lại nội dung đó.
* Không có backend: tải lại trang thì mất mọi thay đổi (trừ ngôn ngữ).
