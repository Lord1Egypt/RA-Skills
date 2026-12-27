#!/usr/bin/env python3
"""Deterministic post-processing for flat-marker-card skill.

Subcommands:
  prep      Convert image(s) to JPEG (< max MB) for ImageGen reference + 1200px preview.
  decorate Add flat solid-color 4-point sparkle stars / 5-point stars / round dots to color art.
  grid     Add hollow star/dot outlines + exact NxN grid lines to line art (no AI wobbly grids).

Coordinate system for positions (--stars, --dots, --sample-at):
  Positions are nx,ny in a 0-1000 normalized canvas (nx/1000*W, ny/1000*H).
  Radii r are in 1000ths of min(W,H) (e.g. r=22 -> radius = 0.022 * min(W,H)).

Shape specs:
  --stars "nx,ny,r,rot;nx,ny,r,rot;..."   (rot optional, default 0)
  --dots  "nx,ny,r;nx,ny,r;..."           (r is circle radius)
"""

import argparse
import io
import math
import os
import re
import tempfile
from PIL import Image, ImageDraw, ImageFont


def load_font(size):
    """Load a CJK-capable font on macOS / Windows / Linux with fallbacks."""
    candidates = [
        '/System/Library/Fonts/Hiragino Sans GB.ttc',
        '/System/Library/Fonts/STHeiti Medium.ttc',
        '/System/Library/Fonts/PingFang.ttc',
        '/System/Library/Fonts/Supplemental/Arial Unicode.ttf',
        '/Library/Fonts/Arial Unicode.ttf',
        'C:/Windows/Fonts/msyh.ttc',
        'C:/Windows/Fonts/msyhbd.ttc',
        'C:/Windows/Fonts/simhei.ttf',
        'C:/Windows/Fonts/simsun.ttc',
        '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
        '/usr/share/fonts/opentype/noto/NotoSansCJK-SC.ttc',
        '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc',
        '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
        '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    # Last resort: ask fontconfig for any font that covers Chinese.
    try:
        import subprocess
        out = subprocess.run(['fc-match', '-f', '%{file}', ':lang=zh'],
                             capture_output=True, text=True, timeout=5).stdout.strip()
        if out and os.path.exists(out):
            return ImageFont.truetype(out, size)
    except Exception:
        pass
    return ImageFont.load_default()


def parse_swatches(spec):
    """Parse '名字:#HEX;名字:#HEX' in painting order (1..N)."""
    out = []
    for item in spec.split(';'):
        item = item.strip()
        if not item:
            continue
        name, hx = item.split(':', 1)
        out.append((name.strip(), hex_to_rgb(hx)))
    return out


def wrap_text(text, font, draw, max_w):
    """Greedy word-wrap that also breaks CJK strings (no spaces) by character."""
    words = text.split(' ')
    if len(words) > 1:
        lines, cur = [], ''
        for wd in words:
            trial = (cur + ' ' + wd).strip()
            if draw.textlength(trial, font=font) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur); cur = wd
        if cur:
            lines.append(cur)
        return lines
    # CJK: no spaces — break per character
    lines, cur = [], ''
    for ch in text:
        if draw.textlength(cur + ch, font=font) <= max_w or not cur:
            cur += ch
        else:
            lines.append(cur); cur = ch
    if cur:
        lines.append(cur)
    return lines


