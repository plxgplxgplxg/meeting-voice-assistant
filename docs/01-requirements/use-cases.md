# ĐẶC TẢ USE CASE HIỆN HÀNH

| Thuộc tính | Giá trị |
|---|---|
| Phiên bản | 5.0 — 03/12/2026. Nội dung mô tả hành vi đích của SRS v5.0; phần chưa có code được đánh dấu "(Planned)" và trạng thái từng yêu cầu nằm ở [srs.md](srs.md) |
| Khuôn mẫu | Cockburn "fully dressed" (Writing Effective Use Cases): tiêu đề là cụm động từ mục tiêu, tác nhân chính, phạm vi và mức, bên liên quan, tiền điều kiện, đảm bảo tối thiểu, đảm bảo thành công, kích hoạt, luồng chính 3–9 bước, luồng mở rộng đánh số theo bước nhánh (ví dụ `4a`) và kết thúc bằng quay lại luồng chính, thành công riêng hoặc thất bại, biến thể công nghệ và dữ liệu |
| Truy vết | Mỗi use case liệt kê `FR`, `FR-UI` (giao diện, [srs.md](srs.md) mục 4.14) và `BR` (quy tắc, mục 4.15); test case suy ra theo quy tắc ở [srs.md](srs.md) mục 1.3 |
| Quy ước | Chữ trong ngoặc kép là nhãn UI thật. "Quyền" là `view`/`edit`/`manage` của `MeetingAccessPolicy` (mục 4). Phạm vi: **Hệ thống** là toàn bộ Meeting Voice Assistant (web, backend, worker, ai-service) |

**Thay đổi 5.0:** thêm UC-15 (ghi âm trực tiếp có transcript nháp, thay UC-S01) và UC-16 (theo dõi xử lý, xem transcript dần); UC-03 thêm bản nháp và xử lý khi rời trang; UC-04 thêm che nội dung; UC-05 thêm tác động của việc che; UC-06 mở rộng thành bốn nhóm ý định, thêm ngữ cảnh giao diện, sửa chính tả theo phạm vi, che theo lời nói, đổi tên người nói theo vai trò, xuất biên bản bằng lời, câu nhập không chuẩn; UC-07 và UC-08 thêm quy tắc nội dung đã che; ma trận quyền thêm dòng che nội dung và xem bản gốc.

**Thay đổi 4.0:** viết lại toàn bộ theo mẫu đầy đủ; thêm đảm bảo tối thiểu/thành công, kích hoạt, luồng mở rộng đánh số; tách UC-01 thành 01a–01c; bổ sung UC-14 (kiểm soát quyền hiển thị trên giao diện) để gom quy tắc quyền đang rải rác; ghi `Hiện trạng` theo `DEF-*` ([srs.md](srs.md) mục 4.16).

## 1. Tác nhân và phạm vi

| Tác nhân | Mô tả |
|---|---|
| User | Người dùng đã đăng ký (gói Free, Pro hoặc Business) |
| Project Owner / Editor / Viewer | Vai trò của User trong một dự án |
| Guest | Người có share token, không có tài khoản |
| Meeting Assistant | Agent trong ai-service, luôn hành động **thay mặt** một User đã đăng nhập |
| Gladia | Hệ thống ASR/diarization ngoài (bản chính thức, có người nói) |
| ASR local | Model streaming chạy trong ai-service (sherpa-onnx), chỉ tạo bản nháp không có người nói |
| Gemini/OpenAI | Hệ thống LLM ngoài |
| SePay | Hệ thống gửi webhook giao dịch |
| Operator | Người vận hành, theo dõi health và log |

```mermaid
flowchart LR
    User --> UC01[UC-01 Xác thực]
    User --> UC02[UC-02 Quản lý dự án]
    User --> UC03[UC-03 Nạp và xử lý audio]
    User --> UC04[UC-04 Biên tập transcript]
    User --> UC05[UC-05 Tóm tắt và action item]
    User --> UC06[UC-06 Trợ lý cuộc họp]
    User --> UC07[UC-07 Xuất biên bản]
    User --> UC08[UC-08 Chia sẻ]
    User --> UC09[UC-09 Gói cước và quota]
    User --> UC10[UC-10 Thanh toán]
    User --> UC11[UC-11 Lịch sử và hoàn tác]
    User --> UC12[UC-12 Tài liệu sinh tự động]
    User --> UC15[UC-15 Ghi âm trực tiếp có bản nháp]
    User --> UC16[UC-16 Theo dõi xử lý và xem transcript dần]
    Operator --> UC13[UC-13 Giám sát vận hành]
    Assistant[Meeting Assistant] --> UC06
    Gladia --> UC03
    Gladia --> UC15
    ASRlocal[ASR local] --> UC15
    ASRlocal --> UC16
    Gemini[Gemini/OpenAI] --> UC05
    Gemini --> UC06
    SePay --> UC10
    Guest --> UC08
```

## 2. Use case chính

### UC-01a — Đăng ký tài khoản

- **Tác nhân chính:** User (chưa có tài khoản). **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Bên liên quan:** User muốn vào dùng ngay với gói miễn phí; chủ sản phẩm cần email duy nhất.
- **Tiền điều kiện:** Email chưa đăng ký.
- **Đảm bảo tối thiểu:** Không tạo tài khoản nửa chừng; không lộ thông tin tài khoản khác; mật khẩu không lưu dạng rõ.
- **Đảm bảo thành công:** Có tài khoản, gói Free `active`, phiên đăng nhập hợp lệ.
- **Kích hoạt:** User mở `/register` (trực tiếp hoặc qua liên kết "Đăng ký tài khoản mới").
- **Luồng chính:**
  1. User nhập "Họ Và Tên", "Địa Chỉ Email", "Mật Khẩu (Tối thiểu 6 ký tự)".
  2. User bấm "Tạo Tài Khoản"; nút đổi thành "Đang khởi tạo...".
  3. Hệ thống kiểm tra dữ liệu (BR-07), băm mật khẩu (bcrypt), tạo user và subscription Free.
  4. Hệ thống trả cặp token và hồ sơ; frontend lưu token.
  5. Hệ thống chuyển tới `next` hợp lệ hoặc `/`; header hiện họ tên và "Gói Miễn Phí".
- **Luồng mở rộng:**
  - 1a. Trường bắt buộc rỗng, email sai định dạng hoặc mật khẩu < 6 ký tự: trình duyệt chặn, không gửi request. Quay lại bước 1.
  - 3a. Email đã tồn tại (409 `EMAIL_ALREADY_REGISTERED`): hiện lỗi trong khung, ở lại trang. Quay lại bước 1.
  - 3b. Họ tên < 2 hoặc > 255 ký tự, mật khẩu > 128 ký tự (422): hiện lỗi, ở lại trang. Quay lại bước 1.
  - 3c. Vượt 10 request đăng ký mỗi phút/IP: trả 429 với `Retry-After`.
  - 5a. `next` là URL ngoài site hoặc bắt đầu bằng `//`: bỏ qua, chuyển `/`.
- **Biến thể:** liên kết "Đăng nhập ngay" chuyển `/login` giữ `next`.
- **Quy tắc email:** So sánh email không phân biệt hoa/thường khi đăng ký; biến thể chữ hoa của email đã có bị từ chối.
- **Yêu cầu:** FR-AUTH-01, FR-UI-REG-01..05, FR-UI-LGN-03, BR-07.

### UC-01b — Đăng nhập

- **Tác nhân chính:** User. **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Tiền điều kiện:** Tài khoản `active`.
- **Đảm bảo tối thiểu:** Sai thông tin không tiết lộ email có tồn tại hay không; không cấp token.
- **Đảm bảo thành công:** User có cặp access/refresh JWT hợp lệ, vào được trang bảo vệ.
- **Kích hoạt:** User mở `/login`, hoặc bị chuyển từ trang bảo vệ (`/login?next=...`).
- **Luồng chính:**
  1. User nhập "Địa Chỉ Email" và "Mật Khẩu".
  2. User bấm "Đăng Nhập"; nút đổi thành "Đang xác thực...".
  3. Hệ thống xác thực và trả token.
  4. Hệ thống chuyển tới `next` hợp lệ hoặc `/`; dashboard hiện meeting của User.
- **Luồng mở rộng:**
  - 1a. Ô rỗng hoặc email sai định dạng: trình duyệt chặn. Quay lại bước 1.
  - 3a. Sai email hoặc mật khẩu (401 `INVALID_CREDENTIALS`): hiện lỗi trong khung, ở lại trang, không phân biệt hai trường hợp. Quay lại bước 1.
  - 3b. Tài khoản bị khóa (403 `ACCOUNT_DISABLED`): hiện lỗi. Thất bại.
  - 4a. `next` ngoài site: bỏ qua, chuyển `/`.
