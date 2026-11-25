# CHƯƠNG 2. KHẢO SÁT VÀ PHÂN TÍCH YÊU CẦU

<!-- Mẫu: chương dài 9-11 trang; dùng biểu đồ use case theo phương pháp hướng đối tượng; có đoạn mở đầu và kết chương. -->

Chương 1 đã nêu bài toán lập biên bản cuộc họp và ba hạn chế của các sản phẩm hiện có. Chương này cụ thể hóa bài toán thành yêu cầu phần mềm. Mục 2.1 trình bày khảo sát hiện trạng từ người dùng, các sản phẩm tương tự và các thực nghiệm mô hình ở giai đoạn đầu của đồ án. Mục 2.2 tổng hợp chức năng bằng biểu đồ use case tổng quát, bốn biểu đồ phân rã và hai quy trình nghiệp vụ. Mục 2.3 đặc tả chi tiết sáu use case quan trọng nhất theo khuôn mẫu của Cockburn [4]. Mục 2.4 liệt kê yêu cầu phi chức năng theo mô hình chất lượng ISO/IEC 25010 [5]. Các biểu đồ trong chương tuân theo ký pháp UML 2.5.1 [6].

## 2.1 Khảo sát hiện trạng

Khảo sát được thực hiện từ ba nguồn: người dùng mục tiêu, các sản phẩm tương tự trên thị trường và các thực nghiệm mô hình nhận dạng tiếng nói do sinh viên tiến hành ở giai đoạn đầu.

Về phía người dùng, nguồn chính là các buổi trao đổi với giảng viên hướng dẫn trong quá trình báo cáo tiến độ, đóng vai trò người dùng đại diện cho nhóm chủ trì cuộc họp. Các yêu cầu được ghi nhận gồm: transcript phải phân tách được người nói vì biên bản cần biết ai phát biểu ý kiến nào; người dùng phải sửa được transcript vì nhận dạng tự động chắc chắn có lỗi; một số đoạn trong cuộc họp không được đưa vào biên bản như đoạn trao đổi ngoài lề hay nội dung nhạy cảm, nên người dùng phải xóa được đoạn; bản tóm tắt phải nêu được quyết định và đầu việc; và giao diện phải khoa học, các tính năng phụ cũng phải hoàn thiện. Nhóm người dùng thứ hai là sinh viên và nhóm dự án, có nhu cầu tổ chức nhiều cuộc họp theo dự án, chia sẻ cho thành viên chỉ xem, và tải biên bản về dạng Word.

Về các sản phẩm tương tự, đồ án khảo sát ba sản phẩm đại diện cho hai nhóm giải pháp đã nêu ở Chương 1. Microsoft Teams Premium cung cấp tính năng tóm tắt thông minh (intelligent recap) gắn với cuộc họp trên Teams; trang hỗ trợ chính thức liệt kê các ngôn ngữ được hỗ trợ và danh sách này không có tiếng Việt [1]. Fireflies.ai là dịch vụ độc lập, dùng bot tham gia cuộc họp trực tuyến hoặc nhận tệp tải lên, công bố hỗ trợ phiên âm và tóm tắt cho hơn 100 ngôn ngữ trong đó có tiếng Việt [2]. Otter.ai là dịch vụ ghi chú cuộc họp có trợ lý hỏi đáp; trang hỗ trợ của Otter.ai cho biết người dùng chọn một ngôn ngữ mặc định cho mỗi cuộc họp và danh sách ngôn ngữ được mở rộng dần theo thời gian [3]. Bảng 2.1 so sánh các sản phẩm trên với mục tiêu của đồ án theo những tiêu chí liên quan tới ba hạn chế đã nêu.

| Tiêu chí | Microsoft Teams Premium | Fireflies.ai | Otter.ai | Đồ án |
|---|---|---|---|---|
| Phiên âm tiếng Việt | Không có trong danh sách ngôn ngữ của intelligent recap [1] | Có [2] | Phụ thuộc danh sách ngôn ngữ tại thời điểm dùng [3] | Có (Gladia, mã ngôn ngữ `vi`) |
| Nguồn âm thanh | Cuộc họp trên Teams | Bot vào cuộc họp, tệp tải lên | Bot vào cuộc họp, ứng dụng ghi âm, tệp tải lên | Tệp tải lên, ghi âm trên trình duyệt |
| Tự triển khai trên máy chủ của tổ chức | Không | Không | Không | Có (Docker Compose) |
| Trích dẫn tua được tới đoạn âm thanh | [cần kiểm tra khi viết] | [cần kiểm tra khi viết] | [cần kiểm tra khi viết] | Có, mỗi trích dẫn gắn đoạn và mốc thời gian |
| AI sửa nội dung qua bước duyệt, có lịch sử và hoàn tác | [cần kiểm tra khi viết] | [cần kiểm tra khi viết] | [cần kiểm tra khi viết] | Có |

*Bảng 2.1: So sánh các sản phẩm ghi chú cuộc họp với mục tiêu của đồ án*

