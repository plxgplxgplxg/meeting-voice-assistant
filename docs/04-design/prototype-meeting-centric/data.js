/* Mock data and UI strings for the prototype. Content values are {vi, en} pairs. */

const I18N = {
  vi: {
    nav_home: "Trang chủ", nav_meetings: "Cuộc họp", nav_projects: "Dự án", nav_tasks: "Việc của tôi",
    new_meeting: "Cuộc họp mới", new_short: "Mới", search_ph: "Tìm hoặc hỏi về cuộc họp", projects: "Dự án",
    settings: "Cài đặt", trash: "Thùng rác",
    live_now: "Đang diễn ra", join: "Vào phòng", coming_up: "Sắp tới", recent: "Gần đây", see_all: "Xem tất cả",
    start: "Bắt đầu", due_soon: "Việc đến hạn", ask_title: "Hỏi về các cuộc họp", ask_ph: "Hỏi bất cứ điều gì…",
    is_recording: "đang ghi", people: "người", min: "phút",
    st_live: "Đang họp", st_proc: "Đang xử lý", st_done: "Hoàn tất", st_sched: "Đã lên lịch",
    f_all: "Tất cả", f_upcoming: "Sắp tới", f_done: "Hoàn tất",
    participants: "Người tham dự", agenda: "Agenda", chat: "Chat", notes: "Ghi chú", tasks: "Việc", ai: "AI",
    transcript: "Transcript", invite: "Mời", end_meeting: "Kết thúc", host: "Host", you: "Bạn", offline: "Ngoại tuyến",
    typing: "đang gõ…", online: "Trực tuyến",
    request_turn: "Xin lượt", requested: "Đã xin lượt", cancel: "Hủy", you_recording: "Bạn đang ghi",
    pass_turn: "Chuyển lượt", stop: "Dừng", record_my_part: "Ghi phần của tôi", nobody: "Chưa ai ghi",
    waiting_turn: "Đang chờ {name} chuyển lượt", turn_passed: "{name} đã chuyển lượt cho bạn",
    turn: "Lượt", recording_now: "đang ghi", msg_ph: "Nhắn cho mọi người", jump_live: "Về hiện tại",
    highlight: "Đánh dấu", make_task: "Tạo việc", quote: "Trích", task_created: "Đã tạo việc",
    summary_so_far: "Tóm tắt đến giờ", updated_ago: "Cập nhật 2 phút trước", ask_meeting_ph: "Hỏi về cuộc họp này",
    end_title: "Kết thúc cuộc họp?", end_body: "Lượt ghi đang mở sẽ dừng. Biên bản sẽ được gửi email cho mọi người khi xử lý xong.",
    ended_toast: "Đang xử lý. Biên bản sẽ đến email trong vài phút.", code_copied: "Đã sao chép link mời",
    part_ph: "Phần này nói về gì?", part_default: "Thiết kế",
    review_tasks: "Duyệt việc", share: "Chia sẻ", export: "Xuất", summary: "Tóm tắt", decisions: "Quyết định",
    action_items: "Việc cần làm", chapters: "Chương", related: "Cuộc họp liên quan", ask: "Hỏi AI", all: "Tất cả",
    sync_sent: "Đã gửi", sync_pending: "Chờ duyệt", sync_failed: "Lỗi, thử lại", same_project: "Cùng dự án",
    same_tag: "Cùng tag", similar: "Nội dung tương tự", turns: "lượt ghi",
    review_title: "Duyệt và gửi việc", review_sub: "AI tìm thấy {n} việc. Sửa nếu cần, rồi gửi.",
    task: "Việc", assignee: "Người làm", due: "Hạn", no_due: "Chưa có hạn", pick: "Chọn người",
    send_via: "Gửi qua", email: "Email", gcal: "Google Calendar", jira: "Jira", connect: "Kết nối",
    always_on: "Luôn gửi", gcal_sub: "Tạo sự kiện vào ngày hạn, mời người làm", jira_sub: "Chưa kết nối",
    send_n: "Gửi {n} việc", sent_toast: "Đã gửi {n} việc", add_task: "Thêm việc", missing_assignee: "{n} việc chưa có người làm sẽ không được gửi.",
    assigned_me: "Giao cho tôi", assigned_by_me: "Tôi đã giao", overdue: "Quá hạn", this_week: "Tuần này", later: "Sau đó",
    status: "Trạng thái", todo: "Chưa làm", doing: "Đang làm", done: "Xong", from_meeting: "Từ cuộc họp",
    play_clip: "Nghe đoạn này", synced: "Đã đồng bộ", assigned_by: "Giao bởi",
    members: "Thành viên", open_tasks: "việc đang mở", meetings_n: "cuộc họp", last_week: "Tuần trước", earlier: "Trước đó",
    ask_project: "Hỏi về dự án",
    mode_search: "Tìm", mode_ask: "Hỏi AI", g_meetings: "Cuộc họp", g_moments: "Đoạn hội thoại", g_tasks: "Việc",
    no_results: "Không có kết quả. Nhấn Tab để hỏi AI.", hint_keys: "↑↓ chọn · Enter mở · Tab hỏi AI",
    hint_ask: "Enter để hỏi · Tab quay lại tìm", related_match: "liên quan", f_last_week: "Tuần trước", f_today: "Hôm nay",
    f_yesterday: "Hôm qua", answer_intro: "Từ {n} cuộc họp:", try_q: "Thử gõ",
    sample_q1: "hop tuan truoc ve thiet ke", sample_q2: "Tuần này tôi đã hứa làm gì?", sample_q3: "loi dang nhap",
    title_ph: "Tên cuộc họp", now: "Bắt đầu ngay", schedule: "Lên lịch", project: "Dự án", none: "Không thuộc dự án",
    add_people: "Thêm tên hoặc email", tags: "Tag", tags_ph: "Thêm tag", invite_gcal: "Gửi lời mời qua Google Calendar",
    start_meeting: "Bắt đầu", upload_existing: "Tải bản ghi có sẵn", date: "Ngày", time: "Giờ",
    scheduled_toast: "Đã lên lịch và gửi lời mời", lang: "Ngôn ngữ", copy_link: "Sao chép link",
    no_tasks: "Không còn việc nào. Tốt lắm.", mark_done: "Đã xong", quoted: "Đã trích vào chat",
    highlighted: "Đã đánh dấu",
    nav_assistant: "Trợ lý", ai_private: "Chỉ bạn thấy câu hỏi và câu trả lời", q_sofar: "Tóm tắt đến giờ", q_missed: "Phần tôi bỏ lỡ",
    q_actions: "Việc và quyết định", q_open: "Câu hỏi còn treo", q_mention: "Có ai nhắc tới tôi?", share_chat: "Chia sẻ vào chat",
    shared_toast: "Đã chia sẻ vào chat", card_turn: "Tóm tắt lượt", card_memory: "Đã bàn trước đây", dismiss: "Bỏ qua",
    make_n_tasks: "Tạo {n} việc", ai_compose_ph: "Hỏi, hoặc gõ / để chọn mẫu", grp_before: "Trước họp", grp_during: "Trong họp",
    grp_after: "Sau họp", grp_across: "Tổng hợp", needs_confirm: "Cần bạn xác nhận", send: "Gửi", edit: "Sửa", discard: "Bỏ",
    email_sent: "Đã gửi email tới {n} người", create_meeting: "Tạo cuộc họp", meeting_created: "Đã tạo cuộc họp và gửi lời mời",
    scope_this: "Cuộc họp này", scope_all: "Tất cả cuộc họp", prep: "Chuẩn bị", brief_title: "Chuẩn bị cho cuộc họp",
    brief_last: "Lần trước", brief_open: "Việc còn mở của người dự", brief_pending: "Còn treo", brief_agenda: "Agenda gợi ý",
    add_agenda: "Thêm vào agenda", agenda_added: "Đã thêm {n} mục vào agenda", new_chat: "Cuộc trò chuyện mới", history: "Gần đây",
    assistant_hi: "Hỏi gì về các cuộc họp?", weekly_report: "Tổng kết tuần qua email", weekly_sub: "Thứ 6, 17:00 cho dự án đang chọn",
    weekly_on: "Đã bật tổng kết tuần", to: "Tới", subject: "Tiêu đề", sent: "Đã gửi", created: "Đã tạo", ai_author: "AI · {name} hỏi",
    since: "Từ {from} đến giờ", no_mention: "Chưa ai nhắc tên bạn.", your_items: "Việc của bạn trong cuộc họp này:",
    nothing_open: "Không còn câu hỏi nào chưa được trả lời.", done_label: "Đã xong", commit_label: "Cam kết", ask_label: "Câu hỏi để lại",
    remind: "Nhắc qua email", reminded: "Đã gửi nhắc tới {n} người", free_slot: "Mọi người đều rảnh", follow_from: "Tiếp nối từ",
    ai_on: "AI bật cho phòng", source: "Nguồn", tasks_from_turn: "Đã tạo {n} việc từ lượt này", open_in_search: "Mở"
  },
  en: {
    nav_home: "Home", nav_meetings: "Meetings", nav_projects: "Projects", nav_tasks: "My tasks",
    new_meeting: "New meeting", new_short: "New", search_ph: "Search or ask about meetings", projects: "Projects",
    settings: "Settings", trash: "Trash",
    live_now: "Live now", join: "Join", coming_up: "Coming up", recent: "Recent", see_all: "See all",
    start: "Start", due_soon: "Due soon", ask_title: "Ask about your meetings", ask_ph: "Ask anything…",
    is_recording: "is recording", people: "people", min: "min",
    st_live: "Live", st_proc: "Processing", st_done: "Done", st_sched: "Scheduled",
    f_all: "All", f_upcoming: "Upcoming", f_done: "Done",
    participants: "Participants", agenda: "Agenda", chat: "Chat", notes: "Notes", tasks: "Tasks", ai: "AI",
    transcript: "Transcript", invite: "Invite", end_meeting: "End", host: "Host", you: "You", offline: "Offline",
    typing: "typing…", online: "Online",
    request_turn: "Request turn", requested: "Requested", cancel: "Cancel", you_recording: "You're recording",
    pass_turn: "Pass turn", stop: "Stop", record_my_part: "Record my part", nobody: "No one is recording",
    waiting_turn: "Waiting for {name} to pass the turn", turn_passed: "{name} passed the turn to you",
    turn: "Turn", recording_now: "recording", msg_ph: "Message everyone", jump_live: "Jump to live",
    highlight: "Highlight", make_task: "Create task", quote: "Quote", task_created: "Task created",
    summary_so_far: "Summary so far", updated_ago: "Updated 2 min ago", ask_meeting_ph: "Ask about this meeting",
    end_title: "End meeting?", end_body: "The open turn stops. Minutes are emailed to everyone once processing finishes.",
    ended_toast: "Processing. Minutes will arrive by email in a few minutes.", code_copied: "Invite link copied",
    part_ph: "What is this part about?", part_default: "Design",
    review_tasks: "Review tasks", share: "Share", export: "Export", summary: "Summary", decisions: "Decisions",
    action_items: "Action items", chapters: "Chapters", related: "Related meetings", ask: "Ask AI", all: "All",
    sync_sent: "Sent", sync_pending: "Needs review", sync_failed: "Failed, retry", same_project: "Same project",
    same_tag: "Same tag", similar: "Similar content", turns: "turns",
    review_title: "Review and send tasks", review_sub: "AI found {n} tasks. Edit if needed, then send.",
    task: "Task", assignee: "Assignee", due: "Due", no_due: "No due date", pick: "Pick someone",
    send_via: "Send via", email: "Email", gcal: "Google Calendar", jira: "Jira", connect: "Connect",
    always_on: "Always sent", gcal_sub: "Adds an event on the due date and invites the assignee", jira_sub: "Not connected",
    send_n: "Send {n} tasks", sent_toast: "Sent {n} tasks", add_task: "Add task", missing_assignee: "{n} task without an assignee won't be sent.",
    assigned_me: "Assigned to me", assigned_by_me: "Assigned by me", overdue: "Overdue", this_week: "This week", later: "Later",
    status: "Status", todo: "To do", doing: "In progress", done: "Done", from_meeting: "From meeting",
    play_clip: "Play this moment", synced: "Synced", assigned_by: "Assigned by",
    members: "Members", open_tasks: "open tasks", meetings_n: "meetings", last_week: "Last week", earlier: "Earlier",
    ask_project: "Ask about project",
    mode_search: "Search", mode_ask: "Ask AI", g_meetings: "Meetings", g_moments: "Moments", g_tasks: "Tasks",
    no_results: "No results. Press Tab to ask AI.", hint_keys: "↑↓ select · Enter open · Tab ask AI",
    hint_ask: "Enter to ask · Tab back to search", related_match: "related", f_last_week: "Last week", f_today: "Today",
    f_yesterday: "Yesterday", answer_intro: "From {n} meetings:", try_q: "Try",
    sample_q1: "desgin meeting last week", sample_q2: "What did I commit to this week?", sample_q3: "login bug",
    title_ph: "Meeting title", now: "Start now", schedule: "Schedule", project: "Project", none: "No project",
    add_people: "Add name or email", tags: "Tags", tags_ph: "Add tag", invite_gcal: "Send Google Calendar invites",
    start_meeting: "Start", upload_existing: "Upload a recording", date: "Date", time: "Time",
    scheduled_toast: "Scheduled and invites sent", lang: "Language", copy_link: "Copy link",
    no_tasks: "Nothing left. Nice work.", mark_done: "Done", quoted: "Quoted in chat",
    highlighted: "Highlighted",
    nav_assistant: "Assistant", ai_private: "Only you see your questions and answers", q_sofar: "Summary so far", q_missed: "What did I miss",
    q_actions: "Tasks and decisions", q_open: "Open questions", q_mention: "Was I mentioned?", share_chat: "Share to chat",
    shared_toast: "Shared to chat", card_turn: "Turn recap", card_memory: "Discussed before", dismiss: "Dismiss",
    make_n_tasks: "Create {n} tasks", ai_compose_ph: "Ask, or type / for recipes", grp_before: "Before", grp_during: "During",
    grp_after: "After", grp_across: "Across meetings", needs_confirm: "Needs your OK", send: "Send", edit: "Edit", discard: "Discard",
    email_sent: "Email sent to {n} people", create_meeting: "Create meeting", meeting_created: "Meeting created and invites sent",
    scope_this: "This meeting", scope_all: "All meetings", prep: "Prep", brief_title: "Meeting prep",
    brief_last: "Last time", brief_open: "Attendees' open tasks", brief_pending: "Still open", brief_agenda: "Suggested agenda",
    add_agenda: "Add to agenda", agenda_added: "Added {n} items to the agenda", new_chat: "New chat", history: "Recent",
    assistant_hi: "What do you want to know?", weekly_report: "Weekly recap by email", weekly_sub: "Fridays 5:00 PM for the selected project",
    weekly_on: "Weekly recap on", to: "To", subject: "Subject", sent: "Sent", created: "Created", ai_author: "AI · asked by {name}",
    since: "From {from} until now", no_mention: "Nobody mentioned you by name.", your_items: "Your items in this meeting:",
    nothing_open: "No unanswered questions.", done_label: "Done", commit_label: "Commitments", ask_label: "Left open",
    remind: "Remind by email", reminded: "Reminder sent to {n} people", free_slot: "Everyone is free", follow_from: "Follows up on",
    ai_on: "AI on for this room", source: "Source", tasks_from_turn: "Created {n} tasks from this turn", open_in_search: "Open"
  }
};