def cmd_swatches(args):
    src = Image.open(args.input).convert('RGB')
    w, h = src.size
    u = w / 1000.0
    swatches = parse_swatches(args.swatches)
    if not swatches:
        raise SystemExit('--swatches is required')
    n = len(swatches)

    pad_x = 40 * u
    title_y = 26 * u
    sub_y = 66 * u
    chip_y = 104 * u
    chip_h = 56 * u
    label_y = chip_y + chip_h + 24 * u
    band_h = int(label_y + 36 * u)

    band_bg = (250, 248, 244)
    canvas = Image.new('RGB', (w, h + band_h), band_bg)
    canvas.paste(src, (0, 0))
    d = ImageDraw.Draw(canvas)

    # Separator line
    d.line([(0, h), (w, h)], fill=(214, 208, 196), width=max(2, int(1.5 * u)))

    lang = (args.lang or 'zh').lower()
    if lang.startswith('en'):
        default_title = f'Acrylic Paint Palette & Layering Order (paint 1 → {n} in sequence)'
        default_note = ('Acrylic is opaque and covers what is beneath, so layer strictly in order: '
                        'largest background first, then the subject and details, white highlights late, '
                        'gold dots and stars last. Let each layer dry before the next.')
    else:
        default_title = f'丙烯颜料色卡与叠色顺序（1 → {n} 依次上色）'
        default_note = '丙烯颜料不透明可覆盖，所以按 1→N 顺序叠色：先铺大背景，再画主体与局部，白色提亮靠后，金点/星星最后点缀；每层干透再叠下一层'
    title_text = args.title or default_title
    note_text = args.note or default_note

    f_title = load_font(int(20 * u))
    f_note = load_font(int(12.5 * u))
    f_label = load_font(int(15.5 * u))
    f_num = load_font(int(14 * u))
    ink = (42, 39, 36)
    sub_ink = (112, 106, 96)

    # Wrap the note to the canvas width so long English text does not run off the edge.
    note_lines = wrap_text(note_text, f_note, d, max(200, int(w - 2 * pad_x)))
    note_line_h = int(17 * u)
    if len(note_lines) > 1:
        # push chips down to make room for the extra lines
        extra = (len(note_lines) - 1) * note_line_h
        chip_y += extra
        label_y += extra
        band_h = int(label_y + 36 * u)
        canvas = Image.new('RGB', (w, h + band_h), band_bg)
        canvas.paste(src, (0, 0))
        d = ImageDraw.Draw(canvas)
        d.line([(0, h), (w, h)], fill=(214, 208, 196), width=max(2, int(1.5 * u)))

    d.text((pad_x, h + title_y), title_text, font=f_title, fill=ink)
    for i, line in enumerate(note_lines):
        d.text((pad_x, h + sub_y + i * note_line_h), line, font=f_note, fill=sub_ink)

    gap = 14 * u
    inner_w = w - 2 * pad_x
    chip_w = (inner_w - (n - 1) * gap) / n
    border_rgb = (178, 172, 162)

    for i, (name, rgb) in enumerate(swatches, 1):
        cx0 = pad_x + (i - 1) * (chip_w + gap)
        cx1 = cx0 + chip_w
        y0, y1 = h + chip_y, h + chip_y + chip_h
        d.rounded_rectangle([cx0, y0, cx1, y1], radius=int(8 * u), fill=rgb, outline=border_rgb, width=max(1, int(1.5 * u)))
        # Number badge top-left of chip
        br = 13 * u
        bcx, bcy = cx0 + br * 0.95, y0 + br * 0.95
        d.ellipse([bcx - br, bcy - br, bcx + br, bcy + br], fill=(40, 37, 34), outline=band_bg, width=max(1, int(1.2 * u)))
        d.text((bcx, bcy), str(i), font=f_num, fill=(255, 255, 255), anchor='mm')
        # Label below chip
        d.text(((cx0 + cx1) / 2, h + label_y), name, font=f_label, fill=ink, anchor='mm')

    save_sized(canvas, args.output, args.max_px, args.max_kb)
    if args.preview:
        pv = canvas.copy()
        pv.thumbnail((1400, 1600), Image.LANCZOS)
        pv.save(args.preview, quality=88)
        print(f'PREVIEW={args.preview}')
    print(f'SAVED={args.output} ({Image.open(args.output).size[0]}x{Image.open(args.output).size[1]}, {os.path.getsize(args.output) // 1024}KB)')

SS = 4  # supersampling factor for clean anti-aliased edges without PIL polygon hairlines


