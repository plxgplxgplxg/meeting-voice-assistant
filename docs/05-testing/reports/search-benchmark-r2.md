# Benchmark tìm kiếm meeting-centric

Ngày đo 16/12/2026. PostgreSQL local, cơ sở dữ liệu riêng `mva_bench`, 1.000 cuộc họp, 200.000 segment và 20.000 chunk. Mỗi chế độ chạy 200 lượt từ 10 truy vấn mẫu có dấu, không dấu, lỗi chính tả và mốc thời gian.

| Chế độ | p50 | p95 | Ngưỡng p95 | Kết quả |
|---|---:|---:|---:|---|
| Lexical | 131,28 ms | 294,58 ms | 300 ms | Đạt |
| Hybrid | 135,59 ms | 297,82 ms | 800 ms | Đạt |

Thời gian đo bao gồm SQL, phân tích truy vấn và xếp hạng trong tiến trình backend. Hybrid dùng embedding giả với cache. Chưa đo chi phí HTTP, cache lạnh, truy vấn đồng thời hoặc latency của dịch vụ embedding thật.

Kế hoạch truy vấn ban đầu phải kiểm tra trigram trên nhiều chunk. Migration 0027 lưu sẵn văn bản đã bỏ dấu và thêm index trigram cùng FTS. Kết quả FTS được xếp hạng trước. Khi không có kết quả FTS trong phạm vi được phép xem, truy vấn dùng trigram để xử lý lỗi chính tả.

```bash
.venv/bin/python scripts/benchmark/search_latency.py --database-url "$MVA_BENCH_DATABASE_URL"
```

Script yêu cầu URL local trỏ đến `mva_bench` đã chạy Alembic.
