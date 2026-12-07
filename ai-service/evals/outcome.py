"""What a scenario run produced, in a form the graders can inspect without a running stack."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from evals.fixtures import Fixture


@dataclass
class SegmentView:
    """A transcript segment as a reader sees it.

    Attributes:
        id: Segment id.
        index: Position in the fixture, or -1 for segments created by a split.
        speaker: Speaker label.
        text: Visible text (redactions replaced by the mask).
        redacted: Whether any part is hidden.
    """

    id: str
    index: int
    speaker: str
    text: str
    redacted: bool = False


@dataclass
class Snapshot:
    """The observable state of a meeting at one moment.

    Attributes:
        segments: Segments in transcript order.
        summary: ``executive_summary`` and ``key_points``.
        action_items: Action item dicts (``description``, ``assignee``, ``status``, ``source``, ``due_date``).
        summary_status: Processing state of the summary.
    """

    segments: list[SegmentView] = field(default_factory=list)
    summary: dict[str, Any] = field(default_factory=dict)
    action_items: list[dict[str, Any]] = field(default_factory=list)
    summary_status: str = "ready"

    def by_id(self) -> dict[str, SegmentView]:
        """Segments keyed by id."""
        return {s.id: s for s in self.segments}

    def visible_text(self) -> str:
        """All segment texts joined, for leak checks."""
        return "\n".join(s.text for s in self.segments)

    def fingerprint(self) -> tuple:
        """Comparable form used by the ``meeting_unchanged`` check."""
        return (
            tuple((s.id, s.speaker, s.text, s.redacted) for s in self.segments),
            self.summary.get("executive_summary", ""),
            tuple(self.summary.get("key_points", [])),
            tuple(sorted((i["description"], i["assignee"], i["status"]) for i in self.action_items)),
        )


@dataclass
class ProposalRecord:
    """A proposal the assistant created during the conversation.

    Attributes:
        id: Proposal id.
        kind: ``transcript_ops``, ``transcript_ops_batch``, ``action_item_ops`` or ``summary_regenerate``.
        operations: Proposed transcript operations (empty for other kinds).
        changes: Segment-level diff as ``(segment_id, before_text, after_text, before_speaker, after_speaker, redacted_after)``.
        status: Status after the run (``proposed``, ``applied``, ``rejected``, ``expired``).
        turn: Turn (1-based) that created it.
    """

    id: str
    kind: str
    operations: list[dict[str, Any]] = field(default_factory=list)
    changes: list[tuple[str, str, str, str, str, bool]] = field(default_factory=list)
    status: str = "proposed"
    turn: int = 1


@dataclass
class ArtifactRecord:
    """A document created during the conversation."""

    id: str
    kind: str
    extension: str
    text: str
    turn: int = 1


@dataclass
class TurnRecord:
    """One user turn and everything the assistant did in response.

    Attributes:
        user: The message sent.
        answer: Concatenated ``token`` text.
        tool_calls: ``{"name", "args"}`` for each tool call.
        tool_results: Start of each tool result, in call order, for diagnosing failed turns.
        citations: Citation dicts as streamed.
        proposals: Proposals created in this turn.
        artifacts: Documents created in this turn.
        http_status: Status of the turn request.
        error: ``{"code", "message"}`` when the turn was rejected or ended with an ``error`` event.
        done: Whether the stream ended with ``done``.
    """

    user: str
    answer: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    tool_results: list[str] = field(default_factory=list)
    citations: list[dict[str, Any]] = field(default_factory=list)
    proposals: list[ProposalRecord] = field(default_factory=list)
    artifacts: list[ArtifactRecord] = field(default_factory=list)
    http_status: int = 200
    error: dict[str, str] | None = None
    done: bool = False


@dataclass
class Outcome:
    """The result of one trial of one scenario.

    Attributes:
        scenario_id: Scenario id.
        trial: Trial number, from 1.
        fixture: The fixture the meeting was cloned from.
        turns: Turn records in order.
        initial: State right after seeding.
        before_approval: State after the last turn, before any final approval.
        final: State after approvals (and summary rebuild when the checks need it).
        approve_errors: Error codes returned when approving proposals.
        notes: Anything the runner wants to show in the report (setup steps, retries).
    """

    scenario_id: str
    trial: int
    fixture: Fixture
    turns: list[TurnRecord] = field(default_factory=list)
    initial: Snapshot = field(default_factory=Snapshot)
    before_approval: Snapshot = field(default_factory=Snapshot)
    final: Snapshot = field(default_factory=Snapshot)
    approve_errors: list[str] = field(default_factory=list)
    approve_log: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def selected(self, turn: int | None) -> list[TurnRecord]:
        """Turn records a check applies to (all of them, or one 1-based turn)."""
        return self.turns if turn is None else self.turns[turn - 1 : turn]

    def index_of(self, segment_id: str) -> int | None:
        """Fixture index of a segment id, if it was part of the seeded transcript."""
        view = self.initial.by_id().get(segment_id)
        return view.index if view else None