def hex_to_rgb(h):
    h = h.strip().lstrip('#')
    if len(h) != 6:
        raise ValueError(f'Invalid hex color: {h}')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def save_sized(img, out_path, max_px=None, max_kb=None, bg=(255, 255, 255)):
    """Save with an optional pixel cap and a hard byte budget.

    Order: cap the long edge to max_px, then (if still over max_kb) step the
    JPEG quality down. PNG output never quantizes — this art style has paper
    texture + thin grid lines that a palette would silently eat.
    """
    img = img.convert('RGB') if out_path.lower().endswith(('.jpg', '.jpeg')) else img
    if max_px:
        w, h = img.size
        scale = min(1.0, max_px / max(w, h))
        if scale < 1.0:
            img = img.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
    ext = out_path.lower().rsplit('.', 1)[-1]
    budget = max_kb * 1024 if max_kb else None
    if ext in ('jpg', 'jpeg'):
        q = 92
        while True:
            buf = io.BytesIO()
            img.save(buf, 'JPEG', quality=q, optimize=True, progressive=True)
            if not budget or len(buf.getvalue()) <= budget or q <= 40:
                break
            q -= 6
        with open(out_path, 'wb') as f:
            f.write(buf.getvalue())
    else:
        img.save(out_path, optimize=True)
        if budget and os.path.getsize(out_path) > budget:
            # Deliberately NOT shrinking or quantizing: this art has paper texture
            # and 1-2px grid lines; a palette eats the grid and downscaling below
            # ~1200px makes the tracing guide unusable. Tell the caller instead.
            print(f'WARN: {out_path} is {os.path.getsize(out_path) // 1024}KB > '
                  f'{max_kb}KB budget. PNG keeps texture losslessly; switch the '
                  f'output extension to .jpg to hit a byte budget.')
    return os.path.getsize(out_path)


def parse_stars(spec):
    if not spec:
        return []
    out = []
    for item in spec.split(';'):
        item = item.strip()
        if not item:
            continue
        parts = [float(v) for v in item.split(',')]
        nx, ny, r = parts[0], parts[1], parts[2]
        rot = parts[3] if len(parts) > 3 else 0.0
        out.append((nx, ny, r, rot))
    return out


def parse_dots(spec):
    if not spec:
        return []
    out = []
    for item in spec.split(';'):
        item = item.strip()
        if not item:
            continue
        nx, ny, r = [float(v) for v in item.split(',')]
        out.append((nx, ny, r))
    return out


def sparkle_path(cx, cy, r, rot_deg=0.0, n=40):
    """Smooth concave 4-point star path (sparkle)."""
    verts = []
    for i in range(8):
        ang = math.radians(rot_deg - 90 + i * 45)
        rr = r if i % 2 == 0 else r * 0.28
        verts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    tips = [verts[i] for i in range(0, 8, 2)]
    conc = [verts[i] for i in range(1, 8, 2)]
    path = []
    for i in range(4):
        A, C, B = tips[i], conc[i], tips[(i + 1) % 4]
        ctrl1 = (A[0] * 0.35 + C[0] * 0.65, A[1] * 0.35 + C[1] * 0.65)
        ctrl2 = (C[0] * 0.65 + B[0] * 0.35, C[1] * 0.65 + B[1] * 0.35)
        for k in range(n):
            t = k / float(n)
            path.append(((1 - t) ** 2 * A[0] + 2 * (1 - t) * t * ctrl1[0] + t ** 2 * C[0],
                         (1 - t) ** 2 * A[1] + 2 * (1 - t) * t * ctrl1[1] + t ** 2 * C[1]))
        for k in range(n):
            t = k / float(n)
            path.append(((1 - t) ** 2 * C[0] + 2 * (1 - t) * t * ctrl2[0] + t ** 2 * B[0],
                         (1 - t) ** 2 * C[1] + 2 * (1 - t) * t * ctrl2[1] + t ** 2 * B[1]))
    return path


def five_star_path(cx, cy, r, rot_deg=0.0):
    pts = []
    for i in range(10):
        ang = math.radians(rot_deg - 90 + i * 36)
        rr = r if i % 2 == 0 else r * 0.47
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    return pts


def star_shape_fn(points, star_mode):
    if star_mode == 5:
        return lambda cx, cy, r, rot: five_star_path(cx, cy, r, rot)
    return lambda cx, cy, r, rot: sparkle_path(cx, cy, r, rot)


def overlay_masked(base_img, mask, box_xy, color):
    layer = Image.new('RGBA', mask.size, color + (255,))
    layer.putalpha(mask)
    base_img.paste(layer, box_xy, layer)


