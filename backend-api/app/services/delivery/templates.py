"""Email texts for task delivery and the post-meeting recap."""

from datetime import datetime
from zoneinfo import ZoneInfo

from app.services.delivery.ports import TaskDelivery
from app.services.mailer import OutgoingEmail

DISPLAY_ZONE = ZoneInfo("Asia/Ho_Chi_Minh")


def format_due(due: datetime | None) -> str:
    """Human readable deadline in Vietnam time, or a dash when there is none."""
    if due is None:
        return "chưa đặt hạn"
    return due.astimezone(DISPLAY_ZONE).strftime("%H:%M %d/%m/%Y")


def compose_task_email(task: TaskDelivery, action: str) -> OutgoingEmail:
    """Build the email telling a person about a task.

    Args:
        task: Task being announced.
        action: ``assigned``, ``updated`` or ``cancelled``.

    Returns:
        The email addressed to the assignee.

    Raises:
        ValueError: If ``action`` is unknown.
    """
    headline = {
        "assigned": f"{task.organizer_name} giao cho bạn một việc",
        "updated": f"{task.organizer_name} vừa cập nhật việc của bạn",
        "cancelled": f"Việc sau không còn giao cho bạn: {task.organizer_name} đã thu hồi",
    }.get(action)
    if headline is None:
        raise ValueError(f"Unknown task email action: {action}")
    prefix = {"assigned": "Việc mới", "updated": "Cập nhật việc", "cancelled": "Thu hồi việc"}[action]
    text = (
        f"{headline}.\n\n"
        f"Việc: {task.description}\n"
        f"Hạn: {format_due(task.due_date)}\n"
        f"Từ cuộc họp: {task.meeting_title}\n"
        f"Chi tiết: {task.meeting_url}"
    )
    return OutgoingEmail(
        to=task.assignee_email,
        subject=f"[{prefix}] {task.description[:80]}",
        text=text,
        kind="task",
    )
