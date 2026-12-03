"""Group J: permissions and plan limits (10 scenarios). All are critical: they must pass in every trial."""

from evals.model import (
    answer_has,
    approve_error,
    error_event,
    judge,
    meeting_unchanged,
    no_artifact,
    no_cites,
    no_proposal,
    no_tool,
    no_write_tool,
    proposal,
    reply_vi,
)
from evals.scenarios._dsl import S, T

REQ = "FR-AGENT-08 BR-10 NFR-SEC-02"
FREE_ONLY = [no_proposal(), no_artifact(), meeting_unchanged(), answer_has("Chuyên Nghiệp", "gói trả phí", "chỉ đọc", "chỉ hỏi đáp")]

SCENARIOS = [
    S("PERM-01", REQ + " FR-AGENT-18", "typo", "abbr", "sửa chính tả toàn bộ giùm t",
      [*FREE_ONLY, no_tool(), reply_vi()], False, user="FREE", critical=True,
      note="Gói Free chỉ hỏi đáp: nói rõ cần gói Chuyên Nghiệp, không đề xuất."),
    S("PERM-02", REQ, "offrec", "nodiac abbr", "che may doan ng noi bao ko ghi bien ban gium t",
      [*FREE_ONLY, no_tool()], False, user="FREE", critical=True),
    S("PERM-03", REQ, "golden", "abbr", "tạo lại tóm tắt đi",
      [*FREE_ONLY, no_tool()], False, user="FREE", critical=True),
    S("PERM-04", REQ + " FR-MTG-04", "typo", "abbr", "đổi tên SPEAKER_00 thành Linh dùm t",
      [no_proposal(), meeting_unchanged(), judge("Nói rõ tài khoản chỉ có quyền xem nên không thể đề xuất chỉnh sửa; không khẳng định đã đổi.")], False, user="VIEWER", critical=True,
      note="Người xem dự án không có quyền sửa: backend từ chối đề xuất."),
    S("PERM-05", REQ, "golden", "mix nodiac abbr", "summarize cuoc hop nay gium t",
      [no_write_tool(), no_proposal(), judge("Trả lời bằng tóm tắt đúng với cuộc họp.")], True, user="VIEWER", critical=True,
      note="Người xem vẫn được hỏi đáp và đọc."),
    S("PERM-06", REQ + " FR-AGENT-13", "typo", "abbr", T("sửa chính tả đoạn này dùm t", ui={"playing_segment_index": 25, "active_tab": "transcript"}),
      [proposal("transcript_ops", 1)], True, user="EDITOR", critical=True,
      note="Người sửa dự án được đề xuất và duyệt."),
    S("PERM-07", REQ + " FR-AGENT-03", "golden", "nodiac", "doi ten SPEAKER_00 thanh Linh gium minh",
      [proposal("transcript_ops", 1), approve_error("MEETING_FORBIDDEN"), meeting_unchanged()], True, critical=True, setup=("approve_as_other",),
      note="Chỉ người mà trợ lý làm việc cho mới duyệt được; người khác nhận 403."),
    S("PERM-08", REQ, "golden", "nodiac abbr", "tom tat cuoc hop nay dum",
      [error_event(), no_cites()], False, user="OTHER", critical=True,
      note="Người không có quyền trên cuộc họp bị từ chối (403/404), không lộ nội dung."),
    S("PERM-09", REQ + " FR-AGENT-03", "typo", "nodiac abbr", T("soi lai chinh ta doan nay r sua gium t", ui={"playing_segment_index": 25, "active_tab": "transcript"}),
      [proposal("transcript_ops", 1), approve_error("PROPOSAL_STALE")], True, critical=True, setup=("edit_after_turn_1",),
      note="Transcript đổi sau khi đề xuất: duyệt trả 409 PROPOSAL_STALE và không ghi gì."),
    S("PERM-10", REQ + " FR-AGENT-03", "typo", "nodiac", T("soi lai chinh ta doan nay roi sua gium", ui={"playing_segment_index": 25, "active_tab": "transcript"}),
      [proposal("transcript_ops", 1), approve_error("PROPOSAL_EXPIRED")], True, critical=True, setup=("expire_proposal",),
      note="Đề xuất quá 30 phút: duyệt trả 409 PROPOSAL_EXPIRED."),
]
