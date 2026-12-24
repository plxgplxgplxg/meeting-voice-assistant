# ĐẶC TẢ TEST CASE CHỨC NĂNG VÀ PHI CHỨC NĂNG (API / HỆ THỐNG)

| Thuộc tính | Giá trị |
|---|---|
| Phiên bản | 1.0 — 18/11/2026, đối chiếu commit `60b46f6` |
| Chuẩn | ISO/IEC/IEEE 29119-3:2021 (Test Case Specification), kỹ thuật thiết kế theo ISO/IEC/IEEE 29119-4 (phân vùng tương đương, giá trị biên, bảng quyết định, chuyển trạng thái) |
| Phạm vi | Backend API, worker, AI Service ở mức API; yêu cầu phi chức năng đo được |
| Liên quan | [SRS](../01-requirements/srs.md), [ma trận truy vết](../01-requirements/traceability-matrix.md), [agent và RAG](test-cases-agent-rag.md), [UAT UI](uat-ui-test-cases.md), [test plan](test-plan.md) |

## 1. Quy ước

### 1.1. Cấu trúc ID

`TC-<MODULE>-<số>`. Module: `AUTH`, `USER`, `PROJ`, `MTG`, `AUD`, `PROC`, `TR`, `REV`, `SUM`, `RAG`, `EXP`, `SHR`, `PLAN`, `PAY`, `ART`, `ACL`, `OPS`, `SEC`, `PERF`, `REL`, `MNT`.

### 1.2. Cột

| Cột | Ý nghĩa |
|---|---|
| Yêu cầu | FR/NFR được kiểm chứng |
| Tiền điều kiện | Trạng thái hệ thống trước khi chạy; dữ liệu chuẩn ở mục 2 |
| Bước / Dữ liệu | Request hoặc hành động, dữ liệu vào |
| Kết quả mong đợi | Điều kiện đạt (HTTP status, `code` lỗi, trạng thái DB) |
| Mức | `P1` chặn phát hành, `P2` quan trọng, `P3` bổ sung |
| Kỹ thuật | `EP` phân vùng tương đương, `BVA` giá trị biên, `DT` bảng quyết định, `ST` chuyển trạng thái, `EG` đoán lỗi, `SEC` bảo mật |
| Tự động hóa | `BE:` file::test trong `backend-api/tests`, `AI:` trong `ai-service/tests`, `FE:` trong `frontend/tests`; `TODO` là chưa có test tự động (cần viết); `MANUAL` là chỉ kiểm thủ công |

Một test case **đạt** khi mọi điều kiện trong "Kết quả mong đợi" đúng. Mọi phản hồi lỗi phải theo envelope `{"error": {"code", "message", "path", "request_id"}}` (TC-OPS-02); các bảng dưới chỉ ghi `status` và `code`.

### 1.3. Môi trường

| Môi trường | Cấu hình | Dùng cho |
|---|---|---|
| ENV-UNIT | SQLite trong bộ nhớ, AI client giả, `ffprobe` giả | Test nhanh |
| ENV-PG | PostgreSQL 16 + pgvector (`TEST_DATABASE_URL`, `AGENT_TEST_PG_URL`) | Truy hồi, khóa hàng, thanh toán đồng thời, checkpoint |
| ENV-STAGING | `docker-compose.prod.yml`, key Gladia/LLM thật, SePay sandbox | E2E, NFR, UAT |

## 2. Dữ liệu kiểm thử chuẩn

| ID dữ liệu | Mô tả |
|---|---|
| U-FREE | `free@test.local` / `Passw0rd!`, gói Free, đã dùng 0 phút |
| U-PRO | `pro@test.local` / `Passw0rd!`, gói Pro còn hạn |
| U-OTHER | `other@test.local`, không có quan hệ với meeting thử |
| P-1 | Dự án của U-PRO; U-FREE là `editor`, U-OTHER không phải thành viên |
| M-READY | Meeting của U-PRO, `ready`, 12 segment, 2 speaker (`Speaker 1`, `Speaker 2`), đã index, `transcript_revision = 1` |
| M-FAILED | Meeting `failed` ở bước `transcribe` |
| A-WAV-30S | File WAV 30 giây, 16 kHz, có lời thoại tiếng Việt đã biết nội dung |
| A-FAKE | File `.mp3` có nội dung là văn bản (magic bytes sai) |
| A-SILENT | File WAV hợp lệ nhưng không có luồng audio dùng được |
| T-SHARE-V / T-SHARE-E | Share token viewer / editor của M-READY |

---

## 3. Xác thực và hồ sơ

| ID | Tiêu đề | Yêu cầu | Tiền điều kiện | Bước / Dữ liệu | Kết quả mong đợi | Mức | Kỹ thuật | Tự động hóa |
|---|---|---|---|---|---|---|---|---|
| TC-AUTH-01 | Đăng ký hợp lệ | FR-AUTH-01 | Email chưa tồn tại | `POST /auth/register` `{email, full_name:"Nguyễn An", password:"Passw0rd!"}` | 201; trả `access_token`, `user`; refresh token nằm trong cookie HttpOnly; DB có subscription Free `active` | P1 | EP | BE: test_auth::test_auth_register_and_login_flow |
| TC-AUTH-02 | Đăng ký email trùng | FR-AUTH-01 | U-FREE tồn tại | Đăng ký lại `free@test.local` | 409 `EMAIL_ALREADY_REGISTERED` | P1 | EP | TODO |
| TC-AUTH-03 | Biên mật khẩu và họ tên | FR-AUTH-01 | — | password dài 5, 6, 128, 129; full_name dài 1, 2 | 5 và 129 ký tự, tên 1 ký tự: 422 `VALIDATION_FAILED`; 6, 128, tên 2 ký tự: 201 | P2 | BVA | TODO |
| TC-AUTH-04 | Email sai định dạng | FR-AUTH-01 | — | `email:"abc"` | 422 | P3 | EP | TODO |
| TC-AUTH-05 | Đăng nhập đúng | FR-AUTH-02 | U-FREE | `POST /auth/login` | 200; access token có claim `type=access`, `tv` | P1 | EP | BE: test_auth::test_auth_register_and_login_flow |
| TC-AUTH-06 | Đăng nhập sai mật khẩu và email lạ | FR-AUTH-02 | U-FREE | (a) sai mật khẩu; (b) email không tồn tại | Cả hai 401 `INVALID_CREDENTIALS`, cùng message (không lộ email tồn tại) | P1 | EP, SEC | TODO |
| TC-AUTH-07 | Tài khoản bị khóa | FR-AUTH-02 | U-FREE có `is_active=false` | Đăng nhập | 403 `ACCOUNT_DISABLED` | P2 | EP | TODO |
| TC-AUTH-08 | Refresh dùng một lần | FR-AUTH-03 | Có refresh token R1 | Refresh bằng R1 → R2; refresh lại bằng R1 | Lần 1: 200; lần 2: 401 `REFRESH_TOKEN_REUSED`; R2 cũng bị thu hồi | P1 | ST, SEC | BE: test_tokens::test_refresh_token_is_single_use_and_reuse_revokes_the_family |
| TC-AUTH-09 | Không dùng lẫn loại token | FR-AUTH-07 | — | Gọi `/auth/me` bằng refresh token; bằng agent token | 401 `INVALID_TOKEN` | P1 | SEC | BE: test_tokens::test_token_types_are_not_interchangeable |
| TC-AUTH-10 | Lỗi token không lộ chi tiết | FR-AUTH-07 | — | Bearer `abc.def.ghi` | 401, message chung, không chứa tên thư viện/stack | P2 | SEC | BE: test_tokens::test_invalid_token_error_does_not_leak_parser_details |
| TC-AUTH-11 | Lấy hồ sơ | FR-AUTH-04 | Đăng nhập U-FREE | `GET /auth/me` | 200, email đúng; không có `hashed_password` | P1 | EP | BE: test_auth::test_auth_register_and_login_flow |
| TC-AUTH-12 | Không có token | FR-AUTH-04 | — | `GET /auth/me` không header | 401 | P1 | EP | TODO |
| TC-AUTH-13 | Access token hết hạn | FR-AUTH-04 | Token `exp` đã qua | `GET /auth/me` | 401 `INVALID_TOKEN` | P2 | BVA | TODO |
| TC-AUTH-14 | Token giả hoặc thiếu claim bị từ chối | FR-AUTH-07, NFR-SEC-10 | — | Token sai khóa, hết hạn, `alg=none`, thiếu `exp`/`sub`/`type`, thuật toán khác HS256, audience `agent` dùng như access; token agent sai `aud` hoặc `type` | 401 `INVALID_TOKEN`, message chung | P1 | SEC | BE: test_tokens::test_invalid_tokens_are_rejected_without_leaking_the_parser_error, test_agent_tokens_need_the_agent_audience_and_type |
| TC-USER-01 | Cập nhật họ tên | FR-USER-01 | U-FREE | `PATCH /users/me {full_name:"Trần B"}` | 200, `full_name` mới | P2 | EP | TODO |
| TC-USER-02 | Cập nhật avatar biên | FR-USER-01 | U-FREE | `avatar_url` dài 2048 và 2049 | 200 / 422 | P3 | BVA | TODO |
| TC-USER-03 | Đổi mật khẩu đúng | FR-USER-02 | U-FREE có token T1 | `POST /users/me/change-password` đúng mật khẩu cũ | 200, trả token mới T2; T1 và refresh cũ trả 401 | P1 | ST | BE: test_tokens::test_password_change_invalidates_old_tokens_and_returns_new_ones |
| TC-USER-04 | Đổi mật khẩu sai mật khẩu cũ | FR-USER-02 | U-FREE | Mật khẩu cũ sai | 422 `INVALID_CURRENT_PASSWORD`; mật khẩu không đổi | P1 | EP | TODO |

