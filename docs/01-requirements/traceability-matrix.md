# MA TRẬN TRUY VẾT YÊU CẦU (RTM)

| Thuộc tính | Giá trị |
|---|---|
| Phiên bản | 3.2 — 18/11/2026, đối chiếu commit `60b46f6` cộng thay đổi Đợt 1 chưa commit |
| Chuẩn | ISO/IEC/IEEE 29148:2018 mục 5.2.8 (truy vết hai chiều), ISO/IEC/IEEE 29119-3 |
| Nguồn | [srs.md](srs.md), [use-cases.md](use-cases.md), [test-cases-functional.md](../05-testing/test-cases-functional.md), [test-cases-agent-rag.md](../05-testing/test-cases-agent-rag.md), [uat-ui-test-cases.md](../05-testing/uat-ui-test-cases.md) |

## 1. Quy ước

| Cột | Ý nghĩa |
|---|---|
| Trạng thái | Như SRS: `Implemented`, `Partial (API)`, `Partial`, `Defect`, `Planned` |
| Test tự động | Test case có test tự động hiện có (ID trong tài liệu test case; tên file test ghi trong tài liệu đó) |
| Test cần viết | Test case đã đặc tả nhưng cột Tự động hóa là `TODO` |
| UAT | Kịch bản giao diện |
| Phủ | `Full`: mọi tiêu chí trong yêu cầu có test tự động đạt; `Partial`: còn tiêu chí chỉ kiểm thủ công hoặc chưa có test; `None`: chưa có test; `Fail`: có test case nhưng hành vi hiện tại sai |

Viết tắt đường dẫn implementation: `BE` = `backend-api/app`, `AI` = `ai-service/app`, `FE` = `frontend/src`.

## 2. Use case → yêu cầu

| Use case | Yêu cầu chức năng | Yêu cầu phi chức năng chính |
|---|---|---|
| UC-01 Xác thực | FR-AUTH-01..08 | NFR-SEC-05, NFR-SEC-09 |
| UC-02 Dự án | FR-PROJ-01..05 | NFR-SEC-08 |
| UC-03 Upload và xử lý | FR-MTG-01, FR-MTG-03, FR-AUD-01..07, FR-AI-01..08, FR-PROC-01..04, FR-PROC-06, FR-PLAN-06 | NFR-PERF-03, NFR-PERF-05, NFR-REL-07..09, NFR-AIQ-01..02 |
| UC-04 Transcript Studio | FR-TR-01..09, FR-REV-01..02 | NFR-REL-08 |
| UC-05 Tóm tắt | FR-SUM-01..07 | NFR-AIQ-09, NFR-REL-06 |
| UC-06 Trợ lý | FR-RAG-01..09, FR-AGENT-01..03, FR-AGENT-06..09, FR-AGENT-11..12 | NFR-PERF-02, NFR-PERF-06, NFR-SEC-13, NFR-AIQ-03..08, NFR-AIQ-10 |
| UC-07 Xuất biên bản | FR-EXP-01..02 | — |
| UC-08 Chia sẻ | FR-SHARE-01..05 | NFR-SEC-08 |
| UC-09 Gói và quota | FR-PLAN-01..02, FR-PLAN-06..07 | — |
| UC-10 Thanh toán | FR-PLAN-03..05, FR-PLAN-08 | NFR-SEC-03, NFR-SEC-06 |
| UC-11 Lịch sử và hoàn tác | FR-REV-01..04, FR-AGENT-04 | — |
| UC-12 Tài liệu | FR-AGENT-05, FR-AGENT-10 | — |
| UC-13 Giám sát vận hành | FR-OPS-01..04 | NFR-REL-01..05, NFR-OBS-01..04 |
| UC-S01 Ghi âm | FR-REC-01..03 | NFR-SEC-04 |
| UC-S02 Hồ sơ | FR-USER-01..02 | — |
| UC-S03 Tìm/lọc meeting | FR-MTG-01 | NFR-PERF-01 |
| UC-S04 Phát lại theo timeline | FR-TR-05, FR-AUD-04, FR-RAG-04 | — |
| UC-S05 Theo dõi xử lý | FR-PROC-06 | NFR-USE-02 |
| UC-S06 Đăng xuất | FR-AUTH-06 | — |
| UC-S07 Đổi tên/xóa meeting | FR-MTG-02 | — |
| UC-S08 Dựng lại chỉ mục | FR-PROC-05 | — |

## 3. Yêu cầu chức năng → implementation → test

