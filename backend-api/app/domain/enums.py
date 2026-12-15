from enum import StrEnum


class Permission(StrEnum):
    """Capability a caller needs on a meeting.

    ``MANAGE`` covers deletion and share-link management.
    """

    VIEW = "view"
    EDIT = "edit"
    MANAGE = "manage"


PERMISSION_RANK: dict[Permission, int] = {
    Permission.VIEW: 1,
    Permission.EDIT: 2,
    Permission.MANAGE: 3,
}


class ProjectRole(StrEnum):
    """Role of a user inside a project workspace."""

    OWNER = "owner"
    EDITOR = "editor"
    VIEWER = "viewer"


class SharePermission(StrEnum):
    """Access level granted by a meeting share link."""

    VIEWER = "viewer"
    EDITOR = "editor"


class OrderStatus(StrEnum):
    """Lifecycle state of a payment order."""

    PENDING = "pending"
    COMPLETED = "completed"
    EXPIRED = "expired"
    FAILED = "failed"


class SubscriptionStatus(StrEnum):
    """Lifecycle state of a subscription row."""

    ACTIVE = "active"
    EXPIRED = "expired"
    REPLACED = "replaced"
    CANCELLED = "cancelled"


class WebhookEventStatus(StrEnum):
    """Processing outcome recorded for each SePay webhook event."""

    PENDING = "pending"
    PROCESSED = "processed"
    IGNORED = "ignored"
    DUPLICATE = "duplicate"
    PARTIAL_AMOUNT = "partial_amount"
    EXPIRED_ORDER = "expired_order"


class SummaryStatus(StrEnum):
    """State of the generated summary for a meeting."""

    NONE = "none"
    PENDING = "pending"
    READY = "ready"
    STALE = "stale"
    FAILED = "failed"


class MeetingStatus(StrEnum):
    """Processing state of a meeting."""

    DRAFT = "draft"
    RECORDING = "recording"
    UPLOADED = "uploaded"
    TRANSCRIBING = "transcribing"
    SUMMARIZING = "summarizing"
    INDEXING = "indexing"
    READY = "ready"
    FAILED = "failed"


class IndexStatus(StrEnum):
    """State of the retrieval index for a meeting."""

    NONE = "none"
    PENDING = "pending"
    READY = "ready"
    STALE = "stale"
    FAILED = "failed"


class JobKind(StrEnum):
    """Kind of background processing job."""

    TRANSCRIBE = "transcribe"
    SUMMARIZE = "summarize"
    INDEX = "index"
    AGENT_ARTIFACT = "agent_artifact"
    DRAFT_TRANSCRIBE = "draft_transcribe"


class JobStatus(StrEnum):
    """Lifecycle state of a processing job."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class LiveSessionStatus(StrEnum):
    """State of a live recording session."""

    ACTIVE = "active"
    INTERRUPTED = "interrupted"
    FINALIZED = "finalized"
    ABANDONED = "abandoned"


class MeetingPhase(StrEnum):
    """User-facing phase of a meeting, derived from its status and schedule (never stored)."""

    DRAFT = "draft"
    SCHEDULED = "scheduled"
    LIVE = "live"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ParticipantRole(StrEnum):
    """Role of a person inside one meeting."""

    HOST = "host"
    MEMBER = "member"
    VIEWER = "viewer"


class ParticipantStatus(StrEnum):
    """Attendance state of a meeting participant."""

    INVITED = "invited"
    REQUESTED = "requested"
    JOINED = "joined"
    LEFT = "left"
    DECLINED = "declined"


class TurnEndReason(StrEnum):
    """Why a recording turn was closed."""

    PASSED = "passed"
    STOPPED = "stopped"
    REVOKED = "revoked"
    MEETING_ENDED = "meeting_ended"
    TIMEOUT = "timeout"


class TurnRequestStatus(StrEnum):
    """State of a request to take the recording turn."""

    PENDING = "pending"
    GRANTED = "granted"
    DECLINED = "declined"
    CANCELLED = "cancelled"


class ReviewState(StrEnum):
    """Review state of an action item before it is sent to its assignee."""

    SUGGESTED = "suggested"
    APPROVED = "approved"
    DISMISSED = "dismissed"


class DeliveryProvider(StrEnum):
    """Channel an action item is delivered through."""

    EMAIL = "email"
    GCAL = "gcal"
    JIRA = "jira"


class DeliveryStatus(StrEnum):
    """State of one delivery of an action item."""

    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    CANCELLED = "cancelled"
