#!/usr/bin/env python3
"""Render HTML slides to App Store screenshots: exact 1290x2796 RGB PNGs.

    python3 render-aso.py slide1.html slide2.html slide3.html -o out/
    python3 render-aso.py --compare out/option-1 out/option-2 out/option-3 -o out/compare_options.png

Uses headless Chrome / Chromium (auto-detected, or pass --chrome). With Pillow installed the
alpha channel is stripped and, given 3+ slides, a search_3up_preview.png is stitched.
"""
import argparse
import glob
import os
import shutil
import struct
import subprocess
import sys
import tempfile

W, H = 1290, 2796

try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = ImageDraw = None


def find_chrome():
    for name in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser'):
        if shutil.which(name):
            return shutil.which(name)
    home = os.path.expanduser('~')
    candidates = ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                  '/Applications/Chromium.app/Contents/MacOS/Chromium']
    for cache in ('.cache/ms-playwright', 'Library/Caches/ms-playwright'):
        for exe in ('chrome', 'chrome-headless-shell', 'Chromium', 'Google Chrome for Testing'):
            candidates += sorted(glob.glob(os.path.join(home, cache, '**', exe), recursive=True), reverse=True)
    for path in candidates:
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None


def png_size(path):
    with open(path, 'rb') as f:
        return struct.unpack('>II', f.read(24)[16:24])


def render(chrome, html, png):
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([chrome, '--headless', '--no-sandbox', '--disable-gpu', '--hide-scrollbars',
                        '--force-device-scale-factor=1', '--window-size=%d,%d' % (W, H),
                        '--user-data-dir=' + profile, '--screenshot=' + png,
                        'file://' + os.path.abspath(html)],
                       check=True, timeout=120, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if Image:
        with Image.open(png) as im:
            im.convert('RGB').save(png)
    if png_size(png) != (W, H):
        sys.exit('error: %s is %dx%d, expected %dx%d' % ((png,) + png_size(png) + (W, H)))


def preview_3up(pngs, out):
    """First three slides side by side at search-result thumbnail scale."""
    tw, gap = 330, 24
    th = tw * H // W
    sheet = Image.new('RGB', (3 * tw + 4 * gap, th + 2 * gap), 'white')
    for i, png in enumerate(pngs[:3]):
        with Image.open(png) as im:
            sheet.paste(im.resize((tw, th), Image.LANCZOS), (gap + i * (tw + gap), gap))
    sheet.save(out)


def compare_grid(dirs, out):
    """Stitch multiple rendered option directories into one labeled comparison sheet."""
    if not Image:
        sys.exit('error: --compare requires Pillow (pip install pillow)')
    rows = []
    for d in dirs:
        pngs = sorted(p for p in glob.glob(os.path.join(d, '*.png'))
                      if os.path.basename(p) not in ('search_3up_preview.png', os.path.basename(out)))[:5]
        if pngs:
            rows.append((os.path.basename(os.path.normpath(d)), pngs))
    if not rows:
        sys.exit('error: no rendered PNGs found in --compare directories')
    cols = max(len(p) for _, p in rows)
    tw, gap, hdr = 260, 20, 38
    th = tw * H // W
    sheet = Image.new('RGB', (cols * tw + (cols + 1) * gap, len(rows) * (th + hdr + gap) + gap), '#f6f5f1')
    draw = ImageDraw.Draw(sheet)
    for r, (label, pngs) in enumerate(rows):
        y0 = gap + r * (th + hdr + gap)
        draw.text((gap, y0 + 10), f'Option {r + 1} - {label}', fill='#121211')
        for c, png in enumerate(pngs):
            with Image.open(png) as im:
                sheet.paste(im.resize((tw, th), Image.LANCZOS), (gap + c * (tw + gap), y0 + hdr))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sheet.save(out)
    return os.path.abspath(out)


def main():
    ap = argparse.ArgumentParser(description='Render HTML slides to 1290x2796 RGB App Store screenshots.')
    ap.add_argument('slides', nargs='*', help='HTML slide file(s), in gallery order')
    ap.add_argument('--compare', nargs='+', metavar='DIR', help='stitch rendered option dirs into one comparison PNG')
    ap.add_argument('-o', '--out', default='.', help='output directory (or PNG path with --compare)')
    ap.add_argument('--chrome', help='path to a Chrome / Chromium binary (default: auto-detect)')
    args = ap.parse_args()

    if args.compare:
        out = args.out if args.out.lower().endswith('.png') else os.path.join(args.out, 'compare_options.png')
        print(compare_grid(args.compare, out))
        return
    if not args.slides:
        ap.error('slides are required unless --compare is given')

    chrome = args.chrome or find_chrome()
    if not chrome:
        sys.exit('error: no Chrome / Chromium found; install one or pass --chrome /path/to/chrome')
    if not Image:
        print('warning: Pillow not installed - PNGs may keep an alpha channel and no 3-up preview '
              'is made (pip install pillow)', file=sys.stderr)

    os.makedirs(args.out, exist_ok=True)
    pngs = []
    for html in args.slides:
        png = os.path.join(os.path.abspath(args.out), os.path.splitext(os.path.basename(html))[0] + '.png')
        render(chrome, html, png)
        pngs.append(png)
        print(png)
    if Image and len(pngs) >= 3:
        preview = os.path.join(os.path.abspath(args.out), 'search_3up_preview.png')
        preview_3up(pngs, preview)
        print(preview)


if __name__ == '__main__':
    main()
