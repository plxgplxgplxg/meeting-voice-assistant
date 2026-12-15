# Scope tái thiết kế: từ "ứng dụng bản ghi" sang "nền tảng cuộc họp cộng tác có AI"

Ngày: 2026-12-15 — Vai trò: Business Analyst — Nguồn: góp ý GVHD, khảo sát 12 sản phẩm tương tự (UX/UI và nghiệp vụ), hiện trạng code.

Cấu trúc tài liệu:

* Phần I: Bài toán và hiện trạng.
* Phần II: Khảo sát sản phẩm tương tự.
* Phần III: **Quyết định thiết kế đã chốt**.
* Phần IV: Domain model.
* Phần V: Yêu cầu chức năng chi tiết.
* Phần VI: Yêu cầu phi chức năng.
* Phần VII: Lộ trình và tiêu chí nghiệm thu.
* Phần VIII: Rủi ro.

---

# PHẦN I. BÀI TOÁN VÀ HIỆN TRẠNG

## 1. Góp ý của GVHD (chuẩn hóa thành vấn đề)

| # | Vấn đề | Diễn giải nghiệp vụ |
|---|---|---|
| P1 | Sai thực thể trung tâm | App đang là "nơi tải bản ghi để lấy transcript". Đề tài là *AI hỗ trợ cuộc họp*: cuộc họp là trung tâm, bản ghi chỉ là sản phẩm phụ. |
| P2 | Một người một cuộc họp | Cần nhiều người tham gia cùng một cuộc họp, lần lượt ghi phần của mình (mỗi trưởng bộ phận ghi phần của bộ phận mình). Mọi người cùng xem transcript realtime, có chat/ghi chú của từng người. |
| P3 | Không có lý do để dùng | "Tải file lên để xem transcript, tóm tắt, việc cần làm" thì ChatGPT hay NotebookLM cũng làm được. Giá trị phải nằm ở **quá trình họp cộng tác** và **theo dõi sau họp**. |
| P4 | Tìm kiếm yếu | Thanh tìm kiếm chung phải hiểu ngữ nghĩa, chịu được lỗi chính tả, hiểu "cuộc họp tuần trước về thiết kế". Kết quả ưu tiên cuộc họp liên quan hoặc cùng dự án. Cần có tag. Latency thấp. |
| P5 | Giao việc nằm trong app | Người dùng không mở app để nhận việc. Việc phải đẩy sang Calendar, Jira hoặc email và vẫn sửa được. |
| P6 | UX kém | Người mới vào không biết dùng. Phải bằng hoặc hơn đối thủ, responsive mobile, có khảo sát người dùng. |

## 2. Hiện trạng code

| Khía cạnh | Hiện trạng | Khoảng trống |
|---|---|---|
| `meetings` | Chỉ có `created_by`, `status` xử lý, không có lịch, participants, tag, project trực tiếp | Thực chất là một "processing job" |
| `live_sessions` | Gắn với 1 `user_id`; có `last_seq`, `parts_count` (resume được) | Không có khái niệm nhiều lượt ghi của nhiều người |
| Projects | `projects`, `project_members`, `project_invitations`, `project_meetings` (n-n) | Không có "tạo cuộc họp trong dự án", vai trò dự án chưa rõ |
| Search | `retrieval_service`, `workspace_search` (embedding, digest, ranking) chỉ phục vụ agent chat | Thanh search chính không dùng semantic, không trigram, không ưu tiên dự án |
| Action items | `action_items` nội bộ, có `outbox_events` | Không đồng bộ ra ngoài |
| Navigation | `/meetings`, `/live` (tách riêng), `/projects`, `/trash` | Không có Home, không có "Việc của tôi", `live` tách khỏi meeting |
| Tag, chat, comment | Không có | — |

Tài sản tái sử dụng được: pipeline live ASR (draft segment và SSE), diarization, tóm tắt, agent LangGraph, embedding/digest, outbox, OAuth Google login, soft delete/trash.

---

# PHẦN II. KHẢO SÁT SẢN PHẨM TƯƠNG TỰ

## 3. Danh sách sản phẩm khảo sát

| Nhóm | Sản phẩm | Lý do chọn |
|---|---|---|
| AI notetaker quốc tế | Otter.ai, Fireflies.ai, tl;dv, Fathom, Read.ai, Granola, Circleback | Dẫn đầu thị trường, mỗi bên mạnh ở một mặt |
| Quản lý cuộc họp | Fellow | Mô hình agenda, chuỗi cuộc họp, action item đồng bộ hai chiều |
| Nền tảng họp tích hợp AI | Microsoft Teams Copilot (Intelligent Recap, Facilitator), Zoom AI Companion | Chuẩn UX doanh nghiệp |
| Sản phẩm Việt | Lutino, AimeNote (Aimesoft), AI Meeting Notes (Mantis/xhuman) | Đối thủ trực tiếp ở thị trường tiếng Việt |

## 4. Phân tích UX/UI theo màn hình

### 4.1 Trang chủ / điểm vào

| Sản phẩm | Pattern | Nhận xét |
|---|---|---|
| Granola | Home gồm **Coming up** (cuộc họp sắp tới từ calendar), danh sách note gần đây, thanh **Ask anything** ở đáy, nút recipe ("List recent todos", "Write weekly recap"). Sidebar: My notes / Team space / Folders | Gọn, lấy lịch làm trung tâm; người mới thấy ngay việc tiếp theo |
| Otter | Danh sách conversation, nút **Record** góc phải trên, folder/channel | Thiên về bản ghi, giống app mình hiện nay |
| Fireflies | Tab **Meetings** ở menu trái → mở Notepad | Thiên về thư viện |
| Fellow | Cuộc họp từ calendar tự hiện, thêm note/agenda ngay từ lịch | Cuộc họp là trung tâm |

**Rút ra:** sản phẩm tốt nhất về UX (Granola, Fellow) đặt **cuộc họp sắp tới hoặc đang diễn ra** lên đầu chứ không đặt danh sách file.

### 4.2 Trong cuộc họp (live)

| Sản phẩm | Pattern |
|---|---|
| Otter | Live transcript chia sẻ qua link hoặc mời. Người được mời cùng **highlight, comment, thêm ảnh, giao action item** ngay khi đang họp. Highlight đổ vào panel **Takeaways** bên phải. Có live summary để người đến muộn bắt kịp. Có chế độ trình chiếu transcript toàn màn hình. Mất mạng thì vẫn ghi âm, có mạng lại thì xử lý tiếp. |
| Teams Facilitator | Ghi chú AI realtime trong một Loop component (tóm tắt chạy, quyết định, action item) **mọi người cùng sửa được**, sau họp vẫn còn. |
| Granola | Màn hình chính là **notepad trống**, không phải transcript. Recording là một "pill" nổi nhỏ. Sau họp AI "enhance" ghi chú của người dùng bằng transcript. Có pause, disclosure khi đang ghi. |
| Fellow | Agenda cộng tác: người tham dự thêm talking point trước họp. Ghi chú và action item cùng soạn trong lúc họp. |

**Rút ra:** không đối thủ nào có mô hình **nhiều người lần lượt ghi trong một phòng**. Họ đều dùng bot vào Zoom/Meet hoặc một máy ghi. Đây là khoảng trống cho bối cảnh họp trực tiếp ở doanh nghiệp Việt, và trùng với yêu cầu của GVHD.

### 4.3 Trang chi tiết sau họp

| Sản phẩm | Layout |
|---|---|
| Fireflies Notepad | **2 panel**: trái là AI summary, notes, action items; phải là transcript. Header có rename, regenerate, đổi ngôn ngữ, download, Share recap, push sang tool khác. Sidebar công cụ: Smart Search (lọc câu hỏi, task, ngày, số liệu, sentiment, topic, speaker), Index, Soundbites, Comments (theo timestamp), Bookmarks. Có Find/Replace và Edit transcript (autosave, undo). Summary có template (sales, 1:1…). |
| Otter | Panel phải gồm AI Action Items, Otter Chat, Comments. Action item có icon **"View in transcript"** để nhảy đến chỗ xuất phát và nút **Assign**. |
| Teams Intelligent Recap | Tab Recap: AI notes, việc đề xuất (gắn người nói), **speaker timeline**, **chapters theo chủ đề**, hỏi Copilot. |
| Granola | **Citation khi hover**: rê chuột lên ý trong ghi chú sẽ thấy đoạn transcript gốc. Note template, đổi template thì sinh lại. |

### 4.4 Tìm kiếm và tổ chức

| Sản phẩm | Tìm kiếm | Tổ chức |
|---|---|---|
| Otter | Keyword (Basic); lọc theo speaker, date (Pro); AI Chat scope bằng `@`/`#` theo conversation, folder, channel, company; câu trả lời có link nguồn | Folder, Channel, Company. **Không có tag gốc** |
| Fireflies | Global search (keyword, host, date, title); AskFred mở từ thanh search hoặc phím tắt; mặc định trên mọi meeting, thu hẹp bằng cách chọn meeting | Channels; Topic Trackers |
| Granola | **Memory Scope Toggle**: mở chat ở đâu thì tìm ở đó (home = tất cả, folder = folder, meeting = meeting, person/company); tick chọn nhiều meeting | Space, Folder, People/Companies |
| tl;dv | Chọn meeting/folder rồi hỏi; **Recurring AI Reports** (báo cáo tự chạy theo tuần/tháng) | Folder, filter theo thành viên, topic, khách hàng |
| Read.ai | Ask Read: tìm cả meeting, email, chat, docs qua knowledge graph | — |
| Circleback | Câu trả lời **có trích dẫn** xuyên meeting, click từ để nhảy đúng timestamp | — |
| Fellow | — | **Meeting series**: chuỗi họp định kỳ, việc chưa xong tự chuyển sang agenda buổi sau |

