"""media.contact-sheet：按分页拼图生成联系表与 index.json。"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from ..contracts import (
    abs_path,
    check_input_file,
    cleanup_temp,
    ensure_out_dir,
    load_json,
    replace_temp,
    success_envelope,
    temp_output_path,
    write_json,
)
from ..defaults import CONTACT_CELL_WIDTH, CONTACT_COLS, CONTACT_ROWS
from ..errors import SegError
from ..fonts import load_font
from .common import decode_image_or_die


def _fit_image(img: Image.Image, max_w: int, max_h: int) -> Image.Image:
    copy = img.copy()
    copy.thumbnail((max(1, max_w), max(1, max_h)), Image.Resampling.LANCZOS)
    return copy


def _load_items(items_path: str) -> list[dict[str, Any]]:
    raw_items = load_json(items_path)
    if not isinstance(raw_items, list) or not raw_items:
        raise SegError(
            "INPUT_INVALID",
            "items JSON 必须是非空数组",
            hint="每项包含 image，以及可选 label/caption/group",
            details={"path": abs_path(items_path)},
        )
    items: list[dict[str, Any]] = []
    for index, entry in enumerate(raw_items):
        if not isinstance(entry, dict) or not isinstance(entry.get("image"), str):
            raise SegError("INPUT_INVALID", "items 项格式错误", details={"index": index})
        image_path = check_input_file(entry["image"])
        label = entry.get("label")
        caption = entry.get("caption")
        if label is not None and not isinstance(label, str):
            raise SegError("INPUT_INVALID", "item.label 必须是字符串", details={"index": index})
        if caption is not None and not isinstance(caption, str):
            raise SegError("INPUT_INVALID", "item.caption 必须是字符串", details={"index": index})
        items.append(
            {
                "index": index,
                "image": image_path,
                "label": label or "",
                "caption": caption or "",
            }
        )
    return items


def _render_sheet(
    page_items: list[dict[str, Any]],
    *,
    page: int,
    cols: int,
    rows: int,
    cell_w: int,
    cell_h: int,
    row_h: int,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
) -> tuple[Image.Image, list[dict[str, Any]]]:
    sheet = Image.new("RGB", (cols * cell_w, rows * row_h), (245, 245, 245))
    draw = ImageDraw.Draw(sheet)
    page_index_items: list[dict[str, Any]] = []
    for offset, item in enumerate(page_items):
        row, col = divmod(offset, cols)
        cell_x = col * cell_w
        cell_y = row * row_h
        img = decode_image_or_die(item["image"])
        fitted = _fit_image(img, cell_w - 8, cell_h - 8)
        paste_x = cell_x + (cell_w - fitted.width) // 2
        paste_y = cell_y + (cell_h - fitted.height) // 2
        if fitted.mode == "RGBA" or (fitted.mode == "P" and "transparency" in fitted.info):
            rgba = fitted.convert("RGBA")
            sheet.paste(rgba, (paste_x, paste_y), rgba)
        else:
            sheet.paste(fitted.convert("RGB"), (paste_x, paste_y))
        text = item["label"] or item["caption"] or f"#{item['index']}"
        draw.text((cell_x + 4, cell_y + cell_h + 2), text, fill=(20, 20, 20), font=font)
        page_index_items.append(
            {
                "index": item["index"],
                "image": abs_path(item["image"]),
                "label": item["label"],
                "caption": item["caption"],
                "sheet": page,
                "row": row,
                "col": col,
            }
        )
    return sheet, page_index_items


def _save_sheet(sheet: Image.Image, dest: Path) -> None:
    tmp = temp_output_path(dest)
    try:
        sheet.save(tmp, format="JPEG", quality=92)
        replace_temp(tmp, dest)
    except OSError as exc:
        cleanup_temp(tmp)
        raise SegError("INTERNAL_ERROR", f"写入联系表失败：{dest.name}", details={"error": str(exc)}) from exc


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("contact-sheet", help="按 items JSON 生成多页联系表")
    parser.add_argument("--items", required=True, help="items JSON 路径：[{image,label,caption,group?}]")
    parser.add_argument("--out", required=True, help="输出目录")
    parser.add_argument("--cols", type=int, default=CONTACT_COLS, help="每页列数")
    parser.add_argument("--rows", type=int, default=CONTACT_ROWS, help="每页行数")
    parser.add_argument("--cell-width", type=int, default=CONTACT_CELL_WIDTH, help="单元格宽度")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    if args.cols < 1 or args.rows < 1:
        raise SegError("USAGE_INVALID", "--cols 与 --rows 必须大于等于 1")
    if args.cell_width < 32:
        raise SegError("USAGE_INVALID", "--cell-width 必须大于等于 32")
    items = _load_items(args.items)
    out_dir = Path(args.out)
    ensure_out_dir(out_dir, args.force)
    cell_w = int(args.cell_width)
    cell_h = max(2, round(cell_w * 9 / 16))
    caption_h = max(28, cell_w // 10)
    row_h = cell_h + caption_h
    per_page = args.cols * args.rows
    font, font_found = load_font(max(12, cell_w // 20))
    warnings: list[str] = []
    if not font_found:
        warnings.append("未找到中文字体，联系表标签使用 Pillow 默认字体（可能无法显示 CJK 字符）")

    sheets: list[dict[str, Any]] = []
    index_items: list[dict[str, Any]] = []
    page_count = (len(items) + per_page - 1) // per_page
    for page in range(page_count):
        start = page * per_page
        sheet, page_items = _render_sheet(
            items[start : start + per_page],
            page=page,
            cols=args.cols,
            rows=args.rows,
            cell_w=cell_w,
            cell_h=cell_h,
            row_h=row_h,
            font=font,
        )
        dest = out_dir / f"contact_{page:02d}.jpg"
        _save_sheet(sheet, dest)
        sheets.append({"path": abs_path(dest), "cell_count": len(page_items)})
        index_items.extend(page_items)

    index_payload: dict[str, Any] = {
        "kind": "contact_sheet",
        "version": 1,
        "sheets": sheets,
        "items": index_items,
        "warnings": warnings,
    }
    write_json(out_dir / "index.json", index_payload, force=True)
    return success_envelope(
        out_dir=abs_path(out_dir),
        summary={"sheets": len(sheets), "items": len(items), "cols": args.cols, "rows": args.rows},
        warnings=warnings,
    )
