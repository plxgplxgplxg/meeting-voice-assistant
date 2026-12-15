import uuid
from datetime import timedelta
from typing import Any

from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import utc_now
from app.core.errors import ConflictError, NotFoundError, PermissionDeniedError, ValidationFailedError
from app.domain.actor import Actor
from app.domain.enums import PERMISSION_RANK, MeetingStatus, Permission
from app.models.agent import AgentActionModel, AgentConversationModel
from app.models.meeting import MeetingModel
from app.models.transcript_revision import TranscriptChangeSetModel
from app.models.user import UserModel
from app.schemas.action_item_ops import ActionItemOperation
from app.schemas.agent import MAX_BATCH_OPERATIONS, AgentActionResponse, ApproveRequest, ProposalRequest
from app.schemas.transcript_ops import MAX_OPERATIONS, SegmentDiffResponse, TranscriptOperation
from app.services.access_policy import MeetingAccessPolicy
from app.services.assistant.meeting_proposals import MEETING_KINDS, MeetingProposals
from app.services.assistant.task_reminders import reminders
from app.services.billing.quota_service import QuotaService
from app.services.meeting_lifecycle_service import MeetingLifecycleService
from app.services.processing.commands import ProcessingCommands
from app.services.processing.outbox import OutboxService
from app.services.redaction import mask_snapshot
from app.services.summary_service import SummaryService
from app.services.transcript_editor import TranscriptEditor

PROPOSAL_TTL = timedelta(minutes=30)
BATCH_PROPOSAL_TTL = timedelta(hours=24)
PREVIEW_PAGE_SIZE = 50
TRANSCRIPT_KINDS = ("transcript_ops", "transcript_ops_batch")
SPEAKER_LABEL_OPS = frozenset({"rename_speaker", "reassign_speaker"})
TEXT_ONLY_OPS = frozenset({"update_text", "replace_text", "redact", "unredact"})
TRANSCRIPT_OPERATIONS = TypeAdapter(list[TranscriptOperation])
ACTION_ITEM_OPERATIONS = TypeAdapter(list[ActionItemOperation])


