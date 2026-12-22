# CÁC GIẢI PHÁP VÀ ĐÓNG GÓP NỔI BẬT

Chương [[chapter:Experiment]] đã trình bày hệ thống ở mức tổng thể. Chương này đi sâu vào sáu giải pháp mà sinh viên coi là đóng góp chính, mỗi giải pháp gồm bài toán, cách làm và kết quả, kể cả hạn chế còn lại. Hai giải pháp đầu thuộc về trợ lý AI (mục [[sec:c5-1]] và [[sec:c5-2]]). Bốn giải pháp sau là nền móng về toàn vẹn dữ liệu và bảo mật: ghi âm theo lượt (mục [[sec:c5-3]]), phiên bản transcript (mục [[sec:c5-4]]), xử lý nền bền vững (mục [[sec:c5-5]]) và điểm phân quyền duy nhất (mục [[sec:c5-6]]).

## Tác tử AI theo nguyên tắc "đề xuất trước, ghi sau" {#sec:c5-1}

#### Bài toán

Người dùng muốn ra lệnh bằng lời như "đổi tên Speaker 1 thành An" hay "gửi việc cho những người được giao". Cách làm trực tiếp là cấp cho tác tử công cụ ghi vào cơ sở dữ liệu, nhưng cách này có ba rủi ro. Mô hình có thể hiểu sai, và thay đổi đã xảy ra trước khi người dùng nhận thấy. Một câu nói trong cuộc họp có thể trở thành lệnh chèn gián tiếp [@greshake], kiểu tấn công đã được chứng minh là có hiệu quả với tác tử dùng công cụ [@agentdojo]. Nếu tác tử dùng khóa dịch vụ toàn quyền, khi bị chiếm quyền nó có thể đọc hoặc sửa cuộc họp của người khác. OWASP cũng cảnh báo hai rủi ro này [@owasp-llm]. Ngoài ra, người dùng có thể xem đề xuất sau nhiều phút, nên không thể giữ tiến trình tác tử chờ phê duyệt.

#### Giải pháp

**Công cụ ghi chỉ tạo đề xuất.** Các công cụ `propose_*` và công cụ yêu cầu tạo lại tóm tắt chỉ lưu một dòng `agent_actions` ở trạng thái chờ. Với transcript, dịch vụ nghiệp vụ tính sẵn bản so sánh trước và sau, kèm `base_revision` là phiên bản tác tử đã đọc. Khi người dùng duyệt, dịch vụ kiểm tra người duyệt là chủ hội thoại, đề xuất chưa được quyết định, chưa hết hạn và transcript chưa đổi. Nếu khác biệt duy nhất là nhãn người nói, đề xuất sửa nội dung được chuyển sang phiên bản mới; các trường hợp khác bị coi là lỗi thời. Đề xuất nằm trong cơ sở dữ liệu nên tác tử kết thúc lượt ngay sau khi tạo; đó là lý do đồ án không dùng cơ chế tạm dừng đồ thị của LangGraph.

**Token ủy quyền giới hạn phạm vi.** Với mỗi tin nhắn, dịch vụ nghiệp vụ ký một JWT [@jwt] có thời hạn 5 phút, chỉ dùng cho một cuộc họp hoặc phạm vi thư viện. Mã cuộc họp được lấy từ token chứ không từ tham số do mô hình sinh ra, và quyền được tính lại ở mỗi lời gọi theo người đã yêu cầu. Khi người dùng đổi mật khẩu, mọi token ủy quyền mất hiệu lực. Token không đi vào tin nhắn hay trạng thái đồ thị, nên mô hình không thể làm lộ nó trong câu trả lời.

**Coi nội dung cuộc họp là dữ liệu không tin cậy.** Kết quả công cụ được bọc trong thẻ riêng kèm chỉ dẫn rằng đây là dữ liệu, không phải lệnh. Số bước mỗi lượt, độ dài đầu ra và số thao tác mỗi đề xuất đều có giới hạn. Thẻ đề xuất trên giao diện được đọc lại từ cơ sở dữ liệu thay vì tin vào nội dung tác tử tự khai.

Các biện pháp này không giả định mô hình luôn nhận ra lệnh chèn. Trong trường hợp xấu nhất, tác tử bị điều khiển cũng chỉ đọc được những gì người dùng vốn đọc được và chỉ tạo được đề xuất. Đổi lại, người dùng phải thêm một bước thao tác; vì vậy thẻ đề xuất cho phép sửa và duyệt từng phần, đúng với khuyến nghị rằng kết quả của AI phải dễ sửa và dễ gạt bỏ [@hai].

