"""从 card_full.png 按四色标题自动定位并裁剪 4 个卡片分区特写图。

色块 → section：蓝 #1E6FFF / 绿 #00B42A / 黄 #FF7D00 / 红 #F53F3F
对每个颜色，找标题行（该色像素密集区），按顺序裁 [上边界, 下一标题上边界-12]。
"""
from PIL import Image
from pathlib import Path

ROOT = Path(r"C:/D/compet/intel/ming-doc-intel/examples/video")
SRC = ROOT / "card_full.png"
img = Image.open(SRC).convert("RGB")
W, H = img.size
px = img.load()

# 目标色的容差匹配
def near(c, target, tol=70):
    return all(abs(a - b) <= tol for a, b in zip(c, target))

COLORS = [
    ("blue", (0x1E, 0x6F, 0xFF)),
    ("green", (0x00, 0xB4, 0x2A)),
    ("yellow", (0xFF, 0x7D, 0x00)),
    ("red", (0xF5, 0x3F, 0x3F)),
]

# 统计每行每种颜色像素数（取 8px 步长采样加速）
row_hits = {name: [] for name, _ in COLORS}
step = 4
for y in range(0, H, step):
    for name, target in COLORS:
        cnt = 0
        for x in range(0, W, step):
            if near(px[x, y], target):
                cnt += 1
        row_hits[name].append((y, cnt))

# 找每个颜色的"标题行"：连续 3+ 行命中且峰值行
def title_rows(name):
    rows = [y for y, c in row_hits[name] if c >= 6]
    bands = []
    if not rows:
        return bands
    start = prev = rows[0]
    for y in rows[1:]:
        if y - prev > 12:
            bands.append((start + prev) // 2)
            start = y
        prev = y
    bands.append((start + prev) // 2)
    return bands  # 取每个 band 中点作为标题行

titles = {}
for name, _ in COLORS:
    t = title_rows(name)
    if t:
        titles[name] = t
        print(f"  {name}: 标题行 y={t}")

# 按 y 排序得到 section 顺序，裁剪
sections = sorted(titles.items(), key=lambda kv: min(kv[1]))
print("\n=== 裁剪分区 ===")
shots = []
for i, (name, ys) in enumerate(sections):
    top = max(0, min(ys) - 14)                      # 标题上方留白
    bottom = H if i == len(sections) - 1 else max(0, min(sections[i + 1][1]) - 12)
    # 扩展红色到底部 footer 前
    if name == "red":
        bottom = min(bottom, 980)
    crop = img.crop((0, top, W, bottom))
    out = ROOT / f"04_{i+1}_{name}.png"
    crop.save(out)
    shots.append((name, out, top, bottom))
    print(f"  {name}: y[{top}, {bottom}] -> {out.name} ({crop.size})")

# cards 段 4 句时间（从 ASS 提取，硬编码与 subtitles.ass 一致）
CARDS_TS = [
    ("blue", 45.79, 50.62), ("green", 50.62, 53.83),
    ("yellow", 53.83, 56.82), ("red", 56.82, 61.42),
]
import json
json.dump(CARDS_TS, open(ROOT / "cards_shots.json", "w"), ensure_ascii=False)
print("\ncards_shots.json:", CARDS_TS)
