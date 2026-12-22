"""Check diagrams exported from Visual Paradigm Online and install approved ones.

Usage (from anywhere):
    python3 -I kiem_tra_hinh.py [--scale 3] [name ...]
    python3 -I kiem_tra_hinh.py --install name [name ...]
"""

from __future__ import annotations

import argparse
import re
import shutil
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
THESIS_DIR = ROOT / "docs" / "SOICT_DATN_Application_VIE_Template"
EXPORT_DIR = ROOT / "docs" / "do-an-nguon" / "so-do" / "vp"
TARGET_DIR = THESIS_DIR / "Hinhve" / "so-do"
FONT_SIZE = 14
TEXT_WIDTH_PT = 425.0
TEXT_HEIGHT_PT = 731.0
MIN_PRINTED_PT = 7.5
MIN_DPI = 200
FIGURE = re.compile(r"\[width=([\d.]+)\\textwidth,height=([\d.]+)\\textheight[^\]]*\]\{Hinhve/so-do/([\w-]+)\.png\}")


def figure_limits() -> dict[str, tuple[float, float]]:
    """Read the size limits of every diagram from the thesis sources.

    Returns:
        Figure name mapped to its maximum width and height on paper, in points.
    """
    limits: dict[str, tuple[float, float]] = {}
    for path in sorted((THESIS_DIR / "Chuong").glob("*.tex")):
        for width, height, name in FIGURE.findall(path.read_text(encoding="utf-8")):
            limits[name] = (float(width) * TEXT_WIDTH_PT, float(height) * TEXT_HEIGHT_PT)
    return limits


def png_size(path: Path) -> tuple[int, int]:
    """Read the pixel size from a PNG header.

    Args:
        path: PNG file.

    Returns:
        Width and height in pixels.

    Raises:
        ValueError: If the file is not a PNG.
    """
    header = path.read_bytes()[:24]
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} is not a PNG file")
    width, height = struct.unpack(">II", header[16:24])
    return width, height


def check(name: str, limits: tuple[float, float], scale: float) -> list[str]:
    """Check that one exported diagram stays readable in the thesis.

    Args:
        name: Figure name without extension.
        limits: Maximum width and height on paper, in points.
        scale: Export scale chosen in Visual Paradigm (3 means 300%).

    Returns:
        Problems found, empty when the figure is fine.
    """
    path = EXPORT_DIR / f"{name}.png"
    if not path.is_file():
        return ["chưa có ảnh"]
    width, height = png_size(path)
    points_per_pixel = min(limits[0] / width, limits[1] / height)
    printed = FONT_SIZE * scale * points_per_pixel
    dpi = 72 / points_per_pixel
    print(f"{name}: {width / scale:.0f} x {height / scale:.0f} đơn vị, chữ in {printed:.1f} pt, {dpi:.0f} dpi")
    problems = []
    if printed < MIN_PRINTED_PT:
        problems.append(f"chữ in ra nhỏ hơn {MIN_PRINTED_PT} pt, cần thu gọn bố cục")
    if dpi < MIN_DPI:
        problems.append(f"độ phân giải dưới {MIN_DPI} dpi, cần tăng Scale khi xuất")
    return problems


def main() -> int:
    """Run the command line tool.

    Returns:
        Exit code, 1 when any figure has a problem.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--scale", type=float, default=3.0)
    parser.add_argument("--install", action="store_true", help="copy approved figures into the thesis")
    args = parser.parse_args()
    limits = figure_limits()
    unknown = [name for name in args.names if name not in limits]
    if unknown:
        parser.error(f"không có trong quyển: {', '.join(unknown)}")
    if args.install and not args.names:
        parser.error("--install cần tên hình cụ thể")
    failed = False
    for name in args.names or sorted(limits):
        problems = check(name, limits[name], args.scale)
        for problem in problems:
            failed = True
            print(f"  {name}: {problem}")
        source = EXPORT_DIR / f"{name}.png"
        if args.install and source.is_file():
            shutil.copyfile(source, TARGET_DIR / source.name)
            print(f"  {name}: đã đưa vào quyển")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