<!-- TODO: các ô "[cần kiểm tra khi viết]" phải được sinh viên kiểm tra trực tiếp trên sản phẩm hoặc tài liệu chính thức, ghi ngày truy cập vào tài liệu tham khảo. Không điền theo phỏng đoán. -->

Về thực nghiệm mô hình, ở giai đoạn đầu của đồ án sinh viên đã chạy thử trên Kaggle một kiến trúc tự vận hành gồm PhoWhisper [7] cho nhận dạng tiếng nói và pyannote.audio [8] cho phân tách người nói, cùng mô hình Zipformer cho phiên âm trực tiếp; mã nguồn và kết quả nằm trong thư mục `research/asr-experiments`. Thực nghiệm cho thấy kiến trúc này chạy được nhưng cần GPU và tốn công vận hành hai lượt xử lý, trong khi mục tiêu triển khai của đồ án là một máy chủ CPU. Từ đó đồ án chuyển sang dùng dịch vụ Gladia qua API, dịch vụ này hỗ trợ tiếng Việt [9] và trả về phân tách người nói khi bật tham số `diarization` [10]; các thực nghiệm tự vận hành được giữ lại làm phương án đối chứng.

Tổng hợp ba nguồn trên, các tính năng quan trọng cần phát triển là: tiếp nhận tệp ghi âm và xử lý nền thành transcript phân tách người nói, bản tóm tắt và đầu việc; biên tập transcript có phát lại âm thanh, lịch sử và hoàn tác; hỏi đáp có trích dẫn tua được tới đoạn âm thanh; trợ lý thao tác theo lệnh ngôn ngữ tự nhiên nhưng chỉ áp dụng khi người dùng duyệt; tổ chức theo dự án, chia sẻ và xuất biên bản; và gói cước để giới hạn chi phí gọi dịch vụ AI.

## 2.2 Tổng quan chức năng

Phần này tóm tắt chức năng của hệ thống ở mức tổng quan. Đặc tả chi tiết của các use case quan trọng nhất được trình bày ở mục 2.3; các use case còn lại được đặc tả ở Phụ lục B.

### 2.2.1 Biểu đồ use case tổng quát

Hình 2.1 là biểu đồ use case tổng quát của hệ thống. Hệ thống có bốn tác nhân là người, trong đó Người dùng gói trả phí là chuyên biệt hóa của Người dùng, và ba tác nhân là hệ thống ngoài, được mô tả trong Bảng 2.2.

![Hình 2.1: Biểu đồ use case tổng quát](diagrams/out/h2-01-uc-tong-quat.png)

*Hình 2.1: Biểu đồ use case tổng quát*

| Tác nhân | Vai trò |
|---|---|
| Khách | Người không có tài khoản, mở cuộc họp bằng liên kết chia sẻ. Khách chỉ xem, hỏi đáp có trích dẫn và xuất biên bản; nếu liên kết có quyền sửa thì được biên tập transcript. |
| Người dùng | Người đã đăng ký tài khoản. Người dùng quản lý tài khoản, dự án và cuộc họp của mình, biên tập transcript, hỏi đáp, xuất và chia sẻ biên bản, mua gói cước. Trong một dự án, người dùng có một trong ba vai trò chủ sở hữu, biên tập viên hoặc người xem; vai trò quyết định quyền xem, sửa hoặc quản lý cuộc họp. |
| Người dùng gói trả phí | Người dùng đang dùng gói Pro hoặc Business, kế thừa toàn bộ chức năng của Người dùng và được dùng thêm các công cụ chỉnh sửa và sinh tài liệu của trợ lý cuộc họp. |
| Người vận hành | Người triển khai hệ thống, theo dõi trạng thái sức khỏe các dịch vụ và nhật ký. |
| Gladia | Dịch vụ nhận dạng tiếng nói và phân tách người nói trên đám mây. |
| Dịch vụ LLM | Gemini hoặc OpenAI, sinh bản tóm tắt, câu trả lời và điều khiển trợ lý cuộc họp. |
| SePay | Dịch vụ gửi thông báo giao dịch ngân hàng (webhook) để kích hoạt gói cước. |

*Bảng 2.2: Danh sách tác nhân*

Trợ lý cuộc họp là một thành phần bên trong hệ thống, luôn hành động thay mặt người dùng đã khởi tạo yêu cầu, nên không được vẽ thành tác nhân. Các use case chính được mô tả ngắn gọn như sau. "Quản lý tài khoản" gồm đăng ký, đăng nhập, đăng xuất, cập nhật hồ sơ và đổi mật khẩu. "Quản lý dự án" cho phép tạo dự án, mời thành viên theo vai trò và liên kết cuộc họp vào dự án. "Quản lý cuộc họp và tệp ghi âm" bao gồm tạo cuộc họp, tải lên hoặc ghi âm, theo dõi quá trình xử lý nền và xử lý lại khi lỗi. "Biên tập transcript" là không gian sửa nội dung, đổi tên người nói, xóa đoạn, xem lịch sử và hoàn tác. "Xem tóm tắt và đầu việc" hiển thị kết quả tóm tắt, cho phép cập nhật đầu việc và tạo lại tóm tắt khi transcript đã thay đổi. "Sử dụng trợ lý cuộc họp" gồm hỏi đáp có trích dẫn cho mọi người có quyền xem, và yêu cầu chỉnh sửa hoặc sinh tài liệu cho người dùng gói trả phí. "Xuất biên bản" tải transcript và tóm tắt về các định dạng TXT, SRT, VTT, JSON và DOCX. "Chia sẻ cuộc họp" tạo liên kết có quyền xem hoặc sửa. "Quản lý gói cước và thanh toán" hiển thị hạn mức và cho phép mua gói qua mã VietQR. "Giám sát vận hành" cho phép người vận hành kiểm tra trạng thái các dịch vụ.