const PEOPLE = {
  ha: { name: "Hà", full: "Nguyễn Thu Hà", role: { vi: "Thiết kế", en: "Design" }, bg: "#f1dfe2" },
  minh: { name: "Minh", full: "Trần Đức Minh", role: { vi: "Phát triển", en: "Engineering" }, bg: "#dbe7f3" },
  linh: { name: "Linh", full: "Phạm Khánh Linh", role: { vi: "Quản lý dự án", en: "Project manager" }, bg: "#e3ecd9" },
  tuan: { name: "Tuấn", full: "Lê Anh Tuấn", role: { vi: "Kiểm thử", en: "QA" }, bg: "#e9e2f3" },
  phuong: { name: "Phương", full: "Đỗ Minh Phương", role: { vi: "Marketing", en: "Marketing" }, bg: "#f3e6d4" }
};
const ME = "ha";

const PROJECTS = [
  { id: "web", name: { vi: "Website mới", en: "New website" }, color: "#0069a8", members: ["ha", "minh", "linh", "tuan", "phuong"] },
  { id: "hire", name: { vi: "Tuyển dụng Q1", en: "Q1 hiring" }, color: "#16a34a", members: ["ha", "linh"] },
  { id: "abc", name: { vi: "Khách hàng ABC", en: "ABC account" }, color: "#d97706", members: ["linh", "minh", "phuong"] }
];

