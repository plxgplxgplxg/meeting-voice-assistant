# CÁC GIẢI PHÁP VÀ ĐÓNG GÓP NỔI BẬT

Chương này trình bày sáu giải pháp được dành nhiều công sức nhất. Hai giải pháp đầu thuộc về trợ lý AI. Bốn giải pháp sau là phần nền giữ cho dữ liệu đúng và an toàn, nhờ đó trợ lý mới có thể thao tác trên dữ liệu thật. Mỗi mục nêu vấn đề gặp phải, cách giải quyết và điểm còn hạn chế.

## Trợ lý chỉ đề xuất, người dùng quyết định {#sec:c5-1}

Người dùng muốn ra lệnh bằng lời như "đổi Speaker 1 thành An" hay "giao việc này cho Minh". Cách nhanh nhất là cho agent ghi thẳng vào database, nhưng cách này có nhiều rủi ro. Mô hình có thể hiểu sai và dữ liệu đã đổi trước khi người dùng kịp nhận ra. Một câu nói trong cuộc họp cũng có thể trở thành lệnh giả điều khiển agent [@greshake]. Nếu agent dùng một khóa có toàn quyền thì khi bị lợi dụng, nó đọc được cả cuộc họp của người khác.

Vì vậy, các tool thay đổi dữ liệu trong hệ thống chỉ tạo ra đề xuất. Với yêu cầu sửa transcript, backend tính sẵn bản so sánh trước và sau, ghi lại phiên bản transcript mà agent đã đọc, rồi lưu đề xuất ở trạng thái chờ. Người dùng có thể sửa hoặc bỏ bớt thao tác trước khi duyệt. Khi duyệt, backend kiểm tra người duyệt có đúng là chủ hội thoại không, đề xuất còn trong hạn 30 phút không và transcript có vừa bị sửa không, sau đó mới áp dụng. LangGraph có sẵn cơ chế tạm dừng agent để chờ người duyệt, nhưng đồ án không dùng. Người dùng có thể nhiều phút sau mới xem, nên lưu đề xuất vào database rồi cho agent kết thúc sẽ gọn hơn.

Quyền của agent cũng được giới hạn. Với mỗi tin nhắn, backend cấp cho agent một token có hiệu lực 5 phút, chỉ dùng cho cuộc họp đang mở hoặc thư viện của người hỏi. Mã cuộc họp lấy từ token chứ không lấy từ tham số do mô hình viết ra, và quyền được tính lại ở mỗi lần gọi. Token không nằm trong nội dung gửi cho mô hình nên mô hình không thể làm lộ nó. Nội dung transcript đưa cho mô hình được bọc riêng và ghi rõ đây là dữ liệu, không phải lệnh.

Với cách làm này, trong trường hợp xấu nhất là agent bị điều khiển, nó vẫn chỉ đọc được những gì người dùng vốn đọc được và chỉ tạo được đề xuất. Đổi lại, người dùng phải thêm một lần bấm duyệt. Để bớt phiền, thẻ đề xuất nằm ngay trong khung hội thoại và cho phép duyệt từng phần.

## Trợ lý bám theo diễn biến cuộc họp {#sec:c5-2}

Người dùng cần những thứ khác nhau ở từng thời điểm. Trước buổi họp, họ muốn biết lần trước chốt gì. Đang họp, họ cần bắt kịp phần vừa bàn. Họp xong, họ cần biên bản và đầu việc. Nếu chỉ có một khung chat chung với tất cả tool thì mô hình dễ chọn nhầm, còn người đang họp lại không có thời gian nghĩ xem nên hỏi gì.

Hệ thống chọn sẵn bộ tool và gợi ý theo nơi người dùng mở trợ lý. Trong phòng họp, mười phút hội thoại gần nhất được đưa sẵn vào ngữ cảnh để trả lời nhanh hơn. Các yêu cầu hay dùng được soạn thành mười hai công thức hiện dưới dạng nút bấm, ví dụ "Tôi đã bỏ lỡ gì" trong phòng họp hoặc "Lập biên bản" sau khi họp xong. Người dùng cũng tự lưu được công thức riêng.

Trợ lý còn chủ động nhắc trong phòng họp. Khi nhóm nói tới một việc đã chốt trước đó, hệ thống hiện thẻ nhắc lại quyết định cũ kèm liên kết tới cuộc họp gốc. Để phát hiện, hệ thống so đoạn hội thoại khoảng 60 giây gần nhất với các quyết định và đầu việc trong cùng dự án bằng hệ số Jaccard:

