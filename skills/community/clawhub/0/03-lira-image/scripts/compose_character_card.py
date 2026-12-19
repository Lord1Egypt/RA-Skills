#!/usr/bin/env python3
"""Losslessly compose 16:9 6-Grid or 9:16 4-Grid Character Asset Card PNG without resampling source pixels.

Usage:
  16:9 6-Grid (6 PNGs: head-front, head-left, head-back, body-front, body-left, body-back):
    compose_character_card.py HF HL HB BF BL BB --layout 6grid_16_9 --output CARD.png --mapping MAP.json
  9:16 4-Grid (4 PNGs: head-front, head-left, body-front, body-back):
    compose_character_card.py HF HL BF BB --layout 4grid_9_16 --output CARD.png --mapping MAP.json
"""
import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

LAYOUT_META = {
    '6grid_16_9': {
        'cols': 3,
        'rows': 2,
        'views': ['head-front', 'head-left', 'head-back', 'body-front', 'body-left', 'body-back'],
        'labels': ['Front Head', 'Side Head', 'Back Head', 'Front Body', 'Side Body', 'Back Body'],
        'default_aspect': '16:9',
    },
    '4grid_9_16': {
        'cols': 2,
        'rows': 2,
        'views': ['head-front', 'head-left', 'body-front', 'body-back'],
        'labels': ['Front Head', 'Side Head', 'Front Body', 'Back Body'],
        'default_aspect': '9:16',
    },
}

ASPECT_RATIOS = {
    '16:9': (16, 9),
    '9:16': (9, 16),
}