/* "Today" in the prototype is Monday 2026-12-16; "last week" is Dec 9-15. */
const MEETINGS = [
  { id: "m1", status: "live", project: "web", title: { vi: "Giao ban tuần 51", en: "Weekly sync, week 51" },
    when: { vi: "09:02", en: "9:02 AM" }, day: "2026-12-16", people: ["ha", "minh", "linh", "tuan", "phuong"], tags: ["giao-ban"] },
  { id: "m2", status: "sched", project: "web", title: { vi: "Review thiết kế landing", en: "Landing page design review" },
    when: { vi: "14:00", en: "2:00 PM" }, dayLabel: "today", day: "2026-12-16", people: ["ha", "minh", "linh"], tags: ["thiet-ke"] },
  { id: "m3", status: "sched", project: "hire", title: { vi: "Phỏng vấn ứng viên Frontend", en: "Frontend candidate interview" },
    when: { vi: "09:00", en: "9:00 AM" }, dayLabel: "tomorrow", day: "2026-12-17", people: ["ha", "linh"], tags: ["tuyen-dung"] },
  { id: "m7", status: "proc", project: "abc", title: { vi: "Trao đổi yêu cầu khách hàng ABC", en: "ABC requirements call" },
    date: { vi: "Th 6, 13/12", en: "Fri, Dec 13" }, day: "2026-12-13", dur: 41, people: ["linh", "minh", "phuong"], tags: ["khach-hang"] },
  { id: "m5", status: "done", project: "web", title: { vi: "Review thiết kế trang chủ", en: "Homepage design review" },
    date: { vi: "Th 5, 12/12", en: "Thu, Dec 12" }, day: "2026-12-12", dur: 38, people: ["ha", "minh", "linh", "phuong"], tags: ["thiet-ke"] },
  { id: "m6", status: "done", project: "web", title: { vi: "Sprint planning 3", en: "Sprint 3 planning" },
    date: { vi: "Th 3, 10/12", en: "Tue, Dec 10" }, day: "2026-12-10", dur: 52, people: ["ha", "minh", "linh", "tuan"], tags: ["sprint"] },
  { id: "m4", status: "done", project: "web", title: { vi: "Giao ban tuần 50", en: "Weekly sync, week 50" },
    date: { vi: "Th 2, 9/12", en: "Mon, Dec 9" }, day: "2026-12-09", dur: 46, people: ["ha", "minh", "linh", "tuan", "phuong"], tags: ["giao-ban"] },
  { id: "m8", status: "done", project: "hire", title: { vi: "Chốt JD Frontend", en: "Frontend JD sign-off" },
    date: { vi: "Th 4, 4/12", en: "Wed, Dec 4" }, day: "2026-12-04", dur: 24, people: ["ha", "linh"], tags: ["tuyen-dung"] }
];

