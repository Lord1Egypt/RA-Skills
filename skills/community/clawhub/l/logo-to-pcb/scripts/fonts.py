"""Font lookup for silkscreen text. No hard-coded OS path: search common locations
per OS, fall back to Pillow's built-in font (with a warning, once)."""
from __future__ import annotations

import glob
import os
import sys
from functools import lru_cache

from PIL import ImageFont

# Bold sans first: silkscreen strokes must be >= 0.15 mm, bold survives that best.
_CANDIDATES = [
    # macOS
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Verdana Bold.ttf",
    "/System/Library/Fonts/Supplemental/Tahoma Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    # Linux
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/opentype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    # Windows
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/verdanab.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/calibrib.ttf",
]
_GLOBS = [
    os.path.expanduser("~/Library/Fonts/*Bold*.ttf"),
    os.path.expanduser("~/.fonts/*Bold*.ttf"),
    os.path.expanduser("~/.local/share/fonts/*Bold*.ttf"),
    "/usr/share/fonts/**/*Bold*.ttf",
]

_warned = False


@lru_cache(maxsize=1)
def find_font_path():
    """Path to a bold sans TrueType font, or None. $PCBART_FONT overrides."""
    env = os.environ.get("PCBART_FONT")
    if env == "none":              # force the built-in fallback (used by the tests)
        return None
    if env and os.path.isfile(env):
        return env
    for p in _CANDIDATES:
        if os.path.isfile(p):
            return p
    for g in _GLOBS:
        hits = sorted(glob.glob(g, recursive=True))
        # prefer plain sans over italic/condensed/mono
        hits = [h for h in hits if not any(k in h.lower() for k in ("italic", "oblique", "mono", "condensed", "narrow"))]
        if hits:
            return hits[0]
    return None


@lru_cache(maxsize=64)
def get_font(px: int):
    """FreeType font at pixel size px (anchors need FreeType)."""
    global _warned
    path = find_font_path()
    if path:
        try:
            return ImageFont.truetype(path, px)
        except OSError:
            pass
    if not _warned:
        print("warning: no TrueType font found (set PCBART_FONT=/path/to/bold.ttf); "
              "using Pillow's built-in font, silkscreen text may look plain", file=sys.stderr)
        _warned = True
    try:
        return ImageFont.load_default(size=px)   # Pillow >= 10.1, FreeType
    except TypeError:
        return ImageFont.load_default()          # very old Pillow: fixed size, no anchors


def font_used() -> str:
    return find_font_path() or "PIL built-in default"
