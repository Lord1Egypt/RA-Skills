"""可选中文字体定位与 Pillow 字体加载（基础层，供 media 与 ops 共用）。"""

from __future__ import annotations

import os
from pathlib import Path

from PIL import ImageFont

FONT_CANDIDATES = (
    "msyh.ttc",
    "msyhbd.ttc",
    "simhei.ttf",
    "simsun.ttc",
    "arialuni.ttf",
    "PingFang.ttc",
    "STHeiti Light.ttc",
    "Hiragino Sans GB.ttc",
    "NotoSansCJK-Regular.ttc",
    "wqy-zenhei.ttc",
)


def find_font_path() -> Path | None:
    """在常见系统字体目录查找可显示中文的字体。"""
    roots: list[Path] = []
    for env_key in ("WINDIR", "SystemRoot"):
        windir = os.environ.get(env_key)
        if windir:
            roots.append(Path(windir) / "Fonts")
            break
    roots.extend(
        [
            Path("/System/Library/Fonts"),
            Path("/Library/Fonts"),
            Path("/usr/share/fonts"),
            Path("/usr/local/share/fonts"),
            Path.home() / ".fonts",
        ]
    )
    for root in roots:
        if not root.is_dir():
            continue
        for name in FONT_CANDIDATES:
            candidate = root / name
            if candidate.is_file():
                return candidate
        for pattern in ("*.ttc", "*.ttf"):
            for candidate in sorted(root.rglob(pattern)):
                return candidate
    return None


def load_font(size: int) -> tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, bool]:
    """返回 (字体对象, 是否找到系统字体)。"""
    path = find_font_path()
    if path is not None:
        try:
            return ImageFont.truetype(str(path), size=size), True
        except OSError:
            pass
    return ImageFont.load_default(), False
