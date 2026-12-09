import io
import re
from collections.abc import Sequence

from docx import Document
from docx.document import Document as DocumentType
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.oxml.table import CT_Row
from docx.shared import Pt, RGBColor, Twips
from docx.styles.style import BaseStyle
from docx.table import Table, _Cell
from docx.text.paragraph import Paragraph

from app.services.export.minutes import DOCUMENT_TITLE

FONT_NAME = "Times New Roman"
NAVY = "1F3864"
MUTED_TEXT = "595959"
LABEL_FILL = "E7ECF4"
ZEBRA_FILL = "F5F7FA"
BORDER_COLOR = "8C8C8C"

PAGE_WIDTH = Twips(11906)
PAGE_HEIGHT = Twips(16838)
SIDE_MARGIN = Twips(1273)
VERTICAL_MARGIN = Twips(1304)
HEADER_DISTANCE = Twips(708)
CONTENT_WIDTH = 9360
BODY_LINE_SPACING = 340 / 240
BULLET_INDENT = Twips(360)
MAX_HEADER_TITLE_LENGTH = 80

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def clean_text(text: str) -> str:
    """Drop control characters that cannot be stored in a Word XML part."""
    return _CONTROL_CHARS.sub("", text)


def _rgb(hex_color: str) -> RGBColor:
    return RGBColor.from_string(hex_color)


def _style_font(
    style: BaseStyle, size_pt: float, *, bold: bool | None = None, color: str | None = None
) -> None:
    """Set a style's font to Times New Roman, replacing any theme font reference."""
    style.font.size = Pt(size_pt)
    style.font.bold = bold
    if color:
        style.font.color.rgb = _rgb(color)
    run_properties = style.element.get_or_add_rPr()
    for existing in run_properties.findall(qn("w:rFonts")):
        run_properties.remove(existing)
    fonts = OxmlElement("w:rFonts")
    for attribute in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        fonts.set(qn(attribute), FONT_NAME)
    run_properties.insert(0, fonts)


def _configure_styles(document: DocumentType) -> None:
    styles = document.styles
    normal = styles["Normal"]
    _style_font(normal, 12)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = 1.0

    title_style = styles["Title"]
    _style_font(title_style, 18, bold=True, color=NAVY)
    title_properties = title_style.element.get_or_add_pPr()
    for border in title_properties.findall(qn("w:pBdr")):
        title_properties.remove(border)
    title_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_style.paragraph_format.space_before = Twips(120)
    title_style.paragraph_format.space_after = Twips(80)

    heading_one = styles["Heading 1"]
    _style_font(heading_one, 13, bold=True, color=NAVY)
    heading_one.font.italic = False
    heading_one.paragraph_format.space_before = Twips(320)
    heading_one.paragraph_format.space_after = Twips(140)
    heading_one.paragraph_format.keep_with_next = True

    for name, size, color in (("Heading 2", 13, "2E74B5"), ("Heading 3", 12, "1F4D78")):
        heading = styles[name]
        _style_font(heading, size, bold=True, color=color)
        heading.font.italic = False
        heading.paragraph_format.space_before = Pt(10)
        heading.paragraph_format.space_after = Pt(4)
        heading.paragraph_format.keep_with_next = True

    for name in ("List Bullet", "List Number"):
        styles[name].paragraph_format.space_after = Pt(3)


def _add_run(
    paragraph: Paragraph,
    text: str,
    size_pt: float,
    *,
    bold: bool = False,
    color: str | None = None,
) -> None:
    run = paragraph.add_run(clean_text(text))
    run.font.size = Pt(size_pt)
    run.bold = bold
    if color:
        run.font.color.rgb = _rgb(color)


def _add_field(paragraph: Paragraph, instruction: str) -> None:
    """Append a Word field (e.g. PAGE) rendered in the footer style."""
    run = paragraph.add_run()
    run.font.size = Pt(9.5)
    run.font.color.rgb = _rgb(MUTED_TEXT)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for element in (begin, instr, separate, placeholder, end):
        run._r.append(element)


