from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs" / "assets"
OUTPUT = ASSETS / "xiaohongshu"
QODER_IMAGE = ASSETS / "qoder-agent-run.png"

WIDTH = 1080
HEIGHT = 1440
MARGIN = 72

FONT_REGULAR = Path("C:/Windows/Fonts/msyh.ttc")
FONT_BOLD = Path("C:/Windows/Fonts/msyhbd.ttc")
FONT_MONO = Path("C:/Windows/Fonts/consola.ttf")

INK = "#17202a"
MUTED = "#5c6875"
PAPER = "#f4f6f7"
WHITE = "#ffffff"
GREEN = "#10966f"
GREEN_SOFT = "#dff3eb"
RED = "#d55353"
YELLOW = "#f3c969"
LINE = "#d7dde2"
NIGHT = "#0b0d0e"


def font(size: int, *, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_MONO if mono else FONT_BOLD if bold else FONT_REGULAR
    return ImageFont.truetype(str(path), size=size)


def rounded_box(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    *,
    fill: str,
    outline: str | None = None,
    radius: int = 24,
    width: int = 2,
) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def fit_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    text_font: ImageFont.FreeTypeFont,
    max_width: int,
) -> list[str]:
    lines: list[str] = []
    current = ""
    for char in text:
        candidate = current + char
        if current and draw.textlength(candidate, font=text_font) > max_width:
            lines.append(current)
            current = char
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def draw_wrapped(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    text_font: ImageFont.FreeTypeFont,
    *,
    fill: str,
    max_width: int,
    spacing: int = 12,
) -> int:
    x, y = xy
    line_height = text_font.size + spacing
    for line in fit_lines(draw, text, text_font, max_width):
        draw.text((x, y), line, font=text_font, fill=fill)
        y += line_height
    return y


def add_header(draw: ImageDraw.ImageDraw, index: str, section: str, *, dark: bool = False) -> None:
    color = "#9ca7a1" if dark else MUTED
    draw.text((MARGIN, 54), f"{index} / 04", font=font(25, mono=True), fill=color)
    label_width = int(draw.textlength(section, font=font(24, bold=True))) + 42
    rounded_box(
        draw,
        (WIDTH - MARGIN - label_width, 45, WIDTH - MARGIN, 92),
        fill="#202628" if dark else GREEN_SOFT,
        radius=20,
    )
    draw.text(
        (WIDTH - MARGIN - label_width + 21, 55),
        section,
        font=font(24, bold=True),
        fill="#6ce29a" if dark else GREEN,
    )


def save(image: Image.Image, name: str) -> None:
    image.save(OUTPUT / name, format="PNG", optimize=True)


def render_cover() -> None:
    image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, WIDTH, 16), fill=GREEN)
    add_header(draw, "01", "参赛作品")

    draw.text((MARGIN, 148), "外发密盾", font=font(112, bold=True), fill=INK)
    draw_wrapped(
        draw,
        (MARGIN, 294),
        "发文件前，先做一次本地敏感信息体检",
        font(45, bold=True),
        fill=MUTED,
        max_width=WIDTH - 2 * MARGIN,
        spacing=16,
    )

    y1, y2 = 520, 1035
    panel_w = 446
    gap = 44
    left = MARGIN
    right = left + panel_w + gap
    for x, title, accent in ((left, "检查前", RED), (right, "脱敏后", GREEN)):
        rounded_box(draw, (x, y1, x + panel_w, y2), fill=WHITE, outline=LINE, radius=18)
        draw.rectangle((x, y1, x + panel_w, y1 + 70), fill="#e1e6ea")
        rounded_box(draw, (x + 24, y1 - 30, x + 160, y1 + 32), fill=accent, radius=0)
        draw.text((x + 43, y1 - 19), title, font=font(28, bold=True), fill=WHITE)

    sensitive = [
        "CONFIDENTIAL - INTERNAL ONLY",
        "Phone: 13800138000",
        "Email: li.ming@example.com",
        "Token: sk-demo1234567890",
    ]
    y = y1 + 112
    for line in sensitive:
        draw.text((left + 34, y), line, font=font(21), fill=INK)
        y += 80

    y = y1 + 119
    widths = [298, 244, 274, 318]
    for value in widths:
        draw.rounded_rectangle((right + 34, y, right + 34 + value, y + 25), radius=3, fill="#080808")
        y += 80

    rounded_box(draw, (MARGIN, 1122, WIDTH - MARGIN, 1232), fill=GREEN_SOFT, radius=18)
    draw.text((MARGIN + 30, 1156), "文档不出本机  ·  原文件不覆盖  ·  报告只留掩码值", font=font(30, bold=True), fill=GREEN)
    draw.text((MARGIN, 1323), "Local Doc Guardian  |  OpenVINO  |  PP-OCRv4", font=font(25, mono=True), fill=MUTED)
    save(image, "01-cover.png")


