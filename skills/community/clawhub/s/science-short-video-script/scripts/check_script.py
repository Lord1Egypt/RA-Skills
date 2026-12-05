#!/usr/bin/env python3
"""校验儿童科普5镜分镜脚本。

用法：
    python3 check_script.py <脚本.md>

检查项：
    1. 分镜表恰好5行，序号 1-5 连续
    2. 运镜落在六个白名单里
    3. 每镜配音纯字数 45-50（汉字与数字计，标点不计）
    4. 时长与配音字数回算（约5字/秒）偏差不超过 1 秒
    5. 总时长 40-50 秒
    6. 每条文生图提示词含 9:16 与 3D；图生视频提示词含 9:16 与对应运镜
    7. 封面模块含 3:4 与 4:3；标题不超过 20 字；原图清单 5 条 9:16
"""

import re
import sys
import unicodedata

CAMERA = ["缓慢推近", "缓慢横移", "缓慢俯拍", "缓慢环绕", "固定镜头轻微缩放", "固定镜头"]
MIN_CHARS, MAX_CHARS = 45, 50
CHARS_PER_SEC = 5.0
TOTAL_MIN, TOTAL_MAX = 40.0, 50.0


def pure_len(text: str) -> int:
    """只数汉字与数字，标点、空格、英文符号不计。"""
    return sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff" or ch.isdigit())


def parse_seconds(cell: str):
    m = re.search(r"(\d+(?:\.\d+)?)", cell)
    return float(m.group(1)) if m else None


def split_row(line: str):
    body = line.strip().strip("|")
    return [c.strip() for c in body.split("|")]


def check(path: str) -> int:
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().splitlines()

    errors, warns = [], []

    # 找分镜表数据行
    rows = []
    for line in lines:
        if not line.strip().startswith("|"):
            continue
        cells = split_row(line)
        if len(cells) != 6:
            continue
        if not re.match(r"^(分镜\s*)?\d+$", cells[0]):
            continue
        rows.append(cells)

    if len(rows) != 5:
        errors.append(f"分镜表应有5行，实际 {len(rows)} 行")
        if not rows:
            print("\n".join(errors))
            return 1

    total_seconds = 0.0
    total_chars = 0
    for idx, cells in enumerate(rows, 1):
        no, dur, camera, vo, t2i, i2v = cells
        m = re.search(r"(\d+)", no)
        note_no = int(m.group(1)) if m else idx
        if note_no != idx:
            errors.append(f"第{idx}行序号写成 {note_no}，应为 {idx}")

        if camera not in CAMERA:
            errors.append(f"分镜{idx} 运镜「{camera}」不在白名单（可选：{'、'.join(CAMERA)}）")

        n = pure_len(vo)
        total_chars += n
        if not (MIN_CHARS <= n <= MAX_CHARS):
            errors.append(f"分镜{idx} 配音 {n} 字，需 45-50 字（差 {MIN_CHARS - n if n < MIN_CHARS else n - MAX_CHARS} 字）")

        sec = parse_seconds(dur)
        if sec is None:
            errors.append(f"分镜{idx} 时长「{dur}」读不出数字")
        else:
            total_seconds += sec
            expect = n / CHARS_PER_SEC
            if abs(sec - expect) > 1.0:
                warns.append(f"分镜{idx} 时长 {sec}s 与配音 {n} 字（约{expect:.1f}s）差超过1秒")

        if "9:16" not in t2i:
            errors.append(f"分镜{idx} 文生图提示词缺 9:16")
        if "3D" not in t2i and "3d" not in t2i:
            errors.append(f"分镜{idx} 文生图提示词缺 3D 画风描述")
        if "9:16" not in i2v:
            errors.append(f"分镜{idx} 图生视频提示词缺 9:16")
        if camera in CAMERA and camera not in i2v:
            errors.append(f"分镜{idx} 图生视频提示词没写运镜「{camera}」")

    if not (TOTAL_MIN <= total_seconds <= TOTAL_MAX):
        warns.append(f"总时长 {total_seconds:.1f}s 不在 40-50 秒")
    print(f"总时长 {total_seconds:.1f}s ｜ 配音总字数 {total_chars} 字")

    # 封面
    joined = "\n".join(lines)
    if "3:4" not in joined:
        errors.append("缺 3:4 竖版封面提示词")
    if "4:3" not in joined:
        errors.append("缺 4:3 横版封面提示词")

    # 标题
    m = re.search(r"[*_]{0,2}标题[*_]{0,2}\s*[：:]\s*(.+)", joined)
    if m:
        title = m.group(1).strip().strip("*_").strip()
        if pure_len(title) > 20:
            errors.append(f"标题 {pure_len(title)} 字，超过 20 字：{title}")
    else:
        warns.append("没找到「标题：」行，标题字数无法校验")

    # 原图清单
    if "文生图提示词清单" not in joined and "原图" not in joined:
        warns.append("没找到「分镜原图提示词清单」模块")
    shot_lines = [ln for ln in lines if "9:16" in ln and "3D" in ln]
    if len(shot_lines) < 5:
        warns.append(f"含 9:16+3D 的行只有 {len(shot_lines)} 条，原图清单可能不齐")

    for w in warns:
        print(f"[warn] {w}")
    for e in errors:
        print(f"[error] {e}")
    if errors:
        print(f"\n未通过：{len(errors)} 个错误")
        return 1
    print("\n通过")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(check(sys.argv[1]))
