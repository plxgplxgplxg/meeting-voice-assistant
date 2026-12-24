"""Convert the thesis Markdown sources (``noi-dung/*.md``) into LaTeX chapter files (``Chuong/*.tex`` of the thesis folder).

The Markdown dialect is deliberately small so that every construct maps to one LaTeX construct:

* ``## Title {#sec:key}`` / ``### `` / ``#### ``: section, subsection, subsubsection (numbers come from LaTeX).
* Pipe tables followed by ``: Caption {#tab:key}``: ``longtable`` with the caption above.
* ``![Caption](path){#fig:key width=0.8 height=0.6}``: ``figure`` with the caption below;
  ``landscape=1`` rotates it on a page of its own.
* ``$$ ... $$ {#eq:key}``: numbered equation.
* ``[@key1; @key2]``: ``\\cite`` (clickable link to the bibliography entry); ``Hình [[fig:key]]``: link over the whole reference.
* Inline ``**bold**``, ``*italic*``, `` `code` ``, ``$math$``, ``<https://url>``.
* ``- item`` and ``1. item`` lists, fenced code blocks, ``<!-- comments -->`` (dropped).

Usage:
    python3 -I scripts/md2tex.py            # converts every noi-dung/*.md
    python3 -I scripts/md2tex.py noi-dung/2_Khao_sat.md
"""

from __future__ import annotations

import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THESIS_DIR = ROOT.parent / "SOICT_DATN_Application_VIE_Template"
SRC_DIR = ROOT / "noi-dung"
OUT_DIR = THESIS_DIR / "Chuong"

WRAPPER_HEAD = "\\documentclass[../DoAn.tex]{subfiles}\n\\begin{document}\n"
WRAPPER_TAIL = "\n\\end{document}\n"

USE_CASE_HEADER = ["Mục", "Thực hiện bởi", "Nội dung"]
USE_CASE_WIDTHS = [0.19, 0.205, 0.585]
SECTION_COMMANDS = {2: "section", 3: "subsection", 4: "subsubsection"}
LABEL_RE = re.compile(r"\s*\{#([\w:.-]+)((?:\s+\w+=[\w.]+)*)\}\s*$")
UNICODE_MATH = {
    "≤": r"$\leq$",
    "≥": r"$\geq$",
    "≈": r"$\approx$",
    "→": r"$\rightarrow$",
    "×": r"$\times$",
    "∈": r"$\in$",
    "∑": r"$\sum$",
}
SPECIALS = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}
CODE_BREAKS = {"_": r"\_\allowbreak{}", "/": r"/\allowbreak{}", ".": r".\allowbreak{}", "-": r"-\allowbreak{}"}


class ConversionError(Exception):
    """Raised when a Markdown source uses a construct the converter does not support."""


def escape_text(text: str) -> str:
    """Escape LaTeX special characters in plain prose.

    Args:
        text: Prose without inline markup.

    Returns:
        Text safe to place in a LaTeX paragraph.
    """
    out: list[str] = []
    for char in text:
        if char in SPECIALS:
            out.append(SPECIALS[char])
        elif char in UNICODE_MATH:
            out.append(UNICODE_MATH[char])
        else:
            out.append(char)
    return "".join(out)


def escape_code(text: str) -> str:
    """Escape an inline code span and allow line breaks at identifier separators.

    Args:
        text: Raw code text.

    Returns:
        ``\\texttt`` argument.
    """
    out: list[str] = []
    previous = ""
    for char in text:
        if previous.islower() and char.isupper():
            out.append(r"\allowbreak{}")
        previous = char
        if char in CODE_BREAKS:
            out.append(CODE_BREAKS[char])
        elif char in SPECIALS:
            out.append(SPECIALS[char])
        elif char in UNICODE_MATH:
            out.append(UNICODE_MATH[char])
        else:
            out.append(char)
    return "".join(out)


QUOTE_RE = re.compile(r'"([^"]*)"')  # straight pairs become typographic quotes
INLINE_TOKEN_RE = re.compile(
    r"(?P<code>`[^`]+`)"
    r"|(?P<math>\$[^$\n]+\$)"
    r"|(?P<cite>\[@[^\]]+\])"
    r"|(?P<ref>(?:(?:Bảng|Hình|Chương|Phụ lục|[Mm]ục) )?\[\[[\w:.-]+\]\])"
    r"|(?P<url><https?://[^>\s]+>)"
)