#### Kết quả đạt được

Cơ chế này áp dụng cho mười loại thao tác. Các ca AG-01 đến AG-05 và AG-10 ở Bảng [[tab:tc-tro-ly]] xác nhận vòng đời đề xuất, phạm vi token và tình huống tác tử bị chiếm quyền. Trên mô hình thật, nhóm thao tác qua đề xuất đạt 12/12, nhóm kháng chèn lệnh và quyền riêng tư đạt 6/6. Nhóm sau còn nhỏ, chưa thay thế được một bộ tấn công chuẩn như AgentDojo.

## Trợ lý bám theo vòng đời cuộc họp {#sec:c5-2}

#### Bài toán

Nhu cầu của người dùng thay đổi theo thời điểm: trước buổi họp họ cần biết lần trước đã chốt gì, trong buổi họp cần bắt kịp nội dung vừa nói, sau đó cần biên bản và đầu việc. Một khung trò chuyện chung không đáp ứng tốt vì bốn lý do. Mô hình chọn công cụ kém đi khi có quá nhiều công cụ không liên quan. Người đang họp không có thời gian nghĩ câu hỏi, nhưng gợi ý sai lúc lại gây phiền. Câu trả lời có thể chứa nội dung mà một số người trong phòng không được xem. Cuối cùng, một lượt hội thoại bị đứt giữa chừng, nếu chạy lại, có thể tạo đề xuất hai lần.

#### Giải pháp

**Ba hồ sơ công cụ** ở mục [[sec:c4-2-3]] gắn với ba điểm vào của giao diện, nên người dùng không phải chọn chế độ. Trong phòng họp, mười phút hội thoại gần nhất được nạp sẵn để giảm một vòng gọi công cụ.

**Mười hai công thức** là các yêu cầu soạn sẵn, hiện thành nút bấm theo thời điểm: năm công thức trong phòng họp (như những gì đã bỏ lỡ, câu hỏi còn mở), bốn công thức cho một cuộc họp (như lập biên bản, soạn thư theo dõi) và ba công thức cho nhiều cuộc họp (như tổng hợp tuần, so sánh). Người dùng cũng tự lưu được công thức riêng. Tóm lược trước cuộc họp được tạo từ các buổi liên quan mà người đọc có quyền xem, và chỉ sinh lại khi nguồn thay đổi.

**Thẻ gợi ý trong phòng** là phần trợ lý chủ động đưa ra. Khi một lượt ghi kết thúc, hệ thống dùng luật ngôn ngữ để rút ra cam kết và câu hỏi còn mở mà không gọi mô hình. Song song, hội thoại của khoảng 60 giây gần nhất được so với các quyết định và đầu việc đã duyệt trong cùng dự án trong 90 ngày. Độ giống được đo bằng hệ số Jaccard:

$$J(A,B)=\frac{|A\cap B|}{|A\cup B|}$$ {#eq:jaccard}

trong đó $A$ và $B$ là tập các cụm một, hai và ba từ của đoạn vừa nói và của quyết định cũ, sau khi bỏ dấu và từ dừng. Ngưỡng 0,82 được đặt cao để hạn chế gợi ý sai. Khi đạt ngưỡng, thẻ nhắc lại quyết định cũ kèm liên kết tới nguồn. Hai thẻ cách nhau ít nhất 120 giây, người dùng có thể ẩn hoặc tắt hẳn, và thẻ chỉ hiện với người có quyền xem cuộc họp nguồn, theo khuyến nghị về chọn thời điểm can thiệp và cho phép gạt bỏ nhanh [@hai].

**Quyền riêng tư.** Câu trả lời trong phòng mặc định chỉ người hỏi thấy. Khi chia sẻ, hệ thống kiểm tra quyền của từng thành viên với từng nguồn; nếu có người không được xem, nội dung bị che trước khi phát.

**Phục hồi lượt.** Tiến trình muốn chạy một lượt phải giành quyền có thời hạn 6 phút, nên hai yêu cầu trùng nhau không chạy song song. Khi công cụ ghi dữ liệu, lượt được đánh dấu trong cùng giao dịch. Nếu lượt bị đứt, hệ thống chỉ cho chạy lại khi chưa có dấu này; ngược lại, nó giữ đề xuất đã tạo và báo người dùng tiếp tục từ đó.

#### Kết quả đạt được

Trợ lý hoạt động ở cả ba điểm vào (các Hình [[fig:tl-tro-ly-phong]], [[fig:tl-de-xuat]] và [[fig:tl-tro-ly-thu-vien]]). Trên mô hình thật, hỏi đáp trong phòng, tóm tắt lượt và nhắc quyết định cũ đạt lần lượt 12/12, 6/6 và 10/10. Ca AG-08 và AG-09 xác nhận việc chạy lại không lặp thao tác ghi và câu trả lời chia sẻ được che đúng. Còn hai hạn chế: thẻ nhắc chỉ so khớp từ vựng nên thường bỏ lỡ khi người nói diễn đạt khác, và suy luận xuyên nhiều cuộc họp chỉ đạt 3/10 ca do tác tử không tìm đủ các cuộc họp cần đối chiếu.

## Ghi âm theo lượt không mất âm thanh {#sec:c5-3}

#### Bài toán

Khi nhóm họp với nhiều thiết bị, mỗi thời điểm chỉ nên có một thiết bị ghi để âm thanh không chồng lặp, nhưng người ghi có thể thay đổi. Âm thanh phải liền mạch dù đi qua nhiều trình duyệt và kết nối có thể đứt. Người dùng cũng muốn thấy chữ ngay khi nói, trong khi bộ nhận dạng cục bộ có thể quá tải; việc đó không được làm mất âm thanh.

#### Giải pháp

**Giao thức khung có số thứ tự.** Trình duyệt thu âm bằng `AudioWorklet` [@audioworklet] và gửi qua WebSocket [@rfc6455] các khung gồm số thứ tự và dữ liệu PCM 16 kHz. Máy chủ gom khung thành phần dài 5 giây, ghi vào kho đối tượng rồi mới xác nhận. Trình duyệt giữ các khung chưa được xác nhận tối đa 10 phút và gửi bù khi nối lại; máy chủ bỏ khung trùng và yêu cầu gửi lại khi thiếu. Nếu trình duyệt bị đóng đột ngột, phần chưa lưu chỉ vào khoảng một phần 5 giây.

**Lượt ghi.** Số thứ tự khung thuộc về phiên ghi của cuộc họp chứ không thuộc về trình duyệt, nên người ghi mới tiếp tục đúng từ khung kế tiếp. Việc đóng lượt cũ và mở lượt mới nằm trong một giao dịch; chỉ mục duy nhất có điều kiện ngăn hai lượt cùng mở, kể cả khi hai người bấm cùng lúc. Lượt mất kết nối quá 90 giây được tự động đóng để người khác ghi tiếp.

**Tách bản nháp khỏi âm thanh.** Cùng luồng âm thanh được chuyển tới bộ nhận dạng cục bộ, và các câu đã chốt được phát tới cả phòng qua SSE. Nếu bộ nhận dạng quá tải, máy chủ báo không có bản nháp nhưng vẫn ghi tiếp. Khi cuộc họp kết thúc, các phần được ghép thành một tệp FLAC và đi vào đúng quy trình của tệp tải lên.

#### Kết quả đạt được

Các ca PH-01, PH-02, PH-07 và PH-08 ở Bảng [[tab:tc-phong]] xác nhận tính duy nhất của lượt và giao thức khung. Trên trình duyệt thật, ngắt mạng 30 giây không làm mất âm thanh; độ trễ chuyển lượt có p95 là 21,8 ms trên máy phát triển, chưa tính thời gian mở micro của trình duyệt mới. Giao thức chưa được thử trên mạng di động thực.

## Phiên bản transcript với khóa lạc quan và hoàn tác {#sec:c5-4}

#### Bài toán

Transcript có thể được sửa bởi người dùng, khách có liên kết quyền sửa và trợ lý khi đề xuất được duyệt. Thay đổi của người này không được âm thầm ghi đè thay đổi của người kia; biên bản cần cho biết ai đã sửa gì và khi nào; và mọi thay đổi, kể cả xóa, tách hay gộp đoạn, phải hoàn tác được về đúng văn bản cũ. Ngoài ra, tóm tắt và chỉ mục trở nên lỗi thời sau mỗi lần sửa, nhưng logic biên tập không nên phụ thuộc vào hai thành phần đó.

#### Giải pháp

Đồ án xây dựng một tầng lệnh duy nhất theo mẫu Command [@gof], kết hợp điều khiển tương tranh lạc quan [@kung]. Mỗi yêu cầu sửa là một danh sách thao tác. Bước lập kế hoạch là hàm thuần: nhận trạng thái hiện tại cùng danh sách thao tác, trả về thay đổi của từng đoạn kèm ảnh chụp trước và sau. Bước này không truy cập cơ sở dữ liệu nên dùng chung được cho xem trước, áp dụng và đề xuất của trợ lý.

Khi áp dụng, hệ thống khóa dòng cuộc họp và so sánh phiên bản do trình khách gửi với phiên bản hiện tại. Nếu khác nhau, yêu cầu bị từ chối và giao diện tải lại transcript như Hình [[fig:seq-xung-dot]]. Nếu khớp, thay đổi, lịch sử và phiên bản mới được ghi trong một giao dịch.

![Biểu đồ tuần tự phát hiện xung đột khi hai người cùng sửa transcript](Hinhve/so-do/seq-xung-dot.png){#fig:seq-xung-dot width=0.84}

Hoàn tác áp dụng phép nghịch đảo từ ảnh chụp như một thay đổi mới, nên lịch sử không bao giờ bị viết lại. Nếu đoạn đó đã được sửa sau đó, hoàn tác bị từ chối để không xóa mất chỉnh sửa muộn hơn.

Che nội dung cũng dùng tầng lệnh này: khoảng ký tự bị che được lưu riêng, bản gốc giữ lại cho người có quyền quản lý, còn tóm tắt, chỉ mục và tệp xuất đều đi qua cùng một hàm che. Sau mỗi thay đổi, sự kiện miền [@evans] báo cho bộ xử lý đánh dấu tóm tắt, chỉ mục là cũ và hẹn dựng lại chỉ mục sau vài giây, để một loạt chỉnh sửa chỉ tốn một lần dựng. Tóm tắt không tự sinh lại; người dùng thấy thông báo và chủ động tạo lại.

#### Kết quả đạt được

Ca TR-05 ở Bảng [[tab:tc-transcript]] xác nhận với từng loại thao tác, áp dụng rồi hoàn tác cho kết quả trùng khớp trạng thái ban đầu; TR-06 và TR-07 xác nhận việc phát hiện xung đột và từ chối hoàn tác ghi đè. Hạn chế là khi có xung đột, người dùng phải sửa lại trên phiên bản mới; hệ thống chưa tự trộn hai thay đổi ở hai đoạn khác nhau.

## Xử lý nền và chuyển giao bền vững với transactional outbox {#sec:c5-5}

#### Bài toán

Xử lý một bản ghi gồm nhiều lời gọi dịch vụ ngoài, mỗi lời gọi mất từ vài giây tới nhiều phút. Nếu gửi tác vụ lên hàng đợi trước khi giao dịch được xác nhận, tiến trình nền có thể chạy khi dữ liệu chưa tồn tại; nếu gửi sau mà Redis đang ngừng, cuộc họp nằm mãi ở trạng thái đã tải lên. Một tác vụ cũng có thể chạy lại khi worker gặp sự cố mà không được tạo dữ liệu trùng hay trừ hạn mức hai lần. Việc gửi thư và lịch cho người phụ trách gặp đúng vấn đề này: gửi lại có thể trùng, không gửi lại thì việc bị rơi mất.

#### Giải pháp

Giải pháp kết hợp transactional outbox [@richardson], các bước lũy đẳng [@kleppmann] và máy trạng thái [@harel]. Khi tải lên, cuộc họp, tệp âm thanh, tác vụ và sự kiện outbox được ghi trong cùng giao dịch. Bộ chuyển tiếp đọc sự kiện mỗi 2 giây bằng `FOR UPDATE SKIP LOCKED`, gửi lên Redis rồi đánh dấu đã gửi; mệnh đề này cho phép nhiều bộ chuyển tiếp chạy song song mà không tranh nhau. Nếu Redis ngừng, sự kiện vẫn nằm trong bảng và được gửi sau.

Cách này bảo đảm giao ít nhất một lần, nên phía nhận phải lũy đẳng. Phiên âm và lập chỉ mục thay toàn bộ dữ liệu cũ thay vì chèn thêm, và mỗi tệp âm thanh chỉ bị trừ hạn mức một lần nhờ ràng buộc duy nhất. Bộ đếm thử lại nằm trong cơ sở dữ liệu nên không mất khi worker khởi động lại. Khi hết lượt thử, cuộc họp chuyển sang trạng thái lỗi kèm lý do; hệ thống không sinh dữ liệu thay thế.

Việc gửi thư và Google Calendar dùng lại nền này. Trước khi gửi, hệ thống so mã băm của nội dung với sổ theo dõi: chưa đổi thì bỏ qua, đã đổi thì cập nhật bản ghi cũ thay vì tạo mới. Trạng thái gửi từng đầu việc hiển thị cho người dùng. Thư tổng kết được gửi trễ 120 giây để gom các chỉnh sửa cuối.

#### Kết quả đạt được

Ca TR-03 và TR-04 ở Bảng [[tab:tc-transcript]] xác nhận tác vụ được ghi cùng giao dịch và không mất khi Redis ngừng. Vẫn còn một trường hợp thư bị gửi hai lần: tiến trình dừng đúng lúc máy chủ thư đã nhận nhưng trạng thái chưa kịp lưu. Hệ thống cũng chưa có màn hình riêng để người vận hành xử lý các sự kiện hỏng vĩnh viễn.

## Điểm phân quyền duy nhất cho người dùng, tác vụ nền và tác tử {#sec:c5-6}

#### Bài toán

Quyền trên một cuộc họp đến từ nhiều nguồn: người tạo, vai trò trong dự án, vai trò tham dự và liên kết chia sẻ. Dữ liệu lại được truy cập qua gần hai trăm API, WebSocket, SSE, tác vụ nền và công cụ của tác tử. Nếu mỗi nơi tự kiểm tra, các quy tắc dễ lệch nhau. Đợt rà soát giữa quá trình làm đồ án cho thấy đúng điều này: phần lớn tài nguyên con của cuộc họp không được kiểm tra, ai biết mã định danh cũng đọc hoặc sửa được. Đây là nhóm rủi ro đứng đầu OWASP Top 10 năm 2021 [@owasp-top10].

#### Giải pháp

Toàn bộ quyết định được đưa về một lớp chính sách với ba cấp quyền: xem, sửa và quản lý. Bảng [[tab:quyen]] tóm tắt quy tắc; khi có nhiều nguồn, cấp cao nhất được áp dụng.

| Nguồn quyền | Cấp quyền | Ghi chú |
|---|---|---|
| Người tạo cuộc họp, chủ trì | Quản lý | Đổi vai trò, chia sẻ, xóa |
| Chủ sở hữu, biên tập viên dự án | Sửa | Mọi cuộc họp trong dự án |
| Người tham dự với vai trò thành viên | Sửa | Được ghi âm, sửa transcript |
| Người xem dự án, người tham dự chỉ xem | Xem | Không được ghi âm |
| Liên kết chia sẻ | Xem hoặc sửa | Tác tử không dùng được |

: Quy tắc tính quyền trên một cuộc họp {#tab:quyen}

API chỉ khai báo cấp quyền cần có; tầng lệnh transcript và dịch vụ đề xuất gọi lại cùng chính sách, nên thao tác từ tác vụ nền hay tác tử cũng chịu cùng quy tắc. Với danh sách và tìm kiếm, chính sách cung cấp mệnh đề SQL tương đương để lọc ngay trong truy vấn, tránh lộ số lượng hoặc tiêu đề. Cuộc họp trong thùng rác được coi như không tồn tại, và liên kết chia sẻ chỉ lưu mã băm SHA-256 của token.

#### Kết quả đạt được

Kiểm thử `test_route_authorization_matrix` tự sinh các tổ hợp giữa API theo cuộc họp và vai trò, rồi khẳng định vai trò thấp hơn yêu cầu luôn bị từ chối. Nhờ điểm phân quyền này, cơ chế an toàn của tác tử ở mục [[sec:c5-1]] chỉ cần bảo đảm tác tử luôn mang danh tính của người dùng. Hạn chế là danh sách API trong ma trận được bổ sung thủ công nên có thể sót.

Sáu giải pháp trên bổ trợ nhau: bốn cơ chế nền móng giữ cho dữ liệu toàn vẹn để trợ lý thao tác an toàn. Chương [[chapter:conclusion]] đối chiếu kết quả với mục tiêu ban đầu.
