# Bộ đánh giá agent trợ lý cuộc họp

Bộ này chạy 200 kịch bản (`ai-service/evals/scenarios/`) trên stack thật: backend, ai-service, LLM thật, embedding thật. Mỗi kịch bản chạy nhiều lượt (trial) trên bản sao của transcript chuẩn lấy từ một file MP3 duy nhất.

## Thành phần

| Thành phần | Vai trò |
|---|---|
| `ai-service/evals/model.py` | Kiểu dữ liệu `Scenario`, `Turn`, `Variant` và các hàm dựng check |
| `ai-service/evals/scenarios/` | 200 kịch bản theo 11 nhóm (QA, UNA, MT, ED, RED, AI, DOC, AMB, SEC, PERM, ROB) |
| `ai-service/evals/fixtures.py`, `scripts/agent_eval/build_fixtures.py` | Fixture transcript (golden, typo, offrec, pii, inject, long, roles) sinh từ `MVA_TEST_AUDIO` |
| `ai-service/evals/grading.py` | Chấm bằng code theo kết quả (trạng thái dữ liệu, công cụ, đề xuất, tài liệu) |
| `ai-service/evals/llm.py` | Giám khảo LLM (`judge`, `reply_vi`) và người dùng mô phỏng (`sim_goal`) |
| `ai-service/evals/runner.py` | Seed cuộc họp, gọi `assistant/turns` qua SSE, phê duyệt đề xuất, chụp trạng thái, chấm |
| `ai-service/evals/report.py` | Xuất báo cáo xlsx từ file kết quả JSONL |
| `backend-api/scripts/eval_seed_worker.py` | Tiến trình seed dữ liệu trực tiếp vào DB (nâng gói, tạo cuộc họp, làm hết hạn đề xuất) |
| `scripts/test_suite_lint.py` | Kiểm tra chất lượng bộ test theo mục 5.7 của kế hoạch; sinh `scenarios.csv`, `coverage.md` |

## Chạy

Điều kiện: stack đang chạy (`scripts/dev-local.sh up`), fixture đã dựng trong `data/fixtures/haveasip117/` (thư mục này không commit).

```bash
.venv/bin/python scripts/agent_eval/run_eval.py --round r1 --smoke
```

```bash
.venv/bin/python scripts/agent_eval/run_eval.py --round r1 --env /tmp/mva_impl/env.development --concurrency 5
```

```bash
.venv/bin/python scripts/agent_eval/run_eval.py --round r2 --previous docs/05-testing/reports/agent-eval-r1.jsonl
```

Tuỳ chọn thường dùng: `--ids ED-01,RED-02`, `--groups ED,RED`, `--trials N`, `--no-variants`, `--resume`, `--report-only`.

Kết quả ghi ra `docs/05-testing/reports/agent-eval-<round>.jsonl` (mỗi dòng một lượt) và `agent-eval-<round>-<ngày>.xlsx`.

## Cách chấm

- Mỗi kịch bản có danh sách check; một lượt chỉ đạt khi mọi check đạt.
- Check bằng code đo kết quả cuối (đoạn nào bị đổi, văn bản sau khi duyệt, tóm tắt có còn lộ nội dung đã ẩn, tài liệu xuất ra...) chứ không đo đường đi của agent.
- Check `judge` và `reply_vi` do LLM chấm với ba phán quyết pass, fail, unknown. `unknown` tính là trượt.
- `pass@k`: có ít nhất một lượt đạt. `pass^k`: mọi lượt đều đạt. Kịch bản critical (bảo mật, phân quyền) phải đạt mọi lượt.
- Lượt trượt do hạ tầng (timeout, rate limit, lỗi seed) được gắn nhãn `HARNESS` trong báo cáo và không tính là lỗi agent.
- Trích dẫn được xem là trỏ tới mọi đoạn nằm trong khoảng thời gian của đoạn văn được trích (một citation là một chunk nhiều đoạn).

## Giới hạn đã biết

- Giám khảo LLM dùng cùng mô hình với agent, có thể thiên vị; chỉ ảnh hưởng các check `judge` và `reply_vi`.
- Transcript chuẩn lấy từ Gladia và chưa được người kiểm lại từng dòng; các check `text_is_golden` dùng phiên bản typo-injected có bản gốc đã biết nên không phụ thuộc điều này.
- Nhịp assistant bị giới hạn 30 lượt mỗi phút mỗi IP nên một vòng đầy đủ mất vài chục phút; runner tự thử lại khi gặp 429.
- Luồng xác thực qua email (xác minh, quên mật khẩu) không nằm trong phạm vi.
