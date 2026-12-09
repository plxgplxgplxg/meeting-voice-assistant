import re

from docx.text.paragraph import Paragraph

from app.services.export import docx_theme as theme

HEADING_PATTERN = re.compile(r"^(#{1,3})\s+(.*)$")
BULLET_PATTERN = re.compile(r"^\s*[-*]\s+(.*)$")
NUMBERED_PATTERN = re.compile(r"^\s*\d+[.)]\s+(.*)$")
BOLD_PATTERN = re.compile(r"(\*\*[^*]+\*\*)")


def _add_runs(paragraph: Paragraph, text: str) -> None:
    """Add text to a paragraph, rendering ``**bold**`` spans."""
    for part in BOLD_PATTERN.split(text):
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            paragraph.add_run(theme.clean_text(part[2:-2])).bold = True
        elif part:
            paragraph.add_run(theme.clean_text(part))


def markdown_to_docx(title: str, markdown: str) -> bytes:
    """Convert a small subset of Markdown into a Word document.

    Supports ``#``-``###`` headings, ``-``/``*`` bullets, numbered lists, ``**bold**``
    and plain paragraphs. The page uses the same look as the meeting minutes export.
    Anything else is kept as literal paragraph text, so untrusted content can never
    inject markup into the file.

    Args:
        title: Document title shown at the top of the first page.
        markdown: Markdown body.

    Returns:
        The ``.docx`` file content.
    """
    document = theme.new_minutes_document(title)
    theme.add_title_block(document, title, label=None)
    for raw_line in markdown.splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            continue
        if match := HEADING_PATTERN.match(line):
            document.add_heading(theme.clean_text(match.group(2)), level=len(match.group(1)))
        elif match := BULLET_PATTERN.match(line):
            _add_runs(document.add_paragraph(style="List Bullet"), match.group(1))
        elif match := NUMBERED_PATTERN.match(line):
            _add_runs(document.add_paragraph(style="List Number"), match.group(1))
        else:
            _add_runs(document.add_paragraph(), line)
    return theme.to_bytes(document)