**Rút ra:**

1. Cần có hai chế độ, **Tìm** (danh sách kết quả) và **Hỏi** (câu trả lời AI có trích dẫn), dùng chung một ô nhập.
2. Phạm vi tìm theo ngữ cảnh đang đứng.
3. Click kết quả thì nhảy đến đúng timestamp.
4. Tag gốc và "cuộc họp liên quan" ít đối thủ làm tốt, nên đây là điểm khác biệt.

### 4.5 Giao việc và tích hợp

| Sản phẩm | Cách làm |
|---|---|
| Otter | AI tự giao action item sau họp, giao thủ công cho người được share hoặc người trong workspace; đẩy sang Jira, Asana |
| Fireflies | Action item trong summary, nút Create/Draft; đẩy sang Trello, ClickUp, Asana, CRM, Slack, Notion |
| Fellow | Một hoặc nhiều assignee, due date; **đồng bộ hai chiều** với Jira (trạng thái), Asana (theo series hoặc theo item) |
| Teams | Việc là **đề xuất**, người dùng phải xác nhận mới thành task Planner/To Do |
| Fathom | **Email recap khoảng 30 giây sau khi kết thúc** cuộc họp, kèm action items và link timestamp. Reviewer ghi nhận tỉ lệ mở khoảng 70%, so với 20–30% của tool khác |
| Mantis (VN) | Tích hợp Notion, Confluence, Jira, có self-host |

### 4.6 Mobile và onboarding

* **Mobile:** Otter và Fireflies có app riêng, ghi âm họp trực tiếp bằng nút Record. Thanh Pause/Resume/Stop. Chia sẻ link trên màn Share. Chạy nền.
* **Onboarding:**
  * Fathom: sign in Google/Microsoft, vài câu hỏi, kết nối calendar, khoảng 2 phút.
  * Otter: vào là ghi hoặc import được ngay.
  * Granola: calendar sync làm việc onboarding thay cho tour, template thay đổi theo loại người dùng chọn lúc cài.
* **Thời điểm nhận giá trị:** tóm tắt có trong inbox ngay sau khi họp là yếu tố giữ chân người dùng mạnh nhất.

### 4.7 Đối thủ Việt Nam

* **Lutino:** ghi chú tiếng Việt, tích hợp Zoom/Teams/Meet, máy chủ đặt tại VN.
* **AimeNote:** dịch realtime Anh–Việt–Nhật, tạo biên bản.
* **Mantis AI Meeting Notes:** ghi và nhận diện người nói tiếng Việt, biên bản trong khoảng 3 phút, tích hợp Jira/Notion/Confluence.
* Theo các bài review, Fireflies, Fathom, Zoom AI Companion và Notta có hỗ trợ tiếng Việt ở mức khác nhau.

Không sản phẩm nào trong số này có phòng họp cộng tác nhiều người ghi nối tiếp.

### 4.8 Trợ lý AI (agent) bên trong các sản phẩm

Khảo sát ngày 15/12/2026, nguồn ở cuối tài liệu. Câu hỏi đặt ra: agent của đối thủ làm được gì **trước, trong và sau** cuộc họp, hành động ghi nào được phép, và cơ chế an toàn ra sao.

| Sản phẩm | Agent | Thời điểm | Năng lực nổi bật | Hành động ghi | Cơ chế an toàn |
|---|---|---|---|---|---|
| Otter | AI Chat (làm lại 04/2026), Meeting Agent "Hey Otter" | Trong + sau | Hỏi một cuộc họp hoặc cả kênh/thư mục. Gọi "Hey Otter" giữa cuộc họp để hỏi lịch sử các cuộc họp. Soạn email, recap. Work Mode làm brief trước họp (nguồn bên thứ 3) | Tạo action item, lên lịch follow-up (sinh link event để người dùng tự xác nhận), dừng/tạm dừng ghi | Chỉ dùng cuộc họp mà **mọi người đang có mặt** đều được xem. Chat riêng tư mặc định. Quota 20/50/200 câu/tháng |
| Fireflies | AskFred trong Live Assist | Trong + sau | 4 nút có sẵn: Follow up, Catch up 1 phút, Summarize so far, Action items. Thẻ chủ đề sinh động. Nguồn: cuộc họp hiện tại, 30 ngày gần nhất, web. AI Skills gọi bằng "/" | Chủ yếu chỉ đọc | Câu hỏi về cuộc họp chỉ người hỏi thấy. Host khóa quyền xem pane. Tính credit theo câu |
| Granola | Chat + Recipes | Sau, xuyên cuộc họp | Phạm vi theo nơi mở (một cuộc họp / tất cả / folder / người-công ty), Cmd+J. Recipes "/" chia Discover/My/Workspace, đặt chạy một hay nhiều cuộc họp. Luôn có trích dẫn | Soạn Gmail, Slack, Calendar event | Không gửi gì khi người dùng chưa xác nhận trong chat |
| Fellow | Ask Fellow | Trước + trong + sau | 14 nhóm tool: hỏi đáp, soạn tài liệu, đọc file đính kèm, sửa agenda, CRUD việc, template, help center, web, kênh, clip, tra người, xếp lịch follow-up theo lịch rảnh, nháp email. Focus pill (`@kênh`, `& Bộ lọc`, một cuộc họp) giữ suốt phiên. Memory phải bật mới lưu | Có (agenda, việc, lịch, nháp email) | Đi theo quyền sẵn có. Chọn giờ rồi mới đặt lịch. Email mở dạng nháp trong Gmail. Admin tắt được web search |
| Read AI | Ask Read (Search Copilot) | Xuyên nguồn | Hỏi xuyên cuộc họp, email, Slack, Drive, có trích dẫn. "Prepare" gom agenda trong ngày và tài liệu đọc trước | Ada trả lời email thay người dùng | — |
| Zoom | AI Companion 3.0 | Trong + sau | "Catch me up", "Was my name mentioned?", việc đến giờ. Người vào muộn được tóm tắt phần đã lỡ. Template follow-up sau họp, báo cáo cuối ngày, truy xuất từ Drive | Lên lịch họp, nháp email | — |
| Microsoft Teams | Copilot + Facilitator | Trong | Câu hỏi mẫu: quyết định đến giờ, câu hỏi còn treo, "chỗ nào đang bất đồng". Facilitator ghi chú live, bám agenda. Từ 08/2026 tự phát hiện câu hỏi dữ kiện chưa ai trả lời và đăng câu trả lời lấy từ web vào chat | Ghi chú, agenda | Cần license, admin duyệt. Tính năng chủ động bị tranh cãi về rủi ro |
| Google Meet | Ask Gemini | Trong | Tóm tắt, bắt kịp khi vào muộn, việc và quyết định, hỏi đáp realtime. Nguồn: phụ đề, file Workspace, web | — | Chỉ người hỏi thấy. Không lưu sau họp. Host tắt cho cả phòng. Banner đồng ý |
| tl;dv | Ask tl;dv + AI Reports | Sau, xuyên cuộc họp | Chọn nhiều cuộc họp (hơn 100) để hỏi. Báo cáo định kỳ gửi về hộp thư. Agent tổng hợp nhiều cuộc họp gửi sang Slack/Notion | — | Giới hạn lượt dùng |
| Fathom | Ask Fathom | Sau, xuyên cuộc họp | Hỏi một cuộc họp hoặc toàn tài khoản. Prompt theo vai trò. Lưu thành collection | Đẩy sang CRM | — |
| Circleback | AI search + Automations | Sau | Câu trả lời trỏ đúng thời điểm trong cuộc họp. Trích dữ liệu có cấu trúc thành bảng. Automation theo tag, người hoặc tên cuộc họp | Linear, Notion, Slack, webhook | — |
| Notion | AI Meeting Notes + Agent | Trong + sau | Skills một chạm: "catch me up", "create follow-up tasks". Tạo task vào database kèm owner và hạn | Tạo task | Khuyên duyệt task trước khi dùng. Tự thừa nhận AI đoán người làm kém |
| Lutino (VN) | — | — | Không thấy chatbot hỏi đáp công khai. Mạnh ở thư ký cuộc họp, giao việc, nhắc qua Calendar | — | — |

#### Phân loại năng lực, so với agent hiện có

Agent hiện có (LangGraph trong `ai-service/app/agent`):
- **Profile meeting:** đọc gồm `get_meeting_overview`, `search_transcript`, `read_segments`, `find_text`, `get_summary`. Ghi qua đề xuất rồi xác nhận gồm `propose_transcript_edits`, `propose_redaction(_scan)`, `propose_proofread`, `propose_action_item_changes`, `request_summary_regeneration`, `export_minutes`, `create_artifact`.
- **Profile workspace:** `search_meetings`, `search_transcripts`, `list_action_items`, `aggregate_meetings`, `get_meeting_summary`.
- **Đã có sẵn:** đa phiên chat, phạm vi dự án, card, trích dẫn `[S#]`.

