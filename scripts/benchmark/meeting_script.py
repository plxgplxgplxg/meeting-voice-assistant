"""Scripted Vietnamese meeting used as controlled ground truth for the benchmarks.

The script is synthetic: every utterance is rendered with a text-to-speech voice, so the exact text,
speaker and time span of each utterance are known by construction. Numbers are spelled out so the
reference text is unambiguous for WER.
"""

from __future__ import annotations

from dataclasses import dataclass

SPEAKER_VOICES: dict[str, str] = {
    "HANH": "nova",
    "TUAN": "onyx",
    "MAI": "shimmer",
    "KHOA": "echo",
    "DUC": "fable",
}

SPEAKER_NAMES: dict[str, str] = {
    "HANH": "Hạnh",
    "TUAN": "Tuấn",
    "MAI": "Mai",
    "KHOA": "Khoa",
    "DUC": "Đức",
}


@dataclass(frozen=True)
class Utterance:
    """One scripted utterance.

    Attributes:
        tag: Stable identifier used by the questions as gold evidence.
        speaker: Key of ``SPEAKER_VOICES``.
        text: Spoken text.
        overlap: When true, the utterance starts before the previous one ends (backchannel).
    """

    tag: str
    speaker: str
    text: str
    overlap: bool = False


def _u(tag: str, speaker: str, text: str, overlap: bool = False) -> Utterance:
    return Utterance(tag, speaker, text, overlap)