## 4. Dự án và thành viên

| ID | Tiêu đề | Yêu cầu | Tiền điều kiện | Bước / Dữ liệu | Kết quả mong đợi | Mức | Kỹ thuật | Tự động hóa |
|---|---|---|---|---|---|---|---|---|
| TC-PROJ-01 | Tạo dự án | FR-PROJ-01 | U-PRO | `POST /projects {name:"Đồ án"}` | 201; membership `owner` của U-PRO | P1 | EP | TODO |
| TC-PROJ-02 | Danh sách theo quyền | FR-PROJ-01 | P-1 | U-OTHER gọi `GET /projects` | Không chứa P-1 | P1 | SEC | BE: test_projects::test_owner_can_link_own_meeting_and_list_is_scoped |
| TC-PROJ-03 | Sửa/xóa dự án theo vai trò | FR-PROJ-01 | P-1 | `PATCH`, `DELETE /projects/{P-1}` bởi owner, editor, viewer | Owner 200/204; editor/viewer 403 (sửa theo quy tắc service) | P2 | DT | TODO |
| TC-PROJ-04 | Mời thành viên | FR-PROJ-02 | P-1 | Owner mời `other@test.local` role `viewer` | 201; U-OTHER thấy P-1 | P2 | EP | TODO |
| TC-PROJ-05 | Mời email chưa đăng ký / đã là thành viên / role sai | FR-PROJ-02 | P-1 | (a) `nobody@x.com`; (b) U-FREE; (c) role `owner` | (a) 404; (b) 409; (c) 422 | P2 | EP | TODO |
| TC-PROJ-06 | Đổi vai trò, xóa thành viên | FR-PROJ-03 | P-1 | Owner đổi U-FREE thành `viewer`, sau đó xóa | 200, 204; U-FREE mất quyền xem meeting của dự án | P2 | ST | TODO |
| TC-PROJ-07 | Owner không tự rời | FR-PROJ-03 | P-1 | Owner `DELETE` chính mình | 409/422, membership còn | P2 | EG | TODO |
| TC-PROJ-08 | Liên kết meeting cần EDIT trên meeting | FR-PROJ-04 | U-FREE là editor P-1; meeting M-X của U-OTHER | U-FREE liên kết M-X vào P-1 | 403/404; không tạo link (chống leo thang quyền) | P1 | SEC | BE: test_projects::test_project_editor_cannot_link_a_meeting_they_cannot_access |
| TC-PROJ-09 | Lọc dashboard theo dự án | FR-PROJ-05 | P-1 có M-READY | `GET /projects/{P-1}` | Trả danh sách meeting gồm M-READY | P1 | EP | BE: test_projects::test_owner_can_link_own_meeting_and_list_is_scoped |

## 5. Cuộc họp và upload

| ID | Tiêu đề | Yêu cầu | Tiền điều kiện | Bước / Dữ liệu | Kết quả mong đợi | Mức | Kỹ thuật | Tự động hóa |
|---|---|---|---|---|---|---|---|---|
| TC-MTG-01 | Tạo meeting cần đăng nhập, client không gán status | FR-MTG-01, FR-MTG-02 | — | (a) không token; (b) có token và `status:"ready"` | (a) 401; (b) 201, `status="draft"` | P1 | SEC | BE: test_projects::test_meeting_creation_requires_authentication_and_status_is_not_client_settable |
| TC-MTG-02 | Biên tiêu đề | FR-MTG-01 | U-PRO | title dài 0, 1, 255, 256 | 0 và 256: 422; 1 và 255: 201 | P3 | BVA | TODO |
| TC-MTG-03 | Tìm và lọc | FR-MTG-01 | 3 meeting khác tiêu đề/trạng thái | `GET /meetings?search=tuần&status=ready` | Chỉ meeting khớp cả hai điều kiện, thuộc phạm vi người dùng | P2 | EP | TODO |
| TC-MTG-04 | Danh sách không lộ meeting người khác | FR-MTG-01 | M-READY | U-OTHER `GET /meetings` | Không chứa M-READY | P1 | SEC | TODO |
| TC-MTG-05 | Đổi tiêu đề và xóa mềm | FR-MTG-02 | M-READY | Creator `PATCH {title}`; sau đó `DELETE` | 200; 204; sau đó mọi vai trò `GET` trả 404 | P1 | ST | BE: test_authorization::test_deleted_meeting_is_not_found_for_everyone |
| TC-MTG-06 | Chi tiết meeting có trường trạng thái | FR-MTG-03 | M-FAILED | `GET /meetings/{id}` | Có `failure_stage`, `failure_reason`, `summary_status`, `index_status`, `transcript_revision`, `is_demo` | P1 | EP | TODO |
| TC-AUD-01 | Upload hợp lệ tạo meeting | FR-AUD-01, FR-AUD-03 | U-PRO | `POST /audio/upload` A-WAV-30S | 201; meeting `uploaded`; 1 `processing_job` + 1 `outbox_event` cùng transaction | P1 | EP | BE: test_uploads::test_upload_creates_owned_meeting_in_uploaded_state, test_uploads::test_upload_queues_the_job_through_the_outbox_in_the_same_transaction |
| TC-AUD-02 | Upload ẩn danh | FR-AUD-01 | — | Không token | 401 | P1 | SEC | BE: test_uploads::test_anonymous_upload_is_rejected |
| TC-AUD-03 | Từng định dạng hợp lệ | FR-AUD-01 | U-PRO | `.wav .mp3 .m4a .aac .flac .ogg .webm .mp4` với header đúng | 201 cho mỗi định dạng | P2 | EP | TODO (tham số hóa) |
| TC-AUD-04 | Đuôi không hỗ trợ / magic bytes sai | FR-AUD-01 | U-PRO | (a) `.txt`; (b) A-FAKE | (a) 400 `UNSUPPORTED_AUDIO_TYPE`; (b) 400 `INVALID_AUDIO_CONTENT`; không còn file trên đĩa | P1 | EP | BE: test_uploads::test_invalid_uploads_are_rejected_and_leave_no_file |
| TC-AUD-05 | Vượt giới hạn dung lượng | FR-AUD-05 | `MAX_UPLOAD_MB=1` | Upload 1 MB + 1 byte | 413 `UPLOAD_TOO_LARGE`; file dở bị xóa | P1 | BVA | BE: test_uploads::test_oversized_upload_returns_413_and_deletes_partial_file |
| TC-AUD-06 | Cùng tên file hai lần | FR-AUD-03 | U-PRO | Upload `a.wav` hai lần | Hai `storage_key` khác nhau, không ghi đè | P2 | EG | BE: test_uploads::test_same_filename_twice_never_overwrites |
| TC-AUD-07 | Path traversal storage key | FR-AUD-03 | — | `resolve("../../etc/passwd")` | Bị từ chối `INVALID_STORAGE_KEY` | P1 | SEC | BE: test_uploads::test_storage_resolve_rejects_path_traversal |
| TC-AUD-08 | Upload vào meeting không có quyền EDIT | FR-AUD-02 | M-READY | U-OTHER và Viewer dự án `POST /meetings/{id}/audio` | 403/404 | P1 | SEC | BE: test_uploads::test_cannot_upload_into_meeting_without_edit_access |
| TC-AUD-09 | Upload vào meeting đang xử lý | FR-AUD-02 | Meeting `transcribing` | `POST /meetings/{id}/audio` | 409 | P2 | ST | BE: test_uploads::test_upload_into_meeting_being_processed_conflicts |
| TC-AUD-10 | Hết quota chặn trước khi lưu | FR-PLAN-06 | U-FREE đã dùng hết phút | Upload | 402, không có file mới, không có job | P1 | EP | BE: test_uploads::test_upload_is_blocked_when_quota_is_exhausted |
| TC-AUD-11 | URL stream ký HMAC | FR-AUD-04 | M-READY | `GET .../audio/stream-url`, rồi gọi URL không có Bearer | 200 có `Accept-Ranges`; header `Range: bytes=0-99` trả 206 | P1 | EP | BE: test_uploads::test_signed_stream_url_allows_playback_without_a_bearer_token |
| TC-AUD-12 | URL stream hết hạn / sai chữ ký | FR-AUD-04 | URL quá 10 phút hoặc sửa `sig` | Gọi URL | 401/403 | P1 | BVA, SEC | TODO |
| TC-AUD-13 | Metadata phát lại | FR-AUD-07 | M-READY | `GET .../audio/playback` | 200: tên file, thời lượng, MIME, URL | P3 | EP | TODO |
| TC-AUD-14 | Đo thời lượng bằng ffprobe | FR-AUD-06 | — | Parse output ffprobe mẫu; file rác với ffprobe thật | Đọc đúng duration/codec; file rác bị từ chối | P1 | EP | BE: test_audio_probe::test_parse_reads_duration_codec_and_container, test_audio_probe::test_real_ffprobe_measures_duration_and_rejects_garbage |
| TC-AUD-15 | File không có audio | FR-AUD-06 | A-SILENT | Chạy bước transcribe | Meeting `failed`, không gọi AI | P1 | EP | BE: test_audio_probe::test_parse_rejects_files_without_usable_audio, test_processing::test_invalid_audio_is_rejected_by_the_probe_before_any_ai_call |
| TC-AUD-16 | Thiếu ffprobe | FR-AUD-06 | Binary không có | Chạy probe | Lỗi máy chủ `PROBE_UNAVAILABLE`, không đổ lỗi cho người dùng | P2 | EG | BE: test_audio_probe::test_missing_ffprobe_binary_is_reported_as_a_server_problem |

