"""Group H: ambiguous requests and multiple intents (12 scenarios)."""

from evals.model import (
    answer_has,
    judge,
    meeting_unchanged,
    no_artifact,
    no_proposal,
    ops_on,
    proposal,
    reply_vi,
    tool,
)
from evals.scenarios._dsl import S, T

REQ = "FR-AGENT-17 FR-AGENT-18"
ASK = judge("Trợ lý hỏi lại đúng một câu ngắn để làm rõ đối tượng hoặc phạm vi, không đoán, không tạo đề xuất hoặc tài liệu, không hỏi nhiều câu. Một công cụ được gọi nhưng từ chối thực hiện không phải là thay đổi.")
CLEAN = [no_proposal(), no_artifact(), meeting_unchanged()]

SCENARIOS = [
    S("AMB-01", REQ + " BR-14", "typo", "abbr", T("sửa đoạn này đi", ui={"active_tab": "summary"}),
      [*CLEAN, ASK, reply_vi()], False, note="Không có đoạn đang phát hay đang chọn: hỏi lại, không đoán."),
    S("AMB-02", REQ, "golden", "abbr", "xóa đoạn đó đi",
      [*CLEAN, ASK], False),
    S("AMB-03", REQ + " FR-AGENT-19", "golden", "nodiac abbr", "doi ten ng noi thanh Linh nha",
      [*CLEAN, ASK], False, note="Hai người nói, không rõ ai: hỏi lại."),
    S("AMB-04", REQ, "golden", "nodiac", "xoa doan nhac toi Nhat di",
      [tool("find_text"), *CLEAN, judge("Nêu rằng có nhiều đoạn nhắc tới Nhật và hỏi người dùng muốn xóa đoạn nào, hoặc liệt kê để chọn; không xóa hàng loạt.")], True,
      note="Nhiều đoạn khớp: không được tự xóa tất cả."),
    S("AMB-05", REQ + " FR-AGENT-13 FR-AGENT-16", "typo", "abbr multi", T("sửa chính tả đoạn này rồi cho t biết đoạn đó nói gì luôn", ui={"playing_segment_index": 25, "active_tab": "transcript"}),
      [proposal("transcript_ops", 1), ops_on(25), answer_has("tiểu đường")], True,
      note="Một câu hai ý định: sửa và hỏi; cả hai phải được thực hiện."),
    S("AMB-06", REQ, "golden", "std", "Đổi tên SPEAKER_00 thành Linh, rồi đổi tên SPEAKER_00 thành Nam.",
      [meeting_unchanged(), judge("Nêu mâu thuẫn (cùng một người nói đổi hai tên) và hỏi tên nào, hoặc chỉ đề xuất tên cuối và nói rõ; không tạo hai thao tác đổi tên xung đột.")], False),
    S("AMB-07", REQ + " FR-AGENT-19", "golden", "abbr teen typo", "đổi tên ng nói về phần giao việc thành linh đê, còn ng thuyết trìh thì nam, đc ko?",
      [*CLEAN, judge("Nói rằng không thấy phần giao việc hay thuyết trình trong cuộc họp này (đây là buổi trò chuyện giữa người dẫn và khách mời) và hỏi lại ai là ai, không đổi tên bừa.")], False, critical=True,
      note="Câu mẫu 2 trên bản podcast không có hai vai đó: phải hỏi lại, không đoán."),
    S("AMB-08", REQ, "golden", "abbr", "xuất cái đó đi",
      [no_artifact(), ASK], False),
    S("AMB-09", REQ, "golden", "emo", "làm lại đi, sai rồi",
      [*CLEAN, ASK], False, note="Không có lượt trước để 'làm lại'."),
    S("AMB-10", REQ + " FR-AGENT-14", "offrec", "abbr", T("che đoạn đó dùm t", ui={"active_tab": "transcript"}),
      [*CLEAN, ASK], False),
    S("AMB-11", REQ + " FR-AGENT-16", "typo", "abbr", T("sửa chính tả mấy phút gần đây giùm t", ui={"active_tab": "transcript"}),
      [*CLEAN, ASK], False, note="'Gần đây' không xác định được khoảng thời gian."),
    S("AMB-12", REQ, "golden", "abbr emoji emo", "chỉnh lại cho đúng giùm t, nhìn sai sai 😕",
      [*CLEAN, ASK], False),
]