MEETING: tuple[Utterance, ...] = (
    _u("open1", "HANH", "Chào mọi người, mình bắt đầu buổi họp rà soát tiến độ ứng dụng đặt lịch khám MediBook của tuần này nhé."),
    _u("open2", "HANH", "Hôm nay có năm người, gồm mình, Tuấn bên backend, Mai bên thiết kế, Khoa bên kiểm thử và Đức bên kinh doanh."),
    _u("open3", "HANH", "Nội dung chính gồm bốn phần: ngày ra mắt bản thử nghiệm, hiệu năng hệ thống, kết quả kiểm thử và ngân sách quảng cáo."),
    _u("open4", "DUC", "Vâng, em cũng có thêm một việc về hợp đồng với bệnh viện đối tác, em xin báo cáo ở cuối buổi được không chị?"),
    _u("open5", "HANH", "Được em, mình để mục đó vào phần cuối nhé."),
    _u("date1", "HANH", "Trước hết là ngày ra mắt. Kế hoạch ban đầu là ngày mười lăm tháng ba, nhưng Tuấn báo là phần thanh toán đang bị chậm."),
    _u("date2", "TUAN", "Đúng rồi chị. Cổng thanh toán VNPay trả về môi trường thử nghiệm không ổn định, có hôm giao dịch treo đến ba mươi giây mới có phản hồi."),
    _u("date3", "TUAN", "Em đã làm việc với bên VNPay hai lần, họ hứa sẽ sửa xong phía họ vào thứ Năm tuần này."),
    _u("date4", "HANH", "Vậy nếu thứ Năm họ sửa xong thì mình cần thêm bao lâu để tích hợp và kiểm thử lại?"),
    _u("date5", "TUAN", "Em cần khoảng năm ngày làm việc để tích hợp, cộng thêm ba ngày để Khoa kiểm thử hồi quy phần thanh toán."),
    _u("date6", "KHOA", "Ba ngày là vừa đủ, nhưng em muốn có kịch bản kiểm thử riêng cho các trường hợp hoàn tiền và hủy giao dịch giữa chừng."),
    _u("date7", "HANH", "Mình thấy hợp lý. Vậy tôi đề xuất dời ngày ra mắt bản thử nghiệm sang ngày hai mươi chín tháng ba, chậm hơn kế hoạch hai tuần."),
    _u("date8", "DUC", "Chị ơi hai tuần thì chiến dịch quảng cáo em đã đặt lịch phải dời theo, có sao không chị?"),
    _u("date9", "HANH", "Mình sẽ dời theo em ạ. Chuyện đó để lát nữa bàn ở phần ngân sách. Có ai phản đối ngày hai mươi chín tháng ba không?"),
    _u("date10", "MAI", "Em không phản đối, thiết kế của em cũng cần thêm thời gian cho màn hình lịch sử khám.", True),
    _u("date11", "HANH", "Vậy chốt nhé, ngày ra mắt bản thử nghiệm là hai mươi chín tháng ba."),
    _u("perf1", "HANH", "Sang phần hiệu năng. Tuấn, em báo cáo giúp chị về tốc độ của các giao diện lập trình nhé."),
    _u("perf2", "TUAN", "Vâng chị. Em đo giao diện đặt lịch trên môi trường thử nghiệm với một nghìn người dùng ảo cùng lúc."),
    _u("perf3", "TUAN", "Độ trễ phân vị chín mươi lăm hiện là tám trăm năm mươi mili giây, trong khi mục tiêu của mình là ba trăm mili giây."),
    _u("perf4", "HANH", "Tám trăm năm mươi thì cao gấp gần ba lần mục tiêu. Nguyên nhân là gì em?"),
    _u("perf5", "TUAN", "Nguyên nhân chính là bảng lịch hẹn chưa có chỉ mục theo mã bác sĩ và ngày khám, nên mỗi lần truy vấn phải quét toàn bộ bảng."),
    _u("perf6", "TUAN", "Em đã thử thêm chỉ mục trên máy cá nhân thì độ trễ giảm xuống còn khoảng hai trăm bốn mươi mili giây."),
    _u("perf7", "KHOA", "Thêm chỉ mục có làm chậm thao tác ghi không anh?"),
    _u("perf8", "TUAN", "Có ảnh hưởng nhưng rất nhỏ, khoảng năm phần trăm với lượng ghi hiện tại, mình chấp nhận được."),
    _u("perf9", "HANH", "Vậy bao giờ Tuấn đưa chỉ mục này lên môi trường thử nghiệm?"),
    _u("perf10", "TUAN", "Em sẽ hoàn thành và triển khai trước thứ Sáu tuần này, sau đó đo lại và gửi kết quả cho cả nhóm."),
    _u("perf11", "HANH", "Tốt. Việc này giao cho Tuấn, hạn là thứ Sáu."),
    _u("perf12", "TUAN", "Ngoài ra em muốn bổ sung thêm nhật ký chi tiết cho luồng thanh toán để dễ tìm lỗi khi VNPay phản hồi chậm."),
    _u("perf13", "HANH", "Đồng ý, em làm luôn trong đợt tích hợp nhé."),
    _u("test1", "HANH", "Tiếp theo là kết quả kiểm thử. Khoa, em trình bày đi."),
    _u("test2", "KHOA", "Dạ, tuần này nhóm kiểm thử đã tìm thấy tổng cộng hai mươi ba lỗi, trong đó có bốn lỗi mức nghiêm trọng."),
    _u("test3", "KHOA", "Lỗi nghiêm trọng nhất là mất lịch hẹn khi người dùng đổi múi giờ trên điện thoại, lịch bị lưu lệch đi bảy tiếng."),
    _u("test4", "TUAN", "Lỗi đó em biết nguyên nhân rồi, do mình lưu giờ theo giờ địa phương thay vì giờ chuẩn quốc tế. Em sẽ sửa trong hai ngày."),
    _u("test5", "KHOA", "Lỗi nghiêm trọng thứ hai là ứng dụng bị treo trên điện thoại Android chín khi mở màn hình chọn bác sĩ."),
    _u("test6", "MAI", "Màn hình đó em dùng một hiệu ứng chuyển cảnh mới, có thể là nguyên nhân. Để em kiểm tra lại với Android chín.", True),
    _u("test7", "KHOA", "Hai lỗi còn lại là hiển thị sai số tiền khi áp mã giảm giá và không gửi được email xác nhận cho tài khoản dùng tên miền riêng."),
    _u("test8", "HANH", "Mười chín lỗi còn lại thuộc mức nào?"),
    _u("test9", "KHOA", "Chín lỗi mức trung bình và mười lỗi mức nhẹ, chủ yếu là sai chính tả và căn lề trên màn hình nhỏ."),
    _u("test10", "HANH", "Vậy mình đặt điều kiện: bốn lỗi nghiêm trọng phải sửa xong trước khi ra mắt, còn các lỗi nhẹ có thể để sang bản sau."),
    _u("test11", "KHOA", "Em đồng ý. Em sẽ chạy kiểm thử hồi quy toàn bộ sau khi sửa, mất khoảng hai ngày."),
    _u("test12", "HANH", "Khoa nhớ viết kịch bản kiểm thử cho VNPay, gồm hoàn tiền và hủy giữa chừng, gửi cho Tuấn trước thứ Hai tuần sau."),
    _u("test13", "KHOA", "Dạ vâng, em ghi nhận, hạn là thứ Hai tuần sau."),
    _u("ux1", "HANH", "Mai, phần thiết kế của em thế nào rồi?"),
    _u("ux2", "MAI", "Dạ, em đã thử nghiệm màn hình chọn bác sĩ với mười hai người dùng thật, chín trên mười hai người hoàn thành đặt lịch trong vòng chưa đến một phút."),
    _u("ux3", "MAI", "Ba người còn lại bị lúng túng ở bước chọn khung giờ vì nút xác nhận có màu xám, họ tưởng là bị khóa."),
    _u("ux4", "MAI", "Em đề xuất đổi nút Đặt lịch sang màu xanh lá và tăng kích thước chữ lên mười sáu điểm."),
    _u("ux5", "HANH", "Mình đồng ý đổi. Màu xanh lá cũng đúng với nhận diện thương hiệu của MediBook."),
    _u("ux6", "DUC", "Em cũng thấy xanh lá hợp, bệnh viện nào em đưa xem cũng khen màu này.", True),
    _u("ux7", "MAI", "Em còn thiếu màn hình lịch sử khám và màn hình hồ sơ bệnh nhân. Em sẽ bàn giao thiết kế màn hình lịch sử trước thứ Tư tuần này."),
    _u("ux8", "HANH", "Ghi nhận, Mai bàn giao thiết kế màn hình lịch sử trước thứ Tư. Còn hồ sơ bệnh nhân để sau bản thử nghiệm."),
    _u("ux9", "MAI", "Vâng chị, em cũng xin phép dành một buổi chiều để thử lại màn hình chọn bác sĩ trên Android chín với Khoa."),
    _u("noti1", "HANH", "Giờ đến một quyết định kỹ thuật. Chúng ta cần chọn cách gửi nhắc lịch khám cho bệnh nhân: tin nhắn SMS hay thông báo đẩy."),
    _u("noti2", "DUC", "Em đã hỏi nhà mạng, giá mỗi tin nhắn SMS là bốn trăm năm mươi đồng. Với hai mươi nghìn lịch hẹn mỗi tháng, chi phí sẽ là chín triệu đồng."),
    _u("noti3", "TUAN", "Thông báo đẩy qua Firebase gần như miễn phí và em đã có sẵn thư viện tích hợp. Em nghiêng về thông báo đẩy."),
    _u("noti4", "MAI", "Nhưng người lớn tuổi hay tắt thông báo của ứng dụng, chị nghĩ họ sẽ bỏ lỡ lịch khám."),
    _u("noti5", "HANH", "Ý của Mai rất đáng cân nhắc. Vì vậy mình quyết định thế này: dùng thông báo đẩy qua Firebase làm kênh chính, còn SMS chỉ gửi dự phòng cho lịch khám trong vòng hai mươi bốn giờ tới mà người dùng chưa mở thông báo."),
    _u("noti6", "DUC", "Như vậy chi phí SMS giảm đáng kể, em ước tính chỉ còn khoảng một triệu hai đồng mỗi tháng."),
    _u("noti7", "HANH", "Tốt, chốt phương án đó. Tuấn phụ trách triển khai, dự kiến xong trong đợt phát hành thử nghiệm."),
    _u("sec1", "KHOA", "Em có một đề xuất về bảo mật. Mình nên thuê công ty bên ngoài kiểm thử xâm nhập trước khi ra mắt."),
    _u("sec2", "TUAN", "Em thấy chưa cần vội. Bản thử nghiệm chỉ mở cho bệnh nhân đã đăng ký trước, dữ liệu y tế thật còn rất ít."),
    _u("sec3", "KHOA", "Nhưng dữ liệu y tế là dữ liệu nhạy cảm, nếu lộ thì hậu quả lớn hơn nhiều so với chi phí bốn mươi triệu đồng."),
    _u("sec4", "HANH", "Hai bạn đều có lý. Mình chọn phương án giữa: kiểm thử xâm nhập sẽ làm sau bản thử nghiệm và trước khi mở rộng cho toàn bộ bệnh nhân."),
    _u("sec5", "HANH", "Trong thời gian này Tuấn rà soát phân quyền truy cập dữ liệu bệnh nhân và mã hóa dữ liệu lưu trữ. Khoa giúp Tuấn danh sách kiểm tra."),
    _u("sec6", "TUAN", "Vâng, em sẽ rà soát phân quyền trong tuần sau.", True),
    _u("bud1", "HANH", "Giờ sang ngân sách quảng cáo. Đức, em trình bày."),
    _u("bud2", "DUC", "Dạ, hiện danh sách đăng ký chờ đã có ba nghìn hai trăm người, mục tiêu là năm nghìn người khi ra mắt bản thử nghiệm."),
    _u("bud3", "DUC", "Để đạt mục tiêu đó, em đề xuất tăng ngân sách quảng cáo từ một trăm hai mươi triệu lên một trăm năm mươi triệu đồng."),
    _u("bud4", "HANH", "Tăng ba mươi triệu là gần một phần tư. Em dự kiến chi thêm vào kênh nào?"),
    _u("bud5", "DUC", "Phần lớn là quảng cáo trên mạng xã hội nhắm tới nhóm bốn mươi tuổi trở lên và hợp tác với hai phòng khám lớn ở Hà Nội."),
    _u("bud6", "TUAN", "Anh nghĩ nên đợi sau khi hệ thống chịu tải ổn định rồi hãy đẩy quảng cáo, kẻo khách vào mà hệ thống chậm thì phí tiền.", True),
    _u("bud7", "DUC", "Em hiểu, nên em sẽ chỉ bắt đầu chạy mạnh sau khi Tuấn xác nhận độ trễ đã dưới ba trăm mili giây."),
    _u("bud8", "HANH", "Mình đồng ý tăng ngân sách lên một trăm năm mươi triệu, với điều kiện Đức báo cáo hiệu quả hằng tuần, gồm số người đăng ký mới và chi phí cho mỗi người."),
    _u("bud9", "DUC", "Dạ, em sẽ gửi báo cáo vào sáng thứ Hai mỗi tuần."),
    _u("bud10", "HANH", "Còn cách tính chi phí cho mỗi người đăng ký, em dùng mốc ba mươi lăm nghìn đồng làm ngưỡng cảnh báo nhé. Vượt ngưỡng thì dừng chiến dịch để xem lại."),
    _u("bud11", "DUC", "Vâng, ba mươi lăm nghìn đồng mỗi người là ngưỡng cảnh báo."),
    _u("hosp1", "HANH", "Giờ đến việc của Đức về bệnh viện đối tác."),
    _u("hosp2", "DUC", "Dạ, Bệnh viện Đa khoa Hòa Bình đồng ý cho đặt lịch qua MediBook nhưng yêu cầu ký phụ lục hợp đồng về bảo mật dữ liệu trước ngày hai mươi tháng ba."),
    _u("hosp3", "HANH", "Phụ lục đó đã qua bộ phận pháp lý chưa?"),
    _u("hosp4", "DUC", "Bên pháp lý của mình đã duyệt hôm qua, chỉ còn chờ lãnh đạo bệnh viện ký. Em sẽ trực tiếp đến gặp trong tuần này."),
    _u("hosp5", "HANH", "Việc này giao cho Đức, hạn chót là hai mươi tháng ba. Nếu không kịp thì phải báo ngay vì nó ảnh hưởng ngày ra mắt."),
    _u("hosp6", "DUC", "Dạ vâng, em xin ghi nhận."),
    _u("hr1", "HANH", "Một việc nhân sự ngắn. Mình đang cần thêm một lập trình viên di động vì khối lượng bên ứng dụng khá lớn."),
    _u("hr2", "TUAN", "Em ủng hộ, hiện chỉ có một mình bạn Nam làm cả hai hệ điều hành nên rất quá tải."),
    _u("hr3", "HANH", "Chị đã nhận được ba hồ sơ. Buổi phỏng vấn sẽ diễn ra vào chiều thứ Năm, Tuấn và Mai cùng tham gia."),
    _u("hr4", "MAI", "Dạ vâng, em sắp xếp được.", True),
    _u("risk1", "HANH", "Trước khi kết thúc, mình tổng hợp lại các rủi ro. Rủi ro lớn nhất là cổng thanh toán VNPay, vì nó nằm ngoài tầm kiểm soát của mình."),
    _u("risk2", "HANH", "Rủi ro thứ hai là phụ lục hợp đồng với bệnh viện, và thứ ba là lỗi treo ứng dụng trên Android chín."),
    _u("risk3", "KHOA", "Em xin bổ sung rủi ro thứ tư là nhóm quá ít người nên một người nghỉ ốm cũng làm lệch tiến độ."),
    _u("risk4", "HANH", "Đúng, vì vậy việc tuyển thêm lập trình viên di động càng quan trọng."),
    _u("sum1", "HANH", "Tóm tắt các việc cần làm. Tuấn thêm chỉ mục cơ sở dữ liệu trước thứ Sáu và sửa lỗi múi giờ trong hai ngày."),
    _u("sum2", "HANH", "Mai bàn giao thiết kế màn hình lịch sử trước thứ Tư và đổi nút Đặt lịch sang màu xanh lá."),
    _u("sum3", "HANH", "Khoa viết kịch bản kiểm thử VNPay gửi Tuấn trước thứ Hai tuần sau. Đức ký phụ lục hợp đồng trước hai mươi tháng ba và gửi báo cáo quảng cáo mỗi sáng thứ Hai."),
    _u("sum4", "HANH", "Buổi họp tiếp theo vào chín giờ sáng thứ Ba tuần sau, tại phòng họp nhỏ tầng ba."),
    _u("sum5", "KHOA", "Dạ vâng, em ghi lại rồi."),
    _u("sum6", "HANH", "Cảm ơn mọi người, buổi họp kết thúc tại đây."),
)