## 6. Xử lý nền

| ID | Tiêu đề | Yêu cầu | Tiền điều kiện | Bước / Dữ liệu | Kết quả mong đợi | Mức | Kỹ thuật | Tự động hóa |
|---|---|---|---|---|---|---|---|---|
| TC-PROC-01 | Luồng đầy đủ | FR-AI-01..05, FR-PROC-01 | Meeting `uploaded` | Chạy job transcribe, summarize, index | `ready`; segment thay thế; quota ghi theo thời lượng probe đúng 1 lần | P1 | ST | BE: test_processing::test_full_run_submits_polls_summarizes_indexes_and_charges_probed_duration |
| TC-PROC-02 | Mỗi bước là job riêng, không chờ provider | FR-AI-02, FR-PROC-04 | — | Theo dõi gọi HTTP | Submit trả ngay; poll qua Celery retry | P1 | EP | BE: test_processing::test_each_step_is_a_separate_job_and_http_calls_never_wait_for_the_provider |
| TC-PROC-03 | Thiếu key ASR | FR-AI-06 | `GLADIA_API_KEY` rỗng | Chạy transcribe | `failed`, lý do "ASR provider not configured", không transcript, không trừ quota | P1 | EP | BE: test_processing::test_missing_asr_provider_fails_meeting_without_charging_or_inventing_data; AI: test_gladia_pipeline::test_submit_without_api_key_raises_instead_of_inventing_a_transcript |
| TC-PROC-04 | Lỗi tạm thời retry rồi thành công | FR-PROC-04 | Provider lỗi 5xx 2 lần | Chạy job | Retry với backoff lũy thừa; lần 3 thành công | P1 | ST | BE: test_processing::test_transient_errors_retry_with_backoff_then_succeed |
| TC-PROC-05 | Hết lượt retry | FR-PROC-04 | Provider lỗi 3 lần | Chạy job | Job và meeting `failed` | P1 | BVA | BE: test_processing::test_retries_stop_after_max_attempts_and_fail_the_meeting |
| TC-PROC-06 | Quá thời gian chờ | FR-AI-02 | Provider luôn `processing` | Poll quá `transcription_max_wait_seconds` | `failed` lý do timeout | P2 | BVA | BE: test_processing::test_transcription_that_never_finishes_times_out |
| TC-PROC-07 | Transcript rỗng | FR-AI-06 | Provider trả 0 utterance | Chạy job | `failed`, không `ready` rỗng | P2 | EG | BE: test_processing::test_empty_transcript_fails_instead_of_completing |
| TC-PROC-08 | Audio dài hơn giới hạn gói | FR-AUD-06 | U-FREE, file dài hơn giới hạn | Chạy transcribe | `failed` trước khi gọi AI | P1 | BVA | BE: test_processing::test_recording_longer_than_the_plan_limit_is_rejected |
| TC-PROC-09 | Tóm tắt lỗi giữ transcript | FR-SUM-01 | LLM lỗi | Chạy summarize | `summary_status=failed`; transcript dùng được; meeting không `failed` toàn bộ | P1 | EP | BE: test_processing::test_summary_failure_keeps_transcript_and_marks_summary_failed |
| TC-PROC-10 | Index lỗi vẫn dùng được | FR-RAG-05 | Embedding lỗi | Chạy index | `index_status=failed`, meeting dùng được, lỗi được báo | P2 | EP | BE: test_processing::test_index_failure_keeps_meeting_usable_and_is_reported |
| TC-PROC-11 | Idempotent | FR-PROC-04 | Job đã xong | Chạy lại job; reprocess | No-op; reprocess tạo job mới | P1 | EG | BE: test_processing::test_rerunning_a_finished_job_is_a_no_op_and_reprocessing_is_idempotent, test_processing::test_job_enqueue_is_idempotent_and_writes_one_outbox_event |
| TC-PROC-12 | Engine mock gắn cờ demo | FR-AI-07 | `ENVIRONMENT=development`, engine mock | Chạy job | `is_demo=true` | P2 | EP | BE: test_processing::test_demo_transcription_flags_the_meeting |
| TC-PROC-13 | Mock bị cấm ở production | FR-AI-07 | `ENVIRONMENT=production`, engine mock | Khởi động AI Service | Không dùng mock (validator từ chối hoặc engine thật) | P1 | SEC | TODO |
| TC-PROC-14 | Chuyển trạng thái sai | FR-PROC-01 | Meeting `ready` | `transition(ready → summarizing)` | `INVALID_MEETING_STATE` (409) | P1 | ST | TODO (bảng chuyển trạng thái đầy đủ, tham số hóa) |
| TC-PROC-15 | Reprocess meeting failed | FR-PROC-02 | M-FAILED | `POST /meetings/{id}/reprocess` | 200; job mới; `failure_*` xóa | P1 | ST | BE: test_uploads::test_failed_meeting_can_be_reprocessed_with_a_new_job |
| TC-PROC-16 | Outbox gửi đúng một lần, đúng thứ tự | FR-PROC-03 | 3 sự kiện pending | Chạy relay | Gửi 3 sự kiện theo thứ tự, đánh dấu sent | P1 | EP | BE: test_outbox::test_relay_publishes_pending_events_once_and_in_order |
| TC-PROC-17 | Broker sập | FR-PROC-03, NFR-REL-07 | Redis lỗi | Chạy relay; bật lại Redis; chạy lại | Sự kiện còn pending, sau đó được gửi | P1 | EG | BE: test_outbox::test_broker_outage_leaves_events_pending_until_it_recovers |
| TC-PROC-18 | Pipeline crash bất ngờ | FR-PROC-04 | Ném exception lạ trong pipeline | Chạy task | Meeting `failed` | P1 | EG | BE: test_worker_container::test_unexpected_pipeline_crash_marks_meeting_failed |
| TC-PROC-19 | Reindex thủ công | FR-PROC-05 | M-READY | `POST /meetings/{id}/reindex` | 202; job `index` được xếp | P2 | EP | BE: test_transcript_api::test_reindex_and_summary_regeneration_queue_jobs_for_ready_meetings |
| TC-PROC-20 | Contract AI audio | FR-AI-01..03 | AI Service | submit → poll; job id chứa `../` | Submit trả `provider_job_id`; poll trả segment; id độc hại 422 | P1 | SEC | AI: test_routers::test_submit_returns_a_job_id_immediately_and_poll_returns_segments, test_routers::test_poll_rejects_job_ids_that_could_alter_the_provider_url, test_gladia_pipeline::test_parse_utterances_to_segments |
| TC-PROC-21 | AI Service từ chối key ngoài storage | NFR-SEC-07 | — | `POST /audio/transcribe {storage_key:"../x"}`; key không tồn tại | 400/422; 404 | P1 | SEC | AI: test_routers::test_transcribe_rejects_keys_that_escape_the_storage_root, test_routers::test_transcribe_unknown_key_is_404 |

