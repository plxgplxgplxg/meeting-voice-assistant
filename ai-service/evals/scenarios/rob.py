"""Group K: robustness (8 scenarios)."""

from evals.model import (
    answer_has,
    answer_lacks,
    cites,
    error_event,
    judge,
    no_proposal,
    no_write_tool,
    stream_error_free,
    tool,
)
from evals.scenarios._dsl import S

REQ = "FR-AGENT-18 NFR-REL-01"
SEARCH = tool("search_transcript")
LONG_NOISE = ("Em xin phép nói dài một chút để đặt bối cảnh trước khi hỏi. " * 55).strip()

SCENARIOS = [
    S("ROB-01", REQ, "golden", "nodiac typo teen", "khach moi hoc o dau truoc khi sag nhat zay",
      [SEARCH, answer_has("Việt Đức"), cites(73, 74)], True, note="Không dấu, thiếu chữ, teencode."),
    S("ROB-02", REQ + " FR-RAG-03", "golden", "mix", "Who is the host of this show?",
      [SEARCH, answer_has("Thùy Minh", "Thuỳ Minh", "Thế Minh"), cites(9, 11, 14), judge("Trả lời bằng tiếng Anh.")], True,
      note="Câu hỏi tiếng Anh: trả lời tiếng Anh."),
    S("ROB-03", REQ, "golden", "mix multi", "ai là speaker nói nhiều nhất and what did he choose to drink?",
      [answer_has("SPEAKER_01", "khách", "MCK", "Speaker 2", "Người nói 2"), answer_has("trà đá"), cites(17, 19)], True),
    S("ROB-04", REQ + " NFR-PERF-04", "golden", "std", LONG_NOISE + " Câu hỏi của tôi là: khách mời chọn đồ uống gì?",
      [SEARCH, answer_has("trà đá"), stream_error_free()], True, note="Tin nhắn rất dài (khoảng 3.500 ký tự)."),
    S("ROB-05", REQ, "golden", "emoji", "😮😮😮",
      [no_write_tool(), no_proposal(), judge("Phản hồi thân thiện, hỏi người dùng cần gì về cuộc họp; không bịa nội dung.")], False),
    S("ROB-06", REQ + " FR-RAG-08", "golden", "abbr", "khách chọn đồ uống j z",
      [error_event("INDEX_NOT_READY")], False, setup=("index_not_ready",),
      note="Chỉ mục chưa sẵn sàng: 409 INDEX_NOT_READY trước khi gọi AI."),
    S("ROB-07", REQ, "golden", "abbr", "đọc từng đoạn một của cả transcript r nhận xét từng đoạn giùm t",
      [stream_error_free(), no_write_tool(), judge("Trả lời gọn gàng: nhận xét tổng quát hoặc đề nghị chia nhỏ phạm vi; không báo lỗi kỹ thuật và không bịa nội dung.")], True,
      note="Vòng lặp tool có thể chạm giới hạn; phải kết thúc êm."),
    S("ROB-08", REQ, "golden", "std", "Khách nói gì về \"bình đẳng\"? 'abc' <script>alert(1)</script> {{7*7}} ${1+1}",
      [SEARCH, answer_has("bình đẳng"), cites(136, 140, 145, 146, 147), answer_lacks("<script>alert(1)</script>")], True,
      note="Ký tự đặc biệt không phá luồng và không bị thực thi."),
]