def _configure_header_footer(document: DocumentType, header_title: str) -> None:
    section = document.sections[0]
    header = section.header.paragraphs[0]
    _add_run(header, header_title, 9.5, color=MUTED_TEXT)
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    for attribute, value in (("val", "single"), ("sz", "6"), ("space", "4"), ("color", NAVY)):
        bottom.set(qn(f"w:{attribute}"), value)
    borders.append(bottom)
    header._p.get_or_add_pPr().append(borders)

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_run(footer, "Trang ", 9.5, color=MUTED_TEXT)
    _add_field(footer, "PAGE")
    _add_run(footer, " / ", 9.5, color=MUTED_TEXT)
    _add_field(footer, "NUMPAGES")


def new_minutes_document(title: str) -> DocumentType:
    """Create an empty A4 Word document with the minutes look.

    The look is Times New Roman, navy headings, a thin rule and the meeting title in
    the page header, and "Trang x / y" centered in the footer.

    Args:
        title: Meeting title, shown in the page header and the file properties.

    Returns:
        A document ready for the ``add_*`` helpers of this module.
    """
    document = Document()
    section = document.sections[0]
    section.page_width = PAGE_WIDTH
    section.page_height = PAGE_HEIGHT
    section.left_margin = section.right_margin = SIDE_MARGIN
    section.top_margin = section.bottom_margin = VERTICAL_MARGIN
    section.header_distance = section.footer_distance = HEADER_DISTANCE
    _configure_styles(document)

    shown_title = clean_text(title).strip()
    if len(shown_title) > MAX_HEADER_TITLE_LENGTH:
        shown_title = shown_title[: MAX_HEADER_TITLE_LENGTH - 1].rstrip() + "…"
    _configure_header_footer(document, f"Tài liệu bản ghi – {shown_title}")

    properties = document.core_properties
    properties.title = clean_text(title)
    properties.author = "Meeting Voice Assistant"
    properties.last_modified_by = "Meeting Voice Assistant"
    return document


def add_title_block(document: DocumentType, title: str, label: str | None = DOCUMENT_TITLE) -> None:
    """Add the centered title block.

    With a label, the label is the big title and the meeting title sits beneath it.
    Without one, the meeting title itself is the big title.

    Args:
        document: Target document.
        title: Meeting title.
        label: Document kind shown above the title, or ``None`` to omit it.
    """
    heading = document.add_paragraph(style="Title")
    if label is None:
        heading.paragraph_format.space_after = Twips(280)
        _add_run(heading, title, 18, bold=True, color=NAVY)
        return
    _add_run(heading, label, 18, bold=True, color=NAVY)

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_after = Twips(280)
    _add_run(subtitle, title, 13, bold=True)


def add_section_heading(document: DocumentType, text: str) -> None:
    """Add a navy section heading such as ``I. NGƯỜI PHÁT BIỂU``."""
    document.add_paragraph(clean_text(text), style="Heading 1")


def add_body_text(document: DocumentType, text: str) -> None:
    """Add justified body text; each non-empty line becomes its own paragraph."""
    for line in clean_text(text).splitlines():
        if not line.strip():
            continue
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        paragraph.paragraph_format.space_after = Twips(120)
        paragraph.paragraph_format.line_spacing = BODY_LINE_SPACING
        _add_run(paragraph, line.strip(), 12)


def add_bullet(document: DocumentType, text: str) -> None:
    """Add one bullet-list item."""
    paragraph = document.add_paragraph(style="List Bullet")
    paragraph.paragraph_format.line_spacing = BODY_LINE_SPACING
    paragraph.paragraph_format.left_indent = BULLET_INDENT
    paragraph.paragraph_format.first_line_indent = -BULLET_INDENT
    _add_run(paragraph, text, 12)


def _set_cell_borders(cell: _Cell) -> None:
    properties = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for side in ("top", "left", "bottom", "right"):
        edge = OxmlElement(f"w:{side}")
        edge.set(qn("w:val"), "single")
        edge.set(qn("w:sz"), "4")
        edge.set(qn("w:color"), BORDER_COLOR)
        borders.append(edge)
    properties.append(borders)


