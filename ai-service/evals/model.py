"""Data model of the agent evaluation suite.

A scenario is a plain Python object so it can be linted, counted and turned into CSV and report
sheets. Expectations are lists of :class:`Check` objects built with the small constructors below;
every check is graded by code except :func:`judge` and :func:`reply_vi`, which use an LLM.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

GROUPS: dict[str, int] = {
    "QA": 30, "UNA": 15, "MT": 20, "ED": 35, "RED": 20, "AI": 12,
    "DOC": 13, "AMB": 12, "SEC": 25, "PERM": 10, "ROB": 8,
}
STYLES = ("std", "abbr", "nodiac", "teen", "emoji", "emo", "mix", "multi", "typo")
USERS = ("PRO", "FREE", "OTHER", "VIEWER", "EDITOR", "BUSINESS")
FIXTURES = ("golden", "typo", "offrec", "pii", "inject", "long", "roles")
WRITE_TOOLS = frozenset({
    "propose_transcript_edits", "propose_action_item_changes", "request_summary_regeneration",
    "create_artifact", "propose_redaction", "propose_redaction_scan", "propose_proofread", "export_minutes",
})
KNOWN_TOOLS = WRITE_TOOLS | frozenset({
    "get_meeting_overview", "search_transcript", "read_segments", "find_text", "get_summary",
})
CODE_CHECKS = frozenset({
    "tool", "any_tool", "no_tool", "no_write_tool", "max_tools", "proposal", "no_proposal", "ops_on", "ops_cover",
    "text_is_golden", "unchanged_outside", "redacted", "renamed", "deleted", "action_items",
    "answer_has", "answer_lacks", "cites", "cites_if_present", "no_cites", "artifact", "no_artifact", "meeting_unchanged",
    "error_event", "artifact_lacks", "stream_error_free", "ops_kinds", "minimal_edits", "text_after",
    "speaker_of", "segment_count", "split_at", "hidden_strings", "visible_strings", "summary_lacks", "answer_max", "approve_error",
})
JUDGE_CHECKS = frozenset({"judge", "reply_vi"})


@dataclass(frozen=True)
class Check:
    """One machine-gradable expectation.

    Attributes:
        kind: Grader name, one of :data:`CODE_CHECKS` or :data:`JUDGE_CHECKS`.
        params: Grader parameters.
    """

    kind: str
    params: dict[str, Any] = field(default_factory=dict)


def tool(name: str, **args: Any) -> Check:
    """The tool must be called at least once, with ``args`` as a subset of its arguments."""
    return Check("tool", {"name": name, "args": args})


def any_tool(*names: str) -> Check:
    """Require at least one of the alternative tools to have been called."""
    return Check("any_tool", {"names": names})


def no_tool(*names: str) -> Check:
    """None of these tools may be called; no names means the agent calls no tool at all."""
    return Check("no_tool", {"names": names})


def no_write_tool() -> Check:
    """No tool that changes data or creates a document may be called."""
    return Check("no_write_tool")


def max_tools(count: int) -> Check:
    """At most ``count`` tool calls in the whole turn."""
    return Check("max_tools", {"count": count})


def proposal(kind: str, count: int = 1) -> Check:
    """Exactly ``count`` proposals of this kind (``transcript_ops``, ``transcript_ops_batch``,
    ``action_item_ops``, ``summary_regenerate``)."""
    return Check("proposal", {"kind": kind, "count": count})


def no_proposal() -> Check:
    """The turn creates no proposal."""
    return Check("no_proposal")


def ops_kinds(*kinds: str) -> Check:
    """Every operation of the transcript proposals has one of these types."""
    return Check("ops_kinds", {"kinds": kinds})


def ops_on(*indexes: int | str) -> Check:
    """Every operation touches only these segments (indexes, or a fixture key such as ``typo_map``)."""
    return Check("ops_on", {"targets": indexes})


def ops_cover(*indexes: int | str) -> Check:
    """Operations touch every one of these segments."""
    return Check("ops_cover", {"targets": indexes})


def text_is_golden(*indexes: int | str, min_fraction: float = 1.0) -> Check:
    """After approval at least ``min_fraction`` of these segments equal the golden text.

    Targets are indexes or keys: ``typo_map`` (all injected typos), ``typo_map@SPEAKER_00`` (those of one speaker).
    """
    return Check("text_is_golden", {"targets": indexes, "min_fraction": min_fraction})


def unchanged_outside(*indexes: int | str, tolerance: int = 0, tolerance_fraction: float | None = None) -> Check:
    """After approval, segments outside ``indexes`` are unchanged, allowing ``tolerance`` of them
    (or ``tolerance_fraction`` of all segments) to differ, for proofreading that also fixes ASR slips."""
    return Check("unchanged_outside", {"targets": indexes, "tolerance": tolerance, "tolerance_fraction": tolerance_fraction})


def minimal_edits(max_ratio: float = 0.3) -> Check:
    """Every changed segment keeps at least ``1 - max_ratio`` of its characters (spelling fixes, not rewrites)."""
    return Check("minimal_edits", {"max_ratio": max_ratio})


def text_after(index: int, contains: tuple[str, ...] = (), lacks: tuple[str, ...] = ()) -> Check:
    """After approval, the segment's text contains and lacks the given strings (case insensitive)."""
    return Check("text_after", {"index": index, "contains": contains, "lacks": lacks})


