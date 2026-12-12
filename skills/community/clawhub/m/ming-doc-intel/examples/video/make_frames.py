"""PIL 生成 5 张场景帧（1280x720），深色 + 微软雅黑大标题，与卡片报告视觉一致。"""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

ROOT = Path(r"C:/D/compet/intel/ming-doc-intel/examples/video")
W, H = 1280, 720
FONT_REG = r"C:/Windows/Fonts/msyh.ttc"
FONT_BLD = r"C:/Windows/Fonts/msyhbd.ttc"

def font(path, size):
    return ImageFont.truetype(path, size)

# 各场景画面设计
SCENES = [
    ("01_title.png", [
        (110,  # 大字
         "ming-doc-intel",
         FONT_BLD, 92, "#ffffff"),
        (370,
         "本地文档情报四色卡片 · Intel AI PC 端侧推理",
         FONT_REG, 36, "#a8c4ff"),
        (560,
         "数据不出机 · Qwen3-4B-int4 · OpenVINO GPU",
         FONT_REG, 26, "#7a8fb8"),
    ]),
    ("02_usage.png", [
        (170,
         "一行命令 · 八官署编排",
         FONT_BLD, 78, "#ffffff"),
        (400,
         "$ python scripts/client.py --input contract.pdf",
         FONT_BLD, 36, "#7be3a0"),
        (540,
         "密卷房 → 锦衣卫 → 通政司 → 监察院 → 丞相府 → 军机处",
         FONT_REG, 30, "#c8d4ee"),
    ]),
    ("03_latency.png", [
        (130,
         "首字延迟",
         FONT_REG, 36, "#a8c4ff"),
        (180,
         "0.175 s",
         FONT_BLD, 160, "#ffd75f"),
        (380,
         "吞吐 13.9 tok/s · Qwen3-4B-int4 @ Intel iGPU",
         FONT_REG, 32, "#ffffff"),
        (470,
         "对比 Intel CPU：TTFT 6.59s  →  GPU 快 ≈ 38×",
         FONT_BLD, 36, "#7be3a0"),
    ]),
    ("04_cards.png", None),  # 直接用真实截图 card_full.png
    ("05_outro.png", [
        (210,
         "数据不出机 · 隐私不泄露",
         FONT_BLD, 72, "#ffffff"),
        (400,
         "面向英特尔 AI PC 的端侧文档情报新范式",
         FONT_REG, 32, "#c8d4ee"),
        (540,
         "ming-doc-intel · 魔搭社区 · Intel AI PC 标签",
         FONT_BLD, 30, "#ffd75f"),
    ]),
]

# 背景：深色渐变（与卡片报告 header 同色系 #0b1e3a → #1e4fa0）
def make_bg():
    img = Image.new("RGB", (W, H), "#0b1e3a")
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        r = int(0x0b + (0x1e - 0x0b) * t)
        g = int(0x1e + (0x4f - 0x1e) * t)
        b = int(0x3a + (0xa0 - 0x3a) * t)
        d.line([(0, y), (W, y)], fill=(r, g, b))
    # 装饰
    d.ellipse([900, -100, 1300, 300], fill=(30, 80, 160, 80))
    return img

for fname, items in SCENES:
    out = ROOT / fname
    if items is None:
        # 场景4：放卡片截图缩放
        src = Image.open(ROOT / "card_full.png")
        # card_full 是 2x 视口（1280*2=2560 宽，全页高约 2312），缩放到 1280 宽并居中
        sw, sh = src.size
        scale = W / sw
        new = src.resize((int(sw*scale), int(sh*scale)), Image.LANCZOS)
        # 全页高 > 720，需要裁剪/定位。我们以蓝卡部分为主要视觉，裁 top 720
        bg = Image.new("RGB", (W, H), "#0b1e3a")
        # 卡片高 ~ 2000，缩到 1280*scale*sh/sw= scale*sh。新高约 992。取 top 720 + 居中
        nh = new.size[1]
        y0 = max(0, (nh - H) // 2)
        y0 = min(y0, nh - H)
        bg.paste(new, (0, -y0))
        bg.save(out)
        print("  场景4 用真实截图:", out.name, new.size)
        continue
    img = make_bg()
    d = ImageDraw.Draw(img)
    for y, text, fp, sz, color in items:
        f = font(fp, sz)
        d.text((W//2 - d.textlength(text, font=f)//2, y), text, font=f, fill=color)
    img.save(out)
    print("  场景帧:", out.name)
print("全部场景帧生成完成")