$$J(A,B)=\frac{|A\cap B|}{|A\cup B|}$$ {#eq:jaccard}

trong đó $A$ và $B$ là tập các cụm từ của hai đoạn sau khi bỏ dấu và các từ không mang nghĩa. Ngưỡng được đặt ở mức cao là 0,82, và hai thẻ cách nhau ít nhất 120 giây. Đồ án chọn thà bỏ sót còn hơn nhắc sai giữa lúc mọi người đang nói. Người dùng có thể ẩn từng thẻ hoặc tắt hẳn, đúng với khuyến nghị về thiết kế trợ lý AI [@hai].

Trong một phòng họp, không phải ai cũng được xem mọi cuộc họp cũ. Vì thế câu trả lời của trợ lý mặc định chỉ người hỏi nhìn thấy. Khi người đó chia sẻ vào khung chat, hệ thống kiểm tra quyền của từng thành viên với nguồn được dẫn và che nội dung nếu có người không được xem. Trường hợp một lượt hỏi bị đứt giữa chừng, hệ thống chỉ cho chạy lại khi agent chưa tạo đề xuất nào, nhờ vậy không sinh ra hai đề xuất giống nhau.

Hạn chế của thẻ nhắc là chỉ so từ ngữ, nên khi nhóm diễn đạt theo cách khác hẳn thì hệ thống không nhận ra.

## Ghi âm theo lượt không mất âm thanh {#sec:c5-3}

Khi cả nhóm ngồi cùng phòng, nếu nhiều máy cùng ghi thì âm thanh bị chồng lên nhau. Hệ thống vì vậy chỉ cho một người ghi tại một thời điểm và người này có thể chuyển lượt cho người khác. Khó khăn là bản ghi cuối cùng vẫn phải liền mạch dù được thu từ nhiều trình duyệt, trong khi mạng có thể mất bất cứ lúc nào.

Trình duyệt chia âm thanh thành các frame có đánh số thứ tự và gửi lên qua WebSocket. Server gom đủ 5 giây thì lưu lại rồi mới báo đã nhận. Trình duyệt giữ những frame chưa được xác nhận trong tối đa 10 phút và gửi bù khi có mạng trở lại. Nếu nhận trùng, server bỏ qua, còn nếu thiếu thì yêu cầu gửi lại. Số thứ tự được tính chung cho cả cuộc họp chứ không theo từng trình duyệt, nên người ghi sau tiếp tục đúng từ chỗ người trước dừng lại.

Để không có hai người cùng ghi, lượt cũ được đóng và lượt mới được mở trong cùng một transaction. Database có thêm unique index chỉ cho phép một lượt đang mở, vì vậy dù hai người bấm cùng lúc thì cũng chỉ một người được ghi. Người ghi mất kết nối quá 90 giây thì lượt tự đóng để người khác ghi tiếp.

Bản nháp được tách khỏi việc lưu âm thanh. Nếu máy chủ quá tải và không kịp nhận dạng, người dùng chỉ tạm thời không thấy chữ, còn âm thanh vẫn được lưu đủ để phiên âm sau. Điểm hạn chế là khi trình duyệt bị tắt đột ngột, vài giây cuối chưa kịp gửi có thể bị mất.

## Transcript có phiên bản và hoàn tác {#sec:c5-4}

Một transcript có thể được sửa bởi nhiều người, bởi khách có liên kết được phép sửa và bởi trợ lý sau khi đề xuất được duyệt. Nếu chỉ lưu đè, người lưu sau sẽ xóa mất phần sửa của người lưu trước mà không ai hay. Biên bản cũng cần cho biết ai đã sửa gì và khi cần thì lấy lại được nội dung cũ.

Đồ án gom mọi thao tác sửa về một class duy nhất là `TranscriptEditor`, áp dụng mẫu Command [@gof] và khóa lạc quan [@kung]. Mỗi yêu cầu sửa gửi kèm phiên bản transcript mà người dùng đang nhìn thấy. Nếu trong lúc đó có người khác đã lưu, phiên bản không còn khớp và hệ thống từ chối, tải lại bản mới để người dùng sửa tiếp, như Hình [[fig:seq-xung-dot]]. Nếu khớp, nội dung mới, lịch sử và số phiên bản được lưu trong cùng một transaction.

![Biểu đồ tuần tự phát hiện xung đột khi hai người cùng sửa transcript](Hinhve/so-do/seq-xung-dot.png){#fig:seq-xung-dot width=0.65}

Mỗi lần sửa đều lưu nội dung trước và sau của từng đoạn. Hoàn tác là lấy nội dung trước đó và ghi thành một lần sửa mới, nên lịch sử không bị xóa. Nếu đoạn ấy đã được người khác sửa tiếp, hệ thống không cho hoàn tác để tránh làm mất phần sửa sau. Che nội dung nhạy cảm cũng đi theo đường này. Bản gốc được giữ lại cho người có quyền quản lý, còn tóm tắt, tìm kiếm và tệp xuất ra chỉ thấy phần đã che.

Sau khi transcript thay đổi, tóm tắt và index trở nên cũ. Hệ thống chờ vài giây rồi mới lập lại index, nhờ vậy sửa liền nhiều đoạn chỉ tốn một lần chạy. Bản tóm tắt không tự tạo lại vì mỗi lần tạo đều tốn phí gọi mô hình, người dùng thấy thông báo và chủ động bấm khi cần. Hạn chế của giải pháp là hệ thống chưa tự gộp được hai thay đổi ở hai đoạn khác nhau, người lưu sau phải sửa lại trên bản mới.

## Xử lý nền không mất việc {#sec:c5-5}

Xử lý một bản ghi phải gọi nhiều dịch vụ ngoài và mất từ vài giây tới vài phút. Có hai cách làm đơn giản nhưng đều có lỗi. Nếu gửi job vào hàng đợi trước khi lưu dữ liệu, worker có thể chạy khi dữ liệu chưa có. Nếu lưu trước rồi mới gửi mà đúng lúc Redis hỏng, cuộc họp sẽ nằm mãi ở trạng thái chờ.

Đồ án dùng mẫu transactional outbox [@richardson]. Khi người dùng tải tệp lên, cuộc họp, tệp âm thanh, job và thông điệp cần gửi được lưu trong cùng một transaction. Một tiến trình đọc bảng thông điệp hai giây một lần, gửi sang Redis rồi đánh dấu đã gửi. Redis có ngừng thì thông điệp vẫn nằm trong bảng và được gửi khi Redis chạy lại.

Do một job có thể chạy hơn một lần, mỗi bước được viết để chạy lại vẫn cho cùng kết quả [@kleppmann]. Phiên âm lại thì thay toàn bộ transcript cũ chứ không chèn thêm. Mỗi tệp âm thanh chỉ bị trừ hạn mức một lần. Khi thử lại nhiều lần vẫn lỗi, cuộc họp chuyển sang trạng thái lỗi kèm lý do để người dùng biết và thử lại.

Việc gửi thư và tạo lịch cho người phụ trách cũng dùng chung cơ chế này. Hệ thống ghi nhớ nội dung đã gửi, nếu đầu việc không đổi thì không gửi lại, nếu có đổi thì cập nhật lịch cũ thay vì tạo lịch mới. Vẫn còn một trường hợp hiếm thư bị gửi hai lần, đó là khi worker dừng đúng lúc máy chủ thư đã nhận nhưng hệ thống chưa kịp ghi lại.

## Kiểm tra quyền ở một nơi duy nhất {#sec:c5-6}

Một người có thể xem cuộc họp vì họ tạo ra nó, vì được mời, vì cùng dự án hoặc vì có liên kết chia sẻ. Dữ liệu lại được đọc từ rất nhiều nơi như API, WebSocket, tác vụ nền và tool của agent. Ở phiên bản đầu, phần kiểm tra quyền được viết rải rác trong từng API. Khi rà soát lại, nhiều API con của cuộc họp bị bỏ sót, ai biết mã cuộc họp là đọc được. Đây đúng là nhóm lỗi đứng đầu OWASP Top 10 năm 2021 [@owasp-top10].

Toàn bộ phần này được viết lại thành class `MeetingAccessPolicy` với ba mức quyền là xem, sửa và quản lý. Bảng [[tab:quyen]] tóm tắt quy tắc. Nếu một người có quyền từ nhiều nguồn thì lấy mức cao nhất.

| Nguồn quyền | Cấp quyền | Ghi chú |
|---|---|---|
| Người tạo cuộc họp, chủ trì | Quản lý | Đổi vai trò, chia sẻ, xóa |
| Chủ sở hữu, biên tập viên dự án | Sửa | Mọi cuộc họp trong dự án |
| Người tham dự với vai trò thành viên | Sửa | Được ghi âm, sửa transcript |
| Người xem dự án, người tham dự chỉ xem | Xem | Không được ghi âm |
| Liên kết chia sẻ | Xem hoặc sửa | Agent không dùng được |

: Quy tắc tính quyền trên một cuộc họp {#tab:quyen}

Mỗi API chỉ cần khai báo mức quyền tối thiểu. Phần sửa transcript và phần duyệt đề xuất cũng gọi lại class này, nên agent và tác vụ nền chịu cùng quy tắc với giao diện. Với danh sách và tìm kiếm, điều kiện quyền được đưa thẳng vào câu SQL để người dùng không thấy cả tiêu đề lẫn số lượng những cuộc họp họ không được xem.

Để tránh bỏ sót lần nữa, đồ án có một bài test tự ghép từng API với từng vai trò và kiểm tra vai trò thấp hơn luôn bị từ chối. Danh sách API trong bài test vẫn phải bổ sung bằng tay khi có API mới, đây là điểm cần chú ý khi phát triển tiếp.