def render_workflow() -> None:
    image = Image.new("RGB", (WIDTH, HEIGHT), WHITE)
    draw = ImageDraw.Draw(image)
    add_header(draw, "02", "工作流")
    draw.text((MARGIN, 146), "一句话，走完外发前检查", font=font(64, bold=True), fill=INK)
    draw_wrapped(
        draw,
        (MARGIN, 246),
        "用户不需要记参数，Qoder 直接调用本地 Skill。",
        font(34),
        fill=MUTED,
        max_width=WIDTH - 2 * MARGIN,
    )

    request = "“检查这份 PDF，发现敏感信息时生成报告和脱敏副本，原文件不能修改。”"
    rounded_box(draw, (MARGIN, 360, WIDTH - MARGIN, 515), fill=PAPER, outline=LINE, radius=20)
    draw_wrapped(draw, (MARGIN + 32, 397), request, font(30, bold=True), fill=INK, max_width=WIDTH - 2 * MARGIN - 64)

    steps = [
        ("01", "本地 OCR", "PP-OCRv4 + OpenVINO"),
        ("02", "规则与校验", "身份证校验位 / 银行卡 Luhn / 凭据规则"),
        ("03", "风险分级", "位置、类型、掩码值和原因可追溯"),
        ("04", "生成副本", "PDF 真 redaction，源文件保持只读"),
    ]
    y = 585
    for index, title, detail in steps:
        draw.ellipse((MARGIN, y, MARGIN + 82, y + 82), fill=GREEN)
        label_w = draw.textlength(index, font=font(25, bold=True, mono=True))
        draw.text((MARGIN + 41 - label_w / 2, y + 24), index, font=font(25, bold=True, mono=True), fill=WHITE)
        draw.text((MARGIN + 116, y - 2), title, font=font(36, bold=True), fill=INK)
        draw.text((MARGIN + 116, y + 50), detail, font=font(25), fill=MUTED)
        if index != "04":
            draw.line((MARGIN + 41, y + 91, MARGIN + 41, y + 135), fill=LINE, width=5)
        y += 152

    rounded_box(draw, (MARGIN, 1240, WIDTH - MARGIN, 1349), fill=NIGHT, radius=18)
    draw.text(
        (MARGIN + 32, 1275),
        "Qoder  →  run.ps1  →  本地常驻服务  →  报告 / 脱敏副本",
        font=font(27, bold=True),
        fill="#e8ece9",
    )
    save(image, "02-workflow.png")