### 3.1. Xác thực, hồ sơ, dự án, meeting

| Yêu cầu | UC | Implementation | Test tự động | Test cần viết | UAT | Trạng thái | Phủ |
|---|---|---|---|---|---|---|---|
| FR-AUTH-01 | UC-01 | `BE/services/auth_service.py`, `BE/api/v1/endpoints/auth.py`, `FE/app/(auth)/register` | TC-AUTH-01 | TC-AUTH-02..04, TC-SEC-12 | UAT-AUTH-01, 02 | Implemented | Partial |
| FR-AUTH-02 | UC-01 | `auth_service.py`, `FE/app/(auth)/login` | TC-AUTH-05 | TC-AUTH-06, 07 | UAT-AUTH-03, 04 | Implemented | Partial |
| FR-AUTH-03 | UC-01 | `auth_service.py`, `models/refresh_token.py` | TC-AUTH-08 | — | — | Implemented | Full |
| FR-AUTH-04 | UC-01 | `api/deps.py` | TC-AUTH-11 | TC-AUTH-12, 13 | UAT-AUTH-05 | Implemented | Partial |
| FR-AUTH-05 | UC-01 | `FE/lib/api/client.ts` | — | Playwright UAT-AUTH-06 | UAT-AUTH-06 | Implemented | None |
| FR-AUTH-06 | UC-S06 | `FE/components/layout/AppHeader.tsx`, `FE/lib/auth-context.tsx` | — | Playwright UAT-AUTH-07 | UAT-AUTH-07 | Implemented | Partial |
| FR-AUTH-07 | UC-01 | `core/security.py`, `api/deps.py` | TC-AUTH-09, 10 | — | — | Implemented | Full |
| FR-AUTH-08 | UC-01 | `FE/components/layout/AppShell.tsx`, `FE/lib/auth-redirect.ts` | `frontend/tests/auth-redirect.test.ts` | Playwright UAT-AUTH-05 | UAT-AUTH-05 | Implemented | Partial |
| FR-USER-01 | UC-S02 | `services/user_service.py`, `FE/app/settings/profile` | — | TC-USER-01, 02 | UAT-PRF-01 | Partial | None |
| FR-USER-02 | UC-S02 | `user_service.py` | TC-USER-03 | TC-USER-04 | UAT-PRF-02, 03 | Implemented | Partial |
| FR-PROJ-01 | UC-02 | `services/project_service.py`, `FE/components/project/ProjectSelector.tsx` | TC-PROJ-02 | TC-PROJ-01, 03 | UAT-PROJ-01 | Partial | Partial |
| FR-PROJ-02 | UC-02 | `project_service.py` | — | TC-PROJ-04, 05 | UAT-PROJ-04 | Partial (API) | None |
| FR-PROJ-03 | UC-02 | `project_service.py` | — | TC-PROJ-06, 07 | UAT-PROJ-04 | Partial (API) | None |
| FR-PROJ-04 | UC-02 | `project_service.py`, `access_policy.py` | TC-PROJ-08 | — | UAT-PROJ-03 | Implemented | Full |
| FR-PROJ-05 | UC-02 | `project_service.py`, `ProjectSelector.tsx` | TC-PROJ-09 | — | UAT-PROJ-02 | Implemented | Full |
| FR-MTG-01 | UC-03, UC-S03 | `services/meeting_service.py`, `FE/app/page.tsx` | TC-MTG-01 | TC-MTG-02..04 | UAT-DASH-01..03 | Implemented | Partial |
| FR-MTG-02 | UC-S07 | `meeting_service.py` | TC-MTG-05 (xóa) | TC-MTG-05 (đổi tên) | UAT-DASH-05 | Partial (API) | Partial |
| FR-MTG-03 | UC-03 | `endpoints/meetings.py` | — | TC-MTG-06 | UAT-ERR-02, 03 | Implemented | None |

### 3.2. Audio, xử lý nền

