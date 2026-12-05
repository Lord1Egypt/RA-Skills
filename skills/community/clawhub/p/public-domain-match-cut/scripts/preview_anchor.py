#!/usr/bin/env python3
"""Draw each shot's anchor circle on a contact sheet so you can nudge cx, cy, r.

Usage:
  preview_anchor.py manifest.json
  preview_anchor.py manifest.json preview-anchors.png

Writes a contact sheet next to the manifest (default name: preview-anchors.png).
A circle that is off by about 3% will show as drift in the rendered cut; nudge
until the ring hugs the shape, then re-render.

Exit codes: 0 ok, 1 manifest or image problem.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import build_match_cut as b  # noqa: E402


def _font(size):
    font = b.find_font(size)
    return font


def draw_shot(shot, base, cell):
    """Return a cell-sized RGB tile with the source image, ring and label."""
    tile = Image.new("RGB", (cell, cell), (30, 30, 30))
    label = str(shot.get("file") or "?")
    path = base / shot["file"] if shot.get("file") else None
    d = ImageDraw.Draw(tile)
    font = _font(max(12, cell // 28))
    if path is None or not path.is_file():
        d.text((8, cell // 2), f"missing: {label}", font=font, fill=(240, 80, 80))
        return tile, False
    try:
        im = Image.open(path).convert("RGB")
    except Exception as exc:
        d.text((8, cell // 2), f"cannot open: {exc}", font=font, fill=(240, 80, 80))
        return tile, False
    margin = 18
    scale = (cell - margin) / max(im.size)
    w, h = max(1, round(im.width * scale)), max(1, round(im.height * scale))
    thumb = im.resize((w, h), Image.LANCZOS)
    ox, oy = (cell - w) // 2, (cell - h - 14) // 2
    tile.paste(thumb, (ox, oy))
    d = ImageDraw.Draw(tile)
    try:
        cx, cy, r = float(shot["cx"]) * scale, float(shot["cy"]) * scale, float(shot["r"]) * scale
    except (KeyError, TypeError, ValueError):
        d.text((8, 8), "missing cx, cy or r", font=font, fill=(240, 80, 80))
        return tile, False
    cx, cy = cx + ox, cy + oy
    width = max(2, cell // 200)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 0, 255), width=width)
    arm = max(6, cell // 40)
    d.line([cx - arm, cy, cx + arm, cy], fill=(0, 255, 0), width=width)
    d.line([cx, cy - arm, cx, cy + arm], fill=(0, 255, 0), width=width)
    name = Path(label).name
    bbox = d.textbbox((0, 0), name, font=font)
    tw = bbox[2] - bbox[0]
    d.rectangle([0, cell - 16, cell, cell], fill=(20, 20, 20))
    d.text(((cell - tw) / 2, cell - 15), name, font=font, fill=(230, 230, 230))
    return tile, True


def contact_sheet(manifest, base, cell=400):
    shots = manifest.get("shots") or []
    n = max(1, len(shots))
    cols = 3 if n <= 9 else 4
    rows = (n + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * cell), (245, 245, 245))
    ok = True
    for i, shot in enumerate(shots):
        tile, good = draw_shot(shot, base, cell)
        ok = ok and good
        sheet.paste(tile, ((i % cols) * cell, (i // cols) * cell))
    return sheet, ok, n


def main(argv):
    if len(argv) not in (2, 3) or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 1 if len(argv) not in (2, 3) else 0
    mpath = Path(argv[1])
    try:
        manifest = json.loads(mpath.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"cannot read manifest: {exc}", file=sys.stderr)
        return 1
    if not isinstance(manifest.get("shots"), list) or len(manifest["shots"]) < 1:
        print("manifest needs a shots list", file=sys.stderr)
        return 1
    out = Path(argv[2]) if len(argv) == 3 else mpath.parent / "preview-anchors.png"
    if not out.is_absolute():
        out = mpath.parent / out
    sheet, ok, n = contact_sheet(manifest, mpath.parent)
    sheet.save(out)
    print(f"wrote {out} ({n} shots)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
