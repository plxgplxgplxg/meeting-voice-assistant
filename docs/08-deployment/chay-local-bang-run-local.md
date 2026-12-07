# Chạy toàn bộ ứng dụng trên máy bằng `scripts/run-local.sh`

Docker chỉ chạy PostgreSQL (pgvector) và MinIO (`docker-compose.infra.yml`). Redis, backend, Celery worker, Celery beat, ai-service và Next.js chạy trực tiếp từ mã nguồn.

## Chuẩn bị một lần

- Docker (Docker Desktop hoặc OrbStack) đang chạy.
- `brew install redis ffmpeg`.
- `.venv` ở gốc repo đã cài `backend-api/requirements-dev.txt` và `ai-service/requirements.txt`.
- `pnpm install` trong `frontend`.
- Cấu hình nhà cung cấp trong `.env.development` (lần đầu script tự tạo từ `.env.development.example`, chế độ mock). Điền `GLADIA_API_KEY` và `OPENAI_API_KEY` để dùng dịch vụ thật.

## Lệnh

| Lệnh | Tác dụng |
|---|---|
| `scripts/run-local.sh up` | Bật container, Redis, chạy migration, bật 5 service, đợi sẵn sàng rồi in địa chỉ |
| `scripts/run-local.sh status` | Trạng thái từng tiến trình, container và health |
| `scripts/run-local.sh logs [tên]` | Xem log tất cả hoặc một service (`backend`, `worker`, `beat`, `ai-service`, `frontend`) |
| `scripts/run-local.sh down` | Dừng tiến trình và container, giữ nguyên dữ liệu |

## Địa chỉ và cổng

| Thành phần | Mặc định | Biến đổi cổng |
|---|---|---|
| Ứng dụng | http://localhost:3000 | `MVA_FRONTEND_PORT` |
| Backend (API docs tại `/docs`) | 8000 | `MVA_BACKEND_PORT` |
| ai-service | 8001 | `MVA_AI_PORT` |
| PostgreSQL | 55432 | `MVA_PG_PORT` |
| MinIO / console | 59000 / 59001 | `MVA_MINIO_PORT`, `MVA_MINIO_CONSOLE_PORT` |
| Redis | 6390 | `MVA_REDIS_PORT` |

Script ghi đè địa chỉ database, Redis, MinIO, CORS và URL giữa các service, nên giá trị cũ trong `.env.development` về các mục này bị bỏ qua.

## Tài khoản demo

`up` tự tạo `admin@transcript.com` / `admin123` (đổi bằng `MVA_SEED_EMAIL`, `MVA_SEED_PASSWORD`, `MVA_SEED_NAME`) và nâng lên gói Chuyên Nghiệp bằng thanh toán thử, để trợ lý có công cụ chỉnh sửa transcript. Gói Miễn Phí chỉ hỏi đáp.

## Dữ liệu

- Database và file: Docker volume `mva-local_postgres_data`, `mva-local_minio_data`. Xóa sạch: `docker compose -p mva-local -f docker-compose.infra.yml down -v`.
- Log, pid, file tạm: `.local-run/` (đã nằm trong `.gitignore`), không nằm trong `/tmp` nên macOS không tự dọn.

## Bản nháp ghi âm trực tiếp

Nếu có model tại `.local-run/asr_models/vietnote-int8/streaming/int8/`, script tự bật engine sherpa. Chưa có thì trang `/live` vẫn ghi âm nhưng không có chữ nháp. Tải model (khoảng 87 MB):

```bash
.venv/bin/python scripts/download_asr_model.py vietnote-int8 .local-run/asr_models
```

## Lỗi thường gặp

- `the Docker daemon is not running`: bật Docker/OrbStack rồi chạy lại.
- `port ... is used by another process`: giải phóng cổng hoặc đổi bằng biến `MVA_*_PORT`.
- Lần đầu `up` mất thêm thời gian kéo image `pgvector/pgvector:pg16` và `bitnamilegacy/minio`.
