from app.core.errors import NotFoundError
from app.services.export.templates.base import DocumentTemplate, TemplateInfo


class TemplateRegistry:
    """Lookup of document templates by id, keeping registration order."""

    def __init__(self) -> None:
        self._templates: dict[str, DocumentTemplate] = {}

    def register(self, template: DocumentTemplate) -> None:
        """Register a template under its id.

        Args:
            template: Template to add.
        """
        self._templates[template.info.id] = template

    def get(self, template_id: str) -> DocumentTemplate:
        """Return a template.

        Args:
            template_id: Template identifier.

        Returns:
            The registered template.

        Raises:
            NotFoundError: If the id is unknown.
        """
        template = self._templates.get(template_id)
        if template is None:
            raise NotFoundError(f"Unknown document template '{template_id}'.", code="TEMPLATE_NOT_FOUND")
        return template

    def catalogue(self) -> list[TemplateInfo]:
        """Return the descriptors of every template in registration order."""
        return [template.info for template in self._templates.values()]


def build_default_template_registry() -> TemplateRegistry:
    """Create the registry with the five built-in templates."""
    from app.services.export.templates.action_items_xlsx import ActionItemsXlsxTemplate
    from app.services.export.templates.data_json import DataJsonTemplate
    from app.services.export.templates.minutes_docx import MinutesDocxTemplate
    from app.services.export.templates.notes_markdown import NotesMarkdownTemplate
    from app.services.export.templates.transcript_docx import TranscriptDocxTemplate

    registry = TemplateRegistry()
    for template in (
        MinutesDocxTemplate(),
        TranscriptDocxTemplate(),
        ActionItemsXlsxTemplate(),
        NotesMarkdownTemplate(),
        DataJsonTemplate(),
    ):
        registry.register(template)
    return registry