def convert_inline(text: str) -> str:
    """Convert inline Markdown (code, math, cites, refs, urls, emphasis) to LaTeX.

    Args:
        text: One paragraph or table cell.

    Returns:
        LaTeX source.
    """
    text = QUOTE_RE.sub("\u201c\\1\u201d", text)
    pieces: list[str] = []
    position = 0
    for match in INLINE_TOKEN_RE.finditer(text):
        pieces.append(_emphasis(escape_text(text[position : match.start()])))
        kind = match.lastgroup
        token = match.group(0)
        if kind == "code":
            pieces.append(r"\texttt{" + escape_code(token[1:-1]) + "}")
        elif kind == "math":
            pieces.append(token)
        elif kind == "cite":
            keys = [part.strip().lstrip("@") for part in token[1:-1].split(";")]
            prefix = ""
            if match.start() and text[match.start() - 1].isspace():
                pieces[-1] = pieces[-1].rstrip()
                prefix = "~"
            pieces.append(prefix + r"\cite{" + ",".join(keys) + "}")
        elif kind == "ref":
            word, _, key = token[:-2].rpartition("[[")
            if word:  # "Bảng 2.1" is one link, not only the number
                pieces.append(rf"\hyperref[{key}]{{{word.strip()}~\ref*{{{key}}}}}")
            else:
                pieces.append(r"\ref{" + key + "}")
        else:
            pieces.append(r"\url{" + token[1:-1] + "}")
        position = match.end()
    pieces.append(_emphasis(escape_text(text[position:])))
    return "".join(pieces)


def _emphasis(escaped: str) -> str:
    """Apply bold and italic markers to already escaped prose."""
    escaped = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", escaped)
    escaped = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\\emph{\1}", escaped)
    return escaped


@dataclass
class Label:
    """Label and options parsed from a trailing ``{#key opt=value}`` attribute block."""

    key: str | None
    options: dict[str, str]


def split_label(text: str) -> tuple[str, Label]:
    """Split a trailing attribute block from a line.

    Args:
        text: Line that may end with ``{#key width=0.8}``.

    Returns:
        The line without the attribute block and the parsed attributes.
    """
    match = LABEL_RE.search(text)
    if not match:
        return text, Label(None, {})
    options = dict(pair.split("=", 1) for pair in match.group(2).split())
    return text[: match.start()], Label(match.group(1), options)


def parse_row(line: str) -> list[str]:
    """Split one pipe-table row into trimmed cells (``\\|`` stays inside a cell)."""
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    placeholder = "\u0000"
    return [cell.replace(placeholder, "|").strip() for cell in body.replace("\\|", placeholder).split("|")]


def column_widths(rows: list[list[str]]) -> list[float]:
    """Choose relative column widths from the text length of each column.

    Args:
        rows: Header row followed by body rows.

    Returns:
        Fractions of the line width, summing to about 0.98.
    """
    if rows[0] == USE_CASE_HEADER:
        return USE_CASE_WIDTHS
    rows = [[re.sub(r"\[\[[^\]]*\]\]", "0.00", cell) for cell in row] for row in rows]  # references print as short numbers
    count = len(rows[0])
    weights: list[float] = []
    for index in range(count):
        longest = max(len(re.sub(r"[`*]", "", row[index])) if index < len(row) else 0 for row in rows)
        average = sum(len(row[index]) if index < len(row) else 0 for row in rows) / len(rows)
        weight = max(6.0, math.sqrt(longest * 0.5 + average * 1.5) * 4)
        if longest <= 14:
            weight = max(weight, longest * 1.6)  # short identifier columns must not wrap
        weights.append(weight)
    total = sum(weights)
    return [weight / total * 0.98 for weight in weights]