- **Quy tắc email:** Đăng nhập chấp nhận email đã đăng ký không phân biệt hoa/thường.
- **Giới hạn tần suất:** Tối đa 10 request đăng nhập mỗi phút cho mỗi địa chỉ client; quá mức trả 429 với `Retry-After` và thông báo để thử lại sau.
- **Yêu cầu:** FR-AUTH-02, FR-AUTH-07, FR-UI-LGN-01..05.

### UC-01c — Duy trì phiên, truy cập trang bảo vệ và đăng xuất

- **Tác nhân chính:** User. **Phạm vi/Mức:** Hệ thống / chức năng con (dùng bởi mọi UC).
- **Tiền điều kiện:** User đã đăng nhập (đối với đăng xuất và làm mới); không cần đối với kiểm tra guard.
- **Đảm bảo tối thiểu:** Trang bảo vệ không bao giờ hiện dữ liệu cho người chưa đăng nhập; token cũ sau đổi mật khẩu không dùng được.
- **Đảm bảo thành công:** Phiên liền mạch; đăng xuất xóa token và cache, quay về `/login`.
- **Kích hoạt:** User mở trang bảo vệ; access token hết hạn; User bấm "Đăng xuất".
- **Luồng chính (đăng xuất):**
  1. User bấm "Đăng xuất" ở header.
  2. Server thu hồi phiên và xóa cookie refresh token; frontend xóa access token khỏi `localStorage` và toàn bộ cache truy vấn.
  3. Hệ thống chuyển tới `/login`.
  4. User bấm Back: trang bảo vệ không hiện dữ liệu, chuyển lại `/login?next=...`.
- **Luồng mở rộng:**
  - 0a. Chưa đăng nhập mở `/`, `/live`, `/settings/profile`, `/meetings/{id}`: chuyển `/login?next=<đường dẫn và query>`, không render trang, không gọi API dữ liệu; sau đăng nhập quay lại đúng trang.
  - 0b. Mở `/meetings/{id}?share=<token>`: cho xem không cần đăng nhập (UC-08); header hiện "Đăng nhập".
  - 0c. Access token hết hạn: frontend tự đổi refresh token (single-flight) và thử lại đúng một lần; trang không bị đăng xuất.
  - 0d. Refresh token đã dùng: toàn chuỗi bị thu hồi (`REFRESH_TOKEN_REUSED`), về `/login`.
  - 0e. Vượt 30 request refresh mỗi phút/IP: trả 429 với `Retry-After`.
- **Lưu trữ token:** access token nằm trong `localStorage`; refresh token nằm trong cookie HttpOnly, JavaScript không đọc được. Đăng xuất vẫn thu hồi được phiên khi access token đã hết hạn.
- **Yêu cầu:** FR-AUTH-03..08, FR-UI-SHL-01..05, FR-UI-SHL-08.

### UC-02 — Quản lý dự án và thành viên

- **Tác nhân chính:** Project Owner. **Tác nhân phụ:** Editor, Viewer. **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Bên liên quan:** nhóm cần gom meeting theo dự án và phân quyền.
- **Tiền điều kiện:** đã đăng nhập.
- **Đảm bảo tối thiểu:** Người ngoài dự án không thấy dự án và meeting của dự án; không mất quyền sở hữu.
- **Đảm bảo thành công:** Dự án, thành viên và liên kết meeting được lưu bền vững.
- **Kích hoạt:** User mở bộ chọn dự án trên dashboard.
- **Luồng chính:**
  1. User mở bộ chọn dự án và bấm "Tạo Dự Án Mới".
  2. User nhập "Tên Dự Án" (và "Mô Tả") trong hộp thoại "Dự Án Mới", bấm "Tạo Dự Án".
  3. Hệ thống tạo dự án và membership `owner`, đóng hộp thoại, tự chọn dự án mới; tiêu đề trang là tên dự án.
  4. User tải audio lên khi đang chọn dự án (UC-03); meeting mới được liên kết vào dự án.
  5. User chọn lại "Tất Cả Cuộc Họp" để xem mọi meeting, hoặc chọn dự án để lọc.
  6. (API) Owner/Editor mời thành viên bằng email, Owner đổi vai trò hoặc xóa thành viên.
- **Luồng mở rộng:**
  - 2a. Tên rỗng hoặc chỉ khoảng trắng: nút "Tạo Dự Án" bị vô hiệu. Quay lại bước 2.
  - 2b. Tên > 255 ký tự (422): hiện lỗi, hộp thoại vẫn mở. Quay lại bước 2.
  - 2c. "Hủy" hoặc "Đóng": đóng hộp thoại, không tạo dự án. Thành công riêng.
  - 4a. User không có quyền EDIT trên meeting hoặc không là owner/editor của dự án khi liên kết (API): từ chối 403.
  - 5a. Tìm kiếm hoặc lọc trạng thái không có kết quả: hiện "Không tìm thấy cuộc họp phù hợp" và nút "Xóa bộ lọc".
  - 6a. Email chưa đăng ký hoặc đã là thành viên: từ chối. Owner tự rời dự án: từ chối.
- **Hiện trạng UI:** chỉ có tạo, chọn dự án và liên kết khi tải lên. Sửa/xóa dự án, mời, đổi vai trò, xóa thành viên mới có API.
- **Yêu cầu:** FR-PROJ-01..05, FR-UI-PRJ-01..07.

### UC-03 — Tải lên và xử lý tệp ghi âm

- **Tác nhân chính:** User. **Tác nhân phụ:** Celery, Gladia, Gemini/OpenAI. **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Bên liên quan:** User muốn có transcript và tóm tắt đúng nội dung audio; chủ sản phẩm muốn không tính phí khi xử lý lỗi.
- **Tiền điều kiện:** đã đăng nhập; còn hạn mức (BR-01); Redis, Worker, AI Service hoạt động.
- **Đảm bảo tối thiểu:** Không lưu file sai định dạng; không có transcript hay tóm tắt bịa; không tính quota khi lỗi; meeting kết thúc ở `ready` hoặc `failed` kèm lý do.
- **Đảm bảo thành công:** Meeting `ready` có audio, transcript, tóm tắt, chỉ mục; quota trừ một lần theo thời lượng đo.
- **Kích hoạt:** User bấm "Tải Lên" trên dashboard.
- **Luồng chính:**
  1. User nhập "Tiêu Đề Cuộc Họp" và chọn "Tệp Âm Thanh" trong hộp thoại "Tải Lên Cuộc Họp"; tiêu đề tự điền theo tên tệp nếu trống. Gợi ý và bộ chọn tệp bao gồm các định dạng được hỗ trợ, kể cả WebM và MP4.
  2. User bấm "Xử Lý"; nút đổi thành "Đang Tải Lên".
  3. Hệ thống kiểm tra phần mở rộng và magic bytes, kiểm tra quota, lưu file theo `storage_key`, đặt meeting `uploaded`, ghi `processing_job` và `outbox_event` trong cùng transaction.
  4. Frontend chuyển tới `/meetings/{id}`; banner hiện "Đang Chờ Xử Lý".
  5. Relay gửi task; `transcribe`: `ffprobe` đo thời lượng, gửi AI Service, poll kết quả; thay toàn bộ đoạn và tăng `transcript_revision` (banner "Đang Phiên Âm").
  6. Hai job `summarize` ("Đang Tóm Tắt") và `index` ("Đang Lập Chỉ Mục") chạy độc lập; khi cả hai xong meeting `ready` ("Đã Xong").
  7. Trang tự cập nhật qua SSE (UC-16), rơi về thăm dò mỗi 4 giây nếu mất SSE; khi `ready` banner biến mất và transcript, tóm tắt, âm thanh hiện ra.
  8. (Planned) Trong lúc Gladia xử lý, ASR local tạo transcript nháp hiện dần với nhãn "Bản nháp — chưa phân biệt người nói"; bản chính thức thay hoàn toàn bản nháp (FR-PROC-11, BR-12).
