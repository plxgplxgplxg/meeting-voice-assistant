# Meeting Voice Assistant

Web app chuyển audio cuộc họp tiếng Việt thành transcript phân tách người nói, summary/action items, RAG chat có citation và biên bản xuất đa định dạng.

## Stack

- Next.js 14 + TypeScript + Tailwind CSS
- FastAPI + SQLAlchemy async + PostgreSQL 16/pgvector
- Redis + Celery
- Gladia API v2 cho ASR/diarization
- OpenAI GPT-4o mini cho summary, RAG và assistant (có thể đổi sang Gemini qua biến môi trường)
- Nginx + Docker Compose

## Chạy local

```bash
cp .env.example .env
# Điền key thật nếu muốn kiểm thử AI thật
docker compose up --build -d
docker compose ps
```

- Frontend: `http://localhost:3000`
- Backend Swagger: `http://localhost:8000/docs`
- AI Swagger: `http://localhost:8001/docs`

Thiếu provider key làm meeting chuyển `failed` (không sinh dữ liệu giả). Chế độ mock chỉ bật khi đặt `AUDIO_PIPELINE_ENGINE=mock` ở môi trường development; không coi đó là full E2E với nhà cung cấp thật.

### Chạy không cần Docker (mock offline)

```bash
scripts/dev-local.sh up      # PostgreSQL, Redis, migration, ai-service, backend, worker, beat, frontend
scripts/dev-local.sh down
```

Frontend `http://localhost:3100`, backend `http://localhost:8000/docs`. Chi tiết và yêu cầu cài đặt: runbook mục 4.1.

### Kiểm thử meeting-centric

Dùng stack development cô lập với PostgreSQL local, `ENABLE_DEV_ENDPOINTS=true`, file mailer và Calendar fake. Chạy Alembic cho cơ sở dữ liệu `mva_meeting_centric_e2e` trước khi seed. Đặt các biến URL dưới đây trỏ tới stack thử nghiệm local.

```bash
.venv/bin/python -m scripts.e2e_meeting_centric.seed --reset --database-url "$MVA_E2E_DATABASE_URL"
.venv/bin/python -m scripts.e2e_meeting_centric --mode mock --database-url "$MVA_E2E_DATABASE_URL" \
  --api "$MVA_E2E_API_URL" --web "$MVA_E2E_WEB_URL"
```

Có thể chọn nhóm bằng `--only LIFE,ROOM,POST`. Dùng `--shots-dir` để chụp đủ 48 tổ hợp màn hình, kích thước và ngôn ngữ. Truyền bản `axe.min.js` cục bộ qua `--axe-script` để quét a11y. Nhóm POST trong chế độ real nhận tệp WAV giọng tổng hợp qua `--audio-file`.

- [Kế hoạch và nhật ký triển khai](docs/07-improvement-plan/implementation-log-meeting-centric.md)
- [Báo cáo kiểm thử E2E](docs/05-testing/reports/e2e-meeting-centric-summary.md)

## Tài liệu chuẩn

- [SRS](docs/01-requirements/srs.md)
- [Use cases](docs/01-requirements/use-cases.md)
- [Kiến trúc hệ thống](docs/03-architecture/system-architecture.md)
- [Database ERD](docs/04-design/database-erd.md)
- [Test plan](docs/05-testing/test-plan.md)
- [Runbook full E2E và AWS EC2](docs/08-deployment/huong-dan-trien-khai-ec2-va-chay-end-to-end.md)
- [Cấu hình OpenAI GPT-4o mini và chạy E2E](docs/08-deployment/openai-gpt-4o-mini-e2e.md)

## Production Compose

```bash
docker compose --env-file .env -f docker-compose.prod.yml config --quiet
docker compose --env-file .env -f docker-compose.prod.yml up -d --build
```

Production chỉ public Nginx ở 80/443. Đọc runbook trước khi bật HTTPS, SePay hoặc dùng dữ liệu nhạy cảm.
