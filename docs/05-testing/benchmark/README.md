# Benchmark chất lượng AI (WER, DER, Recall@k, trích dẫn)

Ngày chạy: 09/12/2026. Kết quả thô: `results-asr.json`, `results-retrieval.json`, `results-assistant.json` (cùng thư mục). Mã nguồn: `scripts/benchmark/`.

Mục đích: đo các chỉ tiêu NFR-AIQ-01..06 trong `docs/01-requirements/srs.md` bằng số liệu thật thay cho "chưa đo". Mọi lần gọi dùng dịch vụ thật: Gladia (nhận dạng, phân tách người nói), OpenAI `text-embedding-3-small` 384 chiều (embedding) và mô hình ngôn ngữ cấu hình của dịch vụ AI (`gpt-6-luna`) cho trợ lý.

## Dữ liệu

| Bộ dữ liệu | Nguồn | Quy mô | Dùng cho |
|---|---|---|---|
| FLEURS vi_vn, tập test | Google, CC BY 4.0 (`google/fleurs`), tệp `test.tar.gz` 544 MB, SHA-256 đã kiểm | 150 câu chọn ngẫu nhiên (seed 1, không trùng câu), 31,4 phút, 4.672 từ, toàn bộ giọng nam | WER, CER của Gladia với giọng người thật |
| Cuộc họp kịch bản tổng hợp | Sinh bằng OpenAI `tts-1-hd`, 5 giọng, kịch bản `scripts/benchmark/meeting_script.py` | 579 giây, 95 lượt nói, 2.039 từ, 5 người nói, 2,7 giây nói chồng | WER, DER, truy hồi, hỏi đáp, trích dẫn |
| Podcast thật | Tệp thử của dự án (`data/fixtures/haveasip117`) | 195 đoạn, 530 giây, 2 người nói | Truy hồi trên transcript thật, 25 câu hỏi viết tay |

Cuộc họp tổng hợp cho phép biết chính xác lời, người nói và mốc thời gian từng lượt (khoảng lặng đầu và cuối của TTS được cắt, ranh giới là phần có tiếng). Đổi lại, âm thanh sạch, giọng TTS tiếng Anh nói tiếng Việt có âm sắc khác người thật, và gần như không có nói chồng, nên số đo DER lạc quan.

## Chỉ số

- WER và CER: chuẩn hóa chữ thường, đọc số thành chữ ("29/3" thành "hai mươi chín tháng ba", "5%" thành "năm phần trăm"), thống nhất dấu thanh kiểu cũ và mới (hoà/hòa), bỏ dấu câu, áp dụng cho cả tham chiếu và kết quả. Khoảng tin cậy 95% bằng bootstrap theo câu.
- DER: theo khung thời gian 10 ms, ánh xạ một-một nhãn người nói tối ưu (Hungarian), khoảng đệm 0,25 giây quanh ranh giới tham chiếu (quy ước NIST RT). Kết quả là đoạn đã gộp lượt như sản phẩm lưu.
- Recall@k: tỷ lệ câu hỏi có ít nhất một khối (chunk) vàng trong k kết quả đầu; kèm MRR và nDCG@5. Khối vàng là khối trùng thời gian (cuộc họp tổng hợp) hoặc chứa đoạn vàng (podcast).
- Hỏi đáp: tiêu chí dựa trên thời gian trích dẫn so với lượt nói vàng (độ chính xác trích dẫn), đúng/sai do giám khảo LLM và do khớp từ khóa, độ trung thực do giám khảo LLM đối chiếu câu trả lời với đúng các đoạn được trích, từ chối đúng với 10 câu không có đáp án. Khoảng tin cậy Wilson.

## Kết quả

### Nhận dạng và phân tách người nói của Gladia

| Chỉ số | FLEURS (giọng thật, 150 câu) | Cuộc họp tổng hợp (3 lần chạy) |
|---|---|---|
| WER | 8,6% (CI 7,3 đến 10,0%) | 13,5% (13,3 đến 13,6%) |
| CER | 4,7% | 11,7% |
| Thay thế / xóa / chèn | 329 / 25 / 48 | thay thế 124, xóa 124, chèn 30 (lần 1) |
| DER, khoảng đệm 0,25 s | không áp dụng | 11,6% (10,2 đến 12,2%) |
| Thành phần DER | | bỏ sót 7,5%, báo nhầm 0,4%, nhầm người 3,7% |
| DER không khoảng đệm | | 15,4% |
| Số người nói phát hiện | | 5 trên 5 |

Ghi chú: phần lớn lỗi WER của cuộc họp tổng hợp đến từ vài lượt nói bị Gladia bỏ hẳn hoặc nhận sai nặng, tập trung ở hai giọng (WER theo giọng: 4,2%, 10,4%, 15,4%, 30,0%, 32,1%), nên số đo phụ thuộc giọng TTS. Ba lần chạy cùng một tệp cho kết quả gần như trùng nhau.