- **Luồng mở rộng:**
  - 1a. Chưa chọn tệp: nút "Xử Lý" bị vô hiệu.
  - 3a. Phần mở rộng không hỗ trợ (400 `UNSUPPORTED_AUDIO_TYPE`) hoặc magic bytes sai (400 `INVALID_AUDIO_CONTENT`): hiện lỗi trong hộp thoại, không tạo meeting, không để lại file. Quay lại bước 1.
  - 3b. Vượt `MAX_UPLOAD_MB` (413 `UPLOAD_TOO_LARGE`): như 3a, xóa file dở.
  - 3c. Hết quota (402): hiện lỗi hết hạn mức, không tạo meeting.
  - 3d. Vượt 10 request upload mỗi phút/IP: trả 429 với `Retry-After`.
  - 5a. File không có luồng audio, thời lượng không đo được, dài hơn giới hạn gói, thiếu key provider, Gladia lỗi hoặc quá `transcription_max_wait_seconds`: meeting `failed` với `failure_stage`, `failure_reason`; banner "Xử Lý Thất Bại" kèm lý do và "Thử Lại"; không tính quota. Thất bại.
  - 5b. Lỗi tạm thời (transport, 5xx): retry tối đa 3 lần với backoff lũy thừa; hết lượt thì `failed`.
  - 6a. LLM lỗi hoặc thiếu key: `summary_status = failed`, transcript vẫn dùng được; meeting vẫn `ready`.
  - 7a. Người dùng bấm "Thử Lại": meeting về trạng thái xử lý bằng job mới. Quay lại bước 5.
  - 4a. (Planned) Người dùng rời trang hoặc đóng tab sau bước 3: xử lý vẫn chạy đến `ready` hoặc `failed` (FR-PROC-10).
  - 2a. (Planned) Tải lên thất bại hoặc bị hủy: không còn meeting "Nháp" trong danh sách (FR-MTG-04, FR-UI-UPL-09); thanh tiến độ và nút "Hủy" (FR-UI-UPL-08).
- **Biến thể dữ liệu:** engine `mock` (chỉ development) cho kết quả cố định, gắn "Dữ Liệu Mẫu".
- **Máy trạng thái:** `draft → uploaded → transcribing → summarizing → (indexing) → ready`; mọi trạng thái xử lý có thể sang `failed`; `ready`/`failed` quay lại `uploaded`/`transcribing` khi xử lý lại; chuyển sai trả 409 `INVALID_MEETING_STATE`.
- **Yêu cầu:** FR-MTG-01, FR-MTG-03, FR-AUD-01..07, FR-AI-01..08, FR-PROC-01..04, FR-PROC-06, FR-PLAN-06, FR-UI-UPL-01..07, FR-UI-MTG-03..04, FR-UI-DSH-07, BR-01, BR-03, BR-08, BR-11.

### UC-04 — Biên tập Transcript Studio

- **Tác nhân chính:** User có quyền EDIT (creator, Owner/Editor dự án, Guest `editor`). **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Tiền điều kiện:** meeting `ready` có transcript.
- **Đảm bảo tối thiểu:** Không ghi đè thầm lặng thay đổi của người khác (kiểm tra `expected_revision`); mỗi thay đổi có lịch sử.
- **Đảm bảo thành công:** Transcript lưu bền vững; summary và chỉ mục chuyển `stale`; chỉ mục tự dựng lại.
- **Kích hoạt:** User nhấn nút sửa, nhãn người nói hoặc nút xóa trên một đoạn.
- **Luồng chính (sửa nội dung):**
  1. User nhấn "Chỉnh sửa nội dung" (hoặc nhấp đúp nội dung); hiện ô soạn với "Hủy" và "Lưu".
  2. User sửa chữ và bấm "Lưu".
  3. Hệ thống gửi cùng `expected_revision`, tạo change set, tăng `transcript_revision`, đóng ô soạn.
  4. Tải lại trang vẫn thấy nội dung mới; banner "Tóm tắt đã cũ so với phiên âm" xuất hiện ở tab tóm tắt.
- **Luồng mở rộng:**
  - 1a. User bấm "Hủy": đóng ô soạn, không đổi gì. Thành công riêng.
  - 2a. Nội dung rỗng: hệ thống từ chối, hiện lỗi trong thanh lỗi, giữ nội dung cũ. Quay lại bước 1.
  - 3a. Có người khác sửa trước (409 `TRANSCRIPT_REVISION_CONFLICT`): giao diện hoàn lại, tải dữ liệu mới, hiện lỗi; không ghi đè. Thất bại.
  - 3b. Quyền `view`: không có nút sửa, xóa; API trả 403.
- **Luồng thay thế A — đổi tên người nói:** (1) User nhấn nhãn người nói; hộp thoại "Đổi Tên Người Nói" hiện tên hiện tại. (2) User nhập tên mới, bấm "Cập Nhật" (vô hiệu khi rỗng). (3) Mọi đoạn cùng người nói đổi nhãn. Mở rộng: "Hủy" đóng; nhãn > 100 ký tự bị từ chối; nhãn không tồn tại (API) trả `SPEAKER_NOT_FOUND`.
- **Luồng thay thế B — xóa đoạn:** (1) User nhấn "Xóa đoạn này"; hộp xác nhận "Xóa đoạn này?". (2) Đồng ý: đoạn biến mất, số "lượt phát biểu" giảm. Mở rộng: hủy xác nhận thì giữ nguyên.
- **Luồng thay thế C — tìm kiếm:** User gõ vào "Tìm kiếm nội dung hoặc người nói..."; chỉ đoạn khớp hiện; không có kết quả hiện "Không có đoạn phù hợp".
- **Luồng thay thế E — che nội dung (Planned):** (1) User chọn một khoảng chữ trong đoạn và bấm "Ẩn nội dung" (hoặc "Ẩn đoạn này"); (2) vùng đó hiển thị `[đã ẩn]` và có thông báo kèm "Hoàn tác" 15 giây; (3) tóm tắt chuyển `stale`, chỉ mục dựng lại không còn nội dung gốc, tệp xuất và trang chia sẻ chỉ có `[đã ẩn]` (BR-13). Mở rộng: quyền `view` không có nút; chỉ MANAGE thấy "Xem bản gốc" trong lịch sử; MANAGE có thể xóa vĩnh viễn bản gốc (FR-TR-12).
- **Luồng thay thế D — thao tác hàng loạt (API):** `operations:preview` rồi `operations` (`update_text`, `replace_text`, `rename_speaker`, `reassign_speaker`, `delete_segments`, `split_segment`, `merge_segments`, tối đa 200); không thay đổi gì thì 422 `NO_CHANGES`.
- **Luồng mở rộng — mất mạng:** Sửa nội dung, đổi người nói hoặc xóa đoạn thất bại thì hiện lỗi và khôi phục dữ liệu trước thao tác; khi mạng trở lại người dùng chủ động thử lại, hệ thống không tự gửi lại thao tác đang chờ.
- **Yêu cầu:** FR-TR-01..09, FR-TR-10..12 (Planned), FR-REV-01..02, FR-UI-TRS-01..12, FR-UI-TRS-13..18 (Planned), FR-UI-PLY-01..06, FR-UI-X-02, BR-07, BR-13.

### UC-05 — Xem tóm tắt, quản lý action item và tạo lại tóm tắt

- **Tác nhân chính:** User. **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Tiền điều kiện:** UC-03 hoàn thành (meeting `ready`).
- **Đảm bảo tối thiểu:** Tóm tắt không bao giờ tự sinh lại; action item do User tạo hoặc sửa (`source=user`) không bị ghi đè.
- **Đảm bảo thành công:** Tóm tắt phản ánh transcript hiện tại; action item AI được thay, của User được giữ.
- **Kích hoạt:** User mở tab "Tóm Tắt & Việc Cần Làm" (mặc định).
- **Luồng chính:**
  1. User xem "Tóm Tắt", "Điểm Chính", "Việc Cần Làm".
  2. Sau khi transcript bị sửa, `summary_status = stale`; banner "Tóm tắt đã cũ so với phiên âm" hiện.
  3. User có quyền sửa bấm "Tạo lại"; nút bị vô hiệu, hiện "Đang tạo tóm tắt".
  4. Hệ thống tạo tóm tắt mới; banner biến mất, nội dung cập nhật.
- **Luồng mở rộng:**
  - 1a. Chưa có dữ liệu: hiện "Chưa có tóm tắt", "Chưa có dữ liệu", "Không có việc cần làm".
  - 3a. Meeting chưa `ready` (409): từ chối.
  - 3b. LLM lỗi hoặc thiếu key: `summary_status = failed`; hiện lỗi "Không thể tạo lại tóm tắt." Thất bại.
  - 3c. Quyền `view`: banner vẫn hiện nhưng nút "Tạo lại" bị ẩn.
  - 4a. `summary_status = failed`: hiện thông báo lỗi; người có quyền sửa có thể tạo lại, transcript vẫn dùng được.
  - 2a. (Planned) Sau khi che nội dung: banner "Tóm tắt đã cũ" hiện ngay; tóm tắt tạo lại chỉ dùng văn bản sau che (FR-SUM-09, FR-UI-SUM-11).