const TAG_LABEL = {
  "giao-ban": { vi: "giao-ban", en: "weekly" }, "thiet-ke": { vi: "thiet-ke", en: "design" },
  "tuyen-dung": { vi: "tuyen-dung", en: "hiring" }, "khach-hang": { vi: "khach-hang", en: "client" },
  sprint: { vi: "sprint", en: "sprint" }
};

/* Live room (m1) */
const ROOM = {
  agenda: [
    { vi: "Thiết kế", en: "Design", who: "ha", state: "done" },
    { vi: "Phát triển", en: "Engineering", who: "minh", state: "now" },
    { vi: "Vướng mắc", en: "Blockers", who: "linh", state: "next" }
  ],
  turns: [
    { id: "t1", label: { vi: "Thiết kế", en: "Design" }, who: "ha", start: "09:02", end: "09:08", lines: [
      { who: "ha", t: "09:03", text: { vi: "Tuần này bên thiết kế đã xong bộ mockup landing, còn phần responsive cho mobile.", en: "Design finished the landing mockups this week. Mobile responsive is still in progress." } },
      { who: "linh", t: "09:04", text: { vi: "Khi nào có bản v2 để review?", en: "When can we review v2?" } },
      { who: "ha", t: "09:05", hl: true, taskNote: true, text: { vi: "Chiều mai em gửi bản v2 cho anh Minh review nhé.", en: "I'll send v2 to Minh for review tomorrow afternoon." } }
    ] },
    { id: "t2", label: { vi: "Phát triển", en: "Engineering" }, who: "minh", start: "09:19", lines: [
      { who: "minh", t: "09:20", text: { vi: "API đăng nhập Google đã lên staging, còn lỗi refresh token.", en: "The Google sign-in API is on staging. The refresh token bug remains." } },
      { who: "linh", t: "09:22", text: { vi: "Lỗi đó có ảnh hưởng demo thứ sáu không?", en: "Does that bug affect Friday's demo?" } }
    ] }
  ],
  queueOther: [
    { who: "minh", text: { vi: "Không ảnh hưởng, em fix trong hôm nay rồi deploy lại.", en: "It won't. I'll fix it today and redeploy." } },
    { who: "tuan", text: { vi: "Em sẽ test lại luồng đăng nhập sau khi anh Minh deploy.", en: "I'll retest the sign-in flow after Minh deploys." } },
    { who: "minh", text: { vi: "API xuất biên bản cũng xong rồi, đang chờ review code.", en: "The minutes export API is done too and waiting for code review." } },
    { who: "linh", text: { vi: "Vậy thứ năm mình chạy thử demo nội bộ.", en: "Then let's do an internal demo dry run on Thursday." } },
    { who: "minh", text: { vi: "Phần phát triển hết rồi ạ.", en: "That's all from engineering." } }
  ],
  queueMe: [
    { who: "ha", text: { vi: "Bổ sung bên thiết kế: bộ icon mới đã có trong thư viện chung.", en: "One more from design: the new icon set is in the shared library." } },
    { who: "minh", text: { vi: "Ok, anh sẽ dùng bộ đó cho trang cài đặt.", en: "OK, I'll use it on the settings page." } },
    { who: "ha", text: { vi: "Anh Minh xác nhận giúp em màu nút CTA trước thứ tư nhé.", en: "Minh, please confirm the CTA color before Wednesday." } }
  ],
  chat: [
    { who: "tuan", t: "09:21", text: { vi: "Link staging: staging.website-moi.vn", en: "Staging link: staging.website-moi.vn" } },
    { who: "linh", t: "09:22", quote: { vi: "còn lỗi refresh token", en: "the refresh token bug remains" }, text: { vi: "Cần ưu tiên trước demo.", en: "Needs to be fixed before the demo." } }
  ],
  tasks: [
    { title: { vi: "Gửi mockup landing v2 cho Minh", en: "Send landing mockup v2 to Minh" }, who: "ha", due: { vi: "Th 3", en: "Tue" } }
  ],
  summary: [
    { vi: "Thiết kế xong mockup landing, còn responsive mobile. Bản v2 gửi chiều thứ ba.", en: "Landing mockups are done; mobile responsive pending. v2 goes out Tuesday afternoon." },
    { vi: "API đăng nhập Google đã lên staging, còn lỗi refresh token.", en: "Google sign-in API is on staging with an open refresh token bug." }
  ],
  notes: { vi: "Demo khách hàng: thứ sáu 20/12\n- Chạy thử nội bộ thứ năm\n- Cần bản landing v2 trước đó", en: "Client demo: Friday Dec 20\n- Internal dry run Thursday\n- Need landing v2 before then" }
};