### 2.2.2 Biểu đồ use case phân rã "Quản lý cuộc họp và tệp ghi âm"

Hình 2.2 phân rã use case "Quản lý cuộc họp và tệp ghi âm". Người dùng tạo cuộc họp rồi tải lên tệp ghi âm, hoặc ghi âm trực tiếp trên trình duyệt; use case ghi âm bao gồm (include) việc tải lên bản ghi khi người dùng dừng ghi. Mỗi lần tải lên bao gồm bước kiểm tra định dạng, kích thước và hạn mức của gói. Sau khi tải lên, hệ thống xử lý nền bằng Gladia và dịch vụ LLM nên hai hệ thống này là tác nhân phụ của use case tải lên. Người dùng theo dõi trạng thái xử lý và có thể yêu cầu xử lý lại khi cuộc họp thất bại; use case xử lý lại mở rộng (extend) use case theo dõi trạng thái tại điểm cuộc họp ở trạng thái lỗi. Ngoài ra người dùng tìm kiếm, lọc, đổi tên, xóa cuộc họp và liên kết cuộc họp vào dự án.

![Hình 2.2: Biểu đồ use case phân rã "Quản lý cuộc họp và tệp ghi âm"](diagrams/out/h2-02-uc-phan-ra-cuoc-hop.png)

*Hình 2.2: Biểu đồ use case phân rã "Quản lý cuộc họp và tệp ghi âm"*

### 2.2.3 Biểu đồ use case phân rã "Biên tập transcript"

Hình 2.3 phân rã use case "Biên tập transcript". Người có quyền sửa, gồm người tạo cuộc họp, chủ sở hữu hoặc biên tập viên của dự án liên kết và khách có liên kết quyền sửa, thực hiện được ba thao tác ghi là sửa nội dung một đoạn, đổi tên một người nói trên toàn cuộc họp và xóa đoạn. Người có quyền xem tìm kiếm trong transcript, phát lại âm thanh đồng bộ với đoạn đang đọc và xem lịch sử thay đổi. Use case hoàn tác mở rộng use case xem lịch sử: từ một mục trong lịch sử, người có quyền sửa đảo ngược thay đổi đó.

![Hình 2.3: Biểu đồ use case phân rã "Biên tập transcript"](diagrams/out/h2-03-uc-phan-ra-bien-tap.png)

*Hình 2.3: Biểu đồ use case phân rã "Biên tập transcript"*

### 2.2.4 Biểu đồ use case phân rã "Sử dụng trợ lý cuộc họp"

Hình 2.4 phân rã use case "Sử dụng trợ lý cuộc họp". Mọi người có quyền xem, kể cả khách, được hỏi đáp có trích dẫn; người dùng gói miễn phí bị giới hạn số câu hỏi mỗi tháng. Use case nghe lại đoạn được trích dẫn mở rộng use case hỏi đáp. Người dùng gói trả phí yêu cầu trợ lý chỉnh sửa bằng ngôn ngữ tự nhiên, sau đó duyệt hoặc từ chối đề xuất; use case sửa đề xuất trước khi duyệt mở rộng use case duyệt. Người dùng gói trả phí cũng yêu cầu trợ lý sinh tài liệu như biên bản DOCX, thư điện tử hay phụ đề SRT, rồi tải tài liệu về. Dịch vụ LLM là tác nhân phụ của các use case cần mô hình ngôn ngữ.

![Hình 2.4: Biểu đồ use case phân rã "Sử dụng trợ lý cuộc họp"](diagrams/out/h2-04-uc-phan-ra-tro-ly.png)

*Hình 2.4: Biểu đồ use case phân rã "Sử dụng trợ lý cuộc họp"*

### 2.2.5 Biểu đồ use case phân rã "Quản lý gói cước và thanh toán"

Hình 2.5 phân rã use case "Quản lý gói cước và thanh toán". Hệ thống có ba gói Free, Pro và Business; gói Free có chu kỳ lăn 30 ngày tính từ ngày đăng ký. Người dùng xem danh sách gói và hạn mức sử dụng của chu kỳ hiện tại. Khi mua gói, hệ thống tạo đơn kèm mã VietQR; người dùng chuyển khoản và theo dõi trạng thái đơn. SePay gửi thông báo giao dịch tới hệ thống, use case xác nhận giao dịch đối chiếu số tiền, mã đơn và kích hoạt gói mới.

