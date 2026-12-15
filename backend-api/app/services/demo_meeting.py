"""Create an isolated sample meeting for a user to explore."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import MeetingStatus, SummaryStatus
from app.models.meeting import MeetingModel
from app.models.summary import SummaryModel
from app.models.transcript import TranscriptSegmentModel
from app.models.user import UserModel

DEMO_TITLE = "Họp mẫu · Thiết kế đăng nhập"
DEMO_LINES = (
    ("Hà", "Hôm nay mình chốt luồng đăng nhập Google cho bản thử nghiệm."),
    ("Minh", "Minh sẽ hoàn thiện giao diện đăng nhập trước thứ sáu."),
    ("Linh", "Linh sẽ kiểm thử khi không có mạng và khi người dùng từ chối cấp quyền."),
    ("Hà", "Chốt dùng màu xanh đậm cho nút đăng nhập. Tuần sau xem lại kết quả."),
)


async def ensure_demo(db: AsyncSession, user: UserModel) -> MeetingModel:
    """Return the user's existing sample or seed a transcript and a summary."""
    await db.get(UserModel, user.id, with_for_update=True)
    found = await db.scalar(select(MeetingModel).where(
        MeetingModel.created_by == user.id, MeetingModel.is_demo.is_(True),
        MeetingModel.title == DEMO_TITLE, MeetingModel.is_deleted.is_(False),
    ).limit(1))
    if found:
        return found
    meeting = MeetingModel(
        title=DEMO_TITLE, status=MeetingStatus.READY, created_by=user.id,
        host_id=user.id, is_demo=True, duration_seconds=len(DEMO_LINES) * 4,
        summary_status=SummaryStatus.READY, transcript_revision=1,
    )
    db.add(meeting)
    await db.flush()
    for index, (speaker, content) in enumerate(DEMO_LINES, 1):
        db.add(TranscriptSegmentModel(
            meeting_id=meeting.id, speaker_id=speaker, speaker_label=speaker, content=content,
            start_time=(index - 1) * 4, end_time=index * 4, sequence_order=index,
        ))
    db.add(SummaryModel(
        meeting_id=meeting.id, executive_summary="Nhóm chốt luồng đăng nhập Google và phân công kiểm thử.",
        key_points=[{"text": "Minh hoàn thiện giao diện trước thứ sáu.", "segment_order": 2}],
        decisions=[{"text": "Dùng màu xanh đậm cho nút đăng nhập.", "segment_order": 4}],
        chapters=[{"title": "Thiết kế và kiểm thử", "start": 0, "segment_order": 1}],
        suggested_tags=["thiết kế"],
    ))
    await db.flush()
    return meeting