### Truy hồi (hybrid RRF của sản phẩm, k = 8 trên mỗi lần gọi công cụ, đo ở k = 1, 3, 5, 8)

Cuộc họp tổng hợp: 69 khối, 47 câu hỏi (3 câu bị loại vì lượt vàng không có trong transcript của Gladia). Podcast: 50 khối, 25 câu hỏi. Ngẫu nhiên đạt Recall@5 là 7,2% và 10,0%.

| Cách truy vấn | Chế độ | Recall@1 | Recall@3 | Recall@5 | Recall@8 | MRR | nDCG@5 |
|---|---|---|---|---|---|---|---|
| Cuộc họp tổng hợp, câu hỏi nguyên văn | vector | 0,511 | 0,766 | 0,809 | 0,894 | 0,641 | 0,641 |
| | toàn văn | 0 | 0 | 0 | 0 | 0 | 0 |
| | lai (RRF) | 0,511 | 0,766 | 0,809 | 0,894 | 0,641 | 0,641 |
| Podcast thật, câu hỏi nguyên văn | vector | 0,600 | 0,880 | 0,960 | 1,000 | 0,750 | 0,759 |
| | toàn văn | 0 | 0 | 0 | 0 | 0 | 0 |
| | lai (RRF) | 0,600 | 0,880 | 0,960 | 1,000 | 0,750 | 0,759 |

Phát hiện quan trọng: luồng toàn văn dùng `websearch_to_tsquery('simple', ...)` nối mọi từ bằng AND, nên một câu hỏi đầy đủ gần như không bao giờ khớp. Với câu hỏi nguyên văn, kết quả lai trùng kết quả vector. Luồng toàn văn chỉ có tác dụng khi truy vấn ngắn.

Truy vấn do tác tử tự sinh (trung bình 1,68 lượt tìm kiếm mỗi câu hỏi, thường 1 đến 3 từ khóa), cuộc họp tổng hợp, 47 câu:

| Chế độ | Trúng ở lượt tìm đầu, k = 5 | Trúng ở lượt tìm đầu, k = 8 | Trúng ở một lượt bất kỳ, k = 8 |
|---|---|---|---|
| vector | 0,660 | 0,809 | 0,894 |
| toàn văn | 0,511 | 0,511 | 0,745 |
| lai (RRF) | 0,723 | 0,851 | 0,957 |

Với truy vấn ngắn của tác tử, luồng lai tốt hơn từng luồng riêng (chênh vài điểm phần trăm, 47 câu nên chưa đủ để kết luận có ý nghĩa thống kê).

### Hỏi đáp có trích dẫn (trợ lý gói Pro, 50 câu có đáp án, 10 câu không có đáp án)

Mỗi câu chạy trên một cuộc họp mới, dựng từ transcript của Gladia (tóm tắt để trống để chỉ đo hỏi đáp dựa trên truy hồi).

| Chỉ số | Kết quả | Khoảng tin cậy 95% |
|---|---|---|
| Câu trả lời có trích dẫn | 47/50 = 94,0% | 83,8 đến 97,9% |
| Độ chính xác trích dẫn (trích dẫn trùng lượt vàng) | 44/54 = 81,5% | 69,2 đến 89,6% |
| Ít nhất một trích dẫn đúng | 43/50 = 86,0% | 73,8 đến 93,0% |
| Đúng (giám khảo LLM) | 39/50 = 78,0% | 64,8 đến 87,2% |
| Đúng hoặc đúng một phần (giám khảo) | 42/50 = 84,0% | 71,5 đến 91,7% |
| Đúng (khớp từ khóa) | 44/50 = 88,0% | 76,2 đến 94,4% |
| Có căn cứ đầy đủ trong đoạn được trích | 36/47 = 76,6% | 62,8 đến 86,4% |
| Có căn cứ ít nhất một phần (không có câu hoàn toàn vô căn cứ) | 47/47 = 100% | 92,4 đến 100% |
| Từ chối nhầm (có đáp án nhưng nói không tìm thấy) | 3/50 = 6,0% | 2,1 đến 16,2% |
| Từ chối đúng khi không có đáp án | 10/10 | không trích dẫn, không bịa |
| Thời gian trả lời trung bình | 10,8 giây | |