def render_table(rows: list[list[str]], caption: str, label: Label) -> str:
    """Render a pipe table as a ``longtable`` with a caption above.

    Args:
        rows: Header row followed by body rows.
        caption: Caption text (inline Markdown).
        label: Attribute block of the caption line.

    Returns:
        LaTeX source.
    """
    widths = column_widths(rows)
    spec = "".join(
        r">{\raggedright\arraybackslash}p{" + f"{width:.3f}" + r"\textwidth-2\tabcolsep}" for width in widths
    )
    head = " & ".join(r"\textbf{" + convert_inline(cell) + "}" for cell in rows[0])
    keep = 8 if rows[0] == USE_CASE_HEADER else min(len(rows) + 1, 8) * 3 // 2
    lines = [rf"\Needspace{{{keep}\baselineskip}}", (r"{\footnotesize" if len(rows[0]) >= 4 else r"{\small"), r"\begin{longtable}{" + "|" + "|".join(_split_spec(spec)) + "|}"]
    if caption:
        label_tex = f"\\label{{{label.key}}}" if label.key else ""
        lines.append(f"\\caption{{{convert_inline(caption)}}}{label_tex}\\\\")
    lines += [r"\hline", head + r" \\ \hline", r"\endfirsthead", r"\hline", head + r" \\ \hline", r"\endhead"]
    for row in rows[1:]:
        padded = row + [""] * (len(rows[0]) - len(row))
        if rows[0] == USE_CASE_HEADER and not padded[1]:
            lines.append(render_use_case_span(padded))
            continue
        lines.append(" & ".join(convert_inline(cell) for cell in padded) + r" \\ \hline")
    lines[-1] = lines[-1].removesuffix(r"\\ \hline") + r"\\* " + closing_rule(len(rows[0]))
    lines += [r"\end{longtable}", "}"]
    if not caption:
        lines.append(r"\addtocounter{table}{-1}")  # longtable steps the counter even without a caption
    return "\n".join(lines)


def closing_rule(columns: int) -> str:
    """Return a horizontal rule that never leaves a page break after it.

    ``\\hline`` of longtable allows a break and repeats the rule on the next page, which strands flow
    headings at the page bottom and leaves a lone rule when the last row fills the page.
    """
    return rf"\multispan{{{columns}}}\leaders\hrule height\arrayrulewidth\hfill\kern0pt\cr\noalign{{\nobreak}}"


def render_use_case_span(row: list[str]) -> str:
    """Render a use case row that has no actor, merging the unused cells.

    Args:
        row: Three cells; the second is empty, and the third is empty for flow headings.

    Returns:
        One LaTeX table row.
    """
    if not row[2]:
        return rf"\multicolumn{{3}}{{|l|}}{{{convert_inline(row[0])}}} \\* " + closing_rule(3)
    width = sum(USE_CASE_WIDTHS[1:])
    column = rf">{{\raggedright\arraybackslash}}p{{\dimexpr {width:.3f}\textwidth-2\tabcolsep+\arrayrulewidth\relax}}|"
    return rf"{convert_inline(row[0])} & \multicolumn{{2}}{{{column}}}{{{convert_inline(row[2])}}} \\ \hline"


def _split_spec(spec: str) -> list[str]:
    """Split the concatenated column spec back into one entry per column."""
    return re.findall(r">\{\\raggedright\\arraybackslash\}p\{[^}]*\}", spec)


def render_figure(caption: str, path: str, label: Label) -> str:
    """Render a figure with the caption below.

    Args:
        caption: Caption text (inline Markdown).
        path: Image path relative to the thesis folder.
        label: Attribute block with optional ``width`` and ``height`` fractions of the text area.

    Returns:
        LaTeX source.

    Raises:
        ConversionError: If the image file does not exist.
    """
    if not (THESIS_DIR / path).is_file():
        raise ConversionError(f"missing image: {path}")
    width = label.options.get("width", "0.95")
    height = label.options.get("height", "0.82")
    label_tex = f"\\label{{{label.key}}}" if label.key else ""
    if label.options.get("landscape"):
        return "\n".join(
            [
                r"\begin{sidewaysfigure}",
                r"\centering",
                rf"\includegraphics[width=0.97\textheight,height=0.86\textwidth,keepaspectratio]{{{path}}}",
                f"\\caption{{{convert_inline(caption)}}}{label_tex}",
                r"\end{sidewaysfigure}",
            ]
        )
    return "\n".join(
        [
            r"\begin{figure}[H]",  # keep each figure right after the paragraph that introduces it
            r"\centering",
            f"\\includegraphics[width={width}\\textwidth,height={height}\\textheight,keepaspectratio]{{{path}}}",
            f"\\caption{{{convert_inline(caption)}}}{label_tex}",
            r"\end{figure}",
        ]
    )


def render_list(items: list[str], ordered: bool) -> str:
    """Render consecutive list items."""
    env = "enumerate" if ordered else "itemize"
    body = "\n".join(f"\\item {convert_inline(item)}" for item in items)
    return f"\\begin{{{env}}}[nosep]\n{body}\n\\end{{{env}}}"


