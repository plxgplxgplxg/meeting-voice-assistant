from app.services.export import docx_theme as theme
from app.services.export.document import MeetingDocument
from app.services.export.minutes import build_minutes_plan
from app.services.export.renderers.docx import DOCX_MEDIA_TYPE, TRANSCRIPT_WIDTHS
from app.services.export.templates.base import TemplateInfo
from app.services.export.timecode import format_timestamp

TRANSCRIPT_LABEL = "BẢN GHI ĐẦY ĐỦ"
EMPTY_TRANSCRIPT = "Bản ghi chưa có nội dung phiên âm."


class TranscriptDocxTemplate:
    """Word transcript: info header followed by one row per turn."""

    info = TemplateInfo(
        id="transcript_docx",
        title="Bản ghi đầy đủ",
        description="Thông tin cuộc họp và toàn bộ lời nói theo từng lượt.",
        format="DOCX",
        extension="docx",
        media_type=DOCX_MEDIA_TYPE,
        artifact_kind="transcript_docx",
    )

    def render(self, doc: MeetingDocument) -> bytes:
        """Render the transcript layout."""
        plan = build_minutes_plan(doc)
        document = theme.new_minutes_document(plan.title)
        theme.add_title_block(document, plan.title, label=TRANSCRIPT_LABEL)
        theme.add_key_value_table(document, plan.meta)
        theme.add_section_heading(document, "I. PHIÊN ÂM THEO NGƯỜI NÓI")
        if not doc.segments:
            theme.add_body_text(document, EMPTY_TRANSCRIPT)
        else:
            theme.add_data_table(
                document,
                ("Thời gian", "Người nói", "Nội dung"),
                [(format_timestamp(s.start, ms_separator=".")[:8], s.speaker, s.text) for s in doc.segments],
                TRANSCRIPT_WIDTHS,
                center_columns=frozenset({0}),
                bold_columns=frozenset({1}),
            )
        return theme.to_bytes(document)