class AgentActionService:
    """Stores the assistant's proposals and applies them only after the user approves.

    The model never writes: tools create proposals here, and approval runs the same
    command layer the UI uses, with the approving user's own permissions. Proposals
    expire after 30 minutes or once the transcript moves past their base revision.
    """

    def __init__(
        self,
        session: AsyncSession,
        policy: MeetingAccessPolicy,
        editor: TranscriptEditor,
        summaries: SummaryService,
        commands: ProcessingCommands,
        quota: QuotaService,
    ) -> None:
        """Initialize the service.

        Args:
            session: Active SQLAlchemy session.
            policy: Authorization seam.
            editor: Transcript command layer.
            summaries: Action item operations.
            commands: Summary regeneration.
            quota: Plan gating for agent write tools.
        """
        self.session = session
        self.policy = policy
        self.editor = editor
        self.summaries = summaries
        self.commands = commands
        self.quota = quota

    async def response_for_user(
        self, user: UserModel, meeting: MeetingModel, action: AgentActionModel
    ) -> AgentActionResponse:
        """Hide stale proposal contents that may predate a transcript redaction.

        Args:
            user: User receiving the proposal.
            meeting: Authorized recording containing the proposal.
            action: Stored proposal to serialize.

        Returns:
            A proposal response appropriate for the user's permission.
        """
        response = AgentActionResponse.model_validate(action)
        if action.base_revision >= meeting.transcript_revision:
            return response
        actor = Actor(user_id=user.id)
        permission = await self.policy.granted_permission(actor, meeting)
        if permission is not None and PERMISSION_RANK[permission] >= PERMISSION_RANK[Permission.MANAGE]:
            return response
        if await self.editor.historically_redacted_segment_ids(actor, meeting.id):
            return response.model_copy(update={"payload": {}, "preview": {}, "result": None})
        return response

    async def propose(
        self,
        actor: Actor,
        conversation_id: uuid.UUID,
        meeting_id: uuid.UUID,
        request: ProposalRequest,
    ) -> AgentActionModel:
        """Validate a change, compute its preview, and store it as ``proposed``.

        Args:
            actor: The delegated agent identity (acts as the user).
            conversation_id: Conversation the proposal belongs to.
            meeting_id: Meeting the change targets.
            request: The proposed change and the revision it is based on.

        Returns:
            The stored proposal.

        Raises:
            PermissionDeniedError: If the user cannot edit the meeting.
            QuotaExceededError: If the user's plan excludes agent tools.
            ConflictError: If the transcript moved past ``base_revision``.
            ValidationFailedError: If the operations are missing or invalid.
        """
        meeting = await self.policy.require(actor, meeting_id, Permission.EDIT)
        assert actor.user_id is not None
        await self.quota.assert_agent_allowed(actor.user_id)

        payload: dict[str, Any]
        if request.kind in TRANSCRIPT_KINDS:
            if not request.operations:
                raise ValidationFailedError("operations are required.", code="VALIDATION_FAILED")
            limit = MAX_OPERATIONS if request.kind == "transcript_ops" else MAX_BATCH_OPERATIONS
            if len(request.operations) > limit:
                raise ValidationFailedError(
                    f"A {request.kind} proposal holds at most {limit} operations.",
                    code="TOO_MANY_OPERATIONS",
                )
            if meeting.transcript_revision != request.base_revision and not await self._can_rebase(
                meeting, request.base_revision, [op.op for op in request.operations]
            ):
                raise ConflictError(
                    f"The transcript is now at revision {meeting.transcript_revision}.",
                    code="TRANSCRIPT_REVISION_CONFLICT",
                )
            target = await self._merge_target(request, conversation_id, meeting)
            if target is not None:
                combined = [
                    *TRANSCRIPT_OPERATIONS.validate_python(target.payload["operations"]),
                    *request.operations,
                ]
                if len(combined) <= MAX_OPERATIONS:
                    return await self._extend(target, actor, meeting_id, combined)
            diff = await self.editor.preview(actor, meeting_id, request.operations)
            payload = {"operations": [op.model_dump(mode="json") for op in request.operations]}
            if request.kind == "transcript_ops":
                preview = diff.to_response().model_dump(mode="json")
            else:
                changed = sum(1 for change in diff.changes if not change.order_only)
                preview = {
                    "summary": diff.summary,
                    "operations": len(request.operations),
                    "segments_changed": changed,
                    "page_size": PREVIEW_PAGE_SIZE,
                    "pages": max(1, -(-changed // PREVIEW_PAGE_SIZE)),
                }
        elif request.kind == "action_item_ops":
            if not request.action_item_operations:
                raise ValidationFailedError(
                    "action_item_operations are required.", code="VALIDATION_FAILED"
                )
            changes = await self.summaries.preview_action_item_operations(
                meeting_id, request.action_item_operations
            )
            payload = {
                "action_item_operations": [
                    op.model_dump(mode="json") for op in request.action_item_operations
                ]
            }
            preview = {"changes": changes}
        elif request.kind in MEETING_KINDS:
            if request.data is None:
                raise ValidationFailedError("Proposal data is required.", code="PROPOSAL_DATA_REQUIRED")
            preview = await MeetingProposals(self.session, self.policy).preview(
                actor, meeting, request.kind, request.data
            )
            payload = request.data.model_dump(mode="json")
            if request.kind == "meeting_create":
                payload["when_hint"] = preview["when_hint"]
            if request.kind == "meeting_create":
                payload["when_hint"] = preview["when_hint"]
        else:
            if meeting.status != MeetingStatus.READY:
                raise ConflictError(
                    "The meeting must finish processing first.", code="INVALID_MEETING_STATE"
                )
            payload, preview = {}, {"summary_status_after": "pending"}

        if request.unchecked_ranges and request.kind in TRANSCRIPT_KINDS:
            preview = {
                **preview,
                "unchecked_ranges": [item.model_dump(mode="json") for item in request.unchecked_ranges],
            }
        action = AgentActionModel(
            conversation_id=conversation_id,
            meeting_id=meeting_id,
            user_id=actor.user_id,
            kind=request.kind,
            payload=payload,
            preview=preview,
            base_revision=meeting.transcript_revision,
            status="proposed",
        )
        self.session.add(action)
        await self.session.flush()
        return action

    async def propose_reminder(
        self, user: UserModel, conversation: AgentConversationModel, item_ids: list[uuid.UUID]
    ) -> AgentActionModel:
        """Preview one email per eligible assignee without placing messages in the outbox."""
        await self.quota.assert_agent_allowed(user.id)
        recipients = await reminders(self.policy, conversation, item_ids)
        action = AgentActionModel(
            conversation_id=conversation.id,
            user_id=user.id,
            meeting_id=None,
            kind="email_remind",
            status="proposed",
            base_revision=0,
            payload={"item_ids": [str(value) for value in item_ids]},
            preview={
                "recipients": list(recipients),
                "tasks": [item for tasks in recipients.values() for item in tasks],
            },
        )
        self.session.add(action)
        await self.session.flush()
        return action

    async def decide_reminder(
        self, user: UserModel, action_id: uuid.UUID, *, approve: bool
    ) -> AgentActionModel:
        """Approve or discard an owned reminder, rechecking current visibility and actionability."""
        action = await self.session.get(AgentActionModel, action_id, with_for_update=True)
        if action is None or action.user_id != user.id or action.kind != "email_remind":
            raise NotFoundError("Proposal not found.", code="PROPOSAL_NOT_FOUND")
        if action.status != "proposed":
            raise ConflictError("This proposal was already decided.", code="ALREADY_DECIDED")
        if approve and utc_now() - action.created_at > PROPOSAL_TTL:
            raise ConflictError("This proposal expired.", code="PROPOSAL_EXPIRED")
        if approve:
            conversation = await self.session.get(AgentConversationModel, action.conversation_id)
            if conversation is None or conversation.deleted_at is not None:
                raise NotFoundError("Conversation not found.", code="CONVERSATION_NOT_FOUND")
            current = await reminders(
                self.policy,
                conversation,
                [uuid.UUID(value) for value in action.payload["item_ids"]],
            )
            previous = action.preview
            if sorted(previous["recipients"]) != sorted(current) or sorted(
                previous["tasks"], key=lambda item: item["id"]
            ) != sorted(
                (item for items in current.values() for item in items), key=lambda item: item["id"]
            ):
                raise ConflictError("Tasks changed. Review a new proposal.", code="PROPOSAL_STALE")
            outbox = OutboxService(self.session)
            for email, items in current.items():
                lines = [
                    f"- {item['description']} ({item['meeting_title']})\n  {item['url']}" for item in items
                ]
                await outbox.enqueue(
                    "send_assistant_email",
                    [str(action.id), email, "Nhắc việc từ VoiceAssistant", "\n".join(lines)],
                )
            action.result = {"queued": len(current)}
        action.status = "applied" if approve else "rejected"
        action.decided_at = utc_now()
        await self.session.flush()
        return action

    async def approve(
        self,
        user: UserModel,
        meeting_id: uuid.UUID,
        action_id: uuid.UUID,
        edits: ApproveRequest | None = None,
        lifecycle: MeetingLifecycleService | None = None,
    ) -> AgentActionModel:
        """Apply a proposal on behalf of the user who owns it.

        The change runs through ``TranscriptEditor`` (or the matching command) with
        ``actor_type=agent`` in the history and the revision the proposal was based on,
        so a stale proposal fails with a conflict instead of overwriting newer edits.

        Args:
            user: Approving user; must own the proposal.
            meeting_id: Meeting of the proposal.
            action_id: Proposal to apply.
            edits: Optional edited operations replacing the proposed ones.

        Returns:
            The proposal with status ``applied`` and its result.

        Raises:
            PermissionDeniedError: If the user cannot edit the meeting or does not own the proposal.
            ConflictError: If the proposal was already decided, expired, or is stale.
        """
        meeting = await self.policy.require(Actor(user_id=user.id), meeting_id, Permission.EDIT)
        action = await self._load_owned(user, meeting_id, action_id, lock=True)
        if action.status != "proposed":
            raise ConflictError("This proposal was already decided.", code="ALREADY_DECIDED")
        expected_revision = await self._reject_if_outdated(action, meeting)

        agent_actor = Actor(user_id=user.id, via="agent")
        result: dict[str, Any]
        if action.kind in TRANSCRIPT_KINDS:
            operations = (
                edits.operations
                if edits and edits.operations
                else TRANSCRIPT_OPERATIONS.validate_python(action.payload["operations"])
            )
            if edits and edits.operation_indexes is not None:
                wanted = set(edits.operation_indexes)
                if not wanted or max(wanted) >= len(operations) or min(wanted) < 0:
                    raise ValidationFailedError(
                        "operation_indexes must point into the proposed operations.",
                        code="VALIDATION_FAILED",
                    )
                operations = [op for position, op in enumerate(operations) if position in wanted]
            applied = await self.editor.apply(
                agent_actor,
                meeting_id,
                operations,
                expected_revision=expected_revision,
                reason="approved assistant proposal",
                agent_run_id=action.conversation_id,
            )
            action.change_set_id = applied.change_set_id
            result = {
                "revision": applied.revision,
                "affected_segment_ids": [str(i) for i in applied.affected_segment_ids],
            }
        elif action.kind == "action_item_ops":
            item_operations = (
                edits.action_item_operations
                if edits and edits.action_item_operations
                else ACTION_ITEM_OPERATIONS.validate_python(action.payload["action_item_operations"])
            )
            result = {
                "changes": await self.summaries.apply_action_item_operations(meeting_id, item_operations)
            }
        elif action.kind in MEETING_KINDS:
            result = await MeetingProposals(self.session, self.policy).apply(
                action, meeting, user, lifecycle
            )
        else:
            await self.commands.request_summary_regeneration(meeting)
            result = {"summary_status": meeting.summary_status}

        action.status = "applied"
        action.result = result
        action.decided_at = utc_now()
        await self.session.flush()
        return action

    async def reject(
        self, user: UserModel, meeting_id: uuid.UUID, action_id: uuid.UUID
    ) -> AgentActionModel:
        """Discard a proposal without applying it.

        Raises:
            PermissionDeniedError: If the user does not own the proposal or cannot view the meeting.
            ConflictError: If it was already decided.
        """
        await self.policy.require(Actor(user_id=user.id), meeting_id, Permission.VIEW)
        action = await self._load_owned(user, meeting_id, action_id, lock=True)
        if action.status != "proposed":
            raise ConflictError("This proposal was already decided.", code="ALREADY_DECIDED")
        action.status = "rejected"
        action.decided_at = utc_now()
        await self.session.flush()
        return action

    async def preview_page(
        self, user: UserModel, meeting_id: uuid.UUID, action_id: uuid.UUID, page: int
    ) -> dict[str, Any]:
        """One page of the diff of a transcript proposal, computed against the current transcript.

        Args:
            user: Owner of the proposal.
            meeting_id: Meeting of the proposal.
            action_id: Proposal to preview.
            page: Zero-based page number.

        Returns:
            ``{"page", "pages", "total", "changes"}`` with up to 50 changes; redacted text is
            hidden unless the user has MANAGE access.

        Raises:
            NotFoundError: If the proposal is not a transcript proposal of this meeting.
            PermissionDeniedError: If the user does not own it.
            ValidationFailedError: If the page is out of range.
        """
        actor = Actor(user_id=user.id)
        meeting = await self.policy.require(actor, meeting_id, Permission.VIEW)
        action = await self._load_owned(user, meeting_id, action_id)
        if action.kind not in TRANSCRIPT_KINDS:
            raise NotFoundError("This proposal has no transcript diff.", code="PROPOSAL_NOT_FOUND")
        operations = TRANSCRIPT_OPERATIONS.validate_python(action.payload["operations"])
        diff = await self.editor.preview(actor, meeting_id, operations)
        changes = [c for c in diff.to_response().changes if not c.order_only]
        pages = max(1, -(-len(changes) // PREVIEW_PAGE_SIZE))
        if not 0 <= page < pages:
            raise ValidationFailedError("Page out of range.", code="VALIDATION_FAILED")
        granted = await self.policy.granted_permission(actor, meeting)
        can_manage = granted is not None and PERMISSION_RANK[granted] >= PERMISSION_RANK[Permission.MANAGE]
        window = changes[page * PREVIEW_PAGE_SIZE : (page + 1) * PREVIEW_PAGE_SIZE]
        return {
            "page": page,
            "pages": pages,
            "total": len(changes),
            "changes": [
                SegmentDiffResponse(
                    op=c.op,
                    segment_id=c.segment_id,
                    before=c.before,
                    after=c.after if can_manage else mask_snapshot(c.after),
                ).model_dump(mode="json")
                for c in window
            ],
        }

    async def list_for_user(
        self, user: UserModel, meeting_id: uuid.UUID, status: str | None = None
    ) -> list[AgentActionModel]:
        """List the user's own proposals for a meeting, newest first."""
        await self.policy.require(Actor(user_id=user.id), meeting_id, Permission.VIEW)
        query = select(AgentActionModel).where(
            AgentActionModel.meeting_id == meeting_id, AgentActionModel.user_id == user.id
        )
        if status:
            query = query.where(AgentActionModel.status == status)
        result = await self.session.scalars(query.order_by(AgentActionModel.created_at.desc()))
        return list(result.all())

    async def get_in_conversation(
        self, action_id: uuid.UUID, conversation_id: uuid.UUID
    ) -> AgentActionModel | None:
        """Return a proposal only if it belongs to the given conversation."""
        return await self.session.scalar(
            select(AgentActionModel).where(
                AgentActionModel.id == action_id,
                AgentActionModel.conversation_id == conversation_id,
            )
        )

    async def _load_owned(
        self, user: UserModel, meeting_id: uuid.UUID, action_id: uuid.UUID, *, lock: bool = False
    ) -> AgentActionModel:
        statement = select(AgentActionModel).where(
            AgentActionModel.id == action_id, AgentActionModel.meeting_id == meeting_id
        )
        if lock:
            statement = statement.with_for_update().execution_options(populate_existing=True)
        action = await self.session.scalar(statement)
        if action is None:
            raise NotFoundError("Proposal not found.", code="PROPOSAL_NOT_FOUND")
        if action.user_id != user.id:
            raise PermissionDeniedError(
                "Only the user the assistant worked for can decide this proposal.",
                code="PROPOSAL_FORBIDDEN",
            )
        return action

    async def _merge_target(
        self, request: ProposalRequest, conversation_id: uuid.UUID, meeting: MeetingModel
    ) -> AgentActionModel | None:
        """Return the pending proposal a new one should be folded into, if the request names one."""
        if request.merge_into is None or request.kind != "transcript_ops":
            return None
        target = await self.session.scalar(
            select(AgentActionModel)
            .where(
                AgentActionModel.id == request.merge_into,
                AgentActionModel.conversation_id == conversation_id,
                AgentActionModel.meeting_id == meeting.id,
                AgentActionModel.kind == "transcript_ops",
                AgentActionModel.status == "proposed",
                AgentActionModel.base_revision == meeting.transcript_revision,
            )
            .with_for_update()
        )
        return target

    async def _extend(
        self,
        action: AgentActionModel,
        actor: Actor,
        meeting_id: uuid.UUID,
        operations: list[Any],
    ) -> AgentActionModel:
        """Replace a pending proposal's operations with a longer list and recompute its preview."""
        diff = await self.editor.preview(actor, meeting_id, operations)
        action.payload = {"operations": [op.model_dump(mode="json") for op in operations]}
        action.preview = diff.to_response().model_dump(mode="json")
        await self.session.flush()
        return action

    async def _can_rebase(
        self, meeting: MeetingModel, base_revision: int, operation_names: list[str]
    ) -> bool:
        """Tell whether text edits made at ``base_revision`` still hold on the current transcript.

        Renaming or reassigning speakers does not touch what was said, so a text-only proposal
        survives them; any other intervening change could have rewritten the same segments.

        Args:
            meeting: The meeting at its current revision.
            base_revision: Revision the proposal was computed from.
            operation_names: ``op`` names of the proposed operations.

        Returns:
            True when every proposed operation is text-only and every change since
            ``base_revision`` only touched speaker labels.
        """
        if base_revision > meeting.transcript_revision or not operation_names:
            return False
        if not set(operation_names) <= TEXT_ONLY_OPS:
            return False
        since = await self.session.scalars(
            select(TranscriptChangeSetModel.operations).where(
                TranscriptChangeSetModel.meeting_id == meeting.id,
                TranscriptChangeSetModel.revision > base_revision,
            )
        )
        changes = [operations for operations in since]
        if len(changes) != meeting.transcript_revision - base_revision:
            return False
        return all(
            operation.get("op") in SPEAKER_LABEL_OPS for operations in changes for operation in operations
        )

    async def _reject_if_outdated(self, action: AgentActionModel, meeting: MeetingModel) -> int:
        """Fail the request and expire the proposal when it is too old or stale.

        Returns:
            The transcript revision the proposal applies against: its own base revision, or the
            current one when only speaker labels changed in between.
        """
        ttl = BATCH_PROPOSAL_TTL if action.kind == "transcript_ops_batch" else PROPOSAL_TTL
        too_old = utc_now() - action.created_at > ttl
        stale = action.kind in MEETING_KINDS and meeting.transcript_revision != action.base_revision
        if action.kind in TRANSCRIPT_KINDS and meeting.transcript_revision != action.base_revision:
            names = [op.get("op", "") for op in action.payload.get("operations", [])]
            stale = not await self._can_rebase(meeting, action.base_revision, names)
        if not (too_old or stale):
            return meeting.transcript_revision if action.kind in TRANSCRIPT_KINDS else action.base_revision
        action.status = "expired"
        action.decided_at = utc_now()
        await self.session.flush()
        raise ConflictError(
            "The proposal expired or the transcript changed since it was made. Ask again.",
            code="PROPOSAL_STALE" if stale else "PROPOSAL_EXPIRED",
            commit_changes=True,
        )


async def conversation_owned_by(
    session: AsyncSession, conversation_id: uuid.UUID, user_id: uuid.UUID, meeting_id: uuid.UUID
) -> AgentConversationModel | None:
    """Return the conversation only when it belongs to this user and meeting."""
    return await session.scalar(
        select(AgentConversationModel).where(
            AgentConversationModel.id == conversation_id,
            AgentConversationModel.user_id == user_id,
            AgentConversationModel.meeting_id == meeting_id,
        )
    )