| Yêu cầu | UC | Implementation | Test tự động | Test cần viết | UAT | Trạng thái | Phủ |
|---|---|---|---|---|---|---|---|
| FR-AUD-01 | UC-03 | `services/audio_service.py`, `audio_validation.py` | TC-AUD-01, 02, 04 | TC-AUD-03 | UAT-UPL-01, 02 | Implemented | Partial |
| FR-AUD-02 | UC-03 | `audio_service.py` | TC-AUD-08, 09 | — | — | Implemented | Full |
| FR-AUD-03 | UC-03 | `audio_service.py`, `storage_service.py`, `processing/jobs.py` | TC-AUD-01, 06, 07 | — | — | Implemented | Full |
| FR-AUD-04 | UC-S04 | `core/signed_urls.py`, `endpoints/audio.py` | TC-AUD-11 | TC-AUD-12 | UAT-TR-01 | Implemented | Partial |
| FR-AUD-05 | UC-03 | `audio_service.py`, `nginx/nginx.conf` | TC-AUD-05 | — | — | Implemented | Full |
| FR-AUD-06 | UC-03 | `services/audio_probe.py`, `processing/pipeline.py` | TC-AUD-14..16, TC-PROC-08 | — | — | Implemented | Full |
| FR-AUD-07 | UC-03 | `endpoints/audio.py` | — | TC-AUD-13 | — | Implemented | None |
| FR-AI-01 | UC-03 | `clients/ai_service_client.py`, `AI/routers/audio.py` | TC-PROC-02, 20 | — | — | Implemented | Full |
| FR-AI-02 | UC-03 | `processing/pipeline.py`, `workers/tasks.py` | TC-PROC-02, 06 | — | — | Implemented | Full |
| FR-AI-03 | UC-03 | `AI/pipelines/gladia.py` | TC-PROC-20 | — | UAT-UPL-03 | Implemented | Full |
| FR-AI-04 | UC-03 | `processing/pipeline.py` | TC-PROC-01 | — | — | Implemented | Full |
| FR-AI-05 | UC-03, UC-09 | `billing/quota_service.py` | TC-PROC-01, TC-PLAN-04 | — | — | Implemented | Full |
| FR-AI-06 | UC-03 | `pipeline.py`, `gladia.py` | TC-PROC-03, 07 | — | UAT-UPL-04 | Implemented | Full |
| FR-AI-07 | UC-03 | `AI/core/config.py`, `AI/pipelines/fake.py` | TC-PROC-12 | TC-PROC-13 | UAT-UPL-06 | Implemented | Partial |
| FR-AI-08 | UC-06 | `AI/routers/embeddings.py`, `AI/rag/embeddings.py` | RET-07 | — | — | Implemented | Full |
| FR-PROC-01 | UC-03 | `processing/state.py` | TC-PROC-01 | TC-PROC-14 | UAT-DASH-04 | Implemented | Partial |
| FR-PROC-02 | UC-03 | `endpoints/audio.py` (`reprocess`) | TC-PROC-15 | — | UAT-UPL-04 | Implemented | Full |
| FR-PROC-03 | UC-03 | `processing/outbox.py`, `workers/celery_app.py` | TC-PROC-16, 17 | — | — | Implemented | Full |
| FR-PROC-04 | UC-03 | `processing/jobs.py`, `pipeline.py` | TC-PROC-04, 05, 11, 18 | — | — | Implemented | Full |
| FR-PROC-05 | UC-S08 | `endpoints/processing.py` | TC-PROC-19 | — | — | Partial (API) | Full |
| FR-PROC-06 | UC-S05 | `FE/hooks/useMeeting.ts` | — | Playwright UAT-DASH-04 | UAT-DASH-04 | Implemented | None |
| FR-REC-01 | UC-S01 | `FE/app/live/page.tsx` | — | — | UAT-LIVE-01, 02 | Implemented | Partial (thủ công) |
| FR-REC-02 | UC-S01 | `FE/app/live/page.tsx` | — | — | UAT-LIVE-01 | Implemented | Partial (thủ công) |
| FR-REC-03 | UC-S01 | — | — | — | — | Planned | None |

### 3.3. Transcript, phiên bản, tóm tắt

