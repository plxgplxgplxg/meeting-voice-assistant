# CHƯƠNG 5. CÁC GIẢI PHÁP VÀ ĐÓNG GÓP NỔI BẬT

<!-- Mẫu: tối thiểu 5 trang. Mỗi giải pháp/đóng góp là một mục độc lập gồm (i) bài toán, (ii) giải pháp, (iii) kết quả. Không lặp lại nội dung đã trình bày ở chương trước. -->

Chương 4 đã trình bày kiến trúc và thiết kế chi tiết của hệ thống, trong đó một số thiết kế chỉ được nêu ngắn gọn. Chương này phân tích bốn giải pháp mà sinh viên coi là đóng góp chính của đồ án. Mục 5.1 trình bày cơ chế cho phép tác tử AI thao tác trên dữ liệu mà không vượt quyền và không thay đổi dữ liệu khi chưa có sự đồng ý của con người. Mục 5.2 trình bày mô hình phiên bản transcript cho phép hoàn tác chính xác và chống ghi đè khi sửa đồng thời. Mục 5.3 trình bày quy trình xử lý nền không mất tác vụ khi hàng đợi gặp sự cố. Mục 5.4 trình bày điểm phân quyền duy nhất dùng chung cho mọi đường truy cập dữ liệu. Mỗi mục gồm ba phần: bài toán, giải pháp và kết quả.

## 5.1 Tác tử trợ lý cuộc họp theo nguyên tắc "đề xuất trước, ghi sau"

### 5.1.1 Bài toán

Yêu cầu của người dùng là ra lệnh bằng ngôn ngữ tự nhiên như "đổi tên Speaker 1 thành An" hay "xóa các đoạn nói chuyện ngoài lề ở cuối buổi", và trợ lý phải thực hiện được. Cách hiện thực trực tiếp là cấp cho tác tử các công cụ ghi vào cơ sở dữ liệu. Cách này gặp ba rủi ro. Thứ nhất, mô hình ngôn ngữ có thể hiểu sai yêu cầu, ví dụ đổi tên nhầm người nói, và thay đổi đã ghi vào biên bản trước khi người dùng nhận ra. Thứ hai, như đã trình bày ở mục 3.3, transcript là dữ liệu do bên ngoài cung cấp; một câu nói trong cuộc họp có thể là lệnh chèn gián tiếp [29], và nếu tác tử có quyền ghi thì kẻ tấn công điều khiển được dữ liệu của người dùng. Thứ ba, nếu tác tử dùng một khóa dịch vụ có toàn quyền để gọi API, một tác tử bị chiếm quyền có thể đọc hoặc sửa cuộc họp của người khác. Đây chính là hai rủi ro chèn lệnh và quyền tự quyết quá mức trong danh sách của OWASP [30].

Một khó khăn kỹ thuật nữa là thời gian. Người dùng có thể xem đề xuất sau vài giây hoặc vài phút; giữ tiến trình tác tử chờ phê duyệt trong suốt thời gian đó chiếm tài nguyên, và nếu tiến trình khởi động lại thì trạng thái chờ bị mất.

### 5.1.2 Giải pháp

Giải pháp gồm ba thành phần bổ trợ nhau.

Thành phần thứ nhất là **công cụ ghi chỉ tạo đề xuất**. Trong chín công cụ của tác tử, năm công cụ chỉ đọc (`get_meeting_overview`, `search_transcript`, `read_segments`, `find_text`, `get_summary`), một công cụ sinh tài liệu dẫn xuất không làm thay đổi cuộc họp (`create_artifact`), và ba công cụ còn lại (`propose_transcript_edits`, `propose_action_item_changes`, `request_summary_regeneration`) chỉ gửi đề xuất về dịch vụ nghiệp vụ. Dịch vụ nghiệp vụ kiểm tra quyền, gọi `TranscriptEditor.preview` để tính bản so sánh mà không ghi, rồi lưu một dòng `agent_actions` ở trạng thái `proposed` kèm `base_revision` là phiên bản transcript mà tác tử đã đọc. Việc áp dụng là một yêu cầu HTTP riêng do người dùng gửi từ giao diện. Khi duyệt, dịch vụ kiểm tra người duyệt là chủ hội thoại, đề xuất chưa quá 30 phút và `base_revision` vẫn bằng phiên bản hiện tại, sau đó gọi đúng `TranscriptEditor.apply` mà giao diện dùng, với tác nhân là trợ lý. Vì đề xuất được lưu trong cơ sở dữ liệu, tác tử kết thúc lượt ngay sau khi tạo đề xuất; không có tiến trình nào phải chờ phê duyệt. Đây là lý do đồ án không dùng cơ chế tạm dừng đồ thị của LangGraph mà dùng một bảng đề xuất bền vững.

