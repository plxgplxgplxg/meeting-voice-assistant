# KHẢO SÁT VÀ PHÂN TÍCH YÊU CẦU

Chương [[chapter:Introduction]] đã nêu bài toán lập biên bản cuộc họp và ba hạn chế của các sản phẩm hiện có. Chương này cụ thể hóa bài toán thành yêu cầu phần mềm. Mục [[sec:c2-1]] trình bày khảo sát hiện trạng từ người dùng, các sản phẩm tương tự và các thực nghiệm mô hình ở giai đoạn đầu của đồ án. Mục [[sec:c2-2]] tổng hợp chức năng bằng biểu đồ use case tổng quát, năm biểu đồ phân rã và ba quy trình nghiệp vụ. Mục [[sec:c2-3]] đặc tả chi tiết các use case quan trọng nhất theo khuôn mẫu của Cockburn [@cockburn]; các use case còn lại được đặc tả ở Phụ lục [[chapter:PhuLucUC]]. Mục [[sec:c2-4]] liệt kê yêu cầu phi chức năng theo mô hình chất lượng ISO/IEC 25010 [@iso25010]. Các biểu đồ trong chương tuân theo ký pháp UML 2.5.1 [@uml].

## Khảo sát hiện trạng {#sec:c2-1}

Khảo sát được thực hiện từ ba nguồn: người dùng mục tiêu, các sản phẩm tương tự trên thị trường và các thực nghiệm mô hình nhận dạng tiếng nói do sinh viên tiến hành ở giai đoạn đầu.

Về phía người dùng, nguồn chính là các buổi trao đổi với giảng viên hướng dẫn trong quá trình báo cáo tiến độ, đóng vai trò người dùng đại diện cho nhóm chủ trì cuộc họp. Các yêu cầu được ghi nhận gồm: transcript phải phân tách được người nói vì biên bản cần biết ai phát biểu ý kiến nào; người dùng phải sửa được transcript vì nhận dạng tự động chắc chắn có lỗi; một số đoạn trong cuộc họp không được đưa vào biên bản như trao đổi ngoài lề hay số liệu chưa được xác nhận, nên người dùng phải xóa hoặc che được đoạn đó; bản tóm tắt phải nêu được quyết định và đầu việc; và giao diện phải khoa học, các tính năng phụ cũng phải hoàn thiện. Nhóm người dùng thứ hai là sinh viên và nhóm dự án, có nhu cầu tổ chức nhiều cuộc họp theo dự án, mời thành viên với vai trò khác nhau, chia sẻ cho người chỉ xem, và tải biên bản về dạng Word. Ở những buổi họp trực tiếp, người dùng còn muốn thấy chữ hiện ra ngay khi đang nói thay vì phải chờ xử lý xong.

Về các sản phẩm tương tự, đồ án khảo sát ba sản phẩm đại diện cho hai nhóm giải pháp đã nêu ở Chương [[chapter:Introduction]]. Microsoft Teams Premium cung cấp tính năng tóm tắt thông minh (intelligent recap) gắn với cuộc họp trên Teams; trang hỗ trợ chính thức liệt kê 25 ngôn ngữ cho tính năng này và danh sách đó không có tiếng Việt [@teams]. Fireflies.ai là dịch vụ độc lập, công bố phiên âm hơn 100 ngôn ngữ, trong đó tiếng Việt có mã `vi` [@fireflies]. Otter.ai là dịch vụ ghi chú cuộc họp có trợ lý hỏi đáp; trung tâm trợ giúp của Otter.ai liệt kê 17 ngôn ngữ phiên âm, trong đó có tiếng Việt [@otter]. Bảng [[tab:so-sanh]] tóm tắt kết quả. Đồ án không so sánh thêm các tiêu chí khác như khả năng tự triển khai hay cơ chế duyệt thay đổi của AI vì tài liệu công khai của các sản phẩm không mô tả đủ chi tiết để đối chiếu; những tiêu chí này được dùng làm mục tiêu thiết kế chứ không phải kết luận về sản phẩm khác.

| Sản phẩm | Loại | Tiếng Việt trong danh sách ngôn ngữ phiên âm |
|---|---|---|
| Microsoft Teams Premium | Tính năng gắn với nền tảng họp | Không có trong 25 ngôn ngữ của intelligent recap [@teams] |
| Fireflies.ai | Dịch vụ độc lập | Có, mã `vi` trong danh sách hơn 100 ngôn ngữ [@fireflies] |
| Otter.ai | Dịch vụ độc lập | Có, nằm trong 17 ngôn ngữ phiên âm [@otter] |
| Đồ án | Ứng dụng tự triển khai | Có: Gladia cho bản ghi hoàn chỉnh [@gladia-lang], Zipformer cục bộ cho bản nháp |