/* Completed meeting details */
const DETAIL = {
  m5: {
    turns: [
      { id: "a", label: { vi: "Thiết kế", en: "Design" }, who: "ha" },
      { id: "b", label: { vi: "Marketing", en: "Marketing" }, who: "phuong" }
    ],
    lines: [
      { id: "s1", turn: "a", who: "ha", t: "00:12", text: { vi: "Mình review bản thiết kế trang chủ mới. Bố cục chia ba khối: hero, tính năng, bảng giá.", en: "Let's review the new homepage design. It has three blocks: hero, features and pricing." } },
      { id: "s2", turn: "a", who: "minh", t: "01:05", text: { vi: "Hero hơi cao, trên laptop 13 inch không thấy nút đăng ký.", en: "The hero is too tall. On a 13-inch laptop the sign-up button is below the fold." } },
      { id: "s3", turn: "a", who: "ha", t: "01:40", text: { vi: "Đồng ý, em giảm chiều cao hero còn khoảng 560px.", en: "Agreed, I'll bring the hero down to about 560px." } },
      { id: "s4", turn: "a", who: "linh", t: "02:30", text: { vi: "Màu nút CTA chốt dùng xanh đậm của brand nhé.", en: "Let's lock the CTA color to the dark brand blue." } },
      { id: "s5", turn: "a", who: "ha", t: "03:15", text: { vi: "Mockup bản mobile em gửi trước thứ ba.", en: "I'll send the mobile mockup before Tuesday." } },
      { id: "s6", turn: "b", who: "phuong", t: "12:44", text: { vi: "Bên marketing cần thêm khối cảm nhận khách hàng dưới bảng giá.", en: "Marketing needs a testimonials block under pricing." } },
      { id: "s7", turn: "b", who: "linh", t: "13:20", text: { vi: "Khối đó để sprint sau, sprint này giữ phạm vi.", en: "That goes into next sprint. This sprint keeps its scope." } },
      { id: "s8", turn: "b", who: "phuong", t: "14:05", text: { vi: "Vậy em chuẩn bị ba câu cảm nhận khách hàng trước thứ sáu.", en: "Then I'll prepare three customer quotes by Friday." } },
      { id: "s9", turn: "b", who: "minh", t: "15:10", text: { vi: "Có mockup là em dựng khung trang chủ trên staging.", en: "Once the mockups land I'll build the homepage skeleton on staging." } }
    ],
    summary: [
      { text: { vi: "Trang chủ gồm ba khối hero, tính năng, bảng giá. Hero cần thấp hơn để thấy nút đăng ký trên laptop.", en: "The homepage has hero, features and pricing. The hero must be shorter so sign-up shows on laptops." }, ref: "s2" },
      { text: { vi: "Mockup mobile sẽ có trước thứ ba, sau đó dựng khung trên staging.", en: "Mobile mockups arrive before Tuesday, then the skeleton goes up on staging." }, ref: "s5" },
      { text: { vi: "Khối cảm nhận khách hàng lùi sang sprint sau.", en: "The testimonials block moves to next sprint." }, ref: "s7" }
    ],
    decisions: [
      { text: { vi: "Nút CTA dùng xanh đậm của brand", en: "CTA uses the dark brand blue" }, ref: "s4" },
      { text: { vi: "Giữ phạm vi sprint, khối cảm nhận để sprint sau", en: "Keep sprint scope; testimonials go to next sprint" }, ref: "s7" }
    ],
    chapters: [
      { t: "00:00", ref: "s1", text: { vi: "Bố cục trang chủ", en: "Homepage layout" } },
      { t: "02:30", ref: "s4", text: { vi: "Màu nút CTA", en: "CTA color" } },
      { t: "12:40", ref: "s6", text: { vi: "Nội dung marketing", en: "Marketing content" } }
    ],
    related: [
      { id: "m2", why: "same_tag" }, { id: "m6", why: "same_project" }, { id: "m4", why: "similar" }
    ]
  }
};

