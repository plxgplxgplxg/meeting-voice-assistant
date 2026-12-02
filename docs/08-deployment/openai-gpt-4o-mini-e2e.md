# Chạy E2E và deploy EC2

## 1. Tạo file `.env`

```bash
cp .env.example .env
nano .env
```

Trong `.env`, điền các biến sau. Các biến khác giữ nguyên mặc định.

```dotenv
# Tạo bằng: openssl rand -hex 32
SECRET_KEY=<secret_key>
AI_SERVICE_TOKEN=<mot_secret_khac>

# Tạo bằng: openssl rand -hex 24
POSTGRES_PASSWORD=<mat_khau_database>
MINIO_ROOT_USER=<minio_root_user>
MINIO_ROOT_PASSWORD=<minio_root_password>
MINIO_BUCKET=meeting-files

# Domain website khi deploy EC2, ví dụ https://meeting.example.com
CORS_ORIGINS=https://meeting.example.com
# Khi deploy EC2 có Nginx, để trống.
NEXT_PUBLIC_BACKEND_API_URL=

# Lấy từ dashboard Gladia
AUDIO_PIPELINE_ENGINE=gladia
GLADIA_API_KEY=<gladia_api_key>

# Lấy từ https://platform.openai.com/api-keys
LLM_PROVIDER=openai
OPENAI_API_KEY=<openai_api_key>
LLM_MODEL=gpt-4o-mini
AGENT_LLM_MODEL=gpt-4o-mini

# Lấy từ ngân hàng và SePay. Production bắt buộc các biến này.
SEPAY_BANK_CODE=MBBank
SEPAY_ACCOUNT_NUMBER=<so_tai_khoan_nhan_tien>
SEPAY_ACCOUNT_NAME=<ten_chu_tai_khoan>
SEPAY_WEBHOOK_API_KEY=<sepay_webhook_api_key>
```

Lưu ý:

- `SECRET_KEY` và `AI_SERVICE_TOKEN` phải là hai chuỗi khác nhau, mỗi chuỗi ít nhất 32 ký tự.
- Không điền `GEMINI_API_KEY` khi dùng OpenAI.
- Không commit hoặc gửi file `.env` cho người khác.
- Audio và file export được lưu trong MinIO bucket `meeting-files`; MinIO data được giữ trong Docker volume `minio_data` trên EC2.

## 2. Chạy E2E trên máy local

Nếu đã copy `.env.example`, đổi hai biến này trước khi chạy local:

```dotenv
CORS_ORIGINS=http://localhost:3000
NEXT_PUBLIC_BACKEND_API_URL=http://localhost:8000
```

```bash
docker compose config --quiet
docker compose up --build -d
docker compose ps
```

Docker Compose khởi động MinIO cùng stack; API MinIO chỉ mở local ở `127.0.0.1:9000`, console ở `http://127.0.0.1:9001`. Dùng `MINIO_ROOT_USER` và `MINIO_ROOT_PASSWORD` trong `.env` để đăng nhập.

Mở `http://localhost:3000`, đăng ký tài khoản rồi upload một audio thật. Luồng đạt yêu cầu khi meeting thành `ready`, có transcript, summary và assistant trả lời được.

Khi lỗi:

```bash
docker compose logs -f ai-service celery-worker backend-api
```

## 3. Deploy EC2

1. Tạo EC2 Ubuntu 22.04 hoặc 24.04, gán Elastic IP, mở port `80`/`443`; port `22` chỉ cho IP của công chúa.
2. Trỏ DNS domain về Elastic IP.
3. Cài Docker + Docker Compose, clone repo, tạo và điền `.env` như bước 1.
4. Kiểm tra và chạy:

   ```bash
   docker compose --env-file .env -f docker-compose.prod.yml config --quiet
   docker compose --env-file .env -f docker-compose.prod.yml up -d --build
   docker compose --env-file .env -f docker-compose.prod.yml ps
   ```

5. Bật HTTPS:

   ```bash
   export DEPLOY_DOMAIN=meeting.example.com
   export LETSENCRYPT_EMAIL=admin@example.com
   docker compose --env-file .env -f docker-compose.prod.yml --profile tls run --rm certbot certonly --webroot -w /var/www/certbot -d "$DEPLOY_DOMAIN" --email "$LETSENCRYPT_EMAIL" --agree-tos --no-eff-email
   sed "s/__DOMAIN__/${DEPLOY_DOMAIN}/g" nginx/nginx.https.conf.example > nginx/nginx.conf
   docker compose --env-file .env -f docker-compose.prod.yml restart nginx
   ```

6. Trong SePay, tạo webhook: `https://<domain>/api/v1/payments/sepay/webhook` và dùng đúng `SEPAY_WEBHOOK_API_KEY` trong `.env`.

Chi tiết xử lý sự cố và backup: [runbook EC2](huong-dan-trien-khai-ec2-va-chay-end-to-end.md).