![Hình 2.5: Biểu đồ use case phân rã "Quản lý gói cước và thanh toán"](diagrams/out/h2-05-uc-phan-ra-goi-cuoc.png)

*Hình 2.5: Biểu đồ use case phân rã "Quản lý gói cước và thanh toán"*

### 2.2.6 Quy trình nghiệp vụ

Hệ thống có hai quy trình nghiệp vụ quan trọng, mỗi quy trình kết hợp nhiều use case.

Quy trình thứ nhất là lập biên bản từ tệp ghi âm, minh họa trong Hình 2.6. Người dùng tải tệp ghi âm lên một cuộc họp trong dự án. Hệ thống xử lý nền để có transcript, bản tóm tắt và chỉ mục tìm kiếm. Người dùng đọc transcript đồng thời nghe lại âm thanh, sửa lỗi nhận dạng, đổi nhãn "Speaker 1" thành tên thật và xóa các đoạn không đưa vào biên bản. Vì transcript đã thay đổi, bản tóm tắt được đánh dấu là cũ và người dùng chủ động tạo lại. Người dùng có thể hỏi đáp để kiểm tra các quyết định, rồi xuất biên bản và chia sẻ cho thành viên.

![Hình 2.6: Biểu đồ hoạt động quy trình lập biên bản từ tệp ghi âm](diagrams/out/h2-06-act-quy-trinh-lap-bien-ban.png)

*Hình 2.6: Biểu đồ hoạt động quy trình lập biên bản từ tệp ghi âm*

Quy trình thứ hai là chỉnh sửa nội dung với sự hỗ trợ của trợ lý, minh họa trong Hình 2.7. Người dùng gói trả phí nhập yêu cầu bằng ngôn ngữ tự nhiên. Trợ lý tra cứu transcript để tìm đúng các đoạn liên quan rồi tạo đề xuất; hệ thống kiểm tra quyền, tính bản so sánh trước và sau, lưu đề xuất nhưng chưa thay đổi dữ liệu. Người dùng xem đề xuất, có thể sửa danh sách thao tác, rồi duyệt hoặc từ chối. Khi duyệt, hệ thống kiểm tra đề xuất chưa quá 30 phút và transcript chưa bị thay đổi kể từ khi đề xuất được tạo, sau đó áp dụng như một lần chỉnh sửa của người dùng, ghi vào lịch sử với tác nhân là trợ lý. Người dùng có thể hoàn tác ngay từ thông báo sau khi duyệt hoặc từ lịch sử.

![Hình 2.7: Biểu đồ hoạt động quy trình chỉnh sửa có sự hỗ trợ của trợ lý](diagrams/out/h2-07-act-quy-trinh-duyet-de-xuat.png)

*Hình 2.7: Biểu đồ hoạt động quy trình chỉnh sửa có sự hỗ trợ của trợ lý*

## 2.3 Đặc tả chức năng

Mục này đặc tả sáu use case quan trọng nhất. Mỗi đặc tả gồm tên use case, tác nhân, tiền điều kiện, luồng sự kiện chính, luồng sự kiện thay thế và hậu điều kiện. Mã lỗi trong ngoặc là mã trả về của API, dùng để đối chiếu với các ca kiểm thử ở mục 4.4.

### 2.3.1 Đặc tả use case "Tải lên và xử lý tệp ghi âm"

Bảng 2.3 trình bày đặc tả use case "Tải lên và xử lý tệp ghi âm".

| Mục | Nội dung |
|---|---|
| Mã use case | UC03 |
| Tên use case | Tải lên và xử lý tệp ghi âm |
| Tác nhân chính | Người dùng |
| Tác nhân phụ | Gladia, Dịch vụ LLM |
| Tiền điều kiện | Người dùng đã đăng nhập; nếu tải vào cuộc họp có sẵn thì người dùng có quyền sửa cuộc họp đó và cuộc họp không đang xử lý. |