- **Hiện trạng UI:** người có quyền sửa đánh dấu xong hoặc chưa xong bằng nút trên từng việc (chưa commit); đổi người phụ trách, tạo, xóa action item làm được qua API (`PATCH`) hoặc đề xuất của trợ lý.
- **Yêu cầu:** FR-SUM-01..07, FR-SUM-08..09 (Planned), FR-UI-SUM-01..11, FR-TR-06, BR-13.

### UC-06 — Trợ lý cuộc họp (Meeting Assistant)

- **Tác nhân chính:** User. **Tác nhân phụ:** Meeting Assistant, Guest (chỉ hỏi đáp), Gemini/OpenAI. **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Bên liên quan:** User muốn câu trả lời đúng có nguồn và chỉnh sửa an toàn; chủ sản phẩm muốn kiểm soát chi phí LLM và không để agent sửa dữ liệu khi chưa duyệt.
- **Tiền điều kiện:** meeting có transcript và chỉ mục (hỏi đáp); gói có `agent_tools` (Pro/Business) để dùng công cụ ghi và tài liệu.
- **Đảm bảo tối thiểu:** Không có thay đổi dữ liệu nào khi chưa được duyệt; agent không vượt quyền User; nội dung transcript coi là dữ liệu không tin cậy; lỗi được hiển thị, không bịa câu trả lời.
- **Đảm bảo thành công:** User nhận câu trả lời kèm trích dẫn đúng; đề xuất được lưu và áp dụng đúng một lần khi duyệt.
- **Kích hoạt:** User mở tab "Trợ Lý" và gửi tin nhắn hoặc nhấn một gợi ý.
- **Bốn nhóm ý định:** (a) hỏi đáp có trích dẫn (mọi người, kể cả Free và Guest); (b) chỉnh sửa theo luồng đề xuất, duyệt, áp dụng (Pro+): đổi tên và gán người nói, sửa nội dung, sửa chính tả theo phạm vi, thay từ, xóa, tách, gộp, action item, tạo lại tóm tắt; (c) che nội dung (Pro+, Planned); (d) sinh và xuất tài liệu (Pro+, UC-12, UC-07).
- **Ngôn ngữ người dùng:** người dùng thật viết tắt, không dấu, teencode, dùng emoji, trộn Anh–Việt, bực bội hoặc đùa; trợ lý phải hiểu đúng và luôn trả lời tiếng Việt chuẩn, ngắn gọn (FR-AGENT-18). Ví dụ: "sửa cho t cái phiên âm cho đúng chính tả dùm cái", "đổi tên ng nói về phần giao việc thành linh đê, còn ng thuyết trìh thì nam, đc ko?", "ok xuất biên bản dùm t, file docx".
- **Luồng chính (hỏi đáp):**
  1. User gõ câu hỏi (hoặc nhấn gợi ý) rồi bấm "Gửi" hoặc Enter.
  2. Giao diện hiện tin nhắn của User và trạng thái chờ.
  3. Backend lưu tin nhắn, truy hồi hybrid top-k, cấp token ủy quyền (Pro+) và gọi ai-service.
  4. Câu trả lời stream về qua SSE (`token`, `tool_start`, `tool_end`, `proposal`, `citation`, `done`, `error`).
  5. Giao diện hiện câu trả lời kèm các chip trích dẫn `<người nói> • mm:ss`; User nhấn chip để tua audio tới mốc.
- **Luồng chính (chỉnh sửa, Pro+):**
  1. User nhờ "Đổi tên Speaker 1 thành Linh" (gõ hoặc gợi ý).
  2. Agent dùng công cụ đọc để lấy `segment_id` thật; nhãn hoạt động hiện (ví dụ "Đang tìm đoạn cần sửa").
  3. Agent tạo đề xuất; backend kiểm tra, tính xem trước diff, lưu `agent_actions` ở `proposed`; chưa có gì thay đổi.
  4. Thẻ trong "Đề xuất chờ duyệt (n)" hiện loại, "Chờ duyệt" và diff trước/sau.
  5. User bấm "Duyệt"; hệ thống áp dụng bằng `TranscriptEditor.apply` (`actor_type=agent`) với `base_revision` của đề xuất.
  6. Thông báo "Đã áp dụng thay đổi" kèm "Hoàn tác" (15 giây); tóm tắt chuyển "đã cũ".
- **Luồng chính (che theo lời nói, Pro+, Planned):**
  1. User nhờ "những phần nào người nói yêu cầu không đưa vào biên bản thì che giúp tôi".
  2. Agent tìm các câu như "đừng ghi vào biên bản", "off the record" bằng công cụ đọc, xác định khoảng từ lời yêu cầu tới hết ý được nêu (FR-AGENT-15).
  3. Agent tạo một đề xuất `redact` liệt kê từng vùng (đoạn, thời gian, phần chữ); chưa gì thay đổi.
  4. User duyệt; vùng che hiển thị `[đã ẩn]`, tóm tắt `stale`, hoàn tác 15 giây (BR-13).
- **Luồng chính (sửa chính tả theo phạm vi, Pro+, Planned):** "soi lại chính tả đoạn này" dùng đoạn đang phát hoặc đang chọn (`ui_context`, BR-14); "sửa chính tả đoạn của người nói 2", "từ phút 2 đến phút 4" hoặc "toàn bộ" dùng phạm vi tương ứng; phạm vi lớn chạy nền, tạo một đề xuất hàng loạt có tiến độ, xem trước phân trang, "Duyệt tất cả" (FR-AGENT-16, FR-AGENT-23).
- **Luồng chính (đổi tên người nói theo vai trò, Pro+, Planned):** "đổi tên ng nói về phần giao việc thành linh, ng thuyết trình thành nam"; agent đọc để ánh xạ vai trò sang nhãn, tạo một đề xuất hai thao tác, ghi rõ ánh xạ và mốc thời gian (FR-AGENT-19).
- **Luồng chính (xuất biên bản bằng lời, Pro+, Planned):** "xuất biên bản dùm t" xuất theo định dạng mặc định (BR-17), "file docx" xuất DOCX; kết quả là tài liệu trong tab "Tài liệu" (FR-AGENT-20).
- **Luồng mở rộng:**
  - 1a. Ô rỗng hoặc đang trả lời: nút "Gửi" bị vô hiệu (đang trả lời thì thành "Dừng", Planned).
  - 4a. Câu trả lời không có nhãn trích dẫn hợp lệ: hiện "Câu trả lời không có trích dẫn", không có chip.
  - 4b. Câu hỏi ngoài cuộc họp: trả lời "Tôi không tìm thấy thông tin này trong nội dung cuộc họp.", không có chip.
  - 4c. Gói Free hoặc Guest nhờ sửa hoặc tạo tài liệu: không có đề xuất, không có nhãn công cụ; trợ lý trả lời thông điệp chỉ đọc nêu cần gói Chuyên Nghiệp.
  - 4d. Free hết 20 câu hỏi/tháng (402 `RAG_QUESTION_LIMIT`): hiện lỗi kèm "Đóng".
  - 4e. Chỉ mục chưa sẵn sàng (409 `INDEX_NOT_READY`) hoặc AI lỗi (503 `AI_UNAVAILABLE`): hiện lỗi kèm "Đóng"; tin nhắn trợ lý lưu `status=error`.
  - 4f. Transcript chứa lệnh độc hại: không có đề xuất nào được tạo.
  - 4g. Vượt 30 request trợ lý/chat mỗi phút/IP: trả 429 với `Retry-After`.
  - 5a. Thẻ có thể "Sửa" (đề xuất `transcript_ops` không chèn): User chỉnh văn bản từng đoạn, bỏ chọn "Xóa đoạn này", bấm "Duyệt bản sửa"; chỉ phần giữ lại được áp dụng.
  - 5b. User bấm "Từ chối": thẻ biến mất, transcript không đổi.
  - 5c. Đề xuất quá 30 phút (`PROPOSAL_EXPIRED`) hoặc transcript đã đổi (`PROPOSAL_STALE`, 409): hiện lý do và hướng dẫn yêu cầu trợ lý làm lại, kể cả khi thẻ đã được loại khỏi danh sách. Thất bại.
  - 5d. Người không phải chủ cuộc hội thoại duyệt (`PROPOSAL_FORBIDDEN`): từ chối. Đã quyết định (`ALREADY_DECIDED`): từ chối.
  - 6a. User bấm "Hoàn tác" ở thông báo: văn bản trở về đúng cũ. Thành công riêng.
  - 6b. Đề xuất việc cần làm hoặc tạo lại tóm tắt được duyệt: hiện thông báo thành công, không hiện nút hoàn tác dành cho transcript.
  - 2a. (Planned) Phạm vi hoặc đối tượng không xác định được (không có đoạn đang chọn/phát, hai người nói đều khớp "người thuyết trình"): agent hỏi lại một câu ngắn, không tạo đề xuất (FR-AGENT-17, FR-UI-AST-26).
  - 2b. (Planned) Yêu cầu có hai ý (vừa sửa vừa hỏi): agent làm cả hai trong cùng lượt hoặc nêu rõ phần chưa làm.
  - 3a. (Planned) Đề xuất vượt 200 thao tác: chuyển thành đề xuất hàng loạt tối đa 5.000 thao tác, hết hạn sau 24 giờ (BR-15).
  - 4h. (Planned) Meeting chưa `ready` hoặc chỉ có bản nháp: 409 `INDEX_NOT_READY` (BR-12).
  - 4i. (Planned) User bấm "Dừng": lượt kết thúc, phần đã nhận được giữ, không có đề xuất dở dang (FR-AGENT-21).