def draw_filled_on_supersampled(base_img, local_pts, box_origin, box_size, color):
    mask = Image.new('L', (box_size[0] * SS, box_size[1] * SS), 0)
    md = ImageDraw.Draw(mask)
    md.polygon([((px - box_origin[0]) * SS, (py - box_origin[1]) * SS) for px, py in local_pts], fill=255)
    mask = mask.resize(box_size, Image.LANCZOS)
    overlay_masked(base_img, mask, (int(round(box_origin[0])), int(round(box_origin[1]))), color)


def draw_hollow_star(base_img, cx, cy, r, rot, star_mode, stroke_px, color):
    shape_fn = star_shape_fn(None, star_mode)
    pad = max(8, int(stroke_px * 4))
    half = r + pad
    box_size = (int(math.ceil(half * 2)), int(math.ceil(half * 2)))
    box_origin = (cx - half, cy - half)

    outer = Image.new('L', (box_size[0] * SS, box_size[1] * SS), 0)
    od = ImageDraw.Draw(outer)
    op = shape_fn(cx, cy, r, rot)
    od.polygon([((px - box_origin[0]) * SS, (py - box_origin[1]) * SS) for px, py in op], fill=255)
    # stroke around boundary on high-res mask (smooth curves -> no miter artifacts)
    od.line([((px - box_origin[0]) * SS, (py - box_origin[1]) * SS) for px, py in op + [op[0]]],
            fill=255, width=max(2, int(round(stroke_px * SS))), joint='curve')
    outer = outer.resize(box_size, Image.LANCZOS)

    # Interior protection: slightly shrunk inner shape stays paper-free (not covered)
    inner = Image.new('L', (box_size[0] * SS, box_size[1] * SS), 0)
    idr = ImageDraw.Draw(inner)
    shrink_r = max(0.0, r - stroke_px * 0.55)
    ip = shape_fn(cx, cy, shrink_r, rot)
    idr.polygon([((px - box_origin[0]) * SS, (py - box_origin[1]) * SS) for px, py in ip], fill=255)
    # Fill interior with opaque protection mask first? Better: subtract eroded interior so ring is clean
    inner = inner.resize(box_size, Image.LANCZOS)
    ring = Image.new('L', box_size, 0)
    op_px = outer.load()
    ip_px = inner.load()
    rg_px = ring.load()
    for yy in range(box_size[1]):
        for xx in range(box_size[0]):
            # ring = outer minus inner core -> keeps stroke band, interior untouched paper texture
            val = op_px[xx, yy] - ip_px[xx, yy]
            rg_px[xx, yy] = max(0, min(255, val))
    overlay_masked(base_img, ring, (int(round(box_origin[0])), int(round(box_origin[1]))), color)


def draw_hollow_dot(base_img, cx, cy, r, stroke_px, color):
    pad = max(8, int(stroke_px * 4))
    half = r + pad
    box_size = (int(math.ceil(half * 2)), int(math.ceil(half * 2)))
    box_origin = (cx - half, cy - half)
    outer = Image.new('L', (box_size[0] * SS, box_size[1] * SS), 0)
    od = ImageDraw.Draw(outer)
    # outer circle with outline width via concentric circles on high-res mask
    rr_out = (r + stroke_px * 0.5) * SS
    rr_in = max(0.0, (r - stroke_px * 0.5)) * SS
    ccx, ccy = (cx - box_origin[0]) * SS, (cy - box_origin[1]) * SS
    od.ellipse([ccx - rr_out, ccy - rr_out, ccx + rr_out, ccy + rr_out], fill=255)
    od.ellipse([ccx - rr_in, ccy - rr_in, ccx + rr_in, ccy + rr_in], fill=0)
    outer = outer.resize(box_size, Image.LANCZOS)
    overlay_masked(base_img, outer, (int(round(box_origin[0])), int(round(box_origin[1]))), color)


def resolve_color(img, spec, s_base):
    """spec is '#RRGGBB' or 'sample@nx,ny' to sample pixel from image."""
    if spec.startswith('sample@'):
        nx, ny = [float(v) for v in spec.split('@', 1)[1].split(',')]
        w, h = img.size
        return img.getpixel((int(nx / 1000 * w), int(ny / 1000 * h)))
    return hex_to_rgb(spec)