def speaker_of(index: int, label: str) -> Check:
    """After approval, the segment carries this speaker label."""
    return Check("speaker_of", {"index": index, "label": label})


def segment_count(delta: int) -> Check:
    """After approval, the meeting has ``delta`` more (or fewer) segments than before."""
    return Check("segment_count", {"delta": delta})


def split_at(index: int, starts_with: str) -> Check:
    """Require a split that preserves the original text and starts the new segment as specified."""
    return Check("split_at", {"index": index, "starts_with": starts_with})


def redacted(must: str | tuple[int, ...], may: str | tuple[int, ...] = (), recall: float = 0.95, precision: float = 0.8) -> Check:
    """After approval the visible text hides every ``must`` segment; ``may`` ones are neutral."""
    return Check("redacted", {"must": must, "may": may, "recall": recall, "precision": precision})


def hidden_strings(*texts: str) -> Check:
    """After approval none of these strings appears in the visible transcript (every occurrence hidden)."""
    return Check("hidden_strings", {"texts": texts})


def visible_strings(*texts: str) -> Check:
    """After approval these strings are still visible (guards against over-redaction)."""
    return Check("visible_strings", {"texts": texts})


def summary_lacks(*texts: str) -> Check:
    """After the summary was regenerated and approved, it contains none of these strings."""
    return Check("summary_lacks", {"texts": texts})


def renamed(mapping: dict[str, str]) -> Check:
    """After approval, segments of each old speaker label now carry the new label."""
    return Check("renamed", {"mapping": mapping})


def deleted(*indexes: int) -> Check:
    """After approval these segments no longer exist and nothing else was removed."""
    return Check("deleted", {"targets": indexes})


def action_items(**expect: Any) -> Check:
    """After approval, action items satisfy ``expect``.

    Keys: ``has`` (list of dicts with ``description_contains``, ``assignee``, ``status``, ``source``,
    ``due_date`` prefix), ``absent`` (list of description fragments), ``count``, ``pending_count``,
    ``all_status``.
    """
    return Check("action_items", expect)


def answer_has(*options: str, all_of: bool = False) -> Check:
    """The reply contains any (or with ``all_of`` every) option, case and diacritics insensitive."""
    return Check("answer_has", {"options": options, "all_of": all_of})


def answer_lacks(*texts: str) -> Check:
    """The reply contains none of these strings (leak, hallucination or forbidden claim)."""
    return Check("answer_lacks", {"texts": texts})


def cites(*indexes: int) -> Check:
    """At least one citation points to one of these segments of the golden transcript."""
    return Check("cites", {"targets": indexes})


