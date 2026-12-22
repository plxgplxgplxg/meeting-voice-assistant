"""Package the thesis folder (only files the document needs) into ``out/DoAn-LaTeX.zip``.

Usage:
    python3 -I scripts/pack.py
"""

from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THESIS_DIR = ROOT.parent / "SOICT_DATN_Application_VIE_Template"
KEEP_SUFFIXES = {".tex", ".bib", ".png"}


def main() -> None:
    """Write the archive, skipping build products and hidden files."""
    target = ROOT / "out" / "DoAn-LaTeX.zip"
    target.parent.mkdir(exist_ok=True)
    files = sorted(p for p in THESIS_DIR.rglob("*") if p.is_file() and p.suffix.lower() in KEEP_SUFFIXES)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(THESIS_DIR))
    print(f"{target.name}: {len(files)} files")


if __name__ == "__main__":
    main()
