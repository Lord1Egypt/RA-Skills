from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


def hex_color(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    if len(value) != 6:
        raise argparse.ArgumentTypeError("Color must use #RRGGBB.")
    return tuple(int(value[index : index + 2], 16) for index in (0, 2, 4))


def find_font(explicit: Path | None) -> str | None:
    candidates = []
    if explicit:
        candidates.append(str(explicit))
    candidates.extend(
        [
            r"C:\Windows\Fonts\segoeuil.ttf",
            r"C:\Windows\Fonts\arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    return next((candidate for candidate in candidates if Path(candidate).exists()), None)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Crop a hero image for a WeChat cover and optionally add a panel."
    )
    parser.add_argument("--hero", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=546)
    parser.add_argument("--panel-width", type=int, default=0)
    parser.add_argument("--panel-color", type=hex_color, default=hex_color("#111111"))
    parser.add_argument("--wordmark", default="")
    parser.add_argument("--wordmark-color", type=hex_color, default=hex_color("#FFFFFF"))
    parser.add_argument("--font-size", type=int, default=56)
    parser.add_argument("--font", type=Path)
    args = parser.parse_args()

    if args.width <= 0 or args.height <= 0:
        raise ValueError("Width and height must be positive.")
    if args.panel_width < 0 or args.panel_width >= args.width:
        raise ValueError("Panel width must be between 0 and the cover width.")

    hero = Image.open(args.hero).convert("RGB")
    hero_width = args.width - args.panel_width
    hero = ImageOps.fit(
        hero,
        (hero_width, args.height),
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.5),
    )

    canvas = Image.new("RGB", (args.width, args.height), args.panel_color)
    canvas.paste(hero, (args.panel_width, 0))

    if args.panel_width > 0 and args.wordmark:
        draw = ImageDraw.Draw(canvas)
        font_path = find_font(args.font)
        font = (
            ImageFont.truetype(font_path, args.font_size)
            if font_path
            else ImageFont.load_default()
        )
        box = draw.textbbox((0, 0), args.wordmark, font=font)
        text_height = box[3] - box[1]
        text_x = max(24, (args.panel_width - (box[2] - box[0])) // 2)
        text_y = max(24, (args.height - text_height) // 2)
        draw.text(
            (text_x, text_y),
            args.wordmark,
            font=font,
            fill=args.wordmark_color,
        )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    suffix = args.out.suffix.lower()
    if suffix in {".jpg", ".jpeg"}:
        canvas.save(args.out, quality=95)
    else:
        canvas.save(args.out)
    print(args.out.resolve())


if __name__ == "__main__":
    main()
