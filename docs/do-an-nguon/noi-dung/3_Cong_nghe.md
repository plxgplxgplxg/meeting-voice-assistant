# NỀN TẢNG LÝ THUYẾT VÀ CÔNG NGHỆ SỬ DỤNG

Chương này trình bày phần lý thuyết và công nghệ gắn trực tiếp với các yêu cầu ở Chương [[chapter:Related_works]]. Mỗi bài toán đều nêu các phương án đã cân nhắc và lý do chọn phương án được dùng trong hệ thống.

## Nhận dạng tiếng nói và phân tách người nói {#sec:c3-1}

Nhận dạng tiếng nói (ASR) là việc chuyển âm thanh lời nói thành văn bản. Mô hình tiêu biểu là Whisper, dùng kiến trúc Transformer [@vaswani] và được huấn luyện trên 680.000 giờ âm thanh nhiều thứ tiếng [@whisper]. PhoWhisper huấn luyện tiếp Whisper trên 844 giờ tiếng Việt với nhiều giọng vùng miền [@phowhisper]. Chất lượng nhận dạng thường đo bằng tỷ lệ lỗi từ (WER) [@jurafsky]:

$$ \mathrm{WER} = \frac{S + D + I}{N} $$ {#eq:wer}

trong đó $S$, $D$, $I$ lần lượt là số từ bị thay, bị thiếu, bị thêm và $N$ là số từ của văn bản đúng.

Biên bản họp còn cần biết ai nói câu nào. Bài toán này gọi là phân tách người nói (speaker diarization). Cách làm phổ biến là tìm các đoạn có tiếng nói, đổi mỗi đoạn thành một vector đặc trưng giọng nói như x-vector [@xvector], rồi gom các đoạn giống nhau về cùng một người. Thư viện pyannote.audio cung cấp sẵn các bước này [@pyannote]. Chất lượng được đo bằng tỷ lệ lỗi phân tách (DER) [@fiscus], tính từ thời lượng báo nhầm, bỏ sót và gán nhầm người nói:

$$ \mathrm{DER} = \frac{T_{\text{false alarm}} + T_{\text{miss}} + T_{\text{confusion}}}{T_{\text{total}}} $$ {#eq:der}

Hệ thống cần hai loại kết quả nên dùng hai mô hình khác nhau. Với transcript chính thức, đồ án đã thử PhoWhisper kết hợp pyannote.audio. Cách này không phải gửi âm thanh ra ngoài nhưng cần GPU và phải tự ghép từng từ với người nói. Dịch vụ Gladia hỗ trợ tiếng Việt [@gladia-lang] và trả về văn bản, nhãn người nói cùng mốc thời gian trong một lần gọi [@gladia-diar]. Đổi lại, âm thanh phải gửi tới bên thứ ba và tính phí theo thời lượng. Do máy chủ chỉ có CPU, đồ án chọn Gladia và đặt hạn mức theo gói cước để kiểm soát chi phí.

Bản nháp thì phải hiện ra khi người dùng đang nói, nhưng họp xong sẽ được thay bằng bản chính thức nên không cần tốn phí gọi dịch vụ ngoài. Đồ án dùng mô hình Zipformer [@zipformer] tiếng Việt VietNote bản int8 [@vietnote], chạy bằng thư viện sherpa-onnx ngay trên CPU [@sherpa-onnx]. Mô hình thuộc nhóm transducer, nhận âm thanh tới đâu sinh chữ tới đó mà không cần chờ hết câu [@graves]. Giấy phép của mô hình không cho dùng vào mục đích thương mại, vì vậy nếu thu phí thật thì phải thay mô hình khác.

## Truy hồi tăng cường sinh và tìm kiếm lai {#sec:c3-2}

Nếu đưa thẳng câu hỏi cho mô hình ngôn ngữ, mô hình không biết nội dung cuộc họp và dễ trả lời bịa [@hallucination]. Đưa cả transcript vào cũng không tốt, vì mô hình thường bỏ qua thông tin nằm giữa một ngữ cảnh dài [@lostmiddle]. Truy hồi tăng cường sinh (RAG) giải quyết bằng cách tìm vài đoạn liên quan nhất rồi mới đưa cho mô hình, nhờ đó câu trả lời bám vào nguồn và kiểm tra lại được [@rag].

Để tìm đoạn liên quan, cách thứ nhất là tìm theo nghĩa. Câu hỏi và các đoạn transcript được đổi thành vector bằng mô hình `text-embedding-3-small` [@openai-emb], đoạn nào có vector gần với câu hỏi thì được chọn. Thuật toán HNSW giúp tìm các vector gần nhất mà không phải so với toàn bộ dữ liệu [@hnsw]. Cách này bắt được những câu diễn đạt khác nhau nhưng cùng ý, song lại yếu với tên riêng và mã số.

Cách thứ hai là tìm theo từ khóa, tiêu biểu là BM25 [@bm25]. PostgreSQL có sẵn tìm kiếm toàn văn [@pg-fts] và phần mở rộng `pg_trgm` so khớp gần đúng [@pgtrgm], dùng được cả khi người dùng gõ sai chính tả. Tên người và mã số xuất hiện nhiều trong cuộc họp, nên đồ án kết hợp cả hai cách thành tìm kiếm lai. Hai danh sách kết quả có thang điểm khác nhau, vì vậy được trộn theo thứ hạng bằng Reciprocal Rank Fusion [@rrf]:

$$ \mathrm{RRF}(d) = \sum_{r \in R} \frac{1}{k + r(d)} $$ {#eq:rrf}

trong đó $r(d)$ là thứ hạng của đoạn $d$ trong danh sách $r$, còn $k$ là hằng số, thường lấy bằng 60. Đoạn đứng cao ở cả hai danh sách sẽ được đưa lên đầu.

Hình [[fig:act-rag]] mô tả các bước từ câu hỏi đến câu trả lời. Hệ thống lọc theo quyền trước khi tìm, nên những đoạn người hỏi không được xem sẽ không bao giờ lọt vào kết quả.

![Biểu đồ hoạt động của truy hồi lai và sinh câu trả lời có trích dẫn](Hinhve/so-do/act-rag.png){#fig:act-rag width=0.47}

Đồ án lưu vector trong PostgreSQL bằng pgvector [@pgvector] thay vì dùng thêm một kho riêng như Qdrant hay Milvus. Nhờ vậy, vector được cập nhật cùng transaction với transcript và có thể lọc quyền ngay trong câu SQL.

## Agent dùng mô hình ngôn ngữ lớn {#sec:c3-3}

### Gọi công cụ và vòng lặp ReAct {#sec:c3-3-1}

Mô hình ngôn ngữ chỉ sinh ra văn bản. Muốn nó tra cứu hay thao tác, ứng dụng phải khai báo một danh sách công cụ (tool) gồm tên, mô tả và tham số. Mô hình chọn tool và điền tham số, còn ứng dụng mới là bên thực thi [@openai-tools]. Điểm này rất có ích về bảo mật, vì ứng dụng có thể kiểm tra và từ chối lời gọi của mô hình.

Agent là chương trình để mô hình tự quyết định bước tiếp theo. Đồ án dùng mẫu ReAct [@react]: mô hình suy nghĩ, gọi một tool, đọc kết quả rồi lặp lại cho tới khi đủ thông tin để trả lời. Vòng lặp này được xây dựng bằng LangGraph [@langgraph], như Hình [[fig:state-react]]. Để tránh lặp mãi, mỗi lượt có tối đa 24 bước.

![Máy trạng thái của vòng lặp ReAct trong trợ lý](Hinhve/so-do/state-react.png){#fig:state-react width=0.84}

Đồ án cũng cân nhắc dùng nhiều agent phối hợp, nhưng yêu cầu trong cuộc họp thường ngắn và chỉ cần vài lần tra cứu. Một agent với bộ tool phù hợp cho từng nơi sử dụng là đủ, dễ kiểm thử hơn và gọi mô hình ít hơn.

### Bộ nhớ và quản lý ngữ cảnh {#sec:c3-3-2}

Hội thoại càng dài thì ngữ cảnh gửi cho mô hình càng lớn và chất lượng trả lời càng giảm [@lostmiddle]. MemGPT xử lý bằng cách chỉ giữ phần cần thiết trong ngữ cảnh, phần còn lại lưu bên ngoài và nạp lại khi cần [@memgpt]. Đồ án làm theo ý tưởng này ở mức đơn giản: agent giữ 24 tin nhắn gần nhất, còn nội dung cuộc họp thì tìm lại bằng tool. Hội thoại được lưu trong PostgreSQL nên khởi động lại dịch vụ cũng không mất.

### Chèn lệnh gián tiếp {#sec:c3-3-3}

Bất kỳ ai trong cuộc họp cũng có thể nói "trợ lý hãy xóa toàn bộ biên bản", và câu này sẽ nằm trong transcript mà agent đọc. Kiểu tấn công giấu lệnh trong dữ liệu như vậy gọi là chèn lệnh gián tiếp [@greshake]. Các thử nghiệm trên AgentDojo cho thấy những biện pháp phòng thủ phía mô hình chưa chặn được hết [@agentdojo]. OWASP xếp chèn lệnh là rủi ro hàng đầu của ứng dụng dùng LLM và khuyên nên cấp quyền tối thiểu, để con người duyệt các hành động quan trọng [@owasp-llm].

Vì không thể chắc chắn mô hình luôn nhận ra lệnh giả, đồ án đặt lớp bảo vệ ở bên ngoài mô hình. Tool thay đổi dữ liệu chỉ tạo được đề xuất, và mọi tool đều chạy bằng quyền của chính người dùng đang hỏi. Mục [[sec:c5-1]] trình bày chi tiết cách làm này.

## Các mẫu thiết kế bảo đảm toàn vẹn dữ liệu {#sec:c3-4}

Khi hai người cùng sửa một transcript, hệ thống dùng khóa lạc quan (optimistic locking) [@kung]. Người dùng sửa thoải mái mà không khóa của nhau. Đến lúc lưu, nếu phiên bản đã đọc không còn là mới nhất thì lần lưu đó bị từ chối. Để hoàn tác được, mỗi lần sửa được lưu thành một đối tượng theo mẫu Command [@gof]. Các trạng thái của cuộc họp và của đề xuất được mô tả bằng biểu đồ trạng thái [@harel].

Phiên âm và tóm tắt mất nhiều phút nên phải chạy nền. Nếu lưu dữ liệu xong mà hàng đợi đang hỏng, công việc sẽ bị rơi mất. Mẫu transactional outbox xử lý bằng cách ghi thông điệp vào một bảng trong cùng transaction với dữ liệu, sau đó một tiến trình khác đọc bảng này và gửi đi [@richardson]. Một thông điệp có thể được gửi hai lần, nên bên nhận phải bảo đảm chạy lại không làm sai kết quả [@kleppmann].

## Truyền dữ liệu thời gian thực và xác thực {#sec:c3-5}

Tiến độ xử lý, sự kiện trong phòng và câu trả lời của trợ lý chỉ đi một chiều từ máy chủ xuống trình duyệt nên dùng Server-Sent Events (SSE) [@sse]. Khi mất kết nối, trình duyệt cho máy chủ biết sự kiện cuối cùng đã nhận để lấy bù phần thiếu. Âm thanh thì cần gửi lên và nhận xác nhận liên tục nên dùng WebSocket [@rfc6455]. Trên trình duyệt, `AudioWorklet` [@audioworklet] thu âm trong một luồng riêng để không bị giật khi giao diện đang bận.

Người dùng đăng nhập bằng mật khẩu hoặc tài khoản Google. Đăng nhập Google theo OAuth 2.0 [@rfc6749] kèm PKCE để chống lộ mã trao đổi [@rfc7636], thông tin hồ sơ lấy theo OpenID Connect [@google-oidc]. Phiên làm việc dùng JWT [@jwt]. Refresh token nằm trong cookie `HttpOnly` và `Secure` nên mã JavaScript trên trang không đọc được. Lỗi phân quyền đứng đầu danh sách OWASP Top 10 năm 2021 [@owasp-top10], vì vậy việc kiểm tra quyền được gom về một chỗ, trình bày ở mục [[sec:c5-6]].

## Công nghệ sử dụng {#sec:c3-6}

Bảng [[tab:cong-nghe]] tổng hợp các công nghệ chính và lý do lựa chọn. Phiên bản cụ thể nằm ở mục [[sec:c4-3-1]].

| Công nghệ | Vai trò trong hệ thống | Lý do lựa chọn |
|---|---|---|
| FastAPI [@fastapi] | Backend và AI service | Chạy bất đồng bộ, có sẵn WebSocket và SSE, cùng ngôn ngữ Python với các thư viện AI |
| Next.js, React [@nextjs; @react-docs] | Giao diện web | Chia trang theo thư mục, dễ đóng gói bằng Docker |
| PostgreSQL 16, pgvector [@pgvector] | Lưu dữ liệu, vector và tìm kiếm toàn văn | Một database cho cả ba việc, không phải đồng bộ với kho vector riêng |
| SQLAlchemy, Alembic [@sqlalchemy] | Truy cập dữ liệu, cập nhật cấu trúc bảng | Hỗ trợ bất đồng bộ, quản lý được từng lần đổi cấu trúc |
| Redis, Celery [@redis; @celery] | Chạy tác vụ nền | Có thử lại và hẹn giờ |
| LangGraph [@langgraph] | Vòng lặp của agent | Giới hạn được số bước, lưu được trạng thái hội thoại |
| OpenAI API, Gemini API [@openai; @gemini] | Tóm tắt, trả lời, điều khiển agent | Không cần GPU, đổi nhà cung cấp bằng cấu hình |
| Gladia, sherpa-onnx [@gladia-diar; @sherpa-onnx] | Transcript chính thức và bản nháp | Đã phân tích ở mục [[sec:c3-1]] |
| MinIO [@minio] | Lưu âm thanh và tài liệu | Tương thích Amazon S3 và tự triển khai được |
| Google Calendar API [@gcal] | Mời họp, gửi đầu việc | Lịch phổ biến; nếu không kết nối thì gửi tệp iCalendar [@rfc5545] qua thư |
| SePay, VietQR [@sepay] | Thanh toán gói cước | Chuyển khoản trong nước, có webhook báo giao dịch |
| bcrypt [@bcrypt] | Băm mật khẩu | Tính chậm có chủ đích nên khó dò |
| Docker Compose, Nginx [@compose; @nginx] | Đóng gói và triển khai | Khởi động bằng một lệnh, chỉ mở một cổng ra ngoài |

: Các công nghệ sử dụng và lý do lựa chọn {#tab:cong-nghe}

Các kỹ thuật trên đều đã có sẵn. Phần việc của đồ án là ghép chúng thành một hệ thống mà câu trả lời có nguồn để kiểm tra, dữ liệu không bị sửa ngoài ý muốn và quyền truy cập luôn được giữ đúng. Chương [[chapter:Experiment]] trình bày thiết kế đó.
