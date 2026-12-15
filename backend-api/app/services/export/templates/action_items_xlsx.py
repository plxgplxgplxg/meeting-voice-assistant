import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.worksheet import Worksheet

from app.services.export.document import MeetingDocument
from app.services.export.minutes import (
    EMPTY_SUMMARY_TEXT,
    action_status_label,
    count_speakers,
    format_duration,
)
from app.services.export.templates.base import TemplateInfo

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
HEADER_FILL = PatternFill("solid", fgColor="1F3864")
HEADER_FONT = Font(bold=True, color="FFFFFF")
WRAP = Alignment(wrap_text=True, vertical="top")
DATE_FORMAT = "dd/mm/yyyy"


def _style_header(sheet: Worksheet, widths: tuple[int, ...]) -> None:
    for cell in sheet[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    for index, width in enumerate(widths):
        sheet.column_dimensions[chr(ord("A") + index)].width = width
    sheet.freeze_panes = "A2"


class ActionItemsXlsxTemplate:
    """Excel workbook: action items, summary and speaker statistics."""

    info = TemplateInfo(
        id="action_items_xlsx",
        title="Bảng việc cần làm",
        description="Excel gồm việc cần làm có bộ lọc, tóm tắt và thống kê người nói.",
        format="XLSX",
        extension="xlsx",
        media_type=XLSX_MEDIA_TYPE,
        artifact_kind="action_items_xlsx",
    )

    def render(self, doc: MeetingDocument) -> bytes:
        """Render the workbook.

        Args:
            doc: Meeting read model.

        Returns:
            The ``.xlsx`` file content.
        """
        workbook = Workbook()
        self._tasks_sheet(workbook.active, doc)
        self._summary_sheet(workbook.create_sheet("Tóm tắt"), doc)
        self._speakers_sheet(workbook.create_sheet("Người nói"), doc)
        stream = io.BytesIO()
        workbook.save(stream)
        return stream.getvalue()

    @staticmethod
    def _tasks_sheet(sheet: Worksheet, doc: MeetingDocument) -> None:
        sheet.title = "Việc cần làm"
        sheet.append(["STT", "Việc cần làm", "Người phụ trách", "Hạn", "Trạng thái"])
        for index, item in enumerate(doc.action_items, 1):
            due = item.due_date.date() if item.due_date else None
            sheet.append([index, item.description, item.assignee, due, action_status_label(item.status)])
            sheet.cell(row=index + 1, column=4).number_format = DATE_FORMAT
            for cell in sheet[index + 1]:
                cell.alignment = WRAP
        _style_header(sheet, (6, 60, 22, 14, 16))
        sheet.auto_filter.ref = f"A1:E{max(len(doc.action_items), 1) + 1}"

    @staticmethod
    def _summary_sheet(sheet: Worksheet, doc: MeetingDocument) -> None:
        sheet.append(["Mục", "Nội dung"])
        sheet.append(["Tiêu đề", doc.title])
        sheet.append(["Ngày tạo", doc.created_at.strftime("%d/%m/%Y %H:%M")])
        sheet.append(["Thời lượng", format_duration(doc.duration_seconds)])
        sheet.append(["Tóm tắt", (doc.executive_summary or "").strip() or EMPTY_SUMMARY_TEXT])
        for number, point in enumerate((str(p).strip() for p in doc.key_points if p), 1):
            sheet.append([f"Ý chính {number}", point])
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = WRAP
        _style_header(sheet, (18, 90))

    @staticmethod
    def _speakers_sheet(sheet: Worksheet, doc: MeetingDocument) -> None:
        sheet.append(["Người nói", "Số lượt", "Thời lượng nói (giây)", "Tỉ lệ"])
        seconds: dict[str, float] = {}
        for segment in doc.segments:
            seconds[segment.speaker] = seconds.get(segment.speaker, 0.0) + max(
                segment.end - segment.start, 0.0
            )
        total = sum(seconds.values()) or 1.0
        for stat in count_speakers(doc):
            share = seconds[stat.name] / total
            sheet.append([stat.name, stat.turns, round(seconds[stat.name], 1), share])
            sheet.cell(row=sheet.max_row, column=4).number_format = "0.0%"
        _style_header(sheet, (26, 12, 24, 10))
