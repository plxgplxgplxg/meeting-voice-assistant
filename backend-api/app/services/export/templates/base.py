from dataclasses import dataclass
from typing import Protocol

from app.services.export.document import MeetingDocument


@dataclass(frozen=True, slots=True)
class TemplateInfo:
    """Catalogue entry of a document template.

    Attributes:
        id: Stable template identifier.
        title: Vietnamese display name.
        description: One-line description shown on the template card.
        format: Short format label such as ``DOCX``.
        extension: File extension without the dot.
        media_type: MIME type of the generated file.
        artifact_kind: ``MeetingArtifactModel.kind`` the generated file is stored under.
    """

    id: str
    title: str
    description: str
    format: str
    extension: str
    media_type: str
    artifact_kind: str


class DocumentTemplate(Protocol):
    """A hardcoded document layout rendered from the shared meeting read model.

    Adding a template means adding a class and registering it; no existing code changes.
    """

    info: TemplateInfo

    def render(self, doc: MeetingDocument) -> bytes:
        """Render the meeting with this layout.

        Args:
            doc: Meeting read model.

        Returns:
            File content.
        """
        ...