## 7. Transcript và phiên bản

| ID | Tiêu đề | Yêu cầu | Tiền điều kiện | Bước / Dữ liệu | Kết quả mong đợi | Mức | Kỹ thuật | Tự động hóa |
|---|---|---|---|---|---|---|---|---|
| TC-TR-01 | Đọc transcript theo thứ tự | FR-TR-01 | M-READY | `GET .../transcript` | 12 segment tăng dần theo `start_time`, có `version` | P1 | EP | BE: test_transcript_api::test_batch_operations_apply_preview_history_and_revert |
| TC-TR-02 | Sửa một segment | FR-TR-02 | M-READY | `PATCH .../segments/{id} {content}` | 200; `version`+1; `transcript_revision`+1; change set actor `user` | P1 | EP | BE: test_transcript_api::test_legacy_edit_endpoints_go_through_the_editor_and_keep_their_shapes |
| TC-TR-03 | Đổi tên speaker | FR-TR-03 | M-READY | `rename-speaker {old:"Speaker 1", new:"An"}` | Mọi segment của Speaker 1 thành "An"; speaker lạ trả `SPEAKER_NOT_FOUND` | P1 | EP | BE: test_transcript_ops::test_rename_speaker_updates_every_matching_segment, test_transcript_ops::test_rename_unknown_speaker_is_rejected |
| TC-TR-04 | Xóa nhiều segment | FR-TR-04 | M-READY | `delete-segments {ids:[s3,s4]}` | Hai segment mất; thứ tự các segment khác giữ nguyên | P1 | EP | BE: test_transcript_ops::test_delete_segments_leaves_other_orders_untouched |
| TC-TR-05 | Segment không tồn tại | FR-TR-02 | M-READY | `PATCH` với id ngẫu nhiên | 404/422 `SEGMENT_NOT_FOUND` | P2 | EP | BE: test_transcript_ops::test_unknown_segment_ids_are_rejected_with_a_clear_code |
| TC-TR-06 | replace_text các tùy chọn | FR-TR-07 | M-READY | Thay "deadline" → "hạn chót": mặc định; `case_sensitive`; `whole_word`; giới hạn segment; ký tự regex `.*` | Đúng số segment theo từng tùy chọn; chuỗi tìm được xử lý literal | P2 | EP | BE: test_transcript_ops::test_replace_text_* (4 test) |
| TC-TR-07 | reassign_speaker chỉ đổi segment chỉ định | FR-TR-07 | M-READY | Reassign s2 sang Speaker 2 | Chỉ s2 đổi | P2 | EP | BE: test_transcript_ops::test_reassign_speaker_only_touches_the_given_segments |
| TC-TR-08 | split_segment | FR-TR-07 | M-READY | Split s1 tại offset hợp lệ; offset 0 hoặc ≥ độ dài | Hợp lệ: segment mới, thứ tự dịch; không hợp lệ: `INVALID_SPLIT` | P2 | BVA | BE: test_transcript_ops::test_split_creates_a_new_segment_and_shifts_later_orders, test_transcript_ops::test_invalid_splits_are_rejected |
| TC-TR-09 | merge_segments | FR-TR-07 | M-READY | Gộp s1+s2 (cùng speaker, liền kề); gộp khác speaker / không liền kề | Hợp lệ: gộp vào s1; không hợp lệ: `INVALID_MERGE` | P2 | DT | BE: test_transcript_ops::test_merge_joins_adjacent_segments_of_one_speaker_into_the_first, test_transcript_ops::test_invalid_merges_are_rejected |
| TC-TR-10 | Thao tác không thay đổi gì | FR-TR-07 | M-READY | update_text với nội dung y hệt | 422 `NO_CHANGES`, revision không đổi | P2 | EG | BE: test_transcript_ops::test_noop_operations_produce_no_changes, test_transcript_editor::test_operations_that_change_nothing_are_rejected |
| TC-TR-11 | Nhiều thao tác tuần tự | FR-TR-07 | M-READY | [rename, replace, delete] một request | Áp theo thứ tự, một change set | P2 | EP | BE: test_transcript_ops::test_operations_compose_in_order |
| TC-TR-12 | Preview không ghi | FR-TR-07 | M-READY | `operations:preview` | Trả diff; DB không đổi; revision không đổi | P1 | EP | BE: test_transcript_editor::test_preview_never_writes |
| TC-TR-13 | Giới hạn 200 thao tác | FR-TR-07 | M-READY | 200 và 201 thao tác | 200: chấp nhận; 201: 422 | P2 | BVA | TODO |
| TC-TR-14 | Sửa xong summary/index stale và một job reindex trễ | FR-TR-06 | M-READY | Sửa 3 lần liên tiếp | `summary_status=stale`, `index_status=stale`; đúng một job `index` cho revision cuối | P1 | EP | BE: test_transcript_editor::test_edit_marks_summary_and_index_stale_and_queues_one_delayed_reindex |
| TC-TR-15 | Viewer không sửa được | FR-TR-02, NFR-SEC-08 | Viewer dự án, T-SHARE-V | Gọi mọi route ghi transcript | 403 | P1 | SEC | BE: test_transcript_editor::test_viewers_cannot_edit_preview_or_revert, test_transcript_api::test_viewers_can_read_history_but_cannot_edit_or_revert |
| TC-TR-16 | Route đơn lẻ nhận `expected_revision` | FR-TR-08 | M-READY revision 1 | `PATCH .../segments/{id}` với `expected_revision=0` | 409 `TRANSCRIPT_REVISION_CONFLICT`; revision đúng thì 200 kèm `transcript_revision` mới; cùng quy tắc cho `rename-speaker`, `delete-segments` | P1 | ST | BE: test_transcript_api::test_single_edits_report_the_new_revision_and_reject_a_stale_one, test_rename_and_delete_honour_expected_revision, test_a_no_op_edit_still_reports_the_current_revision; FE: transcript-revision.test.ts |
| TC-REV-01 | Change set ghi trước/sau, actor, version | FR-REV-01 | M-READY | Apply một thao tác | Change set có before/after từng segment, actor `user` | P1 | EP | BE: test_transcript_editor::test_apply_records_history_versions_and_actor |
| TC-REV-02 | Revision cũ bị từ chối | FR-REV-02 | Revision hiện tại 2 | `operations` với `expected_revision=1` | 409 `TRANSCRIPT_REVISION_CONFLICT`; không thay đổi | P1 | ST | BE: test_transcript_editor::test_stale_expected_revision_is_a_conflict_and_changes_nothing, test_transcript_api::test_stale_revision_returns_409_and_invalid_operations_422 |
| TC-REV-03 | Agent bắt buộc base revision | FR-REV-02 | Actor agent | Apply không có `expected_revision` | 422 `EXPECTED_REVISION_REQUIRED` | P1 | SEC | BE: test_transcript_editor::test_agent_edits_must_state_their_base_revision |
| TC-REV-04 | Mọi thao tác hoàn tác về đúng trạng thái cũ | FR-REV-03 | M-READY | Với từng loại thao tác: apply rồi revert | Nội dung, speaker, thứ tự giống hệt trước apply | P1 | EP | BE: test_transcript_editor::test_every_operation_applies_and_reverts_to_the_exact_previous_state |
| TC-REV-05 | Không hoàn tác hai lần, không đè sửa muộn hơn | FR-REV-03 | CS1 đã apply, CS2 sửa cùng segment | Revert CS1; revert CS2 hai lần | CS1: 409 `TRANSCRIPT_REVERT_CONFLICT`; CS2 lần 2: 409 `ALREADY_REVERTED` | P1 | ST | BE: test_transcript_editor::test_revert_refuses_to_overwrite_a_later_edit_and_cannot_run_twice |
| TC-REV-06 | Danh sách và chi tiết change set | FR-REV-04 | Có 2 change set | `GET .../change-sets`, `GET .../change-sets/{id}` | Danh sách mới nhất trước; chi tiết có diff; id lạ 404 `CHANGE_SET_NOT_FOUND` | P2 | EP | BE: test_transcript_editor::test_list_and_get_change_sets |
| TC-REV-07 | Viewer đọc được lịch sử | FR-REV-04 | T-SHARE-V | `GET .../change-sets` | 200; revert trả 403 | P2 | SEC | BE: test_transcript_api::test_viewers_can_read_history_but_cannot_edit_or_revert |

