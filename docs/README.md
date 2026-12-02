# Documentation Map

## Authoritative — đồng bộ với code 17/11/2026

- `01-requirements/prd.md`
- `01-requirements/srs.md`
- `01-requirements/use-cases.md`
- `01-requirements/traceability-matrix.md`
- `03-architecture/system-architecture.md`
- `03-architecture/api-first-architecture.md`
- `03-architecture/sequence-diagrams.md`
- `03-architecture/security-threat-model.md`
- `04-design/api-communication-guide.md`
- `04-design/api-specification.yaml` (sinh từ ứng dụng bằng `backend-api/scripts/export_openapi.py`)
- `04-design/database-erd.md`
- `04-design/ui-ux-design-system.md`
- `05-testing/test-plan.md`
- `05-testing/test-cases-functional.md` — API/system and non-functional test cases (ISO/IEC/IEEE 29119-3).
- `05-testing/test-cases-agent-rag.md` — agent, retrieval, RAG evaluation and prompt-injection test cases.
- `05-testing/uat-ui-test-cases.md` — UAT scenarios on the web UI, Playwright plan, sign-off template.
- `05-testing/ui-autotest/` — UI autotest suite for an LLM runner: 296 cases in token-lean CSV, runbook, fixture seed (`scripts/ui_autotest_seed.py`), coverage report.
- `05-testing/evaluation-metrics.md`
- `05-testing/dataset-specification.md`
- `08-deployment/huong-dan-trien-khai-ec2-va-chay-end-to-end.md`

OpenAPI runtime `/openapi.json` (tắt ở production) và SQLAlchemy models vẫn là nguồn kỹ thuật cuối cùng nếu có sai khác.

## Improvement plan

- `07-improvement-plan/refactor-and-agent-roadmap.md` — audit findings, refactor phases, and Meeting Assistant agent design (target state).
- `07-improvement-plan/implementation-status.md` — what has been implemented from the roadmap, deviations, known gaps, and how to run every check.
- `07-improvement-plan/architecture-audit-2026-11.md` — architecture, SOLID, security, operations and folder-structure audit with prioritized fixes (P0/P1/P2).
- `07-improvement-plan/system-evaluation-2026-11-18.md` — full system evaluation (ISO/IEC 25010, agent and RAG review, structure review) and the work list EV-01..EV-31 for the fixing agent.
- `07-improvement-plan/e2e-readiness-fix-plan-2026-11-25.md` — E2E readiness fix list E2E-01..E2E-15 (retired Gemini model, Gemini 3 thought signatures, browser WebM duration, offline mock mode, health, Celery, E2E test harness) for the fixing agent.

## Research/historical

- `00-administrative/` — đề xuất đề tài, phiếu giao nhiệm vụ, kế hoạch, biên bản, báo cáo tiến độ và slide.
- `02-research-tech/` — khảo sát và đánh giá công nghệ (markdown). Notebook, dữ liệu đầu ra và audio thử nằm ở `research/asr-experiments/` tại gốc repo.
- `99-archive/` — tài liệu migration từ dự án techtack.
- `assets/diagrams/` — hình SVG dùng cho báo cáo tiến độ.

Các file trong `00-administrative`, `02-research-tech`, `99-archive`, báo cáo tiến độ và slide phản ánh quyết định/nghiên cứu ở thời điểm trước. Chúng có thể nhắc PhoWhisper, Pyannote, GPU hoặc live two-pass pipeline nhưng không phải kiến trúc runtime hiện tại.

Khi viết báo cáo/slide mới, dùng tài liệu authoritative phía trên và ghi rõ phần nghiên cứu lịch sử nếu so sánh phương án cũ.

## Thesis report

`template-datn/` là bản thảo quyển ĐATN đầy đủ theo đúng cấu trúc mẫu SOICT (bìa, tóm tắt, mục lục, 6 chương, tài liệu tham khảo IEEE, phụ lục A, B), biểu đồ PlantUML trong `template-datn/diagrams/src`; đọc `template-datn/README.md` để biết cách render, ghép quyển và danh sách phần cần tự điền. Thư mục `06-thesis-report` là bản nháp cũ.

Chương 3 và 4 trong `06-thesis-report` đã được cập nhật theo kiến trúc hiện hành (tầng lệnh, mô hình revision, agent). Chương 1, 2 và 5 cần được rà lại trước khi nộp bản cuối: bỏ mô tả pipeline GPU cũ nếu còn, và thay số mục tiêu bằng kết quả đo thật (WER, DER, chất lượng trích dẫn, độ trễ, chi phí).