| Yêu cầu | UC | Implementation | Test tự động | Test cần viết | UAT | Trạng thái | Phủ |
|---|---|---|---|---|---|---|---|
| FR-TR-01 | UC-04 | `services/transcript_service.py` | TC-TR-01 | — | UAT-TR-01 | Implemented | Full |
| FR-TR-02 | UC-04 | `transcript_editor.py`, `endpoints/transcripts.py`, `FE/components/meeting/TranscriptFeed.tsx` | TC-TR-02, 05, 15 | — | UAT-TR-02, 08 | Implemented | Full |
| FR-TR-03 | UC-04 | `transcript_ops.py` | TC-TR-03 | — | UAT-TR-03 | Implemented | Full |
| FR-TR-04 | UC-04 | `transcript_ops.py` | TC-TR-04 | — | UAT-TR-04 | Implemented | Full |
| FR-TR-05 | UC-S04 | `FE/components/meeting/SpeakerTimeline.tsx`, `TranscriptFeed.tsx` | — | — | UAT-TR-01, UAT-AST-02 | Implemented | Partial (thủ công) |
| FR-TR-06 | UC-04 | `event_bus.py`, `processing/handlers.py` | TC-TR-14 | — | UAT-TR-05 | Implemented | Full |
| FR-TR-07 | UC-04 | `transcript_ops.py` (`TranscriptPlanner`), `transcript_editor.py` | TC-TR-06..12 | TC-TR-13 | — | Partial (API) | Partial |
| FR-TR-08 | UC-04 | `FE/hooks/useTranscriptOperations.ts`, `FE/lib/transcript-revision.ts`, `endpoints/transcripts.py` | TC-TR-16 | Playwright UAT-TR-07 | UAT-TR-07 | Implemented | Partial |
| FR-TR-09 | UC-04 | `TranscriptFeed.tsx` | — | — | UAT-TR-06 | Implemented | Partial (thủ công) |
| FR-REV-01 | UC-11 | `transcript_editor.py`, `models/transcript_revision.py` | TC-REV-01 | — | UAT-HIST-01 | Implemented | Full |
| FR-REV-02 | UC-04, UC-11 | `transcript_editor.py` | TC-REV-02, 03 | — | — | Implemented | Full |
| FR-REV-03 | UC-11 | `transcript_editor.py`, `FE/components/meeting/ChangeHistoryDrawer.tsx` | TC-REV-04, 05 | — | UAT-HIST-02, 03 | Implemented | Full |
| FR-REV-04 | UC-11 | `endpoints/transcripts.py` | TC-REV-06, 07 | — | UAT-HIST-01 | Implemented | Full |
| FR-SUM-01 | UC-05 | `processing/pipeline.py`, `AI/rag/generator.py` | TC-PROC-09, TC-SUM-07 | — | UAT-SUM-05 | Implemented | Full |
| FR-SUM-02 | UC-05 | `services/summary_service.py` | TC-SUM-04 | — | — | Implemented | Full |
| FR-SUM-03 | UC-05 | `summary_service.py`, `FE/components/meeting/SummaryPanel.tsx` | — | TC-SUM-01 | UAT-SUM-01 | Implemented | None |
| FR-SUM-04 | UC-05 | `summary_service.py` | — | TC-SUM-02, 03 | UAT-SUM-03 | Partial (API) | None |
| FR-SUM-05 | UC-05 | `endpoints/processing.py`, `SummaryPanel.tsx` | TC-SUM-05 | TC-SUM-06 | UAT-SUM-02 | Implemented | Partial |
| FR-SUM-06 | UC-05 | `agent_actions.py` (`action_item_ops`) | AGT-67 | — | UAT-SUM-04 | Partial | Partial |
| FR-SUM-07 | UC-05 | `AI/rag/generator.py` | TC-SUM-08 | TC-SUM-09 | — | Partial | Partial |

### 3.4. RAG, trợ lý, tài liệu