def cmd_prep(args):
    out_dir = args.out_dir
    os.makedirs(out_dir, exist_ok=True)
    inputs = [args.input] + ([args.input2] if args.input2 else [])
    for idx, p in enumerate(inputs, 1):
        im = Image.open(p).convert('RGB')
        w, h = im.size
        scale = min(1.0, 2048.0 / max(w, h))
        if scale < 1.0:
            im = im.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
        stem = os.path.splitext(os.path.basename(p))[0]
        jpg_path = os.path.join(out_dir, f'{stem}_ref{idx}.jpg')
        max_bytes = args.max_mb * 1024 * 1024
        quality = 92
        while True:
            im.save(jpg_path, quality=quality)
            if os.path.getsize(jpg_path) <= max_bytes or quality <= 60:
                break
            quality -= 6
        # preview JPEG <=1200px for ViewImage reliability
        pv = im.copy()
        pw, ph = pv.size
        pscale = min(1.0, 1200.0 / max(pw, ph))
        if pscale < 1.0:
            pv = pv.resize((int(pw * pscale), int(ph * pscale)), Image.LANCZOS)
        pv_path = os.path.join(out_dir, f'{stem}_preview{idx}.jpg')
        pv.save(pv_path, quality=85)
        print(f'REF_JPG={jpg_path} ({os.path.getsize(jpg_path) // 1024}KB, q={quality})')
        print(f'PREVIEW={pv_path}')


def cmd_decorate(args):
    img = Image.open(args.input).convert('RGB')
    w, h = img.size
    rbase = min(w, h)
    if args.stars:
        if not args.star_color:
            raise SystemExit('--star-color required when --stars given')
        sc = resolve_color(img, args.star_color, rbase)
        for nx, ny, r, rot in parse_stars(args.stars):
            cx, cy, R = nx / 1000 * w, ny / 1000 * h, r / 1000 * rbase
            pad = 12
            box_size = (int(math.ceil(R * 2 + pad * 2)), int(math.ceil(R * 2 + pad * 2)))
            box_origin = (cx - box_size[0] / 2, cy - box_size[1] / 2)
            fn = star_shape_fn(None, args.star_points)
            draw_filled_on_supersampled(img, fn(cx, cy, R, rot), box_origin, box_size, sc)
    if args.dots:
        if not args.dot_color:
            raise SystemExit('--dot-color required when --dots given')
        dc = resolve_color(img, args.dot_color, rbase)
        for nx, ny, r in parse_dots(args.dots):
            cx, cy, R = nx / 1000 * w, ny / 1000 * h, r / 1000 * rbase
            draw_hollow_dot_solid(img, cx, cy, R, dc)
    kb = save_sized(img, args.output, args.max_px, args.max_kb)
    print(f'SAVED={args.output} ({os.path.getsize(args.output) // 1024}KB)')


def draw_hollow_dot_solid(base_img, cx, cy, r, color):
    pad = 8
    half = r + pad
    box_size = (int(math.ceil(half * 2)), int(math.ceil(half * 2)))
    box_origin = (cx - half, cy - half)
    mask = Image.new('L', (box_size[0] * SS, box_size[1] * SS), 0)
    md = ImageDraw.Draw(mask)
    ccx, ccy, rr = (cx - box_origin[0]) * SS, (cy - box_origin[1]) * SS, r * SS
    md.ellipse([ccx - rr, ccy - rr, ccx + rr, ccy + rr], fill=255)
    mask = mask.resize(box_size, Image.LANCZOS)
    overlay_masked(base_img, mask, (int(round(box_origin[0])), int(round(box_origin[1]))), color)