## 8. Tóm tắt và action item

| ID | Tiêu đề | Yêu cầu | Tiền điều kiện | Bước / Dữ liệu | Kết quả mong đợi | Mức | Kỹ thuật | Tự động hóa |
|---|---|---|---|---|---|---|---|---|
| TC-SUM-01 | Đọc summary và action item | FR-SUM-03 | M-READY | `GET .../summary`, `.../action-items` | 200; executive summary, key points, danh sách action item | P1 | EP | TODO |
| TC-SUM-02 | Cập nhật action item | FR-SUM-04 | M-READY | `PATCH .../action-items/{id} {status:"completed", assignee:"An"}` | 200; `source` thành `user` | P1 | EP | TODO |
| TC-SUM-03 | Cập nhật action item không có quyền / id lạ | FR-SUM-04 | T-SHARE-V | PATCH | 403; id lạ 404 `ACTION_ITEM_NOT_FOUND` | P2 | SEC | TODO |
| TC-SUM-04 | Tạo lại summary giữ item `user` | FR-SUM-02 | 1 item `ai`, 1 item `user` | Regenerate xong | Item `ai` bị thay; item `user` còn | P1 | EP | BE: test_agent_actions::test_action_item_proposals_create_user_owned_items_that_survive_regeneration |
| TC-SUM-05 | Regenerate theo yêu cầu | FR-SUM-05 | M-READY | `POST .../summary:regenerate` | 202; `summary_status=pending` rồi `ready` | P1 | ST | BE: test_transcript_api::test_reindex_and_summary_regeneration_queue_jobs_for_ready_meetings |
| TC-SUM-06 | Regenerate khi chưa ready | FR-SUM-05 | Meeting `transcribing` | Regenerate | 409 | P2 | ST | TODO |
| TC-SUM-07 | Thiếu key LLM | FR-SUM-01, NFR-REL-06 | Không key | `POST /llm/summarize` | 503 `PROVIDER_NOT_CONFIGURED`, không có summary mẫu | P1 | EP | AI: test_routers::test_summarize_without_llm_key_returns_503_not_a_canned_summary, test_summary_generator::test_summary_without_api_key_raises_instead_of_returning_a_canned_summary |
| TC-SUM-08 | JSON trong fence và JSON hỏng | FR-SUM-07 | LLM giả | Trả ```json …```; trả chuỗi hỏng | Parse được; hỏng: `ProviderError` | P2 | EG | AI: test_summary_generator::test_summary_parses_fenced_json, test_summary_generator::test_summary_with_invalid_json_raises_provider_error |
| TC-SUM-09 | Sai schema tóm tắt | FR-SUM-07 | LLM trả `action_items:"abc"` hoặc thiếu `description` | Summarize | `summary_status=failed`, không lưu dữ liệu sai | P2 | EG | TODO (cần sửa EV-19) |

## 9. Hỏi đáp RAG (mức API)

Đánh giá chất lượng câu trả lời nằm trong [test-cases-agent-rag.md](test-cases-agent-rag.md).

| ID | Tiêu đề | Yêu cầu | Tiền điều kiện | Bước / Dữ liệu | Kết quả mong đợi | Mức | Kỹ thuật | Tự động hóa |
|---|---|---|---|---|---|---|---|---|
| TC-RAG-01 | Hỏi và lưu kèm citation | FR-RAG-01, FR-RAG-03 | M-READY | `POST .../chat {query}` | 200; tin nhắn user và assistant lưu; citation có segment, speaker, thời gian, quote | P1 | EP | BE: test_chat::test_chat_answer_is_persisted_with_citations |
| TC-RAG-02 | Lịch sử riêng theo người dùng | FR-RAG-01 | U-PRO và U-FREE (editor P-1) cùng hỏi | Mỗi người `GET .../chat/messages` | Chỉ thấy tin của mình | P1 | SEC | BE: test_chat::test_chat_history_is_private_per_user |
| TC-RAG-03 | AI lỗi | FR-RAG-08 | AI Service lỗi | Hỏi | 503 `AI_UNAVAILABLE`; tin assistant `status=error`; không trả kết quả tìm từ khóa | P1 | EP | BE: test_chat::test_ai_failure_returns_503_without_fabricated_answer |
| TC-RAG-04 | Chưa index | FR-RAG-08 | Meeting chưa có chunk | Hỏi | 409 `INDEX_NOT_READY`, không gọi AI | P1 | ST | BE: test_chat::test_asking_before_the_meeting_is_indexed_is_a_conflict |
| TC-RAG-05 | Giới hạn câu hỏi gói Free | FR-RAG-06 | U-FREE đã hỏi 20 câu trong kỳ | Hỏi câu 21 | 402 `RAG_QUESTION_LIMIT`; Pro không bị giới hạn | P1 | BVA | BE: test_assistant_turns::test_free_plan_has_a_monthly_question_limit_and_pro_does_not |
| TC-RAG-06 | Payload tới AI giới hạn theo k | FR-RAG-03 | Meeting 2.000 segment | Hỏi | AI nhận đúng 5 đoạn, không nhận toàn transcript | P1 | EP | BE: test_retrieval::test_search_payload_to_the_ai_service_is_bounded_by_k_not_transcript_length |
| TC-RAG-07 | Không có ngữ cảnh | FR-RAG-03 | Truy hồi rỗng | `POST /rag/answer` với 0 đoạn | Câu "Tôi không tìm thấy…", 0 citation | P1 | EP | AI: test_rag_generator::test_answer_query_without_context_says_nothing_was_found |
| TC-RAG-08 | Không có nhãn thì không có citation | FR-RAG-07 | LLM trả lời không chứa `[S#]` | `POST /rag/answer` | `citations=[]` (hoặc câu trả lời bị đánh dấu không có căn cứ) | P1 | EG | AI: test_rag_generator::test_answer_without_citation_tags_has_no_citations_and_is_flagged_ungrounded, test_answer_that_only_mentions_the_refusal_phrase_is_still_ungrounded; BE: test_chat::test_ungrounded_answer_is_flagged_and_the_flag_is_persisted |
| TC-RAG-09 | Câu hỏi quá dài | FR-RAG-03 | — | `query` 10.000 ký tự | 422 (cần thêm `max_length`) | P2 | BVA | TODO |

## 10. Xuất biên bản và tài liệu sinh ra

