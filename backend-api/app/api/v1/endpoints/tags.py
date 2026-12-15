import uuid

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.deps import CurrentUser, MeetingForEdit, SummaryServiceDep, TagServiceDep
from app.core.errors import ValidationFailedError
from app.schemas.meeting import TagRef
from app.services.tag_service import slugify

router = APIRouter(tags=["Tags"])


class TagName(BaseModel):
    """A user-facing tag label."""

    label: str = Field(min_length=1, max_length=80)


class TagCreate(TagName):
    """A tag with its optional project scope."""

    project_id: uuid.UUID | None = None


class MeetingTags(BaseModel):
    """Complete tag selection for a meeting."""

    tag_ids: list[uuid.UUID] = Field(max_length=10)


@router.get("/tags", response_model=list[TagRef])
async def list_tags(user: CurrentUser, service: TagServiceDep) -> list[TagRef]:
    """List tags available to the caller."""
    tags = await service.list_visible(user.id, await service.project_ids(user.id))
    return [TagRef.model_validate(tag) for tag in tags]


@router.post("/tags", response_model=TagRef, status_code=201)
async def create_tag(body: TagCreate, user: CurrentUser, service: TagServiceDep) -> TagRef:
    """Create a workspace or project tag."""
    return TagRef.model_validate(await service.create(user.id, body.label, body.project_id))


@router.patch("/tags/{tag_id}", response_model=TagRef)
async def rename_tag(
    tag_id: uuid.UUID, body: TagName, user: CurrentUser, service: TagServiceDep
) -> TagRef:
    """Rename a tag owned by the caller."""
    return TagRef.model_validate(await service.rename(tag_id, user.id, body.label))


@router.delete("/tags/{tag_id}", status_code=204)
async def delete_tag(tag_id: uuid.UUID, user: CurrentUser, service: TagServiceDep) -> None:
    """Delete a tag owned by the caller."""
    await service.remove(tag_id, user.id)


@router.put("/meetings/{meeting_id}/tags", response_model=list[TagRef])
async def replace_tags(
    meeting: MeetingForEdit,
    body: MeetingTags,
    user: CurrentUser,
    service: TagServiceDep,
) -> list[TagRef]:
    """Replace the meeting's tags within the caller's scope."""
    return [
        TagRef.model_validate(tag)
        for tag in await service.replace_visible(meeting, user.id, body.tag_ids)
    ]


@router.post("/meetings/{meeting_id}/tags:apply-suggested", response_model=list[TagRef])
async def apply_suggested_tags(
    meeting: MeetingForEdit, user: CurrentUser, service: TagServiceDep, summaries: SummaryServiceDep
) -> list[TagRef]:
    """Attach the latest summary's suggestions while retaining manually added tags."""
    summary = await summaries.get_summary(meeting.id)
    if summary is None:
        raise ValidationFailedError("Summary is not ready.", code="SUMMARY_NOT_READY")
    existing = (await service.for_meetings([meeting.id])).get(meeting.id, [])
    names = {tag.name for tag in existing}
    labels = []
    for label in summary.suggested_tags or []:
        try:
            slug = slugify(label)
        except ValidationFailedError:
            continue
        if slug not in names:
            labels.append(label)
            names.add(slug)
    additions = await service.ensure(user.id, labels[: max(0, 10 - len(existing))])
    await service.add_to_meeting(meeting, additions, source="ai")
    return [TagRef.model_validate(tag) for tag in [*existing, *additions]]
