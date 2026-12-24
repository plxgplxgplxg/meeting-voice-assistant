"""Stitch and crop screen captures of a Visual Paradigm Online diagram.

Usage:
    python3 -I ghep_anh.py <figure-name> <left> <width> <height> <png>@<top> [<png>@<top> ...]

left, top, width and height locate the diagram inside each capture, measured in
screenshot pixels as returned by the in-page tile helper.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

EXPORT_DIR = Path(__file__).resolve().parents[4] / "docs" / "do-an-nguon" / "so-do" / "vp"
REGION_WIDTH = 820.0
MARGIN = 4.0


def stitch(name: str, left: float, width: float, height: float, tiles: list[str]) -> Path:
    """Join captures taken at different scroll positions into one figure.

    Args:
        name: Figure name without extension.
        left: Diagram left edge inside a capture, in screenshot pixels.
        width: Diagram width in screenshot pixels.
        height: Diagram height in screenshot pixels.
        tiles: Entries "<png path>@<diagram top inside that capture>".

    Returns:
        Path of the written PNG.

    Raises:
        ValueError: If the captures leave part of the diagram uncovered.
    """
    parsed = [(Path(path), float(top)) for path, top in (tile.rsplit("@", 1) for tile in tiles)]
    images = [(Image.open(path).convert("RGB"), top) for path, top in parsed]
    ratio = images[0][0].width / REGION_WIDTH
    first_top = images[0][1]
    canvas = Image.new("RGB", (images[0][0].width, round((first_top + height + MARGIN) * ratio)), "white")
    covered = 0
    for image, top in images:
        offset = round((first_top - top) * ratio)
        if offset > covered:
            raise ValueError(f"gap between captures at pixel {covered}")
        canvas.paste(image, (0, offset))
        covered = offset + image.height
    if covered < canvas.height - round(MARGIN * ratio):
        raise ValueError(f"captures cover {covered} of {canvas.height} pixels")
    box = (
        max(0, round((left - MARGIN) * ratio)),
        max(0, round((first_top - MARGIN) * ratio)),
        min(canvas.width, round((left + width + MARGIN) * ratio)),
        canvas.height,
    )
    target = EXPORT_DIR / f"{name}.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    canvas.crop(box).save(target)
    return target


def main() -> None:
    """Run the command line tool."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("left", type=float)
    parser.add_argument("width", type=float)
    parser.add_argument("height", type=float)
    parser.add_argument("tiles", nargs="+")
    args = parser.parse_args()
    print(stitch(args.name, args.left, args.width, args.height, args.tiles))


if __name__ == "__main__":
    main()