Thành phần thứ hai là **token ủy quyền giới hạn phạm vi**. Mỗi khi người dùng gửi tin nhắn, dịch vụ nghiệp vụ ký một JWT [48] riêng cho lượt đó với các trường: đối tượng sử dụng `aud=agent`, thời hạn 5 phút, phạm vi `scope=meeting:{id}`, mã hội thoại `conv` và phiên bản token của người dùng `tv`. Mỗi lời gọi công cụ phải mang đồng thời khóa dịch vụ `X-Service-Token` và token ủy quyền. Hình 5.1 trình bày các lớp kiểm tra của một lời gọi công cụ. Cuộc họp được lấy từ token chứ không từ tham số do mô hình sinh ra, nên tác tử không thể chỉ định cuộc họp khác. Quyền được tính lại ở mỗi lời gọi qua `MeetingAccessPolicy` (mục 5.4) với chính người dùng, nên tác tử không bao giờ có quyền cao hơn người đã yêu cầu nó. Khi người dùng đổi mật khẩu, `token_version` tăng và mọi token ủy quyền đang tồn tại mất hiệu lực. Token chỉ nằm trong đối tượng `HttpBackendToolClient` của dịch vụ AI, không đi vào trạng thái đồ thị hay tin nhắn mà mô hình nhìn thấy, nên mô hình không thể làm lộ token trong câu trả lời. Nginx trả 404 cho mọi đường dẫn `/internal/*`, nên API công cụ không thể gọi được từ Internet.

![Hình 5.1: Các lớp kiểm tra của một lời gọi công cụ từ tác tử](diagrams/out/h5-01-act-kiem-tra-loi-goi-cong-cu.png)

*Hình 5.1: Các lớp kiểm tra của một lời gọi công cụ từ tác tử*

Thành phần thứ ba là **đánh dấu dữ liệu không tin cậy và giới hạn tài nguyên**. Mọi kết quả công cụ chứa nội dung cuộc họp được bọc trong thẻ `<transcript>` kèm chỉ dẫn rằng đây là dữ liệu, không phải lệnh. Đồ thị bị giới hạn 8 bước, đầu ra mỗi công cụ tối đa 12.000 ký tự và mỗi đề xuất tối đa 200 thao tác. Lỗi quyền hoặc lỗi gói được trả cho mô hình dưới dạng văn bản để mô hình giải thích cho người dùng; lỗi kết nối được thử lại một lần; thao tác ghi không bao giờ được thử lại tự động. Sự kiện `proposal` gửi về giao diện được đọc lại từ cơ sở dữ liệu theo mã đề xuất thay vì tin vào nội dung do tác tử tự khai.

So với cách tiếp cận cấp quyền ghi trực tiếp, giải pháp này chấp nhận thêm một bước thao tác của người dùng để đổi lấy ba tính chất: con người luôn xem bản so sánh cuối cùng trước khi dữ liệu đổi, thay đổi đã áp dụng hoàn tác được như mọi chỉnh sửa khác (mục 5.2), và một tác tử bị điều khiển bởi lệnh chèn cũng chỉ tạo được đề xuất trong phạm vi quyền của người dùng hiện tại.

### 5.1.3 Kết quả

Cơ chế đã được hiện thực đầy đủ ở hai dịch vụ và giao diện, gồm thẻ đề xuất có bảng so sánh, cho phép sửa thao tác trước khi duyệt và thông báo hoàn tác. Các ca kiểm thử ở Bảng 4.9 xác nhận vòng đời đề xuất. Kiểm thử `test_agent_internal_api.py` xác nhận lời gọi thiếu một trong hai thông tin xác thực, sai phạm vi cuộc họp hoặc token hết hạn đều bị từ chối, và token của người dùng không dùng thay token ủy quyền được. Kiểm thử `test_a_hijacked_agent_can_only_create_proposals_never_edits` mô phỏng tác tử bị chiếm quyền, cố sửa trực tiếp và đọc cuộc họp khác, và xác nhận dữ liệu không đổi. Hạn chế còn lại là hành vi của mô hình thật, như tỷ lệ chọn đúng công cụ và mức độ kháng chèn lệnh, mới được kiểm chứng bằng tác tử giả có kịch bản; đánh giá trên mô hình thật là việc của giai đoạn tiếp theo (mục 6.2).

