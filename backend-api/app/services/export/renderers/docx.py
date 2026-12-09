from docx.document import Document as DocumentType

from app.services.export import docx_theme as theme
from app.services.export.document import MeetingDocument
from app.services.export.minutes import (
    MinutesPlan,
    SectionKind,
    action_due_label,
    action_status_label,
    build_minutes_plan,
)
from app.services.export.timecode import format_timestamp

DOCX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

SPEAKER_WIDTHS = (800, 3000, 5560)
ACTION_WIDTHS = (700, 4260, 1900, 1250, 1250)
TRANSCRIPT_WIDTHS = (1200, 1900, 6260)


class DocxRenderer:
    """Word minutes: header table, speakers, summary, optional key points and tasks, transcript."""

    format = "docx"
    media_type = DOCX_MEDIA_TYPE
    extension = "docx"

    def render(self, doc: MeetingDocument) -> bytes:
        """Render the meeting as a Word document.

        Args:
            doc: Meeting read model.

        Returns:
            The ``.docx`` file content.
        """
        plan = build_minutes_plan(doc)
        document = theme.new_minutes_document(plan.title)
        theme.add_title_block(document, plan.title)
        theme.add_key_value_table(document, plan.meta)
        for section in plan.sections:
            theme.add_section_heading(document, section.heading)
            self._add_section(document, section.kind, plan, doc)
        return theme.to_bytes(document)

    def _add_section(
        self, document: DocumentType, kind: SectionKind, plan: MinutesPlan, doc: MeetingDocument
    ) -> None:
        if kind is SectionKind.SPEAKERS:
            theme.add_data_table(
                document,
                ("STT", "Người phát biểu", "Số lượt phát biểu"),
                [(str(index), s.name, str(s.turns)) for index, s in enumerate(plan.speakers, 1)],
                SPEAKER_WIDTHS,
                center_columns=frozenset({0}),
            )
        elif kind is SectionKind.SUMMARY:
            theme.add_body_text(document, plan.summary)
        elif kind is SectionKind.KEY_POINTS:
            for point in plan.key_points:
                theme.add_bullet(document, point)
        elif kind is SectionKind.ACTION_ITEMS:
            theme.add_data_table(
                document,
                ("STT", "Nhiệm vụ", "Người phụ trách", "Hạn", "Trạng thái"),
                [
                    (
                        str(index),
                        item.description,
                        item.assignee,
                        action_due_label(item),
                        action_status_label(item.status),
                    )
                    for index, item in enumerate(plan.action_items, 1)
                ],
                ACTION_WIDTHS,
                center_columns=frozenset({0, 3, 4}),
            )
        else:
            theme.add_data_table(
                document,
                ("Thời gian", "Người nói", "Nội dung"),
                [
                    (format_timestamp(s.start, ms_separator=".")[:8], s.speaker, s.text)
                    for s in doc.segments
                ],
                TRANSCRIPT_WIDTHS,
                center_columns=frozenset({0}),
                bold_columns=frozenset({1}),
            )
