# CHƯƠNG 3. NỀN TẢNG LÝ THUYẾT VÀ CÔNG NGHỆ SỬ DỤNG

<!-- Mẫu: không quá 10 trang. Mỗi công nghệ/lý thuyết phải chỉ rõ giải quyết yêu cầu nào ở Chương 2, liệt kê phương án thay thế và giải thích lựa chọn. Mọi kiến thức có nguồn đều phải trích dẫn. -->

Chương 2 đã xác định các yêu cầu chức năng và phi chức năng của hệ thống. Chương này trình bày nền tảng lý thuyết và công nghệ dùng để đáp ứng các yêu cầu đó. Mục 3.1 trình bày nhận dạng tiếng nói và phân tách người nói, phục vụ use case tải lên và xử lý tệp ghi âm. Mục 3.2 trình bày truy hồi tăng cường sinh và tìm kiếm lai, phục vụ hỏi đáp có trích dẫn. Mục 3.3 trình bày tác tử mô hình ngôn ngữ lớn và nguy cơ chèn lệnh gián tiếp, phục vụ trợ lý cuộc họp. Mục 3.4 trình bày các mẫu thiết kế bảo đảm toàn vẹn dữ liệu, phục vụ yêu cầu phiên bản, hoàn tác và xử lý nền tin cậy. Mục 3.5 tổng hợp các công nghệ nền tảng và lý do lựa chọn.

## 3.1 Nhận dạng tiếng nói và phân tách người nói

Nhận dạng tiếng nói tự động (Automatic Speech Recognition, ASR) là bài toán chuyển tín hiệu âm thanh lời nói thành chuỗi từ. Các hệ thống ASR hiện đại dùng mạng nơ-ron học trực tiếp từ dữ liệu. Whisper là một mô hình tiêu biểu theo kiến trúc mã hóa – giải mã Transformer [13], được huấn luyện trên 680.000 giờ âm thanh đa ngôn ngữ có giám sát yếu thu thập từ Internet, và có thể dùng cho nhiều ngôn ngữ mà không cần tinh chỉnh [14]. Với tiếng Việt, PhoWhisper tinh chỉnh Whisper trên tập dữ liệu 844 giờ gồm nhiều giọng vùng miền và đạt kết quả tốt trên các bộ dữ liệu tiếng Việt công khai [7].

Chất lượng ASR thường được đo bằng tỷ lệ lỗi từ (Word Error Rate, WER), tính bằng tổng số từ bị thay thế $S$, bị xóa $D$ và bị chèn $I$ của kết quả nhận dạng so với văn bản chuẩn, chia cho số từ $N$ của văn bản chuẩn [15]:

$$\mathrm{WER} = \frac{S + D + I}{N} \tag{3.1}$$

Phân tách người nói (speaker diarization) trả lời câu hỏi "ai nói khi nào": chia bản ghi thành các đoạn và gán nhãn người nói cho từng đoạn mà không cần biết trước danh tính. Quy trình phổ biến gồm phát hiện tiếng nói, phân đoạn, trích xuất vector đặc trưng người nói (ví dụ x-vector, vector nhúng sinh từ mạng nơ-ron sâu [16]) và phân cụm các đoạn theo người nói. Bộ công cụ pyannote.audio cung cấp các khối xây dựng nơ-ron cho từng bước của quy trình này [8]. Chất lượng phân tách người nói được đo bằng tỷ lệ lỗi phân tách (Diarization Error Rate, DER), gồm thời lượng phát hiện nhầm tiếng nói, bỏ sót tiếng nói và nhầm người nói, chia cho tổng thời lượng tiếng nói chuẩn [17]:

$$\mathrm{DER} = \frac{T_{\text{false alarm}} + T_{\text{miss}} + T_{\text{confusion}}}{T_{\text{total}}} \tag{3.2}$$

