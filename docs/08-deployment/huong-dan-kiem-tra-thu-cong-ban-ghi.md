# Chạy và kiểm tra thủ công bản ghi

Môi trường kiểm tra trên máy này dùng cấu hình sẵn có tại `/tmp/mva_impl/env.development`, cơ sở dữ liệu và Redis riêng tại `/tmp/mva_impl`, cùng MinIO `meeting_minio`. Không đưa file cấu hình hoặc khóa dịch vụ vào Git. Dữ liệu dưới `/tmp` có thể bị hệ điều hành xóa; đây là môi trường phát triển, không phải nơi lưu dữ liệu lâu dài.

## Mở ứng dụng đang chạy

Mở [http://localhost:3202](http://localhost:3202), đăng ký hoặc đăng nhập bằng tài khoản của bạn. Backend chạy tại `http://127.0.0.1:8206`, AI service tại `http://127.0.0.1:8207`. Gói Free chỉ hỗ trợ hỏi đáp; để thử công cụ tạo đề xuất và xuất DOCX cần tài khoản có gói phù hợp.

Tài khoản thử nghiệm Pro trong cơ sở dữ liệu cục bộ: `eval-pro@example.com`, mật khẩu `Eval-Pass-12345!`. Đây là tài khoản giả lập, không dùng cho môi trường thực; danh sách của tài khoản có thể chứa các bản ghi kiểm thử đã tạo trước đó.

## Khởi động lại khi dịch vụ đã dừng

Trong Terminal, chạy các lệnh sau từ thư mục dự án. Lệnh kiểm tra cổng trước khi khởi động để không chạy trùng các dịch vụ đang hoạt động. Không xóa dữ liệu đã có.

```bash
cd /Users/plxg/workspace/meeting-voice-assistant

orbctl start
docker start meeting_minio >/dev/null

MVA_DEV_ROOT=/tmp/mva_impl \
MVA_ENV_FILE=/tmp/mva_impl/env.development \
MVA_PG_PORT=56432 MVA_REDIS_PORT=6480 \
MVA_BACKEND_PORT=8200 MVA_AI_PORT=8201 \
MVA_SKIP_FRONTEND=1 scripts/dev-local.sh up

if ! curl -fsS http://127.0.0.1:8207/health/ready >/dev/null; then
  (cd ai-service && set -a && source /tmp/mva_impl/env.development && set +a && \
    exec ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8207) \
    >/tmp/mva_impl/logs/manual-ai.log 2>&1 &
fi

if ! curl -fsS http://127.0.0.1:8206/health/ready >/dev/null; then
  (cd backend-api && set -a && source /tmp/mva_impl/env.development && set +a && \
    AI_SERVICE_URL=http://127.0.0.1:8207 \
    CORS_ORIGINS=http://localhost:3202,http://127.0.0.1:3202 \
    exec ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8206) \
    >/tmp/mva_impl/logs/manual-backend.log 2>&1 &
fi

if ! curl -fsS http://localhost:3202/login >/dev/null; then
  (cd frontend && NEXT_PUBLIC_BACKEND_API_URL=http://127.0.0.1:8206 \
    NEXT_DIST_DIR=.next-r2-new exec ./node_modules/.bin/next dev -p 3202) \
    >/tmp/mva_impl/logs/manual-frontend.log 2>&1 &
fi
```

Đợi khoảng vài giây rồi mở lại `http://localhost:3202`. Kiểm tra trạng thái bằng `curl http://127.0.0.1:8206/health/ready`; nếu không mở được trang, xem các file `manual-*.log` trong `/tmp/mva_impl/logs/`. Việc xử lý chính thức cần kết nối và cấu hình Gladia/OpenAI hợp lệ; bản nháp ghi âm dùng model ASR cục bộ đã cấu hình.

## Kiểm tra bằng file đã chọn

1. Tải lên file `Những cách bao bọc đứa trẻ bên trong mình là gì hoanglongmckMCK HaveASip 117.mp3` trong thư mục Downloads. Đợi xử lý, có thể rời trang và mở lại bản ghi.
2. Mở **Trợ Lý**, hỏi về nội dung bằng câu bình thường hoặc viết tắt/không dấu. Câu trả lời về transcript cần có nguồn; bấm `[S…]` hoặc chip nguồn để tới đoạn tương ứng. Có thể bật bộ lọc tìm kiếm hoặc tắt cuộn tự động trước khi bấm để kiểm tra việc điều hướng.
3. Với tài khoản có công cụ agent, thử yêu cầu sửa chính tả, đổi tên người nói hoặc xuất DOCX. Kiểm tra phạm vi và nội dung trong thẻ đề xuất trước khi bấm **Duyệt**. Với yêu cầu che nội dung riêng tư, rà lại transcript trước khi chia sẻ: nhận diện tự động vẫn có thể bỏ sót.
4. Nếu muốn thử ghi âm trực tiếp, chọn **Thu Âm Trực Tiếp**, cấp quyền microphone, nói vài câu và quan sát bản nháp xuất hiện trước khi dừng. Sau khi dừng mới bắt đầu xử lý chính thức.

Model Zipformer hiện dùng có giấy phép phi thương mại; cần xác minh và thay model hoặc có quyền sử dụng phù hợp trước khi cung cấp dịch vụ thương mại.