| Nhóm | Năng lực | Đối thủ có | Mình hiện có | Quyết định |
|---|---|---|---|---|
| Trước họp | Brief: cuộc họp trước cùng chủ đề, việc còn mở, câu hỏi còn treo | Otter, Read, Fireflies (Prep), Fellow | Không | **P0** (H5) |
| Trước họp | Gợi ý và sửa agenda | Fellow | Không | **P0**, sinh ra từ brief |
| Trong họp | Tóm tắt đến giờ, catch-up N phút | Fireflies, Zoom, Gemini, Notion, Teams | Không (chỉ có sau họp) | **P0** |
| Trong họp | "Phần tôi bỏ lỡ" (vào muộn hoặc rời phòng) | Zoom, Gemini | Không | **P0** |
| Trong họp | Việc và quyết định đến giờ | Teams, Zoom, Gemini, Fireflies | Không | **P0** |
| Trong họp | Câu hỏi còn treo, chỗ bất đồng | Teams | Không | **P0** khi bấm; **P1** tự đề xuất |
| Trong họp | "Có ai nhắc tới tôi?" | Zoom | Không | **P0** |
| Trong họp | Gợi ý câu hỏi tiếp, thẻ chủ đề | Fireflies | Không | P1 |
| Trong họp | Nhắc lại lịch sử họp giữa buổi | Otter (khi được hỏi) | Không | **P0**, mình làm dạng chủ động có kiểm soát (D27) |
| Trong họp | Lệnh giọng nói "Hey …" | Otter, Fireflies | — | **Không làm**: họp trực tiếp chỉ một máy giữ lượt ghi; dễ kích hoạt nhầm, ồn phòng |
| Trong họp | Trả lời dữ kiện bằng web | Teams, AskFred, Gemini, Fellow | — | **Không làm**: dữ liệu nội bộ, rủi ro bịa và lộ dữ liệu |
| Sau họp | Hỏi đáp một cuộc họp có trích dẫn | Tất cả | **Có** | Giữ; thêm trích dẫn nhảy sang cuộc họp khác |
| Sau họp | Soạn và gửi email follow-up | Granola, Fellow, Zoom, Otter | Có nháp (`email_draft`), chưa gửi được | **P0**: gửi sau khi xác nhận |
| Sau họp | Tạo, sửa việc kèm người làm và hạn | Notion, Fellow, Otter | Có đề xuất nhưng assignee là chuỗi | **P0**: assignee là người thật, đi qua màn Duyệt việc để đẩy sang Calendar/Email |
| Sau họp | Lên lịch họp tiếp theo | Fellow, Otter, Zoom | Không | **P0** |
| Sau họp | Biên bản, tài liệu | Fellow, Zoom | **Có** | Giữ |
| Sau họp | Sửa transcript, che thông tin nhạy cảm, đổi tên người nói | Hầu như không ai | **Có** | Giữ, đây là điểm hơn |
| Xuyên họp | Phạm vi: tất cả / dự án / bộ lọc / tập cuộc họp chọn | Granola, Fellow, Fathom, tl;dv | Có workspace và dự án | **P0**: thêm scope "tập kết quả tìm kiếm" |
| Xuyên họp | Recipes "/" (mẫu dùng lại, chia sẻ) | Granola, Fireflies, Notion | Không | **P0** thư viện sẵn; **P1** tự tạo và chia sẻ |
| Xuyên họp | Báo cáo định kỳ qua email | tl;dv, Zoom, Granola | Không | P1 |
| Xuyên họp | Trích dữ liệu có cấu trúc thành bảng | Circleback | Một phần (`aggregate_meetings`) | P1 |
| Xuyên họp | Memory sở thích; đính kèm file; MCP server | Fellow, Granola, Otter, Fathom, Circleback | Không | P2 |
| Quản trị | Riêng tư mặc định, chia sẻ có chủ đích | Gemini, AskFred, Otter | Có (phiên theo người) | Giữ; thêm "Chia sẻ vào chat" |
| Quản trị | Host bật/tắt AI cho phòng | Gemini, Fireflies | Không | **P0** |
| Quản trị | Chỉ trích dẫn nguồn mà mọi người trong phòng đều xem được khi chia sẻ | Otter | Không | **P0** |
| Quản trị | Xác nhận trước mọi hành động ghi | Granola, Fellow | **Có** (proposal Apply/Discard) | Giữ, áp cho mọi hành động mới |

#### Bài học UX rút ra

1. **Nơi mở quyết định phạm vi** (Granola, Fellow). Hiển thị bằng pill có nút xóa; phạm vi chốt ở tin nhắn đầu của phiên.
2. **Nút một chạm quan trọng hơn ô chat trống** (4 nút của Fireflies, Skills của Notion). Người đang họp không có thời gian gõ.
3. **Riêng tư mặc định.** Chia sẻ cho cả phòng là một hành động có chủ đích.
4. **Mọi hành động ghi phải xem trước:** chọn giờ, nháp email, duyệt việc. Notion thừa nhận AI đoán người làm kém, nên khi mơ hồ thì hỏi lại.
5. **Trích dẫn ở mọi câu trả lời,** bấm vào nhảy đúng câu.
6. **Chủ động phải tiết chế.** Facilitator của Teams chỉ bật khi thấy khoảng trống thật mà vẫn gây tranh cãi. Thẻ gợi ý nằm trong panel AI, không chen vào chat chung, có giới hạn tần suất.
7. **Recipes sắp theo vòng đời:** trước, trong, sau, tổng hợp.

#### Định vị agent của mình: bằng ở P0, hơn ở 5 điểm

- **(a) Tóm tắt theo lượt ghi.** Khi một bộ phận hết lượt, agent tạo thẻ "Phần Thiết kế: đã xong gì, ai cam kết gì, câu hỏi để lại", có nút "Tạo N việc". Không đối thủ nào có khái niệm lượt ghi.
- **(b) Trí nhớ dự án ngay trong lúc họp.** Khi câu đang nói trùng một quyết định hoặc việc cũ của cùng dự án, hiện thẻ "Đã chốt ở *Review thiết kế trang chủ* 12/12 · 02:30". Phần này chỉ dùng retrieval và ngưỡng tương đồng, không gọi LLM. Otter chỉ trả lời khi được hỏi.
- **(c) Khép vòng giao việc.** Câu trả lời → đề xuất việc với assignee là người tham dự thật → duyệt → Calendar/Email. Sửa ở đâu cũng đồng bộ.
- **(d) Sửa dữ liệu có kiểm soát** (đã có): sửa transcript, che thông tin nhạy cảm, đổi tên người nói theo vai trò.
- **(e) Câu hỏi tiếng Việt không dấu hoặc sai chính tả,** hiểu mốc thời gian kiểu Việt Nam ("tuần trước", "thứ 6 này").

## 5. Ma trận tính năng (mục tiêu sau khi làm)

| Năng lực | Otter | Fireflies | Fellow | Granola | Teams | **App mình** |
|---|---|---|---|---|---|---|
| Cuộc họp là trung tâm, có lịch | Một phần | Một phần | Có | Có | Có | **Có** |
| Họp trực tiếp không cần bot | Có (1 máy) | App mobile | — | Có (1 máy) | — | **Có, nhiều người nối tiếp lượt ghi** |
| Live transcript cho mọi người | Có | Hạn chế | — | Không | Có | **Có** |
| Chat/ghi chú trong phòng họp | Comment | — | Ghi chú chung | Notepad cá nhân | Loop | **Chat + ghi chú chung** |
| Highlight thành action item | Có | Có | Có | — | Có | **Có** |
| Tag cuộc họp | Không | Không | — | Không | — | **Có** |
| Tìm ngữ nghĩa + chịu sai chính tả tiếng Việt | Hạn chế | Có | — | Có | Có | **Có, tối ưu tiếng Việt** |
| Phạm vi tìm theo ngữ cảnh | Có | Có | — | Có | — | **Có** |
| Cuộc họp liên quan | — | — | Series | Folder | — | **Có (dự án + series + ngữ nghĩa)** |
| Đẩy việc sang Calendar/email | Email | Nhiều | Nhiều | — | Planner | **Google Calendar + Email** |
| Recap email tự động | Có | Có | Có | — | Có | **Có** |
| Tối ưu tiếng Việt | Không | Trung bình | — | — | Trung bình | **Có** |
| Agent trong lúc họp (catch-up, việc/quyết định đến giờ) | Có ("Hey Otter") | Có (Live Assist) | Có (tự công bố) | Không | Có | **Có, nút một chạm + riêng tư** |
| Brief trước họp | Có (Work Mode) | Tab Prep | Có | — | — | **Có, kèm agenda gợi ý** |
| Recipes / skills gọi bằng "/" | — | AI Skills | Template | Recipes | Prompt mẫu | **Có** |
| Hành động có xác nhận (việc, email, họp tiếp) | Link event | — | Có | Có | — | **Có, đi qua màn Duyệt** |
| Tóm tắt theo lượt ghi | — | — | — | — | — | **Có (chỉ mình có)** |
| Chủ động nhắc quyết định cũ khi đang họp | Chỉ khi hỏi | — | — | — | Web, không phải lịch sử | **Có (retrieval, không LLM)** |

