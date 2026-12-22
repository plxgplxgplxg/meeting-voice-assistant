"""One-off migration of the earlier Markdown draft (``docs/template-datn``) into ``noi-dung/``.

The draft numbers citations, figures, tables and sections by hand. The thesis build uses
labels so that LaTeX numbers everything and every reference is a clickable link. This script
rewrites the draft once; afterwards ``noi-dung/`` is the only source that is edited.

Usage:
    python3 -I scripts/import_draft.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DRAFT = ROOT.parent / "template-datn"
OUT = ROOT / "noi-dung"

CHAPTER_KEYS = {
    "1": "chapter:Introduction",
    "2": "chapter:Related_works",
    "3": "chapter:Methodology",
    "4": "chapter:Experiment",
    "5": "chapter:SolutionAndContribution",
    "6": "chapter:conclusion",
}
FILES = {
    "10-chuong-1-gioi-thieu-de-tai.md": "10-chuong-1.md",
    "20-chuong-2-khao-sat-va-phan-tich-yeu-cau.md": "20-chuong-2.md",
    "30-chuong-3-nen-tang-ly-thuyet-va-cong-nghe-su-dung.md": "30-chuong-3.md",
    "40-chuong-4-phan-tich-thiet-ke-trien-khai-va-danh-gia-he-thong.md": "40-chuong-4.md",
    "50-chuong-5-cac-giai-phap-va-dong-gop-noi-bat.md": "50-chuong-5.md",
    "60-chuong-6-ket-luan-va-huong-phat-trien.md": "60-chuong-6.md",
    "82-phu-luc-b-dac-ta-use-case.md": "82-phu-luc-b.md",
}
HEADING_RE = re.compile(r"^(#{2,4}) (\d+(?:\.\d+)*|[A-Z]\.\d+(?:\.\d+)*) (.+?)\s*$")
FIG_RE = re.compile(r"^!\[Hình ([\d.]+): (.+?)\]\((.+?)\)\s*$")
TAB_CAPTION_RE = re.compile(r"^\*Bảng ([\d.A-Z]+): (.+?)\*\s*$")
FIG_CAPTION_RE = re.compile(r"^\*Hình ([\d.A-Z]+): (.+?)\*\s*$")
CITE_RE = re.compile(r"(?<![\\\w`])\[(\d+)\](?![(`])")


def slug(number: str) -> str:
    """Return a label-safe form of a heading number such as ``4.3.1``."""
    return number.replace(".", "-")


def collect(texts: dict[str, str]) -> tuple[dict[str, str], dict[str, str]]:
    """Build the figure-number and table-number to label maps.

    Args:
        texts: Draft text by file name.

    Returns:
        ``(figures, tables)`` mapping a printed number such as ``2.3`` to a label key.
    """
    figures: dict[str, str] = {}
    tables: dict[str, str] = {}
    for text in texts.values():
        for line in text.splitlines():
            if m := FIG_RE.match(line):
                figures[m.group(1)] = "fig:f" + slug(m.group(1))
            if m := TAB_CAPTION_RE.match(line):
                tables[m.group(1)] = "tab:t" + slug(m.group(1))
    return figures, tables


def first_table_end(lines: list[str]) -> int | None:
    """Return the index just after the first pipe table that follows the last heading.

    Specification tables are split into several tables by bold sub-headings; the caption of the
    whole specification belongs above the first one so it prints on top like every caption.
    """
    start = 0
    for index, line in enumerate(lines):
        if line.startswith("#"):
            start = index
    begin = next((i for i in range(start, len(lines)) if lines[i].startswith("|")), None)
    if begin is None:
        return None
    end = begin
    while end < len(lines) and lines[end].startswith("|"):
        end += 1
    return end


def convert(text: str, cites: dict[int, str], figures: dict[str, str], tables: dict[str, str]) -> str:
    """Rewrite one draft file into the ``noi-dung`` dialect."""
    text = re.sub(r"<!--.*?-->\s*", "", text, flags=re.S)
    text = re.split(r"\n---\n\n\[Trang trước", text)[0].rstrip() + "\n"

    def cite(match: re.Match[str]) -> str:
        key = cites.get(int(match.group(1)))
        return f"[@{key}]" if key else match.group(0)

    text = CITE_RE.sub(cite, text)
    text = re.sub(r"\[@([\w-]+)\](?:\s*\[@([\w-]+)\])+", lambda m: "[" + "; ".join(f"@{k}" for k in re.findall(r"@([\w-]+)", m.group(0))) + "]", text)

    lines = text.splitlines()
    out: list[str] = []
    skip_next_blank_caption = False
    for index, line in enumerate(lines):
        if m := HEADING_RE.match(line):
            out.append(f"{m.group(1)} {m.group(3)} {{#sec:c{slug(m.group(2))}}}")
            continue
        if m := FIG_RE.match(line):
            key = figures[m.group(1)]
            out.append(f"![{m.group(2)}]({m.group(3)}){{#{key} width=0.9}}")
            skip_next_blank_caption = True
            continue
        if FIG_CAPTION_RE.match(line):
            while out and out[-1] == "":
                out.pop()
            continue
        if m := TAB_CAPTION_RE.match(line):
            while out and out[-1] == "":
                out.pop()
            caption = [f": {m.group(2)} {{#{tables[m.group(1)]}}}", ""]
            at = first_table_end(out)
            out[at:at] = ["", *caption] if at is not None else ["", *caption]
            continue
        out.append(line)
    text = "\n".join(out) + "\n"
    del skip_next_blank_caption

    text = re.sub(r"\$\$(.+?)\s*\\tag\{([\d.]+)\}\$\$", lambda m: f"$$ {m.group(1)} $$ {{#eq:e{slug(m.group(2))}}}", text)
    equations = {m.group(1): m.group(0) for m in re.finditer(r"\{#eq:e([\d-]+)\}", text)}
    del equations

    text = re.sub(r"Hình ([\d]+\.[\d]+)", lambda m: f"Hình [[{figures[m.group(1)]}]]" if m.group(1) in figures else m.group(0), text)
    text = re.sub(r"Bảng ([\d]+\.[\d]+)", lambda m: f"Bảng [[{tables[m.group(1)]}]]" if m.group(1) in tables else m.group(0), text)
    text = re.sub(r"Bảng ([B]\.[\d]+)", lambda m: f"Bảng [[{tables[m.group(1)]}]]" if m.group(1) in tables else m.group(0), text)
    text = re.sub(r"\(3\.(\d)\)", lambda m: f"([[eq:e3-{m.group(1)}]])", text)
    text = re.sub(r"(?<=mục )(\d+(?:\.\d+)+)", lambda m: f"[[sec:c{slug(m.group(1))}]]", text)
    text = re.sub(r"(?<=mục )(\d)(?=[ ,.;)])", lambda m: f"[[sec:c{m.group(1)}]]", text)
    text = re.sub(r"Chương (\d)\b", lambda m: f"Chương [[{CHAPTER_KEYS[m.group(1)]}]]" if m.group(1) in CHAPTER_KEYS else m.group(0), text)
    text = text.replace("diagrams/out/", "Hinhve/so-do/").replace("images/", "Hinhve/man-hinh/")
    return text


def main() -> None:
    """Convert every draft chapter and write the result under ``noi-dung``."""
    OUT.mkdir(exist_ok=True)
    cites = {int(k): v for k, v in json.loads((DRAFT / "scripts" / "citation-numbers.json").read_text(encoding="utf-8")).items()}
    texts = {name: (DRAFT / name).read_text(encoding="utf-8") for name in FILES}
    figures, tables = collect(texts)
    for name, target in FILES.items():
        (OUT / target).write_text(convert(texts[name], cites, figures, tables), encoding="utf-8")
        print("wrote", target)


if __name__ == "__main__":
    main()
