import uuid

from fastapi import APIRouter

from app.api.deps import (
    AccessPolicy,
    ActorDep,
    MeetingForEdit,
    MeetingForView,
    TranscriptEditorDep,
    TranscriptServiceDep,
    TurnServiceDep,
)
from app.core.errors import ValidationFailedError
from app.domain.enums import PERMISSION_RANK, Permission
from app.models.meeting import MeetingModel
from app.schemas.transcript import (
    BulkRenameSpeakerRequest,
    DeleteSegmentsRequest,
    DeleteSegmentsResponse,
    RenameSpeakerResponse,
    TranscriptSegmentResponse,
    TranscriptSegmentUpdate,
    TranscriptSegmentUpdateResponse,
)
from app.schemas.transcript_ops import (
    ChangeSetDetailResponse,
    ChangeSetResultResponse,
    ChangeSetSummaryResponse,
    DeleteSegments,
    OperationsPreviewRequest,
    OperationsRequest,
    ReassignSpeaker,
    RenameSpeaker,
    SegmentDiffResponse,
    TranscriptDiffResponse,
    UpdateText,
)
from app.services.live.turn_mapping import TurnSpan, assign_turns
from app.services.redaction import mask_snapshot

router = APIRouter(tags=["Transcripts"])
legacy_router = APIRouter(
    prefix="/transcripts", tags=["Transcripts (deprecated paths)"], deprecated=True
)


async def update_one_segment(
    editor: TranscriptEditorDep,
    service: TranscriptServiceDep,
    actor: ActorDep,
    meeting: MeetingModel,
    segment_id: uuid.UUID,
    payload: TranscriptSegmentUpdate,
) -> TranscriptSegmentUpdateResponse:
    """Apply a single-segment edit through the editor and return the stored segment.

    Raises:
        ConflictError: With code ``TRANSCRIPT_REVISION_CONFLICT`` when
            ``expected_revision`` is stale.
    """
    meeting_id = meeting.id
    await service.get_segment(meeting_id, segment_id)
    operations = []
    if payload.content is not None:
        operations.append(UpdateText(segment_id=segment_id, new_text=payload.content))
    if payload.speaker_label is not None or payload.speaker_id is not None:
        operations.append(
            ReassignSpeaker(
                segment_ids=[segment_id],
                new_label=payload.speaker_label,
                new_speaker_id=payload.speaker_id,
            )
        )
    if operations:
        try:
            await editor.apply(
                actor, meeting_id, operations, expected_revision=payload.expected_revision
            )
        except ValidationFailedError as exc:
            if exc.code != "NO_CHANGES":
                raise
    segment = await service.get_segment(meeting_id, segment_id)
    return TranscriptSegmentUpdateResponse.model_validate(
        {
            **TranscriptSegmentResponse.model_validate(segment).model_dump(),
            "transcript_revision": meeting.transcript_revision,
        }
    )


@router.get("/meetings/{meeting_id}/transcript", response_model=list[TranscriptSegmentResponse])
@legacy_router.get("/{meeting_id}", response_model=list[TranscriptSegmentResponse])
async def get_segments(
    meeting: MeetingForView, service: TranscriptServiceDep, turns: TurnServiceDep
) -> list[TranscriptSegmentResponse]:
    """List chronological transcript segments, each tagged with the recording turn it belongs to."""
    segments = await service.get_segments_by_meeting(meeting.id)
    spans = [
        TurnSpan(t.id, t.audio_offset_start, t.audio_offset_end) for t in await turns.list_turns(meeting.id)
    ]
    owners = assign_turns({s.sequence_order: s.start_time for s in segments}, spans) if spans else {}
    return [
        TranscriptSegmentResponse.model_validate(s).model_copy(
            update={"turn_id": owners.get(s.sequence_order)}
        )
        for s in segments
    ]