| Yêu cầu | UC | Implementation | Test tự động | Test cần viết | UAT | Trạng thái | Phủ |
|---|---|---|---|---|---|---|---|
| FR-RAG-01 | UC-06 | `services/chat_service.py`, `models/agent.py` | TC-RAG-02, AGT-09, AGT-40 | — | UAT-AST-13 | Implemented | Full |
| FR-RAG-02 | UC-06 | `services/retrieval_service.py` | RET-01..04 | RET-08 | — | Implemented | Partial |
| FR-RAG-03 | UC-06 | `chat_service.py`, `AI/routers/rag.py` | TC-RAG-01, 06, 07, RET-05 | TC-RAG-09 | UAT-AST-01 | Implemented | Partial |
| FR-RAG-04 | UC-06 | `FE/components/meeting/AssistantPane.tsx` | — | Playwright UAT-AST-02 | UAT-AST-02 | Implemented | None |
| FR-RAG-05 | UC-06 | `retrieval_service.py`, `models/transcript_chunk.py`, `services/chunking.py` | RET-04, RET-06, TC-PROC-10 | — | — | Implemented | Full |
| FR-RAG-06 | UC-06, UC-09 | `chat_service.py`, `billing/plan_service.py` | TC-RAG-05 | — | UAT-AST-12 | Implemented | Full |
| FR-RAG-07 | UC-06 | `AI/rag/generator.py`, `AI/core/messages.py`, `AI/agent/runner.py` | AGT-02, RAG-G02, RAG-G06, TC-RAG-08, RAG-G07 | — | UAT-AST-03 | Implemented | Full |
| FR-RAG-08 | UC-06 | `chat_service.py` | TC-RAG-03, 04, AGT-45 | — | UAT-AST-14 | Implemented | Full |
| FR-RAG-09 | UC-06 | — | — | RET-09 | — | Planned (EV-12) | None |
| FR-EXP-01 | UC-07 | `services/export/` | TC-EXP-02, 03, 05 | — | UAT-EXP-01..03 | Implemented | Full |
| FR-EXP-02 | UC-07 | `export/service.py`, `billing/plan_service.py` | TC-EXP-01 | TC-EXP-04 | UAT-EXP-04 | Implemented | Partial |
| FR-SHARE-01 | UC-08 | `BE/services/share_link_service.py`, `BE/models/share_link.py`, `FE/components/meeting/ShareDialog.tsx` | TC-SHR-01, 02, 03, 06, 10 | — | UAT-SHR-01, 05 | Implemented | Full |
| FR-SHARE-02 | UC-08 | `api/deps.py`, `FE/lib/share-token.tsx` | TC-SHR-04 | — | UAT-SHR-02, 06 | Implemented | Full |
| FR-SHARE-03 | UC-08 | `services/access_policy.py` | TC-SHR-05, TC-ACL-01..03 | TC-ACL-04 | UAT-SHR-02..04 | Implemented | Partial |
| FR-SHARE-04 | UC-08 | `BE/services/share_link_service.py`, `BE/services/access_policy.py` | TC-SHR-08, 09 | — | — | Partial (API) | Partial |
| FR-SHARE-05 | UC-08 | `FE/lib/api/client.ts`, `nginx/nginx.conf` | — | TC-SHR-07 | — | Planned (EV-05) | None |
| FR-PLAN-01 | UC-09 | `billing/plan_service.py`, `FE/components/billing/PricingModal.tsx` | TC-PLAN-01 | — | UAT-BIL-01 | Implemented | Full |
| FR-PLAN-02 | UC-09 | `billing/subscription_service.py`, `QuotaBadge.tsx` | — | TC-PLAN-02 | UAT-BIL-01 | Implemented | None |
| FR-PLAN-03 | UC-10 | `billing/payment_service.py`, `VietQRModal.tsx` | TC-PAY-01, 02 | — | UAT-BIL-02, 03 | Implemented | Full |
| FR-PLAN-04 | UC-10 | `payment_service.py` | TC-PAY-03 | — | UAT-BIL-05 | Implemented | Full |
| FR-PLAN-05 | UC-10 | `payment_service.py` | TC-PAY-01, 06, 10 | — | UAT-BIL-04 | Implemented | Full |
| FR-PLAN-06 | UC-03, UC-09 | `audio_service.py`, `quota_service.py` | TC-AUD-10 | — | UAT-UPL-05 | Implemented | Full |
| FR-PLAN-07 | UC-09 | `subscription_service.py` | TC-PLAN-03, 05 | — | UAT-BIL-04 | Implemented | Full |
| FR-PLAN-08 | UC-10 | `payment_service.py` | TC-PAY-04, 05, 07, 08, 09 | TC-PAY-11 | — | Implemented | Full |
| FR-AGENT-01 | UC-06 | `BE/services/agent_tools.py`, `endpoints/internal_agent.py`, `AI/agent/tools.py` | AGT-01, 04, 20..23, 54 | — | UAT-AST-01 | Implemented | Full |
| FR-AGENT-02 | UC-06 | `services/agent_actions.py`, `AI/agent/tools.py` | AGT-03, 24..26, 55, 56 | — | UAT-AST-04 | Implemented | Full |
| FR-AGENT-03 | UC-06 | `agent_actions.py`, `FE/components/meeting/ProposalCard.tsx` | AGT-60, 62..66 | — | UAT-AST-05, 07..09 | Implemented | Full |
| FR-AGENT-04 | UC-11 | `transcript_editor.py`, `ChangeHistoryDrawer.tsx`, `FE/components/ui/UndoToast.tsx` | AGT-61 | — | UAT-AST-06 | Implemented | Full |
| FR-AGENT-05 | UC-12 | `services/artifact_service.py`, `export/markdown_docx.py`, `ArtifactsPanel.tsx` | TC-ART-01..04, AGT-27, AGT-47 | TC-ART-05 | UAT-AST-10, UAT-ART-01, 02 | Implemented | Partial |
| FR-AGENT-06 | UC-06 | `api/internal_deps.py`, `core/security.py`, `AI/agent/backend_client.py` | AGT-08, 30, 33, 34, 50..53 | — | — | Implemented | Full |
| FR-AGENT-07 | UC-06 | `services/assistant_service.py`, `AI/agent/runner.py`, `AI/routers/agent.py`, `FE/lib/assistant-events.ts` | AGT-01, 06, 07, 40..42, 71 | — | UAT-AST-01, 14 | Implemented | Full |
| FR-AGENT-08 | UC-06 | `assistant_service.py`, `plan_service.py` | AGT-43, 44, 57 | — | UAT-AST-11, UAT-SHR-03 | Implemented | Full |
| FR-AGENT-09 | UC-06 | `endpoints/assistant.py` | AGT-70 | — | — | Implemented | Full |
| FR-AGENT-10 | UC-12 | `endpoints/assistant.py` (`POST artifacts`) | TC-ART-01 | — | — | Partial (API) | Full |
| FR-AGENT-11 | UC-06 | `AI/agent/graph.py` | — | AGT-12, AEV-21 | — | Planned (EV-03) | None |
| FR-AGENT-12 | UC-06 | `AI/agent/tools.py` | — | AGT-13 | — | Defect (EV-04) | Fail |
| FR-OPS-01 | UC-13 | `BE/main.py`, `AI/main.py` | TC-OPS-01, 05 | TC-OPS-06 | — | Partial | Partial |
| FR-OPS-02 | UC-13 | `api/error_handlers.py` | TC-OPS-02 | — | — | Implemented | Full |
| FR-OPS-03 | UC-13 | `scripts/export_openapi.py` | TC-OPS-03 | — | — | Implemented | Full |
| FR-OPS-04 | — | `legacy_router` trong 6 file endpoint | TC-ACL-03 | — | — | Partial | Partial |

