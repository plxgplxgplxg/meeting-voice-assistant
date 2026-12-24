"""Rasterize an SVG exported from Visual Paradigm Online with headless Chrome.

Signed-in accounts get no Scale option for PNG, so the diagram is exported as SVG
at 300% and converted here. The "Made with VisualParadigm" label is kept.

Usage:
    python3 -I svg2png.py <exported.svg> <figure-name>
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
EXPORT_DIR = Path(__file__).resolve().parents[4] / "docs" / "do-an-nguon" / "so-do" / "vp"
SIZE = re.compile(r'<svg[^>]*?\swidth="(\d+)px"\s+height="(\d+)px"')


def render(svg: Path, name: str) -> Path:
    """Render one exported SVG to PNG at its own pixel size.

    Args:
        svg: SVG file downloaded from Visual Paradigm Online.
        name: Figure name without extension.

    Returns:
        Path of the written PNG.

    Raises:
        ValueError: If the SVG does not declare a pixel size.
        subprocess.CalledProcessError: If Chrome fails.
    """
    match = SIZE.search(svg.read_text(encoding="utf-8"))
    if match is None:
        raise ValueError(f"{svg} has no pixel width and height")
    target = EXPORT_DIR / f"{name}.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "in.svg"
        shutil.copyfile(svg, source)
        subprocess.run(
            [
                CHROME,
                "--headless=new",
                "--hide-scrollbars",
                "--force-device-scale-factor=1",
                "--default-background-color=FFFFFFFF",
                f"--window-size={match[1]},{match[2]}",
                f"--screenshot={target}",
                source.as_uri(),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )
    return target


def main() -> None:
    """Run the command line tool."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", type=Path)
    parser.add_argument("name")
    args = parser.parse_args()
    print(render(args.svg, args.name))


if __name__ == "__main__":
    main()
