# Kết quả benchmark ASR streaming chạy local (bản nháp transcript)

| Thuộc tính | Giá trị |
|---|---|
| Ngày chạy | 03/12/2026 |
| Mục đích | Chọn model cho transcript nháp lúc ghi âm và xem trước file tải lên (plan D1, [kế hoạch](../07-improvement-plan/live-asr-agent-eval-plan-2026-12-03.md)) |
| Engine | `sherpa-onnx` 2.0.3, `OnlineRecognizer` transducer, CPU, 2 luồng, `greedy_search`, endpoint 0,8 giây |
| Máy | MacBook Apple Silicon (arm64), không GPU |
| Âm thanh | File thử duy nhất, 530 giây, 1.723 từ (podcast hội thoại hai người, có từ tiếng Anh) |
| Tham chiếu | Bản phiên âm Gladia của chính file này, chưa người nào duyệt; WER vì vậy là độ lệch so với Gladia, không phải sai số tuyệt đối |
| Công cụ | `scripts/asr_bench.py`, `scripts/download_asr_model.py` (kiểm SHA-256 từng file) |

## Kết quả

| Model | Dung lượng | WER so với Gladia | RTF | Xử lý mỗi khung 100 ms (p50 / p95 / max) | Số câu | Giấy phép |
|---|---|---|---|---|---|---|
| `Kaisye/VietNote-Zipformer-78M-Streaming` int8 | 87 MB | 13,8% | 0,027 | 0,1 / 17,0 / 61,0 ms | 53 | CC BY-NC-SA 4.0 |
| `Kaisye/VietNote-Zipformer-78M-Streaming` fp32 | 287 MB | 14,1% | 0,040 | 0,1 / 25,3 / 124,6 ms | 52 | CC BY-NC-SA 4.0 |
| `hynt/Zipformer-30M-RNNT-Streaming-6000h` chunk 32 fp16 | 51 MB | 11,3% | 0,031 | 0,1 / 19,2 / 49,2 ms | 62 | CC BY-NC-ND 4.0 |

RTF là thời gian giải mã chia cho thời lượng âm thanh khi cấp dữ liệu nhanh hơn thời gian thực; RTF 0,03 nghĩa là một vCPU phục vụ cỡ 30 phiên cùng lúc về lý thuyết (thực tế giới hạn bởi `LIVE_ASR_MAX_SESSIONS`). Độ trễ của dòng đang nói gần đúng bằng độ dài khối của model (640 ms) cộng thời gian xử lý khối (p95 dưới 30 ms), chưa tính mạng.

Chỉ tiêu NFR của kế hoạch: WER nháp ≤ 30% và RTF ≤ 0,3: cả ba model đạt với biên rộng.

## Lựa chọn

Mặc định dùng **VietNote int8**: nhẹ (87 MB), nhận được từ tiếng Anh xen trong câu (ví dụ "have a sip", "youtube"), sai số chênh không đáng kể so với fp32 và hynt. hynt có WER thấp nhất trên file này nhưng xuất chữ in hoa toàn bộ và không có điều khoản cho phép tạo bản phái sinh; engine chuẩn hóa chữ hoa nên vẫn dùng được khi cần đổi model.

Model được nạp qua `LIVE_ASR_ENCODER`, `LIVE_ASR_DECODER`, `LIVE_ASR_JOINER`, `LIVE_ASR_TOKENS`, nên đổi model chỉ là đổi biến môi trường.

## Cảnh báo giấy phép (cần quyết định trước khi bán thương mại)

Cả hai model đều có giấy phép **phi thương mại** (CC BY-NC-SA 4.0 và CC BY-NC-ND 4.0). Dùng cho thử nghiệm, đồ án và demo thì phù hợp; nếu triển khai thu phí phải xin phép tác giả, tự huấn luyện model, hoặc thay bằng model có giấy phép cho phép thương mại. Lớp `AsrEngine` tách biệt nên việc thay không đụng tới phần còn lại.

## Giới hạn của kết quả

- Một file duy nhất, một giọng nam trẻ nói nhanh và một giọng nữ; chưa kiểm nhiễu nền, nhiều người nói chồng tiếng.
- Số đo trên Apple Silicon; máy chủ x86 cần đo lại (`scripts/asr_bench.py`).
- Chữ số được đọc thành chữ ("tám giờ"), không có dấu câu; bản nháp không cần chúng.
