"""Regenerate the table of contents and the lists of figures and tables.

Reads chapter headings (``#``, ``##``, ``###``) and captions written as
``*Hình X.Y: ...*`` / ``*Bảng X.Y: ...*`` from the book files and rewrites
``05-muc-luc.md``, ``06-danh-muc-hinh-ve.md`` and ``07-danh-muc-bang-bieu.md``.
Markdown has no page numbers, so each entry links to the file that contains it.

Usage:
    python3 -I docs/template-datn/scripts/lists.py
"""

from __future__ import annotations

import re
from pathlib import Path

BOOK_DIR = Path(__file__).resolve().parent.parent
CAPTION_RE = re.compile(r"^\*(Hình|Bảng) ([0-9A-Z]+\.[0-9]+): (.+?)\*\s*$")
HEADING_RE = re.compile(r"^(#{1,3}) (.+?)\s*$")
TOC_FILES_FROM = "10-"
SKIP_HEADINGS = {"Quy định chung", "Cách liệt kê", "Các loại tài liệu tham khảo"}


def book_files() -> list[Path]:
    """Return the book files in reading order.

    Returns:
        Markdown files whose name starts with a digit, sorted by name.
    """
    return sorted(BOOK_DIR.glob("[0-9]*.md"))


def strip_code_blocks(text: str) -> list[str]:
    """Return the lines of ``text`` outside fenced code blocks.

    Args:
        text: Markdown content.

    Returns:
        Lines that are not inside triple-backtick fences.
    """
    lines: list[str] = []
    fenced = False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            lines.append(line)
    return lines


def footer(prev_name: str, prev_file: str, next_name: str, next_file: str) -> str:
    """Build the previous/next navigation line.

    Args:
        prev_name: Label of the previous page.
        prev_file: File of the previous page.
        next_name: Label of the next page.
        next_file: File of the next page.

    Returns:
        Markdown footer with a horizontal rule.
    """
    return f"\n---\n\n[Trang trước: {prev_name}]({prev_file}) | [Trang sau: {next_name}]({next_file})\n"


def main() -> None:
    """Rewrite the three list pages from the current content of the book."""
    toc: list[str] = []
    figures: list[str] = []
    tables: list[str] = []
    for path in book_files():
        lines = strip_code_blocks(path.read_text(encoding="utf-8"))
        for line in lines:
            caption = CAPTION_RE.match(line)
            if caption:
                kind, number, title = caption.groups()
                entry = f"| {kind} {number} | [{title}]({path.name}) |"
                (figures if kind == "Hình" else tables).append(entry)
                continue
            heading = HEADING_RE.match(line)
            if heading and path.name >= TOC_FILES_FROM and not path.name.startswith("65-"):
                level, title = len(heading.group(1)), heading.group(2)
                if title in SKIP_HEADINGS:
                    continue
                if level == 1:
                    toc.append(f"\n**[{title}]({path.name})**\n")
                elif level == 2:
                    toc.append(f"- [{title}]({path.name})")
                else:
                    toc.append(f"    - [{title}]({path.name})")

    (BOOK_DIR / "05-muc-luc.md").write_text(
        '<div align="center">\n\n# MỤC LỤC\n\n</div>\n\n'
        "<!-- Sinh tự động bởi scripts/lists.py. Khi chuyển sang Word, dùng Mục lục tự động của Word để có số trang. -->\n"
        + "\n".join(toc)
        + "\n"
        + footer("Abstract", "04-abstract.md", "Danh mục hình vẽ", "06-danh-muc-hinh-ve.md"),
        encoding="utf-8",
    )
    (BOOK_DIR / "06-danh-muc-hinh-ve.md").write_text(
        '<div align="center">\n\n# DANH MỤC HÌNH VẼ\n\n</div>\n\n'
        "<!-- Sinh tự động bởi scripts/lists.py từ các dòng chú thích *Hình X.Y: ...* -->\n\n"
        "| Hình | Tên hình |\n|---|---|\n"
        + "\n".join(figures)
        + "\n"
        + footer("Mục lục", "05-muc-luc.md", "Danh mục bảng biểu", "07-danh-muc-bang-bieu.md"),
        encoding="utf-8",
    )
    (BOOK_DIR / "07-danh-muc-bang-bieu.md").write_text(
        '<div align="center">\n\n# DANH MỤC BẢNG BIỂU\n\n</div>\n\n'
        "<!-- Sinh tự động bởi scripts/lists.py từ các dòng chú thích *Bảng X.Y: ...* -->\n\n"
        "| Bảng | Tên bảng |\n|---|---|\n"
        + "\n".join(tables)
        + "\n"
        + footer(
            "Danh mục hình vẽ",
            "06-danh-muc-hinh-ve.md",
            "Danh mục thuật ngữ và từ viết tắt",
            "08-danh-muc-thuat-ngu-va-tu-viet-tat.md",
        ),
        encoding="utf-8",
    )
    print(f"toc={len(toc)} figures={len(figures)} tables={len(tables)}")


if __name__ == "__main__":
    main()
