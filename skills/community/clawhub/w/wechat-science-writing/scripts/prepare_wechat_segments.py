from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path


PARAGRAPH_STYLE = (
    "margin:0 0 20px 0;font-size:16px;line-height:1.9;color:#333333;"
    "letter-spacing:0.2px;text-align:justify;"
)
HEADING_STYLE = (
    "margin:34px 0 18px 0;font-size:21px;line-height:1.55;color:#111111;"
    "font-weight:700;letter-spacing:0.2px;"
)
CAPTION_STYLE = (
    "margin:8px 0 26px 0;font-size:13px;line-height:1.7;color:#888888;"
    "text-align:center;"
)
REFERENCE_STYLE = (
    "margin:0 0 12px 0;font-size:13px;line-height:1.75;color:#777777;"
    "word-break:break-word;"
)


def inline_markup(value: str) -> str:
    value = html.escape(value)
    value = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", value)
    value = re.sub(r"\*(.+?)\*", r"<em>\1</em>", value)
    return re.sub(
        r"(https://[^\s<]+)",
        r'<a href="\1" style="color:#576b95;text-decoration:none;">\1</a>',
        value,
    )


def paragraph(block: str) -> str:
    style = REFERENCE_STYLE if re.match(r"^\[\d+\]", block) else PARAGRAPH_STYLE
    return f'<p style="{style}">{inline_markup(block)}</p>'


def reading_prompt(word_count: int | None, outline: list[str]) -> str:
    if word_count is None and not outline:
        return ""
    title = (
        f"本文约 {word_count} 字，核心结构如下："
        if word_count is not None
        else "核心结构如下："
    )
    bullets = "".join(
        f'<p style="margin:0 0 4px 0;">• {inline_markup(item)}</p>'
        for item in outline
    )
    return (
        '<table style="border:1px solid #e8e8e8;border-collapse:collapse;'
        'width:100%;background:#fafafa;margin:0 0 28px 0;"><tbody><tr>'
        '<td style="padding:18px 20px;font-size:15px;line-height:1.85;'
        f'color:#555555;"><p style="margin:0 0 10px 0;"><strong>{title}</strong></p>'
        f"{bullets}</td></tr></tbody></table>"
    )


def parse_article(path: Path, intro_html: str) -> dict:
    lines = path.read_text(encoding="utf-8").splitlines()
    title = next((line[2:].strip() for line in lines if line.startswith("# ")), "")
    if not title:
        raise ValueError("Markdown must contain a level-1 title.")

    blocks: list[tuple[str, str]] = []
    buffer: list[str] = []

    def flush_paragraphs() -> None:
        nonlocal buffer
        value = " ".join(item.strip() for item in buffer if item.strip()).strip()
        if value:
            blocks.append(("html", paragraph(value)))
        buffer = []

    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line or line.startswith("# "):
            flush_paragraphs()
            index += 1
            continue
        if line.startswith("## "):
            flush_paragraphs()
            heading = line[3:].strip()
            rule = (
                '<hr style="border:0;border-top:1px solid #e5e5e5;margin:34px 0 26px 0;">'
                if heading == "参考文献"
                else ""
            )
            blocks.append(
                ("html", f'{rule}<h2 style="{HEADING_STYLE}">{inline_markup(heading)}</h2>')
            )
            index += 1
            continue
        image_match = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", line)
        if image_match:
            flush_paragraphs()
            alt, image_path = image_match.groups()
            index += 1
            while index < len(lines) and not lines[index].strip():
                index += 1
            caption = ""
            if index < len(lines) and lines[index].strip().startswith("*图"):
                caption_text = lines[index].strip().strip("*")
                caption = f'<p style="{CAPTION_STYLE}">{inline_markup(caption_text)}</p>'
                index += 1
            blocks.append(
                (
                    "image",
                    json.dumps(
                        {
                            "path": str((path.parent / image_path).resolve()),
                            "alt": alt,
                            "caption": caption,
                        },
                        ensure_ascii=False,
                    ),
                )
            )
            continue
        buffer.append(line)
        index += 1
    flush_paragraphs()

    image_indexes = [i for i, block in enumerate(blocks) if block[0] == "image"]
    if not image_indexes:
        body = "".join(value for kind, value in blocks if kind == "html")
        return {"title": title, "before_first_image": intro_html + body, "images": []}

    first_image = image_indexes[0]
    before = intro_html + "".join(
        value for kind, value in blocks[:first_image] if kind == "html"
    )
    images: list[dict] = []
    index = first_image
    while index < len(blocks):
        if blocks[index][0] != "image":
            index += 1
            continue
        image = json.loads(blocks[index][1])
        after_parts = [image["caption"]]
        index += 1
        while index < len(blocks) and blocks[index][0] != "image":
            after_parts.append(blocks[index][1])
            index += 1
        images.append(
            {
                "path": image["path"],
                "alt": image["alt"],
                "after_html": "".join(after_parts),
            }
        )
    return {"title": title, "before_first_image": before, "images": images}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Render Markdown into WeChat-ready HTML segments."
    )
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--word-count", type=int)
    parser.add_argument("--outline", action="append", default=[])
    parser.add_argument("--summary", default="")
    args = parser.parse_args()

    intro = reading_prompt(args.word_count, args.outline)
    result = parse_article(args.input.resolve(), intro)
    result["summary"] = args.summary
    result["reading_prompt_html"] = intro
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {args.output.resolve()}")
    print(f"Title: {result['title']}")
    print(f"Images: {len(result['images'])}")


if __name__ == "__main__":
    main()