def convert_document(markdown: str) -> str:
    """Convert one Markdown document to the body of a LaTeX chapter.

    Args:
        markdown: Source text.

    Returns:
        LaTeX body without the ``subfiles`` wrapper.

    Raises:
        ConversionError: On an unsupported construct (for example a table without a header separator).
    """
    markdown = re.sub(r"<!--.*?-->", "", markdown, flags=re.S)
    lines = markdown.splitlines()
    blocks: list[str] = []
    index = 0
    paragraph: list[str] = []

    def flush() -> None:
        if paragraph:
            joined = " ".join(part.strip() for part in paragraph)
            converted = convert_inline(joined)
            if re.fullmatch(r"\*\*[^*]{1,60}\*\*", joined):
                converted = r"\Needspace{6\baselineskip}" + converted
            blocks.append(converted)
            paragraph.clear()

    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if not stripped or stripped == "---":
            flush()
            index += 1
        elif line.startswith("# "):
            flush()
            index += 1
        elif re.match(r"^#{2,4} ", line):
            flush()
            level = len(line) - len(line.lstrip("#"))
            title, label = split_label(line[level:].strip())
            title = re.sub(r"^\d+(\.\d+)*\.?\s+", "", title)
            label_tex = f"\\label{{{label.key}}}" if label.key else ""
            blocks.append(f"\\{SECTION_COMMANDS[level]}{{{convert_inline(title)}}}{label_tex}")
            index += 1
        elif stripped.startswith("```"):
            flush()
            code: list[str] = []
            index += 1
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code.append(lines[index])
                index += 1
            index += 1
            blocks.append("\\begin{lstlisting}\n" + "\n".join(code) + "\n\\end{lstlisting}")
        elif stripped.startswith("$$"):
            flush()
            math_lines = [stripped[2:]]
            while not math_lines[-1].rstrip().endswith("$$") and not re.search(r"\$\$\s*\{#", math_lines[-1]):
                index += 1
                math_lines.append(lines[index].strip())
            joined = " ".join(math_lines)
            joined, label = split_label(joined)
            body = joined.strip().rstrip("$").strip().rstrip("$").strip()
            label_tex = f"\\label{{{label.key}}}" if label.key else ""
            blocks.append(f"\\begin{{equation}}{label_tex}\n{body}\n\\end{{equation}}")
            index += 1
        elif stripped.startswith("!["):
            flush()
            match = re.match(r"!\[(.*)\]\((.+?)\)(.*)$", stripped)
            if not match:
                raise ConversionError(f"bad figure line: {stripped}")
            _, label = split_label("x" + match.group(3))
            blocks.append(render_figure(match.group(1), match.group(2), label))
            index += 1
        elif stripped.startswith("|"):
            flush()
            if index + 1 >= len(lines) or not re.match(r"^\|?[\s:|-]+\|?$", lines[index + 1].strip()):
                raise ConversionError(f"table without separator near: {stripped[:60]}")
            rows = [parse_row(stripped)]
            index += 2
            while index < len(lines) and lines[index].strip().startswith("|"):
                rows.append(parse_row(lines[index]))
                index += 1
            caption, label = "", Label(None, {})
            lookahead = index
            while lookahead < len(lines) and not lines[lookahead].strip():
                lookahead += 1
            if lookahead < len(lines) and lines[lookahead].startswith(": "):
                caption, label = split_label(lines[lookahead][2:].strip())
                index = lookahead + 1
            blocks.append(render_table(rows, caption, label))
        elif re.match(r"^(- |\d+\. )", stripped):
            flush()
            ordered = stripped[0].isdigit()
            items: list[str] = []
            while index < len(lines) and re.match(r"^(- |\d+\. )", lines[index].strip()):
                items.append(re.sub(r"^(- |\d+\. )", "", lines[index].strip()))
                index += 1
            blocks.append(render_list(items, ordered))
        else:
            paragraph.append(line)
            index += 1
    flush()
    return "\n\n".join(blocks)


def convert_file(source: Path) -> Path:
    """Convert one Markdown file and write the matching ``Chuong/*.tex``.

    Args:
        source: Markdown file inside ``noi-dung``.

    Returns:
        Path of the written LaTeX file.
    """
    body = convert_document(source.read_text(encoding="utf-8"))
    name = source.stem
    target = OUT_DIR / f"{name}.tex"
    OUT_DIR.mkdir(exist_ok=True)
    target.write_text(WRAPPER_HEAD + body + WRAPPER_TAIL, encoding="utf-8")
    return target


def main(argv: list[str]) -> int:
    """Entry point: convert the given files or every source file."""
    sources = [Path(arg) for arg in argv] or sorted(SRC_DIR.glob("*.md"))
    for source in sources:
        try:
            target = convert_file(source)
        except ConversionError as error:
            print(f"{source.name}: {error}", file=sys.stderr)
            return 1
        print(f"{source.name} -> {target.relative_to(THESIS_DIR)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
