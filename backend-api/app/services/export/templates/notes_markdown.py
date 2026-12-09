from app.services.export.document import MeetingDocument
from app.services.export.minutes import (
    EMPTY_SUMMARY_TEXT,
    action_due_label,
    build_minutes_plan,
)
from app.services.export.templates.base import TemplateInfo


class NotesMarkdownTemplate:
    """Markdown notes ready to paste into Notion, Confluence or Jira."""

    info = TemplateInfo(
        id="notes_markdown",
        title="Ghi chú Markdown",
        description="Tiêu đề, tóm tắt, ý chính và checklist việc cần làm để dán vào Notion/Jira.",
        format="MD",
        extension="md",
        media_type="text/markdown; charset=utf-8",
        artifact_kind="notes_md",
    )

    def render(self, doc: MeetingDocument) -> bytes:
        """Render the notes layout."""
        plan = build_minutes_plan(doc)
        lines = [f"# {plan.title}", ""]
        lines += [f"- **{label}:** {value}" for label, value in plan.meta]
        lines += ["", "## Tóm tắt", "", plan.summary or EMPTY_SUMMARY_TEXT]
        if plan.key_points:
            lines += ["", "## Ý chính", ""]
            lines += [f"- {point}" for point in plan.key_points]
        if plan.action_items:
            lines += ["", "## Việc cần làm", ""]
            for item in plan.action_items:
                mark = "x" if item.status == "completed" else " "
                lines.append(f"- [{mark}] {item.description} ({item.assignee}, hạn {action_due_label(item)})")
        return ("\n".join(lines) + "\n").encode("utf-8")
