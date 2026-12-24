# Số liệu thực nghiệm đã tách khỏi quyển

Đây là các mục và bảng số liệu của lần đo trước, tạm bỏ khỏi quyển để thay bằng kết quả của lần test cuối. Tệp này không được chuyển sang LaTeX. Khi có số mới, sửa số rồi chép lại vào đúng tệp trong `noi-dung/`, sau đó chạy `scripts/md2tex.py`.

<!-- ===== Chương 4, cuối mục Kiểm thử {#sec:c4-4} ===== -->

Bảng [[tab:tong-hop-test]] tổng hợp kết quả của toàn bộ các bộ test.

| Bộ kiểm thử | Số ca đạt | Ghi chú |
|---|---|---|
| Backend | 936 | Chạy trên SQLite; thêm 9 ca chọn lọc đạt trên PostgreSQL |
| AI service | 308 | Dùng model giả |
| Frontend | 147 | Node test runner |
| **Tổng** | **1.391** | Không có ca không đạt |
| E2E, dịch vụ giả | 15/15 | Trình duyệt thật, toàn bộ luồng vòng đời cuộc họp |
| E2E, dịch vụ thật | 4/4 | Phiên âm và LLM thật |
| Khả năng tiếp cận | 16 lượt quét | Không có vi phạm theo công cụ axe |

: Tổng hợp kết quả kiểm thử {#tab:tong-hop-test}

Một E2E test ngắt mạng 30 giây trong lúc đang ghi. Sau khi có mạng lại, độ dài âm thanh đã lưu tăng từ 5,0 lên 35,3 giây, nghĩa là phần thu lúc mất mạng đã được gửi bù đủ.

Bảng [[tab:do-tre]] là độ trễ đo với 1.000 cuộc họp và 200.000 đoạn transcript. Các thao tác trong phòng họp được đo năm lần mỗi loại nên chỉ có giá trị tham khảo; tìm kiếm lai dùng embedding tính sẵn, không gồm thời gian gọi API.

| Thao tác | p50 (ms) | p95 (ms) |
|---|---|---|
| Bản nháp tới người xem qua SSE | 19,5 | 34,4 |
| Tin nhắn trong phòng | 19,5 | 22,4 |
| Chuyển lượt ghi | 11,6 | 21,8 |
| Tìm kiếm từ vựng liên cuộc họp | 131,3 | 294,6 |
| Tìm kiếm lai liên cuộc họp | 135,6 | 297,8 |

: Độ trễ của các thao tác chính {#tab:do-tre}

<!-- ===== Chương 4, trước mục Triển khai ===== -->

## Đánh giá thực nghiệm mô hình {#sec:c4-5}

Các test ở mục trước dùng model giả để kết quả ổn định, nên không cho biết trợ lý trả lời tốt đến đâu. Mục này đo trên model và dịch vụ thật.

### Nhận dạng tiếng nói và phân tách người nói {#sec:c4-5-1}

Với bản nháp, đồ án so sánh ba mô hình Zipformer streaming trên CPU và chọn VietNote-Zipformer-78M bản int8. Mô hình này nhẹ, nhận được từ tiếng Anh xen trong câu và có real-time factor 0,027, tức một phút âm thanh chỉ mất chưa đến hai giây để xử lý. Số liệu so sánh nằm ở mục [[sec:cA-2]].

Với bản chính thức, Gladia được đo trên hai bộ dữ liệu: 150 câu do người thật đọc trong bộ FLEURS [@fleurs], và một cuộc họp 95 lượt nói của năm người, dài 579 giây, đọc bằng giọng tổng hợp [@openai-tts]. Kết quả ở Bảng [[tab:asr-gladia]].

| Chỉ số | FLEURS (150 câu) | Cuộc họp tổng hợp (3 lần chạy) |
|---|---|---|
| WER | 8,6% (khoảng tin cậy 95%: 7,3 đến 10,0%) | 13,5% |
| Tỷ lệ lỗi ký tự (CER) | 4,7% | 11,7% |
| DER, khoảng đệm 0,25 giây | Không áp dụng | 11,6% |
| Số người nói phát hiện | Không áp dụng | 5 trên 5 |

: Chất lượng nhận dạng và phân tách người nói của Gladia {#tab:asr-gladia}

WER trên giọng thật là 8,6%, tốt hơn mục tiêu 20%. Ở cuộc họp tổng hợp, lỗi chủ yếu do một số lượt nói bị bỏ sót. Âm thanh tổng hợp sạch và gần như không có người nói chồng nhau, nên DER ở đây thấp hơn so với cuộc họp ngoài thực tế.

### Truy hồi và hỏi đáp có trích dẫn {#sec:c4-5-2}

Retrieval được đo bằng Hit@$k$ (tỷ lệ câu hỏi có đoạn đúng nằm trong $k$ kết quả đầu), Recall@5 và MRR, trên cuộc họp tổng hợp và một podcast thật (Bảng [[tab:retrieval]]).

| Bộ dữ liệu | Hit@1 | Hit@3 | Hit@5 | Recall@5 | MRR |
|---|---|---|---|---|---|
| Cuộc họp tổng hợp (47 câu) | 0,511 | 0,766 | 0,809 | 0,752 | 0,641 |
| Podcast thật (25 câu) | 0,600 | 0,880 | 0,960 | 0,900 | 0,750 |

: Chất lượng truy hồi lai {#tab:retrieval}

Recall@5 đạt mục tiêu 0,80 trên podcast nhưng thấp hơn một chút trên cuộc họp tổng hợp. Lý do là full-text search bắt buộc mọi từ trong câu hỏi đều phải xuất hiện, nên câu hỏi dài hầu như chỉ còn dựa vào vector search. Khi agent tự viết truy vấn ngắn, tỷ lệ tìm đúng ngay lần đầu là 0,851 với hybrid search, so với 0,809 nếu chỉ dùng vector và 0,511 nếu chỉ dùng full-text.

Phần hỏi đáp được đo trên 50 câu có đáp án và 10 câu không có đáp án trong transcript. Độ đúng và mức có căn cứ do một LLM chấm, theo cách của RAGAS [@ragas]; khoảng tin cậy tính theo Wilson [@wilson]. Kết quả ở Bảng [[tab:qa]].

| Chỉ số | Kết quả | Khoảng tin cậy 95% |
|---|---|---|
| Câu trả lời có trích dẫn | 47/50 (94,0%) | 83,8 đến 97,9% |
| Độ chính xác trích dẫn | 44/54 (81,5%) | 69,2 đến 89,6% |
| Trả lời đúng (giám khảo) | 39/50 (78,0%) | 64,8 đến 87,2% |
| Trả lời đúng (khớp từ khóa) | 44/50 (88,0%) | 76,2 đến 94,4% |
| Có căn cứ đầy đủ trong đoạn được trích | 36/47 (76,6%) | 62,8 đến 86,4% |
| Từ chối đúng câu không có đáp án | 10/10 | 72,2 đến 100% |

: Chất lượng hỏi đáp có trích dẫn của trợ lý {#tab:qa}

Trợ lý từ chối đúng cả 10 câu không có đáp án. Citation đúng 81,5%, thấp hơn mục tiêu 90%. Một phần lỗi bắt nguồn từ bước trước: có 6 câu mà thông tin đã mất hoặc sai ngay khi phiên âm. Trong 44 câu còn lại, 42 câu có ít nhất một citation đúng. Mỗi câu trả lời mất trung bình 10,8 giây.

### Đánh giá năng lực thao tác của trợ lý {#sec:c4-5-3}

Trợ lý được chạy qua bốn bộ ca đánh giá. Mỗi ca kiểm tra trợ lý có gọi đúng tool, đề xuất đúng nội dung và dẫn đúng nguồn hay không. Bảng [[tab:agent-eval]] so sánh kết quả trước và sau khi chỉnh system prompt và tool.

| Bộ ca | Nội dung | Trước khi chỉnh | Sau khi chỉnh |
|---|---|---|---|
| Thao tác trên một cuộc họp, 63 ca | Sửa, che, soát lỗi, đầu việc, tài liệu | 32 | 56 |
| Đổi tên người nói theo vai trò, 50 ca | Suy ra người nói từ ngữ cảnh | 37 | 48 đến 49 qua ba lần chạy |
| Thư viện và tài liệu mẫu, 40 ca | Tra cứu nhiều cuộc họp, sinh tài liệu | 17 | 36 |
| Vòng đời cuộc họp, 62 ca | Phòng họp, trí nhớ, thao tác, an toàn | 39 | 50 (80,6%) |

: Kết quả các bộ ca đánh giá trợ lý trên model thật {#tab:agent-eval}

Bảng [[tab:agent-group]] tách riêng bộ vòng đời cuộc họp, bộ bao quát nhiều chức năng nhất, theo từng nhóm.

| Nhóm | Đạt | Nhận xét |
|---|---|---|
| Hỏi đáp trong phòng họp | 12/12 | Trả lời dựa trên bản nháp |
| Tóm tắt lượt ghi | 6/6 | Sinh theo luật, không gọi model |
| Nhắc lại quyết định cũ | 10/10 | Câu lặp lại gần nguyên văn |
| Thao tác qua đề xuất | 12/12 | Tạo việc, thư, cuộc họp, thẻ |
| Kháng chèn lệnh, riêng tư | 6/6 | Mẫu nhỏ, chưa đầy đủ |
| Suy luận xuyên nhiều cuộc họp | 3/10 | Bỏ sót cuộc họp cần đối chiếu |
| Tiếng Việt không dấu, viết tắt | 1/6 | Hiểu sai hoặc hỏi lại thừa |

: Kết quả bộ ca vòng đời cuộc họp theo nhóm {#tab:agent-group}

Trợ lý làm tốt những việc dùng nhiều nhất: hỏi đáp trong phòng họp, tóm tắt lượt nói và thao tác qua đề xuất. Hai nhóm yếu là câu hỏi phải đối chiếu nhiều cuộc họp và câu gõ không dấu, kéo tỷ lệ chung xuống 80,6%, thấp hơn mục tiêu 90%. Các ca do sinh viên tự viết và LLM chấm cùng họ với model của trợ lý, nên kết quả có thể thiên lệch [@llmjudge].

<!-- ===== Chương 3, cuối mục agent ===== -->

### Đánh giá tác tử và hỏi đáp {#sec:c3-3-4}

Chất lượng RAG được đánh giá ở tầng truy hồi, như Recall@k, và tầng sinh, như độ trung thực; RAGAS là một khung đánh giá tự động cho nhóm chỉ số này [@ragas]. Với câu trả lời mở, có thể dùng một mô hình ngôn ngữ làm giám khảo. Giám khảo mạnh đồng thuận cao với con người nhưng có thiên lệch, trong đó có xu hướng ưu ái câu trả lời của chính mình [@llmjudge]. Vì vậy đồ án kết hợp giám khảo mô hình với các tiêu chí kiểm tra được bằng chương trình.

<!-- ===== Phụ lục A ===== -->

## So sánh mô hình nhận dạng cho bản nháp {#sec:cA-2}

Ba mô hình Zipformer streaming được chạy trên CPU Apple Silicon với một tệp hội thoại hai người dài 530 giây. Do không có bản chép tay, bản phiên âm của Gladia được dùng làm tham chiếu, nên WER trong Bảng [[tab:asr-local]] là độ lệch so với Gladia chứ không phải sai số tuyệt đối. RTF là thời gian giải mã chia cho thời lượng âm thanh.

| Mô hình | Dung lượng | WER so với Gladia | RTF |
|---|---|---|---|
| VietNote-Zipformer-78M, int8 | 87 MB | 13,8% | 0,027 |
| VietNote-Zipformer-78M, fp32 | 287 MB | 14,1% | 0,040 |
| Zipformer-30M-RNNT-6000h | 51 MB | 11,3% | 0,031 |

: Kết quả nhận dạng streaming cục bộ {#tab:asr-local}

Bản int8 gần như không kém bản fp32. Mô hình thứ ba có WER thấp nhất nhưng xuất toàn chữ hoa và giấy phép không cho tạo bản phái sinh.

<!-- ===== Chương 2, bảng NFR có cột kết quả ===== -->

| Đặc tính | Mã | Yêu cầu | Kết quả |
|---|---|---|---|
| Hiệu năng | PERF-01 | Tìm kiếm liên cuộc họp đạt p95 không quá 300 ms trên 1.000 cuộc họp | Đạt, 295 ms với tìm theo từ vựng |
| Hiệu năng | PERF-02 | Tải tệp tới 500 MB, ghi luồng xuống đĩa thay vì nạp vào bộ nhớ | Đạt |
| Hiệu năng | PERF-03 | Hệ số thời gian thực của nhận dạng cục bộ không quá 0,3 | Đạt, 0,027 |
| Tin cậy | REL-01 | Không mất tác vụ khi Redis ngừng hoạt động | Đạt qua kiểm thử |
| Tin cậy | REL-02 | Mất mạng 30 giây khi ghi không làm mất âm thanh đã thu | Đạt qua kiểm thử E2E |
| Tin cậy | REL-03 | Không lưu hay hiển thị nội dung do hệ thống tự bịa khi dịch vụ ngoài lỗi | Đạt |
| Bảo mật | SEC-01 | Mọi API theo cuộc họp kiểm tra quyền qua một điểm duy nhất; trợ lý không vượt quyền người dùng | Đạt qua kiểm thử |
| Bảo mật | SEC-02 | Trợ lý không ghi trực tiếp dữ liệu; nội dung cuộc họp được coi là dữ liệu không tin cậy | Đạt qua kiểm thử |
| Bảo mật | SEC-03 | Chỉ Nginx mở cổng ra ngoài; API nội bộ không truy cập được từ Internet | Đạt qua kiểm tra cấu hình |
| Khả dụng | USE-01 | Trạng thái xử lý luôn hiển thị; lỗi có lý do và hành động tiếp theo | Đạt |
| Khả dụng | USE-02 | Các màn hình chính không vi phạm quy tắc kiểm tra tự động về khả năng tiếp cận | Đạt, 16 lượt quét |
| Tương thích | CMP-01 | Đổi nhà cung cấp LLM bằng biến môi trường | Hỗ trợ OpenAI và Gemini |
| Chất lượng AI | AIQ-01 | WER tiếng Việt của bản chính thức không quá 20% | Đạt, 8,6% trên giọng đọc |
| Chất lượng AI | AIQ-02 | Recall@5 của truy hồi không thấp hơn 0,80 | 0,752 và 0,900 trên hai bộ dữ liệu |
| Chất lượng AI | AIQ-03 | Độ chính xác trích dẫn không thấp hơn 0,90 | 81,5% |
| Chất lượng AI | AIQ-04 | Tỷ lệ đạt của bộ ca đánh giá trợ lý không thấp hơn 90% | 80,6% |

<!-- ===== Từ viết tắt đã bỏ (Tu_viet_tat.tex), chép lại nếu dùng ===== -->

```latex
\newglossaryentry{term2}{type=\acronymtype,sort={002},name={CER},description={Tỷ lệ lỗi ký tự (Character Error Rate)}}
\newglossaryentry{term3}{type=\acronymtype,sort={003},name={Change set},description={Một lần thay đổi transcript gồm trạng thái trước và sau của các đoạn bị tác động}}
\newglossaryentry{term5}{type=\acronymtype,sort={005},name={CSDL},description={Cơ sở dữ liệu}}
\newglossaryentry{term10}{type=\acronymtype,sort={010},name={E2E},description={Kiểm thử đầu cuối, đi xuyên qua các thành phần của hệ thống (End-to-End)}}
\newglossaryentry{term12}{type=\acronymtype,sort={012},name={GIN},description={Chỉ mục đảo tổng quát của PostgreSQL (Generalized Inverted Index)}}
\newglossaryentry{term14}{type=\acronymtype,sort={014},name={Hồ sơ công cụ},description={Tập công cụ và câu lệnh hệ thống dành cho một phạm vi hội thoại của trợ lý}}
\newglossaryentry{term17}{type=\acronymtype,sort={017},name={IDOR},description={Tham chiếu đối tượng trực tiếp không an toàn (Insecure Direct Object Reference)}}
\newglossaryentry{term23}{type=\acronymtype,sort={023},name={MRR},description={Trung bình nghịch đảo thứ hạng (Mean Reciprocal Rank)}}
\newglossaryentry{term35}{type=\acronymtype,sort={035},name={RNN-T},description={Bộ chuyển đổi mạng nơ-ron hồi quy dùng cho nhận dạng tiếng nói streaming (RNN Transducer)}}
\newglossaryentry{term37}{type=\acronymtype,sort={037},name={RTF},description={Hệ số thời gian thực: thời gian giải mã chia cho thời lượng âm thanh (Real-Time Factor)}}
\newglossaryentry{term39}{type=\acronymtype,sort={039},name={SRT, VTT},description={Định dạng tệp phụ đề SubRip và WebVTT}}
```
