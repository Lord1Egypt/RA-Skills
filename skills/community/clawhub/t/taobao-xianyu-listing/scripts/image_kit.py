# -*- coding: utf-8 -*-
"""上架素材生成器：主图 + 详情长图 + 发货 zip（配置驱动，不写死商品）。

用法（Python）：
    from image_kit import make_assets
    make_assets({
        "out_dir": "D:/work/闲鱼上架素材_XXX",
        "source_image": "D:/work/base.png",   # 可选；无则用纯色底
        "title": "XXX 电子版资料",
        "subtitle": "投稿素材包｜小白也能发",
        "points": ["卖点一", "卖点二"],        # 主图底部卖点
        "price_label": "",                    # 主图价格角标；合规版留空！主图不印价格
        "detail_cards": [                     # 详情长图卡片
            {"title": "卡片标题", "desc": "描述\n可多行", "image": "可选图片路径", "color": [255,255,255]},
        ],
        "delivery_files": ["D:/work/a.md", "D:/work/b.txt"],  # 发货 zip 内文件
        "delivery_readme": "使用说明文本",
        "zip_name": "发货包.zip",
        "platform": "xianyu",                 # xianyu=1080 主图 / taobao=1440 主图
    })

也可命令行读 JSON 配置：python image_kit.py config.json
"""
import os
import json
import zipfile
from PIL import Image, ImageDraw, ImageFont

FONT = "C:/Windows/Fonts/msyh.ttc"
FONT_B = "C:/Windows/Fonts/simhei.ttf"


def f(sz, bold=False):
    path = FONT_B if bold else FONT
    try:
        return ImageFont.truetype(path, sz)
    except Exception:
        return ImageFont.load_default()


def _square(img, size):
    w, h = img.size
    side = min(w, h)
    img = img.crop(((w - side) // 2, (h - side) // 2, (w - side) // 2 + side, (h - side) // 2 + side))
    return img.resize((size, size), Image.LANCZOS)


def make_main(cfg, out_dir):
    size = 1440 if cfg.get("platform") == "taobao" else 1080
    src = cfg.get("source_image")
    if src and os.path.exists(src):
        im = Image.open(src).convert("RGB")
        base = _square(im, size)
    else:
        base = Image.new("RGB", (size, size), (24, 20, 38))
    d = ImageDraw.Draw(base, "RGBA")
    # 顶部/底部深色遮罩（按比例）
    top = int(size * 0.28)
    bot = int(size * 0.21)
    d.rectangle([0, 0, size, top], fill=(0, 0, 0, 175))
    d.rectangle([0, size - bot, size, size], fill=(0, 0, 0, 190))
    # 标题
    ft = f(int(size * 0.052), True)
    title = cfg.get("title", "")
    tw = d.textlength(title, font=ft)
    d.text(((size - tw) / 2, int(size * 0.05)), title, font=ft, fill=(255, 215, 140, 255))
    # 副标题
    sub = cfg.get("subtitle", "")
    if sub:
        fs = f(int(size * 0.037))
        sw = d.textlength(sub, font=fs)
        d.text(((size - sw) / 2, int(size * 0.125)), sub, font=fs, fill=(255, 255, 255, 235))
    # 底部卖点
    for i, p in enumerate(cfg.get("points", [])):
        fp = f(int(size * 0.033), i == 1)
        pw = d.textlength(p, font=fp)
        d.text(((size - pw) / 2, size - bot + int(size * 0.015) + i * int(size * 0.054)),
               p, font=fp, fill=(255, 220, 150, 255) if i == 1 else (255, 255, 255, 240))
    # 价格角标：合规版应留空（主图不印价格，避免图文价格不符）
    price = cfg.get("price_label", "")
    if price:
        pw_box = int(size * 0.17)
        d.rounded_rectangle([size - pw_box - 30, top, size - 30, top + int(size * 0.09)],
                            radius=18, fill=(230, 60, 50, 255))
        fp = f(int(size * 0.045), True)
        tw2 = d.textlength(price, font=fp)
        d.text((size - 30 - pw_box / 2 - tw2 / 2, top + int(size * 0.02)),
               price, font=fp, fill=(255, 255, 255, 255))
    path = os.path.join(out_dir, "主图_%dx%d.png" % (size, size))
    base.save(path, quality=95)
    print("主图 done", path)
    return path


def make_detail(cfg, out_dir):
    cards = cfg.get("detail_cards", [])
    if not cards:
        return None
    W = 800
    CH = 800
    pad = 24
    imgs = []
    for card in cards:
        c = Image.new("RGB", (W, CH), (18, 16, 30))
        img_path = card.get("image")
        if img_path and os.path.exists(img_path):
            src = Image.open(img_path).convert("RGB")
            sw, sh = src.size
            side = min(sw, sh)
            src = src.crop(((sw - side) // 2, (sh - side) // 2,
                            (sw - side) // 2 + side, (sh - side) // 2 + side)).resize((W, 470))
            c.paste(src, (0, 0))
        d = ImageDraw.Draw(c, "RGBA")
        d.rectangle([0, 0, W, 90], fill=(0, 0, 0, 180))
        color = tuple(card.get("color", [255, 255, 255])) + (255,)
        ft = f(46, True)
        tw = d.textlength(card.get("title", ""), font=ft)
        d.text(((W - tw) / 2, 20), card.get("title", ""), font=ft, fill=color)
        fd = f(30)
        for i, line in enumerate(card.get("desc", "").split("\n")):
            lw = d.textlength(line, font=fd)
            d.text(((W - lw) / 2, 510 + i * 52), line, font=fd, fill=(230, 228, 240, 255))
        d.line([(60, CH - 70), (W - 60, CH - 70)], fill=(120, 110, 160, 180), width=2)
        foot = cfg.get("title", "")
        ff = f(24)
        fw = d.textlength(foot, font=ff)
        d.text(((W - fw) / 2, CH - 55), foot, font=ff, fill=(160, 150, 190, 255))
        imgs.append(c)
    total = sum(i.height for i in imgs) + pad * (len(imgs) + 1)
    long = Image.new("RGB", (W, total), (10, 9, 18))
    y = pad
    for im in imgs:
        long.paste(im, (0, y))
        y += im.height + pad
    path = os.path.join(out_dir, "详情长图_800.png")
    long.save(path, quality=92)
    print("详情图 done", path, long.size)
    return path


def make_zip(cfg, out_dir):
    files = cfg.get("delivery_files", [])
    if not files:
        return None
    zpath = os.path.join(out_dir, cfg.get("zip_name", "发货包.zip"))
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for fp in files:
            if os.path.exists(fp):
                z.write(fp, os.path.basename(fp))
        readme = cfg.get("delivery_readme", "")
        if readme:
            z.writestr("使用说明.txt", readme.encode("utf-8"))
    print("发货zip done", zpath, round(os.path.getsize(zpath) / 1024, 1), "KB")
    return zpath


def make_assets(cfg):
    out_dir = cfg["out_dir"]
    os.makedirs(out_dir, exist_ok=True)
    make_main(cfg, out_dir)
    make_detail(cfg, out_dir)
    make_zip(cfg, out_dir)
    print("ALL DONE ->", out_dir)
    return out_dir


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: python image_kit.py config.json")
        sys.exit(1)
    with open(sys.argv[1], "r", encoding="utf-8") as fh:
        make_assets(json.load(fh))