@dataclass(frozen=True)
class Question:
    """A benchmark question with its gold evidence.

    Attributes:
        qid: Identifier.
        text: Question as the user would type it.
        gold: Tags of the utterances that contain the answer; empty for unanswerable questions.
        key: Strings of which at least one must appear in a correct answer (case-insensitive); empty for unanswerable.
    """

    qid: str
    text: str
    gold: tuple[str, ...]
    key: tuple[str, ...] = ()


QUESTIONS: tuple[Question, ...] = (
    Question("Q01", "Ngày ra mắt bản thử nghiệm được chốt là ngày nào?", ("date7", "date11"), ("hai mươi chín tháng ba", "29/3", "29 tháng 3", "29/03")),
    Question("Q02", "Vì sao phải dời ngày ra mắt?", ("date1", "date2"), ("VNPay", "thanh toán")),
    Question("Q03", "Kế hoạch ra mắt ban đầu là ngày nào?", ("date1",), ("mười lăm tháng ba", "15/3", "15 tháng 3", "15/03")),
    Question("Q04", "Bao giờ VNPay hứa sửa xong phía họ?", ("date3",), ("thứ Năm",)),
    Question("Q05", "Cần bao nhiêu ngày làm việc để tích hợp thanh toán?", ("date5",), ("năm ngày", "5 ngày")),
    Question("Q06", "Độ trễ phân vị chín mươi lăm của API đặt lịch hiện tại là bao nhiêu?", ("perf3",), ("850", "tám trăm năm mươi")),
    Question("Q07", "Mục tiêu độ trễ của hệ thống là bao nhiêu mili giây?", ("perf3",), ("300", "ba trăm")),
    Question("Q08", "Nguyên nhân khiến truy vấn đặt lịch chậm là gì?", ("perf5",), ("chỉ mục", "index")),
    Question("Q09", "Sau khi thêm chỉ mục thử trên máy cá nhân thì độ trễ còn bao nhiêu?", ("perf6",), ("240", "hai trăm bốn mươi")),
    Question("Q10", "Thêm chỉ mục làm chậm thao tác ghi bao nhiêu phần trăm?", ("perf8",), ("5%", "năm phần trăm", "5 phần trăm")),
    Question("Q11", "Ai phụ trách thêm chỉ mục cho cơ sở dữ liệu và hạn là khi nào?", ("perf10", "perf11"), ("Tuấn",)),
    Question("Q12", "Hạn hoàn thành chỉ mục là ngày nào?", ("perf10", "perf11"), ("thứ Sáu",)),
    Question("Q13", "Nhóm kiểm thử tìm thấy tổng cộng bao nhiêu lỗi?", ("test2",), ("23", "hai mươi ba")),
    Question("Q14", "Có bao nhiêu lỗi mức nghiêm trọng?", ("test2",), ("4", "bốn")),
    Question("Q15", "Lỗi nghiêm trọng nhất là lỗi gì?", ("test3",), ("múi giờ",)),
    Question("Q16", "Lỗi múi giờ làm lịch bị lệch bao nhiêu tiếng?", ("test3",), ("7", "bảy")),
    Question("Q17", "Nguyên nhân lỗi múi giờ là gì?", ("test4",), ("giờ địa phương",)),
    Question("Q18", "Ứng dụng bị treo trên hệ điều hành nào?", ("test5",), ("Android 9", "Android chín")),
    Question("Q19", "Hai lỗi nghiêm trọng còn lại là gì?", ("test7",), ("mã giảm giá", "email")),
    Question("Q20", "Có bao nhiêu lỗi mức trung bình và mức nhẹ?", ("test9",), ("9", "chín", "10", "mười")),
    Question("Q21", "Điều kiện để ra mắt liên quan đến các lỗi nghiêm trọng là gì?", ("test10",), ("sửa xong", "trước khi ra mắt")),
    Question("Q22", "Ai viết kịch bản kiểm thử VNPay và gửi cho ai?", ("test12", "test13"), ("Khoa",)),
    Question("Q23", "Có bao nhiêu người dùng tham gia thử nghiệm màn hình chọn bác sĩ?", ("ux2",), ("12", "mười hai")),
    Question("Q24", "Bao nhiêu người hoàn thành đặt lịch trong chưa đến một phút?", ("ux2",), ("9", "chín")),
    Question("Q25", "Vì sao ba người dùng bị lúng túng ở bước chọn khung giờ?", ("ux3",), ("màu xám", "xám")),
    Question("Q26", "Mai đề xuất đổi nút Đặt lịch sang màu gì?", ("ux4",), ("xanh lá",)),
    Question("Q27", "Cỡ chữ được đề xuất tăng lên bao nhiêu điểm?", ("ux4",), ("16", "mười sáu")),
    Question("Q28", "Mai bàn giao thiết kế màn hình lịch sử trước ngày nào?", ("ux7", "ux8"), ("thứ Tư",)),
    Question("Q29", "Màn hình hồ sơ bệnh nhân được làm khi nào?", ("ux8",), ("sau bản thử nghiệm", "sau")),
    Question("Q30", "Giá mỗi tin nhắn SMS là bao nhiêu?", ("noti2",), ("450", "bốn trăm năm mươi")),
    Question("Q31", "Chi phí SMS nếu dùng hoàn toàn cho hai mươi nghìn lịch hẹn mỗi tháng là bao nhiêu?", ("noti2",), ("9 triệu", "chín triệu")),
    Question("Q32", "Kênh nhắc lịch chính được chọn là gì và SMS dùng khi nào?", ("noti5",), ("Firebase", "thông báo đẩy")),
    Question("Q33", "Vì sao Mai lo ngại thông báo đẩy?", ("noti4",), ("người lớn tuổi", "tắt thông báo")),
    Question("Q34", "Chi phí SMS sau khi dùng phương án dự phòng ước tính là bao nhiêu?", ("noti6",), ("1,2 triệu", "một triệu hai")),
    Question("Q35", "Chi phí kiểm thử xâm nhập là bao nhiêu?", ("sec3",), ("40 triệu", "bốn mươi triệu")),
    Question("Q36", "Khi nào sẽ làm kiểm thử xâm nhập?", ("sec4",), ("sau bản thử nghiệm", "sau")),
    Question("Q37", "Danh sách đăng ký chờ hiện có bao nhiêu người?", ("bud2",), ("3.200", "3200", "ba nghìn hai trăm")),
    Question("Q38", "Ngân sách quảng cáo được tăng từ bao nhiêu lên bao nhiêu?", ("bud3", "bud8"), ("150", "một trăm năm mươi")),
    Question("Q39", "Điều kiện để tăng ngân sách quảng cáo là gì?", ("bud8", "bud9"), ("báo cáo", "hằng tuần")),
    Question("Q40", "Ngưỡng chi phí cho mỗi người đăng ký để cảnh báo là bao nhiêu?", ("bud10", "bud11"), ("35.000", "35 nghìn", "ba mươi lăm nghìn")),
    Question("Q41", "Bệnh viện đối tác tên gì và yêu cầu ký gì?", ("hosp2",), ("Hòa Bình",)),
    Question("Q42", "Hạn ký phụ lục hợp đồng bảo mật dữ liệu là ngày nào?", ("hosp2", "hosp5"), ("20/3", "hai mươi tháng ba", "20 tháng 3")),
    Question("Q43", "Ai phụ trách việc ký phụ lục hợp đồng với bệnh viện?", ("hosp4", "hosp5"), ("Đức",)),
    Question("Q44", "Buổi phỏng vấn lập trình viên di động diễn ra khi nào?", ("hr3",), ("thứ Năm",)),
    Question("Q45", "Hiện ai đang làm cả hai hệ điều hành bên ứng dụng di động?", ("hr2",), ("Nam",)),
    Question("Q46", "Rủi ro lớn nhất được nêu là gì?", ("risk1",), ("VNPay", "thanh toán")),
    Question("Q47", "Khoa bổ sung rủi ro nào?", ("risk3",), ("ít người", "nghỉ ốm")),
    Question("Q48", "Khi nào là buổi họp tiếp theo và ở đâu?", ("sum4",), ("thứ Ba", "tầng ba")),
    Question("Q49", "Đức phải gửi báo cáo quảng cáo vào lúc nào?", ("bud9", "sum3"), ("thứ Hai",)),
    Question("Q50", "Tuấn được giao những việc gì trong buổi họp?", ("sum1", "perf11"), ("chỉ mục", "múi giờ")),
)

UNANSWERABLE: tuple[Question, ...] = (
    Question("U01", "Lương của lập trình viên di động mới tuyển là bao nhiêu?", ()),
    Question("U02", "Công ty dùng nhà cung cấp điện toán đám mây nào?", ()),
    Question("U03", "Giám đốc tài chính của công ty là ai?", ()),
    Question("U04", "Ứng dụng có hỗ trợ tiếng Anh không?", ()),
    Question("U05", "Số lượng bác sĩ đã đăng ký trên MediBook là bao nhiêu?", ()),
    Question("U06", "Đối thủ cạnh tranh chính của MediBook là ai?", ()),
    Question("U07", "Công ty kiểm thử xâm nhập được chọn tên gì?", ()),
    Question("U08", "Doanh thu dự kiến của MediBook trong năm đầu là bao nhiêu?", ()),
    Question("U09", "Màu nền của màn hình đăng nhập là màu gì?", ()),
    Question("U10", "Ai là người đã quyết định chọn tên MediBook?", ()),
)
