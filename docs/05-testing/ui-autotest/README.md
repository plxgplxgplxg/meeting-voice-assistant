# BỘ AUTOTEST UI CHO LLM CHẠY

| Thuộc tính | Giá trị |
|---|---|
| Phiên bản | 1.0 — 02/12/2026, đối chiếu code `13cf23c` cộng working tree lúc 21:45 |
| Phạm vi | Toàn bộ yêu cầu giao diện `FR-UI-*` và các yêu cầu `FR-*`, `NFR-*` kiểm được qua trình duyệt hoặc HTTP; nguồn: [srs.md](../../01-requirements/srs.md) v4.0, [use-cases.md](../../01-requirements/use-cases.md) v4.0 |
| Số liệu | 296 ca, 20 nhóm; 311 yêu cầu trong SRS: 251 có ca, 60 ngoài phạm vi có lý do ([coverage.md](coverage.md)); ưu tiên H 119, M 129, L 48 |
| Dạng file | CSV UTF-8 (dạng rẻ token nhất, không có định dạng thừa), bước chạy viết bằng DSL ngắn |
| Chạy bởi | Một agent LLM có browser tool (Playwright MCP hoặc tương đương) và shell |

## 1. Cấu trúc

| Đường dẫn | Vai trò |
|---|---|
| `ui-autotest-cases.csv` | Bộ đầy đủ, một file, cột `id,grp,req,title,pre,steps,expect,pri,tech,env,note`; dùng cho người đọc, lọc, nhập xlsx và truy vết |
| `run/<NHÓM>.csv` | 20 lát cắt theo nhóm, cột `id,title,steps,expect,env,note`; **đây là file đưa cho LLM**, mỗi lần một nhóm |
| `ui-autotest-runbook.md` | Ngữ cảnh nạp một lần (~2,8k token): fixture, động từ DSL, macro JS, quy tắc kết quả |
| `coverage.md` | Yêu cầu → ca, ca → yêu cầu, thống kê, danh sách ngoài phạm vi (sinh tự động) |
| `scripts/ui_autotest_seed.py` | Dựng fixture qua API, ghi `/tmp/mva_ui_fixtures/fixtures.json` |
| `scripts/ui_autotest/` | Nguồn ca (`cases_*.py`), `dsl.py` (macro viết ca), `build.py` (sinh CSV, kiểm tra, sinh coverage) |

Nhóm: `LGN` đăng nhập, `REG` đăng ký, `SHL` khung ứng dụng và guard, `PRF` hồ sơ, `DSH` dashboard, `PRJ` dự án, `UPL` tải lên, `LIV` thu âm, `MTG` trang meeting, `PLY` trình phát, `TRS` transcript, `SUM` tóm tắt, `HST` lịch sử, `EXP` xuất, `ART` tài liệu, `AST` trợ lý, `SHR` chia sẻ, `BIL` gói cước và thanh toán, `X` xuyên suốt (Escape, mobile, bàn phím, mạng), `API` yêu cầu chưa có UI và phân quyền.

## 2. Cách chạy

```bash
scripts/dev-local.sh up
.venv/bin/python scripts/ui_autotest_seed.py
```

Rồi giao cho agent LLM (browser tool đã bật):

```text
Đọc docs/05-testing/ui-autotest/ui-autotest-runbook.md một lần và /tmp/mva_ui_fixtures/fixtures.json.
Với từng nhóm trong run/ theo thứ tự ở runbook mục 2: đọc file nhóm, chạy từng dòng, ghi results.csv theo runbook mục 8.
Không giải thích thêm.
```

Seed mất 1–4 phút với Gladia và OpenAI thật (6 file audio 64 giây), vài giây với engine `mock`. Chạy lại seed khi muốn dữ liệu sạch: các ca sửa transcript và trợ lý làm thay đổi fixture. Ca có `env` khác `any` bị BLOCKED nếu stack không đáp ứng (xem runbook mục 3).

## 3. Phương pháp: từ chuẩn tới ca