## 5.2 Mô hình phiên bản transcript với khóa lạc quan và hoàn tác chính xác

### 5.2.1 Bài toán

Transcript là dữ liệu được sửa nhiều nhất trong hệ thống, bởi nhiều nguồn: người dùng trên giao diện, khách có liên kết quyền sửa, và trợ lý khi đề xuất được duyệt. Ba yêu cầu nảy sinh. Một là khi hai người cùng sửa một cuộc họp, thay đổi của người này không được âm thầm ghi đè thay đổi của người kia. Hai là mọi thay đổi phải truy vết được ai làm, làm gì và khi nào, vì biên bản là văn bản cần chịu trách nhiệm. Ba là mọi thay đổi phải hoàn tác được về đúng văn bản cũ, kể cả các thao tác làm thay đổi cấu trúc như xóa, tách hay gộp đoạn. Ngoài ra, sau mỗi thay đổi, bản tóm tắt và chỉ mục tìm kiếm trở nên lỗi thời và cần được xử lý, nhưng logic sửa transcript không nên phụ thuộc vào hai thành phần đó.

Một khó khăn cài đặt cụ thể là ràng buộc duy nhất `(meeting_id, sequence_order)` của bảng đoạn transcript: khi tách một đoạn thành hai hoặc xóa đoạn ở giữa, việc đánh lại thứ tự từng dòng có thể tạm thời tạo hai dòng trùng thứ tự và vi phạm ràng buộc.

### 5.2.2 Giải pháp

Giải pháp xây dựng một tầng lệnh duy nhất, lớp `TranscriptEditor`, theo mẫu Command [32] kết hợp điều khiển tương tranh lạc quan [31]. Mỗi yêu cầu sửa là một danh sách thao tác thuộc bảy loại: sửa nội dung, thay thế chuỗi, đổi tên người nói, gán lại người nói, xóa, tách và gộp đoạn. Xử lý một yêu cầu gồm ba bước tách biệt.

Bước lập kế hoạch do `TranscriptPlanner` thực hiện, là một hàm thuần nhận trạng thái hiện tại của các đoạn và danh sách thao tác, trả về danh sách thay đổi cho từng đoạn ở dạng thêm, sửa hoặc xóa kèm ảnh chụp trước và sau. Vì là hàm thuần, bộ lập kế hoạch được kiểm thử độc lập và dùng chung cho cả xem trước lẫn áp dụng.

Bước áp dụng khóa dòng cuộc họp bằng `SELECT ... FOR UPDATE` để tuần tự hóa các yêu cầu đồng thời, sau đó so sánh `expected_revision` do máy khách gửi với `meetings.transcript_revision`. Nếu khác nhau, nghĩa là có người đã sửa sau khi máy khách đọc dữ liệu, yêu cầu bị từ chối với mã `TRANSCRIPT_REVISION_CONFLICT` và giao diện tải lại transcript. Hình 5.2 minh họa tình huống hai thẻ trình duyệt cùng sửa. Nếu khớp, dịch vụ ghi một dòng `transcript_change_sets` cùng các dòng `transcript_segment_changes` chứa ảnh chụp trước và sau, ghi thay đổi đoạn và tăng phiên bản, tất cả trong một giao dịch. Để tránh vi phạm ràng buộc thứ tự, các đoạn bị đổi thứ tự trước hết được chuyển sang một vùng giá trị tạm, sau đó mới ghi giá trị thứ tự cuối cùng. Với tác nhân là trợ lý, `expected_revision` là bắt buộc.

![Hình 5.2: Phát hiện xung đột khi hai người cùng sửa transcript](diagrams/out/h5-02-seq-xung-dot-phien-ban.png)

*Hình 5.2: Phát hiện xung đột khi hai người cùng sửa transcript*

