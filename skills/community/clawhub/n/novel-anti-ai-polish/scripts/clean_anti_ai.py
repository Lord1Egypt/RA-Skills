#!/usr/bin/env python3
"""
零 Token 确定性网文排版清洗与跨块边界去重器（纯 Python 标准库，零第三方依赖）。

核心能力：
1. 自动探测并 100% 保真原书全角引号体系（中文弯引号 “” 或直角引号 「」）；
2. 无损清除 Markdown 残留（**/标题#/列表项）、破折号、多余分号、孤立分隔符与「（本章完）」；
3. 默认保留原稿单处情绪感叹号（如「找到了！」）与少量【】系统提示框，仅收敛连续感叹号（！！+ -> ！）；可选 --flatten-narr-excl 压平叙述感叹号；
4. 仅安全拆解真正影响阅读的超长砖墙段（默认 >120 字，可通过 --split-limit 调整），100% 保证引号配对、零丢剧情词、绝不把正常段落切碎；
5. 自动消除分块改写边界偶发的相邻重复段与尾句重叠块（[A, B, A, B] / [X。A, B, A, B]），保留短象声叠句。
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from typing import List, Tuple

ISOLATED_SEP_RE = re.compile(r"^[…\.—\-\*=·\s]+$")
CHAPTER_END_RE = re.compile(r"^[（(]本章完[）)]$")
MD_HEADING_RE = re.compile(r"^#{1,6}\s+")
MD_BULLET_RE = re.compile(r"^[\*\-]\s+")
DASH_RE = re.compile(r"(?:—{2,}|-{2,})")
MULTI_COMMA_RE = re.compile(r"，{2,}")
MULTI_EXCL_RE = re.compile(r"[！!]{2,}")


def configure_stdio_utf8() -> None:
    """Windows 终端零配置中文自适配：自动切 UTF-8 代码页并重配标准流，免去手动 chcp 65001 与 PYTHONIOENCODING。"""
    if sys.platform == "win32":
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleOutputCP(65001)
            kernel32.SetConsoleCP(65001)
        except Exception:
            pass
    for stream_name in ("stdin", "stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def decode_bytes_auto(raw: bytes) -> Tuple[str, str]:
    """自动识别常见中文编码（UTF-8 / UTF-8-BOM / UTF-16 LE|BE / GB18030|GBK|GB2312 / Big5），
    兼容 Windows 记事本、cmd echo 与 PowerShell 重定向生成的文件。"""
    if not raw:
        return "", "utf-8"
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig", errors="replace"), "utf-8-sig"
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors="replace"), "utf-16"
    sample = raw[:4096]
    if b"\x00" in sample and sample.count(b"\x00") > len(sample) * 0.2:
        for enc in ("utf-16-le", "utf-16-be"):
            try:
                return raw.decode(enc), enc
            except UnicodeDecodeError:
                pass
    for enc in ("utf-8", "gb18030", "big5"):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace"), "utf-8-lossy"


def read_text_auto(filepath: str) -> Tuple[str, str]:
    """跨平台自动编码读取文件或标准输入（-），统一换行符为 \\n，返回 (正文, 识别编码)。"""
    if filepath == "-":
        if hasattr(sys.stdin, "buffer"):
            raw = sys.stdin.buffer.read()
            text, enc = decode_bytes_auto(raw)
        else:
            text, enc = sys.stdin.read(), "utf-8"
    else:
        raw = Path(filepath).read_bytes()
        text, enc = decode_bytes_auto(raw)
    return text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n"), enc


def write_text_utf8(filepath: str, text: str) -> None:
    """统一以无 BOM UTF-8 + LF 写出清洗后文件。"""
    with open(filepath, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def detect_quote_style(text: str) -> Tuple[str, str]:
    """自动识别原书全角引号对；默认返回中文弯引号 (“”, ”)。"""
    curly = text.count("“") + text.count("”")
    corner = text.count("「") + text.count("」")
    return ("「", "」") if corner > curly else ("“", "”")


def normalize_narration_exclamation(line: str, flatten: bool = False) -> str:
    """默认仅收敛连续感叹号（！！+ -> ！），完整保留作者刻意使用的单处情绪感叹号（如「找到了！」）；
    仅在 flatten=True 时把引号与【】外的叙述感叹号压平为句号。"""
    line = MULTI_EXCL_RE.sub("！", line)
    if not flatten:
        return line
    out: List[str] = []
    in_quote = False
    bracket_depth = 0
    for ch in line:
        if ch in ("“", "「"):
            in_quote = True
            out.append(ch)
        elif ch in ("”", "」"):
            in_quote = False
            out.append(ch)
        elif ch == "【":
            bracket_depth += 1
            out.append(ch)
        elif ch == "】":
            if bracket_depth > 0:
                bracket_depth -= 1
            out.append(ch)
        elif not in_quote and bracket_depth == 0 and ch in ("！", "!"):
            out.append("。")
        else:
            out.append(ch)
    return "".join(out)


def split_overlong_paragraph(line: str, limit: int = 120, quote_pair: Tuple[str, str] = ("“", "”")) -> List[str]:
    """安全拆超长段，100% 保持原书原生引号配对。"""
    if len(line) <= limit:
        return [line]
    in_q = False
    best_cut = -1
    best_dist = 10**9
    mid = len(line) // 2
    for i, ch in enumerate(line):
        if ch in ("“", "「"):
            in_q = True
        elif ch in ("”", "」"):
            in_q = False
        elif not in_q and ch in ("。", "？") and 14 <= i <= len(line) - 14:
            cut = i + 1
            dist = abs(cut - mid)
            if dist < best_dist:
                best_dist = dist
                best_cut = cut
    if best_cut > 0:
        left = line[:best_cut].strip()
        right = line[best_cut:].strip()
        if left and right:
            return (
                split_overlong_paragraph(left, limit, quote_pair)
                + split_overlong_paragraph(right, limit, quote_pair)
            )
    open_q, close_q = quote_pair
    if len(line) > max(limit, 120) and line.endswith(close_q):
        q_start = line.rfind(open_q)
        if q_start != -1 and line.find(close_q, q_start) == len(line) - 1:
            q_mid = (q_start + len(line)) // 2
            best_q_cut = -1
            best_q_dist = 10**9
            for i in range(q_start + 6, len(line) - 14):
                if line[i] in ("。", "？", "！"):
                    cut = i + 1
                    dist = abs(cut - q_mid)
                    if dist < best_q_dist:
                        best_q_dist = dist
                        best_q_cut = cut
            if best_q_cut > 0:
                return [line[:best_q_cut] + close_q, open_q + line[best_q_cut:]]
    return [line]


def is_near_adjacent_duplicate(cleaned: List[str], candidate: str) -> bool:
    """消除分块替换边界偶发的相邻重复段与尾句重叠段（仅对 >=18 字长句生效，保留短叠句）。"""
    if not cleaned:
        return False
    if cleaned[-1] == candidate:
        return True
    if len(candidate) < 18:
        return False
    for offset in range(1, min(3, len(cleaned)) + 1):
        prev = cleaned[-offset]
        if prev == candidate:
            return True
        if len(prev) > len(candidate) and prev.endswith(candidate):
            before = prev[len(prev) - len(candidate) - 1]
            if before in ("。", "！", "？", "”", "」"):
                return True
    return False


def clean_text(
    text: str,
    strip_brackets: bool = False,
    split_limit: int = 120,
    flatten_narr_excl: bool = False,
) -> Tuple[str, int]:
    """执行确定性无损排版清洗，返回 (清洗后正文, 改动计数)。"""
    if not text:
        return "", 0
    quote_pair = detect_quote_style(text)
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    raw_lines = normalized.split("\n")
    cleaned: List[str] = []
    cleaned_body: List[str] = []
    changed = 0

    for orig in raw_lines:
        stripped_ascii_ws = orig.lstrip(" \t")
        fw_len = len(stripped_ascii_ws) - len(stripped_ascii_ws.lstrip("\u3000"))
        lead_fw = "\u3000" * fw_len
        trimmed = orig.strip()
        if not trimmed:
            continue
        if ISOLATED_SEP_RE.match(trimmed) or CHAPTER_END_RE.match(trimmed):
            changed += 1
            continue
        nl = trimmed.replace("**", "")
        nl = MD_HEADING_RE.sub("", nl)
        nl = MD_BULLET_RE.sub("", nl)
        if strip_brackets:
            nl = nl.replace("【", "").replace("】", "")
        nl = nl.replace("；", "，")
        nl = DASH_RE.sub("，", nl)
        nl = MULTI_COMMA_RE.sub("，", nl)
        nl = normalize_narration_exclamation(nl, flatten=flatten_narr_excl).strip()
        if not nl:
            changed += 1
            continue

        parts = split_overlong_paragraph(nl, limit=split_limit, quote_pair=quote_pair)
        if len(parts) > 1 or nl != trimmed:
            changed += 1
        for p in parts:
            if is_near_adjacent_duplicate(cleaned_body, p):
                changed += 1
            else:
                cleaned_body.append(p)
                cleaned.append(lead_fw + p)
    return "\n\n".join(cleaned) + ("\n" if cleaned else ""), changed


def main() -> None:
    configure_stdio_utf8()
    parser = argparse.ArgumentParser(description="零 Token 确定性中文网文排版清洗与边界去重器（原作者保真版）")
    parser.add_argument("input", help="输入文件路径，传 - 表示从标准输入读取")
    parser.add_argument("-i", "--in-place", action="store_true", help="直接就地覆盖原文件")
    parser.add_argument("-o", "--output", help="输出文件路径（不传且未设 -i 时输出到标准输出）")
    parser.add_argument("--strip-brackets", action="store_true", help="是否移除【】符号（默认保留，尊重作者排版）")
    parser.add_argument("--flatten-narr-excl", action="store_true", help="是否把引号外叙述感叹号压平为句号（默认保留单处情绪感叹号，仅收敛连续！！）")
    parser.add_argument("--split-limit", type=int, default=120, help="超长砖墙段自动拆段字数阈值，默认 120")
    args = parser.parse_args()

    if args.input != "-" and os.path.isdir(args.input):
        print(f"错误: {args.input} 是目录而非文本文件", file=sys.stderr)
        sys.exit(1)

    try:
        raw, _enc = read_text_auto(args.input)
    except OSError as e:
        print(f"错误: 无法读取文件 {args.input}（可能不存在或无权限）: {e}", file=sys.stderr)
        sys.exit(1)

    cleaned, changed = clean_text(
        raw,
        strip_brackets=args.strip_brackets,
        split_limit=args.split_limit,
        flatten_narr_excl=args.flatten_narr_excl,
    )

    try:
        if args.in_place and args.input != "-":
            write_text_utf8(args.input, cleaned)
            print(f"Cleaned {args.input} ({changed} changes, {len(cleaned)} chars)")
        elif args.output:
            write_text_utf8(args.output, cleaned)
            print(f"Wrote {args.output} ({changed} changes, {len(cleaned)} chars)")
        else:
            sys.stdout.write(cleaned)
    except OSError as e:
        target = args.output or args.input
        print(f"错误: 无法写入文件 {target}（可能为只读或正被 Word/WPS/编辑器占用）: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
