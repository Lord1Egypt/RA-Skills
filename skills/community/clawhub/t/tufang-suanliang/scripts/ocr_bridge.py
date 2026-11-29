#!/usr/bin/env python3
"""扫描件通道：把图片/无文本层 PDF 交给本机离线 OCR，还原成可解析的文本表。

为什么单独一个文件、且只走命令行调用
--------------------------------------
1. 本技能声明零第三方依赖，直接 import OCR 库就把这条承诺破了；
2. OCR 是**可替换的后端**（本机 image-ocr / 单位统一采购的识别服务 / 以后换引擎），
   用命令行 + 文本输入输出才能换后端而不动算量代码；
3. OCR 结果不可信，必须整条链路都带着「这段数据是猜来的」这个标记，
   耦合进 import 之后很容易被无意识地当普通数据用。

后端探测顺序：环境变量 TUFANG_OCR_CMD → image-ocr 技能目录 → PATH 里的 ocr_image。
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

OCR_ENV = "TUFANG_OCR_CMD"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff"}

# 已知的本地后端（按优先级）。命令行形态统一：<cmd> <文件> [选项]
CANDIDATES = [
    Path.home() / ".workbuddy/skills/image-ocr/scripts/ocr_image.txt",
    Path.home() / ".workbuddy/skills/image-ocr/scripts/ocr_image",
    Path.home() / ".claude/skills/image-ocr/scripts/ocr_image.txt",
]


def find_backend() -> tuple[list[str] | None, str]:
    """返回 (命令前缀, 来源说明)。命令前缀是可执行列表，不含文件参数。"""
    env = os.environ.get(OCR_ENV, "").strip()
    if env:
        return env.split(), f"环境变量 {OCR_ENV}"
    for p in CANDIDATES:
        if p.is_file():
            if p.suffix == ".txt" or os.access(p, os.X_OK):
                return ["bash", str(p)], f"image-ocr 技能：{p}"
    exe = shutil.which("ocr_image")
    if exe:
        return [exe], f"PATH：{exe}"
    return None, "未找到 OCR 后端"


def available() -> bool:
    return find_backend()[0] is not None


def is_image(path: Path) -> bool:
    return path.suffix.lower() in IMAGE_EXTS


def ocr_text(path: Path, dpi: int = 300, timeout: int = 300,
             extra: list[str] | None = None) -> dict:
    """跑 OCR，返回 {ok, text, backend, cmd, error, seconds}。

    固定带 --upscale：实测不放大时 "1.20" 会被读成 "120"，小数点整列丢失，
    而 120 这种值在孔口高程/水位列里「看起来还是个数字」，人眼不会报警。
    """
    cmd, src = find_backend()
    if cmd is None:
        return {"ok": False, "text": "", "backend": None, "error":
                f"{src}；设 TUFANG_OCR_CMD 指向可用的 OCR 命令，或安装 image-ocr 技能"}
    args = list(cmd) + [str(path), "--upscale"]
    if path.suffix.lower() == ".pdf":
        args += ["--dpi", str(dpi)]
    if extra:
        args += extra
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "text": "", "backend": src,
                "error": f"OCR 超时（>{timeout}s）：{path.name}"}
    except OSError as e:
        return {"ok": False, "text": "", "backend": src, "error": f"OCR 调用失败：{e}"}
    if r.returncode != 0 and not r.stdout.strip():
        return {"ok": False, "text": "", "backend": src,
                "error": f"OCR 退出码 {r.returncode}：{(r.stderr or '').strip()[:200]}"}
    return {"ok": True, "text": r.stdout, "backend": src,
            "cmd": " ".join(args), "stderr": (r.stderr or "").strip()[:400]}


# ---------------------------------------------------------------- 文本归一化

_FULLWIDTH = {ord(c): ord(c) - 0xFEE0 for c in
              "０１２３４５６７８９ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ"
              "ａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ．－＋"}

# OCR 会给低置信度字符挂警示符，也会把表格竖线读成竖线/引号
_JUNK = dict.fromkeys(map(ord, "\u26a0\ufe0f\u200b\u200c\u200d\ufeff"), None)
_JUNK.update({ord("\u201c"): None, ord("\u201d"): None, ord("\u00a0"): ord(" ")})


def clean_line(line: str) -> str:
    """把一行 OCR 文本还原成「列之间用多空格分隔」的形态。

    竖线替换成**两个**空格而不是一个：`ZK1 |39499952.911` 里竖线两侧本来就没空格，
    换成一个空格后仍是一段，按两空格分列会把它当成一列，孔号与 X 坐标就并成一格。
    """
    s = line.translate(_JUNK).translate(_FULLWIDTH)
    s = s.replace("|", "  ").replace("\uff5c", "  ")
    return s.rstrip()


def clean_text(text: str) -> str:
    return "\n".join(clean_line(l) for l in text.splitlines())


def column_signature(line: str) -> list[str]:
    return [p for p in re.split(r" {2,}", line.strip()) if p]


def keep_consistent_block(lines: list[str]) -> tuple[list[list[str]], int]:
    """按「列数众数」切表，只保留列数一致的行。

    OCR 的表格线时有时无，同一张表会碎成 5 列行和 6 列行。硬拼起来必然错位——
    错位的表现是「孔号列混进了坐标」，值域校验能拦，但拦完就没有可用的表了。
    所以宁可只留一致的块，把丢弃的行数报出去让人决定要不要换更清晰的扫描件。
    """
    rows = [(i, l, column_signature(l)) for i, l in enumerate(lines) if l.strip()]
    if not rows:
        return [], 0
    counts: dict[int, int] = {}
    for _, _, parts in rows:
        if len(parts) >= 2:
            counts[len(parts)] = counts.get(len(parts), 0) + 1
    if not counts:
        return [], 0
    target = max(counts.items(), key=lambda kv: (kv[1], kv[0]))[0]

    best: list[list[str]] = []
    cur: list[list[str]] = []
    for _, _, parts in rows:
        if len(parts) == target:
            cur.append(parts)
        else:
            if len(cur) > len(best):
                best = cur
            cur = []
    if len(cur) > len(best):
        best = cur
    return best, len(rows) - len(best)


_ID_LIKE = re.compile(r"^[A-Za-z\u4e00-\u9fff]{1,4}[-－—]?\d{1,5}$")


def text_table(path: Path) -> dict:
    """图片 → 二维表（列数已对齐），供 geotech 的表格识别复用。

    表头只在「与数据行同列数」时才认：OCR 常常把表头两列粘成一列（`Y坐标孔口高程`），
    列数不同的表头按列号取数一定错位，那种情况交给惯例列序 + 值域反查更安全。
    """
    r = ocr_text(path)
    if not r["ok"]:
        return r | {"rows": [], "header": None, "dropped": 0}
    cleaned = clean_text(r["text"])
    lines = [l for l in cleaned.splitlines() if l.strip()]
    kept, dropped = keep_consistent_block(lines)
    header = None
    if len(kept) >= 2 and not _ID_LIKE.match(kept[0][0] or ""):
        header, kept = kept[0], kept[1:]
    return r | {"rows": kept, "header": header, "dropped": dropped,
                "all_lines": lines}


def cli(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        cmd, src = find_backend()
        print("用法：python3 scripts/ocr_bridge.py <图片或扫描PDF>")
        print("      单独运行不加参数 = 体检，只报告后端与命令")
        print(f"OCR 后端：{src}")
        if cmd:
            print("实际命令：" + " ".join(cmd) + " <文件> --upscale")
            return 0
        print("设 TUFANG_OCR_CMD 指向可用命令，或安装 image-ocr 技能")
        return 1
    p = Path(argv[0])
    if not p.is_file():
        print(f"文件不存在：{p}")
        return 22
    r = text_table(p)
    if not r["ok"]:
        print(r["error"])
        return 21
    print(f"后端：{r['backend']}  丢弃不一致行 {r['dropped']} 行  "
          f"表头：{'识别到' if r['header'] else '未识别（将按惯例列序 + 值域反查）'}")
    if r["header"]:
        print("  " + " | ".join(r["header"]))
    for row in r["rows"]:
        print("  " + " | ".join(row))
    return 0


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