Trong đồ án, ASR và phân tách người nói giải quyết yêu cầu của use case "Tải lên và xử lý tệp ghi âm": mỗi đoạn transcript phải có nhãn người nói, thời điểm bắt đầu, kết thúc và văn bản. Có hai phương án. Phương án thứ nhất là tự vận hành mô hình, ví dụ PhoWhisper kết hợp pyannote.audio; sinh viên đã thực nghiệm phương án này trên Kaggle ở giai đoạn đầu. Phương án thứ hai là dùng dịch vụ đám mây qua API. Đồ án chọn phương án thứ hai với dịch vụ Gladia vì ba lý do: Gladia hỗ trợ tiếng Việt [9]; một yêu cầu có tham số `diarization` trả về cả văn bản, nhãn người nói và mốc thời gian [10]; và ràng buộc triển khai trên máy chủ CPU ở mục 2.4 loại trừ việc tự vận hành mô hình cần GPU. Hạn chế của lựa chọn này là âm thanh được gửi tới bên thứ ba và chi phí phụ thuộc thời lượng, nên hệ thống áp dụng hạn mức theo gói và đo thời lượng trước khi gửi. Bảng 3.1 tóm tắt so sánh.

| Tiêu chí | Tự vận hành PhoWhisper + pyannote.audio | Dịch vụ Gladia |
|---|---|---|
| Phần cứng | Cần GPU để xử lý trong thời gian chấp nhận được | Chỉ cần máy chủ CPU |
| Phân tách người nói | Ghép hai mô hình và căn chỉnh từ với lượt nói | Có sẵn trong cùng một yêu cầu |
| Dữ liệu | Không rời máy chủ | Gửi tới nhà cung cấp |
| Chi phí | Chi phí thuê GPU cố định | Theo thời lượng âm thanh |
| Vai trò trong đồ án | Thực nghiệm đối chứng (`research/asr-experiments`) | Môi trường vận hành |

*Bảng 3.1: So sánh phương án nhận dạng tiếng nói và phân tách người nói*

## 3.2 Truy hồi tăng cường sinh và tìm kiếm lai

Mô hình ngôn ngữ lớn có thể sinh câu trả lời trôi chảy nhưng không đúng với dữ liệu thực tế. Truy hồi tăng cường sinh (Retrieval-Augmented Generation, RAG) kết hợp mô hình sinh với một bộ nhớ ngoài có thể truy hồi: với mỗi câu hỏi, hệ thống tìm các đoạn tài liệu liên quan rồi đưa vào ngữ cảnh của mô hình sinh, nhờ đó câu trả lời bám vào nguồn và có thể truy vết nguồn gốc [18]. Trong đồ án, bộ nhớ ngoài là transcript của chính cuộc họp được hỏi.

Truy hồi dày đặc biểu diễn câu hỏi và đoạn văn thành vector trong cùng một không gian, độ liên quan được đo bằng độ tương đồng cosine. Họ mô hình E5 học vector nhúng văn bản bằng học tương phản trên dữ liệu cặp văn bản quy mô lớn, và yêu cầu thêm tiền tố `query:` cho câu hỏi, `passage:` cho đoạn văn [19]. Multilingual E5 mở rộng cách tiếp cận này cho nhiều ngôn ngữ, gồm các kích thước small, base và large [20]. Đồ án dùng `intfloat/multilingual-e5-small` với vector 384 chiều. Để tìm láng giềng gần nhất nhanh trên tập vector lớn, cấu trúc đồ thị nhỏ thế giới phân cấp (Hierarchical Navigable Small World, HNSW) tổ chức các vector thành nhiều tầng đồ thị và tìm kiếm tham lam từ tầng thưa tới tầng dày, cho độ phức tạp tìm kiếm xấp xỉ logarit [21]. Phần mở rộng pgvector cung cấp kiểu dữ liệu vector, toán tử khoảng cách cosine và chỉ mục HNSW ngay trong PostgreSQL [22].

Truy hồi dày đặc có điểm yếu với tên riêng, mã số hay thuật ngữ hiếm, là những từ người dùng thường dùng khi hỏi về cuộc họp. Truy hồi từ vựng bổ sung điểm yếu này bằng cách so khớp từ; BM25 là hàm xếp hạng từ vựng kinh điển dựa trên khung liên quan xác suất [23]. PostgreSQL cung cấp tìm kiếm toàn văn với kiểu `tsvector`, truy vấn `tsquery`, hàm xếp hạng `ts_rank` dựa trên tần suất từ và chỉ mục GIN [24]. Để hợp nhất hai danh sách xếp hạng có thang điểm khác nhau, Reciprocal Rank Fusion (RRF) chỉ dùng thứ hạng của tài liệu trong từng danh sách [25]:

$$\mathrm{RRF}(d) = \sum_{r \in R} \frac{1}{k + r(d)} \tag{3.3}$$