: Hỗ trợ tiếng Việt của các sản phẩm ghi chú cuộc họp được khảo sát (truy cập ngày 09/12/2026) {#tab:so-sanh}

Về thực nghiệm mô hình, ở giai đoạn đầu của đồ án sinh viên đã chạy thử trên Kaggle một kiến trúc tự vận hành gồm PhoWhisper [@phowhisper] cho nhận dạng tiếng nói và pyannote.audio [@pyannote] cho phân tách người nói, cùng mô hình Zipformer cho phiên âm trực tiếp; mã nguồn và kết quả nằm trong thư mục `research/asr-experiments`. Thực nghiệm cho thấy kiến trúc này chạy được nhưng cần GPU và tốn công vận hành hai lượt xử lý, trong khi mục tiêu triển khai của đồ án là một máy chủ CPU. Từ đó đồ án chuyển sang dùng dịch vụ Gladia qua API cho bản ghi hoàn chỉnh, dịch vụ này hỗ trợ tiếng Việt [@gladia-lang] và trả về phân tách người nói khi bật tham số `diarization` [@gladia-diar]. Riêng bản nháp lúc ghi âm trực tiếp dùng mô hình Zipformer streaming chạy cục bộ [@zipformer] vì không phát sinh chi phí gọi dịch vụ ngoài và độ trễ thấp hơn; so sánh các mô hình ứng viên được trình bày ở mục [[sec:c4-5-1]].

Tổng hợp ba nguồn trên, các tính năng quan trọng cần phát triển là: tiếp nhận tệp ghi âm và ghi âm trực tiếp, xử lý nền thành transcript phân tách người nói, bản tóm tắt và đầu việc kèm tiến độ xử lý; biên tập transcript có phát lại âm thanh, lịch sử và hoàn tác; hỏi đáp có trích dẫn tua được tới đoạn âm thanh; trợ lý thao tác theo lệnh ngôn ngữ tự nhiên nhưng chỉ áp dụng khi người dùng duyệt; tổ chức theo dự án, chia sẻ và xuất biên bản; thùng rác và quản lý phiên đăng nhập; và gói cước để giới hạn chi phí gọi dịch vụ AI.

## Tổng quan chức năng {#sec:c2-2}

Phần này tóm tắt chức năng của hệ thống ở mức tổng quan. Đặc tả chi tiết của các use case quan trọng nhất được trình bày ở mục [[sec:c2-3]]; các use case còn lại được đặc tả ở Phụ lục [[chapter:PhuLucUC]].

### Biểu đồ use case tổng quát {#sec:c2-2-1}

Hình [[fig:uc-tong-quat]] là biểu đồ use case tổng quát của hệ thống. Hệ thống có bốn tác nhân là người, trong đó Người dùng gói trả phí là chuyên biệt hóa của Người dùng, và ba tác nhân là hệ thống ngoài, được mô tả trong Bảng [[tab:tac-nhan]]. Khách có thể xem tóm tắt, hỏi đáp và xuất biên bản của cuộc họp được chia sẻ nhưng không thuộc phạm vi các use case quản lý nên chỉ được nối tới các use case xem; biên tập transcript và xuất biên bản của Khách được phân rã ở các biểu đồ sau.

![Biểu đồ use case tổng quát](Hinhve/so-do/uc-tong-quat.png){#fig:uc-tong-quat width=0.62}

| Tác nhân | Vai trò |
|---|---|
| Khách | Người không có tài khoản, mở cuộc họp bằng liên kết chia sẻ. Khách chỉ xem, hỏi đáp có trích dẫn và xuất biên bản; nếu liên kết có quyền sửa thì được biên tập transcript. |
| Người dùng | Người đã đăng ký tài khoản. Người dùng quản lý tài khoản, dự án và cuộc họp của mình, ghi âm, biên tập transcript, hỏi đáp, xuất và chia sẻ biên bản, mua gói cước. Trong một dự án, người dùng có một trong ba vai trò chủ sở hữu, biên tập viên hoặc người xem; vai trò quyết định quyền xem, sửa hoặc quản lý cuộc họp. |
| Người dùng gói trả phí | Người dùng đang dùng gói Pro hoặc Business, kế thừa toàn bộ chức năng của Người dùng và được dùng thêm các công cụ chỉnh sửa và sinh tài liệu của trợ lý cuộc họp. |
| Người vận hành | Người triển khai hệ thống, theo dõi trạng thái sức khỏe các dịch vụ và nhật ký. |
| Gladia | Dịch vụ nhận dạng tiếng nói và phân tách người nói trên đám mây. |
| Dịch vụ LLM | Gemini hoặc OpenAI, sinh bản tóm tắt, câu trả lời và điều khiển trợ lý cuộc họp. |
| SePay | Dịch vụ gửi thông báo giao dịch ngân hàng (webhook) để kích hoạt gói cước. |

: Danh sách tác nhân {#tab:tac-nhan}

Trợ lý cuộc họp và mô hình nhận dạng tiếng nói cục bộ là thành phần bên trong hệ thống, luôn hành động thay mặt người dùng đã khởi tạo yêu cầu nên không được vẽ thành tác nhân. Các use case chính được mô tả ngắn gọn như sau. "Quản lý tài khoản và phiên đăng nhập" gồm đăng ký, đăng nhập bằng mật khẩu hoặc Google, đặt lại mật khẩu, cập nhật hồ sơ và quản lý các thiết bị đang đăng nhập. "Quản lý dự án và thành viên" cho phép tạo dự án, mời thành viên theo vai trò và liên kết cuộc họp vào dự án. "Quản lý bản ghi và tệp ghi âm" bao gồm tải lên, ghi âm trực tiếp, theo dõi quá trình xử lý nền, xử lý lại khi lỗi và thùng rác. "Biên tập transcript" là không gian sửa nội dung, đổi tên người nói, xóa hoặc che đoạn, xem lịch sử và hoàn tác. "Xem tóm tắt và đầu việc" hiển thị kết quả tóm tắt, cho phép cập nhật đầu việc và tạo lại tóm tắt khi transcript đã thay đổi. "Sử dụng trợ lý bản ghi" gồm hỏi đáp có trích dẫn cho mọi người có quyền xem, và yêu cầu chỉnh sửa hoặc sinh tài liệu cho người dùng gói trả phí. "Xuất biên bản" tải transcript và tóm tắt về các định dạng TXT, SRT, VTT, JSON và DOCX. "Chia sẻ bản ghi" tạo liên kết có quyền xem hoặc sửa. "Quản lý gói cước và thanh toán" hiển thị hạn mức và cho phép mua gói qua mã VietQR. "Giám sát vận hành" cho phép người vận hành kiểm tra trạng thái các dịch vụ.

### Biểu đồ use case phân rã "Quản lý bản ghi và tệp ghi âm" {#sec:c2-2-2}

Hình [[fig:uc-ban-ghi]] phân rã use case "Quản lý bản ghi và tệp ghi âm". Người dùng tải lên tệp ghi âm hoặc ghi âm trực tiếp trên trình duyệt; cả hai use case đều bao gồm (include) bước kiểm tra định dạng, kích thước và hạn mức của gói, và đều bao gồm use case xử lý bản ghi gồm phiên âm, tóm tắt và lập chỉ mục. Gladia và dịch vụ LLM là tác nhân phụ của use case xử lý bản ghi. Phiên ghi âm bị gián đoạn do mất mạng hoặc đóng tab được tiếp tục bằng một use case mở rộng (extend). Người dùng theo dõi tiến độ xử lý và có thể yêu cầu xử lý lại khi bản ghi thất bại; use case xử lý lại mở rộng use case theo dõi tiến độ tại điểm bản ghi ở trạng thái lỗi. Ngoài ra người dùng tìm kiếm, lọc, phân trang danh sách, đưa bản ghi vào thùng rác, khôi phục hoặc xóa vĩnh viễn, và gom bản ghi vào dự án.

![Biểu đồ use case phân rã "Quản lý bản ghi và tệp ghi âm"](Hinhve/so-do/uc-ban-ghi.png){#fig:uc-ban-ghi width=0.9}

### Biểu đồ use case phân rã "Biên tập transcript" {#sec:c2-2-3}

Hình [[fig:uc-bien-tap]] phân rã use case "Biên tập transcript". Người có quyền sửa, gồm người tạo bản ghi, chủ sở hữu hoặc biên tập viên của dự án liên kết và khách có liên kết quyền sửa, thực hiện được các thao tác ghi là sửa nội dung một đoạn, đổi tên một người nói trên toàn bản ghi, xóa đoạn và ẩn nội dung nhạy cảm. Mọi thao tác ghi bao gồm bước kiểm tra phiên bản (`expected_revision`) để phát hiện xung đột khi hai người cùng sửa. Người có quyền xem, kể cả khách, tìm kiếm trong transcript, phát lại âm thanh đồng bộ với đoạn đang đọc và xem lịch sử thay đổi. Use case hoàn tác mở rộng use case xem lịch sử: từ một mục trong lịch sử, người có quyền sửa đảo ngược thay đổi đó.

![Biểu đồ use case phân rã "Biên tập transcript"](Hinhve/so-do/uc-bien-tap.png){#fig:uc-bien-tap width=0.9}

### Biểu đồ use case phân rã "Sử dụng trợ lý bản ghi" {#sec:c2-2-4}

Hình [[fig:uc-tro-ly]] phân rã use case "Sử dụng trợ lý bản ghi". Mọi người có quyền xem, kể cả khách, được hỏi đáp có trích dẫn và chọn các đoạn transcript làm ngữ cảnh cho câu hỏi; người dùng gói miễn phí bị giới hạn số câu hỏi mỗi tháng. Use case nghe lại đoạn được trích dẫn mở rộng use case hỏi đáp. Người dùng gói trả phí yêu cầu trợ lý chỉnh sửa bằng ngôn ngữ tự nhiên, use case này bao gồm bước duyệt hoặc từ chối đề xuất; use case sửa đề xuất trước khi duyệt mở rộng use case duyệt. Che nội dung theo yêu cầu của người nói và sửa chính tả, dấu câu theo phạm vi là hai chuyên biệt hóa của yêu cầu chỉnh sửa. Người dùng gói trả phí cũng yêu cầu trợ lý sinh tài liệu như biên bản DOCX, thư điện tử hay phụ đề SRT, rồi tải tài liệu về. Dịch vụ LLM là tác nhân phụ của các use case cần mô hình ngôn ngữ.

![Biểu đồ use case phân rã "Sử dụng trợ lý bản ghi"](Hinhve/so-do/uc-tro-ly.png){#fig:uc-tro-ly width=0.95}

### Biểu đồ use case phân rã "Quản lý tài khoản và dự án" {#sec:c2-2-5}

Từ thanh bên, người dùng có thể mở nhiều hội thoại, tìm theo tên, đổi tên hoặc xóa hội thoại. Trong một bản ghi, người dùng có quyền biên tập và gói phù hợp có thể duyệt đề xuất. Trong hội thoại toàn thư viện, trợ lý chỉ tra cứu. Khi được hỏi về bản ghi đã xóa, trợ lý tìm trong thùng rác của chính người hỏi theo thời điểm xóa và trả thẻ dẫn tới thùng rác. Với bản ghi đang hoạt động, người dùng có thể mở đoạn được trích ngay tại thời điểm phát tương ứng.

Hình [[fig:uc-tai-khoan-du-an]] phân rã nhóm use case về tài khoản và dự án. Người dùng đăng ký, đăng nhập, đặt lại mật khẩu qua thư điện tử, xem và thu hồi các thiết bị đang đăng nhập, cập nhật hồ sơ, đổi mật khẩu hoặc xóa tài khoản. Đăng nhập bằng Google là chuyên biệt hóa của đăng nhập và có Google là tác nhân phụ. Người dùng tạo dự án và mời thành viên bằng thư điện tử hoặc liên kết mời; chủ sở hữu dự án là chuyên biệt hóa của Người dùng, được đổi vai trò thành viên, chuyển quyền sở hữu, và xóa, khôi phục hoặc nhân bản dự án.

![Biểu đồ use case phân rã "Quản lý tài khoản và dự án"](Hinhve/so-do/uc-tai-khoan-du-an.png){#fig:uc-tai-khoan-du-an width=0.9}

### Biểu đồ use case phân rã "Quản lý gói cước và thanh toán" {#sec:c2-2-6}

Hình [[fig:uc-goi-cuoc]] phân rã use case "Quản lý gói cước và thanh toán". Hệ thống có ba gói Free, Pro và Business; hạn mức phút xử lý được tính theo kỳ tháng. Người dùng xem danh sách gói và hạn mức đã dùng. Khi mua gói, hệ thống tạo đơn kèm mã VietQR; người dùng chuyển khoản và theo dõi trạng thái đơn, đơn quá hạn được hủy. SePay gửi thông báo giao dịch tới hệ thống, use case xác nhận giao dịch bao gồm việc đối chiếu số tiền, mã đơn và thời hạn trước khi kích hoạt gói mới.

![Biểu đồ use case phân rã "Quản lý gói cước và thanh toán"](Hinhve/so-do/uc-goi-cuoc.png){#fig:uc-goi-cuoc width=0.8}

### Quy trình nghiệp vụ {#sec:c2-2-7}

Hệ thống có ba quy trình nghiệp vụ quan trọng, mỗi quy trình kết hợp nhiều use case.

Quy trình thứ nhất là lập biên bản từ tệp ghi âm, minh họa trong Hình [[fig:act-xu-ly-ban-ghi]]. Người dùng tải tệp ghi âm lên; hệ thống kiểm tra tệp và hạn mức, lưu tệp vào kho đối tượng và ghi tác vụ xử lý cùng sự kiện outbox trong một giao dịch. Tiến trình nền phiên âm qua Gladia, sinh tóm tắt và lập chỉ mục tìm kiếm; trong lúc đó giao diện nhận tiến độ qua luồng sự kiện. Người dùng đọc transcript đồng thời nghe lại âm thanh, sửa lỗi nhận dạng, đổi nhãn "Speaker 1" thành tên thật và che hoặc xóa các đoạn không đưa vào biên bản. Vì transcript đã thay đổi, bản tóm tắt được đánh dấu là cũ và người dùng chủ động tạo lại. Người dùng có thể hỏi đáp để kiểm tra các quyết định, rồi xuất biên bản và chia sẻ cho thành viên.

![Biểu đồ hoạt động quy trình lập biên bản từ tệp ghi âm](Hinhve/so-do/act-xu-ly-ban-ghi.png){#fig:act-xu-ly-ban-ghi width=0.8}

Quy trình thứ hai là ghi âm trực tiếp, minh họa trong Hình [[fig:act-ghi-am-truc-tiep]]. Trình duyệt thu âm, đổi sang PCM 16 kHz và gửi từng khung có số thứ tự qua WebSocket. Máy chủ chuyển tiếp âm thanh sang dịch vụ nhận dạng cục bộ để trả về bản nháp, đồng thời lưu từng phần năm giây vào kho đối tượng. Khi người dùng dừng, máy chủ ghép các phần thành một tệp FLAC và đưa bản ghi vào cùng quy trình xử lý chính thức như tệp tải lên; bản nháp được thay hoàn toàn bằng transcript chính thức có phân tách người nói.

![Biểu đồ hoạt động quy trình ghi âm trực tiếp](Hinhve/so-do/act-ghi-am-truc-tiep.png){#fig:act-ghi-am-truc-tiep width=0.8}

Quy trình thứ ba là chỉnh sửa nội dung với sự hỗ trợ của trợ lý, minh họa trong Hình [[fig:act-duyet-de-xuat]]. Người dùng gói trả phí nhập yêu cầu bằng ngôn ngữ tự nhiên. Trợ lý tra cứu transcript để tìm đúng các đoạn liên quan rồi tạo đề xuất; hệ thống kiểm tra quyền, tính bản so sánh trước và sau, lưu đề xuất nhưng chưa thay đổi dữ liệu. Người dùng xem đề xuất, có thể sửa danh sách thao tác, rồi duyệt hoặc từ chối. Khi duyệt, hệ thống kiểm tra đề xuất chưa hết hạn và transcript chưa bị thay đổi kể từ khi đề xuất được tạo, sau đó áp dụng như một lần chỉnh sửa của người dùng, ghi vào lịch sử với tác nhân là trợ lý. Người dùng có thể hoàn tác ngay sau khi duyệt hoặc từ lịch sử.

![Biểu đồ hoạt động quy trình chỉnh sửa có sự hỗ trợ của trợ lý](Hinhve/so-do/act-duyet-de-xuat.png){#fig:act-duyet-de-xuat width=0.8}

## Đặc tả chức năng {#sec:c2-3}

Mục này đặc tả năm use case quan trọng nhất. Mỗi đặc tả gồm tên use case, tác nhân, tiền điều kiện, luồng sự kiện chính, luồng sự kiện thay thế và hậu điều kiện. Mã lỗi trong ngoặc là mã trả về của API, dùng để đối chiếu với các ca kiểm thử ở mục [[sec:c4-4]].

### Đặc tả use case "Tải lên và xử lý tệp ghi âm" {#sec:c2-3-1}

Bảng [[tab:t2-3]] trình bày đặc tả use case "Tải lên và xử lý tệp ghi âm".

| Mục | Nội dung |
|---|---|
| Mã use case | UC-03 |
| Tên use case | Tải lên và xử lý tệp ghi âm |
| Tác nhân chính | Người dùng |
| Tác nhân phụ | Gladia, Dịch vụ LLM |
| Tiền điều kiện | Người dùng đã đăng nhập; nếu tải vào cuộc họp có sẵn thì người dùng có quyền sửa cuộc họp đó và cuộc họp không đang xử lý. |

: Đặc tả use case "Tải lên và xử lý tệp ghi âm" {#tab:t2-3}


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
| 11 | Người dùng | Giao diện nhận trạng thái qua luồng sự kiện SSE (xem UC-16), tự chuyển sang thăm dò mỗi 4 giây nếu mất kết nối, và hiển thị transcript khi cuộc họp sẵn sàng. |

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

Luồng hoạt động tổng thể của use case này được minh họa ở Hình [[fig:act-xu-ly-ban-ghi]].

### Đặc tả use case "Biên tập transcript" {#sec:c2-3-2}

Bảng [[tab:t2-4]] trình bày đặc tả use case "Biên tập transcript".

| Mục | Nội dung |
|---|---|
| Mã use case | UC-04 |
| Tên use case | Biên tập transcript |
| Tác nhân chính | Người dùng có quyền sửa; Khách có liên kết quyền sửa |
| Tiền điều kiện | Cuộc họp đã có transcript. |

: Đặc tả use case "Biên tập transcript" {#tab:t2-4}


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

### Đặc tả use case "Hỏi đáp có trích dẫn" {#sec:c2-3-3}

Bảng [[tab:t2-5]] trình bày đặc tả use case "Hỏi đáp có trích dẫn".

| Mục | Nội dung |
|---|---|
| Mã use case | UC-06 (nhánh hỏi đáp) |
| Tên use case | Hỏi đáp có trích dẫn |
| Tác nhân chính | Người dùng, Khách |
| Tác nhân phụ | Dịch vụ LLM |
| Tiền điều kiện | Người gọi có quyền xem cuộc họp; chỉ mục tìm kiếm của cuộc họp ở trạng thái sẵn sàng hoặc cũ. |

: Đặc tả use case "Hỏi đáp có trích dẫn" {#tab:t2-5}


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

### Đặc tả use case "Yêu cầu trợ lý chỉnh sửa và duyệt đề xuất" {#sec:c2-3-4}

Bảng [[tab:t2-6]] trình bày đặc tả use case "Yêu cầu trợ lý chỉnh sửa và duyệt đề xuất".

| Mục | Nội dung |
|---|---|
| Mã use case | UC-06 (nhánh đề xuất) |
| Tên use case | Yêu cầu trợ lý chỉnh sửa và duyệt đề xuất |
| Tác nhân chính | Người dùng gói trả phí |
| Tác nhân phụ | Dịch vụ LLM |
| Tiền điều kiện | Người dùng có quyền sửa cuộc họp; gói hiện tại có tính năng công cụ trợ lý; cuộc họp đã có transcript và chỉ mục. |

: Đặc tả use case "Yêu cầu trợ lý chỉnh sửa và duyệt đề xuất" {#tab:t2-6}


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
| 9 | Hệ thống | Áp dụng thao tác qua cùng tầng lệnh biên tập như UC-04, ghi lịch sử với tác nhân là trợ lý, đánh dấu đề xuất `applied`. |
| 10 | Hệ thống | Hiển thị thông báo kèm nút "Hoàn tác". |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 2a | Hệ thống | Gói Free: không cấp công cụ ghi, chỉ trả lời hỏi đáp có trích dẫn như nhánh hỏi đáp của UC-06. |
| 5a | Hệ thống | Người dùng chỉ có quyền xem: đề xuất bị từ chối (403), trợ lý giải thích cho người dùng. |
| 7a | Người dùng | Sửa danh sách thao tác rồi mới áp dụng: hệ thống kiểm tra lại toàn bộ thao tác đã sửa. |
| 7b | Người dùng | Nhấn "Bỏ qua": đề xuất chuyển `rejected`, không thay đổi dữ liệu. |
| 8a | Hệ thống | Đề xuất quá 30 phút (`PROPOSAL_EXPIRED`) hoặc transcript đã đổi (`PROPOSAL_STALE`, 409): đề xuất chuyển `expired`, người dùng yêu cầu trợ lý làm lại. |
| 8b | Hệ thống | Đề xuất đã được quyết định trước đó: báo lỗi (`ALREADY_DECIDED`). |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Nếu duyệt: transcript thay đổi đúng như bản so sánh, lịch sử ghi tác nhân là trợ lý và hoàn tác được. Nếu từ chối hoặc hết hạn: dữ liệu không đổi. |

Luồng hoạt động của use case này trùng với quy trình nghiệp vụ ở Hình [[fig:act-duyet-de-xuat]].

### Đặc tả use case "Ghi âm trực tiếp có transcript nháp" {#sec:c2-3-7}

Bảng [[tab:t2-10]] trình bày đặc tả use case "Ghi âm trực tiếp có transcript nháp".

| Mục | Nội dung |
|---|---|
| Mã use case | UC-15 |
| Tên use case | Ghi âm trực tiếp có transcript nháp |
| Tác nhân chính | Người dùng |
| Tác nhân phụ | Gladia, Dịch vụ LLM |
| Tiền điều kiện | Người dùng đã đăng nhập, trang chạy trên HTTPS hoặc `localhost`, có micro và còn hạn mức phút xử lý. |

: Đặc tả use case "Ghi âm trực tiếp có transcript nháp" {#tab:t2-10}


**Luồng sự kiện chính**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1 | Người dùng | Mở trang ghi âm, nhập tiêu đề, bấm "Bắt Đầu Ghi Âm" và cấp quyền micro. |
| 2 | Hệ thống | Tạo cuộc họp ở trạng thái `recording`, mở kết nối WebSocket tới máy chủ; máy chủ mở một phiên nhận dạng cục bộ. |
| 3 | Hệ thống | Trình duyệt đổi âm thanh sang PCM 16 kHz và gửi liên tục các khung có số thứ tự; máy chủ lưu từng phần năm giây vào kho đối tượng và chuyển tiếp cho mô hình nhận dạng. |
| 4 | Hệ thống | Hiển thị dòng đang nói màu nhạt và dòng đã chốt màu đậm, kèm nhãn "Bản nháp — chưa phân biệt người nói". |
| 5 | Người dùng | Có thể tạm dừng và tiếp tục thu. |
| 6 | Người dùng | Bấm "Dừng & Xử Lý". |
| 7 | Hệ thống | Ghép các phần thành một tệp FLAC, lưu như tệp tải lên, chuyển cuộc họp sang `uploaded` và xếp tác vụ xử lý chính thức như UC-03; trình duyệt chuyển sang trang cuộc họp. |

**Luồng sự kiện thay thế**

| STT | Thực hiện bởi | Hành động |
|---|---|---|
| 1a | Hệ thống | Người dùng từ chối quyền micro hoặc hết hạn mức (402): báo lỗi, không tạo cuộc họp. |
| 2a | Hệ thống | Mô hình nhận dạng cục bộ quá tải hoặc chưa sẵn sàng (`LIVE_CAPACITY`, `LIVE_ASR_UNAVAILABLE`): vẫn ghi âm, hiển thị "Chỉ ghi âm, không có bản nháp". |
| 3a | Hệ thống | Mất mạng: trình duyệt đệm âm thanh cục bộ tối đa 10 phút, nối lại rồi gửi bù theo số thứ tự khung; máy chủ loại khung trùng. |
| 3b | Hệ thống | Đóng tab hoặc rời trang: phiên chuyển sang trạng thái gián đoạn, mất tối đa năm giây âm thanh cuối. |
| 3c | Hệ thống | Còn không quá 5 phút hạn mức thì cảnh báo; hết hạn mức thì tự dừng và kết thúc phiên. |
| 7a | Người dùng | Phiên gián đoạn: mở lại trang ghi âm hoặc trang cuộc họp, chọn "Tiếp tục ghi" hoặc "Kết thúc & xử lý". |
| 7b | Hệ thống | Gián đoạn quá 30 phút: tự kết thúc và xử lý; nếu không có âm thanh thì xóa cuộc họp. |
| 7c | Hệ thống | Hai tab cùng ghi một cuộc họp: tab thứ hai bị từ chối (`LIVE_SESSION_ACTIVE`). |

| Mục | Nội dung |
|---|---|
| Hậu điều kiện | Cuộc họp có âm thanh đủ thời lượng đã ghi, transcript chính thức có người nói, tóm tắt và chỉ mục; bản nháp bị thay hoàn toàn bởi bản chính thức. Không có tác vụ xử lý chính thức nào chạy trong khi còn đang ghi. |

Luồng hoạt động của use case được minh họa ở Hình [[fig:act-ghi-am-truc-tiep]].

## Yêu cầu phi chức năng {#sec:c2-4}

Các yêu cầu phi chức năng được phân loại theo các đặc tính của mô hình chất lượng sản phẩm ISO/IEC 25010 [@iso25010] và viết ở dạng kiểm chứng được theo ISO/IEC/IEEE 29148 [@iso29148]. Cột "Kiểm chứng" ghi phương pháp: T là kiểm thử, I là kiểm tra mã nguồn hoặc cấu hình, A là phân tích số đo. Cột "Hiện trạng" phản ánh kết quả đạt được tại thời điểm viết đồ án; các chỉ tiêu hiệu năng chưa được đo trên môi trường triển khai thật được ghi rõ là chưa đo, còn các chỉ tiêu chất lượng AI có kết quả ở mục [[sec:c4-5]]. Bảng [[tab:t2-9]] liệt kê các yêu cầu tiêu biểu; danh sách đầy đủ nằm trong tài liệu đặc tả yêu cầu của dự án.

| Đặc tính | Mã | Yêu cầu | Kiểm chứng | Hiện trạng |
|---|---|---|---|---|
| Hiệu năng | NFR-PERF-01 | API đọc thông thường đạt p95 không quá 500 ms với 20 người dùng đồng thời | A | Chưa đo |
| Hiệu năng | NFR-PERF-04 | Truy hồi lai đạt p95 không quá 300 ms cho cuộc họp 2 giờ (khoảng 1.500 đoạn) | A | Chưa đo |
| Hiệu năng | NFR-PERF-05 | Hỗ trợ tệp 500 MB, ghi luồng xuống đĩa thay vì nạp toàn bộ vào bộ nhớ | T, I | Đạt |
| Hiệu năng | NFR-PERF-08 | Hệ số thời gian thực (RTF) của nhận dạng cục bộ không quá 0,3 trên một vCPU | A | Đạt, RTF 0,027 |
| Bảo mật | NFR-SEC-02 | Chỉ Nginx mở cổng ra ngoài; cơ sở dữ liệu, Redis và hai dịch vụ FastAPI không công khai | I | Đạt |
| Bảo mật | NFR-SEC-06 | Môi trường production từ chối khởi động nếu khóa bí mật mặc định hoặc ngắn hơn 32 ký tự, bật chế độ gỡ lỗi hoặc dùng tài khoản VietQR mặc định | T | Đạt |
| Bảo mật | NFR-SEC-08 | Mọi API theo cuộc họp kiểm tra quyền qua một điểm duy nhất; trợ lý không vượt quyền người dùng | T | Đạt |
| Bảo mật | NFR-SEC-13 | Nội dung transcript được coi là dữ liệu không tin cậy; trợ lý không ghi trực tiếp được | T, A | Đạt với trợ lý giả lập; chưa đánh giá trên mô hình thật |
| Tin cậy | NFR-REL-06 | Không lưu hay hiển thị nội dung do hệ thống tự bịa trong production | T | Đạt |
| Tin cậy | NFR-REL-07 | Không mất tác vụ khi Redis ngừng hoạt động | T | Đạt |
| Bảo trì | NFR-MNT-01 | Mã nguồn qua công cụ kiểm tra tĩnh (`ruff`, ESLint) không lỗi | T | Đạt |
| Khả dụng | NFR-USE-02 | Trạng thái xử lý luôn hiển thị; cuộc họp lỗi có lý do và nút "Thử lại" | T | Đạt |
| Khả dụng | NFR-USE-04 | Mọi thao tác thay đổi dữ liệu có phản hồi; thao tác của trợ lý có "Hoàn tác" | T | Đạt |
| Tương thích | NFR-CMP-03 | Đổi nhà cung cấp LLM hoặc mô hình bằng biến môi trường, không sửa mã nghiệp vụ | I, T | Một phần |
| Chất lượng AI | NFR-AIQ-01 | WER tiếng Việt của Gladia không quá 20% trên tập kiểm thử sạch | A | Đạt, 8,6% (FLEURS), 13,5% (cuộc họp tổng hợp) |
| Chất lượng AI | NFR-AIQ-02 | DER không quá 25% với 2 đến 4 người nói | A | Chưa kiểm trên 2 đến 4 người. Mẫu tổng hợp 5 người đạt 11,6% |
| Chất lượng AI | NFR-AIQ-03 | Recall@5 của truy hồi không thấp hơn 0,80 | A | 0,752 trên cuộc họp tổng hợp và 0,900 trên podcast |
| Chất lượng AI | NFR-AIQ-05 | Độ chính xác trích dẫn không thấp hơn 0,90 | A | Chưa đạt, 81,5% |
| Chất lượng AI | NFR-AIQ-06 | Từ chối đúng khi câu hỏi không có trong cuộc họp, không thấp hơn 0,90 | A | Đạt, 10/10 |
| Chất lượng AI | NFR-AIQ-11 | WER bản nháp cục bộ so với bản Gladia không quá 30% | A | Đạt, 13,8% trên một tệp thử |

: Các yêu cầu phi chức năng tiêu biểu {#tab:t2-9}


Bên cạnh các chỉ tiêu trên, hệ thống có các ràng buộc kỹ thuật sau. Toàn bộ phần tự vận hành phải chạy được trên một máy chủ CPU bằng Docker Compose, không yêu cầu GPU. Dữ liệu quan hệ và vector cùng nằm trong PostgreSQL để lọc theo cuộc họp bằng SQL. Giao diện bằng tiếng Việt, dùng được trên trình duyệt máy tính và đọc được trên màn hình điện thoại. Ghi âm bằng microphone ngoài `localhost` bắt buộc chạy qua HTTPS do chính sách của trình duyệt.

Trong hồ sơ, người dùng có thể tải ảnh đại diện JPEG, PNG hoặc WebP tối đa 5 MiB. Máy chủ kiểm tra kích thước ảnh, thu nhỏ vừa khung 512 × 512 pixel và lưu bản PNG vào kho đối tượng riêng.

Chương này đã xác định bốn tác nhân là người và ba hệ thống ngoài, sáu biểu đồ use case, ba quy trình nghiệp vụ và đặc tả chi tiết năm use case quan trọng. Hai yêu cầu có ảnh hưởng lớn nhất tới thiết kế là trợ lý chỉ được thay đổi dữ liệu qua bước duyệt của con người, và mọi chỉnh sửa transcript phải có phiên bản, truy vết được và hoàn tác được. Chương [[chapter:Methodology]] trình bày nền tảng lý thuyết và công nghệ dùng để đáp ứng các yêu cầu này.