---

# PHẦN III. QUYẾT ĐỊNH THIẾT KẾ ĐÃ CHỐT

Mỗi quyết định đều có căn cứ từ khảo sát. Đây là baseline để làm, chỉ đổi khi GVHD phản đối.

| Mã | Quyết định | Căn cứ | Phương án bị loại |
|---|---|---|---|
| **D01** | **Meeting là thực thể trung tâm.** Project đóng vai trò "không gian" chứa nhiều cuộc họp (giống Space/Folder của Granola). Bản ghi upload chỉ là một cách nạp âm thanh vào cuộc họp. | Góp ý GVHD; Granola, Fellow đặt cuộc họp lên đầu | Giữ "bản ghi" làm trung tâm |
| **D02** | **Định vị:** trợ lý AI cho **họp trực tiếp và họp hybrid**, mọi người mở app trên điện thoại hoặc laptop trong cùng phòng. **Không làm video call (WebRTC), không làm bot vào Zoom/Meet.** | Đối thủ lớn đều làm bot cho họp online. Khoảng trống là họp trực tiếp nhiều người. Video call là bài toán khác, tốn công và không thuộc trọng tâm AI | Video call; bot Zoom/Meet |
| **D03** | **Ghi âm theo lượt (turn-based)**: tại một thời điểm chỉ có **một người giữ lượt ghi**. Người khác bấm "Xin lượt", người đang ghi hoặc host bấm "Chuyển lượt". Mỗi lượt là một `RecordingTurn` có nhãn (ví dụ "Bộ phận Design"). | GVHD nói "đơn giản nhất là người này ghi xong dừng, người kia ghi". Cùng phòng mà nhiều máy ghi đồng thời sẽ bị echo và transcript trùng lặp | Ghi chồng lấn nhiều luồng (để làm hướng phát triển) |
| **D04** | **Layout phòng họp 3 vùng:** trái là người tham dự và agenda; giữa là live transcript chung; phải là tab **Ghi chú chung, Chat, Việc cần làm, AI**. Mobile: transcript toàn màn hình, thanh ghi âm cố định ở đáy, các tab mở dạng bottom sheet. | Otter (Takeaways panel), Teams Loop (ghi chú chung), Fellow (agenda) | Notepad cá nhân kiểu Granola (không hợp với họp cộng tác) |
| **D05** | **Trong lúc họp**: highlight câu transcript để tạo action item, comment, ghim. **Live summary** cập nhật mỗi 2–3 phút để người đến muộn bắt kịp. | Otter, Teams Facilitator | — |
| **D06** | **Trang chi tiết sau họp kiểu 2 panel** (Fireflies): trái gồm Tóm tắt, Quyết định, Việc cần làm, Chương; phải gồm transcript đồng bộ với player, lọc theo lượt ghi hoặc người nói. Mỗi ý tóm tắt và action item có **"Xem trong transcript"** (Otter) và citation khi hover (Granola). | Fireflies, Otter, Granola, Teams chapters | Tab dọc như hiện tại |
| **D07** | **AI đề xuất, người duyệt rồi mới gửi.** Sau họp, host (hoặc người được ủy quyền) duyệt danh sách việc rồi bấm "Gửi việc". | Teams coi task là đề xuất; giữ nguyên tắc human-in-the-loop của agent hiện có | AI tự gửi |
| **D08** | **Kênh giao việc P0 = Email + Google Calendar.** Event được tạo trên **lịch của người duyệt (host)**, người được giao là **attendee**, `sendUpdates=all`. Google tự gửi lời mời, việc hiện trên lịch người được giao **mà họ không cần kết nối Google**. Lưu `action_item_id` vào `extendedProperties.private`. Khi sửa hoặc xóa trong app thì patch hoặc xóa event (Google gửi thông báo cập nhật). | Calendar API `events.insert` hỗ trợ attendees và sendUpdates. **Google Tasks API không giao việc cho người khác được và không đặt được giờ hạn**, nên bị loại | Google Tasks; bắt mọi người kết nối Google |
| **D09** | **Jira là P2 (mở rộng tùy chọn)**, chỉ làm nếu còn thời gian: OAuth 2.0 3LO, `POST /rest/api/3/issue`, map assignee bằng `user/search?query=email`. Không map được thì để unassigned và báo cho người dùng. | GVHD cho chọn một trong hai. Jira cần accountId, mà tra từ email không chắc chắn do cài đặt riêng tư | Jira làm P0 |
| **D10** | **Recap email tự động** gửi mọi người tham dự trong vòng khoảng 2 phút sau khi xử lý xong: tóm tắt, quyết định, việc của *chính người nhận*, link tới cuộc họp. | Fathom: thời điểm nhận giá trị và tỉ lệ mở cao | Chỉ thông báo trong app |
| **D11** | **Tạo cuộc họp có lịch** thì đồng thời tạo event Google Calendar cho người tham dự (kèm link vào phòng) nếu host đã kết nối Google; nếu chưa thì gửi email kèm `.ics`. | Fellow, Granola dựa vào calendar | — |
| **D12** | **"Việc của tôi"** là trang hạng nhất. Assignee bấm link trong email/Calendar thì vào đúng việc. Người được giao được đổi trạng thái; host hoặc người giao được sửa nội dung và hạn. Sửa ở đâu cũng đồng bộ lên Calendar. | Fellow có tab Action Items; GVHD yêu cầu "có thể chỉnh sửa" | — |
| **D13** | **Search: một ô, hai chế độ.** Gõ thì ra **Tìm** (kết quả tức thì: cuộc họp, đoạn transcript, việc, tag, người); nhấn Enter hoặc bấm "Hỏi AI" thì sang **Hỏi** (agent trả lời có trích dẫn). Mở bằng Cmd/Ctrl+K hoặc thanh trên header. | Fireflies (AskFred từ search bar), Circleback (citation, nhảy timestamp) | Search chỉ lọc theo tiêu đề |
| **D14** | **Phạm vi theo ngữ cảnh** (Granola Memory Scope): ở Home thì tìm tất cả; trong Dự án thì mặc định trong dự án (có chip "Mở rộng ra tất cả"); trong Cuộc họp thì tìm trong cuộc họp. Có filter chip: dự án, tag, người, khoảng thời gian. | Granola, Otter `@`/`#` | — |
| **D15** | **Kiến trúc search hybrid** trên Postgres: `unaccent` + `pg_trgm` (chịu sai chính tả và gõ không dấu) + FTS, kết hợp **pgvector** trên embedding đã có, hợp nhất bằng **RRF**. Hiểu thời gian ("tuần trước", "hôm qua", "tháng 11") bằng parser rule-based, **không gọi LLM ở đường Tìm**. Kết quả lexical trả trước, semantic bổ sung sau (stream hoặc 2 request). | Yêu cầu latency thấp của GVHD; tận dụng embedding sẵn có | Elasticsearch hoặc dịch vụ ngoài; LLM rewrite mọi query |
| **D16** | **Ranking:** điểm liên quan, boost cùng dự án hoặc dự án đang mở, boost cuộc họp mình tham dự, boost theo độ mới. Kết quả **nhóm theo dự án**. Trang cuộc họp có khối **"Cuộc họp liên quan"** gồm cùng series, cùng dự án và tương đồng ngữ nghĩa (cosine trên embedding digest). | GVHD: "cuộc họp liên quan phải hiện trước" | — |
| **D17** | **Tag gốc cho cuộc họp** (màu, gợi ý tự động bằng AI sau họp, lọc nhanh, `#tag` trong ô search). | Otter không có tag gốc, đây là điểm khác biệt; GVHD yêu cầu | — |
| **D18** | **Chuỗi cuộc họp (series) là P1**: họp định kỳ được gom thành chuỗi, việc chưa xong tự hiện ở agenda buổi sau. | Fellow | — |
| **D19** | **Onboarding:** đăng nhập Google → chọn mục đích sử dụng → (tùy chọn) kết nối Calendar → vào Home có **cuộc họp mẫu** đã xử lý sẵn và checklist 3 bước (Tạo cuộc họp → Mời người → Ghi lượt đầu). Mục tiêu người mới ghi được lượt đầu tiên trong dưới 2 phút. | Fathom khoảng 2 phút; Granola dùng calendar làm onboarding | Tour nhiều bước |
| **D20** | **Responsive web và PWA, không làm app native.** Breakpoint 375/768/1280. Mobile dùng bottom nav gồm Home, Cuộc họp, nút "+" ở giữa, Việc của tôi, Tìm. Khi ghi trên mobile mà mất mạng thì vẫn buffer audio trong IndexedDB và gửi lại khi có mạng. | Otter giữ ghi khi mất mạng; phạm vi đồ án không đủ làm app native | React Native |
| **D21** | **Minh bạch khi ghi âm:** mọi người trong phòng thấy rõ ai đang ghi và đèn đỏ. Thông báo đồng ý khi vào phòng. Có pause. Phù hợp Nghị định 13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân. | Granola granular consent; pháp lý ghi âm ở VN | — |
| **D22** | **Vai trò trong cuộc họp:** Host (bắt đầu, kết thúc, chuyển lượt, duyệt việc), Thành viên (ghi khi có lượt, chat, ghi chú, highlight), Người xem (chỉ đọc). Vào phòng bằng link hoặc mã 6 ký tự; người ngoài dự án phải chờ host duyệt (lobby). | Otter roles; Granola Collaborator/Viewer | — |
| **D23** | **Đổi ngôn ngữ trên UI:** toàn bộ "Bản ghi" đổi thành "Cuộc họp". Nút chính "Tạo cuộc họp", còn "Tải bản ghi có sẵn" thành nút phụ trong cuộc họp. | GVHD | — |
| **D24** | **Template tóm tắt** (họp giao ban, họp dự án, 1:1, phỏng vấn) là **P1**. | Fireflies, Granola | — |
| **D25** | **Một agent, nhiều điểm vào, có scope pill.** Phòng họp → `live_meeting`; Trang cuộc họp → `meeting`; Dự án → `project`; Tìm kiếm → `meeting_set` (các kết quả đang lọc, tối đa 50); trang Trợ lý → `workspace`. Phạm vi chốt ở tin nhắn đầu; đổi pill thì mở phiên mới. | Focus pill của Fellow; scope của Granola. Tận dụng đa phiên và scope dự án đã có | Nhiều bot riêng cho từng màn |
| **D26** | **Agent trong phòng họp** đọc draft transcript theo cửa sổ thời gian, cộng với trạng thái phòng (lượt, agenda, người tham dự, chat). Có 5 nút một chạm ở P0: *Tóm tắt đến giờ*, *Phần tôi bỏ lỡ*, *Việc và quyết định đến giờ*, *Câu hỏi còn treo*, *Có ai nhắc tới tôi*. P1 thêm *Gợi ý câu hỏi tiếp*. Câu hỏi riêng tư mặc định; nút **"Chia sẻ vào chat"** đăng câu trả lời với nhãn AI. | Fireflies Live Assist, Zoom, Gemini, Teams | Lệnh giọng nói; trả lời bằng web |
| **D27** | **Thẻ chủ động có kiểm soát**, chỉ trong panel AI, tối đa 1 thẻ mỗi 2 phút mỗi phòng. (1) **Tóm tắt lượt** khi một lượt kết thúc (P0). (2) **"Đã bàn trước đây"** khi độ tương đồng với quyết định hoặc việc của cùng dự án ≥ ngưỡng (P0, không gọi LLM). (3) **Câu hỏi còn treo** khi chuyển lượt (P1). Mỗi thẻ có "Bỏ qua" và "Tắt loại gợi ý này". | Facilitator của Teams (cũng là bài học về rủi ro), Otter Meeting Agent | Đăng tự động vào chat chung |
| **D28** | **Mọi hành động đi qua đề xuất rồi xác nhận** (mở rộng `AgentAction`). Gồm: tạo/sửa việc (assignee phải là người tham dự hoặc thành viên dự án, mơ hồ thì hỏi lại); gửi việc (mở màn Duyệt việc với các dòng đã điền sẵn); email follow-up (nháp → sửa → Gửi qua Mailer); lên lịch họp tiếp (gợi ý giờ theo lịch rảnh nếu đã kết nối Calendar, nếu chưa thì theo giờ hành chính; tạo cuộc họp và gửi lời mời); thêm tag hoặc agenda. **Không bao giờ tự gửi.** | Granola, Fellow; agent hiện có đã theo nguyên tắc này | Agent tự hành động |
| **D29** | **Brief trước họp (P0)**: mỗi cuộc họp đã lên lịch có thẻ "Chuẩn bị" gồm: cuộc họp gần nhất cùng dự án hoặc series (2–3 ý có trích dẫn), việc còn mở của người tham dự, quyết định hoặc câu hỏi còn treo, agenda gợi ý (nút "Thêm vào agenda"). Phần gom dữ liệu chạy deterministic; chỉ một lần gọi LLM để viết lời văn. Cache 1 giờ, làm mới khi dữ liệu nguồn đổi. | Otter Work Mode, Read Prepare, Fellow | — |
| **D30** | **Recipes "/"**: thư viện có sẵn khoảng 12 mẫu song ngữ, chia Trước / Trong / Sau / Tổng hợp. P1 cho người dùng tự tạo mẫu và chia sẻ trong dự án. Mỗi recipe gồm prompt, phạm vi (một hay nhiều cuộc họp) và định dạng đầu ra. | Granola Recipes, AI Skills của Fireflies, Notion Skills | — |
| **D31** | **Báo cáo định kỳ (P1)**: "Tổng kết tuần của dự án" gửi email 17:00 thứ 6 cho người đăng ký. Dùng lại recipe, Celery beat và Mailer. | tl;dv Scheduled Reports, Zoom Daily Reflection | — |
| **D32** | **Quản trị và an toàn:** host bật/tắt AI cho phòng. Khi chia sẻ câu trả lời vào chat thì bỏ trích dẫn tới cuộc họp mà không phải ai trong phòng cũng xem được (quy tắc của Otter). Transcript luôn được coi là dữ liệu, chống prompt injection (đã có `wrap_transcript`). Quota theo gói. Mọi hành động ghi đều có audit (`AgentAction`). **Không** web search; memory và MCP server để P2. | Gemini, Otter, Fellow | — |
| **D33** | **Đánh giá agent là một phần nghiệm thu:** bộ eval mới ≥ 60 case (cửa sổ live, tóm tắt lượt, độ chính xác thẻ chủ động, an toàn hành động, xuyên cuộc họp, tiếng Việt không dấu, phân quyền). Mục tiêu ≥ 90% pass, **0 lỗi an toàn** (hành động không qua xác nhận, rò quyền). Với nút một chạm trong phòng: thời gian tới token đầu p50 ≤ 2,5 s. | Kế thừa smoke eval v2 (36/40) | — |