@router.patch(
    "/meetings/{meeting_id}/transcript/segments/{segment_id}",
    response_model=TranscriptSegmentUpdateResponse,
)
async def update_segment(
    segment_id: uuid.UUID,
    payload: TranscriptSegmentUpdate,
    meeting: MeetingForEdit,
    actor: ActorDep,
    editor: TranscriptEditorDep,
    service: TranscriptServiceDep,
) -> TranscriptSegmentUpdateResponse:
    """Update text or speaker of a transcript segment."""
    return await update_one_segment(editor, service, actor, meeting, segment_id, payload)


@legacy_router.patch("/segments/{segment_id}", response_model=TranscriptSegmentUpdateResponse)
async def update_segment_legacy(
    segment_id: uuid.UUID,
    payload: TranscriptSegmentUpdate,
    actor: ActorDep,
    policy: AccessPolicy,
    editor: TranscriptEditorDep,
    service: TranscriptServiceDep,
) -> TranscriptSegmentUpdateResponse:
    """Deprecated: update a segment without the meeting id in the path."""
    meeting_id = await service.get_segment_meeting_id(segment_id)
    meeting = await policy.require(actor, meeting_id, Permission.EDIT)
    return await update_one_segment(editor, service, actor, meeting, segment_id, payload)


@router.post(
    "/meetings/{meeting_id}/transcript/rename-speaker", response_model=RenameSpeakerResponse
)
@legacy_router.post("/{meeting_id}/rename-speaker", response_model=RenameSpeakerResponse)
async def bulk_rename_speaker(
    payload: BulkRenameSpeakerRequest,
    meeting: MeetingForEdit,
    actor: ActorDep,
    editor: TranscriptEditorDep,
) -> RenameSpeakerResponse:
    """Rename a speaker across all segments in this meeting."""
    operation = RenameSpeaker(
        old_label=payload.old_speaker_label,
        new_label=payload.new_speaker_label,
        speaker_id=payload.speaker_id,
    )
    try:
        result = await editor.apply(
            actor, meeting.id, [operation], expected_revision=payload.expected_revision
        )
        affected = len(result.affected_segment_ids)
    except ValidationFailedError as exc:
        if exc.code != "NO_CHANGES":
            raise
        affected = 0
    return RenameSpeakerResponse(
        affected_segments=affected,
        new_speaker_label=payload.new_speaker_label,
        transcript_revision=meeting.transcript_revision,
    )


@router.post(
    "/meetings/{meeting_id}/transcript/delete-segments", response_model=DeleteSegmentsResponse
)
@legacy_router.post("/{meeting_id}/delete-segments", response_model=DeleteSegmentsResponse)
async def delete_segments(
    payload: DeleteSegmentsRequest,
    meeting: MeetingForEdit,
    actor: ActorDep,
    editor: TranscriptEditorDep,
) -> DeleteSegmentsResponse:
    """Delete multiple transcript segments."""
    result = await editor.apply(
        actor,
        meeting.id,
        [DeleteSegments(segment_ids=payload.segment_ids)],
        expected_revision=payload.expected_revision,
    )
    return DeleteSegmentsResponse(
        deleted_segments=len(result.affected_segment_ids), transcript_revision=result.revision
    )


@router.post(
    "/meetings/{meeting_id}/transcript/operations", response_model=ChangeSetResultResponse
)
async def apply_operations(
    payload: OperationsRequest,
    meeting: MeetingForEdit,
    actor: ActorDep,
    editor: TranscriptEditorDep,
) -> ChangeSetResultResponse:
    """Apply a batch of operations as one change set, optionally guarded by a revision."""
    result = await editor.apply(
        actor, meeting.id, payload.operations, payload.expected_revision, payload.reason
    )
    return result.to_response()


@router.post(
    "/meetings/{meeting_id}/transcript/operations:preview", response_model=TranscriptDiffResponse
)
async def preview_operations(
    payload: OperationsPreviewRequest,
    meeting: MeetingForEdit,
    actor: ActorDep,
    editor: TranscriptEditorDep,
) -> TranscriptDiffResponse:
    """Show what a batch of operations would change without writing anything."""
    return (await editor.preview(actor, meeting.id, payload.operations)).to_response()