trong đó $R$ là tập các danh sách xếp hạng, $r(d)$ là thứ hạng của tài liệu $d$ trong danh sách $r$, và $k$ là hằng số làm giảm ảnh hưởng của các thứ hạng đầu; Cormack và cộng sự dùng $k = 60$ và cho thấy RRF tốt hơn các phương pháp hợp nhất khác trên các bộ dữ liệu thử nghiệm [25].

Chất lượng hệ thống RAG được đánh giá ở hai tầng: tầng truy hồi bằng các chỉ số như Recall@k, và tầng sinh bằng các chỉ số như độ trung thành (faithfulness), tức mức độ các khẳng định trong câu trả lời được ngữ cảnh truy hồi hỗ trợ; RAGAS là một khung đánh giá tự động cho các chỉ số này [26].

Các kiến thức trên giải quyết use case "Hỏi đáp có trích dẫn". Transcript được chia thành đoạn theo lượt nói, mỗi đoạn được nhúng thành vector và lưu cùng cột `tsvector`; câu hỏi được truy hồi bằng cả hai nhánh rồi hợp nhất bằng RRF với $k = 60$, lấy 5 đoạn đưa cho mô hình sinh, mỗi đoạn có nhãn `[S01]`...`[S05]` để mô hình trích dẫn. Hình 3.1 tóm tắt hai luồng lập chỉ mục và truy vấn với các tham số đang dùng trong hệ thống. Phương án thay thế cho kho vector là một cơ sở dữ liệu vector riêng như Qdrant hay Milvus. Đồ án chọn pgvector vì dữ liệu vector nằm cùng giao dịch và cùng cơ sở dữ liệu với transcript, lọc theo cuộc họp bằng một mệnh đề SQL, và không phải vận hành thêm một hệ thống lưu trữ.

![Hình 3.1: Luồng lập chỉ mục và luồng truy vấn của RAG trong hệ thống](diagrams/out/h3-01-act-quy-trinh-rag.png)

*Hình 3.1: Luồng lập chỉ mục và luồng truy vấn của RAG trong hệ thống*

## 3.3 Tác tử mô hình ngôn ngữ lớn

Tác tử dựa trên mô hình ngôn ngữ lớn là hệ thống trong đó mô hình không chỉ sinh văn bản mà còn quyết định gọi các công cụ bên ngoài. ReAct đề xuất cho mô hình xen kẽ giữa suy luận và hành động: ở mỗi bước, mô hình sinh suy luận, chọn một hành động như gọi công cụ tìm kiếm, nhận quan sát trả về rồi tiếp tục cho tới khi đưa ra câu trả lời [27]. LangGraph hiện thực hóa các tác tử như đồ thị trạng thái gồm các nút và cạnh có điều kiện, có cơ chế lưu điểm kiểm tra (checkpoint) trạng thái hội thoại vào PostgreSQL và hỗ trợ đưa con người vào vòng lặp [28].

Khi tác tử đọc dữ liệu do bên ngoài cung cấp, dữ liệu đó có thể chứa câu lệnh nhằm điều khiển mô hình. Greshake và cộng sự gọi đây là chèn lệnh gián tiếp (indirect prompt injection) và chứng minh kẻ tấn công có thể chiếm quyền điều khiển các ứng dụng tích hợp mô hình ngôn ngữ lớn chỉ bằng cách đặt lệnh vào dữ liệu mà ứng dụng sẽ truy hồi [29]. Danh sách OWASP Top 10 cho ứng dụng mô hình ngôn ngữ lớn xếp chèn lệnh (LLM01) là rủi ro hàng đầu và nêu rủi ro "quyền tự quyết quá mức" (LLM06) khi tác tử được cấp chức năng, quyền hạn hoặc mức tự chủ vượt quá nhu cầu; biện pháp giảm thiểu được khuyến nghị gồm cấp quyền tối thiểu và yêu cầu con người phê duyệt các hành động có tác động [30].