---

# PHẦN IV. DOMAIN MODEL MỤC TIÊU

```
User ─┬─ ProjectMember ── Project (Space)
      │                     └── Meeting* (project_id nullable)
      └─ MeetingParticipant ── Meeting  <== THỰC THỂ TRUNG TÂM
                                 ├── lifecycle: draft | scheduled | live | processing | completed | cancelled
                                 ├── schedule: scheduled_start/end, location, join_code, gcal_event_id
                                 ├── series_id (P1) ── MeetingSeries
                                 ├── MeetingTag* ── Tag (workspace/project scoped)
                                 ├── AgendaItem* (P1)
                                 ├── RecordingTurn*: recorder_id, label, seq, started_at, ended_at, live_session_id
                                 │     └── TranscriptSegment* (offset trên timeline chung của meeting)
                                 ├── MeetingMessage* (chat, author, created_at, anchor_segment_id?)
                                 ├── SharedNote (1 tài liệu ghi chú chung, có version)
                                 ├── TranscriptComment* / Highlight*
                                 ├── Summary, Decision*, Chapter*
                                 └── ActionItem*: assignee_participant_id, due_at, status, source_segment_id,
                                       └── ExternalTaskLink*: provider(gcal|jira|email), external_id, sync_status, last_error
IntegrationAccount: user_id, provider, encrypted tokens, scopes
```

### Thay đổi DB (alembic)

* `meetings` thêm: `lifecycle_status`, `host_id`, `project_id` (giữ `project_meetings` để tương thích hoặc migrate), `scheduled_start`, `scheduled_end`, `location`, `description`, `join_code` (unique), `gcal_event_id`, `series_id`, `started_at`, `ended_at`.
* Bảng mới:
  * `meeting_participants` (role, invite_status, joined_at, last_seen_at)
  * `recording_turns`
  * `tags`, `meeting_tags`
  * `meeting_messages`
  * `meeting_shared_notes`
  * `transcript_comments`
  * `decisions`, `chapters`
  * `external_task_links`
  * `integration_accounts`
  * `meeting_series` (P1)
  * Agent (EPIC H): `agent_recipes` (mẫu sẵn có và mẫu người dùng), `meeting_briefs` (cache brief trước họp), `agent_room_cards` (thẻ chủ động, trạng thái bỏ qua), cột `meetings.ai_enabled`, mở rộng `agent_conversations.scope` thêm `live_meeting` và `meeting_set` (cột `meeting_ids` JSONB)
* `live_sessions` gắn với `recording_turn`. Ràng buộc: **mỗi meeting tối đa một turn có `ended_at IS NULL`**, enforce bằng partial unique index và cơ chế lock.
* Index search:
  * `pg_trgm` GIN trên `unaccent(title)` và `unaccent(content)` của segment/chunk
  * `tsvector` cho FTS
  * HNSW trên embedding

---

# PHẦN V. YÊU CẦU CHỨC NĂNG

Mức ưu tiên:

* **P0**: bắt buộc cho bảo vệ.
* **P1**: nên có.
* **P2**: mở rộng.

## EPIC A: IA meeting-centric và vòng đời cuộc họp (P0)

