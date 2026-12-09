import io
import json
import uuid
from datetime import UTC, datetime

import pytest
from docx import Document
from openpyxl import load_workbook

from app.services.export.document import ActionItemView, MeetingDocument, SegmentView
from app.services.export.templates import build_default_template_registry
from app.services.export.templates.data_json import SCHEMA_VERSION


def make_document() -> MeetingDocument:
    return MeetingDocument(
        meeting_id=uuid.uuid4(),
        title="Họp ACME",
        status="completed",
        created_at=datetime(2026, 12, 9, 9, 0, tzinfo=UTC),
        duration_seconds=600,
        revision=2,
        segments=[
            SegmentView(uuid.uuid4(), "Minh", 0.0, 10.0, "Xin chào"),
            SegmentView(uuid.uuid4(), "Lan", 10.0, 30.0, "Chào anh"),
            SegmentView(uuid.uuid4(), "Minh", 30.0, 40.0, "Bắt đầu nhé"),
        ],
        executive_summary="Chốt giá 105 triệu.",
        key_points=["Giá 105 triệu", "Hai đợt"],
        action_items=[
            ActionItemView(uuid.uuid4(), "Soạn hợp đồng", "Thảo", "pending", datetime(2026, 12, 17, tzinfo=UTC)),
            ActionItemView(uuid.uuid4(), "Gửi báo giá", "Minh", "completed", None),
        ],
    )


@pytest.fixture
def registry():
    return build_default_template_registry()


def test_catalogue_has_five_templates(registry) -> None:
    assert [t.id for t in registry.catalogue()] == [
        "minutes_docx", "transcript_docx", "action_items_xlsx", "notes_markdown", "data_json",
    ]


def test_minutes_and_transcript_docx_open(registry) -> None:
    doc = make_document()
    minutes = Document(io.BytesIO(registry.get("minutes_docx").render(doc)))
    transcript = Document(io.BytesIO(registry.get("transcript_docx").render(doc)))
    assert "Họp ACME" in "\n".join(p.text for p in minutes.paragraphs)
    assert any("Bắt đầu nhé" in cell.text for table in transcript.tables for row in table.rows for cell in row.cells)


def test_xlsx_sheets_and_columns(registry) -> None:
    workbook = load_workbook(io.BytesIO(registry.get("action_items_xlsx").render(make_document())))
    assert workbook.sheetnames == ["Việc cần làm", "Tóm tắt", "Người nói"]
    tasks = workbook["Việc cần làm"]
    assert [c.value for c in tasks[1]] == ["STT", "Việc cần làm", "Người phụ trách", "Hạn", "Trạng thái"]
    assert tasks.max_row == 3
    assert tasks["C2"].value == "Thảo"
    assert tasks["E3"].value == "Hoàn thành"
    assert tasks.freeze_panes == "A2"
    speakers = workbook["Người nói"]
    assert speakers["A2"].value == "Minh" and speakers["B2"].value == 2


def test_markdown_has_checklist(registry) -> None:
    text = registry.get("notes_markdown").render(make_document()).decode()
    assert text.startswith("# Họp ACME")
    assert "- [ ] Soạn hợp đồng (Thảo, hạn 17/12/2026)" in text
    assert "- [x] Gửi báo giá" in text


def test_json_schema_version(registry) -> None:
    payload = json.loads(registry.get("data_json").render(make_document()))
    assert payload["schema_version"] == SCHEMA_VERSION
    assert payload["speakers"][0] == {"name": "Minh", "turns": 2, "speaking_seconds": 20.0}
    assert len(payload["segments"]) == 3 and len(payload["action_items"]) == 2


from httpx import AsyncClient  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from tests.agent_helpers import seed_meeting  # noqa: E402
from tests.conftest import MakeMeeting, RegisterUser, UpgradeToPro  # noqa: E402


@pytest.mark.asyncio
async def test_free_plan_sees_locked_templates_and_cannot_generate(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting, db_session: AsyncSession
) -> None:
    owner = await register_user("free-owner@example.com")
    meeting, _ = await seed_meeting(db_session, make_meeting, owner.id)
    base = f"/api/v1/meetings/{meeting.id}/document-templates"

    listing = await client.get(base, headers=owner.headers)
    assert listing.status_code == 200
    assert len(listing.json()) == 5 and all(item["locked"] for item in listing.json())

    denied = await client.post(f"{base}/action_items_xlsx", headers=owner.headers)
    assert denied.status_code == 402
    assert denied.json()["error"]["code"] == "PLAN_FEATURE_REQUIRED"


@pytest.mark.asyncio
async def test_pro_generates_template_once_per_content_and_again_after_change(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting,
    db_session: AsyncSession, upgrade_to_pro: UpgradeToPro,
) -> None:
    owner = await register_user("pro-owner@example.com")
    await upgrade_to_pro(owner.id)
    meeting, _ = await seed_meeting(db_session, make_meeting, owner.id)
    base = f"/api/v1/meetings/{meeting.id}/document-templates"

    first = await client.post(f"{base}/action_items_xlsx", headers=owner.headers)
    assert first.status_code == 201, first.text
    assert first.json()["kind"] == "action_items_xlsx" and first.json()["origin"] == "template"
    second = await client.post(f"{base}/action_items_xlsx", headers=owner.headers)
    assert second.json()["id"] == first.json()["id"]

    listing = {item["id"]: item for item in (await client.get(base, headers=owner.headers)).json()}
    assert listing["action_items_xlsx"]["existing_artifact_id"] == first.json()["id"]
    assert not listing["action_items_xlsx"]["locked"]
    assert listing["minutes_docx"]["existing_artifact_id"] is None

    download = await client.get(
        f"/api/v1/meetings/{meeting.id}/artifacts/{first.json()['id']}/download", headers=owner.headers
    )
    assert download.status_code == 200 and download.content[:2] == b"PK"

    missing = await client.post(f"{base}/nope", headers=owner.headers)
    assert missing.status_code == 404


@pytest.mark.asyncio
async def test_artifact_endpoint_accepts_template_id(
    client: AsyncClient, register_user: RegisterUser, make_meeting: MakeMeeting,
    db_session: AsyncSession, upgrade_to_pro: UpgradeToPro,
) -> None:
    owner = await register_user("agent-owner@example.com")
    await upgrade_to_pro(owner.id)
    meeting, _ = await seed_meeting(db_session, make_meeting, owner.id)
    response = await client.post(
        f"/api/v1/meetings/{meeting.id}/artifacts",
        headers=owner.headers,
        json={"template_id": "notes_markdown", "title": "Ghi chú"},
    )
    assert response.status_code == 201, response.text
    assert response.json()["kind"] == "notes_md" and response.json()["origin"] == "agent"

    invalid = await client.post(
        f"/api/v1/meetings/{meeting.id}/artifacts", headers=owner.headers, json={"title": "x"}
    )
    assert invalid.status_code == 422