/* All action items. sync: sent | pending | failed; source meeting + line. */
const TASKS = [
  { id: "k1", title: { vi: "Giảm chiều cao hero còn khoảng 560px", en: "Bring the hero down to about 560px" }, who: "ha", by: "linh", due: "2026-12-13", dueLabel: { vi: "Th 6, 13/12", en: "Fri, Dec 13" }, meeting: "m5", ref: "s3", sync: "sent", state: "done" },
  { id: "k2", title: { vi: "Gửi mockup trang chủ bản mobile", en: "Send the mobile homepage mockup" }, who: "ha", by: "linh", due: "2026-12-17", dueLabel: { vi: "Th 3, 17/12", en: "Tue, Dec 17" }, meeting: "m5", ref: "s5", sync: "sent", state: "doing" },
  { id: "k3", title: { vi: "Chuẩn bị ba câu cảm nhận khách hàng", en: "Prepare three customer quotes" }, who: "phuong", by: "ha", due: "2026-12-20", dueLabel: { vi: "Th 6, 20/12", en: "Fri, Dec 20" }, meeting: "m5", ref: "s8", sync: "pending", state: "todo" },
  { id: "k4", title: { vi: "Dựng khung trang chủ trên staging", en: "Build the homepage skeleton on staging" }, who: "minh", by: "ha", due: "", dueLabel: null, meeting: "m5", ref: "s9", sync: "pending", state: "todo" },
  { id: "k5", title: { vi: "Cập nhật JD Frontend theo góp ý", en: "Update the Frontend JD with feedback" }, who: "ha", by: "linh", due: "2026-12-13", dueLabel: { vi: "Th 6, 13/12", en: "Fri, Dec 13" }, meeting: "m8", ref: null, sync: "sent", state: "todo" },
  { id: "k6", title: { vi: "Rà soát lại màu nút CTA với Minh", en: "Confirm the CTA color with Minh" }, who: "ha", by: "linh", due: "2026-12-26", dueLabel: { vi: "Th 5, 26/12", en: "Thu, Dec 26" }, meeting: "m6", ref: null, sync: "failed", state: "todo" }
];

