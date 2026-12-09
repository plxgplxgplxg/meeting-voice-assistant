import json

from app.services.export.document import MeetingDocument
from app.services.export.templates.base import TemplateInfo

SCHEMA_VERSION = "1.0"


class DataJsonTemplate:
    """Versioned structured JSON for integrations, with per-speaker statistics."""

    info = TemplateInfo(
        id="data_json",
        title="Dữ liệu có cấu trúc",
        description="JSON có phiên bản schema, dùng để tích hợp hệ thống khác.",
        format="JSON",
        extension="json",
        media_type="application/json",
        artifact_kind="json_export",
    )

    def render(self, doc: MeetingDocument) -> bytes:
        """Render the meeting as structured JSON."""
        speaker_seconds: dict[str, float] = {}
        speaker_turns: dict[str, int] = {}
        for segment in doc.segments:
            speaker_seconds[segment.speaker] = speaker_seconds.get(segment.speaker, 0.0) + max(
                segment.end - segment.start, 0.0
            )
            speaker_turns[segment.speaker] = speaker_turns.get(segment.speaker, 0) + 1
        payload = {
            "schema_version": SCHEMA_VERSION,
            "meeting": {
                "id": str(doc.meeting_id),
                "title": doc.title,
                "status": doc.status,
                "created_at": doc.created_at.isoformat(),
                "duration_seconds": doc.duration_seconds,
                "transcript_revision": doc.revision,
            },
            "speakers": [
                {"name": name, "turns": speaker_turns[name], "speaking_seconds": round(seconds, 2)}
                for name, seconds in speaker_seconds.items()
            ],
            "summary": {"executive_summary": doc.executive_summary, "key_points": doc.key_points},
            "action_items": [
                {
                    "id": str(item.id),
                    "description": item.description,
                    "assignee": item.assignee,
                    "status": item.status,
                    "due_date": item.due_date.isoformat() if item.due_date else None,
                }
                for item in doc.action_items
            ],
            "segments": [
                {"id": str(s.id), "speaker": s.speaker, "start": s.start, "end": s.end, "text": s.text}
                for s in doc.segments
            ],
        }
        return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