def render_qoder_proof() -> None:
    image = Image.new("RGB", (WIDTH, HEIGHT), NIGHT)
    draw = ImageDraw.Draw(image)
    add_header(draw, "03", "真实调用", dark=True)
    draw.text((MARGIN, 143), "Qoder 真跑通，不是概念图", font=font(60, bold=True), fill="#f1f4f2")
    draw.text((MARGIN, 241), "同一次真实 Agent 调用的指令、结果与落盘文件", font=font(30), fill="#9ca7a1")

    metrics = [("high", "风险等级", RED), ("5", "敏感项", YELLOW), ("282.72 ms", "本地耗时", GREEN)]
    box_y = 330
    box_w = 286
    gap = 27
    for idx, (value, label, accent) in enumerate(metrics):
        x = MARGIN + idx * (box_w + gap)
        rounded_box(draw, (x, box_y, x + box_w, box_y + 176), fill="#171b1d", outline="#343a3d", radius=16)
        draw.text((x + 24, box_y + 28), value, font=font(42, bold=True), fill=accent)
        draw.text((x + 24, box_y + 112), label, font=font(25), fill="#9ca7a1")

    source = Image.open(QODER_IMAGE).convert("RGB")
    source.thumbnail((WIDTH - 2 * MARGIN, 640), Image.Resampling.LANCZOS)
    shot_x = (WIDTH - source.width) // 2
    shot_y = 570
    draw.rounded_rectangle((shot_x - 4, shot_y - 4, shot_x + source.width + 4, shot_y + source.height + 4), radius=10, fill="#343a3d")
    image.paste(source, (shot_x, shot_y))

    caption_y = shot_y + source.height + 54
    draw.text((MARGIN, caption_y), "检查完成：报告和脱敏 PDF 均已落盘，源文件修改时间未变化。", font=font(28, bold=True), fill="#e8ece9")
    draw.text((MARGIN, caption_y + 62), "证据图由真实 UTF-8 CLI transcript 排版生成，并保留 SHA-256。", font=font(24), fill="#9ca7a1")
    save(image, "03-qoder-proof.png")


def render_engineering() -> None:
    image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(image)
    add_header(draw, "04", "工程可信度")
    draw.text((MARGIN, 145), "不是演示：把边界做进产品", font=font(59, bold=True), fill=INK)
    draw.text((MARGIN, 242), "能识别只是起点，稳定、可维护、可审计才像生产力工具。", font=font(29), fill=MUTED)

    facts = [
        ("17 项", "自动化测试", "协议、OCR、令牌、资源预算、真脱敏"),
        ("只读", "源文件保护", "输出永远使用新文件名"),
        ("真移除", "PDF 文本层", "不是盖一块可删除的黑框"),
        ("1 MiB", "策略文件上限", "解析前限长，正则带超时"),
        ("2.5 亿", "PDF 总像素预算", "防止多页文件耗尽资源"),
        ("2 MiB", "本地 JSON 管道", "拒绝不可信对象反序列化"),
    ]
    box_w = 446
    box_h = 225
    x_positions = [MARGIN, WIDTH - MARGIN - box_w]
    y_positions = [350, 605, 860]
    for idx, (value, label, detail) in enumerate(facts):
        x = x_positions[idx % 2]
        y = y_positions[idx // 2]
        rounded_box(draw, (x, y, x + box_w, y + box_h), fill=WHITE, outline=LINE, radius=18)
        draw.text((x + 28, y + 24), value, font=font(46, bold=True), fill=GREEN if idx % 2 == 0 else RED)
        draw.text((x + 28, y + 91), label, font=font(29, bold=True), fill=INK)
        draw_wrapped(draw, (x + 28, y + 142), detail, font(22), fill=MUTED, max_width=box_w - 56, spacing=8)

    rounded_box(draw, (MARGIN, 1150, WIDTH - MARGIN, 1352), fill=WHITE, outline=LINE, radius=18)
    draw.text((MARGIN + 30, 1180), "完整技术文章", font=font(25, bold=True), fill=GREEN)
    draw.text((MARGIN + 30, 1220), "modelscope.cn/learn/435287", font=font(25, mono=True), fill=INK)
    draw.text((MARGIN + 30, 1273), "公开 Skill", font=font(25, bold=True), fill=RED)
    draw.text((MARGIN + 30, 1313), "modelscope.cn/skills/a18976231571/local-doc-guardian", font=font(22, mono=True), fill=INK)
    save(image, "04-engineering.png")


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    render_cover()
    render_workflow()
    render_qoder_proof()
    render_engineering()


if __name__ == "__main__":
    main()