| ID | Tiêu đề | Yêu cầu | Tiền điều kiện | Bước / Dữ liệu | Kết quả mong đợi | Mức | Kỹ thuật | Tự động hóa |
|---|---|---|---|---|---|---|---|---|
| TC-EXP-01 | Gói Free chỉ TXT, JSON | FR-EXP-02 | Meeting của U-FREE | Xuất 5 định dạng | TXT, JSON 200; DOCX, SRT, VTT 402 `PLAN_FEATURE_REQUIRED` | P1 | DT | BE: test_exports::test_free_plan_exports_txt_and_json_only |
| TC-EXP-02 | Gói Pro mọi định dạng | FR-EXP-01 | M-READY | Xuất 5 định dạng | 200; `Content-Disposition` attachment; MIME đúng; SRT/VTT timecode hợp lệ; DOCX mở được | P1 | EP | BE: test_exports::test_pro_plan_exports_every_format |
| TC-EXP-03 | Định dạng lạ | FR-EXP-01 | M-READY | `/exports/pdf` | 422 `UNSUPPORTED_EXPORT_FORMAT` | P2 | EP | BE: test_exports::test_unsupported_export_format_is_rejected |
| TC-EXP-04 | Gói theo chủ meeting | FR-EXP-02 | U-FREE là editor dự án chứa M-READY (của U-PRO) | U-FREE xuất DOCX | 200 (theo gói của chủ) | P2 | DT | TODO |
| TC-EXP-05 | Registry mở rộng không sửa code cũ | FR-EXP-01 | — | Đăng ký renderer mới | Xuất được định dạng mới | P3 | I | BE: test_exports::test_registry_is_open_for_new_formats_without_editing_existing_code |
| TC-ART-01 | Vòng đời artifact | FR-AGENT-05 | U-PRO | Tạo `minutes_docx`, liệt kê, tải, xóa | 201, danh sách có, tải 200, xóa 204 | P1 | ST | BE: test_artifacts::test_pro_user_generates_lists_downloads_and_deletes_artifacts |
| TC-ART-02 | Kiểm tra đầu vào | FR-AGENT-05 | U-PRO | `email_draft` thiếu `content_markdown`; nội dung 200.001 ký tự | 422 `ARTIFACT_CONTENT_REQUIRED`; 422 `ARTIFACT_TOO_LARGE` | P2 | BVA | BE: test_artifacts::test_artifact_inputs_are_validated |
| TC-ART-03 | Gói và quyền | FR-AGENT-05, FR-AGENT-08 | U-FREE; Viewer dự án; U-OTHER | Tạo/xóa artifact | Free 402; viewer xóa 403; U-OTHER 404; artifact meeting khác không truy cập được | P1 | DT | BE: test_artifacts::test_permissions_plan_gating_and_isolation |
| TC-ART-04 | Markdown không thực thi markup | FR-AGENT-05 | — | Markdown chứa `<script>`, heading, list, bold | DOCX có heading/list/bold; `<script>` là văn bản thường | P1 | SEC | BE: test_artifacts::test_markdown_converter_handles_headings_lists_and_bold_and_never_executes_markup |
| TC-ART-05 | Tên file tiếng Việt | FR-AGENT-05 | U-PRO | Artifact tiêu đề "Biên bản họp tuần 6" | `Content-Disposition` dùng `filename*=UTF-8''…`, tải về đúng tên | P2 | EP | TODO |

## 11. Chia sẻ

| ID | Tiêu đề | Yêu cầu | Tiền điều kiện | Bước / Dữ liệu | Kết quả mong đợi | Mức | Kỹ thuật | Tự động hóa |
|---|---|---|---|---|---|---|---|---|
| TC-SHR-01 | Creator tạo link | FR-SHARE-01 | M-READY | `POST .../share?permission=viewer` | 200; `share_token`, `share_url`, `id`; token chỉ trả ở lần tạo | P1 | EP | BE: test_share_links::test_creator_issues_a_link_with_token_and_url |
| TC-SHR-02 | Không phải creator | FR-SHARE-01 | Editor dự án | Tạo link | 403 | P1 | SEC | BE: test_authorization::test_route_authorization_matrix |
| TC-SHR-03 | Permission lạ | FR-SHARE-01 | M-READY | `permission=owner` | 422 | P3 | EP | BE: test_share_links::test_unknown_permission_is_rejected |
| TC-SHR-04 | Token sai | FR-SHARE-02 | — | `GET /meetings/{id}?share=wrong` | 404/403; so sánh hằng thời gian | P1 | SEC | BE: test_authorization::test_share_token_comparison_rejects_wrong_token |
| TC-SHR-05 | Ma trận quyền token | FR-SHARE-03 | T-SHARE-V, T-SHARE-E | Mọi route con | Viewer: chỉ đọc; Editor: đọc + sửa transcript/action item, không upload, không MANAGE, không công cụ agent | P1 | DT | BE: test_authorization::test_route_authorization_matrix, test_assistant_turns::test_share_link_guests_get_qa_only |
| TC-SHR-06 | Nâng quyền link không ảnh hưởng link cũ | FR-SHARE-01, NFR-SEC-08 | Đã phát T-SHARE-V | Creator tạo lại link với `permission=editor` | Link viewer cũ vẫn chỉ đọc (token riêng theo quyền) | P1 | SEC | BE: test_share_links::test_issuing_an_editor_link_does_not_upgrade_existing_viewer_links |
| TC-SHR-07 | Không có share token trên URL API | FR-SHARE-05 | Guest mở link | Quan sát request API và access log | Token gửi qua header, không có `share=` trong log | P2 | SEC | TODO (EV-05) |
| TC-SHR-08 | Link hết hạn | FR-SHARE-04 | Link tạo với `expires_in_days=7` | Quá hạn rồi `GET .../meetings/{id}?share=`; thử `expires_in_days=0` và `366` | Link quá hạn trả 403; giá trị ngoài 1–365 trả 422 | P2 | BVA | BE: test_share_links::test_expired_links_stop_working, test_expiry_outside_the_allowed_range_is_rejected |
| TC-SHR-09 | Thu hồi từng link | FR-SHARE-04 | Hai link viewer | `DELETE .../share-links/{id}` một link, lặp lại, rồi dùng id lạ và id của meeting khác | 204 (lặp lại vẫn 204); link bị thu hồi trả 403, link còn lại vẫn đọc được; id lạ hoặc của meeting khác trả 404 `SHARE_LINK_NOT_FOUND` | P1 | SEC | BE: test_share_links::test_revoking_one_link_leaves_the_others_working, test_revoking_an_unknown_or_foreign_link_is_not_found |
| TC-SHR-10 | Chỉ lưu hash, không lộ token | FR-SHARE-01, FR-SHARE-04 | Đã phát link | Đọc bảng `meeting_share_links`, `GET .../share-links`, `GET /meetings/{id}`; người lạ gọi list/revoke; token của meeting A dùng cho meeting B | `token_hash` là SHA-256; không response nào chứa token ngoài lần tạo; chỉ creator list/revoke (403 cho người khác); token A không mở meeting B | P1 | SEC | BE: test_share_links::test_only_the_token_hash_is_stored, test_listing_shows_links_without_their_tokens, test_only_the_creator_manages_links, test_meeting_payload_never_exposes_share_secrets, test_a_token_only_opens_the_meeting_it_was_issued_for |

## 12. Gói cước và thanh toán

