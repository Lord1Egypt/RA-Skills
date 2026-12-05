#!/usr/bin/env python3
"""把抽取批次合并为 schema v2.0 的 data.json。

实现已拆到 `novel_atlas.merge` 包；本文件只保留命令行入口。
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402,F401  (支持扁平模块分发形态)
from novel_atlas.book import add_book, add_json, book_of, emit_json, resolve_profile, write_meta  # noqa: E402
from novel_atlas.merge.foreshadows import apply_status  # noqa: F401,E402  (mentions.py 兼容)
from novel_atlas.merge.pipeline import merge_book  # noqa: E402


def _origin_hint(key: str, origins: dict) -> str:
    """标注这一项是命令行给的、meta.json 里的，还是兜底默认。"""
    src = origins.get(key)
    if src == "meta":
        return "（来自 meta.json）"
    if src == "default":
        if key == "status":
            return "（默认值：连载中的书加 --status 连载中，或写进 meta.json）"
        return "（默认值：写进 meta.json 就不必每次传）"
    return ""


def build_parser() -> argparse.ArgumentParser:
    """只建 parser，不解析参数；供 MCP / JSON Schema 反射使用。"""
    ap = argparse.ArgumentParser(
        description="把抽取批次合并为 data.json",
        epilog="书名/作者/题材/平台/状态写在 <book>/meta.json，只需第一次传；"
               "命令行传了就是本次覆盖，并写回 meta.json。")
    add_book(ap)
    # 这五项都有 meta.json 兜底，所以默认留空：空 = 没传，交给 meta.json 决定。
    ap.add_argument("--title", default="", help="覆盖书名（默认 meta.json → 源文件名）")
    ap.add_argument("--author", default="", help="覆盖作者（默认 meta.json → 源文件名）")
    ap.add_argument("--genre", default="", help="覆盖题材（默认 meta.json，再默认 未标注）")
    ap.add_argument("--platform", default="", help="覆盖平台（默认 meta.json）")
    ap.add_argument("--status", default="",
                    help="完结 / 连载中 / 太监（默认 meta.json，再默认 完结）")
    ap.add_argument("--elapsed", type=int, default=0, help="处理耗时（秒），写入 meta.elapsed_sec")
    ap.add_argument("--allow-lint-errors", action="store_true",
                    help="批次自检有 error 也强行合并（不推荐）")
    add_json(ap)
    return ap


def main():
    ap = build_parser()
    args = ap.parse_args()
    book = book_of(args.book)

    profile, origins = resolve_profile(book, {k: getattr(args, k)
                                              for k in ("title", "author", "genre",
                                                        "platform", "status")})

    # merge_book 内部会打印进度（读入批次、别名归并…），--json 时把它们赶到
    # stderr，stdout 只留最后那一个 JSON，否则上游拿到的不是合法 JSON。
    _saved_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr

    data, merge_log, out, stats = merge_book(
        book,
        out="",
        batches="",
        title=profile["title"],
        author=profile["author"],
        genre=profile["genre"],
        platform=profile["platform"],
        status=profile["status"],
        elapsed=args.elapsed,
        allow_lint_errors=args.allow_lint_errors,
    )

    # 第一次合并把身份落盘：之后重跑 merge 不再需要任何标注参数。
    mpath = write_meta(book, {k: data["meta"].get(k) for k in
                              ("title", "author", "genre", "platform", "status")})

    # level / branch 不会由批次自动生成，也不会被 merge 推导；整片缺失时地点志
    # 与地图分层会静默退化，所以在合并出口就点出来。
    no_tax = [p for p in (data.get("places") or [])
              if not (isinstance(p.get("level"), int) and p.get("branch"))]

    if args.json:
        sys.stdout = _saved_stdout
        emit_json("merge", book, 0,
                  stats=stats, profile=profile, origins=origins,
                  meta_file=mpath.name, output=str(out),
                  places_missing_taxonomy=len(no_tax),
                  warnings=None if not no_tax else [
                      f"{len(no_tax)} 个地点缺 level / branch：先跑 place_levels.py check 看清单，"
                      "再 write 补能确定的"])
        return 0

    print(f"\n实体    {stats['entities_in']} → {stats['entities_out']}（去重）")
    print(f"关系    {stats['relations_in']} → {stats['relations_out']}（去重）")
    print(f"章节    {stats['chapters_out']} / {stats['chapters_total']}"
          f"（覆盖 {stats['chapters_out'] / max(stats['chapters_total'], 1):.1%}）")
    print(f"伏笔    {stats['foreshadows_in']} → {stats['foreshadows_out']}（去重），"
          f"超期阈值 {stats['threshold']} 章")
    print(f"境界    {stats['realms']}")
    print(f"地点    {stats['places']}　设定 {stats['concepts']}")
    print(f"空间关系 {stats['spatial']} 条（新增地点 {stats['spatial_places']} 个）")
    if stats.get("spatial_nodes"):
        print(f"示意坐标 {stats['spatial_nodes']} 个节点 / {stats['spatial_regions']} 个区域")
    print(f"字数    {stats['chars']:,}")
    print(f"状态    {profile['status']}" + _origin_hint("status", origins))

    print(f"身份    {data['meta']['title']} · {data['meta']['genre']}"
          f" · {data['meta']['platform'] or '未标注平台'} → {mpath.name}")
    print(f"输出    {out}")

    if no_tax:
        print(f"提示    {len(no_tax)} 个地点缺 level / branch：先跑 "
              f"place_levels.py --book {book} check 看清单，再 write 补能确定的")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