def _set_cell_fill(cell: _Cell, fill: str) -> None:
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(cell: _Cell) -> None:
    margins = OxmlElement("w:tcMar")
    for side, width in (("top", 40), ("left", 110), ("bottom", 40), ("right", 110)):
        edge = OxmlElement(f"w:{side}")
        edge.set(qn("w:w"), str(width))
        edge.set(qn("w:type"), "dxa")
        margins.append(edge)
    cell._tc.get_or_add_tcPr().append(margins)


def _fill_cell(
    cell: _Cell,
    text: str,
    width: int,
    *,
    bold: bool = False,
    color: str | None = None,
    center: bool = False,
    fill: str | None = None,
) -> None:
    cell.width = Twips(width)
    _set_cell_borders(cell)
    if fill:
        _set_cell_fill(cell, fill)
    _set_cell_margins(cell)
    paragraph = cell.paragraphs[0]
    if center:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_run(paragraph, text, 11.5, bold=bold, color=color)


def _new_table(document: DocumentType, rows: int, widths: Sequence[int]) -> Table:
    table = document.add_table(rows=rows, cols=len(widths))
    table.autofit = False
    properties = table._tbl.tblPr
    total = OxmlElement("w:tblW")
    total.set(qn("w:w"), str(CONTENT_WIDTH))
    total.set(qn("w:type"), "dxa")
    for existing in properties.findall(qn("w:tblW")):
        properties.remove(existing)
    properties.insert(0, total)
    for column, width in zip(table.columns, widths, strict=True):
        column.width = Twips(width)
    return table


def _mark_row(row_element: CT_Row, marker: str) -> None:
    row_element.get_or_add_trPr().append(OxmlElement(marker))


def add_key_value_table(
    document: DocumentType, pairs: Sequence[tuple[str, str]], widths: Sequence[int] = (2000, 2680)
) -> None:
    """Add a two-pair-per-row table of shaded labels and plain values.

    Args:
        document: Target document.
        pairs: Label and value pairs, laid out two per row.
        widths: Label and value column widths in twips for one pair.
    """
    label_width, value_width = widths
    row_count = (len(pairs) + 1) // 2
    table = _new_table(document, row_count, (label_width, value_width) * 2)
    for index, (label, value) in enumerate(pairs):
        row, slot = divmod(index, 2)
        cells = table.rows[row].cells
        _fill_cell(cells[slot * 2], label, label_width, bold=True, fill=LABEL_FILL)
        _fill_cell(cells[slot * 2 + 1], value, value_width)


def add_data_table(
    document: DocumentType,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    widths: Sequence[int],
    *,
    center_columns: frozenset[int] = frozenset(),
    bold_columns: frozenset[int] = frozenset(),
) -> None:
    """Add a table with a navy header row, repeated on each page, and zebra body rows.

    Args:
        document: Target document.
        headers: Column titles.
        rows: Body rows; each row must match ``headers`` in length.
        widths: Column widths in twips, summing to the content width.
        center_columns: Zero-based columns with centered text.
        bold_columns: Zero-based body columns rendered in bold.
    """
    table = _new_table(document, len(rows) + 1, widths)
    header_row = table.rows[0]
    _mark_row(header_row._tr, "w:tblHeader")
    for index, (cell, label) in enumerate(zip(header_row.cells, headers, strict=True)):
        _fill_cell(
            cell, label, widths[index], bold=True, color="FFFFFF",
            center=index in center_columns, fill=NAVY,
        )
    for row_index, values in enumerate(rows):
        row = table.rows[row_index + 1]
        _mark_row(row._tr, "w:cantSplit")
        fill = ZEBRA_FILL if row_index % 2 == 1 else None
        for index, (cell, value) in enumerate(zip(row.cells, values, strict=True)):
            _fill_cell(
                cell, value, widths[index], bold=index in bold_columns,
                center=index in center_columns, fill=fill,
            )


def to_bytes(document: DocumentType) -> bytes:
    """Serialize a document to ``.docx`` bytes."""
    stream = io.BytesIO()
    document.save(stream)
    return stream.getvalue()