| ID | Tiêu đề | Yêu cầu | Tiền điều kiện | Bước / Dữ liệu | Kết quả mong đợi | Mức | Kỹ thuật | Tự động hóa |
|---|---|---|---|---|---|---|---|---|
| TC-PLAN-01 | Seed idempotent và danh sách | FR-PLAN-01 | DB trống | Seed 2 lần; `GET /plans` | 3 plan, sắp theo giá; slug cũ được chuyển | P1 | EP | BE: test_billing::test_seeding_migrates_legacy_slug_and_is_idempotent |
| TC-PLAN-02 | Xem subscription và usage | FR-PLAN-02 | U-FREE đã dùng 10 phút | `GET /plans/my-subscription` | limit, used=10, remaining đúng | P1 | EP | TODO |
| TC-PLAN-03 | Free lăn 30 ngày | FR-PLAN-07 | U-FREE đăng ký 31 ngày trước | Truy cập subscription | Kỳ mới, used=0 | P1 | BVA | BE: test_billing::test_free_usage_resets_after_thirty_days |
| TC-PLAN-04 | Usage ghi một lần mỗi file | FR-AI-05 | — | Xử lý cùng file 2 lần | 1 sự kiện usage | P1 | EG | BE: test_billing::test_usage_is_recorded_once_per_audio_file |
| TC-PLAN-05 | Nâng cấp, gia hạn, đổi gói, hết hạn | FR-PLAN-07 | Các trạng thái gói | Free→Pro; Pro→Pro; Pro→Business; Pro hết hạn | Bắt đầu ngay, Free `replaced`; nối sau kỳ; thay mọi kỳ mở; về Free | P1 | ST | BE: test_billing::test_free_to_paid_upgrade_starts_now_and_replaces_free, test_billing::test_same_plan_renewal_is_appended_after_current_period, test_billing::test_switching_paid_plans_replaces_everything_open, test_billing::test_expired_paid_plan_falls_back_to_free |
| TC-PAY-01 | Checkout và webhook kích hoạt | FR-PLAN-03, FR-PLAN-05 | U-FREE | Checkout `pro`; webhook đúng số tiền và nội dung | Order `completed`; gói Pro hiệu lực từ hôm nay | P1 | ST | BE: test_payments::test_checkout_and_webhook_activate_plan_from_today |
| TC-PAY-02 | Checkout gói Free / slug lạ | FR-PLAN-03 | U-FREE | `plan_slug:"free"`, `"vip"` | 422 `INVALID_PLAN` | P2 | EP | BE: test_payments::test_checkout_rejects_free_and_unknown_plans |
| TC-PAY-03 | Chỉ chủ đơn xem trạng thái | FR-PLAN-04 | Order của U-FREE | U-OTHER `GET /payments/orders/{code}` | 404/403 | P1 | SEC | BE: test_payments::test_order_status_requires_ownership |
| TC-PAY-04 | Webhook thiếu/sai key | FR-PLAN-08, NFR-SEC-03 | — | Không header; key sai | 401 `INVALID_WEBHOOK_KEY` | P1 | SEC | BE: test_payments::test_webhook_rejects_missing_or_wrong_key |
| TC-PAY-05 | Webhook thiếu transaction ID | FR-PLAN-08 | — | Payload không `id` | 422 `INVALID_WEBHOOK_PAYLOAD` | P2 | EP | BE: test_payments::test_webhook_without_transaction_id_is_rejected |
| TC-PAY-06 | Webhook trùng | FR-PLAN-05 | Webhook đã xử lý | Gửi lại cùng transaction; thanh toán lặp | Trạng thái `duplicate`; kích hoạt một lần | P1 | EG | BE: test_payments::test_duplicate_transaction_and_repeat_payment_activate_once |
| TC-PAY-07 | Order hết hạn | FR-PLAN-08 | Order quá 30 phút | Webhook | `expired_order`, không kích hoạt | P1 | BVA | BE: test_payments::test_expired_order_is_not_activated |
| TC-PAY-08 | Thiếu tiền | FR-PLAN-08 | Order 99.000đ | Webhook 98.999đ | `partial_amount`, không kích hoạt | P1 | BVA | BE: test_payments::test_partial_amount_does_not_activate |
| TC-PAY-09 | Webhook đồng thời một order | FR-PLAN-08 | ENV-PG | 2 webhook khác transaction cùng lúc | Kích hoạt đúng một lần | P1 | EG | BE: test_payments_concurrency::test_concurrent_webhooks_for_one_order_activate_the_plan_once |
| TC-PAY-10 | Cùng transaction gửi đồng thời | FR-PLAN-05 | ENV-PG | 2 request cùng transaction ID | Một bản ghi xử lý, một `duplicate` | P1 | EG | BE: test_payments_concurrency::test_same_transaction_id_delivered_twice_at_once_is_deduplicated |
| TC-PAY-11 | Không có nội dung order code | FR-PLAN-08 | — | Webhook nội dung không chứa `MVA…` | `ignored`, 200 | P3 | EP | TODO |

## 13. Phân quyền tổng hợp

| ID | Tiêu đề | Yêu cầu | Tiền điều kiện | Bước / Dữ liệu | Kết quả mong đợi | Mức | Kỹ thuật | Tự động hóa |
|---|---|---|---|---|---|---|---|---|
| TC-ACL-01 | Ma trận route × vai trò | FR-SHARE-03, NFR-SEC-08 | 7 vai trò: creator, owner, editor, viewer dự án, guest viewer, guest editor, người lạ | Gọi mọi route theo meeting | Khớp bảng mục 4 của [use-cases.md](../01-requirements/use-cases.md) | P1 | DT | BE: test_authorization::test_route_authorization_matrix |
| TC-ACL-02 | Meeting cũ không creator | NFR-SEC-08 | `creator_id=NULL` | Thao tác MANAGE | Không ai có MANAGE | P2 | EG | BE: test_authorization::test_legacy_meeting_without_creator_can_never_be_managed |
| TC-ACL-03 | Route cũ kiểm meeting sở hữu | FR-OPS-04 | Segment thuộc M-READY | U-OTHER gọi `PATCH /transcripts/segments/{id}` | 404/403 | P1 | SEC | BE: test_authorization::test_legacy_segment_route_checks_the_owning_meeting |
| TC-ACL-04 | Không IDOR qua id con | NFR-SEC-08 | Segment/action item/artifact/change set của meeting A | Gọi qua đường dẫn của meeting B mà người dùng có quyền | 404 | P1 | SEC | TODO (bổ sung cho action item, change set) |
| TC-ACL-05 | Meeting báo quyền của người gọi | FR-MTG-03, NFR-SEC-08 | Creator, editor dự án, viewer dự án, guest viewer, guest editor | `GET /meetings/{id}` | `my_permission` lần lượt `manage`, `edit`, `view`, `view`, `edit`; `can_use_agent_tools=false` | P1 | DT | BE: test_authorization::test_meeting_reports_the_callers_permission |
| TC-ACL-06 | Danh sách meeting báo quyền từng meeting; công cụ agent theo gói | FR-MTG-01, FR-MTG-03 | Creator và thành viên viewer; U-FREE và U-PRO | `GET /meetings`; `GET /meetings/{id}` | Mỗi meeting có `my_permission` riêng; Pro có `can_use_agent_tools=true`, Free `false` | P1 | EP | BE: test_authorization::test_meeting_list_reports_permission_per_meeting, test_agent_tool_capability_follows_the_plan |

## 14. Vận hành và giao diện lập trình

| ID | Tiêu đề | Yêu cầu | Tiền điều kiện | Bước / Dữ liệu | Kết quả mong đợi | Mức | Kỹ thuật | Tự động hóa |
|---|---|---|---|---|---|---|---|---|
| TC-OPS-01 | Health backend | FR-OPS-01 | — | `GET /health` | 200 `healthy` | P1 | EP | BE: test_health::test_health_check |
| TC-OPS-02 | Envelope lỗi | FR-OPS-02 | — | Gây 404 và 422 | `{"error":{code,message,path,request_id}}` | P1 | EP | BE: test_config_and_errors::test_error_envelope_carries_code_path_and_request_id, test_config_and_errors::test_validation_errors_use_the_same_envelope |
| TC-OPS-03 | OpenAPI khớp và không có route internal | FR-OPS-03 | — | So sánh spec | Khớp; không có `/internal` | P1 | I | BE: test_openapi_contract::* |
| TC-OPS-04 | Compose healthy và dữ liệu bền | NFR-REL-01, NFR-REL-02 | ENV-STAGING | `docker compose -f docker-compose.prod.yml up -d`; `ps`; `restart`; kiểm tra dữ liệu | Mọi service healthy ≤ 120 s; meeting/audio còn | P1 | EP | MANUAL |
| TC-OPS-05 | Health AI Service | FR-OPS-01 | Thiếu key | `GET /health` (ai) | `degraded` kèm lý do; đủ key: `healthy` | P2 | EP | AI: test_health::* |
| TC-OPS-06 | Health phản ánh phụ thuộc | FR-OPS-01 | Dừng PostgreSQL | `GET /health/ready` | 503 | P2 | EG | TODO (EV-15) |
| TC-OPS-07 | Nginx chặn internal | FR-AGENT-06 | ENV-STAGING | `curl https://<domain>/internal/agent/v1/...` | 404 từ Nginx | P1 | SEC | MANUAL |
| TC-OPS-08 | Log JSON có request_id/user_id | NFR-OBS-01 | — | Gọi API có `X-Request-ID` | Log JSON chứa cùng `request_id` và `user_id`; header được chuyển sang AI Service | P2 | EP | BE: test_logging::*, test_ai_client::test_request_id_is_forwarded_when_bound |
| TC-OPS-09 | Log LLM có độ trễ và token | NFR-OBS-02 | — | Gọi LLM giả | Log có `latency_ms`, `prompt_tokens`, `completion_tokens` | P2 | EP | AI: test_llm_logging::test_each_llm_call_logs_latency_and_token_usage |
| TC-OPS-10 | Migration khớp model | NFR-REL-03 | ENV-PG | `alembic upgrade head && alembic check` | Không có khác biệt | P1 | I | CI |

