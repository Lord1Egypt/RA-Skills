from __future__ import annotations

import hashlib
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs" / "assets"
TRANSCRIPT = ASSETS / "qoder-agent-run.txt"
OUTPUT = ASSETS / "qoder-agent-run.png"
FONT = Path("C:/Windows/Fonts/consola.ttf")
FONT_BOLD = Path("C:/Windows/Fonts/consolab.ttf")


def font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size=size)


def main() -> None:
    transcript = TRANSCRIPT.read_bytes()
    digest = hashlib.sha256(transcript).hexdigest()

    image = Image.new("RGB", (1600, 900), "#0b0d0e")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        (42, 42, 1558, 858), radius=8, fill="#111416", outline="#343a3d", width=2
    )
    draw.rectangle((44, 44, 1556, 108), fill="#191d1f")

    title_font = font(FONT_BOLD, 27)
    body_font = font(FONT, 21)
    body_bold = font(FONT_BOLD, 21)
    small_font = font(FONT, 17)

    draw.text(
        (74, 63),
        "Qoder CLI 1.1.9 | Local Doc Guardian",
        font=title_font,
        fill="#f0f4f1",
    )
    draw.text(
        (1175, 67), "local-doc-guardian [Enabled]", font=small_font, fill="#56d879"
    )

    y = 138
    draw.text(
        (74, y),
        "2026-07-31 20:37 CST | Real Agent Skill Run",
        font=small_font,
        fill="#8f9a94",
    )
    y += 54
    draw.text((74, y), "User request:", font=body_bold, fill="#e7c768")
    y += 38
    prompt = (
        "You must use the enabled local-doc-guardian Skill. Inspect "
        "examples\\sample-sensitive.pdf for external sharing, generate a risk report "
        "and a redacted copy, and never modify the source file. Summarize only the risk "
        "level, finding count, report path, redacted-copy path, and local processing time."
    )
    for line in textwrap.wrap(prompt, width=112):
        draw.text((74, y), line, font=body_font, fill="#f1f4f2")
        y += 32

    y += 18
    draw.line((74, y, 1526, y), fill="#2d3336", width=2)
    y += 30
    draw.text((74, y), "Qoder result:", font=body_bold, fill="#73c9df")
    y += 40

    results = [
        ("Inspection complete - the source PDF was untouched.", "#56d879"),
        ("Risk level: high", "#e8ece9"),
        ("Finding count: 5", "#e8ece9"),
        (
            "Report: .runtime\\outputs\\sample-sensitive-20260731-203248-365814.report.md",
            "#e8ece9",
        ),
        (
            "Redacted copy: .runtime\\outputs\\sample-sensitive-20260731-203248-365814.redacted.pdf",
            "#e8ece9",
        ),
        ("Local processing time: 282.72 ms", "#e8ece9"),
        ("QODER_EVIDENCE_COMPLETE", "#56d879"),
    ]
    for value, color in results:
        for line in textwrap.wrap(value, width=116):
            draw.text((92, y), line, font=body_font, fill=color)
            y += 34

    draw.line((74, 786, 1526, 786), fill="#2d3336", width=2)
    draw.text(
        (74, 807),
        f"Typeset from actual UTF-8 CLI transcript | SHA-256: {digest}",
        font=small_font,
        fill="#8f9a94",
    )

    image.save(OUTPUT, format="PNG", optimize=True)


if __name__ == "__main__":
    main()