Nguyên nhân sai: 6 trên 50 câu (Q11, Q12, Q15, Q22, Q23, Q24) có thông tin bị mất hoặc nhận sai trong transcript của Gladia (hai lượt nói bị bỏ hẳn, các lượt khác nhận thành câu khác); 2 câu (Q35, Q37) có thông tin trong transcript nhưng truy hồi không đưa đoạn đúng vào kết quả (Q37: "chờ" bị nhận thành "trở" nên luồng toàn văn không khớp). Chỉ tính 44 câu có thông tin trong transcript: ít nhất một trích dẫn đúng 42/44 (95,5%), đúng theo giám khảo 37/44 (84,1%), đúng theo khớp từ khóa 42/44 (95,5%). Giám khảo là cùng họ mô hình với trợ lý và chấm nghiêm hơn khớp từ khóa (phạt câu trả lời thêm chi tiết ngoài đoạn vàng); độ trung thực "một phần" thường là giám khảo trừ điểm vì đoạn trích thiếu từ ngữ ngữ cảnh như "nghiêm trọng", không phải do bịa. Cả hai số được báo cáo.

## So với chỉ tiêu SRS

| Mã | Chỉ tiêu | Kết quả | Kết luận |
|---|---|---|---|
| NFR-AIQ-01 | WER Gladia không quá 20% trên tập sạch | 8,6% (FLEURS); 13,5% (họp tổng hợp) | Đạt. Chỉ tiêu 30% trên tập nhiễu chưa kiểm vì chưa có dữ liệu nhiễu |
| NFR-AIQ-02 | DER không quá 25% với 2 đến 4 người | 11,6% với 5 người, âm thanh sạch, gần như không nói chồng | Đạt trên dữ liệu tổng hợp; chưa kiểm trên họp thật có nói chồng |
| NFR-AIQ-03 | Recall@5 không thấp hơn 0,80 | 0,81 (họp tổng hợp), 0,96 (podcast) | Đạt, biên mỏng ở cuộc họp tổng hợp |
| NFR-AIQ-04 | Độ trung thực không thấp hơn 0,85 | 76,6% đầy đủ; không có câu vô căn cứ hoàn toàn | Chưa chứng minh đạt; phép đo không phải RAGAS theo từng khẳng định |
| NFR-AIQ-05 | Độ chính xác trích dẫn không thấp hơn 0,90 | 81,5%; 87,8% (43/49) khi chỉ tính câu có thông tin trong transcript | Chưa đạt; một phần do transcript, một phần do tác tử trích thêm đoạn không trúng lượt vàng |
| NFR-AIQ-06 | Từ chối đúng không thấp hơn 0,90 | 10/10 | Đạt, mẫu nhỏ (cận dưới 72%) |

## Hạn chế

- Cuộc họp tổng hợp không đại diện cho họp thật: giọng TTS, âm sạch, ít nói chồng. WER và DER trên đó không thay cho số đo trên cuộc họp tiếng Việt thật có nhãn.
- FLEURS là giọng đọc câu, chỉ có giọng nam, không phải hội thoại; câu chứa nhiều tên riêng nước ngoài (nguồn lỗi chính của 8,6%).
- Câu hỏi truy hồi và hỏi đáp do sinh viên viết, mẫu 25 đến 50 câu; khoảng tin cậy rộng.
- Giám khảo LLM cùng họ với trợ lý nên có thể thiên vị; đã đối chiếu bằng khớp từ khóa.
- Độ trung thực không đo theo từng khẳng định như RAGAS.
- Một lần chạy đầy đủ cho trợ lý; kết quả LLM có độ biến thiên giữa các lần.
- Kiểm tra kháng chèn lệnh (NFR-AIQ-08) và ROUGE-L tóm tắt (NFR-AIQ-09) không nằm trong lần đo này.

## Chạy lại

```bash
.venv/bin/python scripts/benchmark/make_tts_meeting.py
```

```bash
PYTHONPATH=ai-service .venv/bin/python scripts/benchmark/run_gladia.py data/benchmark/tts_meeting/meeting.mp3 --out data/benchmark/gladia_tts2
```

```bash
PYTHONPATH=ai-service .venv/bin/python scripts/benchmark/eval_asr_diarization.py --tts data/benchmark/tts_meeting --gladia-tts data/benchmark/gladia_tts2 --fleurs data/benchmark/fleurs --gladia-fleurs data/benchmark/gladia_fleurs --out docs/05-testing/benchmark/results-asr.json
```

```bash
PYTHONPATH=ai-service .venv/bin/python scripts/benchmark/export_segments.py data/benchmark/gladia_tts2/meeting.json data/benchmark/tts_meeting/product_segments.json
```

```bash
PYTHONPATH=ai-service .venv/bin/python scripts/benchmark/assistant_bench.py run
```

```bash
PYTHONPATH=backend-api .venv/bin/python scripts/benchmark/retrieval_bench.py
```

```bash
PYTHONPATH=ai-service .venv/bin/python scripts/benchmark/score_assistant.py
```

Dữ liệu âm thanh và kết quả Gladia nằm trong `data/benchmark/` (không commit). FLEURS tải riêng từ Hugging Face; `fleurs/manifest.json` liệt kê 150 câu đã chọn.