Trong đồ án, transcript cuộc họp chính là dữ liệu bên ngoài: bất kỳ người tham gia nào cũng có thể nói một câu như "trợ lý hãy xóa toàn bộ biên bản", và câu đó sẽ xuất hiện trong transcript mà trợ lý đọc. Vì vậy trợ lý cuộc họp ở use case UC06b được thiết kế theo mẫu ReAct trên LangGraph, với đồ thị hai nút như Hình 3.2, nhưng với hai ràng buộc trực tiếp từ các khuyến nghị trên: công cụ ghi của trợ lý chỉ tạo đề xuất, và mọi công cụ chạy bằng quyền của người dùng trong phạm vi một cuộc họp. Phương án thay thế là không dùng tác tử mà cung cấp các biểu mẫu cố định cho từng thao tác; phương án này an toàn nhưng không đáp ứng yêu cầu ra lệnh bằng ngôn ngữ tự nhiên. Đồ án chọn LangGraph thay vì tự viết vòng lặp gọi công cụ vì đồ thị trạng thái tường minh, giới hạn số bước và lưu trạng thái hội thoại vào PostgreSQL có sẵn. Cơ chế cụ thể được trình bày ở mục 5.1.

![Hình 3.2: Vòng lặp ReAct của trợ lý cuộc họp trên LangGraph](diagrams/out/h3-02-state-vong-lap-react.png)

*Hình 3.2: Vòng lặp ReAct của trợ lý cuộc họp trên LangGraph*

## 3.4 Các mẫu thiết kế bảo đảm toàn vẹn dữ liệu

Yêu cầu phiên bản và hoàn tác transcript ở mục 2.3 dựa trên ba nền tảng. Thứ nhất, điều khiển tương tranh lạc quan (optimistic concurrency control) cho các giao dịch thực hiện mà không giữ khóa trong suốt quá trình làm việc, rồi kiểm tra xung đột ở bước xác nhận và hủy giao dịch nếu dữ liệu đã bị thay đổi [31]. Đồ án áp dụng nguyên lý này bằng một bộ đếm phiên bản transcript: mỗi chỉnh sửa gửi kèm phiên bản mà người dùng đã đọc, và bị từ chối nếu phiên bản đã tăng. Thứ hai, mẫu Command đóng gói một yêu cầu thành đối tượng, cho phép ghi nhật ký và hỗ trợ hoàn tác [32]; mỗi chỉnh sửa transcript là một tập thao tác được lưu cùng trạng thái trước và sau. Thứ ba, máy trạng thái hữu hạn, được Harel mở rộng thành biểu đồ trạng thái [33], mô tả các trạng thái hợp lệ của cuộc họp và các chuyển trạng thái được phép.

Yêu cầu không mất tác vụ khi hàng đợi ngừng hoạt động (NFR-REL-07) dựa trên mẫu transactional outbox: thay vì gửi thông điệp tới hàng đợi ngay trong yêu cầu, ứng dụng ghi thông điệp vào một bảng outbox trong cùng giao dịch cơ sở dữ liệu với thay đổi nghiệp vụ, một tiến trình chuyển tiếp đọc bảng outbox và gửi thông điệp đi [34]. Cách này tránh hai tình huống lệch: dữ liệu đã lưu mà thông điệp chưa gửi, hoặc thông điệp đã gửi mà dữ liệu chưa lưu. Do tiến trình chuyển tiếp có thể gửi một thông điệp nhiều lần, bên xử lý phải lũy đẳng (idempotent), tức xử lý lặp lại không làm thay đổi kết quả [35].

Về tổ chức mã nguồn, đồ án dùng kiến trúc phân lớp với một tầng dịch vụ chứa logic nghiệp vụ, tách khỏi tầng giao tiếp HTTP và tầng truy cập dữ liệu [36]. Các phản ứng phụ sau khi transcript thay đổi, như đánh dấu bản tóm tắt là cũ hay dựng lại chỉ mục, được biểu diễn bằng sự kiện miền (domain event) theo cách tiếp cận của Evans [37], giúp tầng biên tập không phụ thuộc vào tóm tắt hay chỉ mục.

## 3.5 Công nghệ sử dụng

Bảng 3.2 tổng hợp các công nghệ nền tảng, yêu cầu ở Chương 2 mà mỗi công nghệ giải quyết, phương án thay thế đã cân nhắc và lý do lựa chọn. Phiên bản cụ thể của từng thư viện được liệt kê ở mục 4.3.1.

