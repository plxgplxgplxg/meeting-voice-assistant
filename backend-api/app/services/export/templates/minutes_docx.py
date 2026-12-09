from app.services.export.document import MeetingDocument
from app.services.export.renderers.docx import DOCX_MEDIA_TYPE, DocxRenderer
from app.services.export.templates.base import TemplateInfo


class MinutesDocxTemplate:
    """Full Word minutes: info, speakers, summary, key points, tasks and transcript."""

    info = TemplateInfo(
        id="minutes_docx",
        title="Biên bản cuộc họp",
        description="Thông tin, người nói, tóm tắt, ý chính, việc cần làm và phiên âm.",
        format="DOCX",
        extension="docx",
        media_type=DOCX_MEDIA_TYPE,
        artifact_kind="minutes_docx",
    )

    def __init__(self) -> None:
        self._renderer = DocxRenderer()

    def render(self, doc: MeetingDocument) -> bytes:
        """Render the standard minutes layout."""
        return self._renderer.render(doc)