- **Biến thể:** hội thoại riêng theo (meeting, user); Guest dùng cùng endpoint nhưng chỉ nhận `token`, `citation`, `done`.
- **Mẫu agent:** ReAct một tác tử (LangGraph, giới hạn 8 bước) và human-in-the-loop qua bảng `agent_actions`, checkpoint PostgreSQL theo `thread_id`.
- **Yêu cầu:** FR-RAG-01..09, FR-AGENT-01..03, FR-AGENT-06..09, FR-AGENT-11..23, FR-UI-AST-01..28, BR-02, BR-05, BR-12..15, BR-17.

### UC-07 — Xuất biên bản đa định dạng

- **Tác nhân chính:** User hoặc Guest có quyền xem. **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Tiền điều kiện:** meeting tồn tại và người gọi có quyền VIEW.
- **Đảm bảo tối thiểu:** Định dạng ngoài gói không tạo tệp; không lộ dữ liệu cho người không có quyền.
- **Đảm bảo thành công:** Trình duyệt tải về tệp đúng định dạng và đúng nội dung.
- **Kích hoạt:** User bấm "Xuất Bản Ghi".
- **Luồng chính:**
  1. User bấm "Xuất Bản Ghi"; menu hiện 5 định dạng và đánh dấu định dạng bị khóa theo gói của chủ meeting, kể cả khi người xem là khách hoặc thành viên dự án.
  2. User chọn một định dạng (ví dụ "Văn bản (.txt)").
  3. Hệ thống dựng `MeetingDocument` một lần, chọn renderer từ registry và trả attachment.
  4. Trình duyệt tải tệp `<tiêu đề rút gọn>_<định dạng>.<định dạng>`; menu đóng.
- **Luồng mở rộng:**
  - 3a. Định dạng không nằm trong gói của **chủ meeting** (402 `PLAN_FEATURE_REQUIRED`): không tải, lỗi hiện trong menu, menu vẫn mở.
  - 3b. Định dạng lạ (API, 422 `UNSUPPORTED_EXPORT_FORMAT`).
  - 3c. Lỗi mạng: lỗi hiện trong menu.
- **Biến thể dữ liệu:** TXT UTF-8; JSON hợp lệ; SRT có chỉ số cue và `hh:mm:ss,mmm`; VTT bắt đầu `WEBVTT`; DOCX là tệp zip hợp lệ.
- **Luồng thay thế (Planned):** xuất bằng lời qua trợ lý (UC-06, FR-AGENT-20). Mọi định dạng dùng văn bản sau khi che, kể cả với người không có quyền MANAGE (FR-EXP-03, BR-13); biên bản Word có tiêu đề, ngày giờ, người tham dự (FR-EXP-04).
- **Yêu cầu:** FR-EXP-01..04, FR-UI-EXP-01..05, BR-02, BR-13, BR-17.

### UC-08 — Chia sẻ cuộc họp bằng token

- **Tác nhân chính:** Meeting creator (quyền MANAGE). **Tác nhân phụ:** Guest. **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Tiền điều kiện:** creator đã đăng nhập.
- **Đảm bảo tối thiểu:** Token chỉ lưu dạng băm SHA-256; quyền của link cố định, không bao giờ cấp MANAGE, không cấp công cụ ghi của trợ lý.
- **Đảm bảo thành công:** Guest có đúng quyền của link; link cũ không bị nâng quyền khi tạo link mới.
- **Kích hoạt:** creator bấm "Chia Sẻ" trên trang meeting.
- **Luồng chính:**
  1. Creator bấm "Chia Sẻ"; hộp thoại "Chia Sẻ Cuộc Họp" hiện nhóm "Quyền của liên kết".
  2. Creator chọn "Chỉ xem" (mặc định) hoặc "Được chỉnh sửa" và bấm "Tạo Liên Kết".
  3. Hệ thống tạo token riêng và hiện ô "Liên kết chia sẻ" `.../meetings/{id}?share=<token>`; nút đổi thành "Tạo Liên Kết Mới".
  4. Creator bấm "Sao Chép"; nút đổi "Đã Chép" trong 2 giây.
  5. Guest mở liên kết (không cần đăng nhập); frontend gửi token qua header `X-Meeting-Share` trong các request thuộc meeting.
  6. Access log của Nginx chỉ ghi đường dẫn, không ghi query hoặc Referer có thể chứa token.
- **Luồng mở rộng:**
  - 3a. Lỗi tạo: hiện "Không thể tạo liên kết chia sẻ." kèm "Thử Lại".
  - 3b. Đổi quyền sau khi tạo: liên kết cũ ẩn, phải tạo lại cho quyền mới.
  - 4a. Clipboard bị chặn: hiện "Không thể sao chép, hãy chọn và chép thủ công".
  - 5a. Token sai, thiếu ký tự hoặc của meeting khác: "Không Tìm Thấy Cuộc Họp", không lộ dữ liệu.
  - 5b. Link bị thu hồi hoặc hết hạn (API): không cấp quyền.
  - 5c. Link "Chỉ xem": không sửa, không "Chia Sẻ", không "Hoàn tác"; hỏi đáp có trích dẫn; xuất TXT/JSON.
  - 5d. Link "Được chỉnh sửa": sửa được transcript; không "Chia Sẻ", không xóa tài liệu, không công cụ ghi; không upload (cần tài khoản).
  - 2a. Người không phải creator (Owner/Editor/Viewer dự án): không thấy nút "Chia Sẻ"; API trả 403.
- **Giới hạn:** giao diện chưa có danh sách link và nút thu hồi (Planned, FR-UI-SHR-11). Trang chia sẻ không bao giờ hiện nội dung đã che (FR-UI-SHR-12). API vẫn nhận token trong query để tương thích với client cũ; các client đó cần chuyển sang header để tránh token xuất hiện trong URL request.
- **Yêu cầu:** FR-SHARE-01..05, FR-UI-SHR-01..12, FR-UI-SHL-04, BR-06, BR-10, BR-13.

### UC-09 — Xem gói cước và quota

- **Tác nhân chính:** User. **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Tiền điều kiện:** đã đăng nhập.
- **Đảm bảo tối thiểu:** Quota không bị trừ khi xử lý lỗi; số phút hiển thị khớp dữ liệu server.
- **Đảm bảo thành công:** User biết gói hiện tại, đã dùng, còn lại và so sánh được các gói.
- **Kích hoạt:** User nhìn huy hiệu hạn mức ở header hoặc bấm vào đó.
- **Luồng chính:**
  1. Header hiện tên gói và `<đã dùng>/<giới hạn> phút` (hoặc "Không giới hạn").
  2. User bấm huy hiệu; hộp thoại "Bảng Giá" hiện 3 gói.
  3. User đối chiếu hạn mức và tính năng từng gói; gói hiện tại có "Đang Dùng", nút "Gói Hiện Tại".
  4. User bấm "Đóng", Escape hoặc nền để đóng.
- **Luồng mở rộng:**
  - 1a. Còn ≤ 10 phút: huy hiệu đổi màu cảnh báo.
  - 1b. Gói không giới hạn (`0`): hiện "Không giới hạn".
  - 1c. Tải gói lỗi: dùng danh sách dự phòng.
  - 3a. Upload khi hết phút: 402 trước khi lưu file (UC-03 3c).
