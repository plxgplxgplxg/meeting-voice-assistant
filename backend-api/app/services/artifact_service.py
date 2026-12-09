import hashlib
import uuid
from dataclasses import dataclass
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ConflictError, NotFoundError, ValidationFailedError
from app.models.agent import MeetingArtifactModel
from app.models.billing import PlanConfigModel
from app.models.meeting import MeetingModel
from app.models.transcript import TranscriptSegmentModel
from app.models.transcript_revision import TranscriptChangeSetModel, TranscriptSegmentChangeModel
from app.schemas.agent import ArtifactCreateRequest
from app.services.billing.plan_service import PlanService
from app.services.billing.subscription_service import SubscriptionService
from app.services.export.document import MeetingDocument, MeetingDocumentLoader
from app.services.export.markdown_docx import markdown_to_docx
from app.services.export.registry import ExportRegistry, build_default_registry
from app.services.export.renderers.docx import DOCX_MEDIA_TYPE
from app.services.export.templates import TemplateInfo, TemplateRegistry, build_default_template_registry
from app.services.storage_service import StorageService

ArtifactKind = Literal[
    "minutes_docx", "minutes_txt", "email_draft", "srt", "vtt", "json_export", "custom_md",
    "transcript_docx", "action_items_xlsx", "notes_md",
]
TEMPLATES_FEATURE = "document_templates"
RENDERED_FORMATS: dict[str, str] = {"srt": "srt", "minutes_txt": "txt", "vtt": "vtt", "json_export": "json"}
MAX_MARKDOWN_CHARS = 200_000
MARKDOWN_MEDIA_TYPE = "text/markdown; charset=utf-8"


@dataclass(frozen=True, slots=True)
class TemplateListing:
    """A template as offered to one meeting.

    Attributes:
        info: Catalogue entry.
        locked: True when the meeting owner's plan excludes document templates.
        existing_artifact_id: Artifact already generated from the current content, if any.
    """

    info: TemplateInfo
    locked: bool
    existing_artifact_id: uuid.UUID | None