Bước hoàn tác dựng phép nghịch đảo từ ảnh chụp trước và sau của change set: đoạn được thêm thì xóa, đoạn bị xóa thì thêm lại, đoạn bị sửa thì khôi phục ảnh chụp trước. Phép nghịch đảo được áp dụng như một change set mới tham chiếu tới change set gốc qua `reverts_change_set_id`, nên lịch sử không bao giờ bị viết lại. Hoàn tác bị từ chối nếu change set đã được hoàn tác, hoặc nếu có change set muộn hơn chạm vào cùng đoạn, vì khi đó khôi phục ảnh chụp cũ sẽ xóa mất chỉnh sửa muộn hơn. Đây là lý do bảng `transcript_segment_changes` không có khóa ngoại tới bảng đoạn: đoạn đã bị xóa vẫn phải khôi phục được.

Các phản ứng phụ được tách bằng sự kiện miền [37]. Sau khi áp dụng, `TranscriptEditor` phát sự kiện `TranscriptEdited` qua `EventBus` chạy đồng bộ trong cùng giao dịch. Bộ xử lý sự kiện chuyển trạng thái tóm tắt và chỉ mục từ `ready` sang `stale`, và ghi một sự kiện outbox dựng lại chỉ mục với thời điểm khả dụng trễ vài giây, khóa theo phiên bản. Vì bước lập chỉ mục luôn dựng từ transcript mới nhất, một loạt chỉnh sửa liên tiếp chỉ tốn một lần dựng. Bản tóm tắt không tự sinh lại để tránh tốn chi phí gọi mô hình sau mỗi lần sửa nhỏ; giao diện hiển thị thông báo "Tóm tắt đã cũ" và người dùng chủ động tạo lại.

### 5.2.3 Kết quả

Mọi đường sửa transcript, gồm các API đơn lẻ của giao diện, API thao tác hàng loạt, việc duyệt đề xuất của trợ lý và các API cũ được giữ để tương thích, đều đi qua cùng một lớp. Giao diện gửi `expected_revision` cho mọi chỉnh sửa và tải lại khi xung đột. Kiểm thử `test_every_operation_applies_and_reverts_to_the_exact_previous_state` xác nhận với cả bảy loại thao tác, áp dụng rồi hoàn tác cho kết quả trùng khớp hoàn toàn với trạng thái ban đầu; các ca ở Bảng 4.8 xác nhận phát hiện xung đột, từ chối hoàn tác ghi đè và cơ chế dựng lại chỉ mục một lần. Ngăn lịch sử trên giao diện hiển thị từng change set với tác nhân và bản so sánh. Hạn chế là chưa có kiểm thử tự động trên trình duyệt với hai thẻ sửa song song.

## 5.3 Quy trình xử lý nền bền vững với transactional outbox

### 5.3.1 Bài toán

Xử lý một tệp ghi âm gồm nhiều bước gọi dịch vụ ngoài, mỗi bước có thể mất từ vài giây tới nhiều phút: đo thời lượng, gửi tệp tới Gladia, chờ kết quả, tóm tắt, tính vector. Cách đơn giản là gửi tác vụ lên hàng đợi ngay trong yêu cầu tải lên. Cách này có hai điểm lệch. Nếu gửi tác vụ trước khi giao dịch được xác nhận, tiến trình nền có thể chạy khi dữ liệu cuộc họp chưa tồn tại, hoặc giao dịch bị hủy mà tác vụ vẫn chạy. Nếu gửi sau khi xác nhận mà Redis đang ngừng, cuộc họp nằm mãi ở trạng thái đã tải lên mà không có tác vụ nào. Phiên bản đầu của đồ án còn chạy một phần xử lý bằng tác vụ nền ngay trong tiến trình API, vốn mất khi tiến trình khởi động lại. Thêm vào đó, các dịch vụ ngoài có lỗi tạm thời, và một tác vụ có thể được giao lại cho worker khi worker gặp sự cố, nên chạy lại một bước không được tạo dữ liệu trùng hay trừ hạn mức hai lần. Cuối cùng, khi lỗi không khắc phục được, người dùng phải thấy lý do lỗi thay vì dữ liệu giả.

### 5.3.2 Giải pháp

Giải pháp kết hợp mẫu transactional outbox [34], bảng tác vụ có bộ đếm thử lại, các bước lũy đẳng [35] và máy trạng thái [33].