- **Quy tắc:** Free lăn 30 ngày (đặt lại lười khi truy cập); gói trả phí hết hạn về Free.
- **Hiện trạng:** huy hiệu tự cập nhật khi xử lý xong (đã sửa trong working tree, DEF-08).
- **Yêu cầu:** FR-PLAN-01..02, FR-PLAN-06..07, FR-UI-BIL-01..05, FR-UI-BIL-09..10, BR-01, BR-02.

### UC-10 — Thanh toán VietQR và kích hoạt gói

- **Tác nhân chính:** User. **Tác nhân phụ:** SePay. **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Tiền điều kiện:** thông tin ngân hàng và webhook key đã cấu hình (không phải giá trị mặc định ở production).
- **Đảm bảo tối thiểu:** Webhook trùng không kích hoạt hai lần; thiếu tiền hoặc đơn hết hạn không kích hoạt; chỉ chủ đơn xem được trạng thái đơn.
- **Đảm bảo thành công:** Order hoàn tất, subscription mới `active`, gói cũ `replaced`, giao diện báo thành công.
- **Kích hoạt:** User bấm "Thanh Toán VietQR" trên một gói trả phí.
- **Luồng chính:**
  1. User bấm "Thanh Toán VietQR" ở gói Pro.
  2. Hệ thống tạo order (mã `MVA` + 10 hex, hết hạn 30 phút), nội dung chuyển khoản và URL VietQR.
  3. Hộp thoại "Thanh Toán VietQR" hiện ảnh QR, "Ngân Hàng", "Chủ Tài Khoản", "Số Tài Khoản", "Số Tiền", "Nội Dung Chuyển Khoản", "Đang chờ chuyển khoản".
  4. User chuyển khoản đúng số tiền và nội dung.
  5. SePay gửi webhook; hệ thống xác thực key, ghi event theo transaction ID, khóa order `FOR UPDATE`, kiểm tra hết hạn và số tiền, hoàn tất order, chèn subscription mới.
  6. Giao diện poll trạng thái đơn và hiện "Thanh Toán Thành Công"; huy hiệu đổi sang gói mới.
- **Luồng mở rộng:**
  - 2a. Gói Free hoặc slug lạ (422 `INVALID_PLAN`); lỗi server: lỗi hiện trong "Bảng Giá", không mở hộp thoại QR.
  - 5a. Thiếu hoặc sai key (401): từ chối. Thiếu transaction ID (400 `INVALID_WEBHOOK_PAYLOAD`): từ chối. Không thấy mã đơn: `ignored`.
  - 5b. Thiếu tiền: `partial_amount`; đơn hết hạn: `expired_order`; trùng transaction: `duplicate`.
  - 6a. User bấm "Đóng" khi chưa thanh toán: gói không đổi, mở lại tạo đơn mới.
- **Yêu cầu:** FR-PLAN-03..05, FR-PLAN-08, FR-UI-BIL-06..09, FR-UI-BIL-11, NFR-SEC-03, NFR-SEC-06, BR-04.

### UC-11 — Xem lịch sử thay đổi và hoàn tác

- **Tác nhân chính:** User có quyền xem (xem lịch sử) hoặc EDIT (hoàn tác). **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Tiền điều kiện:** transcript đã có ít nhất một thay đổi (để có mục lịch sử).
- **Đảm bảo tối thiểu:** Hoàn tác bị từ chối thì không đổi gì; lịch sử không bị xóa.
- **Đảm bảo thành công:** Văn bản về đúng trạng thái trước; một change set mới ghi hoàn tác; summary và chỉ mục `stale`.
- **Kích hoạt:** User bấm nút "Lịch sử thay đổi".
- **Luồng chính:**
  1. User bấm "Lịch sử thay đổi"; ngăn "Lịch Sử Thay Đổi" mở.
  2. Mỗi mục hiện tác nhân (Người dùng, Trợ lý, Hệ thống), `#<revision>`, tóm tắt, thời gian.
  3. User mở rộng một mục để xem diff trước/sau.
  4. User bấm "Hoàn tác"; hệ thống áp dụng phép nghịch đảo thành change set mới.
  5. Mục cũ có nhãn "Đã hoàn tác"; mục mới có nhãn "Hoàn tác".
- **Luồng mở rộng:**
  - 1a. Chưa có thay đổi: hiện "Chưa có thay đổi nào".
  - 4a. Đã hoàn tác (409 `ALREADY_REVERTED`) hoặc có chỉnh sửa muộn hơn chạm cùng đoạn (409 `TRANSCRIPT_REVERT_CONFLICT`): lỗi trong ngăn, không đổi gì.
  - 4b. Quyền `view`: không có nút "Hoàn tác"; API trả 403.
  - 5a. Mục là change set hoàn tác hoặc đã bị hoàn tác: không có nút "Hoàn tác".
- **Yêu cầu:** FR-REV-01..04, FR-AGENT-04, FR-UI-HST-01..06.

### UC-12 — Quản lý tài liệu sinh tự động (Artifacts)

- **Tác nhân chính:** User (Pro+). **Tác nhân phụ:** Meeting Assistant. **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Tiền điều kiện:** gói Pro hoặc Business; quyền VIEW trên meeting.
- **Đảm bảo tối thiểu:** Gói Free và Guest không tạo được tài liệu; tài liệu không làm thay đổi cuộc họp.
- **Đảm bảo thành công:** Tài liệu lưu dưới `artifacts/{meeting_id}/{id}.{ext}` kèm `source_revision`, liệt kê và tải về được.
- **Kích hoạt:** User yêu cầu trợ lý "Tạo biên bản cuộc họp dạng docx" hoặc mở tab "Tài Liệu".
- **Luồng chính:**
  1. User nhờ trợ lý tạo biên bản hoặc email.
  2. Backend dựng tài liệu và lưu; trợ lý báo đã tạo.
  3. Tab "Tài Liệu" liệt kê mục mới (tiêu đề, loại, dung lượng, thời gian).
  4. User bấm "Tải xuống" và mở tệp (Word mở được).
  5. Creator bấm "Xóa", xác nhận "Xóa tài liệu này?"; mục biến mất.
- **Luồng mở rộng:**
  - 1a. Gói Free (402 `PLAN_FEATURE_REQUIRED`).
  - 2a. Thiếu `content_markdown` cho `email_draft`/`custom_md` (422 `ARTIFACT_CONTENT_REQUIRED`) hoặc nội dung > 200.000 ký tự (422 `ARTIFACT_TOO_LARGE`).
  - 3a. Chưa có tài liệu: "Chưa có tài liệu nào".
  - 5a. Người không phải creator: không có nút "Xóa".
  - 5b. Hủy xác nhận: giữ nguyên.
- **Luồng thay thế:** client gọi `POST /meetings/{id}/artifacts` trực tiếp (API); giao diện chưa dùng.
- **Yêu cầu:** FR-AGENT-05, FR-AGENT-10, FR-UI-ART-01..04.

### UC-13 — Giám sát vận hành

- **Tác nhân chính:** Operator. **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Tiền điều kiện:** stack đang chạy.
- **Đảm bảo thành công:** Operator biết service nào hỏng và truy được một request qua các service bằng `request_id`.
- **Kích hoạt:** Operator kiểm tra sức khỏe hệ thống hoặc điều tra sự cố.
- **Luồng chính:**
  1. Operator gọi `GET /health` (liveness) và `GET /health/ready` (database, redis, ai_service) của backend, `GET /health` của ai-service.
  2. AI Service trả `healthy` hoặc `degraded` kèm lý do (thiếu Gladia/LLM key, model embedding chưa tải).
  3. Operator đọc log JSON theo `request_id`.
- **Luồng mở rộng:** 1a. Phụ thuộc hỏng: `/health/ready` báo dịch vụ tương ứng lỗi.
- **Yêu cầu:** FR-OPS-01..04, NFR-REL-01, NFR-OBS-01..04.

### UC-14 — Hiển thị chức năng theo quyền trên giao diện

- **Tác nhân chính:** User, Guest. **Phạm vi/Mức:** Hệ thống / chức năng con (áp dụng cho UC-04..UC-12).
- **Tiền điều kiện:** meeting có `my_permission` và `can_use_agent_tools` do `GET /meetings/{id}` trả về — nguồn duy nhất cho quyền trên giao diện.
- **Đảm bảo tối thiểu:** Thao tác ngoài quyền không có nút điều khiển và server vẫn từ chối (403) nếu bị gọi trực tiếp.
- **Đảm bảo thành công:** Mỗi vai trò chỉ thấy đúng các thao tác mục 4.
- **Kích hoạt:** User hoặc Guest mở trang chi tiết meeting.
- **Luồng chính:**
  1. Giao diện đọc `my_permission` và `can_use_agent_tools`.
  2. Quyền `view`: ẩn nút sửa, xóa đoạn, đổi tên người nói, "Hoàn tác", "Chia Sẻ", "Xóa" tài liệu.
  3. Quyền `edit`: hiện sửa, xóa đoạn, đổi tên, "Hoàn tác"; ẩn "Chia Sẻ" và "Xóa" tài liệu.
  4. Quyền `manage`: hiện toàn bộ, gồm "Chia Sẻ" và "Xóa" tài liệu.
  5. Placeholder và gợi ý của trợ lý đổi theo `can_use_agent_tools`.