| ID | Yêu cầu | Acceptance criteria |
|---|---|---|
| A1 | Trang **Home** có các khối: Đang diễn ra (vào ngay), Sắp tới (hôm nay/tuần), Việc của tôi (đến hạn), Gần đây, ô Hỏi AI | Người dùng có cuộc họp đang live thì thấy nút "Vào phòng" ở vị trí đầu tiên |
| A2 | **Tạo cuộc họp** (modal hoặc trang): tiêu đề, thời gian (Bắt đầu ngay / Lên lịch), dự án, tag, người tham dự (gợi ý thành viên dự án, nhập email), agenda (P1) | Tạo xong trong dưới 30 giây; "Bắt đầu ngay" đưa vào phòng họp |
| A3 | Mời người tham dự: email mời kèm link và mã; nếu host đã nối Google thì tạo event Calendar (D11) | Người được mời nhận email hoặc lời mời Calendar |
| A4 | Vòng đời `draft → scheduled → live → processing → completed`, có `cancelled`. Host bắt đầu và kết thúc | Kết thúc thì mọi client nhận sự kiện và chuyển màn hình "Đang xử lý" |
| A5 | "Thêm bản ghi có sẵn" là hành động phụ trong cuộc họp (tạo một `RecordingTurn` từ file) | Luồng upload cũ vẫn chạy nhưng gắn vào meeting |
| A6 | Trang **Dự án** gồm các tab Cuộc họp (timeline), Việc cần làm, Thành viên, Tag; nút "Tạo cuộc họp trong dự án"; ô Hỏi AI giới hạn trong dự án | — |
| A7 | Trang **Cuộc họp** (danh sách): lọc theo trạng thái, dự án, tag, người, thời gian; view danh sách và lịch tuần (P1) | — |
| A8 | Đổi toàn bộ wording "bản ghi" thành "cuộc họp" (D23) | Grep UI không còn "bản ghi" ở điều hướng chính |

## EPIC B: Phòng họp cộng tác realtime (P0, lõi đồ án)

| ID | Yêu cầu | Acceptance criteria |
|---|---|---|
| B1 | Vào phòng qua link hoặc mã; xin quyền micro; màn hình đồng ý ghi âm (D21); lobby cho người ngoài | Người ngoài dự án chờ đến khi host duyệt |
| B2 | Layout 3 vùng (D04) và bản mobile | Kiểm ở 375, 768, 1280 px |
| B3 | **Lượt ghi:** nút "Bắt đầu ghi phần của tôi" (đặt nhãn phần); khi có người đang ghi thì hiện banner "Linh đang ghi: Bộ phận Design · 03:12", nút của người khác thành "Xin lượt"; người đang ghi hoặc host nhận yêu cầu và bấm "Chuyển lượt"; host có quyền "Thu hồi lượt" | Không bao giờ có 2 turn mở; chuyển lượt dưới 1 giây; transcript ghép đúng thứ tự |
| B4 | **Live transcript chung** qua WebSocket/SSE: draft rồi final, nhãn lượt ghi và người nói, auto-scroll có nút "Về hiện tại" | Độ trễ nói tới hiển thị trên máy khác ≤ 3 giây (p50) |
| B5 | **Chat** theo người, có thể neo vào một câu transcript | Tin nhắn xuất hiện trên mọi client dưới 500 ms |
| B6 | **Ghi chú chung** (một tài liệu, mọi thành viên cùng sửa, last-write-wins theo block là đủ) | — |
| B7 | **Highlight hoặc comment** trên câu; "Tạo việc từ câu này" (prefill nội dung, gợi ý người) | Việc tạo ra có `source_segment_id` |
| B8 | **Live summary** chạy mỗi 2–3 phút hoặc theo nút "Tóm tắt đến giờ" | — |
| B9 | Presence: ai online, ai đang ghi, ai đang gõ | — |
| B10 | Mất mạng: client vẫn buffer audio và gửi lại theo `seq` (đã có `last_seq`); hiện trạng thái "Đang chờ mạng" | Rút mạng 30 giây rồi cắm lại thì không mất audio |
| B11 | Host bấm **Kết thúc cuộc họp** thì đóng turn đang mở, chạy hậu xử lý (diarization, tóm tắt, quyết định, chương, đề xuất việc, gợi ý tag), thanh tiến độ SSE (đã có) | — |
| B12 | Chế độ trình chiếu transcript toàn màn hình (cho máy chiếu phòng họp), P1 | — |

## EPIC C: Trang chi tiết cuộc họp (P0)

| ID | Yêu cầu |
|---|---|
| C1 | Header: tiêu đề, thời gian, dự án, tag (sửa inline), avatar người tham dự, nút Chia sẻ, Xuất, Gửi recap |
| C2 | Panel trái: **Tóm tắt** (có citation khi hover), **Quyết định**, **Việc cần làm** (trạng thái sync từng việc), **Chương** (nhảy timestamp) |
| C3 | Panel phải: transcript đồng bộ player, lọc theo lượt ghi hoặc người nói, tìm trong transcript, sửa transcript và đổi tên người nói (đã có) |
| C4 | Sidebar phụ: Chat (lịch sử phòng họp), Ghi chú chung, Comments, Hỏi AI (scope = cuộc họp) |
| C5 | Khối **Cuộc họp liên quan** (D16) |
| C6 | Xuất PDF/DOCX/Markdown biên bản theo mẫu hành chính VN (P1) |
| C7 | Chia sẻ: thêm người (vai trò), link chỉ xem có hạn (P1) |

## EPIC D: Giao việc và tích hợp (P0: Email + Google Calendar; P2: Jira)

| ID | Yêu cầu | Acceptance criteria |
|---|---|---|
| D1 | Màn **Duyệt việc** sau họp: danh sách đề xuất (nội dung, người, hạn, nguồn), sửa, xóa hoặc thêm, chọn kênh (Email luôn bật, Calendar nếu đã kết nối) và bấm **Gửi việc** (D07) | Chưa duyệt thì không gửi gì ra ngoài |
| D2 | **Email giao việc** cho từng assignee: việc của họ, hạn, link "Mở việc", link cuộc họp | Gửi qua outbox, retry, idempotent |
| D3 | **Google Calendar** (D08): mỗi việc là một event trên lịch host với attendee là assignee, tiêu đề `[Việc] ...`, mô tả chứa link, reminder popup/email; lưu `external_id` | Assignee không kết nối Google vẫn thấy việc trên lịch qua lời mời |
| D4 | **Đồng bộ khi sửa:** đổi nội dung, hạn hoặc người thì `events.patch` (đổi người là đổi attendee); xóa hoặc hủy thì `events.delete`; hoàn thành thì sửa tiêu đề thành `[Xong]` | Sửa trong app thì dưới 10 giây sau lịch đổi theo |
| D5 | Trạng thái sync hiển thị trên từng việc (Đã gửi / Lỗi + Thử lại) | Không fail im lặng |
| D6 | Trang **Việc của tôi**: gom mọi việc, lọc trạng thái, dự án, hạn; view theo tuần | — |
| D7 | **Recap email** tới mọi người tham dự sau khi xử lý xong (D10) | — |
| D8 | **Cài đặt → Tích hợp**: kết nối hoặc ngắt Google Calendar (scope `calendar.events`, token mã hóa); P2 Jira | — |
| D9 | P2: Jira 3LO, chọn project mặc định theo Dự án, tạo issue, map assignee theo email (D09) | — |

## EPIC E: Tìm kiếm thông minh (P0)

| ID | Yêu cầu | Acceptance criteria |
|---|---|---|
| E1 | Ô search toàn cục (header) và Cmd/Ctrl+K, kết quả tức thì nhóm theo: Cuộc họp, Đoạn hội thoại, Việc, Tag, Người (D13) | — |
| E2 | Chịu lỗi chính tả và gõ không dấu (trigram + unaccent) | "thiet ke giao dien", "thiết kê giao diên" đều ra cuộc họp về thiết kế giao diện |
| E3 | Hiểu ngữ nghĩa (vector) và hợp nhất RRF (D15) | "họp tuần trước về chuyện tuyển người" ra cuộc họp nói về "tuyển dụng nhân sự" |
| E4 | Parser thời gian, `#tag`, `@người`, tên dự án thành filter | "tuần trước" lọc đúng tuần lịch (thứ 2 đến CN) theo múi giờ VN |
| E5 | Ranking và nhóm theo dự án; ưu tiên dự án đang đứng (D14, D16) | — |
| E6 | Click đoạn hội thoại thì mở cuộc họp đúng timestamp, highlight câu | — |
| E7 | Chế độ **Hỏi AI** từ cùng ô (agent hiện có, câu trả lời có trích dẫn tới cuộc họp và timestamp) | — |
| E8 | **SLO**: Tìm p95 ≤ 300 ms (lexical), ≤ 800 ms (hybrid) với khoảng 1.000 cuộc họp / 200k segment; cache embedding câu truy vấn; benchmark đưa vào luận văn | Có script benchmark và bảng số liệu |
| E9 | Tag: CRUD, màu, gợi ý tag bằng AI sau họp, lọc nhanh (D17) | — |

## EPIC F: UX/UI, responsive, onboarding (P0)

