from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any

from common import ToolError, ensure_dir, log, require


FRAME_RE = re.compile(r"^frame_(\d+)s\.jpg$")
SHEET_RE = re.compile(r"^contact_sheet_(\d+)\.jpg$")


def _load_font(size: int, configured_path: str | None):
    from PIL import ImageFont

    if configured_path:
        font_path = Path(configured_path).expanduser()
        if not font_path.is_file():
            raise ToolError(f"Configured label font was not found: {font_path}")
        return ImageFont.truetype(str(font_path), size=size)
    for name in ("DejaVuSans.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size=size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def extract_frames(
    media_path: str | Path,
    output_dir: str | Path,
    config: dict[str, Any],
) -> tuple[Path, Path]:
    try:
        import av
        from PIL import Image, ImageDraw
    except ImportError as exc:
        raise ToolError(
            "PyAV and Pillow are required. Run: python -m pip install -r scripts/requirements.txt"
        ) from exc

    media = Path(media_path).expanduser().resolve()
    if not media.is_file():
        raise ToolError(f"Video file not found: {media}")
    destination = ensure_dir(output_dir)
    frame_settings = config["frames"]
    paths = config["paths"]
    frames_dir = ensure_dir(destination / paths["frames_dir"])
    sheets_dir = ensure_dir(destination / paths["contact_sheets_dir"])
    interval = float(require(frame_settings, "interval_seconds", "frames"))
    quality = int(require(frame_settings, "jpeg_quality", "frames"))
    if interval <= 0:
        raise ToolError("frames.interval_seconds must be greater than zero.")

    for stale in frames_dir.glob("frame_*s.jpg"):
        if FRAME_RE.match(stale.name):
            stale.unlink()
    for stale in sheets_dir.glob("contact_sheet_*.jpg"):
        if SHEET_RE.match(stale.name):
            stale.unlink()

    saved: list[tuple[float, Path]] = []
    next_target = 0.0
    log(f"Extracting frames every {interval:g}s.")
    try:
        with av.open(str(media)) as container:
            if not container.streams.video:
                raise ToolError("The media file has no video stream.")
            stream = container.streams.video[0]
            stream.thread_type = "AUTO"
            for frame in container.decode(stream):
                if frame.time is None:
                    continue
                timestamp = float(frame.time)
                if timestamp + 0.0001 < next_target:
                    continue
                image = frame.to_image()
                frame_path = frames_dir / f"frame_{int(round(timestamp)):04d}s.jpg"
                if frame_path.exists():
                    next_target += interval
                    continue
                image.save(frame_path, format="JPEG", quality=quality, optimize=True)
                saved.append((timestamp, frame_path))
                next_target += interval
    except ToolError:
        raise
    except Exception as exc:
        raise ToolError(f"Frame extraction failed: {exc}") from exc

    if not saved:
        raise ToolError("No video frames were extracted.")

    columns = int(require(frame_settings, "contact_sheet_columns", "frames"))
    images_per_sheet = int(require(frame_settings, "images_per_sheet", "frames"))
    thumb_width = int(require(frame_settings, "thumb_width", "frames"))
    gap = int(require(frame_settings, "gap_px", "frames"))
    margin = int(require(frame_settings, "margin_px", "frames"))
    font_size = int(require(frame_settings, "label_font_size", "frames"))
    font_path = frame_settings.get("label_font_path")
    if columns < 1 or images_per_sheet < 1 or thumb_width < 80:
        raise ToolError("Invalid contact sheet layout settings.")
    font = _load_font(font_size, font_path)

    sheet_paths: list[Path] = []
    with Image.open(saved[0][1]) as first_image:
        aspect = first_image.height / first_image.width
    thumb_height = int(round(thumb_width * aspect))
    label_height = font_size + 8
    cell_width = thumb_width
    cell_height = thumb_height + label_height
    for sheet_index in range(0, len(saved), images_per_sheet):
        group = saved[sheet_index : sheet_index + images_per_sheet]
        rows = math.ceil(len(group) / columns)
        sheet_width = margin * 2 + columns * cell_width + (columns - 1) * gap
        sheet_height = margin * 2 + rows * cell_height + (rows - 1) * gap
        sheet = Image.new("RGB", (sheet_width, sheet_height), (24, 24, 24))
        draw = ImageDraw.Draw(sheet)
        for position, (timestamp, frame_path) in enumerate(group):
            row = position // columns
            column = position % columns
            x = margin + column * (cell_width + gap)
            y = margin + row * (cell_height + gap)
            with Image.open(frame_path) as source:
                thumbnail = source.convert("RGB")
                thumbnail.thumbnail((thumb_width, thumb_height), Image.Resampling.LANCZOS)
                offset_x = x + (thumb_width - thumbnail.width) // 2
                sheet.paste(thumbnail, (offset_x, y))
            label = f"{int(round(timestamp)) // 60:02d}:{int(round(timestamp)) % 60:02d}"
            draw.text((x + 4, y + thumb_height + 2), label, fill=(255, 255, 255), font=font)
        sheet_number = sheet_index // images_per_sheet + 1
        sheet_path = sheets_dir / f"contact_sheet_{sheet_number:04d}.jpg"
        sheet.save(sheet_path, format="JPEG", quality=quality, optimize=True)
        sheet_paths.append(sheet_path)

    log(f"saved {len(saved)} frames to {frames_dir}")
    log(f"saved {len(sheet_paths)} contact sheets to {sheets_dir}")
    return frames_dir, sheets_dir