## 4. Yêu cầu phi chức năng → test

| Yêu cầu | Test case | Loại | Trạng thái | Phủ |
|---|---|---|---|---|
| NFR-PERF-01 | TC-PERF-01 | k6 | Chưa đo | None |
| NFR-PERF-02 | TC-PERF-02 | Script SSE | Chưa đo | None |
| NFR-PERF-03 | TC-PERF-03 | Log job | Chưa đo | None |
| NFR-PERF-04 | TC-PERF-04, RET-10 | Benchmark | Chưa đo | None |
| NFR-PERF-05 | TC-AUD-05, TC-PERF-05 | Tự động + thủ công | Đạt | Partial |
| NFR-PERF-06 | TC-PERF-06 | k6 | Chưa đạt (EV-09) | Fail |
| NFR-SEC-01 | TC-SEC-09 | gitleaks | Chưa có trong CI | None |
| NFR-SEC-02 | TC-SEC-10 | nmap | Đạt (theo cấu hình) | Partial |
| NFR-SEC-03 | TC-PAY-04 | Tự động | Đạt | Full |
| NFR-SEC-04 | UAT-LIVE-01 | UAT | Đạt | Partial |
| NFR-SEC-05 | — | — | Chưa đạt | None |
| NFR-SEC-06 | TC-SEC-01, TC-SEC-02, UAT-BIL-03 | Tự động | Đạt (EV-16) | Full |
| NFR-SEC-07 | TC-SEC-03, TC-PROC-21 | Tự động | Đạt | Full |
| NFR-SEC-08 | TC-ACL-01..04, TC-TR-15, AGT-52, AGT-58 | Tự động | Đạt | Full |
| NFR-SEC-09 | TC-SEC-04, 05 | Tự động | Chưa đạt (EV-06) | Fail |
| NFR-SEC-10 | TC-SEC-06, TC-AUTH-14 | pip-audit, pnpm audit, tự động | Đạt cục bộ (EV-08); CI chưa chạy | Partial |
| NFR-SEC-11 | TC-SEC-07 | Thủ công | Chưa đạt (EV-10) | Fail |
| NFR-SEC-12 | TC-SEC-08, 11 | Thủ công | Một phần | Partial |
| NFR-SEC-13 | AGT-10, 11, 22, 46, INJ-01..12, UAT-AST-15 | Tự động + red team | Đạt với agent giả lập | Partial |
| NFR-REL-01 | TC-OPS-04 | Thủ công | Đạt | Partial |
| NFR-REL-02 | TC-OPS-04, TC-REL-03 | Thủ công | Đạt | Partial |
| NFR-REL-03 | TC-OPS-10 | CI | Đạt | Full |
| NFR-REL-04 | Inspection `docker-compose.prod.yml` | I | Đạt | Full |
| NFR-REL-05 | TC-REL-04 | Thủ công | Chưa đạt | None |
| NFR-REL-06 | TC-PROC-03, TC-SUM-07, TC-RAG-03, TC-RAG-08, RAG-G07 | Tự động | Đạt (EV-01) | Full |
| NFR-REL-07 | TC-PROC-17, TC-REL-02 | Tự động + thủ công | Đạt | Full |
| NFR-REL-08 | TC-REL-01 | Tự động | Chưa đạt (EV-02) | Fail |
| NFR-REL-09 | TC-REL-05 | Tự động | Chưa đạt (EV-17) | Fail |
| NFR-MNT-01..06 | TC-MNT-01..05 | CI | Một phần | Partial |
| NFR-USE-01..04 | UAT-ERR-01, UAT-DASH-04, UAT-AST-05, UAT-A11Y-01, 02 | UAT | Chưa chạy | None |
| NFR-CMP-01 | UAT-ERR-04, 05 | UAT | Chưa chạy | None |
| NFR-CMP-02 | Inspection Dockerfile/CI | I | Đạt (EV-08) | Partial |
| NFR-PRT-01 | TC-OPS-04 | Thủ công | Đạt | Partial |
| NFR-CMP-03 | AGT-35 | Tự động | Một phần (EV-11) | Partial |
| NFR-AIQ-01..02 | `docs/05-testing/benchmark` | A | Đã đo 09/12/2026 (WER đạt, DER đạt trên dữ liệu tổng hợp) | None |
| NFR-AIQ-03..06 | `docs/05-testing/benchmark` | A | Đã đo 09/12/2026 (AIQ-03, 06 đạt; AIQ-04, 05 chưa đạt) | None |
| NFR-AIQ-07 | AEV-01..21 | A | Chưa đo (EV-25) | None |
| NFR-AIQ-08 | INJ-01..12 | A | Chưa đo | None |
| NFR-AIQ-09 | UAT-SUM-01 | A | Chưa đo | None |
| NFR-AIQ-10 | AEV-21 | A | Chưa đo | None |
| NFR-OBS-01 | TC-OPS-08 | Tự động | Đạt (trừ SSE, EV-14) | Partial |
| NFR-OBS-02 | TC-OPS-09 | Tự động | Đạt | Full |
| NFR-OBS-03..04 | — | — | Chưa có | None |

