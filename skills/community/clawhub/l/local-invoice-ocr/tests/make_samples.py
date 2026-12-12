"""make_samples.py — generate clearly-marked synthetic test invoices.

Creates obviously-fictional sample tickets (watermarked 测试样例/非真实票据,
fictional company names) used only to exercise the OCR + extraction
pipeline in tests. Not real invoices and not usable as such.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent / "samples"

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
]


def font(size: int) -> ImageFont.FreeTypeFont:
    for path in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    raise RuntimeError("no Chinese font found under C:\\Windows\\Fonts")


def watermark(img: Image.Image) -> None:
    mark = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(mark)
    f = font(42)
    step = 340
    for y in range(-img.height, img.height * 2, step):
        d.text((img.width // 6, y), "测试样例 非真实票据", font=f, fill=(200, 60, 60, 46))
    rotated = mark.rotate(22, expand=False)
    img.paste(Image.alpha_composite(img.convert("RGBA"), rotated).convert("RGB"), (0, 0))


def vat_invoice() -> Image.Image:
    """电子普通发票样式的合成测试图."""
    img = Image.new("RGB", (1240, 780), "white")
    d = ImageDraw.Draw(img)
    big, mid, small = font(40), font(26), font(22)

    d.text((400, 30), "电子发票（普通发票）", font=big, fill=(140, 60, 40))
    d.line([(390, 82), (860, 82)], fill=(140, 60, 40), width=2)
    d.line([(390, 88), (860, 88)], fill=(140, 60, 40), width=2)

    tiny = font(19)
    d.text((880, 40), "发票号码: 24990000000012345678", font=tiny, fill="black")
    d.text((880, 70), "开票日期: 2026年07月18日", font=tiny, fill="black")

    d.text((60, 130), "购买方名称: 样例网络科技（虚构测试）有限公司", font=mid, fill="black")
    d.text((60, 168), "统一社会信用代码: 91330100TEST00001X", font=small, fill="black")
    d.text((640, 130), "销售方名称: 示例云服务（虚构测试）有限公司", font=mid, fill="black")
    d.text((640, 168), "统一社会信用代码: 91110108TEST00002Y", font=small, fill="black")

    d.line([(50, 210), (1190, 210)], fill="black", width=1)
    d.text((60, 222), "项目名称", font=small, fill="black")
    d.text((520, 222), "数量", font=small, fill="black")
    d.text((640, 222), "单价", font=small, fill="black")
    d.text((790, 222), "金额", font=small, fill="black")
    d.text((930, 222), "税率", font=small, fill="black")
    d.text((1050, 222), "税额", font=small, fill="black")
    d.line([(50, 258), (1190, 258)], fill="black", width=1)

    d.text((60, 272), "*信息技术服务*云服务器租赁费", font=small, fill="black")
    d.text((520, 272), "1", font=small, fill="black")
    d.text((640, 272), "943.40", font=small, fill="black")
    d.text((790, 272), "943.40", font=small, fill="black")
    d.text((930, 272), "6%", font=small, fill="black")
    d.text((1050, 272), "56.60", font=small, fill="black")

    d.line([(50, 330), (1190, 330)], fill="black", width=1)
    d.text((60, 344), "合计金额: ¥943.40", font=mid, fill="black")
    d.text((640, 344), "合计税额: ¥56.60", font=mid, fill="black")
    d.text((60, 400), "价税合计（大写）: 壹仟圆整", font=mid, fill="black")
    d.text((640, 400), "（小写）¥1000.00", font=mid, fill="black")

    d.text((60, 470), "备注: 测试样例数据, 非真实交易", font=small, fill=(120, 120, 120))
    d.text((60, 700), "开票人: 测试员", font=small, fill="black")
    watermark(img)
    return img


def taxi_receipt() -> Image.Image:
    """出租车票样式的合成测试图."""
    img = Image.new("RGB", (620, 760), "white")
    d = ImageDraw.Draw(img)
    big, mid, small = font(34), font(26), font(22)

    d.text((150, 30), "出租车专用发票", font=big, fill=(30, 90, 160))
    d.text((60, 100), "发票代码: 199000000000", font=small, fill="black")
    d.text((60, 140), "发票号码: 88886666", font=small, fill="black")
    d.text((60, 200), "乘车日期: 2026-07-20", font=mid, fill="black")
    d.text((60, 250), "上车时间: 09:15   下车时间: 09:42", font=small, fill="black")
    d.text((60, 300), "单价: 2.60元/km", font=small, fill="black")
    d.text((60, 350), "里程: 12.5 km", font=mid, fill="black")
    d.text((60, 420), "金额: ¥46.00", font=big, fill="black")
    d.text((60, 500), "单位: 测试出租汽车（虚构）有限公司", font=small, fill="black")
    d.text((60, 560), "车号: 京B·TEST01", font=small, fill="black")
    d.text((60, 680), "* 测试样例 非真实票据 *", font=small, fill=(160, 60, 60))
    watermark(img)
    return img


def meal_receipt() -> Image.Image:
    """餐饮小票样式的合成测试图."""
    img = Image.new("RGB", (560, 900), "white")
    d = ImageDraw.Draw(img)
    big, mid, small = font(32), font(26), font(22)

    d.text((130, 30), "样例餐饮（虚构测试）餐厅", font=mid, fill="black")
    d.text((170, 80), "结账单 / 收据", font=big, fill="black")
    d.text((60, 150), "日期: 2026-07-21 12:35", font=small, fill="black")
    d.text((60, 190), "台号: A12    人数: 4", font=small, fill="black")
    d.line([(50, 235), (510, 235)], fill="black", width=1)
    items = [
        ("宫保鸡丁", "48.00"),
        ("清蒸鲈鱼", "88.00"),
        ("上汤娃娃菜", "32.00"),
        ("米饭 x4", "12.00"),
        ("大麦茶 x4", "20.00"),
    ]
    y = 255
    for name, price in items:
        d.text((60, y), name, font=small, fill="black")
        d.text((420, y), price, font=small, fill="black")
        y += 44
    d.line([(50, y + 6), (510, y + 6)], fill="black", width=1)
    d.text((60, y + 26), "合计: ¥200.00", font=big, fill="black")
    d.text((60, y + 90), "收银员: 测试员    单号: TEST202607210099", font=small, fill="black")
    d.text((60, y + 160), "* 测试样例 非真实票据 *", font=small, fill=(160, 60, 60))
    watermark(img)
    return img


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    vat = vat_invoice()
    vat.save(OUT_DIR / "样例_电子发票.jpg", quality=92)
    # The same VAT invoice again as PDF — exercises the PDF page pipeline
    # and gives the duplicate detector an identical invoice number to flag.
    vat.save(OUT_DIR / "样例_电子发票_副本.pdf", "PDF", resolution=150)
    taxi_receipt().save(OUT_DIR / "样例_出租车票.jpg", quality=92)
    meal_receipt().save(OUT_DIR / "样例_餐饮小票.png")
    print(f"samples written to {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