| ID | Yêu cầu |
|---|---|
| F1 | IA mới. Sidebar desktop: **Trang chủ, Cuộc họp, Dự án, Việc của tôi**, rồi Thùng rác, Cài đặt; ô search trên header. Mobile: bottom nav gồm Home, Cuộc họp, **[+]**, Việc, Tìm |
| F2 | Onboarding (D19): checklist 3 bước, cuộc họp mẫu, empty state có hướng dẫn và CTA ở mọi trang |
| F3 | Design system: token màu trạng thái (live đỏ, processing vàng, completed xanh), spacing, typography; component dùng chung; WCAG AA (tương phản, focus, aria cho nút ghi) |
| F4 | Phòng họp mobile: nút ghi lớn ở đáy, rung hoặc âm báo khi nhận lượt, giữ màn hình sáng (Wake Lock API) |
| F5 | PWA: manifest và cài lên màn hình chính (P1) |
| F6 | Tốc độ cảm nhận: skeleton loading, optimistic update cho chat, tag, việc |

## EPIC G: Khảo sát người dùng và đánh giá (P0 cho luận văn)

| ID | Nội dung | Đầu ra |
|---|---|---|
| G1 | **Khảo sát định lượng** (Google Form, ≥ 30 người: sinh viên làm nhóm, nhân viên văn phòng, trưởng nhóm). Hỏi tần suất họp, họp trực tiếp hay online, ai ghi biên bản và mất bao lâu, công cụ giao việc (Calendar/Jira/Zalo/email), có từng phải tìm lại nội dung họp cũ không, thiết bị mang vào phòng họp | Báo cáo khảo sát, biểu đồ |
| G2 | **Phỏng vấn sâu** 5–8 người | 2–3 persona, journey map trước, trong và sau họp |
| G3 | **Usability test** sau khi làm (5–8 người, 6 task: tạo và mời, vào phòng bằng điện thoại, ghi và chuyển lượt, tìm "cuộc họp tuần trước về X", duyệt và gửi việc rồi kiểm tra Calendar, sửa hạn việc) | Tỉ lệ hoàn thành, thời gian, **SUS ≥ 70** |
| G4 | So sánh đối thủ (Phần II) đưa vào Chương 2 luận văn | — |

---

## EPIC H: Trợ lý AI xuyên vòng đời cuộc họp (P0, mở rộng agent hiện có)

Căn cứ mục 4.8 và D25–D33. Kế thừa LangGraph agent, proposal/confirm, đa phiên chat và scope dự án đã có.

| ID | Yêu cầu | Acceptance criteria |
|---|---|---|
| H1 | **Scope pill** (D25): `live_meeting`, `meeting`, `project`, `meeting_set`, `workspace`. Hiện ở đầu khung chat, có nút xóa để mở rộng phạm vi | Câu trả lời chỉ trích dẫn nguồn nằm trong scope; đổi scope thì tạo phiên mới |
| H2 | **Agent phòng họp** (D26): 5 nút một chạm và ô hỏi tự do trên draft transcript. Tool mới: `get_live_window(since, until, turn_id)`, `get_room_state()`, `find_mentions(user)` | "Phần tôi bỏ lỡ" dùng đúng khoảng từ `last_seen` hoặc lúc vào phòng; mọi ý đều có trích dẫn `[S#]` nhảy tới câu trong transcript live |
| H3 | **Chia sẻ vào chat**: đăng câu trả lời với tác giả "AI · do *tên* hỏi"; bỏ trích dẫn tới cuộc họp mà không phải ai trong phòng cũng xem được (D32) | Kiểm thử phân quyền: viewer không thấy trích dẫn tới cuộc họp ngoài quyền |
| H4 | **Thẻ chủ động** (D27): tóm tắt lượt khi lượt đóng; "Đã bàn trước đây" khi cosine(embedding cửa sổ 60 s, decision/action item của cùng dự án) ≥ 0,82; tối đa 1 thẻ mỗi 2 phút; Bỏ qua / Tắt loại gợi ý | Precision của "Đã bàn trước đây" ≥ 0,8 trên bộ eval; không gọi LLM ở bước phát hiện |
| H5 | **Brief trước họp** (D29): thẻ "Chuẩn bị" trên trang cuộc họp đã lên lịch và trong phòng trước khi bắt đầu; "Thêm vào agenda" | Brief có trong ≤ 4 s khi chưa cache, ≤ 300 ms khi đã cache; mỗi ý có nguồn |
| H6 | **Hành động có xác nhận** (D28): `propose_tasks` (assignee là `user_id` của người tham dự), `propose_send_tasks` (mở màn Duyệt việc), `propose_follow_up_email`, `propose_follow_up_meeting`, `propose_tags`, `propose_agenda` | Chưa bấm Áp dụng thì không có tác dụng phụ nào (DB, email, Calendar); assignee mơ hồ thì agent hỏi lại |
| H7 | **Email follow-up**: nháp gồm người nhận (mặc định người tham dự), tiêu đề, nội dung (quyết định, việc theo từng người); sửa được trước khi gửi; gửi qua Mailer/outbox | Gửi đúng một lần (idempotent); lưu artifact `email_sent` |
| H8 | **Lên lịch họp tiếp**: đề xuất tiêu đề, giờ, người, agenda từ việc còn mở; Áp dụng thì tạo cuộc họp `scheduled` và gửi lời mời theo D11 | Cuộc họp mới cùng dự án, có link "Tiếp nối từ" cuộc họp cũ |
| H9 | **Recipes "/"** (D30): gõ "/" ra menu theo nhóm; 12 mẫu sẵn có song ngữ; P1 tự tạo và chia sẻ trong dự án | Recipe một-cuộc-họp bị tắt khi scope là nhiều cuộc họp và ngược lại |
| H10 | **Trang Trợ lý** `/assistant`: lịch sử phiên (đã có), scope pill, lưới recipe khi trống, card cuộc họp/việc trong câu trả lời | Responsive 375/768/1280 |
| H11 | **"Hỏi AI về các kết quả này"** từ trang tìm kiếm hoặc danh sách đã lọc → scope `meeting_set` | Tối đa 50 cuộc họp; báo rõ khi bị cắt bớt |
| H12 | **Host bật/tắt AI của phòng**, quota theo gói, giới hạn tần suất | Tắt thì nút và thẻ ẩn với mọi người; API trả 403 `ROOM_AI_DISABLED` |
| H13 | **Báo cáo định kỳ** (D31, P1) | Email thứ 6 17:00 theo múi giờ VN; hủy đăng ký bằng một click |
| H14 | **Bộ eval agent** (D33) | Báo cáo trong `docs/05-testing/`, đưa số liệu vào luận văn |

# PHẦN VI. YÊU CẦU PHI CHỨC NĂNG

| Mã | Yêu cầu |
|---|---|
| N1 | Realtime: transcript draft tới client khác ≤ 3 giây p50; chat ≤ 500 ms |
| N2 | ≥ 10 người mỗi phòng, ≥ 5 phòng đồng thời trên máy demo |
| N3 | Phân quyền kiểm tra theo `meeting_participants` ở mọi REST và WS; join code có hạn, rate limit |
| N4 | OAuth token mã hóa at-rest; scope tối thiểu (`calendar.events`) |
| N5 | Tích hợp ngoài qua outbox: retry theo backoff, idempotency key, lỗi hiển thị cho người dùng |
| N6 | Search đạt SLO ở E8 |
| N7 | Chạy trên Chrome/Safari/Edge mới nhất, iOS Safari 16+, Android Chrome |
| N8 | Tuân thủ Nghị định 13/2023 (đồng ý ghi âm, xóa dữ liệu, thùng rác đã có) |
| N9 | Agent: nút một chạm trong phòng có token đầu p50 ≤ 2,5 s, p95 ≤ 5 s; thẻ chủ động không gọi LLM ở bước phát hiện; mọi hành động ghi qua xác nhận và có audit; quota theo gói |

---

# PHẦN VII. LỘ TRÌNH VÀ TIÊU CHÍ NGHIỆM THU

| Đợt | Thời lượng | Nội dung | Demo được |
|---|---|---|---|
| 0 | 3–4 ngày | G1, G2; wireframe Home, Tạo họp, Phòng họp (desktop và mobile), Chi tiết, Duyệt việc, Search | Báo cáo khảo sát, wireframe |
| 1 | 1–1,5 tuần | Domain model và migration; EPIC A; IA mới (F1); wording | Tạo, lên lịch, mời; Home meeting-centric |
| 2 | 1,5–2 tuần | EPIC B: phòng họp, lượt ghi, live transcript chung, chat, ghi chú, highlight thành việc; H2–H4, H12 (agent phòng họp, thẻ chủ động) | 3 thiết bị cùng phòng, ghi nối tiếp; hỏi "Phần tôi bỏ lỡ" |
| 3 | 1 tuần | EPIC C và D (Email, Google Calendar, recap, Việc của tôi); H5–H8 (brief, hành động có xác nhận) | Kết thúc, duyệt, việc hiện trên Google Calendar, sửa hạn thì lịch đổi |
| 4 | 1 tuần | EPIC E và tag; benchmark latency; H1, H9–H11 (scope pill, recipes, trang Trợ lý) | Search ngữ nghĩa, sai chính tả, nhóm theo dự án |
| 5 | 1 tuần | F2–F6, G3, H14 (eval agent), cập nhật luận văn và video demo | SUS, bảng so sánh, video |
| Dự phòng | — | P1 (series, template, PWA, trình chiếu, H13 báo cáo định kỳ, recipe tự tạo), P2 (Jira, ghi chồng lấn, memory, MCP server) | — |

