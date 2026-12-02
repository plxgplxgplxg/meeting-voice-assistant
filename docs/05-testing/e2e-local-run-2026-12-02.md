# Báo cáo chạy E2E local và test UI E2E (2026-12-02)

Phạm vi: chạy toàn bộ stack local với nhà cung cấp thật (Gladia cho ASR, OpenAI `gpt-4o-mini` cho tóm tắt/hỏi đáp, embedding `text-embedding-3-small`), gói Free là mặc định, bỏ qua thanh toán SePay.

## 1. Môi trường chạy

| Thành phần | Cách chạy |
|---|---|
| PostgreSQL + pgvector, Redis, backend, Celery worker/beat, ai-service, Next.js | `scripts/dev-local.sh up` (không dùng Docker; DB local `127.0.0.1:55432`, không chạm Neon trong `.env`) |
| Object storage | Container MinIO chạy bằng OrbStack: `docker.io/bitnamilegacy/minio:2025.7.23-debian-12-r5`, port 9000/9001, `minioadmin/minioadmin` |
| Provider | `AUDIO_PIPELINE_ENGINE=gladia`, `LLM_PROVIDER=openai`, `EMBEDDING_ENGINE=auto` |
| Gói Free | Cập nhật riêng DB local: `update plan_configs set total_duration_limit_minutes = 30 where slug = 'free'`. Seed trong code vẫn là 60 phút |

Thay đổi cấu hình để chạy được:

- `.env.development` và `.env.development.example` thêm `MINIO_ENDPOINT=127.0.0.1:9000`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_SECURE`. Lý do: storage đã chuyển sang MinIO nên `dev-local.sh` không còn upload được nếu thiếu biến này (backend mặc định trỏ `minio:9000`).
- `OPENAI_API_KEY` và `GLADIA_API_KEY` được chép từ `.env` sang `.env.development`. Lý do: `dev-local.sh` export `.env.development`, và biến rỗng ở đó che giá trị thật trong `../.env`.
- Audio test: `say -v Linh` (TTS tiếng Việt) đọc kịch bản họp 64 giây ở `/tmp/mva_e2e/meeting_script.txt`.

## 2. E2E API (`scripts/e2e_api_pipeline.py`)

Chạy: `.venv/bin/python scripts/e2e_api_pipeline.py --audio /tmp/mva_e2e/meeting.mp3`

Kết quả: **17/17 đạt**. Pipeline `uploaded > transcribing > summarizing > ready` mất 21 giây cho file 64 giây.

| Nhóm | Kiểm tra | Kết quả |
|---|---|---|
| Hạ tầng | `/health/ready` (database, redis, ai_service) | Đạt |
| Auth | Request ẩn danh bị 401; register, login, `/auth/me` | Đạt |
| Gói | Free, giới hạn 30 phút, đã dùng 0 | Đạt |
| Pipeline | Upload, tới `ready`, summary và index `ready` | Đạt |
| Nội dung | 19 transcript segment, tóm tắt 3 ý chính, action item có người phụ trách | Đạt |
| Quota | Ghi nhận 1.1 phút đã dùng, còn 28.9 phút | Đạt |
| Trợ lý | Hỏi đáp SSE có `citation`, trả lời đúng người và hạn chót | Đạt |
| Gating Free | Trợ lý không tạo `proposal`/`tool_start`; export docx/srt trả 402; tạo artifact trả 402 `PLAN_FEATURE_REQUIRED` | Đạt |
| Export | txt, json tải được | Đạt |
| Audio | Signed stream URL + Range trả 206 | Đạt |
| Cách ly | User khác đọc meeting trả 403, không lộ trong danh sách | Đạt |

## 3. Test UI E2E (trình duyệt tích hợp, `localhost:3100`)

Không có skill "testing automation" trong `/Users/plxg/.agents/skills`, nên UI được điều khiển bằng built-in browser (click, gõ, đọc DOM, network, console). Upload file dùng `DataTransfer` để gán file vào `input[type=file]`. Thu âm trực tiếp dùng `getUserMedia` giả phát file test qua `MediaStreamDestination`.

| # | Kịch bản | Kết quả |
|---|---|---|
| U01 | Đăng ký qua UI, tự vào dashboard, badge "Gói Miễn Phí 0/30 phút" | Đạt |
| U02 | Upload mp3 qua dialog, tự điền tiêu đề, chuyển sang trang meeting, trạng thái tự cập nhật tới "Đã Xong" không cần reload | Đạt |
| U03 | Transcript, waveform, timeline người nói, tóm tắt, điểm chính, việc cần làm | Đạt |
| U04 | Trợ lý: câu hỏi gợi ý và câu hỏi gõ tay, có citation `[S01]` và thẻ nguồn | Đạt |
| U05 | Sửa nội dung một đoạn transcript, lưu thành công | Đạt |
| U06 | Đổi tên người nói, áp dụng cho cả 19 đoạn | Đạt |
| U07 | Lịch sử thay đổi: hiển thị change set, "Hoàn tác" khôi phục `SPEAKER_00`, tạo revision #4 | Đạt |
| U08 | Banner "Tóm tắt đã cũ" sau khi sửa, bấm "Tạo lại" sinh tóm tắt mới | Đạt |
| U09 | Export Free: docx bị chặn và có thông báo lỗi | Đạt (xem F06) |
| U10 | Chia sẻ: tạo link chỉ xem; mở bằng khách chưa đăng nhập: không có nút sửa/xóa/đổi tên/chia sẻ, hỏi đáp hoạt động | Đạt |
| U11 | Đăng xuất về `/login?next=...`; sai mật khẩu hiện lỗi; đăng nhập lại thấy dữ liệu cũ | Đạt |
| U12 | Tìm kiếm trong danh sách meeting | Đạt (xem F10) |
| U13 | Thu âm trực tiếp: bắt đầu, tạm dừng, tiếp tục, dừng; WebM/Opus 28.4 giây được xử lý tới `ready` | Đạt |
| U14 | Vượt quota (tạm hạ giới hạn còn 1 phút): upload bị chặn, dialog hiện lỗi | Đạt (xem F06) |
| U15 | Bảng giá | Lỗi lúc chạy đầu (F01, F02, F03), đạt sau khi sửa |
| U16 | Responsive mobile 375px | Lỗi nhẹ lúc chạy đầu (F08), đạt sau khi sửa |

Console: chỉ có 402 (export docx bị chặn, đúng thiết kế) và 401 (sai mật khẩu, khách chưa đăng nhập). Không có exception JavaScript. Log backend, worker, ai-service sạch lỗi sau khi stack chạy ổn định.

## 4. Lỗi và phát hiện

| ID | Mức | Phát hiện | Gợi ý xử lý |
|---|---|---|---|
| F01 (đã sửa) | Cao | `PricingModal` được render bên trong header có `backdrop-blur`, nên `fixed inset-0` bị tính theo header cao 64px. Modal bị cắt phần trên, nút "Đóng" nằm ở `y=-242` ngoài màn hình, phím Escape không đóng được: người dùng không đóng được modal và không thấy tên gói, giá. Cần kiểm tra `VietQRModal` cùng cơ chế. | Render modal bằng `createPortal(document.body)`, thêm đóng bằng Escape và click nền |
| F02 (đã sửa) | Trung bình | Gói Business có `total_duration_limit_minutes = 0` (không giới hạn) nhưng `PricingModal` và `QuotaBadge` chỉ coi `> 10000` / `>= 10000` là không giới hạn, nên hiện "0 phút ghi âm / tháng". | Coi `0` là không giới hạn ở cả hai component |
| F03 (đã sửa) | Trung bình | `PricingModal` ghi cứng "Xuất Word (.docx), SRT, VTT, JSON" cho mọi gói, kể cả Free (API chỉ cho txt/json). Không nêu công cụ trợ lý (khác biệt chính của gói trả phí). | Sinh danh sách tính năng từ `features` của `/plans` |
| F04 (đã sửa) | Trung bình | Trợ lý gói Free, khi bị yêu cầu "đổi tên SPEAKER_00 thành Anh Nam", trả lời như đã làm xong ("Tên SPEAKER_00 đã được đổi...") trong khi transcript không đổi. Prompt hỏi đáp thuần không cấm khẳng định đã thực hiện thao tác. | Bổ sung chỉ dẫn: không có quyền sửa; nêu rõ gói Free không gồm chỉnh sửa bởi trợ lý |
| F05 (đã sửa) | Cao (Docker) | `minio/minio:latest` trong `docker-compose.yml` và `docker-compose.prod.yml` không còn pull được (Docker Hub và `quay.io/minio/minio` đều trả từ chối). `docker compose up` sẽ lỗi ngay ở bước MinIO. | Ghim image còn tồn tại hoặc đổi sang S3 server khác (RustFS, SeaweedFS, Garage); cập nhật runbook |
| F06 (đã xử lý) | Thấp | Nhiều thông báo lỗi từ backend hiện tiếng Anh trong UI tiếng Việt: "Incorrect email or password.", "Export format 'docx' is not included...", "Monthly recording quota exhausted...". | Map `error.code` sang chuỗi tiếng Việt ở frontend |
| F07 (đã xử lý) | Thấp | Nút "Xuất Biên Bản" liệt kê đủ 5 định dạng cho Free và không đánh dấu định dạng bị khóa; dropdown giữ nguyên lỗi và không đóng khi nhấn Escape. | Khóa/đánh dấu định dạng theo plan; đóng bằng Escape |
| F08 (đã xử lý) | Thấp | Mobile 375px: badge quota xuống 5 dòng và tràn khỏi header; menu "Cuộc Họp & Dự Án", "Thu Âm Trực Tiếp" và nút Đăng xuất biến mất; nhãn `SPEAKER_00` đè lên các khối trong timeline. | Thêm menu mobile, rút gọn badge |
| F09 (đã xử lý) | Thấp | Badge quota ở header không cập nhật sau khi xử lý xong (vẫn 0/30 tới khi reload, đúng là 1/30). | Invalidate query `my-subscription` khi meeting chuyển `ready` |
| F10 (đã xử lý) | Thấp | Tìm không ra kết quả vẫn hiện trạng thái rỗng "Chưa có cuộc họp" kèm nút Tải Lên. | Thêm thông điệp "Không tìm thấy cuộc họp phù hợp" |
| F11 (đã xử lý) | Thấp | Panel "Việc cần làm" chỉ đọc, API có PATCH action item nhưng UI không cho đánh dấu hoàn thành. Nhãn "Đang Ghi Âm" vẫn đỏ khi đang tạm dừng. Khách xem link chia sẻ vẫn thấy nút "Lịch sử thay đổi". | Quyết định theo yêu cầu sản phẩm |
| F12 (đã xử lý) | Ghi nhận | Chất lượng ASR trên giọng TTS còn lỗi ("PDF" thành "tờ DS"); không phải lỗi ứng dụng. Khách hàng thật cần kiểm tra lại với giọng người. | Dùng audio thật trong UAT |

Điều chưa kiểm tra: tính năng công cụ trợ lý (proposal, duyệt, artifact docx) vì chỉ chạy gói Free; luồng thanh toán SePay (bỏ qua theo yêu cầu); phân tách nhiều người nói (TTS chỉ có một giọng); thu âm bằng micro thật.

## 5. Dọn dẹp và chạy lại

```bash
scripts/dev-local.sh down
docker --context orbstack rm -f mva_e2e_minio
```

Chạy lại từ đầu:

```bash
MINIO_ROOT_USER=minioadmin MINIO_ROOT_PASSWORD=minioadmin docker --context orbstack compose -p mvatest up -d minio
scripts/dev-local.sh up
psql -h 127.0.0.1 -p 55432 -U postgres -d meeting_dev -c "update plan_configs set total_duration_limit_minutes = 30 where slug = 'free'"
.venv/bin/python scripts/e2e_api_pipeline.py --audio /tmp/mva_e2e/meeting.mp3
```

Dọn MinIO: `docker --context orbstack compose -p mvatest down -v`.

## 6. Kết quả sửa F01 đến F05 (2026-12-02)

| ID | Thay đổi | Xác minh |
|---|---|---|
| F01 | Thêm `frontend/src/components/ui/ModalPortal.tsx` (render vào `document.body`, Escape đóng modal trên cùng). `PricingModal` và `VietQRModal` dùng portal, đóng khi bấm nền, có `role="dialog"` và `aria-labelledby` | Trình duyệt: modal căn giữa viewport, thấy nút Đóng; Escape và bấm nền đóng được; mở VietQR từ bảng giá thì Escape đóng VietQR trước, bảng giá sau |
| F02 | `isUnlimitedMinutes` trong `frontend/src/lib/plan-display.ts` coi `0` là không giới hạn; dùng ở `QuotaBadge` và bảng giá | Trình duyệt: gói Doanh Nghiệp hiện "Không giới hạn thời lượng họp"; test `plan-display.test.ts` |
| F03 | `describePlanFeatures` sinh danh sách tính năng từ `plan.features`; dữ liệu dự phòng khớp dạng API và gói `business` thay `unlimited` | Trình duyệt: Free hiện "Xuất TXT, JSON"; gói trả phí hiện công cụ trợ lý và Diarization |
| F04 | `SYSTEM_PROMPT_RAG` có quy tắc chỉ đọc; thêm `READ_ONLY_ANSWER` và `is_read_only_answer` trong `ai-service/app/core/messages.py`, câu này được tính là grounded | `pytest tests/test_rag_generator.py` 19 đạt; LLM thật trả đúng câu chỉ đọc cho cả câu gây lỗi ban đầu (UI) lẫn bước E2E API, transcript không đổi |
| F05 | Cả hai file compose dùng `docker.io/bitnamilegacy/minio:2025.7.23-debian-12-r5`, bỏ `command`, volume gắn `/bitnami/minio/data`, thêm healthcheck | `docker compose up -d minio` lên `healthy` (OrbStack); API E2E 17/17 đạt trên MinIO chạy từ compose |

Phát hiện thêm khi kiểm tra compose: `docker-compose.prod.yml` có khóa `volumes:` rỗng ở `ai-service` (còn sót sau khi bỏ volume `meeting_storage`) làm `docker compose config` lỗi "volumes must be a list". Đã xóa; cả hai file compose hiện qua `docker compose config`.

Lưu ý: image bitnamilegacy là bản đã lưu trữ, không nhận vá bảo mật; runbook EC2 ghi cách chuyển quyền volume cũ và khuyến nghị chuyển S3 server còn được bảo trì. Trên mobile 375px, bảng giá vẫn bị cắt mép phải do header tràn ngang (F08, chưa sửa).

## 7. Kết quả sửa F06 đến F12 (2026-12-02)

| ID | Thay đổi | Xác minh |
|---|---|---|
| F06 | `frontend/src/lib/error-messages.ts` ánh xạ mã lỗi backend sang tiếng Việt; `getErrorMessage` dùng ánh xạ này, mã lạ giữ nguyên thông báo backend | Trình duyệt: sai mật khẩu hiện "Email hoặc mật khẩu không đúng."; test `error-messages.test.ts` |
| F07 | `ExportDropdown` khóa định dạng ngoài gói (gắn nhãn "Gói trả phí", vô hiệu hóa) dựa trên `GET /plans`; khách dùng gói Free; thêm `hooks/useDismiss.ts` để Escape và bấm ra ngoài đóng menu | Trình duyệt: Free khóa docx, srt, vtt; Escape đóng menu; test `allowedExportFormats` |
| F08 | Header tự xuống dòng ở màn hẹp (từ 1024px trở lên vẫn một hàng), logo thu gọn, badge quota gọn, nút Đăng xuất chỉ còn biểu tượng, thêm hàng điều hướng cho mobile; timeline đưa nhãn người nói ra chú giải phía trên thay vì đè lên các đoạn | Trình duyệt 375px: không còn tràn ngang, bảng giá nằm gọn trong màn hình; 1024px: header một hàng cao 65px |
| F09 | `useMeeting` làm mới truy vấn gói và quota khi cuộc họp chuyển sang `ready` (`queryKeys.subscriptions`) | Trình duyệt: badge đổi từ 2/30 sang 3/30 ngay khi "Đã Xong", không cần tải lại |
| F10 | Trang danh sách có trạng thái "Không tìm thấy cuộc họp phù hợp" kèm nút "Xóa bộ lọc" khi lọc không ra kết quả | Trình duyệt: tìm chuỗi không tồn tại, bấm xóa bộ lọc thì danh sách trở lại |
| F11 | Người có quyền sửa bấm chip trạng thái để đánh dấu việc cần làm xong hoặc chưa xong (`PATCH .../action-items/{id}`); badge thu âm hiện "Đang Tạm Dừng" màu hổ phách khi tạm dừng; nút "Lịch sử thay đổi" ẩn với khách chỉ xem | Trình duyệt và DB: chuyển `completed` và quay lại `pending`; khách chỉ xem không thấy nút lịch sử, nút sửa, nút chuyển trạng thái; khách quyền sửa thấy đủ |
| F12 | Không cần sửa mã: lỗi nhận dạng trên giọng TTS không phải lỗi ứng dụng | Dùng audio người thật trong UAT |

Kiểm tra: `pnpm typecheck`, `pnpm lint` sạch; `pnpm test` 33 đạt (thêm test cho `error-messages`, `allowedExportFormats`).

Phát hiện thêm, chưa sửa: upload thất bại vì hết quota vẫn để lại một cuộc họp trạng thái "Nháp" (độ dài 00:00) trong danh sách. Các hộp thoại khác (chia sẻ, đổi tên người nói, tải lên) chưa có đóng bằng Escape như `ModalPortal`.
