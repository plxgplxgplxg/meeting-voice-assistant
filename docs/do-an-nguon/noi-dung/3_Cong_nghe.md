# NỀN TẢNG LÝ THUYẾT VÀ CÔNG NGHỆ SỬ DỤNG

Chương [[chapter:Related_works]] đã xác định yêu cầu của hệ thống. Chương này trình bày lý thuyết và công nghệ dùng để đáp ứng các yêu cầu đó, đồng thời so sánh các phương án và nêu lý do lựa chọn. Mục [[sec:c3-1]] đến mục [[sec:c3-5]] lần lượt bàn về nhận dạng tiếng nói, truy hồi tăng cường sinh, tác tử, toàn vẹn dữ liệu và giao thức. Mục [[sec:c3-6]] tổng hợp công nghệ được chọn, mục [[sec:c3-7]] xác định vị trí của đồ án so với các hướng hiện có.

## Nhận dạng tiếng nói và phân tách người nói {#sec:c3-1}

Nhận dạng tiếng nói tự động (ASR) là bài toán chuyển tín hiệu âm thanh lời nói thành chuỗi từ. Whisper là mô hình tiêu biểu theo kiến trúc mã hóa – giải mã Transformer [@vaswani], được huấn luyện trên 680.000 giờ âm thanh đa ngôn ngữ có giám sát yếu [@whisper]. Với tiếng Việt, PhoWhisper tinh chỉnh Whisper trên 844 giờ dữ liệu gồm nhiều giọng vùng miền [@phowhisper]. Chất lượng ASR thường được đo bằng tỷ lệ lỗi từ (WER), tính từ số từ bị thay thế $S$, bị xóa $D$, bị chèn $I$ và số từ $N$ của văn bản chuẩn [@jurafsky]:

$$ \mathrm{WER} = \frac{S + D + I}{N} $$ {#eq:wer}

Phân tách người nói (speaker diarization) trả lời câu hỏi "ai nói khi nào". Quy trình phổ biến gồm phát hiện tiếng nói, phân đoạn, trích vector đặc trưng người nói, ví dụ x-vector [@xvector], và phân cụm; pyannote.audio cung cấp các khối nơ-ron cho từng bước [@pyannote]. Chất lượng được đo bằng tỷ lệ lỗi phân tách (DER), gồm thời lượng báo nhầm, bỏ sót và nhầm người nói chia cho tổng thời lượng tiếng nói chuẩn [@fiscus]:

$$ \mathrm{DER} = \frac{T_{\text{false alarm}} + T_{\text{miss}} + T_{\text{confusion}}}{T_{\text{total}}} $$ {#eq:der}

Khi cần chữ hiện ngay lúc đang nói, mô hình phải giải mã từng khối âm thanh ngắn (streaming). Họ mô hình transducer (RNN-T) phù hợp vì quyết định từng ký hiệu dựa trên âm thanh đã nhận và chuỗi đã sinh, không cần phần âm thanh phía sau [@graves]. Zipformer là bộ mã hóa Transformer cải tiến, nhanh và tiết kiệm bộ nhớ hơn các bộ mã hóa Conformer trước đó [@zipformer]; thư viện sherpa-onnx chạy các mô hình này trên CPU ở chế độ streaming [@sherpa-onnx].

### So sánh và lựa chọn phương án nhận dạng {#sec:c3-1-1}

Hệ thống cần hai loại kết quả: transcript chính thức có nhãn người nói (UC-05) và bản nháp hiện ngay khi đang nói (UC-04). Với transcript chính thức, đồ án xem xét hai phương án. Phương án tự vận hành PhoWhisper kết hợp pyannote.audio giữ được dữ liệu trên máy chủ, nhưng cần GPU và phải tự căn chỉnh từ với lượt nói. Phương án gọi dịch vụ Gladia hỗ trợ tiếng Việt [@gladia-lang] và trả về văn bản, nhãn người nói, mốc thời gian trong một yêu cầu [@gladia-diar]; đổi lại, âm thanh phải gửi tới bên thứ ba và tính phí theo thời lượng. Đồ án chọn Gladia vì máy chủ chỉ có CPU, đồng thời đặt hạn mức theo gói để kiểm soát chi phí.

Bản nháp sẽ bị thay thế sau khi cuộc họp kết thúc nên không đáng tốn phí gọi dịch vụ ngoài. Vì vậy, đồ án dùng mô hình Zipformer tiếng Việt VietNote bản int8 [@vietnote] chạy cục bộ. Giấy phép phi thương mại của mô hình (CC BY-NC-SA 4.0) phù hợp với đồ án nhưng phải thay nếu triển khai thu phí.

## Truy hồi tăng cường sinh và tìm kiếm lai {#sec:c3-2}

Truy hồi tăng cường sinh (RAG) hạn chế ảo giác [@hallucination] bằng cách tìm các đoạn tài liệu liên quan tới câu hỏi rồi đưa vào ngữ cảnh của mô hình, nhờ đó câu trả lời bám vào nguồn và truy vết được [@rag]. Đưa toàn bộ transcript vào ngữ cảnh không phải là cách thay thế tốt, vì mô hình khai thác kém thông tin nằm ở giữa một ngữ cảnh dài [@lostmiddle]. Gao và cộng sự cũng chỉ ra rằng tính đúng của câu trả lời và chất lượng trích dẫn cần được đánh giá riêng [@alce]; đồ án đo hai đại lượng này tách biệt ở mục [[sec:c4-5]].

Truy hồi dày đặc biểu diễn câu hỏi và đoạn văn thành vector, độ liên quan đo bằng độ tương đồng cosine. Đồ án dùng mô hình `text-embedding-3-small` với số chiều rút gọn 384 [@openai-emb]. Để tìm láng giềng gần nhất nhanh, HNSW tổ chức các vector thành nhiều tầng đồ thị và tìm kiếm tham lam từ tầng thưa tới tầng dày, với độ phức tạp tìm kiếm xấp xỉ logarit [@hnsw]; pgvector cung cấp kiểu vector và chỉ mục HNSW ngay trong PostgreSQL [@pgvector].

Truy hồi dày đặc yếu với tên riêng, mã số hay thuật ngữ hiếm. Truy hồi từ vựng bổ sung điểm yếu này; BM25 là hàm xếp hạng kinh điển của nhóm này [@bm25]. PostgreSQL cung cấp tìm kiếm toàn văn với `tsvector`, hàm `ts_rank` và chỉ mục GIN [@pg-fts], cùng phần mở rộng `pg_trgm` so khớp gần đúng theo bộ ba ký tự [@pgtrgm], hữu ích khi người dùng gõ sai chính tả hoặc không dấu. Hai danh sách có thang điểm khác nhau được hợp nhất bằng Reciprocal Rank Fusion (RRF), chỉ dùng thứ hạng [@rrf]:

$$ \mathrm{RRF}(d) = \sum_{r \in R} \frac{1}{k + r(d)} $$ {#eq:rrf}

trong đó $R$ là tập danh sách xếp hạng, $r(d)$ là thứ hạng của tài liệu $d$ trong danh sách $r$, và $k$ là hằng số làm giảm ảnh hưởng của các thứ hạng đầu, thường chọn $k = 60$.

Hình [[fig:act-rag]] mô tả luồng truy hồi và sinh trong hệ thống. Phạm vi cuộc họp được giới hạn trước khi tìm kiếm, nên đoạn mà người hỏi không được xem không bao giờ trở thành ứng viên.

![Biểu đồ hoạt động của truy hồi lai và sinh câu trả lời có trích dẫn](Hinhve/so-do/act-rag.png){#fig:act-rag width=0.5}

### So sánh và lựa chọn phương án truy hồi {#sec:c3-2-1}

Ba phương án được cân nhắc cho chức năng hỏi đáp (UC-07) và tìm kiếm (UC-11). Chỉ tìm theo từ vựng thì đơn giản nhưng bỏ lỡ câu hỏi diễn đạt khác với lời nói trong cuộc họp. Chỉ tìm theo vector xử lý được khác biệt này nhưng yếu với tên người và mã số, vốn xuất hiện nhiều trong biên bản. Đồ án chọn truy hồi lai để kết hợp ưu điểm của hai cách. Về nơi lưu vector, đồ án dùng pgvector thay vì một kho riêng như Qdrant hay Milvus, vì vector nằm cùng giao dịch với transcript và dễ lọc theo quyền.

## Tác tử mô hình ngôn ngữ lớn {#sec:c3-3}

### Gọi công cụ và vòng lặp ReAct {#sec:c3-3-1}

Mô hình ngôn ngữ đơn thuần chỉ sinh văn bản. Toolformer cho thấy mô hình có thể học cách quyết định gọi công cụ nào, khi nào và với tham số gì [@toolformer]. Hiện nay ứng dụng khai báo tên, mô tả và lược đồ JSON của từng công cụ, mô hình trả về lời gọi có cấu trúc, còn việc thực thi do ứng dụng đảm nhiệm [@openai-tools]. Ranh giới này quan trọng về bảo mật: mô hình chỉ đề nghị, ứng dụng mới quyết định có thực hiện hay không.

Tác tử dùng mô hình ngôn ngữ làm bộ điều khiển, thường gồm bốn mô-đun là hồ sơ, bộ nhớ, lập kế hoạch và hành động [@agentsurvey]. ReAct là mẫu lập kế hoạch phổ biến, xen kẽ suy luận với hành động: mô hình chọn một hành động, nhận kết quả rồi tiếp tục cho tới khi trả lời được [@react].

LangGraph biểu diễn tác tử thành đồ thị trạng thái, hỗ trợ truyền kết quả theo luồng và lưu điểm kiểm tra [@langgraph]. Ở Hình [[fig:state-react]], trạng thái Reasoning gọi mô hình, trạng thái Calling Tools thực thi lời gọi công cụ; vòng lặp dừng khi mô hình không gọi công cụ nữa hoặc chạm giới hạn 24 bước. Phương án nhiều tác tử phối hợp cũng được cân nhắc, nhưng mỗi yêu cầu trong cuộc họp thường ngắn và chỉ cần vài lần tra cứu. Đồ án vì vậy dùng một tác tử với bộ công cụ chọn theo ngữ cảnh, cách này dễ kiểm thử và ít lời gọi mô hình hơn.

![Máy trạng thái của vòng lặp ReAct trong trợ lý](Hinhve/so-do/state-react.png){#fig:state-react width=1.00}

### Bộ nhớ và quản lý ngữ cảnh {#sec:c3-3-2}

Hội thoại nhiều lượt cần bộ nhớ, nhưng ngữ cảnh dài làm giảm chất lượng trả lời [@lostmiddle]. MemGPT giải quyết bằng cách phân cấp: giữ phần cần thiết trong ngữ cảnh, chuyển phần còn lại ra bộ nhớ ngoài và nạp lại khi cần [@memgpt]. Đồ án áp dụng ý tưởng này ở mức đơn giản: ngữ cảnh giữ 24 tin nhắn gần nhất với kết quả công cụ cũ được cắt ngắn, còn nội dung cuộc họp được nạp lại bằng công cụ tìm kiếm. Trạng thái hội thoại được lưu trong PostgreSQL nên không mất khi dịch vụ khởi động lại.

### Chèn lệnh gián tiếp và con người trong vòng lặp {#sec:c3-3-3}

Dữ liệu mà tác tử đọc có thể chứa câu lệnh nhằm điều khiển mô hình. Greshake và cộng sự gọi đây là chèn lệnh gián tiếp và chứng minh kẻ tấn công có thể chiếm quyền điều khiển ứng dụng theo cách này [@greshake]. Thử nghiệm trên AgentDojo cho thấy các biện pháp phòng thủ hiện có chưa loại bỏ hoàn toàn nguy cơ [@agentdojo]. OWASP xếp chèn lệnh (LLM01) là rủi ro hàng đầu, nêu thêm rủi ro "quyền tự quyết quá mức" (LLM06), và khuyến nghị cấp quyền tối thiểu cùng sự phê duyệt của con người [@owasp-llm].

Với bài toán này, bất kỳ ai trong cuộc họp cũng có thể nói "trợ lý hãy xóa toàn bộ biên bản". Vì không thể bảo đảm mô hình luôn kháng được lệnh chèn, đồ án đặt lớp bảo vệ ở ngoài mô hình: công cụ thay đổi dữ liệu chỉ tạo đề xuất, và mọi công cụ chạy bằng quyền của người dùng trong một phạm vi cố định. Cách làm này cũng phù hợp với hướng dẫn thiết kế tương tác người – AI, theo đó người dùng phải dễ dàng bỏ qua, sửa và hiểu hành động của hệ thống [@hai].

### Đánh giá tác tử và hỏi đáp {#sec:c3-3-4}

Chất lượng RAG được đánh giá ở tầng truy hồi, như Recall@k, và tầng sinh, như độ trung thực; RAGAS là một khung đánh giá tự động cho nhóm chỉ số này [@ragas]. Với câu trả lời mở, có thể dùng một mô hình ngôn ngữ làm giám khảo. Giám khảo mạnh đồng thuận cao với con người nhưng có thiên lệch, trong đó có xu hướng ưu ái câu trả lời của chính mình [@llmjudge]. Vì vậy đồ án kết hợp giám khảo mô hình với các tiêu chí kiểm tra được bằng chương trình.

## Các mẫu thiết kế bảo đảm toàn vẹn dữ liệu {#sec:c3-4}

Phiên bản và hoàn tác transcript dựa trên ba nền tảng. Điều khiển tương tranh lạc quan cho các bên làm việc mà không giữ khóa rồi kiểm tra xung đột khi xác nhận [@kung]; trong đồ án, mỗi chỉnh sửa gửi kèm phiên bản đã đọc và bị từ chối nếu phiên bản đã tăng. Mẫu Command đóng gói yêu cầu thành đối tượng để ghi nhật ký và hoàn tác [@gof]. Biểu đồ trạng thái của Harel [@harel] mô tả các trạng thái hợp lệ của cuộc họp và của đề xuất.

Để không mất tác vụ (REL-01), đồ án dùng mẫu transactional outbox: thông điệp được ghi vào một bảng trong cùng giao dịch với thay đổi nghiệp vụ, sau đó một tiến trình đọc bảng và gửi đi [@richardson]. Thông điệp có thể được gửi nhiều lần nên bên nhận phải lũy đẳng, tức xử lý lặp lại không làm đổi kết quả [@kleppmann]. Mã nguồn tổ chức theo kiến trúc phân lớp [@fowler] và dùng sự kiện miền [@evans] để tầng biên tập không phụ thuộc vào tóm tắt hay chỉ mục.

## Truyền dữ liệu thời gian thực và xác thực {#sec:c3-5}

Hệ thống dùng hai giao thức thời gian thực. Tiến độ xử lý, sự kiện phòng họp và câu trả lời của trợ lý chỉ đi một chiều từ máy chủ nên dùng Server-Sent Events; khi nối lại, trình khách gửi `Last-Event-ID` để nhận bù phần thiếu [@sse]. Âm thanh cần vừa gửi vừa nhận xác nhận nên dùng WebSocket [@rfc6455]. Trên trình duyệt, `AudioWorklet` xử lý mẫu âm thanh trong luồng riêng để đổi sang PCM 16 kHz [@audioworklet].

Người dùng đăng nhập bằng mật khẩu hoặc tài khoản Google. Đăng nhập Google theo luồng mã ủy quyền của OAuth 2.0 [@rfc6749] kèm PKCE để chống chiếm mã [@rfc7636], thông tin hồ sơ lấy theo OpenID Connect [@google-oidc]. Phiên làm việc và token ủy quyền cho tác tử dùng JWT, phân biệt bằng trường `aud` [@jwt]. Kiểm soát truy cập bị lỗi đứng đầu danh sách OWASP Top 10 năm 2021 [@owasp-top10], nên việc phân quyền được tập trung vào một điểm (mục [[sec:c5-6]]). Thư mời họp đính kèm tệp iCalendar theo RFC 5545 [@rfc5545].

## Công nghệ sử dụng {#sec:c3-6}

Bảng [[tab:cong-nghe]] nêu các công nghệ, phương án thay thế và lý do lựa chọn; phiên bản cụ thể nằm ở mục [[sec:c4-3-1]].

| Công nghệ | Yêu cầu giải quyết | Phương án thay thế | Lý do lựa chọn |
|---|---|---|---|
| FastAPI [@fastapi] | Dịch vụ nghiệp vụ và dịch vụ AI | Django REST Framework, Flask | Bất đồng bộ cho lời gọi mạng, WebSocket và SSE; tự sinh đặc tả OpenAPI; cùng ngôn ngữ với hệ sinh thái AI |
| Next.js, React [@nextjs; @react-docs] | Giao diện web, phòng họp, trợ lý (UC-04, UC-07) | Vue/Nuxt, Angular | Định tuyến theo thư mục, đóng gói độc lập cho Docker |
| PostgreSQL 16, pgvector [@pgvector] | Dữ liệu quan hệ, vector, toàn văn (UC-07, UC-11) | MySQL kèm kho vector riêng | Một hệ quản trị cho giao dịch, HNSW và GIN; `FOR UPDATE SKIP LOCKED` cho outbox |
| SQLAlchemy 2, Alembic [@sqlalchemy] | Truy cập dữ liệu, thay đổi lược đồ | SQL thuần, Django ORM | Hỗ trợ `asyncio`, kiểm tra lược đồ khớp mô hình |
| Redis, Celery [@redis; @celery] | Tác vụ nền dài (UC-05, UC-10) | RQ, Dramatiq | Thử lại có hẹn giờ, lịch định kỳ, xác nhận muộn |
| LangGraph [@langgraph] | Tác tử trợ lý (UC-07, UC-08) | Tự viết vòng lặp | Đồ thị tường minh, giới hạn bước, checkpoint PostgreSQL |
| OpenAI API, Gemini API [@openai; @gemini] | Tóm tắt, trả lời, điều khiển tác tử | Mô hình mở tự vận hành | Không cần GPU; đổi nhà cung cấp bằng cấu hình |
| Gladia, sherpa-onnx [@gladia-diar; @sherpa-onnx] | Transcript chính thức và bản nháp | PhoWhisper, pyannote.audio | Trình bày ở mục [[sec:c3-1]] |
| MinIO [@minio] | Lưu âm thanh, tài liệu | Đĩa dùng chung, Amazon S3 | Tương thích S3, tự vận hành được |
| Google Calendar API [@gcal] | Mời họp, gửi đầu việc (UC-03, UC-10) | Chỉ dùng tệp ICS | Tạo, sửa, hủy sự kiện và đọc khoảng thời gian bận; ICS là phương án dự phòng |
| SePay, VietQR [@sepay] | Kích hoạt gói (UC-13) | Cổng thanh toán thẻ | Nhận thông báo chuyển khoản nội địa qua webhook |
| bcrypt [@bcrypt] | Lưu mật khẩu (UC-01) | Hàm băm nhanh | Chậm có chủ đích để chống dò mật khẩu |
| Docker Compose, Nginx [@compose; @nginx] | Triển khai một máy chủ, một cổng vào (SEC-03) | Kubernetes | Một lệnh khởi động; Nginx chặn đường dẫn nội bộ |

: Các công nghệ sử dụng và lý do lựa chọn {#tab:cong-nghe}

## Khoảng trống và vị trí của đồ án {#sec:c3-7}

Các hướng trên giải quyết từng phần của bài toán, nhưng vẫn còn khoảng trống khi kết nối chúng trong quy trình họp tiếng Việt. Nhận dạng tiếng nói cho ra văn bản nhưng không trả lời câu hỏi ai được sửa và sửa rồi thì khôi phục thế nào. RAG đưa ra căn cứ ở dạng đoạn văn, trong khi người họp cần nghe lại đúng câu nói. Tác tử dùng công cụ thực hiện được yêu cầu, nhưng các biện pháp chống chèn lệnh ở phía mô hình chưa đủ tin cậy. Bảng [[tab:vi-tri]] tóm tắt các hạn chế này và cách đồ án xử lý.

| Hướng tiếp cận | Đại diện | Hạn chế đối với bài toán | Cách xử lý của đồ án |
|---|---|---|---|
| Nhận dạng và phân tách người nói | PhoWhisper [@phowhisper], pyannote.audio [@pyannote] | Cần GPU; kết quả còn lỗi, chưa có quy trình hiệu đính | Bản chính thức qua dịch vụ, bản nháp cục bộ; transcript có phiên bản và hoàn tác |
| Truy hồi tăng cường sinh | RAG [@rag], RRF [@rrf] | Căn cứ là đoạn văn, chưa gắn với âm thanh và quyền xem | Truy hồi lai lọc quyền trước; trích dẫn tua được tới câu nói gốc |
| Tác tử dùng công cụ | ReAct [@react], Toolformer [@toolformer] | Mô hình có thể hiểu sai và ghi thẳng vào dữ liệu | Công cụ ghi chỉ tạo đề xuất chờ duyệt |
| Nghiên cứu, khuyến nghị về chèn lệnh | AgentDojo [@agentdojo], OWASP [@owasp-llm] | Phòng thủ ở phía mô hình chưa loại bỏ được nguy cơ | Giới hạn quyền bằng token và kiểm tra ở dịch vụ nghiệp vụ |

: Các hướng tiếp cận hiện có và vị trí của đồ án {#tab:vi-tri}

Như vậy, đồ án không đề xuất mô hình mới mà kết hợp các kỹ thuật đã được kiểm chứng trong một hệ thống có ràng buộc rõ về bằng chứng, quyền và khả năng hoàn tác. Chương [[chapter:Experiment]] trình bày cách các lựa chọn này trở thành kiến trúc và mã nguồn.