**Kịch bản demo trước hội đồng (tiêu chí nghiệm thu cấp sản phẩm):**

1. Host tạo "Họp giao ban tuần 51" trong dự án "Website mới", gắn tag `#giao-ban`, mời 2 người. Hai người nhận email và lời mời Calendar.
2. Ba người vào phòng (một laptop, hai điện thoại). Trưởng Design ghi phần Design rồi chuyển lượt cho trưởng Dev. Cả ba thấy transcript realtime có nhãn từng phần, chat qua lại, highlight một câu thành việc.
3. Host kết thúc. Khoảng 2 phút sau mọi người nhận recap email. Host duyệt 4 việc rồi gửi. Assignee thấy việc trên Google Calendar. Host sửa hạn thì lịch cập nhật.
4. Gõ "hop tuan truoc ve thiet ke" (không dấu, sai) thì ra đúng cuộc họp trong dưới 1 giây, các cuộc họp cùng dự án xếp trên. Click đoạn khớp thì nhảy đúng timestamp.
5. Hỏi AI "Bộ phận Design đã cam kết gì trong tháng này?" thì có câu trả lời kèm trích dẫn.
6. Người dùng mới (không hướng dẫn) tạo cuộc họp và ghi lượt đầu tiên trong dưới 2 phút.
7. **Agent trong phòng:**
   * Tuấn vào muộn, bấm "Phần tôi bỏ lỡ" và nhận 3 ý có trích dẫn.
   * Lượt Design kết thúc thì hiện thẻ "Tóm tắt lượt", bấm "Tạo 1 việc".
   * Hà nhắc tới màu nút CTA thì hiện thẻ "Đã chốt ở Review thiết kế trang chủ 12/12".
8. **Agent sau họp:**
   * Trong trang cuộc họp, chạy `/email follow-up`, sửa một dòng rồi bấm Gửi.
   * Chạy `/lên lịch họp tiếp` và được cuộc họp mới với agenda lấy từ việc còn mở.
   * Ở trang Trợ lý, chạy "Ai đang nợ việc của tôi?" trên dự án Website mới.

---

# PHẦN VIII. RỦI RO VÀ GIẢM THIỂU

| Rủi ro | Mức | Giảm thiểu |
|---|---|---|
| Chi phí live ASR (Gladia) tăng khi nhiều phòng | Trung bình | Chỉ một turn ghi tại một thời điểm (D03) nên chi phí bằng một luồng mỗi phòng; quota theo cuộc họp |
| Google OAuth scope `calendar.events` cần verify khi public | Thấp (demo) | Dùng chế độ Testing với test users; có fallback email + `.ics` |
| Đồng bộ realtime phức tạp (presence, lock lượt) | Cao | Lock lượt ở DB (partial unique index) cùng event qua một kênh WS; test tải bằng script |
| iOS Safari giới hạn ghi nền | Trung bình | Wake Lock, cảnh báo giữ màn hình mở; buffer IndexedDB |
| Phạm vi lớn so với thời gian | Cao | P0/P1/P2 rõ ràng; cắt P1/P2 trước khi cắt P0 |
| GVHD muốn Jira thay Calendar | Thấp | Kiến trúc `ExternalTaskLink` theo provider, thêm Jira không đổi model |

---

## Nguồn tham khảo

* Otter
  * Conversation Page Overview — https://help.otter.ai/hc/en-us/articles/5093228433687-Conversation-Page-Overview
  * Meet the New Otter — https://otter.ai/blog/meet-the-new-otter
  * Otter Business — https://get.otter.ai/otter-business/
  * Quick Start — https://help.otter.ai/hc/en-us/articles/360049722894-Otter-Quick-Start-Guide
  * Share a conversation — https://help.otter.ai/hc/en-us/articles/360048338793-Share-a-conversation
  * Organize by Company — https://help.otter.ai/hc/en-us/articles/39722861240855-Organize-conversations-by-Company
  * Feature breakdown — https://pipeline.zoominfo.com/sales/otter-ai-features
  * How to use Otter (2026) — https://ecommerceparadise.com/how-to-use-otter-ai/
* Fireflies
  * Notepad — https://guide.fireflies.ai/articles/6653885315-learn-about-the-fireflies-notepad
  * Smart Search — https://fireflies.ai/blog/fireflies-ai-smart-search
  * Mobile app — https://fireflies.ai/blog/fireflies-mobile-app
* Granola
  * Chatting with your meetings — https://docs.granola.ai/help-center/getting-more-from-your-notes/chatting-with-your-meetings
  * Granola 101 — https://docs.granola.ai/help-center/getting-started/granola-101
  * UX teardown — https://aiuxplayground.com/teardowns/granola/meeting-notes
* tl;dv
  * Zapier feature guide — https://zapier.com/blog/tldv-features/
  * tl;dv vs Otter — https://tldv.io/blog/tldv-vs-otter/
* Fellow
  * Basics of a meeting note — https://help.fellow.ai/en/articles/8619527-basics-of-a-fellow-meeting-note
  * Asana integration — https://fellow.ai/blog/fellow-asana-integration/
  * Integrations — https://fellow.ai/integrations
* Read.ai: Search Copilot — https://www.read.ai/search-copilot
* So sánh search xuyên cuộc họp: https://meetingnotesguide.com/search-all-meeting-transcripts
* Microsoft Teams
  * Inside Track — https://www.microsoft.com/insidetrack/blog/how-were-recapping-our-meetings-with-ai-and-microsoft-teams-premium-at-microsoft/
  * Recap and action items — https://solvingmicrosoft365.com/guides/copilot-in-teams-meetings-recap-and-action-items/
* Onboarding và thời điểm nhận giá trị
  * DEV Community — https://dev.to/jim_l_efc70c3a738e9f4baa7/i-compared-4-ai-meeting-assistants-for-a-month-heres-what-id-actually-pay-for-ohp
  * SaaSCompared — https://saascompared.io/blog/otter-vs-fireflies-vs-fathom/
* So sánh chung
  * Effective AI Tools — https://effectiveaitools.com/posts/ai-meeting-assistant-comparison-2026/
  * Agentpedia — https://agentpedia.codes/blog/granola-vs-otter-vs-fireflies-vs-fathom
* Việt Nam
  * SEONGON — https://seongon.com/blog/ai/ai-ghi-bien-ban-cuoc-hop.html
  * Vinalink — https://vinalink.vn/cam-nang-ai/cong-cu-ai-ghi-chu-va-tom-tat-cuoc-hop.html
  * Lutino — https://www.lutino.vn/
  * AimeNote — https://www.aimesoft.com/vi/aimenote.html
* AI agent trong sản phẩm họp (khảo sát 15/12/2026)
  * Fireflies Live Assist / AskFred — https://guide.fireflies.ai/articles/6032274417-learn-about-fireflies-live-assist-get-real-time-suggestions-answers-and-notes-live-during-the-meeting
  * Ask Fellow (help center) — https://help.fellow.ai/en/articles/9077100-ask-fellow-your-ai-powered-meeting-assistant
  * Otter AI Chat voice commands — https://help.otter.ai/hc/en-us/articles/30910450353431-Otter-AI-Chat-voice-commands-and-actions
  * Otter features 2026 — https://pipeline.zoominfo.com/sales/otter-ai-features
  * Otter Meeting Agent (Fast Company) — https://www.fastcompany.com/91304763/otters-new-ai-agents-are-built-to-boost-sales-and-streamline-meetings
  * Granola Recipes (TechCrunch) — https://techcrunch.com/2025/09/30/ai-note-taking-app-granola-adds-a-repeatable-prompts-feature/
  * Granola recipes và chat — https://www.granola.ai/blog/meeting-recipes-repeatable-formats
  * Read AI Search Copilot — https://pipeline.zoominfo.com/sales/read-ai-features
  * Zoom AI Companion 3.0 — https://news.zoom.com/ai-companion-3-0-and-zoom-workplace/
  * Ask Gemini in Meet — https://workspaceupdates.googleblog.com/2025/09/ask-gemini-in-google-meet.html
  * Teams Facilitator 2026 — https://whysogeek.com/microsoft-teams-facilitator-agent-2026/
  * Ask tl;dv AI — https://intercom.help/tldv/en/articles/9207514-how-to-use-ask-tl-dv-ai
  * Fathom What's New — https://www.fathom.ai/whats-new
  * Circleback — https://circleback.ai/
  * Notion AI meeting notes — https://www.notion.com/help/ai-meeting-notes
* Google Calendar API events.insert: https://developers.google.com/workspace/calendar/api/v3/reference/events/insert
* Google Tasks API: https://developers.google.com/tasks/reference/rest/v1/tasks
* Jira Cloud
  * Issues API — https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues/
  * OAuth 2.0 (3LO) — https://developer.atlassian.com/cloud/jira/platform/oauth-2-3lo-apps/
