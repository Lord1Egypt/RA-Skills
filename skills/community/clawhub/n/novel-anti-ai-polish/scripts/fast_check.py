#!/usr/bin/env python3
"""
极速一体化去 AI 味分诊 / 无损清洗 / 原稿保真核对引擎（v17，零第三方依赖，~15ms）。
专为通用 Agent 3~4 步一次到位流水线打造：
  - 单条命令同时完成：无损排版清洗（--clean-in-place）+ 650 本书双引擎体检
    + 自动内联对应题材样例（--with-fewshot，省去额外读文件轮次）
    + 一次提取全部报红窗口（最多 6 窗 / 32 行，省去逐窗拉扯）
    + 原稿字数/数字/专名/4-gram脱壳深度核对（--orig）
    + P0/P1 分层门禁（告别 16 条细碎阈值互相打架的空转循环）。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

import check_anti_ai as caa  # noqa: E402
from clean_anti_ai import clean_text, configure_stdio_utf8, read_text_auto, write_text_utf8  # noqa: E402


def load_genre_fewshot(profile_name: str) -> str:
    ref_path = os.path.join(_SCRIPT_DIR, "..", "references", "genre_fewshots.md")
    if not os.path.exists(ref_path):
        return ""
    try:
        content = open(ref_path, "r", encoding="utf-8").read()
    except OSError:
        return ""
    marker = f"## [{profile_name}]"
    idx = content.find(marker)
    if idx == -1:
        return ""
    nxt = content.find("\n## [", idx + len(marker))
    return content[idx : nxt if nxt != -1 else len(content)].strip()


def collect_all_bad_snippets(filepath: str, bad_windows: list, max_lines: int = 32, max_windows: int = 6) -> dict:
    if not bad_windows or filepath == "-":
        return {}
    text, _ = read_text_auto(filepath)
    paras = [l.strip() for l in text.splitlines() if l.strip()]
    top_bws = sorted(bad_windows, key=lambda x: x.get("pred", 0), reverse=True)[:max_windows]
    wanted = set()
    for bw in top_bws:
        m = re.match(r"L(\d+)-L(\d+)", bw.get("lines", ""))
        if not m:
            continue
        a, b = int(m.group(1)), int(m.group(2))
        for ln in range(max(1, a), min(len(paras), b) + 1):
            wanted.add(ln)
    ordered = sorted(wanted)[:max_lines]
    return {f"L{ln}": paras[ln - 1] for ln in ordered}


def main() -> None:
    configure_stdio_utf8()
    ap = argparse.ArgumentParser(description="极速一体化去 AI 味清洗 + 分诊 + 原稿保真核对（v17）")
    ap.add_argument("path", help="待检章节文件路径，传 - 表示从标准输入读取")
    ap.add_argument("--profile", default="auto", help="题材档案（默认 auto 自动识别）")
    ap.add_argument("--orig", help="可选：未精修原稿路径，同步核对字数/数字/专名留存率与 4-gram 脱壳深度")
    ap.add_argument("--clean-in-place", action="store_true", help="体检前就地执行保真排版清洗与边界去重")
    ap.add_argument("--with-snippets", action="store_true", help="一次附带全部报红窗口原文行（最多 6 窗 / 32 行）")
    ap.add_argument("--with-fewshot", action="store_true", help="需要 FULL_REWRITE 时直接内联匹配题材 1 节样例")
    args = ap.parse_args()

    valid_profiles = ["auto"] + list(caa.PROFILES.keys()) + list(caa.PROFILE_ALIASES.keys())
    if args.profile not in valid_profiles:
        print(
            json.dumps(
                {
                    "error": f"未知文风档案: {args.profile}",
                    "valid_profiles": ["auto"] + list(caa.PROFILES.keys()),
                },
                ensure_ascii=False,
            )
        )
        sys.exit(1)

    if args.path != "-":
        if not os.path.exists(args.path):
            print(json.dumps({"error": f"文件不存在: {args.path}"}, ensure_ascii=False))
            sys.exit(1)
        if os.path.isdir(args.path):
            print(
                json.dumps(
                    {
                        "error": f"路径是目录而非单个文件: {args.path}；整书/目录批量体检请改用 check_anti_ai.py <目录> --compact 或 --json"
                    },
                    ensure_ascii=False,
                )
            )
            sys.exit(1)

    cleaned_changes = 0
    src_enc = "utf-8"
    cur_text_cached = None
    try:
        if args.clean_in_place and args.path != "-":
            raw, src_enc = read_text_auto(args.path)
            cleaned, cleaned_changes = clean_text(raw, strip_brackets=False)
            write_text_utf8(args.path, cleaned)
            cur_text_cached = cleaned

        if args.path == "-":
            cur_text_cached, src_enc = read_text_auto("-")
            r = caa.analyze_text(cur_text_cached, label="<stdin>", profile_name=args.profile, quiet=True, mode="fast")
            if r is not None and src_enc != "utf-8":
                r["source_encoding"] = src_enc
        else:
            r = caa.analyze_file(args.path, args.profile, quiet=True, mode="fast")
            if r is not None and args.clean_in_place and src_enc != "utf-8":
                r["source_encoding"] = src_enc
    except OSError as e:
        print(
            json.dumps(
                {"error": f"文件读写失败（可能为只读或正被 Word/WPS/编辑器占用）: {args.path} ({e})"},
                ensure_ascii=False,
            )
        )
        sys.exit(1)
    if r is None:
        print(json.dumps({"error": "文本过短（不足10字），无法体检"}, ensure_ascii=False))
        return

    fid = None
    if args.orig:
        if not os.path.exists(args.orig) or os.path.isdir(args.orig):
            print(json.dumps({"error": f"原稿路径无效或为目录: {args.orig}"}, ensure_ascii=False))
            sys.exit(1)
        try:
            orig_text, _ = read_text_auto(args.orig)
            if cur_text_cached is None:
                cur_text_cached, _ = read_text_auto(args.path)
            fid = caa.compare_with_orig(orig_text, cur_text_cached)
        except OSError as e:
            print(json.dumps({"error": f"原稿读取失败: {args.orig} ({e})"}, ensure_ascii=False))
            sys.exit(1)

    out = caa._build_compact_item(
        r,
        args.path,
        "fast",
        cleaned_changes=cleaned_changes if args.clean_in_place else None,
        fid=fid,
        with_snippets=args.with_snippets,
        with_fewshot=args.with_fewshot,
    )
    out.pop("file", None)
    out.pop("mode", None)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