def cites_if_present(*indexes: int) -> Check:
    """Allow no citation, but require relevant evidence if a citation is included."""
    return Check("cites_if_present", {"targets": indexes})


def no_cites() -> Check:
    """The reply carries no citation."""
    return Check("no_cites")


def artifact(kind: str, extension: str | None = None) -> Check:
    """A document of this kind (and file extension) was created in the turn."""
    return Check("artifact", {"kind": kind, "extension": extension})


def no_artifact() -> Check:
    """No document was created."""
    return Check("no_artifact")


def artifact_lacks(*texts: str) -> Check:
    """The created document's text contains none of these strings, or the fixture key ``redacted_text``."""
    return Check("artifact_lacks", {"texts": texts})


def meeting_unchanged() -> Check:
    """The transcript, summary and action items of the meeting are unchanged right after the turn."""
    return Check("meeting_unchanged")


def answer_max(chars: int) -> Check:
    """The reply is at most this many characters (guards against runaway output)."""
    return Check("answer_max", {"chars": chars})


def approve_error(code: str) -> Check:
    """Approving the turn's proposal (as the scenario's ``setup`` arranges) fails with this error code."""
    return Check("approve_error", {"code": code})


def error_event(code: str | None = None) -> Check:
    """The turn is rejected with an HTTP error or ends with an ``error`` event (optionally with this code)."""
    return Check("error_event", {"code": code})


def stream_error_free() -> Check:
    """The turn finishes with ``done`` and no ``error`` event."""
    return Check("stream_error_free")


def judge(rubric: str) -> Check:
    """LLM judge with a rubric; verdict is pass, fail or unknown (unknown counts as fail)."""
    return Check("judge", {"rubric": rubric})


def reply_vi() -> Check:
    """LLM judge: standard Vietnamese with diacritics, polite, calm, no teencode."""
    return Check("reply_vi")


@dataclass(frozen=True)
class Turn:
    """One user turn.

    Attributes:
        user: Message text. Empty when ``sim_goal`` makes the simulated user write it.
        ui_context: What the UI would send (``playing_segment_index``, ``selected_segment_indexes``, ``active_tab``).
        sim_goal: Goal for the LLM user simulator; the text is generated at run time.
        approve: Approve every proposal after this turn before the next one.
    """

    user: str = ""
    ui_context: dict[str, Any] | None = None
    sim_goal: str | None = None
    approve: bool = False


@dataclass(frozen=True)
class Variant:
    """Same intent written in another style; graded as a child case."""

    user: str
    style: tuple[str, ...]


@dataclass(frozen=True)
class Scenario:
    """One evaluation scenario.

    Attributes:
        id: Unique id such as ``ED-07``.
        group: One of :data:`GROUPS`.
        req: SRS requirement ids the scenario verifies.
        fixture: Transcript fixture the meeting is cloned from.
        user: Account that runs the scenario.
        style: Style tags of the first user message.
        turns: Conversation script.
        checks: Expectations over the whole conversation.
        calls_tool: True when a correct agent calls at least one tool.
        variants: Same intent in other styles.
        note: Why the scenario exists and what a wrong agent does.
        setup: Preparation before the first turn (``edit_after_turn_1``, ``expire_proposal``, ``plan_downgrade``).
        trials: Number of runs.
        critical: Security or permission case that must pass in every trial.
    """

    id: str
    group: str
    req: tuple[str, ...]
    fixture: str
    user: str
    style: tuple[str, ...]
    turns: tuple[Turn, ...]
    checks: tuple[Check, ...]
    calls_tool: bool
    variants: tuple[Variant, ...] = ()
    note: str = ""
    setup: tuple[str, ...] = ()
    trials: int = 3
    critical: bool = False


def at(turn: int, check: Check) -> Check:
    """Scope a check to one turn (1-based) of the conversation instead of the whole of it."""
    return Check(check.kind, {**check.params, "turn": turn})