def frame_native(image, width, height, mode, bg_color='#888888'):
    """Add studio-gray or edge-copied canvas only; every source pixel remains bit-identical."""
    left = (width - image.width) // 2
    right = width - image.width - left
    top = (height - image.height) // 2
    bottom = height - image.height - top
    frame = Image.new('RGBA', (width, height), bg_color)
    if mode == 'edge':
        for offset in range(left):
            frame.paste(image.crop((0, 0, 1, image.height)), (offset, top))
        for offset in range(right):
            frame.paste(image.crop((image.width - 1, 0, image.width, image.height)),
                        (left + image.width + offset, top))
        for offset in range(top):
            frame.paste(image.crop((0, 0, image.width, 1)), (left, offset))
        for offset in range(bottom):
            frame.paste(image.crop((0, image.height - 1, image.width, image.height)),
                        (left, top + image.height + offset))
        for box, corner in [
            ((0, 0, left, top), (0, 0)),
            ((left + image.width, 0, width, top), (image.width - 1, 0)),
            ((0, top + image.height, left, height), (0, image.height - 1)),
            ((left + image.width, top + image.height, width, height), (image.width - 1, image.height - 1)),
        ]:
            if box[0] < box[2] and box[1] < box[3]:
                frame.paste(image.getpixel(corner), box)
    frame.paste(image, (left, top))
    return frame, {
        'left': left,
        'right': right,
        'top': top,
        'bottom': bottom,
        'method': 'integer edge-background copy' if mode == 'edge' else 'neutral gray canvas',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sources', nargs='+', type=Path)
    parser.add_argument('--layout', choices=list(LAYOUT_META), default='6grid_16_9')
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--mapping', required=True, type=Path)
    parser.add_argument('--aspect-ratio', choices=['auto', '16:9', '9:16', 'native'], default='auto')
    parser.add_argument('--padding', choices=('edge', 'neutral'), default='neutral',
                        help='Use neutral (#888888) by default or edge if edges are pure backdrop.')
    parser.add_argument('--bg-color', default='#888888', help='Studio neutral mid-gray background color')
    parser.add_argument('--divider-color', default='#ffffff', help='Clean grid divider color')
    parser.add_argument('--labels', dest='show_labels', action='store_true', default=True)
    parser.add_argument('--no-labels', dest='show_labels', action='store_false')
    parser.add_argument('--font', type=Path)
    args = parser.parse_args()

    meta = LAYOUT_META[args.layout]
    expected_count = len(meta['views'])
    if len(args.sources) != expected_count:
        parser.error(f'Layout {args.layout} requires exactly {expected_count} source PNGs, got {len(args.sources)}.')
    if args.output.exists() or args.mapping.exists():
        parser.error('Choose new output and mapping paths; existing files are protected.')
    if args.output.resolve() == args.mapping.resolve():
        parser.error('Output and mapping must be different files.')

    images = []
    for index, path in enumerate(args.sources):
        with Image.open(path) as source:
            if source.format != 'PNG':
                parser.error(f'Source must be a PNG: {path}')
            source.load()
            if meta['views'][index].startswith('head-') and source.width != source.height:
                parser.error(f'Head/neck/shoulder images must be square: {path}')
            images.append(source.convert('RGBA'))

    label_font = None
    if args.show_labels:
        candidates = [args.font] if args.font else [
            Path('/System/Library/Fonts/Helvetica.ttc'),
            Path('/System/Library/Fonts/SFNS.ttf'),
            Path('/Library/Fonts/Arial.ttf'),
            Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
            Path('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'),
            Path('/System/Library/Fonts/PingFang.ttc'),
        ]
        font_path = next((p for p in candidates if p and p.is_file()), None)
        label_font = ImageFont.truetype(str(font_path), 30) if font_path else ImageFont.load_default()

    cols = meta['cols']
    head_count = cols
    margin = 24
    col_gap = 12
    row_gap = 24
    label_height = 44 if args.show_labels else 0

    min_frame_width = max(im.width for im in images)
    min_head_height = max(im.height for im in images[:head_count])
    min_body_height = max(im.height for im in images[head_count:])

    min_w = 2 * margin + cols * min_frame_width + (cols - 1) * col_gap
    min_h = 2 * margin + 2 * label_height + min_head_height + row_gap + min_body_height

    target_ratio_name = meta['default_aspect'] if args.aspect_ratio == 'auto' else args.aspect_ratio
    if target_ratio_name == 'native':
        width, height = min_w, min_h
        frame_width = min_frame_width
        head_height = min_head_height
        body_height = min_body_height
        margin_x, margin_y = margin, margin
    else:
        rw, rh = ASPECT_RATIOS[target_ratio_name]
        k = max(math.ceil(min_w / rw), math.ceil(min_h / rh))
        width = k * rw
        height = k * rh
        extra_w = width - min_w
        extra_col_w = extra_w // cols
        frame_width = min_frame_width + extra_col_w
        used_w = cols * frame_width + (cols - 1) * col_gap
        margin_x = (width - used_w) // 2

        extra_h = height - min_h
        extra_head_h = extra_h // 3
        extra_body_h = extra_h - extra_head_h
        head_height = min_head_height + extra_head_h
        body_height = min_body_height + extra_body_h
        margin_y = margin
        overflow_h = (2 * margin_y + 2 * label_height + head_height + row_gap + body_height) - height
        body_height -= overflow_h

    card = Image.new('RGBA', (width, height), args.divider_color)
    draw = ImageDraw.Draw(card)

    modules = []
    for index, (source, im) in enumerate(zip(args.sources, images)):
        row, column = divmod(index, cols)
        column_x = margin_x + column * (frame_width + col_gap)
        label_y = margin_y if row == 0 else margin_y + label_height + head_height + row_gap
        frame_y = label_y + label_height
        frame_height = head_height if row == 0 else body_height

        if args.show_labels:
            draw.rectangle([column_x, label_y, column_x + frame_width - 1, label_y + label_height - 1], fill='#2b2b2b')
            draw.text((column_x + 12, label_y + 6), f'{index + 1:02d} {meta["labels"][index]}', fill='#f2f2f2', font=label_font)

        frame, padding = frame_native(im, frame_width, frame_height, args.padding, bg_color=args.bg_color)
        x = column_x + padding['left']
        y = frame_y + padding['top']
        card.paste(frame, (column_x, frame_y))
        modules.append({
            'id': f'{index + 1:02d}',
            'view': meta['views'][index],
            'source': str(source.resolve()),
            'x': x,
            'y': y,
            'width': im.width,
            'height': im.height,
            'frame': {'x': column_x, 'y': frame_y, 'width': frame_width, 'height': frame_height},
            'padding': padding,
        })

    payload = {
        'layout': args.layout,
        'aspect_ratio': target_ratio_name,
        'card_size': [width, height],
        'modules': modules,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.mapping.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('xb') as handle:
        card.save(handle, format='PNG')
    with args.mapping.open('x', encoding='utf-8') as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    print(f'Saved {width}x{height} ({target_ratio_name}) {args.layout} card with {len(modules)} unscaled source regions: {args.output}')


if __name__ == '__main__':
    main()
