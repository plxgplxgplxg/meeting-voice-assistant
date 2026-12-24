"""Prepare, convert, check and install diagrams drawn in Visual Paradigm Online.

Usage (from the project root or any folder below it):
    python3 -I hinh.py init [--source DIR] [--export DIR] [--install DIR]
    python3 -I hinh.py limits
    python3 -I hinh.py check [name ...] [--scale 3]
    python3 -I hinh.py install name [name ...] [--scale 3]
    python3 -I hinh.py svg2png exported.svg name
    python3 -I hinh.py stitch name --region-width W --left X --width W --height H png@top [...]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import struct
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CONFIG_NAME = "ve-uml-vp.json"
PROGRESS_NAME = "TIEN-DO.md"
FIGURE_NAME = re.compile(r"[\w-]+")
SVG_TAG = re.compile(r"<svg\b[^>]*>")
CROP_MARGIN = 4.0
CHROME_COMMANDS = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge")
CHROME_PATHS = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
)


class FigureError(Exception):
    """A problem the user can fix, reported without a traceback."""


@dataclass(frozen=True)
class Config:
    """Project settings read from ve-uml-vp.json.

    Attributes:
        export_dir: Folder with freshly exported PNG files.
        install_dir: Folder the report reads its images from, if any.
        text_width_pt: Width of the page text area, in points.
        text_height_pt: Height of the page text area, in points.
        font_size: Font size used on the canvas.
        min_printed_pt: Smallest acceptable printed font size.
        min_dpi: Smallest acceptable print resolution.
        figures: Figure name mapped to its settings.
    """

    export_dir: Path
    install_dir: Path | None
    text_width_pt: float
    text_height_pt: float
    font_size: float
    min_printed_pt: float
    min_dpi: float
    figures: dict[str, dict[str, Any]]

    def paper_size(self, name: str) -> tuple[float, float]:
        """Return the space reserved for a figure on paper.

        Args:
            name: Figure name without extension.

        Returns:
            Maximum width and height in points.

        Raises:
            FigureError: If the figure is unknown or a ratio is out of range.
        """
        if name not in self.figures:
            raise FigureError(f"{name}: không có trong {CONFIG_NAME}")
        figure = self.figures[name]
        ratios = float(figure.get("width_ratio", 1)), float(figure.get("height_ratio", 0.9))
        if not all(0 < ratio <= 1 for ratio in ratios):
            raise FigureError(f"{name}: width_ratio và height_ratio phải lớn hơn 0 và không quá 1")
        return ratios[0] * self.text_width_pt, ratios[1] * self.text_height_pt

    def export_path(self, name: str) -> Path:
        """Return where the exported PNG of a figure is stored.

        Args:
            name: Figure name without extension.

        Returns:
            Path of the PNG file.
        """
        return self.export_dir / f"{name}.png"


def load_config(start: Path) -> Config:
    """Load the nearest configuration in a folder or its parents.

    Args:
        start: Folder where the search begins.

    Returns:
        The project settings.

    Raises:
        FigureError: If the file is missing or invalid.
    """
    path = next((d / CONFIG_NAME for d in (start, *start.parents) if (d / CONFIG_NAME).is_file()), None)
    if path is None:
        raise FigureError(f"không tìm thấy {CONFIG_NAME}, hãy chạy lệnh init trước")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        figures = data["figures"]
        invalid = [name for name in figures if not FIGURE_NAME.fullmatch(name)]
        if invalid:
            raise FigureError(f"tên hình chỉ gồm chữ, số, _ và -: {', '.join(invalid)}")
        install = data.get("install_dir")
        return Config(
            export_dir=path.parent / data["export_dir"],
            install_dir=path.parent / install if install else None,
            text_width_pt=float(data["text_width_pt"]),
            text_height_pt=float(data["text_height_pt"]),
            font_size=float(data["font_size"]),
            min_printed_pt=float(data["min_printed_pt"]),
            min_dpi=float(data["min_dpi"]),
            figures=figures,
        )
    except (KeyError, TypeError, ValueError) as error:
        raise FigureError(f"{path} không hợp lệ: {error!r}") from error


def init_project(root: Path, source: str, export: str, install: str | None) -> Path:
    """Create the configuration, folders and progress table of a project.

    Args:
        root: Project root.
        source: Folder with PlantUML sources, relative to the root.
        export: Folder for exported images, relative to the root.
        install: Folder the report reads images from, or None.

    Returns:
        Path of the new configuration.

    Raises:
        FigureError: If a configuration already exists.
    """
    path = root / CONFIG_NAME
    if path.exists():
        raise FigureError(f"{path} đã có, hãy sửa trực tiếp tệp này")
    (root / source).mkdir(parents=True, exist_ok=True)
    (root / export).mkdir(parents=True, exist_ok=True)
    names = sorted(item.stem for item in (root / source).glob("*.puml"))
    data = {
        "source_dir": source,
        "export_dir": export,
        "install_dir": install,
        "text_width_pt": 425,
        "text_height_pt": 731,
        "font_size": 14,
        "min_printed_pt": 7.5,
        "min_dpi": 200,
        "figures": {name: {"type": "", "title": "", "width_ratio": 1, "height_ratio": 0.9} for name in names},
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    progress = root / export / PROGRESS_NAME
    if not progress.exists():
        rows = "".join(f"| {name} | chưa vẽ | |\n" for name in names)
        progress.write_text(f"| Hình | Trạng thái | Ghi chú |\n|---|---|---|\n{rows}", encoding="utf-8")
    return path


def png_size(path: Path) -> tuple[int, int]:
    """Read the pixel size from a PNG header.

    Args:
        path: PNG file.

    Returns:
        Width and height in pixels.

    Raises:
        FigureError: If the file is not a PNG.
    """
    with path.open("rb") as file:
        header = file.read(24)
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
        raise FigureError(f"{path} không phải tệp PNG")
    width, height = struct.unpack(">II", header[16:24])
    return width, height


def check(config: Config, name: str, scale: float) -> list[str]:
    """Check that an exported figure stays readable on paper.

    Args:
        config: Project settings.
        name: Figure name without extension.
        scale: Image pixels per canvas unit (3 for a 300% export).

    Returns:
        Problems found, empty when the figure is fine.
    """
    max_width, max_height = config.paper_size(name)
    path = config.export_path(name)
    if not path.is_file():
        return ["chưa có ảnh"]
    width, height = png_size(path)
    points_per_pixel = min(max_width / width, max_height / height)
    printed = config.font_size * scale * points_per_pixel
    dpi = 72 / points_per_pixel
    print(f"{name}: {width / scale:.0f} x {height / scale:.0f} đơn vị, chữ in {printed:.1f} pt, {dpi:.0f} dpi")
    problems = []
    if printed < config.min_printed_pt:
        problems.append(f"chữ in ra nhỏ hơn {config.min_printed_pt:g} pt, cần thu gọn bố cục")
    if dpi < config.min_dpi:
        problems.append(f"độ phân giải dưới {config.min_dpi:g} dpi, cần tăng Scale khi xuất")
    return problems


def check_all(config: Config, names: list[str], scale: float, install: bool) -> bool:
    """Check figures and optionally copy the good ones into the report.

    Args:
        config: Project settings.
        names: Figures to check, all configured figures when empty.
        scale: Image pixels per canvas unit.
        install: Whether to copy figures that pass.

    Returns:
        True when every figure passed.

    Raises:
        FigureError: If installing without a configured install_dir.
    """
    if install and config.install_dir is None:
        raise FigureError(f"chưa đặt install_dir trong {CONFIG_NAME}")
    passed = True
    for name in names or list(config.figures):
        problems = check(config, name, scale)
        for problem in problems:
            passed = False
            print(f"  {name}: {problem}")
        if install and config.install_dir is not None and not problems:
            config.install_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(config.export_path(name), config.install_dir / f"{name}.png")
            print(f"  {name}: đã chép vào {config.install_dir}")
    return passed


def print_limits(config: Config) -> None:
    """Print the largest canvas size that keeps each figure readable.

    Args:
        config: Project settings.
    """
    units_per_point = config.font_size / config.min_printed_pt
    for name in config.figures:
        width, height = config.paper_size(name)
        print(f"{name}: tối đa {width * units_per_point:.0f} x {height * units_per_point:.0f} đơn vị")


def find_chrome() -> str:
    """Locate a Chromium based browser.

    Returns:
        Path of the executable, taken from CHROME_PATH when set.

    Raises:
        FigureError: If no browser is found.
    """
    candidates = [os.environ.get("CHROME_PATH"), *map(shutil.which, CHROME_COMMANDS), *CHROME_PATHS]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    raise FigureError("không tìm thấy Chrome, hãy đặt biến môi trường CHROME_PATH")


def svg_to_png(svg: Path, target: Path) -> None:
    """Render an SVG exported from Visual Paradigm at its own pixel size.

    Args:
        svg: Exported SVG file.
        target: PNG file to write.

    Raises:
        FigureError: If the SVG has no pixel size or Chrome fails.
    """
    tag = SVG_TAG.search(svg.read_text(encoding="utf-8"))
    sizes = [re.search(rf'\s{side}="([\d.]+)(?:px)?"', tag[0]) if tag else None for side in ("width", "height")]
    if sizes[0] is None or sizes[1] is None:
        raise FigureError(f"{svg} không khai báo width và height theo pixel")
    width, height = (round(float(size[1])) for size in sizes if size)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
        source = Path(work) / "in.svg"
        output = Path(work) / "out.png"
        shutil.copyfile(svg, source)
        command = [
            find_chrome(),
            "--headless=new",
            "--hide-scrollbars",
            "--force-device-scale-factor=1",
            "--default-background-color=FFFFFFFF",
            f"--user-data-dir={Path(work) / 'profile'}",
            f"--window-size={width},{height}",
            f"--screenshot={output}",
            source.as_uri(),
        ]
        try:
            subprocess.run(command, check=True, capture_output=True, timeout=120)
        except subprocess.SubprocessError as error:
            raise FigureError(f"Chrome không chuyển được SVG: {error}") from error
        if not output.is_file():
            raise FigureError("Chrome không tạo ra ảnh")
        shutil.copyfile(output, target)


def stitch(
    target: Path, region_width: float, left: float, width: float, height: float, tiles: list[str]
) -> None:
    """Join captures taken at different scroll positions and crop the figure.

    All lengths are in screen pixels, measured from the corner of the captured region.

    Args:
        target: PNG file to write.
        region_width: Width of the captured region on screen.
        left: Left edge of the diagram.
        width: Diagram width.
        height: Diagram height.
        tiles: Entries "<png path>@<diagram top>", from top to bottom.

    Raises:
        FigureError: If Pillow is missing, a tile is malformed or part of the diagram is uncovered.
    """
    try:
        from PIL import Image
    except ImportError as error:
        raise FigureError("cần Pillow: pip install pillow") from error
    if region_width <= 0:
        raise FigureError("--region-width phải lớn hơn 0")
    images = []
    for tile in tiles:
        path, separator, top = tile.rpartition("@")
        try:
            images.append((Image.open(path).convert("RGB"), float(top)))
        except (OSError, ValueError) as error:
            raise FigureError(f"{tile}: cần dạng <tệp png>@<mép trên của hình>") from error
    ratio = images[0][0].width / region_width
    first_top = images[0][1]
    canvas = Image.new("RGB", (images[0][0].width, round((first_top + height + CROP_MARGIN) * ratio)), "white")
    covered = 0
    for image, top in images:
        offset = round((first_top - top) * ratio)
        if offset > covered:
            raise FigureError(f"các ảnh chụp hở nhau tại pixel {covered}")
        canvas.paste(image, (0, offset))
        covered = max(covered, offset + image.height)
    if covered < round((first_top + height) * ratio):
        raise FigureError(f"ảnh chụp mới phủ {covered} trên {canvas.height} pixel")
    box = (
        max(0, round((left - CROP_MARGIN) * ratio)),
        max(0, round((first_top - CROP_MARGIN) * ratio)),
        min(canvas.width, round((left + width + CROP_MARGIN) * ratio)),
        canvas.height,
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    canvas.crop(box).save(target)


def build_parser() -> argparse.ArgumentParser:
    """Build the command line parser.

    Returns:
        The configured parser.
    """
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init")
    init.add_argument("--source", default="docs/diagrams/src")
    init.add_argument("--export", default="docs/diagrams/vp")
    init.add_argument("--install")
    commands.add_parser("limits")
    for command, count in (("check", "*"), ("install", "+")):
        sub = commands.add_parser(command)
        sub.add_argument("names", nargs=count)
        sub.add_argument("--scale", type=float, default=3.0)
    svg = commands.add_parser("svg2png")
    svg.add_argument("svg", type=Path)
    svg.add_argument("name")
    join = commands.add_parser("stitch")
    join.add_argument("name")
    for option in ("--region-width", "--left", "--width", "--height"):
        join.add_argument(option, type=float, required=True)
    join.add_argument("tiles", nargs="+")
    return parser


def run(args: argparse.Namespace) -> int:
    """Run one command.

    Args:
        args: Parsed command line.

    Returns:
        Exit code, 1 when a figure fails its check.

    Raises:
        FigureError: If the command cannot be completed.
    """
    if args.command == "init":
        print(init_project(Path.cwd(), args.source, args.export, args.install))
        return 0
    config = load_config(Path.cwd())
    if args.command == "limits":
        print_limits(config)
        return 0
    if args.command in ("check", "install"):
        if args.scale <= 0:
            raise FigureError("--scale phải lớn hơn 0")
        return int(not check_all(config, args.names, args.scale, args.command == "install"))
    config.paper_size(args.name)
    target = config.export_path(args.name)
    if args.command == "svg2png":
        svg_to_png(args.svg, target)
    else:
        stitch(target, args.region_width, args.left, args.width, args.height, args.tiles)
    print(target)
    return 0


def main() -> int:
    """Run the command line tool.

    Returns:
        Process exit code.
    """
    try:
        return run(build_parser().parse_args())
    except (FigureError, OSError) as error:
        print(f"Lỗi: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