**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Chọn dự án, nhập tiêu đề và chọn tệp ghi âm. |
| 2 | Hệ thống | Kiểm tra phần mở rộng (`.wav`, `.mp3`, `.m4a`, `.aac`, `.flac`, `.ogg`, `.webm`, `.mp4`) và chữ ký nhị phân đầu tệp. |
| 3 | Hệ thống | Kiểm tra hạn mức thời lượng còn lại của gói. |
| 4 | Hệ thống | Lưu tệp theo khóa sinh từ mã định danh, đặt cuộc họp ở trạng thái `uploaded`, ghi tác vụ xử lý và sự kiện outbox trong cùng một giao dịch; trả về thông tin cuộc họp. |
| 5 | Hệ thống | Tiến trình nền đo thời lượng tệp bằng `ffprobe` và kiểm tra giới hạn thời lượng của gói. |
| 6 | Hệ thống | Gửi tệp tới Gladia, định kỳ lấy kết quả cho tới khi hoàn tất. |
| 7 | Gladia | Trả về các lượt nói gồm nhãn người nói, thời điểm bắt đầu, kết thúc và văn bản. |
| 8 | Hệ thống | Thay toàn bộ đoạn transcript, tăng phiên bản transcript, tạo hai tác vụ độc lập là tóm tắt và lập chỉ mục. |
| 9 | Dịch vụ LLM | Sinh bản tóm tắt và danh sách đầu việc. |
| 10 | Hệ thống | Lưu bản tóm tắt, lưu chỉ mục tìm kiếm, chuyển cuộc họp sang `ready` và trừ hạn mức đúng một lần theo thời lượng đã đo. |
| 11 | Người dùng | Giao diện cập nhật trạng thái mỗi 4 giây và hiển thị transcript khi cuộc họp sẵn sàng. |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 2a | Hệ thống | Tệp sai định dạng hoặc nội dung không khớp phần mở rộng: báo lỗi (`UNSUPPORTED_AUDIO_TYPE`, `INVALID_AUDIO_CONTENT`), không lưu tệp. |
| 2b | Hệ thống | Tệp vượt kích thước cho phép: báo lỗi (`UPLOAD_TOO_LARGE`), xóa phần tệp đã ghi. |
| 3a | Hệ thống | Hết hạn mức: báo lỗi 402 trước khi lưu tệp. |
| 5a | Hệ thống | Tệp không có âm thanh hoặc dài hơn giới hạn gói: cuộc họp chuyển `failed` kèm lý do. |
| 6a | Hệ thống | Lỗi tạm thời của dịch vụ ngoài: thử lại tối đa 3 lần với thời gian chờ tăng theo lũy thừa; hết lượt thì cuộc họp chuyển `failed` kèm giai đoạn và lý do lỗi, không sinh dữ liệu giả và không trừ hạn mức. |
| 9a | Hệ thống | Dịch vụ LLM lỗi: trạng thái tóm tắt chuyển `failed`, transcript vẫn dùng được. |
| 11a | Người dùng | Cuộc họp `failed`: người dùng nhấn "Thử lại", hệ thống tạo tác vụ mới và quay lại bước 5. |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Cuộc họp có tệp âm thanh, transcript, bản tóm tắt và chỉ mục tìm kiếm; hoặc ở trạng thái `failed` với lý do hiển thị được. Chạy lại cùng một tác vụ không tạo kết quả trùng. |

*Bảng 2.3: Đặc tả use case "Tải lên và xử lý tệp ghi âm"*

Use case này có nhiều nhánh xử lý nền nên được bổ sung biểu đồ hoạt động ở Hình 2.8.

![Hình 2.8: Biểu đồ hoạt động use case "Tải lên và xử lý tệp ghi âm"](diagrams/out/h2-08-act-uc-tai-len-xu-ly.png)

*Hình 2.8: Biểu đồ hoạt động use case "Tải lên và xử lý tệp ghi âm"*

### 2.3.2 Đặc tả use case "Biên tập transcript"

Bảng 2.4 trình bày đặc tả use case "Biên tập transcript".

| Mục | Nội dung |
|---|---|
| Mã use case | UC04 |
| Tên use case | Biên tập transcript |
| Tác nhân chính | Người dùng có quyền sửa; Khách có liên kết quyền sửa |
| Tiền điều kiện | Cuộc họp đã có transcript. |

**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Mở trang cuộc họp. |
| 2 | Hệ thống | Hiển thị các đoạn theo thứ tự thời gian, kèm phiên bản transcript hiện tại. |
| 3 | Người dùng | Chọn một thao tác: sửa nội dung đoạn, đổi tên một người nói trên toàn cuộc họp, hoặc xóa đoạn. |
| 4 | Hệ thống | Gửi thao tác kèm phiên bản transcript mà giao diện đang hiển thị. |
| 5 | Hệ thống | Khóa bản ghi cuộc họp, kiểm tra quyền sửa và kiểm tra phiên bản gửi lên trùng phiên bản hiện tại. |
| 6 | Hệ thống | Ghi thay đổi các đoạn và một bản ghi lịch sử gồm trạng thái trước và sau của từng đoạn, tăng phiên bản transcript. |
| 7 | Hệ thống | Đánh dấu bản tóm tắt và chỉ mục là cũ, xếp lịch dựng lại chỉ mục sau vài giây. |
| 8 | Hệ thống | Hiển thị kết quả và thông báo có nút "Hoàn tác". |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 5a | Hệ thống | Phiên bản đã thay đổi do người khác vừa sửa: báo xung đột (`TRANSCRIPT_REVISION_CONFLICT`), không ghi gì, giao diện tải lại transcript. |
| 5b | Hệ thống | Người gọi chỉ có quyền xem: từ chối (403). |
| 5c | Hệ thống | Đoạn không tồn tại hoặc người nói không tồn tại: báo lỗi (`SPEAKER_NOT_FOUND`, 404). |
| 6a | Hệ thống | Thao tác không làm thay đổi gì: báo lỗi (`NO_CHANGES`). |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Transcript được lưu bền vững với phiên bản mới; lịch sử có bản ghi mới với tác nhân là người dùng; bản tóm tắt ở trạng thái cũ cho tới khi người dùng tạo lại. |

