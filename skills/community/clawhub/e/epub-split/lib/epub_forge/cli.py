"""epub_forge 命令行入口.

子命令:
  inspect    查看章节结构（层级/标题/字数）
  split      按章节 / 层级 / 字数 拆分为多本独立 EPUB（各自带目录）
  rearrange  结构重排：碎章合并 + 巨章切分 + 标题重识别，输出单本
  export     导出章节清单 YAML（人工调序/删减/改名）
  reorder    按 YAML 清单重排并生成新 EPUB
  toc        导出目录结构（md/txt/html/json/yaml）
  doctor     环境自检（Python 版本 / 依赖 / 解析器）
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import zipfile
from collections import Counter

from . import transform as T
from ._util import HTML_PARSER
from .reader import DRMError, read_epub
from .toc import FORMATS, render_toc
from .writer import write_epub


def _print(msg: str = "") -> None:
    sys.stdout.write(msg + "\n")


def _safe_name(name: str, maxlen: int = 60) -> str:
    name = re.sub(r"[\\/:*?\"<>|\r\n]+", "_", name).strip().strip(".")
    return (name[:maxlen] or "untitled")


def _load_patterns(args) -> list[str] | None:
    if getattr(args, "pattern", None):
        return args.pattern
    if getattr(args, "pattern_file", None):
        with open(args.pattern_file, "r", encoding="utf-8") as f:
            return [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
    return None


# ---------------------------------------------------------------------------
# inspect
# ---------------------------------------------------------------------------

def cmd_inspect(args) -> int:
    book = read_epub(args.epub)
    chs = book.chapters
    small = sum(c.char_count < args.small for c in chs)
    huge = sum(c.char_count > args.large for c in chs)
    cont = sum(not c.in_toc for c in chs)
    nonlin = sum(not c.linear for c in chs)
    dist = Counter(c.level for c in chs if c.in_toc)
    _print(f"书名: {book.title}")
    if book.authors:
        _print(f"作者: {', '.join(book.authors)}")
    _print(f"语言: {book.language}   章节数: {len(chs)}   总字数: {book.total_chars}   "
           f"样式: {len(book.styles)}   资源: {len(book.assets)}   封面: {'有' if book.cover else '无'}")
    _print("层级分布(原目录条目): " + ("  ".join(f"L{k}×{v}" for k, v in sorted(dist.items())) or "无目录"))
    _print(f"碎章(<{args.small}字): {small}   巨章(>{args.large}字): {huge}   "
           f"续页(未入原目录): {cont}   非线性页: {nonlin}")
    if args.brief:
        return 0
    _print("标记: 碎=碎章 巨=巨章 续=续页(拆分时跟随前一章) 注=非线性页")
    _print("-" * 76)
    _print(f"{'#':>5}  {'层级':<4}  {'字数':>8}  {'标记':<4}  标题")
    _print("-" * 76)
    hidden = 0
    for i, ch in enumerate(chs, start=1):
        if args.max_level and ch.level > args.max_level:
            hidden += 1
            continue
        mark = ("碎" if ch.char_count < args.small else "") + \
               ("巨" if ch.char_count > args.large else "") + \
               ("" if ch.in_toc else "续") + ("" if ch.linear else "注")
        indent = "  " * (max(1, ch.level) - 1)
        title = indent + (ch.title or "(无标题)")
        _print(f"{i:>5}  L{ch.level:<3}  {ch.char_count:>8}  {mark:<4}  {title[:52]}")
    if hidden:
        _print(f"（已按 --max-level {args.max_level} 隐藏 {hidden} 行更深层级）")
    return 0


# ---------------------------------------------------------------------------
# split
# ---------------------------------------------------------------------------

def cmd_split(args) -> int:
    if not args.dry_run and not args.outdir:
        _print("错误: 正式拆分需要 -o/--outdir 输出目录（--dry-run 预览时可省略）")
        return 2
    book = read_epub(args.epub)
    patterns = _load_patterns(args)
    if not args.dry_run:
        os.makedirs(args.outdir, exist_ok=True)

    # 可选：先做结构规整（碎章合并/巨章切分/重识别），再拆分
    if args.merge_below:
        # pattern 模式下保护「卷名提取正则」命中的页（如 0 字的册名扉页），
        # 否则册名会被并入前一章，卷名全部退化成「第N卷」
        # 同时保护切点页本身（如 5 字的「第一部」扉页），否则切点被吃掉、整本只剩 1 卷
        pats = [p for p in (args.name_pattern, args.volume_pattern,
                            args.split_on if args.mode == "pattern" else None) if p]
        protect = "|".join(f"(?:{p})" for p in pats) or None
        book = T.merge_small(book, args.merge_below, protect_pattern=protect,
                             protect_level=args.level if args.mode == "level" else 0)
    if args.redetect:
        book = T.redetect_titles(book, patterns)
    if args.fix_levels:
        book = T.fix_chapter_levels(book, volume_pattern=args.volume_pattern)
    if args.split_above:
        book = T.split_large(book, args.split_above, patterns)

    if args.mode == "chapter":
        books = T.split_by_chapter(book)
    elif args.mode == "level":
        books = T.split_by_level(book, args.level)
    elif args.mode == "pattern":
        if not args.split_on:
            _print("错误: --mode pattern 需要 --split-on 正则（如 --split-on '^目录$'）")
            return 2
        books = T.split_by_pattern(book, args.split_on,
                                   keep_level=args.keep_level,
                                   name_pattern=args.name_pattern,
                                   volume_pattern=args.volume_pattern)
    else:
        books = T.split_by_size(book, args.max_chars)

    if args.dry_run:
        _print(f"【预览】将拆出 {len(books)} 本（未写文件）：")
        digits = max(2, len(str(len(books))))
        for i, nb in enumerate(books, start=1):
            _print(f"  [{i:0{digits}d}/{len(books)}] {nb.title}  "
                   f"({len(nb.chapters)}章 {nb.total_chars}字)")
        return 0

    _print(f"共拆分出 {len(books)} 本 -> {args.outdir}")
    digits = max(2, len(str(len(books))))
    total = 0
    for i, nb in enumerate(books, start=1):
        fname = f"{i:0{digits}d}-{_safe_name(nb.title)}.epub"
        path = os.path.join(args.outdir, fname)
        info = write_epub(nb, path)
        total += info["chars"]
        _print(f"  [{i}/{len(books)}] {fname}  ({info['chapters']}章 "
               f"{info['chars']}字 样式{info['styles']} 资源{info['assets']}"
               f"{' 封面' if info['cover'] else ''})")
    _print(f"字数核对: 原书 {book.total_chars} / 分册合计 {total}"
           + ("  ✓ 一致" if total == book.total_chars else "  ⚠ 不一致，请检查"))
    return 0


# ---------------------------------------------------------------------------
# rearrange
# ---------------------------------------------------------------------------

def cmd_rearrange(args) -> int:
    book = read_epub(args.epub)
    patterns = _load_patterns(args)
    before = len(book.chapters)

    if args.redetect:
        book = T.redetect_titles(book, patterns)
    if args.fix_levels:
        book = T.fix_chapter_levels(book, volume_pattern=args.volume_pattern)
    if args.merge_below:
        book = T.merge_small(book, args.merge_below,
                             protect_pattern=args.volume_pattern)
    if args.split_above:
        book = T.split_large(book, args.split_above, patterns)
    if args.title:
        book.title = args.title
    book.identifier = T.derive_identifier(book, "rearrange")

    info = write_epub(book, args.out)
    _print(f"重排完成: {before}章 -> {info['chapters']}章")
    _print(f"输出: {args.out}  ({info['chars']}字 样式{info['styles']} 资源{info['assets']})")
    return 0


# ---------------------------------------------------------------------------
# export / reorder
# ---------------------------------------------------------------------------

def cmd_export(args) -> int:
    import yaml
    book = read_epub(args.epub)
    spec = T.export_manifest(book)
    header = (
        "# 章节清单 —— 编辑后用于 `reorder` 重排\n"
        "# 调整 chapters 列表顺序=重排；删除某行=删除该章；改 title=重命名；改 level=调层级\n"
    )
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(header)
        yaml.safe_dump(spec, f, allow_unicode=True, sort_keys=False)
    _print(f"已导出 {len(spec['chapters'])} 章 -> {args.out}")
    return 0


def cmd_reorder(args) -> int:
    import yaml
    book = read_epub(args.epub)
    with open(args.apply, "r", encoding="utf-8") as f:
        spec = yaml.safe_load(f)
    if not isinstance(spec, dict) or "chapters" not in spec:
        _print("错误: YAML 需包含 chapters 列表", )
        return 2
    nb = T.apply_manifest(book, spec)
    if args.title:
        nb.title = args.title
    if not nb.chapters:
        _print("错误: 清单没有匹配到任何章节（检查 index/title 是否与 export 导出的一致）")
        return 2
    nb.identifier = T.derive_identifier(book, "reorder")
    info = write_epub(nb, args.out)
    _print(f"重排完成: {len(book.chapters)}章 -> {info['chapters']}章")
    _print(f"输出: {args.out}  ({info['chars']}字)")
    return 0


# ---------------------------------------------------------------------------
# toc：导出目录结构
# ---------------------------------------------------------------------------

def cmd_toc(args) -> int:
    book = read_epub(args.epub)
    patterns = _load_patterns(args)
    # 可选先重排，用于预览「重排后的目录结构」
    if args.redetect:
        book = T.redetect_titles(book, patterns)
    if args.fix_levels:
        book = T.fix_chapter_levels(book, volume_pattern=args.volume_pattern)
    if args.merge_below:
        # 保护册名页：否则 0 字册名扉页被并入前章，导出的目录里看不到册级条目
        book = T.merge_small(book, args.merge_below,
                             protect_pattern=args.volume_pattern)
    if args.split_above:
        book = T.split_large(book, args.split_above, patterns)

    try:
        text = render_toc(book, args.format)
    except ValueError as e:
        _print(f"错误: {e}")
        return 2

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        _print(f"已导出目录结构 -> {args.out}  "
               f"({len(book.chapters)}章 {book.total_chars}字, 格式 {args.format})")
    else:
        _print(text)
    return 0


# ---------------------------------------------------------------------------
# doctor：环境自检
# ---------------------------------------------------------------------------

def cmd_doctor(args) -> int:
    import bs4
    ok = True
    v = sys.version_info
    _print(f"Python      : {v.major}.{v.minor}.{v.micro}" + ("" if v >= (3, 9) else "  ✗ 需要 3.9+"))
    ok &= v >= (3, 9)
    _print(f"beautifulsoup4: {bs4.__version__}  ✓")
    _print(f"HTML 解析器 : {HTML_PARSER}" + ("  ✓" if HTML_PARSER == "lxml"
                                           else "  （未装 lxml，已回退标准库解析器，可用但稍慢）"))
    try:
        import yaml
        _print(f"pyyaml      : {yaml.__version__}  ✓")
    except ImportError:
        _print("pyyaml      : 未安装  ✗（split.py 配置脚本 / export / reorder 需要）")
        ok = False
    _print("结论: " + ("环境就绪" if ok else "请先执行 python3 -m pip install beautifulsoup4 pyyaml lxml"))
    return 0 if ok else 3


# ---------------------------------------------------------------------------
# 参数解析
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="epub_forge",
        description="EPUB 拆分 / 结构重排 / 自动目录生成工具",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_common(sp):
        sp.add_argument("epub", help="输入 .epub 文件")

    def add_detect(sp):
        sp.add_argument("--redetect", action="store_true",
                        help="按标题正则重新识别并切分章节")
        sp.add_argument("--pattern", action="append",
                        help="自定义标题正则（可多次）")
        sp.add_argument("--pattern-file", help="从文件读取标题正则（每行一条）")

    def add_fix_levels(sp):
        sp.add_argument("--fix-levels", action="store_true",
                        help="修复「章被嵌成上一章子级」的错乱目录层级（合订本常见）")
        sp.add_argument("--volume-pattern",
                        help="配合 --fix-levels：册名正则，命中的标题提到册级（如 '（原书第\\d+版）'）")

    sp = sub.add_parser("inspect", help="查看章节结构")
    add_common(sp)
    sp.add_argument("--brief", action="store_true", help="只输出统计摘要，不列逐章明细")
    sp.add_argument("--max-level", type=int, default=0, help="只列出层级 <= N 的章节（大书省 token）")
    sp.add_argument("--small", type=int, default=500, help="碎章阈值（字），默认 500")
    sp.add_argument("--large", type=int, default=30000, help="巨章阈值（字），默认 30000")
    sp.set_defaults(func=cmd_inspect)

    sp = sub.add_parser("doctor", help="环境自检")
    sp.set_defaults(func=cmd_doctor)

    sp = sub.add_parser("split", help="拆分为多本独立 EPUB")
    add_common(sp)
    sp.add_argument("-o", "--outdir", help="输出目录（--dry-run 时可省略）")
    sp.add_argument("--dry-run", action="store_true",
                    help="只预览拆分计划（不写文件），用于对比多种策略")
    sp.add_argument("--mode", choices=["chapter", "level", "size", "pattern"],
                    default="chapter", help="拆分方式（默认 chapter）")
    sp.add_argument("--level", type=int, default=1, help="mode=level 时的层级")
    sp.add_argument("--max-chars", type=int, default=30000,
                    help="mode=size 时每卷目标字数")
    sp.add_argument("--split-on",
                    help="mode=pattern 时按标题正则匹配的章作为新卷起点（如 '^目录$'）")
    sp.add_argument("--name-pattern",
                    help="mode=pattern 时卷名提取正则（取卷内第一个匹配的标题作卷名）")
    sp.add_argument("--keep-level", action="store_true",
                    help="mode=pattern 时保留原目录层级（默认拍平为 L1）")
    sp.add_argument("--merge-below", type=int, default=0,
                    help="拆分前先把少于该字数的碎章并入前一章")
    sp.add_argument("--split-above", type=int, default=0,
                    help="拆分前先把超过该字数的巨章切小")
    add_detect(sp)
    add_fix_levels(sp)
    sp.set_defaults(func=cmd_split)

    sp = sub.add_parser("rearrange", help="结构重排输出单本 EPUB")
    add_common(sp)
    sp.add_argument("-o", "--out", required=True, help="输出 .epub")
    sp.add_argument("--merge-below", type=int, default=0,
                    help="把少于该字数的碎章并入前一章（如 500）")
    sp.add_argument("--split-above", type=int, default=0,
                    help="把超过该字数的巨章切小（如 30000）")
    sp.add_argument("--title", help="覆盖书名")
    add_detect(sp)
    add_fix_levels(sp)
    sp.set_defaults(func=cmd_rearrange)

    sp = sub.add_parser("export", help="导出章节清单 YAML")
    add_common(sp)
    sp.add_argument("-o", "--out", required=True, help="输出 .yaml")
    sp.set_defaults(func=cmd_export)

    sp = sub.add_parser("reorder", help="按 YAML 清单重排")
    add_common(sp)
    sp.add_argument("--apply", required=True, help="章节清单 .yaml")
    sp.add_argument("-o", "--out", required=True, help="输出 .epub")
    sp.add_argument("--title", help="覆盖书名")
    sp.set_defaults(func=cmd_reorder)

    sp = sub.add_parser("toc", help="导出目录结构（md/txt/html/json/yaml）")
    add_common(sp)
    sp.add_argument("-o", "--out", help="输出文件（省略则打印到标准输出）")
    sp.add_argument("--format", choices=FORMATS, default="md", help="导出格式（默认 md）")
    sp.add_argument("--merge-below", type=int, default=0,
                    help="导出前先把少于该字数的碎章并入前一章")
    sp.add_argument("--split-above", type=int, default=0,
                    help="导出前先把超过该字数的巨章切小")
    add_detect(sp)
    add_fix_levels(sp)
    sp.set_defaults(func=cmd_toc)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    for k in ("epub", "outdir", "out", "apply", "pattern_file"):
        v = getattr(args, k, None)
        if isinstance(v, str):
            setattr(args, k, os.path.expanduser(v))
    try:
        return args.func(args)
    except FileNotFoundError as e:
        _print(f"文件不存在: {e}")
        return 2
    except DRMError as e:
        _print(f"DRM: {e}")
        return 4
    except zipfile.BadZipFile as e:
        _print(f"错误: 文件不是有效的 EPUB/zip：{e}")
        return 2
    except re.error as e:
        _print(f"正则表达式错误: {e}（pattern={getattr(e, 'pattern', '')!r}）。"
               f"含反斜杠的正则请改用 scripts/split.py + YAML 配置传入")
        return 2
    except ValueError as e:
        _print(f"错误: {e}")
        return 2
    except Exception as e:  # 顶层兜底，给出可读错误
        _print(f"错误: {type(e).__name__}: {e}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())