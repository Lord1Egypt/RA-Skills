# -*- coding: utf-8 -*-
"""背景素材工具。

模式一 extend：把任意方形/竖版水墨图扩展为 16:9 幻灯片背景（左侧留白补纸色，
接缝渐隐），避免拉伸变形。
    python3 make_backgrounds.py extend in.png -o out.png [--size 1920x1080]

模式二 procedural：无素材时用 PIL 程序化生成近似水墨背景（浅/深两款）。
    python3 make_backgrounds.py procedural --out-dir ../assets
"""
import argparse
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageStat

from common import PALETTE, hex_rgb


def extend(img_path, out_path, size=(1920, 1080), fade=260):
    W, H = size
    img = Image.open(img_path).convert("RGB")
    w2 = round(img.width * H / img.height)
    img = img.resize((w2, H), Image.LANCZOS)
    # 取上部 20% 的中位色作为纸色
    top = img.crop((0, 0, w2, max(1, H // 5)))
    med = ImageStat.Stat(top).median
    paper = tuple(int(v) for v in med)
    canvas = Image.new("RGB", (W, H), paper)
    x0 = W - w2
    canvas.paste(img, (x0, 0))
    # 接缝渐隐：左侧 fade 像素从纸色过渡到原图
    fade = min(fade, w2)
    for x in range(fade):
        col = img.crop((x, 0, x + 1, H))
        flat = Image.new("RGB", (1, H), paper)
        canvas.paste(Image.blend(flat, col, x / fade), (x0 + x, 0))
    canvas.save(out_path)
    print("extend -> %s (%dx%d)" % (out_path, W, H))


def procedural(out_dir, size=(1920, 1080), seed=7):
    W, H = size
    rnd = random.Random(seed)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for dark in (False, True):
        base = hex_rgb(PALETTE["ink"] if dark else PALETTE["canvas"])
        img = Image.new("RGB", (W, H), base)
        # 纸纹噪点
        noise = Image.new("L", (W // 4, H // 4))
        noise.putdata([rnd.randint(118, 138) for _ in range(noise.width * noise.height)])
        noise = noise.resize((W, H)).filter(ImageFilter.GaussianBlur(1))
        img = Image.composite(Image.new("RGB", (W, H),
                              tuple(min(255, c + 6) for c in base)), img, noise)
        # 层叠远山（右下起势，逐层变淡）
        ridge_colors = ([PALETTE["ink_soft"], PALETTE["muted"], PALETTE["tertiary"]]
                        if dark else
                        [PALETTE["tertiary"], PALETTE["secondary"], PALETTE["hairline"]])
        for layer, colr in enumerate(ridge_colors):
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(overlay)
            base_y = H * (0.72 + 0.09 * layer)
            amp = H * (0.16 - 0.04 * layer)
            x_start = W * (0.30 + 0.12 * layer)
            pts = [(x_start, H)]
            phase = rnd.uniform(0, 6)
            x = x_start
            while x <= W:
                t = (x - x_start) / (W - x_start)
                y = base_y - amp * (0.55 * abs(__import__("math").sin(3.1 * t + phase))
                                    + 0.45 * abs(__import__("math").sin(7.7 * t + phase * 2)))
                pts.append((x, y))
                x += 14
            pts.append((W, H))
            alpha = 150 - 40 * layer if not dark else 120 - 30 * layer
            d.polygon(pts, fill=hex_rgb(colr) + (alpha,))
            overlay = overlay.filter(ImageFilter.GaussianBlur(10 - 2 * layer))
            img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        # 底部雾气
        mist = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dm = ImageDraw.Draw(mist)
        for i in range(60):
            y = H - i * 3
            a = int(90 * (1 - i / 60))
            dm.line([(0, y), (W, y)], fill=base + (a,), width=3)
        img = Image.alpha_composite(img.convert("RGBA"), mist).convert("RGB")
        name = "bg-ink-dark.png" if dark else "bg-ink-light.png"
        img.save(out_dir / name)
        print("procedural -> %s" % (out_dir / name))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["extend", "procedural"])
    ap.add_argument("input", nargs="?", help="extend 模式的输入图")
    ap.add_argument("-o", "--output", default=None)
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--size", default="1920x1080")
    args = ap.parse_args()
    W, H = (int(v) for v in args.size.lower().split("x"))
    if args.mode == "extend":
        if not args.input or not args.output:
            ap.error("extend 需要 input 与 -o")
        extend(args.input, args.output, (W, H))
    else:
        procedural(args.out_dir, (W, H))


if __name__ == "__main__":
    main()