*Bảng 2.4: Đặc tả use case "Biên tập transcript"*

### 2.3.3 Đặc tả use case "Hỏi đáp có trích dẫn"

Bảng 2.5 trình bày đặc tả use case "Hỏi đáp có trích dẫn".

| Mục | Nội dung |
|---|---|
| Mã use case | UC06a |
| Tên use case | Hỏi đáp có trích dẫn |
| Tác nhân chính | Người dùng, Khách |
| Tác nhân phụ | Dịch vụ LLM |
| Tiền điều kiện | Người gọi có quyền xem cuộc họp; chỉ mục tìm kiếm của cuộc họp ở trạng thái sẵn sàng hoặc cũ. |

**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Nhập câu hỏi trong khung trợ lý. |
| 2 | Hệ thống | Kiểm tra giới hạn câu hỏi theo gói của người hỏi. |
| 3 | Hệ thống | Tạo vector cho câu hỏi và chạy truy hồi lai trong phạm vi cuộc họp, lấy 5 đoạn phù hợp nhất. |
| 4 | Hệ thống | Gửi câu hỏi và 5 đoạn được đánh nhãn `[S01]`...`[S05]` tới dịch vụ LLM. |
| 5 | Dịch vụ LLM | Trả lời và chèn nhãn của đoạn làm căn cứ. |
| 6 | Hệ thống | Chỉ giữ trích dẫn ứng với nhãn mô hình thực sự dùng; mỗi trích dẫn gồm đoạn, người nói, thời điểm bắt đầu và kết thúc. |
| 7 | Hệ thống | Lưu câu hỏi và câu trả lời vào lịch sử hội thoại riêng của người hỏi, hiển thị câu trả lời. |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 2a | Hệ thống | Gói Free vượt 20 câu hỏi trong tháng: báo lỗi (`RAG_QUESTION_LIMIT`, 402). |
| 3a | Hệ thống | Chỉ mục chưa sẵn sàng: báo lỗi (`INDEX_NOT_READY`, 409), không gọi dịch vụ AI. |
| 5a | Hệ thống | Dịch vụ AI lỗi: báo lỗi (`AI_UNAVAILABLE`, 503), lưu tin nhắn ở trạng thái lỗi. |
| 6a | Hệ thống | Câu trả lời không có nhãn hợp lệ: không gắn trích dẫn nào, đánh dấu câu trả lời là không có căn cứ và giao diện hiển thị "Câu trả lời không có trích dẫn". |
| 8 | Người dùng | Nhấn một trích dẫn: trình phát âm thanh tua tới thời điểm bắt đầu của đoạn và phát. |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Câu hỏi và câu trả lời được lưu; mọi trích dẫn trỏ tới đoạn có thật trong cuộc họp. |

*Bảng 2.5: Đặc tả use case "Hỏi đáp có trích dẫn"*

### 2.3.4 Đặc tả use case "Yêu cầu trợ lý chỉnh sửa và duyệt đề xuất"

Bảng 2.6 trình bày đặc tả use case "Yêu cầu trợ lý chỉnh sửa và duyệt đề xuất".

| Mục | Nội dung |
|---|---|
| Mã use case | UC06b |
| Tên use case | Yêu cầu trợ lý chỉnh sửa và duyệt đề xuất |
| Tác nhân chính | Người dùng gói trả phí |
| Tác nhân phụ | Dịch vụ LLM |
| Tiền điều kiện | Người dùng có quyền sửa cuộc họp; gói hiện tại có tính năng công cụ trợ lý; cuộc họp đã có transcript và chỉ mục. |

