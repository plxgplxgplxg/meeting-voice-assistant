from app.services.export.document import MeetingDocument
from app.services.export.minutes import (
    DOCUMENT_TITLE,
    MinutesPlan,
    SectionKind,
    action_due_label,
    action_status_label,
    build_minutes_plan,
)
from app.services.export.timecode import format_timestamp

RULE = "=" * 60
SUBRULE = "-" * 40


class TxtRenderer:
    """Plain-text minutes that mirror the sections of the Word export."""

    format = "txt"
    media_type = "text/plain; charset=utf-8"
    extension = "txt"

    def render(self, doc: MeetingDocument) -> bytes:
        """Render the meeting as UTF-8 text.

        Args:
            doc: Meeting read model.

        Returns:
            The text file content.
        """
        plan = build_minutes_plan(doc)
        lines = [DOCUMENT_TITLE, plan.title, RULE]
        lines.extend(f"{label}: {value}" for label, value in plan.meta)
        for section in plan.sections:
            lines.extend(["", section.heading, SUBRULE])
            lines.extend(self._section_lines(section.kind, plan, doc))
        return "\n".join(lines).encode("utf-8")

    def _section_lines(
        self, kind: SectionKind, plan: MinutesPlan, doc: MeetingDocument
    ) -> list[str]:
        if kind is SectionKind.SPEAKERS:
            return [
                f"{index}. {speaker.name}: {speaker.turns} lượt"
                for index, speaker in enumerate(plan.speakers, 1)
            ]
        if kind is SectionKind.SUMMARY:
            return [plan.summary]
        if kind is SectionKind.KEY_POINTS:
            return [f"- {point}" for point in plan.key_points]
        if kind is SectionKind.ACTION_ITEMS:
            return [
                f"{index}. [{'x' if item.status == 'completed' else ' '}] {item.description} "
                f"(Phụ trách: {item.assignee}; hạn: {action_due_label(item)}; "
                f"{action_status_label(item.status)})"
                for index, item in enumerate(plan.action_items, 1)
            ]
        return [
            f"[{format_timestamp(s.start, ms_separator='.')[:8]}] {s.speaker}: {s.text}"
            for s in doc.segments
        ]