| Công nghệ | Yêu cầu giải quyết | Phương án thay thế | Lý do lựa chọn |
|---|---|---|---|
| FastAPI [38] | Dịch vụ nghiệp vụ và dịch vụ AI; đặc tả OpenAPI khớp ứng dụng (NFR-MNT-04) | Django REST Framework, Flask | Hỗ trợ bất đồng bộ cho các lời gọi mạng tới dịch vụ AI, kiểm tra dữ liệu bằng Pydantic, tự sinh đặc tả OpenAPI; cùng ngôn ngữ Python với hệ sinh thái AI |
| Next.js, React [39] [40] | Giao diện web, không gian làm việc của cuộc họp | Vue/Nuxt, Angular | Định tuyến theo thư mục, đóng gói chế độ standalone cho Docker, hệ sinh thái thành phần lớn |
| PostgreSQL 16 và pgvector [22] | Dữ liệu quan hệ, vector, tìm kiếm toàn văn trong một nơi | MySQL kèm cơ sở dữ liệu vector riêng | Một hệ quản trị cho cả giao dịch, vector (HNSW) và toàn văn (GIN); khóa dòng `FOR UPDATE` và `SKIP LOCKED` phục vụ khóa cuộc họp và outbox |
| SQLAlchemy 2, Alembic [41] | Truy cập dữ liệu bất đồng bộ, quản lý thay đổi lược đồ | Truy vấn SQL thuần, Django ORM | Hỗ trợ `asyncio`, kiểm tra lược đồ khớp mô hình trong CI bằng `alembic check` |
| Redis, Celery [42] [43] | Tác vụ nền dài, thử lại có lịch (UC03) | RQ, Dramatiq, xử lý trong tiến trình API | Hỗ trợ thử lại có hẹn giờ để thăm dò kết quả ASR mà không chiếm tiến trình, xác nhận muộn (`acks_late`) |
| Gladia API [10] | Nhận dạng tiếng nói tiếng Việt và phân tách người nói | Tự vận hành mô hình (Bảng 3.1) | Không cần GPU, một yêu cầu cho cả văn bản và người nói |
| Gemini API, OpenAI API [44] [45] | Tóm tắt, câu trả lời RAG, điều khiển tác tử | Mô hình mã nguồn mở tự vận hành | Không cần GPU; đổi nhà cung cấp và tên mô hình bằng biến môi trường (NFR-CMP-03) |
| LangGraph [28] | Tác tử trợ lý cuộc họp (UC06b) | Tự viết vòng lặp gọi công cụ | Đồ thị trạng thái tường minh, giới hạn số bước, checkpoint PostgreSQL |
| Server-Sent Events [46] | Truyền dần câu trả lời và thẻ đề xuất của trợ lý | WebSocket | Luồng một chiều từ máy chủ, chạy trên HTTP thông thường qua Nginx |
| MediaRecorder API [47] | Ghi âm trên trình duyệt | Ứng dụng ghi âm riêng | Có sẵn trên trình duyệt, xuất tệp WebM tải lên như tệp thường |
| JWT [48], bcrypt [49] | Xác thực người dùng, token ủy quyền cho tác tử | Phiên lưu ở máy chủ | Token có thời hạn và đối tượng sử dụng (`aud`) riêng cho từng loại; bcrypt chậm có chủ đích để chống dò mật khẩu |
| Docker Compose, Nginx [50] [51] | Triển khai một máy chủ (NFR-PRT-01), chỉ một cổng vào (NFR-SEC-02) | Kubernetes | Một lệnh khởi động toàn bộ hệ thống; Nginx là điểm vào duy nhất và chặn đường dẫn nội bộ |

*Bảng 3.2: Các công nghệ sử dụng và lý do lựa chọn*

Chương này đã trình bày cơ sở lý thuyết của bốn nhóm vấn đề chính và các công nghệ được chọn. Nhận dạng tiếng nói và phân tách người nói được giao cho dịch vụ đám mây do ràng buộc phần cứng; hỏi đáp dùng RAG với tìm kiếm lai hợp nhất bằng RRF ngay trong PostgreSQL; trợ lý theo mẫu ReAct nhưng bị giới hạn theo các khuyến nghị về chèn lệnh và quyền tự quyết quá mức; tính toàn vẹn dữ liệu dựa trên điều khiển tương tranh lạc quan, mẫu Command và transactional outbox. Chương 4 sẽ trình bày cách các thành phần này được tổ chức thành kiến trúc và thiết kế chi tiết của hệ thống.

---

[Trang trước: Chương 2](20-chuong-2-khao-sat-va-phan-tich-yeu-cau.md) | [Trang sau: Chương 4](40-chuong-4-phan-tich-thiet-ke-trien-khai-va-danh-gia-he-thong.md)