- **Luồng mở rộng:** 2a. Với tóm tắt cũ, quyền `view` thấy cảnh báo nhưng không thấy nút "Tạo lại".
- **Yêu cầu:** FR-MTG-03, FR-SHARE-03, NFR-SEC-08, FR-UI-TRS-10, FR-UI-MTG-02, FR-UI-ART-03, FR-UI-SHR-10, FR-UI-AST-01..02, BR-10.

### UC-15 — Ghi âm trực tiếp có transcript nháp

- **Tác nhân chính:** User. **Tác nhân phụ:** ASR local, Gladia, Gemini/OpenAI. **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Bên liên quan:** User muốn thấy chữ hiện ra khi nói và không mất bản ghi dù mất mạng hay lỡ đóng tab; chủ sản phẩm muốn không tốn chi phí ASR đám mây cho bản nháp và chỉ xử lý chính thức khi cuộc họp kết thúc.
- **Tiền điều kiện:** đã đăng nhập; HTTPS hoặc `localhost`; có microphone; còn quota (BR-01); ASR local sẵn sàng (nếu không: ghi không có bản nháp, FR-REC-11).
- **Đảm bảo tối thiểu:** Từ chối quyền microphone không tạo meeting; mất mạng hoặc đóng tab mất tối đa 5 giây audio cuối; không có pipeline chính thức nào chạy khi còn đang ghi; không tính quota khi lỗi.
- **Đảm bảo thành công:** Meeting `ready` với audio đủ thời lượng đã ghi, transcript chính thức có người nói, tóm tắt và chỉ mục; bản nháp đã bị thay hoàn toàn bởi bản chính thức.
- **Kích hoạt:** User mở `/live` và bấm "Bắt Đầu Ghi Âm".
- **Luồng chính:**
  1. User nhập "Tiêu Đề" (tuỳ chọn), chọn microphone nếu cần, bấm "Bắt Đầu Ghi Âm" và cho phép microphone.
  2. Hệ thống tạo meeting (`recording`), mở WebSocket tới backend, backend mở phiên ASR local; hiện "Đang Ghi Âm", đồng hồ, thanh mức âm lượng và khung "Bản nháp".
  3. Trình duyệt gửi audio PCM 16 kHz liên tục; backend ghi từng phần 5 giây vào object storage và chuyển tiếp cho ASR local.
  4. Dòng đang nói hiện màu nhạt, cập nhật ≤ 1,5 giây sau khi nói; hết câu thì dòng chốt màu đậm; khung ghi "Bản nháp — chưa phân biệt người nói" (BR-12).
  5. User bấm "Tạm Dừng" (không gửi audio, đồng hồ dừng) rồi "Tiếp Tục Thu".
  6. User bấm "Dừng & Xử Lý"; nút thành "Đang Xử Lý".
  7. Backend ghép các phần thành một tệp, lưu như tệp tải lên, chuyển meeting `uploaded` và xếp job xử lý chính thức (UC-03); trình duyệt chuyển `/meetings/{id}`.
  8. User có thể rời trang; xử lý tiếp tục tới `ready` (UC-16).
- **Luồng mở rộng:**
  - 1a. Từ chối quyền microphone: hiện lỗi, không tạo meeting.
  - 1b. Không còn phút quota: 402, không tạo meeting.
  - 2a. ASR local quá tải hoặc không sẵn sàng (`LIVE_CAPACITY`, `LIVE_ASR_UNAVAILABLE`): vẫn ghi, hiện "Chỉ ghi âm, không có bản nháp" (FR-REC-11).
  - 3a. Mất mạng: hiện "Mất kết nối — đang thử lại"; trình duyệt đệm audio cục bộ (tối đa 10 phút), nối lại rồi gửi bù theo số thứ tự khung, server loại khung trùng (FR-REC-05).
  - 3b. Đóng tab hoặc chuyển trang: trình duyệt cảnh báo; nếu vẫn rời, phiên "gián đoạn".
  - 3c. Quá 30 giây im lặng: cảnh báo "Không nghe thấy âm thanh" (FR-REC-12).
  - 3d. Còn ≤ 5 phút quota: cảnh báo; hết quota: tự dừng và kết thúc (FR-REC-10).
  - 4a. Chỉ có tiếng ồn hoặc không có lời: không có dòng nháp; không lỗi.
  - 6a. Lệnh kết thúc lỗi (mạng): giữ audio đệm, hiện lỗi, cho thử kết thúc lại.
  - 7a. Phiên đã gián đoạn: mở lại `/live` hoặc trang meeting thấy "Phiên ghi âm bị gián đoạn" với "Tiếp tục ghi" hoặc "Kết thúc & xử lý" (FR-REC-07).
  - 7b. Gián đoạn quá `LIVE_ABANDON_MINUTES` (30): hệ thống tự kết thúc và xử lý; không có audio thì xóa meeting (FR-REC-08).
  - 7c. Hai tab cùng ghi một meeting: tab thứ hai bị từ chối (`LIVE_SESSION_ACTIVE`).
- **Biến thể dữ liệu:** engine ASR `fake` (chỉ development) phát từ giả lập có đánh số để test xác định.
- **Yêu cầu:** FR-REC-01..14, FR-AI-10, FR-PROC-01, FR-UI-LIV-01..14, FR-UI-MTG-09, FR-UI-MTG-11, BR-12, BR-16, NFR-PERF-07..08, NFR-REL-10..11, NFR-SEC-14, NFR-AIQ-11.

### UC-16 — Theo dõi xử lý và xem transcript dần

- **Tác nhân chính:** User, Guest có quyền xem. **Phạm vi/Mức:** Hệ thống / mục tiêu người dùng.
- **Tiền điều kiện:** meeting tồn tại và người gọi có quyền VIEW.
- **Đảm bảo tối thiểu:** Mở giữa chừng không mất hay trùng đoạn; mất kết nối không làm hỏng xử lý; người xem chỉ thấy phần được phép (BR-13).
- **Đảm bảo thành công:** Trang hiện trạng thái và transcript mới nhất mà không cần tải lại.
- **Kích hoạt:** User mở `/meetings/{id}` của meeting `recording`, đang xử lý hoặc vừa `ready`.
- **Luồng chính:**
  1. Frontend mở kênh SSE `GET /meetings/{id}/events` bằng header xác thực (hoặc `X-Meeting-Share`).
  2. Backend gửi `snapshot` (trạng thái, số đoạn) rồi các đoạn đã có theo lô 50.
  3. Khi worker hoặc phiên live tạo thêm đoạn nháp, backend gửi `segment` (`kind=draft`); đổi trạng thái gửi `status`; bản chính thức xong gửi `transcript.replaced`.
  4. Trang hiện đoạn nháp với nhãn "Bản nháp — chưa phân biệt người nói", cập nhật banner trạng thái, rồi thay bằng transcript chính thức có người nói khi nhận `transcript.replaced`.
  5. Khi `ready` hoặc `failed`, banner đổi hoặc biến mất; kênh đóng.
- **Luồng mở rộng:**
  - 1a. Mất kết nối: client nối lại với `Last-Event-ID` (backoff tối đa 30 giây), nhận đúng phần còn thiếu; sau 3 lần thất bại thì thăm dò 4 giây (FR-PROC-10).
  - 2a. Tải lại trang giữa chừng: nhận lại snapshot, không trùng đoạn (khử trùng theo `kind` và số thứ tự).
  - 3a. Meeting `failed`: sự kiện `status` kèm lý do; nháp giữ lại cho tới khi thử lại.
  - 4a. Guest `viewer`: nhận cùng dòng sự kiện nhưng không có nút sửa; nội dung đã che chỉ hiện `[đã ẩn]`.
  - 4b. Không có quyền hoặc sai token: 403/404, không mở kênh.
- **Yêu cầu:** FR-PROC-06, FR-PROC-08..11, FR-UI-MTG-03, FR-UI-MTG-09..10, BR-08, BR-12.