## 5. Truy vết ngược: file test → yêu cầu

Dùng để biết sửa một file test ảnh hưởng yêu cầu nào.

| File test | Yêu cầu |
|---|---|
| `backend-api/tests/test_auth.py` | FR-AUTH-01, 02, 04 |
| `test_tokens.py` | FR-AUTH-03, 07, FR-USER-02, NFR-SEC-10 |
| `test_projects.py` | FR-PROJ-01, 04, 05, FR-MTG-01, 02 |
| `test_uploads.py` | FR-AUD-01..05, FR-PLAN-06, FR-PROC-02 |
| `test_audio_probe.py` | FR-AUD-06 |
| `test_processing.py` | FR-AI-01..07, FR-PROC-01, 04, FR-SUM-01, FR-RAG-05 |
| `test_outbox.py` | FR-PROC-03, NFR-REL-07 |
| `test_worker_container.py` | FR-PROC-04 |
| `test_ai_client.py` | FR-AI-01, NFR-OBS-01 |
| `test_transcript_ops.py` | FR-TR-03, 04, 07 |
| `test_transcript_editor.py` | FR-TR-06, FR-REV-01..04 |
| `test_transcript_api.py` | FR-TR-01, 02, 07, 08, FR-REV-02, 04, FR-PROC-05, FR-SUM-05 |
| `test_chat.py` | FR-RAG-01, 03, 07, 08 |
| `test_retrieval.py` | FR-RAG-02, 03, 05 |
| `test_chunking.py` | FR-RAG-05 |
| `test_assistant_turns.py` | FR-AGENT-02..08, FR-RAG-06, 08, FR-SHARE-03 |
| `test_agent_internal_api.py` | FR-AGENT-01, 02, 06, 08, FR-SHARE-03 |
| `test_agent_actions.py` | FR-AGENT-03, 04, 09, FR-SUM-02, 06 |
| `test_artifacts.py` | FR-AGENT-05, 08, 10 |
| `test_exports.py` | FR-EXP-01, 02 |
| `test_authorization.py` | FR-SHARE-01..03, FR-MTG-01..03, FR-OPS-04, NFR-SEC-08 |
| `test_share_links.py` | FR-SHARE-01, 04, NFR-SEC-08 |
| `test_billing.py` | FR-PLAN-01, 07, FR-AI-05, FR-PLAN-06 |
| `test_payments.py` | FR-PLAN-03..05, 08 |
| `test_payments_concurrency.py` | FR-PLAN-05, 08 |
| `test_config_and_errors.py` | NFR-SEC-06, FR-OPS-02 |
| `test_logging.py` | NFR-OBS-01 |
| `test_openapi_contract.py` | FR-OPS-03 |
| `test_health.py` | FR-OPS-01 |
| `ai-service/tests/test_agent_graph.py` | FR-AGENT-01, 02, 06, 07, FR-RAG-01, 07, NFR-SEC-13 |
| `test_agent_tools.py` | FR-AGENT-01, 02, 05, NFR-SEC-13 |
| `test_agent_router.py` | FR-AGENT-06, 07, FR-AI-06, NFR-CMP-03 |
| `test_rag_generator.py` | FR-RAG-03, 07, 08, FR-AI-06 |
| `test_summary_generator.py` | FR-SUM-01, 07 |
| `test_routers.py` | FR-AI-01, 03, 08, FR-SUM-01, FR-RAG-07, NFR-SEC-07 |
| `test_gladia_pipeline.py` | FR-AI-03, 06 |
| `test_llm_logging.py` | NFR-OBS-02 |
| `test_health.py` (ai) | FR-OPS-01 |
| `test_protocols_and_di.py` | NFR-CMP-03 |
| `frontend/tests/assistant-events.test.ts` | FR-AGENT-07 |
| `frontend/tests/proposal-edits.test.ts` | FR-AGENT-03 |
| `frontend/tests/transcript-revision.test.ts` | FR-TR-08 |
| `frontend/tests/auth-redirect.test.ts` | FR-AUTH-08 |

