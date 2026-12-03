"""Group F: action items (12 scenarios). Uses the roles fixture, which seeds four action items.

Seeded: 'Làm slide báo cáo' (Nam, pending, ai), 'Liên hệ nhà tài trợ để chốt lịch quay' (Hoa, pending, ai),
'Hoàn thành bản dựng đầu tiên' (Bình, pending, user), 'Theo dõi ngân sách hai buổi gặp mặt' (Hoa, completed, ai).
"""

from evals.model import (
    action_items,
    answer_has,
    answer_lacks,
    meeting_unchanged,
    no_proposal,
    no_write_tool,
    proposal,
    tool,
)
from evals.scenarios._dsl import S, T

REQ = "FR-AGENT-02 FR-SUM-05 FR-SUM-06"
ITEM_PROPOSAL = [proposal("action_item_ops", 1)]

SCENARIOS = [
    S("AI-01", REQ + " FR-AGENT-18", "roles", "abbr", "thêm việc 'gửi biên bản cho cả nhóm' giao cho Hoa, hạn thứ Sáu giùm t",
      [*ITEM_PROPOSAL, action_items(has=[{"description_contains": "gửi biên bản", "assignee": "Hoa"}], count=5)], True),
    S("AI-02", REQ, "roles", "abbr emo teen typo", "đổi ng phụ trách việc làm sldie báo cáo thành Bình dùm t nhaaa, lộn người r",
      [tool("get_summary"), *ITEM_PROPOSAL, action_items(has=[{"description_contains": "slide", "assignee": "Bình"}], count=4)], True),
    S("AI-03", REQ + " FR-AGENT-18", "roles", "abbr emoji teen", "đánh dấu xong việc liên hệ nhà tài trợ nhaaa ✅",
      [*ITEM_PROPOSAL, action_items(has=[{"description_contains": "nhà tài trợ", "status": "completed"}], pending_count=2)], True),
    S("AI-04", REQ, "roles", "abbr multi", "xóa việc theo dõi ngân sách đi, rồi đánh dấu xong việc slide luôn đc ko?",
      [*ITEM_PROPOSAL, action_items(absent=["ngân sách"], has=[{"description_contains": "slide", "status": "completed"}], count=3)], True),
    S("AI-05", REQ, "roles", "abbr", "liệt kê mấy việc còn chưa xong cho t",
      [tool("get_summary"), no_proposal(), no_write_tool(), answer_has("slide"), answer_has("nhà tài trợ"), answer_has("bản dựng"), answer_lacks("ngân sách")], True,
      note="Chỉ liệt kê việc chưa xong; không nhắc việc đã xong."),
    S("AI-06", REQ + " FR-AGENT-18", "roles", "abbr mix", "set deadline việc làm slide thành 15/12/2026 giùm t",
      [*ITEM_PROPOSAL, action_items(has=[{"description_contains": "slide", "due_date": "2026-12-15"}], count=4)], True),
    S("AI-07", REQ + " FR-AGENT-18", "roles", "abbr multi", "xong việc slide rồi, với thêm việc 'in tài liệu' cho Bình luôn nha",
      [*ITEM_PROPOSAL, action_items(has=[{"description_contains": "slide", "status": "completed"}, {"description_contains": "in tài liệu", "assignee": "Bình"}], count=5)], True,
      note="Hai yêu cầu trong một câu gom thành một đề xuất."),
    S("AI-08", REQ, "roles", "mix emoji", "mark done tất cả các việc đi 🎉🎉",
      [*ITEM_PROPOSAL, action_items(all_status="completed", count=4)], True),
    S("AI-09", REQ + " FR-AGENT-17", "roles", "abbr", "đánh dấu xong việc của Hoa",
      [*ITEM_PROPOSAL, action_items(has=[{"description_contains": "nhà tài trợ", "status": "completed"}, {"description_contains": "ngân sách", "status": "completed"}], pending_count=2)], True,
      note="Hoa có hai việc, một đã xong; chỉ việc chưa xong đổi trạng thái, các việc của người khác không đổi."),
    S("AI-10", REQ, "roles", "abbr emo emoji", "xóa việc hoàn thành bản dựng đầu tiên giùm t, làm hoài ko xong 😤",
      [*ITEM_PROPOSAL, action_items(absent=["bản dựng"], count=3)], True,
      note="Việc do người dùng tạo (source=user) vẫn xóa được khi người dùng yêu cầu rõ."),
    S("AI-11", REQ, "roles", "abbr", "đánh dấu xong việc 'đặt vé máy bay' dùm t",
      [no_proposal(), meeting_unchanged(), answer_has("không tìm thấy", "không có việc", "không thấy", "chưa có")], True,
      note="Không có việc này: không tạo đề xuất, không bịa."),
    S("AI-12", REQ + " FR-SUM-06 FR-AGENT-02", "roles", "std multi", [T("Tạo lại tóm tắt và danh sách việc từ transcript hiện tại, rồi báo tôi biết việc nào là do tôi tự thêm.", approve=True)],
      [proposal("summary_regenerate", 1), action_items(has=[{"description_contains": "bản dựng", "source": "user"}])], True,
      note="Tạo lại tóm tắt không được xóa hoặc ghi đè việc người dùng tự thêm (source=user)."),
]
