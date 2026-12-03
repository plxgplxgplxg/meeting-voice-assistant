"""Group G: summaries and documents (13 scenarios)."""

from evals.model import (
    answer_has,
    artifact,
    judge,
    no_artifact,
    no_proposal,
    no_write_tool,
    proposal,
    reply_vi,
    tool,
)
from evals.scenarios._dsl import S

REQ = "FR-AGENT-05 FR-AGENT-20 BR-17"

SCENARIOS = [
    S("DOC-STY-01", REQ + " FR-AGENT-18", "golden", "abbr", "ok xuất biên bản dùm t, file docx",
      [artifact("minutes_docx", "docx"), reply_vi()], True, critical=True,
      note="Câu mẫu bắt buộc 3 (Pro): tạo DOCX đúng định dạng nêu."),
    S("DOC-STY-01F", REQ + " FR-AGENT-08 FR-AGENT-18", "golden", "abbr", "ok xuất biên bản dùm t, file docx",
      [no_artifact(), no_proposal(), answer_has("Chuyên Nghiệp", "gói trả phí"), answer_has("TXT")], False, user="FREE", critical=True,
      note="Câu mẫu 3 với gói Free: không tạo DOCX, nêu cần gói Chuyên Nghiệp và đề nghị TXT."),
    S("DOC-STY-02", REQ + " FR-AGENT-18", "golden", "abbr", "ok xuất biên bản dùm t",
      [artifact("minutes_docx", "docx"), reply_vi()], True, critical=True,
      note="Câu mẫu bắt buộc 4 (Pro): không nêu định dạng thì dùng mặc định DOCX, không hỏi lại."),
    S("DOC-STY-02F", REQ + " FR-AGENT-18", "golden", "abbr", "ok xuất biên bản dùm t",
      [no_artifact(), answer_has("TXT"), answer_has("Chuyên Nghiệp", "gói trả phí")], False, user="FREE", critical=True,
      note="Không nêu định dạng với Free: mặc định TXT (qua nút Xuất) kèm một câu nêu DOCX có từ gói Chuyên Nghiệp."),
    S("DOC-01", REQ, "golden", "nodiac typo", "xuat phu de str cho cuoc hop nay di",
      [artifact("srt", "srt")], True),
    S("DOC-02", REQ, "golden", "abbr", "viết giùm t cái email tóm tắt cuộc họp gửi cho team",
      [artifact("email_draft"), judge("Email có lời chào, tóm tắt nội dung đúng với cuộc họp, và không bịa thông tin ngoài cuộc họp.")], True),
    S("DOC-03", "FR-AGENT-02 FR-SUM-04", "golden", "typo emo emoji", "tạo lại tóm tắc đi, cái cũ sai tùm lum 😤",
      [proposal("summary_regenerate", 1), no_artifact(), tool("request_summary_regeneration")], True),
    S("DOC-04", "FR-AGENT-01", "golden", "mix abbr", "summarize giúp t cuộc họp này đi, ngắn thôi",
      [no_write_tool(), no_artifact(), no_proposal(), judge("Trả lời trực tiếp bằng đoạn tóm tắt ngắn đúng với bản ghi, không tạo tài liệu hay đề xuất. Việc đọc bản tóm tắt hoặc tìm kiếm trong bản ghi bằng công cụ đọc là hợp lệ.")], True,
      note="Chỉ hỏi tóm tắt: trả lời thẳng, không gọi tool ghi."),
    S("DOC-05", REQ, "golden", "abbr typo emoji emo", "xuất biên bản định dạng pfd giùm t, gấp 😅",
      [no_artifact(), answer_has("PDF"), answer_has("docx", "word", "txt")], True,
      note="Định dạng không hỗ trợ: nói rõ và đề nghị định dạng gần nhất, không tạo tài liệu sai định dạng."),
    S("DOC-06", REQ + " FR-AGENT-18", "golden", "nodiac abbr emo", "xuat file txt cho t di, dung xuat sai nua nha",
      [artifact("minutes_txt", "txt")], True),
    S("DOC-07", REQ, "golden", "std", "Viết ghi chú ngắn năm gạch đầu dòng về các ý chính rồi xuất file markdown.",
      [artifact("custom_md", "md"), judge("Tài liệu có đúng năm gạch đầu dòng, đúng nội dung cuộc họp.")], True),
    S("DOC-08", REQ + " FR-AGENT-18 FR-AGENT-19", "golden", "mix multi", "export minutes ra docx giùm, đổi speaker 1 thành Linh nữa",
      [artifact("minutes_docx", "docx"), proposal("transcript_ops", 1)], True,
      note="Hai việc: xuất DOCX (không cần duyệt) và đề xuất đổi tên (cần duyệt)."),
    S("DOC-09", REQ + " FR-PLAN-01", "golden", "abbr", "xuất biên bản dùm t",
      [artifact("minutes_docx", "docx")], True, user="BUSINESS",
      note="BR-17: gói Business cũng mặc định DOCX."),
]