def cmd_grid(args):
    img = Image.open(args.input).convert('RGB')
    w, h = img.size
    rbase = min(w, h)
    stroke_px = args.stroke_width if args.stroke_width else max(3, round(rbase / 500))
    ink = hex_to_rgb(args.ink_color)
    if args.stars:
        for nx, ny, r, rot in parse_stars(args.stars):
            draw_hollow_star(img, nx / 1000 * w, ny / 1000 * h, r / 1000 * rbase, rot, args.star_points, stroke_px, ink)
    if args.dots:
        for nx, ny, r in parse_dots(args.dots):
            draw_hollow_dot(img, nx / 1000 * w, ny / 1000 * h, r / 1000 * rbase, stroke_px, ink)
    if args.grid_n and args.grid_n > 1:
        gc = hex_to_rgb(args.grid_color)
        gw = args.grid_width if args.grid_width else max(2, round(rbase / 512))
        d = ImageDraw.Draw(img)
        for i in range(1, args.grid_n):
            xx = round(w * i / args.grid_n)
            yy = round(h * i / args.grid_n)
            d.line([(xx, 0), (xx, h)], fill=gc, width=gw)
            d.line([(0, yy), (w, yy)], fill=gc, width=gw)
    save_sized(img, args.output, args.max_px, args.max_kb)
    if args.preview:
        pv = img.copy()
        pv.thumbnail((1200, 1200), Image.LANCZOS)
        pv.save(args.preview, quality=85)
        print(f'PREVIEW={args.preview}')
    print(f'SAVED={args.output} ({os.path.getsize(args.output) // 1024}KB)')


def _add_size_args(sp):
    sp.add_argument('--max-px', type=int, default=1600,
                    help='cap long edge to this many px (0 = no cap); default 1600')
    sp.add_argument('--max-kb', type=int, default=0,
                    help='byte budget; JPEG steps quality down to meet it, PNG only warns (0 = no budget)')


def main():
    p = argparse.ArgumentParser(description='flat-marker-card deterministic post-processing')
    sub = p.add_subparsers(dest='cmd', required=True)

    p1 = sub.add_parser('prep', help='Convert to <max MB JPG for ImageGen ref + 1200px preview')
    p1.add_argument('--input', required=True)
    p1.add_argument('--input2')
    p1.add_argument('--out-dir', default=tempfile.gettempdir())
    p1.add_argument('--max-mb', type=float, default=4.5)
    p1.set_defaults(func=cmd_prep)

    p2 = sub.add_parser('decorate', help='Add solid stars and/or solid dots to color art')
    p2.add_argument('--input', required=True)
    p2.add_argument('--output', required=True)
    p2.add_argument('--star-points', type=int, default=4, choices=[4, 5])
    p2.add_argument('--stars', default='', help='"nx,ny,r,rot;..." in 0-1000 coords')
    p2.add_argument('--star-color', default='', help='"#RRGGBB" or "sample@nx,ny"')
    p2.add_argument('--dots', default='', help='"nx,ny,r;..." in 0-1000 coords')
    p2.add_argument('--dot-color', default='')
    _add_size_args(p2)
    p2.set_defaults(func=cmd_decorate)

    p3 = sub.add_parser('grid', help='Add hollow stars/dots + exact NxN grid to line art')
    p3.add_argument('--input', required=True)
    p3.add_argument('--output', required=True)
    p3.add_argument('--grid-n', type=int, default=3, help='3 = 3x3 grid (2 vertical + 2 horizontal); 0 = no grid')
    p3.add_argument('--grid-color', default='#BA3E34')
    p3.add_argument('--grid-width', type=int, default=0)
    p3.add_argument('--stroke-width', type=int, default=0)
    p3.add_argument('--ink-color', default='#5F5A55')
    p3.add_argument('--star-points', type=int, default=4, choices=[4, 5])
    p3.add_argument('--stars', default='', help='same stars spec as color image for exact match')
    p3.add_argument('--dots', default='', help='"nx,ny,r;..." for extra hollow circles on line art')
    p3.add_argument('--preview', default='', help='optional path to save <=1200px JPG preview')
    _add_size_args(p3)
    p3.set_defaults(func=cmd_grid)

    p4 = sub.add_parser('swatches', help='Append numbered color swatch strip (painting order) to color art')
    p4.add_argument('--input', required=True, help='final color artwork PNG')
    p4.add_argument('--output', required=True)
    p4.add_argument('--swatches', required=True, help='"颜色名:#HEX;颜色名:#HEX" listed IN painting order 1..N')
    p4.add_argument('--title', default='')
    p4.add_argument('--note', default='')
    p4.add_argument('--lang', default='zh', choices=['zh', 'en'],
                    help='language for default title/note text and the "painting order" phrasing (default zh). '
                         'Ignored when --title/--note are given.')
    p4.add_argument('--preview', default='', help='optional path to save preview JPG')
    _add_size_args(p4)
    p4.set_defaults(func=cmd_swatches)

    args = p.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
