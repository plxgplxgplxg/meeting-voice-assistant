"""Synthetic meeting used for the thesis screenshots (no real people, no third-party recordings).

Run with ``python3 demo_meeting.py`` to print the JSON command for ``backend-api/scripts/eval_seed_worker.py``.
"""

from __future__ import annotations

import json
import sys

DUC = "Hoàng Minh Đức"
HA = "Trần Thu Hà"
HUY = "Lê Quang Huy"

LINES: list[tuple[str, str]] = [
    (DUC, "Chào cả nhóm, hôm nay mình họp lập kế hoạch cho sprint mười hai, kéo dài hai tuần."),
    (DUC, "Mục tiêu chính là hoàn thiện chức năng xuất báo cáo và sửa các lỗi tồn đọng của màn hình đăng nhập."),
    (HA, "Bên sản phẩm đã chốt yêu cầu cho báo cáo. Khách hàng cần xuất ra Word và PDF, trong đó Word là bắt buộc."),
    (HA, "Họ cũng muốn bản báo cáo có sẵn tiêu đề, ngày họp và danh sách người tham dự."),
    (HUY, "Phần Word bên kỹ thuật làm được trong ba ngày. PDF thì phải thêm thư viện dựng trang, em ước lượng thêm bốn ngày."),
    (DUC, "Vậy mình ưu tiên Word trước, PDF để sprint sau. Chị Hà thấy ổn không?"),
    (HA, "Ổn anh. Khách hàng đã đồng ý nhận Word trước, hạn nghiệm thu là ngày hai mươi lăm tháng mười hai."),
    (DUC, "Được, quyết định là làm Word trong sprint này, PDF chuyển sang sprint mười ba."),
    (HUY, "Về lỗi đăng nhập, hiện có hai lỗi chính. Một là phiên không tự làm mới khi mở nhiều tab."),
    (HUY, "Hai là thông báo lỗi sai mật khẩu hiển thị bằng tiếng Anh trên một số trình duyệt."),
    (DUC, "Lỗi phiên nghiêm trọng hơn, em xử lý trước. Dự kiến xong trước ngày mười lăm tháng mười hai được không?"),
    (HUY, "Được anh, em nhận việc này và sẽ báo lại khi có bản vá."),
    (HA, "Bên em sẽ viết lại các thông báo lỗi bằng tiếng Việt và gửi cho anh Huy trước thứ sáu."),
    (DUC, "Tốt. Giờ sang phần ngân sách. Quý này nhóm còn khoảng bốn mươi triệu cho dịch vụ đám mây."),
    (DUC, "Đoạn này em đừng ghi vào biên bản nhé, vì số liệu chưa được phòng tài chính xác nhận."),
    (HA, "Dạ, vậy em chỉ nhắc là cần cân đối lại chi phí gọi dịch vụ ngoài trong tháng này."),
    (HUY, "Em đề xuất đặt giới hạn số phút xử lý mỗi tài khoản để kiểm soát chi phí, giống cách mình đang làm với gói miễn phí."),
    (DUC, "Hợp lý. Anh Huy soạn đề xuất cụ thể và trình bày ở buổi họp tuần sau."),
    (HA, "Về kiểm thử, em cần hai bạn hỗ trợ kiểm thử chấp nhận cho chức năng xuất báo cáo trong tuần cuối của sprint."),
    (DUC, "Anh sẽ xin nhóm hai người. Chị Hà gửi danh sách ca kiểm thử cho anh vào thứ hai."),
    (HA, "Vâng, em gửi vào thứ hai ngày mười hai."),
    (DUC, "Còn ai có vấn đề gì khác không? Nếu không thì mình kết thúc ở đây."),
    (HUY, "Em chỉ lưu ý là máy chủ thử nghiệm sẽ bảo trì vào tối thứ tư, mọi người tránh triển khai vào giờ đó."),
    (DUC, "Cảm ơn Huy. Họp đến đây là hết, cảm ơn cả nhóm."),
]

SUMMARY = {
    "executive_summary": (
        "Nhóm họp lập kế hoạch sprint 12. Nhóm quyết định làm chức năng xuất báo cáo dạng Word trong sprint này "
        "và chuyển PDF sang sprint 13. Hai lỗi đăng nhập được phân công xử lý, trong đó lỗi phiên không tự làm mới "
        "được ưu tiên. Nhóm thống nhất cân đối chi phí dịch vụ ngoài và đề xuất giới hạn số phút xử lý mỗi tài khoản."
    ),
    "key_points": [
        "Khách hàng bắt buộc xuất Word, hạn nghiệm thu là 25/12; PDF chuyển sang sprint 13",
        "Lỗi phiên không tự làm mới khi mở nhiều tab được ưu tiên trước lỗi thông báo bằng tiếng Anh",
        "Đề xuất giới hạn số phút xử lý mỗi tài khoản để kiểm soát chi phí dịch vụ ngoài",
        "Máy chủ thử nghiệm bảo trì tối thứ tư, tránh triển khai vào giờ đó",
    ],
}

ACTION_ITEMS = [
    {"id": "A1", "assignee": HUY, "description": "Sửa lỗi phiên không tự làm mới khi mở nhiều tab", "due": "2026-12-15", "status": "pending", "source": "ai"},
    {"id": "A2", "assignee": HA, "description": "Viết lại thông báo lỗi bằng tiếng Việt và gửi cho Huy", "due": "2026-12-11", "status": "pending", "source": "ai"},
    {"id": "A3", "assignee": HUY, "description": "Soạn đề xuất giới hạn số phút xử lý mỗi tài khoản", "due": "2026-12-18", "status": "pending", "source": "ai"},
    {"id": "A4", "assignee": HA, "description": "Gửi danh sách ca kiểm thử chấp nhận cho Đức", "due": "2026-12-12", "status": "completed", "source": "ai"},
]


def build_segments() -> list[dict[str, object]]:
    """Lay the lines on a timeline of about 3 minutes with natural pauses."""
    segments: list[dict[str, object]] = []
    cursor = 1.2
    for index, (speaker, text) in enumerate(LINES):
        duration = max(2.4, len(text.split()) * 0.42)
        segments.append(
            {"id": f"D-{index + 1:03d}", "speaker": speaker, "start": round(cursor, 2), "end": round(cursor + duration, 2), "text": text}
        )
        cursor += duration + 0.8
    return segments


def command(owner: str, title: str) -> dict[str, object]:
    """Return the ``seed`` command for the eval seed worker."""
    items = [{**item, "description": item["description"]} for item in ACTION_ITEMS]
    return {
        "cmd": "seed",
        "owner": owner,
        "title": title,
        "segments": build_segments(),
        "summary": SUMMARY,
        "action_items": items,
        "index": True,
    }


if __name__ == "__main__":
    owner_email = sys.argv[1] if len(sys.argv) > 1 else "thesis.demo@example.com"
    meeting_title = sys.argv[2] if len(sys.argv) > 2 else "Họp lập kế hoạch sprint 12"
    print(json.dumps(command(owner_email, meeting_title), ensure_ascii=False))