Khi tải lên, dịch vụ nghiệp vụ ghi cuộc họp, tệp âm thanh, một dòng `processing_jobs` loại `transcribe` và một dòng `outbox_events` trong cùng giao dịch. Celery beat chạy tác vụ `dispatch_outbox` mỗi 2 giây; tác vụ này đọc tối đa 50 sự kiện chưa gửi và đã tới thời điểm khả dụng bằng `SELECT ... FOR UPDATE SKIP LOCKED`, gửi lên Redis rồi đánh dấu đã gửi. Mệnh đề `SKIP LOCKED` cho phép nhiều tiến trình chuyển tiếp chạy song song mà không gửi trùng một sự kiện. Hình 5.3 minh họa trường hợp Redis ngừng hoạt động: sự kiện vẫn nằm trong bảng outbox và được gửi khi Redis hoạt động trở lại.

![Hình 5.3: Chuyển tiếp sự kiện outbox khi Redis tạm ngừng hoạt động](diagrams/out/h5-03-seq-outbox-redis.png)

*Hình 5.3: Chuyển tiếp sự kiện outbox khi Redis tạm ngừng hoạt động*

Mỗi tác vụ Celery `run_processing_job` chỉ thực hiện một bước và trả về `StepOutcome`. Bước phiên âm gửi tệp cho dịch vụ AI và nhận ngay mã tác vụ của Gladia; nếu kết quả chưa sẵn sàng, bước trả về thời gian chờ và tác vụ tự đặt lịch chạy lại bằng cơ chế thử lại có hẹn giờ của Celery, nên worker không bị chiếm trong lúc chờ. Lỗi tạm thời như lỗi kết nối hoặc lỗi 5xx được thử lại tối đa 3 lần với thời gian chờ tăng theo lũy thừa; bộ đếm thử lại nằm trong dòng tác vụ của cơ sở dữ liệu chứ không nằm trong bộ nhớ của Celery, nên không mất khi worker khởi động lại. Celery được cấu hình xác nhận muộn (`acks_late`) để tác vụ đang chạy dở được giao lại khi worker chết.

Các bước được thiết kế lũy đẳng. Bước phiên âm thay toàn bộ đoạn transcript thay vì chèn thêm. Bước lập chỉ mục thay toàn bộ chỉ mục của cuộc họp. Mỗi tác vụ có `idempotency_key` duy nhất nên cùng một yêu cầu không tạo hai tác vụ. Hạn mức được ghi vào `meeting_quota_usage_events` với ràng buộc duy nhất trên `audio_file_id`, nên một tệp chỉ bị tính một lần dù được xử lý lại. Khi phiên âm xong, sự kiện `TranscriptReplaced` tạo hai tác vụ độc lập là tóm tắt và lập chỉ mục; cuộc họp chuyển `ready` khi cả hai kết thúc, và lỗi tóm tắt không làm mất transcript. Mọi chuyển trạng thái của cuộc họp đi qua hàm `transition` của máy trạng thái ở Hình 4.10; khi hết lượt thử, cuộc họp chuyển `failed` kèm `failure_stage` và `failure_reason`, không sinh dữ liệu mẫu, và người dùng có nút "Thử lại".

### 5.3.3 Kết quả

Kiểm thử `test_upload_queues_the_job_through_the_outbox_in_the_same_transaction` xác nhận tác vụ và sự kiện được ghi cùng giao dịch với cuộc họp. Kiểm thử `test_relay_publishes_pending_events_once_and_in_order` xác nhận mỗi sự kiện được gửi đúng một lần và theo thứ tự, còn `test_broker_outage_leaves_events_pending_until_it_recovers` xác nhận khi bộ gửi lỗi, sự kiện vẫn ở trạng thái chưa gửi và được gửi ở lần chuyển tiếp sau. Các ca trong `test_processing.py` xác nhận thử lại, chuyển trạng thái lỗi kèm lý do và không trừ hạn mức khi thất bại. Tiến trình API không còn chạy tác vụ nền nào. Hạn chế còn lại là chưa có giới hạn thời gian chạy tối đa cho tác vụ Celery và chưa có trạng thái riêng cho tác vụ hỏng vĩnh viễn để người vận hành xem lại.

## 5.4 Điểm phân quyền duy nhất cho giao diện, tác vụ nền và tác tử

### 5.4.1 Bài toán