**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Nhập yêu cầu, ví dụ "đổi tên Speaker 1 thành An". |
| 2 | Hệ thống | Lưu tin nhắn, cấp token ủy quyền hiệu lực 5 phút chỉ cho cuộc họp hiện tại, chuyển yêu cầu cho trợ lý. |
| 3 | Hệ thống | Trợ lý gọi các công cụ đọc (tổng quan cuộc họp, tìm kiếm, đọc đoạn, tìm chuỗi) bằng quyền của người dùng. |
| 4 | Hệ thống | Trợ lý gọi công cụ đề xuất với danh sách thao tác và phiên bản transcript đã đọc. |
| 5 | Hệ thống | Kiểm tra quyền và gói, tính bản so sánh trước và sau, lưu đề xuất ở trạng thái `proposed`; dữ liệu chưa thay đổi. |
| 6 | Hệ thống | Truyền câu trả lời, hoạt động công cụ và thẻ đề xuất về giao diện theo luồng sự kiện. |
| 7 | Người dùng | Xem bản so sánh và nhấn "Áp dụng". |
| 8 | Hệ thống | Kiểm tra người duyệt là người tạo hội thoại, đề xuất chưa quá 30 phút, phiên bản transcript chưa đổi. |
| 9 | Hệ thống | Áp dụng thao tác qua cùng tầng lệnh biên tập như UC04, ghi lịch sử với tác nhân là trợ lý, đánh dấu đề xuất `applied`. |
| 10 | Hệ thống | Hiển thị thông báo kèm nút "Hoàn tác". |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 2a | Hệ thống | Gói Free: không cấp công cụ ghi, chỉ trả lời hỏi đáp có trích dẫn như UC06a. |
| 5a | Hệ thống | Người dùng chỉ có quyền xem: đề xuất bị từ chối (403), trợ lý giải thích cho người dùng. |
| 7a | Người dùng | Sửa danh sách thao tác rồi mới áp dụng: hệ thống kiểm tra lại toàn bộ thao tác đã sửa. |
| 7b | Người dùng | Nhấn "Bỏ qua": đề xuất chuyển `rejected`, không thay đổi dữ liệu. |
| 8a | Hệ thống | Đề xuất quá 30 phút (`PROPOSAL_EXPIRED`) hoặc transcript đã đổi (`PROPOSAL_STALE`, 409): đề xuất chuyển `expired`, người dùng yêu cầu trợ lý làm lại. |
| 8b | Hệ thống | Đề xuất đã được quyết định trước đó: báo lỗi (`ALREADY_DECIDED`). |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Nếu duyệt: transcript thay đổi đúng như bản so sánh, lịch sử ghi tác nhân là trợ lý và hoàn tác được. Nếu từ chối hoặc hết hạn: dữ liệu không đổi. |

*Bảng 2.6: Đặc tả use case "Yêu cầu trợ lý chỉnh sửa và duyệt đề xuất"*

Luồng hoạt động của use case này trùng với quy trình nghiệp vụ ở Hình 2.7.

### 2.3.5 Đặc tả use case "Hoàn tác thay đổi transcript"

Bảng 2.7 trình bày đặc tả use case "Hoàn tác thay đổi transcript".

| Mục | Nội dung |
|---|---|
| Mã use case | UC11 |
| Tên use case | Hoàn tác thay đổi transcript |
| Tác nhân chính | Người dùng có quyền sửa |
| Tiền điều kiện | Transcript có ít nhất một lần thay đổi. |

**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Mở ngăn "Lịch sử thay đổi". |
| 2 | Hệ thống | Hiển thị danh sách lần thay đổi: tác nhân (người dùng hoặc trợ lý), tóm tắt, thời điểm. |
| 3 | Người dùng | Mở một mục để xem trạng thái trước và sau của từng đoạn, nhấn "Hoàn tác". |
| 4 | Hệ thống | Kiểm tra lần thay đổi chưa bị hoàn tác và không có lần sửa muộn hơn chạm vào cùng đoạn. |
| 5 | Hệ thống | Áp dụng phép nghịch đảo thành một lần thay đổi mới, tăng phiên bản transcript, đánh dấu tóm tắt và chỉ mục là cũ. |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 4a | Hệ thống | Đã hoàn tác trước đó: báo lỗi (`ALREADY_REVERTED`, 409). |
| 4b | Hệ thống | Có lần sửa muộn hơn chạm cùng đoạn: báo lỗi (`TRANSCRIPT_REVERT_CONFLICT`, 409). |
| 4c | Hệ thống | Người gọi chỉ có quyền xem: từ chối (403). |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Văn bản trở về đúng trạng thái trước lần thay đổi; lịch sử vẫn đầy đủ, có thêm một bản ghi hoàn tác. |

*Bảng 2.7: Đặc tả use case "Hoàn tác thay đổi transcript"*

### 2.3.6 Đặc tả use case "Xuất biên bản"

Bảng 2.8 trình bày đặc tả use case "Xuất biên bản".

| Mục | Nội dung |
|---|---|
| Mã use case | UC07 |
| Tên use case | Xuất biên bản |
| Tác nhân chính | Người dùng, Khách |
| Tiền điều kiện | Người gọi có quyền xem cuộc họp. |

**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Chọn định dạng TXT, SRT, VTT, JSON hoặc DOCX. |
| 2 | Hệ thống | Kiểm tra định dạng nằm trong gói của chủ cuộc họp. |
| 3 | Hệ thống | Đọc transcript, tóm tắt và đầu việc một lần, chọn bộ kết xuất tương ứng với định dạng. |
| 4 | Hệ thống | Trả tệp đính kèm, tên tệp tiếng Việt được mã hóa theo RFC 8187 [11]. |
| 5 | Người dùng | Trình duyệt tải tệp về máy. |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 2a | Hệ thống | Định dạng không có trong gói (gói Free chỉ có TXT, JSON): báo lỗi (`PLAN_FEATURE_REQUIRED`, 402). |
| 2b | Hệ thống | Định dạng không được hỗ trợ: báo lỗi (`UNSUPPORTED_EXPORT_FORMAT`, 422). |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Người dùng có tệp biên bản mở được bằng phần mềm tương ứng. |