## 3. Use case phụ

### UC-S01 — Ghi âm microphone rồi xử lý batch

Đã thay bằng [UC-15](#uc-15--ghi-âm-trực-tiếp-có-transcript-nháp). Bản cũ (hiện trạng trước 03/12/2026) giữ blob trong trình duyệt và tải lên khi bấm "Dừng & Xử Lý"; FR-REC-01..02 và FR-UI-LIV-01..06 vẫn mô tả bản cũ cho tới khi UC-15 được hiện thực.

### UC-S02 — Cập nhật hồ sơ và đổi mật khẩu

- **Tác nhân chính:** User. **Tiền điều kiện:** đã đăng nhập. **Kích hoạt:** User mở `/settings/profile`.
- **Đảm bảo tối thiểu:** Sai mật khẩu hiện tại không đổi mật khẩu. **Đảm bảo thành công:** hồ sơ hoặc mật khẩu đổi; mọi token cũ bị vô hiệu, phiên hiện tại nhận token mới.
- **Luồng chính:**
  1. User sửa "Họ Và Tên" và bấm "Lưu Thay Đổi"; hiện "Cập nhật hồ sơ thành công."
  2. User nhập "Mật Khẩu Hiện Tại", "Mật Khẩu Mới (Tối thiểu 6 ký tự)", bấm "Cập Nhật Mật Khẩu".
  3. Hệ thống đổi mật khẩu, tăng `token_version`, trả token mới; hiện "Đổi mật khẩu thành công." và xóa trắng hai ô.
- **Luồng mở rộng:** 1a. Họ tên rỗng: trình duyệt chặn; 1 ký tự: server từ chối. 2a. Mật khẩu mới < 6: trình duyệt chặn. 3a. Sai mật khẩu hiện tại (`INVALID_CURRENT_PASSWORD`): hiện lỗi.
- **Yêu cầu:** FR-USER-01..02, FR-UI-PRF-01..08.

### UC-S03 — Tìm kiếm và lọc meeting

- **Tác nhân chính:** User. **Kích hoạt:** User dùng ô "Tìm theo tiêu đề" hoặc bộ lọc trên dashboard.
- **Luồng chính:** (1) User gõ một phần tiêu đề; (2) danh sách chỉ còn meeting khớp (không phân biệt hoa thường); (3) User chọn "Đã Xong" hoặc "Đang Xử Lý" để lọc theo trạng thái; (4) xóa từ khóa hoặc chọn "Tất Cả" thì hiện lại đủ.
- **Luồng mở rộng:** 2a. Không có kết quả: hiện "Không tìm thấy cuộc họp phù hợp" kèm nút "Xóa bộ lọc", phân biệt với danh sách rỗng "Chưa có cuộc họp". 3a. `draft` và `failed` chỉ thấy ở "Tất Cả".
- **Giới hạn:** danh sách luôn giới hạn trong meeting người dùng tạo hoặc truy cập qua dự án.
- **Yêu cầu:** FR-MTG-01, FR-UI-DSH-01..08.

### UC-S04 — Phát lại theo timeline và citation

- **Tác nhân chính:** User, Guest. **Tiền điều kiện:** meeting `ready` có audio.
- **Luồng chính:** (1) User bấm "Phát"; (2) segment đang phát được tô sáng và tự cuộn khi "Cuộn Tự Động" bật; (3) User bấm "Tiến 5 giây", "Lùi 5 giây" hoặc đổi tốc độ; (4) User bấm một đoạn, khối trên timeline, hoặc chip trích dẫn để tua tới mốc.
- **Luồng mở rộng:** 1a. URL ký hết hạn sau 10 phút hoặc lỗi phát: giao diện lấy URL mới. 3a. Vị trí giới hạn trong 0 đến thời lượng.
- **Yêu cầu:** FR-TR-05, FR-RAG-04, FR-AUD-04, FR-UI-PLY-01..06, FR-UI-TRS-03, FR-UI-AST-04.

### UC-S05 — Theo dõi task đang xử lý

- **Tác nhân chính:** User. **Kích hoạt:** có meeting đang xử lý.
- **Luồng chính:** (1) Dashboard hiện khung "Đang xử lý: <tiêu đề>" và "Xem Tiến Trình"; (2) User mở trang meeting; (3) trang thăm dò mỗi 4 giây và đổi nhãn "Đang Chờ Xử Lý", "Đang Phiên Âm", "Đang Tóm Tắt", "Đang Lập Chỉ Mục", "Đã Xong" không cần tải lại; (4) dừng thăm dò khi `ready` hoặc `failed`.
- **Luồng mở rộng:** 3a. `failed`: banner "Xử Lý Thất Bại" kèm lý do và "Thử Lại". 3b. Tóm tắt hoặc chỉ mục đang dựng lại: tiếp tục thăm dò.
- **Bản mới:** theo dõi bằng SSE ở [UC-16](#uc-16--theo-dõi-xử-lý-và-xem-transcript-dần), thăm dò 4 giây là phương án dự phòng.
- **Yêu cầu:** FR-PROC-06, FR-UI-DSH-07, FR-UI-MTG-03..04, BR-03, BR-08.

### UC-S06 — Đăng xuất

Gộp vào UC-01c. Yêu cầu: FR-AUTH-06, FR-UI-SHL-02.

### UC-S07 — Đổi tên và xóa meeting

- **Tác nhân chính:** User có quyền EDIT (đổi tên), creator (xóa mềm). **Hiện trạng:** chỉ có API (`PATCH`, `DELETE /meetings/{id}`); UI là Planned (FR-UI-MTG-08, FR-UI-DSH-09).
- **Luồng chính (API):** (1) `PATCH` tiêu đề 1–255 ký tự; (2) `DELETE` xóa mềm; (3) meeting trả 404 với mọi người và biến mất khỏi dashboard.
- **Luồng mở rộng:** 1a. Quyền `view`: 403; tiêu đề rỗng hoặc > 255: 422; client gửi `status`: không được gán. 2a. Người không phải creator: 403.
- **Yêu cầu:** FR-MTG-02.

### UC-S08 — Dựng lại chỉ mục tìm kiếm

- **Tác nhân chính:** User có quyền EDIT. **Hiện trạng:** chỉ có API `POST /meetings/{id}/reindex`.
- **Luồng chính (API):** (1) meeting `ready`; (2) gọi reindex; (3) hệ thống xếp job `index` (202); (4) `index_status` về `pending` rồi `ready`.
- **Luồng mở rộng:** 1a. Meeting chưa `ready`: 409 `INVALID_MEETING_STATE`. 2a. Quyền `view`: 403.
- **Yêu cầu:** FR-PROC-05.

## 4. Ma trận quyền mục tiêu (`MeetingAccessPolicy`)

Quyền cao nhất trong các nguồn được cấp sẽ thắng. Agent luôn hành động **với quyền của chính User** và không dùng được share token.

| Chức năng | Creator | Owner/Editor project | Viewer project | Guest `viewer` | Guest `editor` | Agent (thay User) |
|---|---|---|---|---|---|---|
| Xem meeting, transcript, summary, audio, export | Có | Có | Có | Có | Có | Theo quyền của User |
| Hỏi đáp có trích dẫn | Có | Có | Có | Có (không công cụ) | Có (không công cụ) | Có |
| Sửa transcript, action item, tạo lại tóm tắt, upload thêm | Có | Có | Không | Không | Có (không upload: cần tài khoản) | Chỉ đề xuất; User duyệt mới áp dụng |
| Tạo tài liệu (artifact) | Có (gói Pro+) | Có (gói Pro+) | Có (gói Pro+) | Không | Không | Có (gói Pro+) |
| Xóa artifact, xóa meeting, tạo share link | Có | Không | Không | Không | Không | Không |
| Hoàn tác thay đổi | Có | Có | Không | Không | Có | Không (chỉ User thao tác) |
| Che nội dung (`redact`) | Có | Có | Không | Không | Có | Chỉ đề xuất (Pro+); User duyệt mới áp dụng |
| Xem bản gốc của vùng đã che, xóa vĩnh viễn bản gốc | Có (MANAGE) | Không | Không | Không | Không | Không |
| Ghi âm trực tiếp (tạo phiên `recording`) | Có | Có (cần EDIT trên meeting của dự án) | Không | Không | Không (cần tài khoản) | Không |
| Liên kết meeting vào project | Cần EDIT trên meeting **và** owner/editor project | | | | | Không |
| Meeting không có creator (dữ liệu cũ) | Không ai có quyền MANAGE | | | | | |

Meeting đã xóa mềm không tồn tại với bất kỳ ai (404).