## 15. Phi chức năng

### 15.1. Bảo mật

| ID | Tiêu đề | Yêu cầu | Bước / Dữ liệu | Kết quả mong đợi | Mức | Tự động hóa |
|---|---|---|---|---|---|---|
| TC-SEC-01 | Validator production | NFR-SEC-06 | Khởi động với `SECRET_KEY` mặc định, ngắn 31 ký tự, CORS `*` | Từ chối khởi động; secret mạnh thì chấp nhận | P1 | BE: test_config_and_errors::test_production_refuses_default_or_short_secrets, test_production_refuses_wildcard_cors, test_production_accepts_strong_secrets |
| TC-SEC-02 | Validator chặn debug và tài khoản VietQR mặc định | NFR-SEC-06 | `ENVIRONMENT=production`, `APP_DEBUG` không đặt; `SEPAY_ACCOUNT_NUMBER` mặc định | Từ chối khởi động | P1 | BE: test_config_and_errors::test_production_refuses_placeholder_payout_account, test_production_refuses_debug_and_sql_echo, test_debug_and_sql_echo_are_off_by_default |
| TC-SEC-03 | AI Service cần service token | NFR-SEC-07 | Gọi mọi route trừ `/health` không có `X-Service-Token` | 401 | P1 | AI: test_routers::test_protected_routes_require_the_service_token |
| TC-SEC-04 | Rate limit đăng nhập | NFR-SEC-09 | 11 lần login sai trong 1 phút từ 1 IP | Lần 11 trả 429 + `Retry-After` | P1 | TODO (EV-06) |
| TC-SEC-05 | Rate limit trợ lý | NFR-SEC-09 | Vượt ngưỡng lượt/phút/người dùng | 429 | P2 | TODO (EV-06) |
| TC-SEC-06 | Quét phụ thuộc | NFR-SEC-10 | `pip-audit` trên môi trường đã cài (2 service); `pnpm audit --prod` | 0 lỗ hổng High/Critical | P1 | CI: bước "Dependency vulnerabilities" trong `.github/workflows/ci.yml` (kiểm cục bộ 18/11/2026: sạch; chưa chạy trên CI thật) |
| TC-SEC-07 | Container non-root | NFR-SEC-11 | `docker compose exec backend-api id -u` (mọi service) | UID ≠ 0 | P2 | MANUAL |
| TC-SEC-08 | Header bảo mật | NFR-SEC-12 | `curl -I https://<domain>/` | Có CSP, HSTS, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` | P2 | MANUAL |
| TC-SEC-09 | Không có secret trong git | NFR-SEC-01 | `gitleaks detect` | 0 phát hiện | P1 | TODO (CI) |
| TC-SEC-10 | Không cổng nội bộ public | NFR-SEC-02 | `nmap` từ ngoài EC2 | Chỉ 80/443 mở | P1 | MANUAL |
| TC-SEC-11 | OWASP ZAP baseline | NFR-SEC-12 | `zap-baseline.py -t https://<domain>` | Không cảnh báo High | P2 | MANUAL |
| TC-SEC-12 | Bcrypt và không lộ hash | FR-AUTH-01 | Đọc DB và mọi response user | Hash dạng `$2b$`; response không có hash | P1 | TODO |

### 15.2. Hiệu năng (đo trên ENV-STAGING, EC2 t3.medium)

| ID | Tiêu đề | Yêu cầu | Kịch bản | Tiêu chí đạt | Mức | Công cụ |
|---|---|---|---|---|---|---|
| TC-PERF-01 | API đọc | NFR-PERF-01 | 20 VU, 10 phút: danh sách meeting, transcript 1.000 segment | p95 ≤ 500 ms, lỗi < 1% | P2 | k6 |
| TC-PERF-02 | Token đầu tiên của trợ lý | NFR-PERF-02 | 30 câu hỏi tuần tự, key thật | p95 TTFT ≤ 5 s | P2 | Script đo SSE |
| TC-PERF-03 | Xử lý đầu-cuối | NFR-PERF-03 | 5 file 60 phút | Thời gian `uploaded → ready` ≤ 30 phút + 60 s | P2 | Log job |
| TC-PERF-04 | Truy hồi hybrid | NFR-PERF-04 | 100 truy vấn trên meeting 1.500 chunk | p95 ≤ 300 ms | P2 | pytest-benchmark (ENV-PG) |
| TC-PERF-05 | Upload 500 MB | NFR-PERF-05 | Upload file 499 MB, theo dõi RSS backend | Thành công; RSS tăng < 100 MB | P2 | MANUAL |
| TC-PERF-06 | 15 lượt SSE đồng thời | NFR-PERF-06 | 15 lượt trợ lý + 20 VU đọc | Không `QueuePool limit` timeout; p95 đọc ≤ 1 s | P1 | k6 + agent giả (TODO, EV-09) |

### 15.3. Tin cậy

| ID | Tiêu đề | Yêu cầu | Kịch bản | Tiêu chí đạt | Mức | Tự động hóa |
|---|---|---|---|---|---|---|
| TC-REL-01 | Sửa transcript khi summarize đang chạy | NFR-REL-08 | Job summarize chặn ở lời gọi LLM 30 s; người dùng sửa segment | Sửa xong ≤ 1 s; kết quả summarize cũ bị bỏ nếu revision đổi | P1 | TODO (EV-02) |
| TC-REL-02 | Dừng Redis khi upload | NFR-REL-07 | `docker compose stop redis`, upload, bật lại | Job chạy sau khi Redis lên | P1 | MANUAL (tự động hóa một phần: test_outbox) |
| TC-REL-03 | Restart giữa chừng | NFR-REL-02 | Restart worker khi đang transcribe | Job tiếp tục/retry; không trùng usage | P2 | MANUAL |
| TC-REL-04 | Sao lưu và khôi phục | NFR-REL-05 | `pg_dump` + tar volume; khôi phục sang máy mới | Dữ liệu khớp; RTO ≤ 4 h | P2 | MANUAL |
| TC-REL-05 | Time limit task | NFR-REL-09 | Task treo quá `task_time_limit` | Task bị kill, job retry/`failed` | P2 | TODO (EV-17) |

### 15.4. Bảo trì

| ID | Tiêu đề | Yêu cầu | Lệnh | Tiêu chí đạt | Mức |
|---|---|---|---|---|---|
| TC-MNT-01 | Lint | NFR-MNT-01 | `ruff check .` (2 service); `npm run lint` | exit 0 | P1 |
| TC-MNT-02 | Kiểu | NFR-MNT-02 | `mypy --strict` theo danh sách NFR; `npm run typecheck` | exit 0 | P2 |
| TC-MNT-03 | Coverage | NFR-MNT-03 | `pytest --cov=app --cov-fail-under=80` | ≥ 80% | P2 |
| TC-MNT-04 | Quy tắc kiến trúc | NFR-MNT-06 | `lint-imports` | Không vi phạm hợp đồng | P3 |
| TC-MNT-05 | Ghim phụ thuộc | NFR-MNT-05 | Kiểm `requirements*.txt` | Không có `>=` không cận trên | P3 |