@router.get(
    "/meetings/{meeting_id}/transcript/change-sets", response_model=list[ChangeSetSummaryResponse]
)
async def list_change_sets(
    meeting: MeetingForView, actor: ActorDep, editor: TranscriptEditorDep,
    policy: AccessPolicy, service: TranscriptServiceDep,
) -> list[ChangeSetSummaryResponse]:
    """List the transcript edit history, newest first."""
    entries = await editor.list_change_sets(actor, meeting.id)
    granted = await policy.granted_permission(actor, meeting)
    hidden = granted != Permission.MANAGE and bool(
        await editor.historically_redacted_segment_ids(actor, meeting.id)
    )
    return [
        ChangeSetSummaryResponse(
            id=cs.id,
            revision=cs.revision,
            actor_type=cs.actor_type,
            actor_user_id=cs.actor_user_id,
            summary="Lịch sử chỉnh sửa" if hidden else cs.summary,
            reverts_change_set_id=cs.reverts_change_set_id,
            reverted=reverted,
            created_at=cs.created_at,
        )
        for cs, reverted in entries
    ]


def _spans_of(snapshot: dict | None) -> list[list[int]]:
    return list(snapshot.get("redacted_spans", [])) if snapshot else []


def _strip_redaction_targets(operations: list[dict]) -> list[dict]:
    """Drop the phrase and free-text reason of redact operations for readers who cannot see them."""
    return [
        {k: v for k, v in op.items() if k not in ("match_text", "reason")} if op.get("op") == "redact" else op
        for op in operations
    ]


@router.get(
    "/meetings/{meeting_id}/transcript/change-sets/{change_set_id}",
    response_model=ChangeSetDetailResponse,
)
async def get_change_set(
    change_set_id: uuid.UUID,
    meeting: MeetingForView,
    actor: ActorDep,
    editor: TranscriptEditorDep,
    policy: AccessPolicy,
    service: TranscriptServiceDep,
) -> ChangeSetDetailResponse:
    """Show one change set with the before and after of every segment it touched.

    Redacted text is hidden unless the caller has MANAGE access (BR-13).
    """
    cs, reverted = await editor.get_change_set(actor, meeting.id, change_set_id)
    granted = await policy.granted_permission(actor, meeting)
    can_manage = granted is not None and PERMISSION_RANK[granted] >= PERMISSION_RANK[Permission.MANAGE]
    redacted_ids = (
        await editor.historically_redacted_segment_ids(actor, meeting.id) if not can_manage else set()
    )

    def safe_snapshot(snapshot: dict | None, other: dict | None, segment_id: uuid.UUID) -> dict | None:
        if snapshot is None:
            return None
        if segment_id in redacted_ids:
            return {**snapshot, "content": "[đã ẩn]", "redacted_spans": []}
        return mask_snapshot(snapshot, _spans_of(other))

    return ChangeSetDetailResponse(
        id=cs.id,
        revision=cs.revision,
        actor_type=cs.actor_type,
        actor_user_id=cs.actor_user_id,
        summary="Lịch sử chỉnh sửa" if redacted_ids else cs.summary,
        reverts_change_set_id=cs.reverts_change_set_id,
        reverted=reverted,
        created_at=cs.created_at,
        operations=cs.operations if can_manage else (
            [{"op": op.get("op")} for op in cs.operations]
            if redacted_ids else _strip_redaction_targets(cs.operations)
        ),
        changes=[
            SegmentDiffResponse(
                op=c.op,
                segment_id=c.segment_id,
                before=c.before if can_manage else safe_snapshot(c.before, c.after, c.segment_id),
                after=c.after if can_manage else safe_snapshot(c.after, c.before, c.segment_id),
            )
            for c in cs.changes
        ],
    )


@router.post(
    "/meetings/{meeting_id}/transcript/change-sets/{change_set_id}/revert",
    response_model=ChangeSetResultResponse,
)
async def revert_change_set(
    change_set_id: uuid.UUID, meeting: MeetingForEdit, actor: ActorDep, editor: TranscriptEditorDep
) -> ChangeSetResultResponse:
    """Undo a change set by applying its inverse as a new change set."""
    return (await editor.revert(actor, meeting.id, change_set_id)).to_response()