Một cuộc họp có thể được truy cập qua nhiều nguồn quyền: người tạo, vai trò trong dự án liên kết (chủ sở hữu, biên tập viên, người xem), liên kết chia sẻ quyền xem hoặc quyền sửa. Đồng thời có nhiều đường truy cập: hơn sáu mươi API REST, các bước của tác vụ nền và các công cụ của tác tử. Nếu mỗi API tự kiểm tra quyền, các quy tắc dễ lệch nhau; đợt rà soát kiến trúc giữa quá trình làm đồ án cho thấy đúng vấn đề này: logic phân quyền nằm rải rác trong các endpoint, phần lớn tài nguyên con của cuộc họp không được kiểm tra quyền, nên ai biết mã định danh cuộc họp cũng đọc hoặc sửa được (lỗi tham chiếu đối tượng trực tiếp không an toàn, IDOR). Với sự xuất hiện của tác tử, rủi ro tăng lên vì một quy tắc lỏng ở API công cụ có thể bị khai thác qua lệnh chèn.

### 5.4.2 Giải pháp

Giải pháp tập trung toàn bộ quyết định vào lớp `MeetingAccessPolicy` với một phương thức `require(actor, meetingId, permission)`. Quyền được mô hình hóa thành ba cấp có thứ tự VIEW < EDIT < MANAGE. Tác nhân được biểu diễn bằng lớp `Actor` thuộc tầng miền, ghi nhận người dùng (nếu có), liên kết chia sẻ (nếu có) và đường truy cập `via` là người dùng, liên kết chia sẻ hay tác tử. Chính sách tính quyền cao nhất trong các nguồn: người tạo có MANAGE; chủ sở hữu hoặc biên tập viên dự án liên kết có EDIT; người xem dự án có VIEW; liên kết chia sẻ chưa thu hồi, chưa hết hạn cho VIEW hoặc EDIT theo quyền của liên kết, được đối chiếu bằng băm SHA-256 của token vì cơ sở dữ liệu chỉ lưu băm, và không bao giờ cho MANAGE; tác tử không được dùng liên kết chia sẻ. Cuộc họp đã xóa mềm không tồn tại với bất kỳ ai, và cuộc họp cũ không có người tạo không ai quản lý được.

Ở tầng giao tiếp, các API không viết logic quyền mà chỉ khai báo quyền cần có qua dependency `MeetingForView`, `MeetingForEdit` hoặc `MeetingForManage`. Ở tầng dịch vụ, `TranscriptEditor`, `AgentActionService` và các dịch vụ khác gọi lại `require` cho thao tác của mình, nên đường gọi từ tác vụ nền hay tác tử cũng chịu cùng quy tắc. API trả về `my_permission` của người gọi cho từng cuộc họp, và giao diện dùng giá trị này để hiển thị hoặc ẩn các nút, nên giao diện không tự suy luận quyền.

### 5.4.3 Kết quả

Ma trận `test_route_authorization_matrix` sinh tự động các tổ hợp giữa danh sách API theo cuộc họp, kể cả API lịch sử, đề xuất và tài liệu, với bảy vai trò, và khẳng định mọi vai trò thấp hơn quyền yêu cầu đều nhận mã lỗi `MEETING_FORBIDDEN`. Khi thêm một API mới, chỉ cần thêm một dòng vào danh sách để API đó được kiểm tra với mọi vai trò. Các kiểm thử bổ sung xác nhận cuộc họp đã xóa trả 404 với mọi người, đối chiếu token chia sẻ từ chối token sai, và API cũ trên đoạn transcript kiểm tra quyền theo cuộc họp sở hữu đoạn đó. Nhờ điểm phân quyền duy nhất, cơ chế an toàn của tác tử ở mục 5.1 chỉ cần bảo đảm tác tử luôn mang danh tính của người dùng; phần quyết định quyền được dùng lại hoàn toàn.

Chương này đã trình bày bốn giải pháp chính của đồ án. Cơ chế "đề xuất trước, ghi sau" cùng token ủy quyền giới hạn phạm vi giúp tác tử AI hữu ích mà không vượt quyền người dùng; mô hình phiên bản transcript bảo đảm mọi thay đổi truy vết và hoàn tác được; quy trình outbox bảo đảm không mất tác vụ khi hạ tầng gặp sự cố; và điểm phân quyền duy nhất giữ cho mọi đường truy cập tuân theo cùng một bộ quy tắc. Chương 6 sẽ tổng kết kết quả và đề xuất hướng phát triển.

---

[Trang trước: Chương 4](40-chuong-4-phan-tich-thiet-ke-trien-khai-va-danh-gia-he-thong.md) | [Trang sau: Chương 6](60-chuong-6-ket-luan-va-huong-phat-trien.md)