def document_fingerprint(doc: MeetingDocument) -> str:
    """Hash the content a template renders, so unchanged content reuses the earlier file.

    Args:
        doc: Meeting read model.

    Returns:
        Hex SHA-256 of the document's content.
    """
    return hashlib.sha256(repr(doc).encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class RenderedArtifact:
    """File content produced for an artifact."""

    data: bytes
    media_type: str
    extension: str


class ArtifactService:
    """Generates and stores derived files (minutes, email drafts, subtitles) for a meeting.

    Artifacts are derived data: creating one needs VIEW access, deleting one needs MANAGE.
    Callers authorize before calling.
    """

    def __init__(
        self,
        session: AsyncSession,
        storage: StorageService,
        loader: MeetingDocumentLoader | None = None,
        registry: ExportRegistry | None = None,
        templates: TemplateRegistry | None = None,
        plan_service: PlanService | None = None,
        subscription_service: SubscriptionService | None = None,
    ) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            storage: Object storage for the generated files.
            loader: Builds the meeting read model.
            registry: Renderers used for subtitle and default minutes output.
            templates: Hardcoded document templates.
            plan_service: Plan gating collaborator.
            subscription_service: Resolves the plan of the meeting owner.
        """
        self.session = session
        self.storage = storage
        self.loader = loader or MeetingDocumentLoader(session)
        self.registry = registry or build_default_registry()
        self.templates = templates or build_default_template_registry()
        self.plan_service = plan_service or PlanService(session)
        self.subscription_service = subscription_service or SubscriptionService(session)

    async def create_from_request(
        self, meeting: MeetingModel, created_by: uuid.UUID | None, payload: ArtifactCreateRequest
    ) -> MeetingArtifactModel:
        """Create an artifact from an API or agent request.

        Args:
            meeting: Meeting already authorized for viewing.
            created_by: User the artifact is created for.
            payload: Request with either a ``template_id`` or a ``kind``.

        Returns:
            The stored (or reused) artifact record.
        """
        if payload.template_id:
            return await self.create_from_template(meeting, created_by, payload.template_id, origin="agent")
        assert payload.kind is not None
        return await self.create(meeting, created_by, payload.kind, payload.title, payload.content_markdown)

    async def list_templates(self, meeting: MeetingModel) -> list[TemplateListing]:
        """List templates with their lock state and any file already generated from current content.

        Args:
            meeting: Meeting already authorized for viewing.

        Returns:
            One listing per template, in catalogue order.
        """
        locked = not await self._templates_allowed(meeting)
        fingerprint = document_fingerprint(await self.loader.load(meeting))
        existing = {
            a.template_id: a.id
            for a in await self.session.scalars(
                select(MeetingArtifactModel)
                .where(
                    MeetingArtifactModel.meeting_id == meeting.id,
                    MeetingArtifactModel.template_id.is_not(None),
                    MeetingArtifactModel.source_hash == fingerprint,
                )
                .order_by(MeetingArtifactModel.created_at)
            )
        }
        return [TemplateListing(info, locked, existing.get(info.id)) for info in self.templates.catalogue()]

    async def create_from_template(
        self, meeting: MeetingModel, created_by: uuid.UUID | None, template_id: str, origin: str = "template"
    ) -> MeetingArtifactModel:
        """Render a built-in template and store it, reusing the file when the content is unchanged.

        Args:
            meeting: Meeting already authorized for viewing.
            created_by: User the artifact is created for.
            template_id: Registered template identifier.
            origin: ``template`` for the gallery, ``agent`` when the assistant requested it.

        Returns:
            The stored or previously generated artifact.

        Raises:
            NotFoundError: If the template id is unknown.
            QuotaExceededError: With code ``PLAN_FEATURE_REQUIRED`` when the owner's plan excludes templates.
        """
        template = self.templates.get(template_id)
        if not await self._templates_allowed(meeting):
            self.plan_service.assert_feature(await self._owner_plan(meeting), TEMPLATES_FEATURE)
        document = await self.loader.load(meeting)
        fingerprint = document_fingerprint(document)
        existing = await self.session.scalar(
            select(MeetingArtifactModel)
            .where(
                MeetingArtifactModel.meeting_id == meeting.id,
                MeetingArtifactModel.template_id == template_id,
                MeetingArtifactModel.source_hash == fingerprint,
            )
            .order_by(MeetingArtifactModel.created_at.desc())
            .limit(1)
        )
        if existing is not None:
            return existing

        info = template.info
        artifact_id = uuid.uuid4()
        storage_key = f"artifacts/{meeting.id}/{artifact_id}.{info.extension}"
        size = await self.storage.save_bytes(storage_key, template.render(document))
        artifact = MeetingArtifactModel(
            id=artifact_id,
            meeting_id=meeting.id,
            created_by=created_by,
            kind=info.artifact_kind,
            title=info.title,
            storage_key=storage_key,
            mime_type=info.media_type,
            size_bytes=size,
            source_revision=meeting.transcript_revision,
            origin=origin,
            template_id=template_id,
            source_hash=fingerprint,
        )
        self.session.add(artifact)
        await self.session.flush()
        return artifact

    async def _owner_plan(self, meeting: MeetingModel) -> PlanConfigModel:
        if meeting.created_by is not None:
            return (await self.subscription_service.get_current(meeting.created_by)).plan
        free_plan = await self.plan_service.get_plan_by_slug("free")
        if free_plan is None:
            raise ValidationFailedError("Free plan is not configured.", code="PLAN_NOT_CONFIGURED")
        return free_plan

    async def _templates_allowed(self, meeting: MeetingModel) -> bool:
        return bool((await self._owner_plan(meeting)).features.get(TEMPLATES_FEATURE))

    async def create(
        self,
        meeting: MeetingModel,
        created_by: uuid.UUID | None,
        kind: ArtifactKind,
        title: str,
        content_markdown: str | None = None,
        agent_action_id: uuid.UUID | None = None,
    ) -> MeetingArtifactModel:
        """Render and store an artifact.

        Args:
            meeting: Meeting already authorized for viewing.
            created_by: User the artifact is created for.
            kind: ``minutes_docx``, ``email_draft``, ``srt`` or ``custom_md``.
            title: Display title.
            content_markdown: Body for markdown-based kinds. ``minutes_docx`` without a
                body uses the standard minutes layout.
            agent_action_id: Proposal that led to the artifact, if any.

        Returns:
            The stored artifact record.

        Raises:
            ValidationFailedError: If required content is missing or too large.
        """
        if content_markdown is not None and len(content_markdown) > MAX_MARKDOWN_CHARS:
            raise ValidationFailedError("The document is too large.", code="ARTIFACT_TOO_LARGE")
        rendered = await self._render(meeting, kind, title, content_markdown)

        artifact_id = uuid.uuid4()
        storage_key = f"artifacts/{meeting.id}/{artifact_id}.{rendered.extension}"
        size = await self.storage.save_bytes(storage_key, rendered.data)
        artifact = MeetingArtifactModel(
            id=artifact_id,
            meeting_id=meeting.id,
            created_by=created_by,
            kind=kind,
            title=title.strip(),
            storage_key=storage_key,
            mime_type=rendered.media_type,
            size_bytes=size,
            source_revision=meeting.transcript_revision,
            agent_action_id=agent_action_id,
        )
        self.session.add(artifact)
        await self.session.flush()
        return artifact

    async def list(self, meeting_id: uuid.UUID) -> list[MeetingArtifactModel]:
        """List a meeting's artifacts, newest first."""
        result = await self.session.scalars(
            select(MeetingArtifactModel)
            .where(MeetingArtifactModel.meeting_id == meeting_id)
            .order_by(MeetingArtifactModel.created_at.desc())
        )
        return list(result.all())

    async def get(self, meeting_id: uuid.UUID, artifact_id: uuid.UUID) -> MeetingArtifactModel:
        """Return one artifact of a meeting.

        Raises:
            NotFoundError: If it does not exist in this meeting.
        """
        artifact = await self.session.scalar(
            select(MeetingArtifactModel).where(
                MeetingArtifactModel.id == artifact_id,
                MeetingArtifactModel.meeting_id == meeting_id,
            )
        )
        if artifact is None:
            raise NotFoundError("Artifact not found.", code="ARTIFACT_NOT_FOUND")
        return artifact

    async def assert_download_safe(self, meeting: MeetingModel, artifact: MeetingArtifactModel) -> None:
        """Prevent older generated files from exposing content subsequently redacted.

        Args:
            meeting: Authorized meeting containing the artifact.
            artifact: Artifact to download.

        Raises:
            ConflictError: If a redacted transcript has changed since the artifact was created.
        """
        if artifact.source_revision >= meeting.transcript_revision:
            return
        segments = await self.session.scalars(
            select(TranscriptSegmentModel).where(TranscriptSegmentModel.meeting_id == meeting.id)
        )
        currently_redacted = any(segment.redacted_spans for segment in segments)
        changes = await self.session.execute(
            select(TranscriptSegmentChangeModel.before, TranscriptSegmentChangeModel.after)
            .join(TranscriptChangeSetModel)
            .where(
                TranscriptChangeSetModel.meeting_id == meeting.id,
                TranscriptChangeSetModel.revision > artifact.source_revision,
            )
        )
        redacted_since_creation = any(
            (before or {}).get("redacted_spans") or (after or {}).get("redacted_spans")
            for before, after in changes
        )
        if currently_redacted or redacted_since_creation:
            raise ConflictError(
                "This document predates a redaction. Generate it again before downloading.",
                code="ARTIFACT_REDACTION_STALE",
            )

    async def delete(self, artifact: MeetingArtifactModel) -> None:
        """Delete the artifact record and its stored file."""
        await self.storage.delete(artifact.storage_key)
        await self.session.delete(artifact)
        await self.session.flush()

    async def _render(
        self, meeting: MeetingModel, kind: ArtifactKind, title: str, content_markdown: str | None
    ) -> RenderedArtifact:
        if kind in RENDERED_FORMATS:
            document = await self.loader.load(meeting)
            renderer = self.registry.get(RENDERED_FORMATS[kind])
            return RenderedArtifact(renderer.render(document), renderer.media_type, renderer.extension)

        if kind == "minutes_docx":
            if content_markdown:
                return RenderedArtifact(
                    markdown_to_docx(title, content_markdown), DOCX_MEDIA_TYPE, "docx"
                )
            document = await self.loader.load(meeting)
            renderer = self.registry.get("docx")
            return RenderedArtifact(renderer.render(document), renderer.media_type, "docx")

        if not content_markdown or not content_markdown.strip():
            raise ValidationFailedError(
                f"'{kind}' needs content_markdown.", code="ARTIFACT_CONTENT_REQUIRED"
            )
        return RenderedArtifact(content_markdown.encode("utf-8"), MARKDOWN_MEDIA_TYPE, "md")