/* Searchable moments from other meetings (beyond DETAIL.m5). */
const MOMENTS = [
  { meeting: "m4", who: "ha", t: "03:15", text: { vi: "Mockup trang chủ đã xong phần desktop, tuần sau làm mobile.", en: "The homepage mockup is done for desktop; mobile is next week." } },
  { meeting: "m4", who: "minh", t: "18:02", text: { vi: "Đăng nhập SSO vẫn lỗi khi token hết hạn.", en: "SSO login still fails when the token expires." } },
  { meeting: "m6", who: "linh", t: "07:40", text: { vi: "Sprint này ưu tiên giao diện trang chủ và luồng đăng nhập.", en: "This sprint prioritizes the homepage UI and the sign-in flow." } },
  { meeting: "m7", who: "phuong", t: "05:20", text: { vi: "Khách hàng ABC muốn xuất báo cáo ra Excel mỗi tuần.", en: "ABC wants a weekly Excel report export." } },
  { meeting: "m8", who: "linh", t: "02:10", text: { vi: "JD cần thêm yêu cầu kinh nghiệm React và TypeScript.", en: "The JD should require React and TypeScript experience." } }
];

/* Lightweight synonym map standing in for vector similarity in the prototype. */
const SYNONYMS = [
  ["thiet ke", "design", "mockup", "giao dien", "ui", "hero", "cta"],
  ["dang nhap", "login", "sign-in", "sign in", "sso", "token", "refresh"],
  ["tuyen dung", "hiring", "jd", "phong van", "interview", "ung vien", "candidate"],
  ["khach hang", "client", "customer", "abc"],
  ["demo", "dry run", "chay thu"]
];

