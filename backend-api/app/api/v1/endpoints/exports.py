from fastapi import APIRouter, Response

from app.api.deps import ExportServiceDep, MeetingForView
from app.services.export.filename import build_export_filename

router = APIRouter(tags=["Exports"])
legacy_router = APIRouter(prefix="/exports", tags=["Exports (deprecated paths)"], deprecated=True)


@router.get("/meetings/{meeting_id}/export-formats", response_model=list[str])
async def list_export_formats(meeting: MeetingForView, service: ExportServiceDep) -> list[str]:
    """List the formats permitted by this meeting owner's plan."""
    return await service.available_formats(meeting)


@router.get("/meetings/{meeting_id}/exports/{format}")
@legacy_router.get("/{meeting_id}/{format}")
async def export_meeting_document(
    format: str, meeting: MeetingForView, service: ExportServiceDep
) -> Response:
    """Export meeting transcript and summary in DOCX, TXT, SRT, VTT, or JSON format."""
    body, content_type, extension = await service.export_meeting(meeting, format)
    filename = build_export_filename(meeting.title, meeting.created_at, extension)
    return Response(
        content=body,
        media_type=content_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