| Bước | Chuẩn | Áp dụng |
|---|---|---|
| Đặc tả use case | Cockburn "fully dressed" ([mẫu](https://www.cs.helsinki.fi/u/mluukkai/ohmas09/usecase.pdf), [Larman ch.6](https://www.craiglarman.com/wiki/downloads/applying_uml/larman-ch6-applying-evolutionary-use-cases.pdf)) | Mỗi UC có tác nhân, phạm vi, tiền điều kiện, đảm bảo tối thiểu/thành công, kích hoạt, luồng chính 3–9 bước, luồng mở rộng đánh số (`3a`) |
| Viết yêu cầu | ISO/IEC/IEEE 29148 ([đặc tính yêu cầu tốt](https://notes.camadkins.com/cs/standards/ieee-29148-requirements-engineering)) | Một yêu cầu một ý, kiểm chứng được, có ID, ưu tiên, trạng thái; thêm `FR-UI` có nhãn thật và giá trị biên, `BR` cho hằng số, `DEF` cho lỗi đã biết |
| Thiết kế ca | ISO/IEC/IEEE 29119-3/-4 ([bản tham khảo](https://wildart.github.io/MISG5020/standards/ISO-IEC-IEEE-29119-3.pdf)) | Cột `tech`: EP phân vùng tương đương, BVA giá trị biên, DT bảng quyết định (vai trò × chức năng, gói × tính năng), ST chuyển trạng thái, SC kịch bản, EG đoán lỗi, SEC bảo mật |
| Từ UC sang ca | [Use case testing](https://www.guru99.com/use-case-testing.html) | Một ca cho luồng chính, ít nhất một ca cho mỗi luồng mở rộng, thêm EP/BVA cho dữ liệu nhập; ca lỗi chỉ phủ một lớp không hợp lệ để một lỗi không che lỗi khác |
| Dẫn LLM chạy UI | [Playwright MCP](https://github.com/microsoft/playwright-mcp) (snapshot trợ năng thay ảnh chụp) | Bước đọc bằng nhãn trợ năng, không dùng CSS; runbook yêu cầu snapshot văn bản, chỉ chụp ảnh khi ca thất bại |

So với file mẫu AI Explorer: giữ ý Component/ID/Pre-condition/Steps/Expected/Priority/Category; bỏ các cột ROUND, Final_Status, Evidence nhập tay, thay bằng `results.csv` do LLM ghi (`id,status,actual,evidence,bug`); trạng thái PASSED/FAILED/BLOCKED/NOT RUN và công thức % Pass giữ nguyên nên nhập được vào xlsx mẫu nếu cần.

## 4. Thiết kế tiết kiệm token

- CSV thay xlsx: không có style, merge cell, công thức.
- Lát cắt theo nhóm: ngữ cảnh mỗi lượt chạy chỉ gồm runbook và một nhóm (lớn nhất AST khoảng 4,5k token), tổng 33k token cho cả bộ thay vì nạp 40k một lần.
- Cột LLM không cần (yêu cầu, ưu tiên, kỹ thuật, fixture) được bỏ khỏi `run/`.
- Tiền điều kiện đưa vào seed: LLM không tốn lượt gọi công cụ để dựng tài khoản, meeting, link chia sẻ, gói Pro, project.
- Macro: `open M_EDIT` thay cho đăng nhập, mở trang, chờ khung; `$AUDIO`, `$SLOWFETCH`... thay cho JS dài; đường dẫn `api` ngắn gọn.
- Động từ tiếng Anh ngắn, nhãn UI tiếng Việt nguyên văn; kết quả chỉ ghi `actual` ≤ 200 ký tự và ảnh khi FAILED.

## 5. Ca kỳ vọng thất bại (`KD:`)

13 ca gắn `KD:` vì lỗi còn mở tại thời điểm viết ([srs.md](../../01-requirements/srs.md) mục 4.16): `X-03..X-07` (Escape đóng hộp thoại, DEF-14), `X-11` (nhãn ô nhập, DEF-16), `UPL-12` (gợi ý định dạng, DEF-13), `SUM-06` (viewer thấy "Tạo lại", DEF-11), `SUM-08` (tóm tắt lỗi, DEF-12, cần `ops`), `BIL-18` (nút sao chép VietQR, DEF-17), `SHR-14` (token trong query, FR-SHARE-05), `API-35` (giới hạn tần suất, NFR-SEC-09), `API-36` (header bảo mật, cần `prod`). Ca vẫn báo kết quả thật; ca `KD` đạt nghĩa là lỗi đã được sửa, hãy gỡ nhãn và đóng `DEF`.

Một phiên làm việc khác đang sửa song song các lỗi F01–F11 của [báo cáo E2E](../e2e-local-run-2026-12-02.md) trong working tree (chưa commit). Các ca tương ứng đã bỏ nhãn `KD` và kỳ vọng hành vi đã sửa; chạy trên bản commit cũ chúng sẽ thất bại.

## 6. Kiểm chứng đã làm

- `python3 -m scripts.ui_autotest.build` (kiểm cấu trúc, mã yêu cầu tồn tại trong SRS, mã fixture, và mọi nhãn UI trong bước/kỳ vọng có trong mã nguồn): 0 lỗi, 0 cảnh báo; `ruff check` sạch.
- Seed chạy thật trên stack local với Gladia/OpenAI: đủ 6 meeting `ready`, `M_FAIL` thất bại đúng lý do, `M_PROJ` có 2 người nói, gói Pro kích hoạt qua webhook, `LOWQ` hết phút.
- 46 kiểm tra HTTP mô phỏng ca `API-*` và `BIL-12` trên backend thật: phát hiện và sửa 5 kỳ vọng sai trong bản nháp (biên avatar, mã 403/404 khi xóa dự án, reprocess meeting nháp, xuất không đăng nhập, đường dẫn URL âm thanh); còn lại khớp, riêng giới hạn tần suất đúng như đã biết là chưa có.
- Chạy tay trong trình duyệt tích hợp: đăng nhập, dashboard, bảng giá (hiển thị, Escape, bấm nền), trang meeting (đủ nhãn tiêu đề, trình phát, đổi tên người nói, sửa, lịch sử, chia sẻ, tab), meeting lỗi, khách link xem/token sai, viewer dự án, 375 px.
- Chưa chạy trọn bộ bằng một agent LLM: các ca `LLM` (trợ lý, tóm tắt) và `mic` cần chạy thực tế và có thể cần chỉnh biểu thức kỳ vọng.

## 7. Bảo trì

Sửa nguồn trong `scripts/ui_autotest/cases_*.py`, rồi:

```bash
python3 -m scripts.ui_autotest.build            # sinh lại CSV, run/, coverage.md; in lỗi và cảnh báo
python3 -m scripts.ui_autotest.build --check    # chỉ kiểm tra, exit 1 khi có lỗi
```

Khi giao diện đổi nhãn, cảnh báo "label not found in source" chỉ đúng ca cần sửa. Khi thêm yêu cầu `FR-UI` vào SRS mà chưa có ca, `coverage.md` ghi vào mục "Chưa phủ và chưa có lý do".

## 8. Hạn chế

- Ca `LLM` có đầu ra không xác định; kỳ vọng dùng regex rộng hoặc `judge`. Ca `real` cần Gladia và LLM thật; `mock` cần engine mock (bộ fixture hiện dựng bằng engine đang chạy).
- Sao chép vào clipboard và microphone cần quyền hoặc stub của browser tool; ca `mic` dùng `mic fake|deny`.
- Các ca `heavy` (hết 20 câu hỏi/tháng, đề xuất hết hạn 30 phút), `ops` (tắt khóa LLM) và `prod` (tài khoản ngân hàng khác mặc định, header bảo mật) mặc định bị BLOCKED trên máy phát triển.
- Không đo hiệu năng (k6/Locust), chất lượng AI (WER, DER, RAGAS) và hạ tầng (backup, Docker): xem lý do ở [coverage.md](coverage.md) mục 4 và các tài liệu test khác.
- Trạng thái `DEF`/`WT` trong SRS là ảnh chụp một thời điểm; cần đối chiếu lại khi code đổi.