*Bảng 2.8: Đặc tả use case "Xuất biên bản"*

## 2.4 Yêu cầu phi chức năng

Các yêu cầu phi chức năng được phân loại theo các đặc tính của mô hình chất lượng sản phẩm ISO/IEC 25010:2023 [5] và viết ở dạng kiểm chứng được theo ISO/IEC/IEEE 29148:2018 [12]. Cột "Kiểm chứng" ghi phương pháp: T là kiểm thử, I là kiểm tra mã nguồn hoặc cấu hình, A là phân tích số đo. Bảng 2.9 liệt kê các yêu cầu tiêu biểu; danh sách đầy đủ nằm trong tài liệu đặc tả yêu cầu của dự án.

| Đặc tính | Mã | Yêu cầu | Kiểm chứng |
|---|---|---|---|
| Hiệu năng | NFR-PERF-01 | API đọc thông thường đạt p95 không quá 500 ms với 20 người dùng đồng thời | A |
| Hiệu năng | NFR-PERF-04 | Truy hồi lai đạt p95 không quá 300 ms cho cuộc họp 2 giờ (khoảng 1.500 đoạn) | A |
| Hiệu năng | NFR-PERF-05 | Hỗ trợ tệp 500 MB, ghi luồng xuống đĩa thay vì nạp toàn bộ vào bộ nhớ | T, I |
| Bảo mật | NFR-SEC-02 | Chỉ Nginx mở cổng ra ngoài; cơ sở dữ liệu, Redis và hai dịch vụ FastAPI không công khai | I |
| Bảo mật | NFR-SEC-06 | Môi trường production từ chối khởi động nếu khóa bí mật là giá trị mặc định hoặc ngắn hơn 32 ký tự | T |
| Bảo mật | NFR-SEC-08 | Mọi API theo cuộc họp kiểm tra quyền qua một điểm duy nhất; trợ lý không vượt quyền người dùng | T |
| Bảo mật | NFR-SEC-13 | Nội dung transcript được coi là dữ liệu không tin cậy; trợ lý không ghi trực tiếp được | T, A |
| Tin cậy | NFR-REL-06 | Không lưu hay hiển thị nội dung do hệ thống tự bịa trong production | T |
| Tin cậy | NFR-REL-07 | Không mất tác vụ khi Redis ngừng hoạt động | T |
| Bảo trì | NFR-MNT-01 | Mã nguồn qua công cụ kiểm tra tĩnh (`ruff`, ESLint) không lỗi | T |
| Bảo trì | NFR-MNT-04 | Đặc tả OpenAPI khớp với ứng dụng | T |
| Khả dụng | NFR-USE-02 | Trạng thái xử lý luôn hiển thị; cuộc họp lỗi có lý do và nút "Thử lại" | T |
| Khả dụng | NFR-USE-04 | Mọi thao tác thay đổi dữ liệu có phản hồi; thao tác của trợ lý có "Hoàn tác" | T |
| Tương thích | NFR-CMP-03 | Đổi nhà cung cấp LLM hoặc mô hình bằng biến môi trường, không sửa mã nghiệp vụ | I, T |
| Chất lượng AI | NFR-AIQ-01 | WER tiếng Việt không quá 20% trên tập kiểm thử sạch | A |
| Chất lượng AI | NFR-AIQ-03 | Recall@5 của truy hồi không thấp hơn 0,80 | A |
| Chất lượng AI | NFR-AIQ-05 | Tỷ lệ trích dẫn thực sự hỗ trợ nội dung câu trả lời không thấp hơn 0,90 | A |

*Bảng 2.9: Các yêu cầu phi chức năng tiêu biểu*

Bên cạnh các chỉ tiêu trên, hệ thống có các ràng buộc kỹ thuật sau. Toàn bộ phần tự vận hành phải chạy được trên một máy chủ CPU bằng Docker Compose, không yêu cầu GPU. Dữ liệu quan hệ và vector cùng nằm trong PostgreSQL để lọc theo cuộc họp bằng SQL. Giao diện bằng tiếng Việt, dùng được trên trình duyệt máy tính và đọc được trên màn hình điện thoại. Ghi âm bằng microphone ngoài `localhost` bắt buộc chạy qua HTTPS do chính sách của trình duyệt.

Chương này đã xác định bảy tác nhân, mười use case mức cao cùng bốn biểu đồ phân rã, hai quy trình nghiệp vụ và đặc tả chi tiết sáu use case quan trọng. Hai yêu cầu có ảnh hưởng lớn nhất tới thiết kế là trợ lý chỉ được thay đổi dữ liệu qua bước duyệt của con người, và mọi chỉnh sửa transcript phải có phiên bản, truy vết được và hoàn tác được. Chương 3 sẽ trình bày nền tảng lý thuyết và công nghệ dùng để đáp ứng các yêu cầu này.

---

[Trang trước: Chương 1](10-chuong-1-gioi-thieu-de-tai.md) | [Trang sau: Chương 3](30-chuong-3-nen-tang-ly-thuyet-va-cong-nghe-su-dung.md)