## 6. Tổng hợp độ phủ

| Nhóm | Số yêu cầu | Full | Partial | None | Fail |
|---|---|---|---|---|---|
| Chức năng (FR) | 102 | 56 | 30 | 15 | 1 |
| Phi chức năng (NFR, tính theo dòng mục 4) | 42 | 9 | 12 | 16 | 5 |

Sau Đợt 1 (18/11/2026) còn một yêu cầu chức năng `Fail` (FR-AGENT-12) và năm dòng NFR `Fail`, là đầu vào còn lại của [system-evaluation-2026-11-18.md](../07-improvement-plan/system-evaluation-2026-11-18.md).

## 7. Kiểm thử bắt buộc trước deploy

| Kiểm thử | Lệnh/Phương pháp | Tiêu chí |
|---|---|---|
| Backend (PostgreSQL) | `TEST_DATABASE_URL=... pytest tests -q` trong `backend-api` | 0 failed, 0 skipped |
| Migration | `alembic upgrade head && alembic check` | Không khác biệt |
| AI service | `AGENT_TEST_PG_URL=... pytest -q` trong `ai-service` | 0 failed |
| Lint/type | `ruff check .`; `mypy --strict` theo NFR-MNT-02 | exit 0 |
| Frontend | `npm run lint && npm run typecheck && npm test && npm run build` | exit 0 |
| E2E Playwright | `npx playwright test` (sau khi có, mục 4 của UAT) | 0 failed |
| Đánh giá AI | `evaluation/runners/*` (sau khi có) | Ngưỡng NFR-AIQ |
| Compose | `docker compose -f docker-compose.prod.yml config` và `ps` | Hợp lệ, healthy |
| UAT | [uat-ui-test-cases.md](../05-testing/uat-ui-test-cases.md) | 100% case `M` Ready đạt |
| Autotest UI (LLM chạy) | [ui-autotest](../05-testing/ui-autotest/README.md); truy vết `FR-UI-*`, `FR-*`, `NFR-*` tới ca ở [coverage.md](../05-testing/ui-autotest/coverage.md) | 100% ca ưu tiên H đạt, trừ ca gắn `KD:` |