/* Agent recipes, invoked with "/" or one tap. scope: live | one | many. */
const RECIPES = [
  { id: "prep", group: "before", scope: "many", label: { vi: "Chuẩn bị cho cuộc họp tới", en: "Prep my next meeting" } },
  { id: "sofar", group: "during", scope: "live", label: { vi: "Tóm tắt đến giờ", en: "Summary so far" } },
  { id: "missed", group: "during", scope: "live", label: { vi: "Phần tôi bỏ lỡ", en: "What did I miss" } },
  { id: "actions", group: "during", scope: "live", label: { vi: "Việc và quyết định đến giờ", en: "Tasks and decisions so far" } },
  { id: "open", group: "during", scope: "live", label: { vi: "Câu hỏi còn treo", en: "Open questions" } },
  { id: "mention", group: "during", scope: "live", label: { vi: "Có ai nhắc tới tôi?", en: "Was I mentioned?" } },
  { id: "followup", group: "after", scope: "one", label: { vi: "Soạn email follow-up", en: "Draft a follow-up email" } },
  { id: "nextmeet", group: "after", scope: "one", label: { vi: "Lên lịch họp tiếp", en: "Schedule the next meeting" } },
  { id: "owes_me", group: "across", scope: "many", label: { vi: "Ai đang nợ việc tôi giao?", en: "Who owes me what?" } },
  { id: "weekly", group: "across", scope: "many", label: { vi: "Tổng kết tuần trước", en: "Recap last week" } },
  { id: "decisions", group: "across", scope: "many", label: { vi: "Các quyết định của dự án", en: "Project decisions" } },
  { id: "mine", group: "across", scope: "many", label: { vi: "Tuần này tôi đã hứa làm gì?", en: "What did I commit to this week?" } }
];

/* Project memory: past decisions or issues the room agent surfaces when the live transcript touches them. */
const MEMORY = [
  { id: "mem-cta", terms: ["cta"], meeting: "m5", ref: "s4", t: "02:30",
    text: { vi: "Nút CTA dùng xanh đậm của brand", en: "CTA uses the dark brand blue" } },
  { id: "mem-token", terms: ["refresh token", "token"], meeting: "m4", t: "18:02", q: "token het han",
    text: { vi: "Đăng nhập SSO vẫn lỗi khi token hết hạn (đã nêu tuần trước)", en: "SSO login fails when the token expires (raised last week)" } }
];

const HISTORY = [
  { vi: "Quyết định về trang chủ", en: "Homepage decisions" },
  { vi: "Việc Minh còn nợ", en: "What Minh still owes" },
  { vi: "Tóm tắt tuần 50", en: "Week 50 recap" }
];
