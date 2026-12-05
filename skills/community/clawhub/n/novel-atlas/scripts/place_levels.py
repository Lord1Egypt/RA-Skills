#!/usr/bin/env python3
"""place_levels.py — 检查并按结构推导 `places[].level` / `branch`。

为什么要有这个脚本：`level` / `branch` 不是原文抽取字段，1.2.9 之前一直靠
事后手工补写进 `data.json`；只要重跑 `merge.py`（用批次重建 places），这层
标注就整体丢失，地点志退化成分组平铺、地图分层只剩骨架，而 `validate.py`
以前对缺字段是静默放行的。本脚本把「缺了怎么办」变成一条可执行的路径：

1. `--check`：只体检。有地点拿不到层级（例如有父级但名字看不出类型、或没有
   父级的城池）就以退出码 1 结束，用来卡住「先发布再说」。
2. `--write`：把**能确定**的推导结果写回 `data.json`。推导只依赖结构，不猜
   剧情：`level` 取「父级 +1」（同一父级下允许同级嵌套），再用名称类型收窄；
   `branch` 一律继承父级，只有根节点才用名称关键词判定。
   没有 `parent` 的地点，如果 `attrs` 里写着所属势力、而该势力自己有驻地地点，
   就把驻地当作地理父级回挂——势力可以同时是地点，但 `parent` 里只能写地点 id。
3. 拿不准的（无父级却像城池、名字无类型词）**不写**，列进报告等人工判定——
   给地点硬凑一个 L1 根比留空更糟。

推导规则的出处是 `references/place-taxonomy.md`（level 表示地理类型，不是
parent 深度）。

用法：
    python "<SKILL_DIR>/scripts/place_levels.py" --book output/{书名}            # 等同 check
    python "<SKILL_DIR>/scripts/place_levels.py" --book output/{书名} write --report output/{书名}/place-levels.md
    python "<SKILL_DIR>/scripts/place_levels.py" --book output/{书名} audit --report output/{书名}/place-audit.md

`check` 只读，有地点定不了级就退出码 1；`write` 把能确定的写回 data.json；
`audit` 也只读，只把根节点、结构问题和简介里的地点线索摊开，是否改父级由
agent 回原文判断——脚本不代替 agent 做地理判断。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402,F401  (支持扁平模块分发形态)
from novel_atlas.book import add_book, add_json, book_of, data_file, emit_json  # noqa: E402

# 名称类型词：用来把「父级 +1」的默认值收窄到具体类型。长词优先，避免
# 「洞府」被「府」抢先匹配。
LEVEL_HINTS = (
    (4, ("洞府", "洞天", "石室", "密室", "宗门", "宗", "门", "派", "阁", "殿",
         "堂", "院", "府", "宫", "塔", "祠", "居", "斋", "屋", "房", "庐", "舍")),
    (3, ("坊市", "集市", "城池", "山脉", "山门", "平原", "沙漠", "战场",
         "城", "镇", "村", "关", "寨", "山", "脉", "峰", "岭", "谷", "崖",
         "岛", "礁", "渊", "渡", "港", "湖", "河")),
    (2, ("内海", "外海", "王国", "帝国", "国", "州", "郡", "域", "秘境",
         "禁地", "遗迹", "群岛", "海域")),
    (1, ("大陆", "之地", "大界")),
)
BRANCH_HINTS = (
    ("ocean", ("海", "洋", "岛", "礁", "渊", "港")),
    ("realm", ("界", "秘境", "禁地", "仙界", "灵界")),
)


def type_level(name: str) -> int | None:
    for level, words in LEVEL_HINTS:
        if any(w in name for w in words):
            return level
    return None


def type_branch(name: str) -> str | None:
    for branch, words in BRANCH_HINTS:
        if any(w in name for w in words):
            return branch
    return None


# 地点的「归属势力」可能写在多个键里，和查看器的口径保持一致。
OWNER_KEYS = ("所属势力", "门派", "势力", "所属")


def owner_name(place: dict) -> str:
    attrs = place.get("attrs") or {}
    for key in OWNER_KEYS:
        value = attrs.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def resolve_owner_seat(place: dict, by_id: dict[str, dict],
                       entities: list[dict] | None) -> tuple[str, str]:
    """按所属势力的驻地找地理父级。

    势力可以同时是地点：宗门/家族/帮派占据的山门、山谷、宅院本身就在
    `places` 里。这里不把实体 id 写进 `parent`，而是找到该势力 `attrs.驻地`
    对应的地点，再把父级指过去；找不到就返回空，交给人工判定。
    """
    owner = owner_name(place)
    if not owner:
        return "", ""
    org = next((e for e in (entities or [])
                if e.get("type") == "org" and e.get("name") == owner), None)
    if not org:
        return "", ""
    attrs = org.get("attrs") or {}
    seat = ""
    for key in ("驻地", "山门", "宗门", "所在地"):
        value = attrs.get(key)
        if isinstance(value, str) and value.strip():
            seat = value.strip()
            break
    if not seat:
        return "", ""
    matched = [p for p in by_id.values() if p.get("name") == seat]
    if len(matched) != 1 or matched[0].get("id") == place.get("id"):
        return "", ""
    return matched[0]["id"], f"所属势力 {owner} 的驻地「{seat}」"


def derive(place: dict, by_id: dict[str, dict],
           entities: list[dict] | None = None) -> tuple[dict, str]:
    """返回 ({level, branch}, 依据)。拿不准的字段不放进结果。

    `level` 表示地理类型，但结构上必须满足「除 L1 外都有 parent、且不跨级」，
    所以以父级为锚：默认取 `父级 + 1`，只有名称类型恰好等于父级时按同级嵌套
    （国下挂州都是 L2）。名称类型与结构冲突时按结构取，并在依据里标「复核」——
    宁可层级保守，也不要造出一个校验过不去的假深度。

    没有 `parent` 时先看 `attrs` 的所属势力：势力在 `places` 里有驻地地点，
    就用驻地当父级（结果里带 `parent`）；否则仍按根节点处理并标复核。
    """
    name = place.get("name") or ""
    parent_id = place.get("parent") or ""
    parent = by_id.get(parent_id)
    out, why = {}, []

    if parent_id and parent is None:
        # 断链的父级不能当根节点处理，否则会把错结构包装成合法 L1
        return {}, "父级 %s 不存在" % parent_id

    if not parent_id:
        seat_id, seat_why = resolve_owner_seat(place, by_id, entities)
        if seat_id:
            parent_id = seat_id
            parent = by_id.get(seat_id)
            out["parent"] = seat_id
            why.append(seat_why + "，回挂为父级")

    if isinstance(place.get("level"), int):
        # 已有 level 的一律保留，只补 branch（避免覆盖人工判定）
        out["level"] = place["level"]
        why.append("保留已有 L%d" % place["level"])

    hint = type_level(name)
    if "level" in out:
        pass
    elif parent is None:
        if hint == 4 and not place.get("virtual"):
            # 宗门/洞府/殿阁这类结构不可能是地理根节点；宁可留空等人工补
            # 父级，也不要把一间石屋兜底成和大陆并列的 L1。
            why.append("名称像 L4（宗门/洞府/殿阁）但没有父级，需人工补")
        else:
            # 其他根节点只能是 L1；名称像 L2+ 说明缺一个父级容器，需要人工补
            out["level"] = 1
            why.append("无父级→L1" + ("（名称像 L%d，疑似缺父级容器，复核）" % hint
                                      if hint and hint > 1 else ""))
    else:
        pl = parent.get("level")
        if isinstance(pl, int):
            cand = pl if (hint is not None and hint == pl) else min(pl + 1, 4)
            out["level"] = cand
            why.append("父级 L%d→L%d" % (pl, cand) + (
                "（名称像 L%d，按结构取，复核）" % hint
                if hint is not None and hint != cand else ""))
        else:
            why.append("父级 %s 自己也缺层级" % parent.get("id"))

    if "branch" not in out:
        b = type_branch(name)
        if parent is not None and parent.get("branch"):
            out["branch"] = parent["branch"]
            why.append("继承父级 %s" % parent["branch"])
        elif b:
            out["branch"] = b
            why.append("名称分支 %s" % b)
        elif parent is None:
            out["branch"] = "continent"
            why.append("根节点默认 continent（低置信）")

    return out, "；".join(why) or "无法推导"


# ---------- 地点树审计 ----------
# 简介里出现另一个地点名时，用相邻词判断它是在说「包含」还是「相邻/方向」。
# 脚本只把同级或更上位的「包含」语气列成较可能线索，邻近/方向另列参考；
# 是否真的改 parent，由 agent 回原文判断。
CONTAIN_AFTER = (
    "内", "中", "里", "上", "下", "边缘", "境内", "地界", "深处", "腹内",
    "山顶", "山腹", "谷内", "城中", "城内", "城外", "村中", "岛上",
    "岛西", "岛东", "山脚", "峰顶", "峰腰", "外围", "旁", "侧",
)
NEIGHBOR_AFTER = (
    "交界", "相邻", "紧邻", "靠近", "边界", "入口", "外", "附近", "相隔",
    "对面", "西", "东", "南", "北",
)
NEIGHBOR_BEFORE = ("通往", "通向", "连接")
CONTAIN_BEFORE = ("位于", "地处", "在", "属于", "归属", "进入",
                  "深入", "抵达", "来到")

# 这些名字在简介里经常是普通名词（「石屋内分设单间」），不是特指某个地点。
GENERIC_PLACE_NAMES = {
    "石屋", "石室", "药园", "大殿", "洞府", "密室", "阁楼", "茶馆",
    "客栈", "坊市", "山谷", "山脉", "小岛", "荒岛", "村落", "森林", "沼泽",
}


def _mention_kind(desc: str, start: int, name: str) -> str:
    after = desc[start + len(name):start + len(name) + 6]
    before = desc[max(0, start - 6):start]
    if any(after.startswith(w) for w in NEIGHBOR_AFTER):
        return "邻近"
    if any(before.endswith(w) for w in NEIGHBOR_BEFORE):
        return "邻近"
    if any(after.startswith(w) for w in CONTAIN_AFTER):
        return "包含"
    if any(before.endswith(w) for w in CONTAIN_BEFORE):
        return "包含"
    return "其他"


def _ancestors(place: dict, by_id: dict[str, dict]) -> set[str]:
    out, cur, seen = set(), place.get("parent"), set()
    while cur and cur in by_id and cur not in seen:
        seen.add(cur)
        out.add(cur)
        cur = by_id[cur].get("parent")
    return out


def _desc_mentions(place: dict, names: list[dict]) -> list[dict]:
    """按最长地名优先扫简介，避免「某山」被「某山脉」抢先匹配。"""
    desc = place.get("desc") or ""
    hits, used = [], []
    for other in names:
        if other.get("id") == place.get("id") or other.get("name") in GENERIC_PLACE_NAMES:
            continue
        start = 0
        while True:
            i = desc.find(other["name"], start)
            if i < 0:
                break
            end = i + len(other["name"])
            if any(a <= i < b or a < end <= b for a, b in used):
                start = i + 1
                continue
            used.append((i, end))
            hits.append({
                "id": other.get("id"),
                "name": other.get("name"),
                "level": other.get("level"),
                "kind": _mention_kind(desc, i, other["name"]),
                "snippet": desc[max(0, i - 16):end + 20],
            })
            start = end
    return hits


def audit_places(data: dict) -> dict:
    """只读审计：树结构 + 简介里的父级线索。"""
    places = data.get("places") or []
    by_id = {p.get("id"): p for p in places}
    names = sorted((p for p in places if len(p.get("name") or "") >= 2),
                   key=lambda p: len(p["name"]), reverse=True)
    roots = [p for p in places if not p.get("parent")]
    issues, hints, neighbors = [], [], []

    for p in places:
        lv, branch = p.get("level"), p.get("branch")
        parent = by_id.get(p.get("parent")) if p.get("parent") else None
        if p.get("parent") and parent is None:
            issues.append({"code": "断链", "place": p.get("name"),
                           "detail": f"parent={p['parent']} 不存在"})
            continue
        if not isinstance(lv, int) or isinstance(lv, bool) or lv not in (1, 2, 3, 4):
            issues.append({"code": "缺层级", "place": p.get("name"),
                           "detail": f"level={lv!r}"})
            continue
        if lv == 1 and p.get("parent"):
            issues.append({"code": "L1有父级", "place": p.get("name"),
                           "detail": p["parent"]})
        if lv > 1 and not p.get("parent"):
            issues.append({"code": "缺父级", "place": p.get("name"),
                           "detail": f"L{lv} 没有 parent"})
        if lv == 1 and not p.get("parent") and branch == "continent" \
                and not p.get("virtual") and type_level(p.get("name") or "") == 4:
            issues.append({"code": "L1结构", "place": p.get("name"),
                           "detail": "宗门/洞府/殿阁不能当地理根节点"})
        if parent:
            plv = parent.get("level")
            if isinstance(plv, int):
                if lv > plv + 1:
                    issues.append({"code": "跳级", "place": p.get("name"),
                                   "detail": f"L{lv} 挂在 L{plv} 的 {parent.get('name')} 下"})
                if lv < plv:
                    issues.append({"code": "层级倒挂", "place": p.get("name"),
                                   "detail": f"L{lv} 低于父级 {parent.get('name')} L{plv}"})
            if branch and parent.get("branch") and branch != parent["branch"]:
                issues.append({"code": "分支不一致", "place": p.get("name"),
                               "detail": f"{branch} / 父级 {parent.get('branch')}"})
            pf, cf = parent.get("first_ch"), p.get("first_ch")
            if isinstance(pf, int) and isinstance(cf, int) and pf > cf:
                hints.append({"code": "首现倒挂", "place": p.get("name"),
                              "detail": f"ch{cf} 早于父级 {parent.get('name')} ch{pf}"})

        # 简介线索只是证据：把简介里出现的其他地点、语气（包含/邻近）和当前父级
        # 一起列出来，由 agent 回原文判断要不要改 parent。脚本不自动定父级。
        anc = _ancestors(p, by_id)
        current = parent.get("name") if parent else ""
        for hit in _desc_mentions(p, names):
            if hit["kind"] == "其他" or hit["id"] in anc or hit["name"] == current:
                continue
            qlv = hit["level"]
            # 只列同级或更上位的地点；更下位的多半是简介在描述子地点。
            if isinstance(qlv, int) and isinstance(lv, int) and qlv > lv:
                continue
            item = {
                "code": "简介线索",
                "place": p.get("name"),
                "detail": f"当前父级 {current or '—'}；简介提到 {hit['name']}"
                          f"(L{qlv if qlv is not None else '?'}，{hit['kind']})："
                          f"「{hit['snippet']}」",
            }
            if hit["kind"] == "包含":
                hints.append(item)
            else:
                neighbors.append(item)

    # 重名只提示，不直接判错：同名地点在不同地域是允许的。
    seen = {}
    for p in places:
        seen.setdefault(p.get("name"), []).append(p.get("id"))
    for name, ids in seen.items():
        if name and len(ids) > 1:
            hints.append({"code": "重名", "place": name,
                          "detail": "、".join(ids)})

    return {
        "total": len(places),
        "roots": [{"id": p.get("id"), "name": p.get("name"),
                   "level": p.get("level")} for p in roots],
        "issues": issues,
        "hints": hints,
        "neighbors": neighbors,
    }


def print_audit(result: dict, quiet: bool = False) -> None:
    print(f"地点层级审计：{result['total']} 个地点 · {len(result['roots'])} 个根"
          f" · 结构问题 {len(result['issues'])} · 较可能线索 {len(result['hints'])}"
          f" · 邻接参考 {len(result['neighbors'])}")
    print("  根：" + "、".join(f"{r['name']}(L{r['level']})" for r in result["roots"]))
    if not quiet:
        for x in result["issues"]:
            print(f"  ✗ [{x['code']}] {x['place']}：{x['detail']}")
        for x in result["hints"]:
            print(f"  ? [{x['code']}] {x['place']}：{x['detail']}")
        if result["neighbors"]:
            names = "、".join(x["place"] for x in result["neighbors"][:10])
            print(f"  · 邻接/方向参考 {len(result['neighbors'])} 条（通常不是父级）：{names}"
                  + ("…" if len(result["neighbors"]) > 10 else ""))


def audit_report(result: dict, path: Path) -> None:
    lines = ["# 地点层级审计报告", "",
             f"- 地点 {result['total']} · 根 {len(result['roots'])}"
             f" · 结构问题 {len(result['issues'])}"
             f" · 较可能线索 {len(result['hints'])}"
             f" · 邻接参考 {len(result['neighbors'])}", "",
             "## 根节点", ""]
    lines += [f"- {r['name']}（`{r['id']}`）L{r['level']}" for r in result["roots"]]
    lines += ["", "## 结构问题", ""]
    lines += ([f"- **{x['code']}** {x['place']}：{x['detail']}" for x in result["issues"]]
              or ["- 无"])
    lines += ["", "## 较可能线索（简介 / 首现 / 重名）", "",
              "> 简介只按「包含」语气和层级筛候选；是否改 `parent` 要回原文确认。", ""]
    if result["hints"]:
        lines += ["| 类型 | 地点 | 说明 |", "|---|---|---|"]
        for x in result["hints"]:
            lines.append(f"| {x['code']} | {x['place']} | {x['detail']} |")
    else:
        lines.append("- 无")
    lines += ["", "## 邻接 / 方向参考（通常不是父级）", ""]
    if result["neighbors"]:
        lines += ["| 地点 | 说明 |", "|---|---|"]
        for x in result["neighbors"]:
            lines.append(f"| {x['place']} | {x['detail']} |")
    else:
        lines.append("- 无")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def build_parser() -> argparse.ArgumentParser:
    """只建 parser，不解析参数；供 MCP / JSON Schema 反射使用。"""
    ap = argparse.ArgumentParser(
        description="检查/推导/审计地点 L1–L4 与 branch",
        epilog="不带子命令时等同 check（只读，不改 data.json）。")
    add_book(ap)
    sub = ap.add_subparsers(dest="mode", metavar="{check,write,audit}")

    p_check = sub.add_parser("check", help="只体检，有地点定不了级退出码 1（默认）")
    p_check.add_argument("--report", default="", help="把逐条推导过程写成 markdown")
    p_check.add_argument("--quiet", action="store_true", help="不打印逐条清单，只看退出码")

    p_write = sub.add_parser("write", help="把可推导的 level/branch 写回 data.json")
    p_write.add_argument("--report", default="", help="把逐条推导过程写成 markdown")

    p_audit = sub.add_parser(
        "audit", help="辅助审计：导出树、结构问题与简介里的地点线索（只读，不判定父级）")
    p_audit.add_argument("--report", default="", help="把树、问题和简介线索写成 markdown")
    p_audit.add_argument("--quiet", action="store_true", help="只打印统计，不逐条列出")
    add_json(ap)
    for _p in sub.choices.values():
        add_json(_p, hidden=True)
    return ap


def main() -> int:
    ap = build_parser()
    args = ap.parse_args()
    if not args.mode:
        args.mode = "check"
    args.report = getattr(args, "report", "")
    args.quiet = getattr(args, "quiet", False)
    args.write = args.mode == "write"
    args.check = args.mode == "check"

    book = book_of(args.book)
    path = data_file(book)
    data = json.loads(path.read_text(encoding="utf-8"))
    places = data.get("places") or []
    entities = data.get("entities") or []
    by_id = {p.get("id"): p for p in places}

    if args.mode == "audit":
        result = audit_places(data)
        saved = sys.stdout
        if args.json:
            sys.stdout = sys.stderr
        print_audit(result, args.quiet)
        if args.report:
            audit_report(result, Path(args.report))
            print(f"  报告 {args.report}")
        # 脚本只对事实性的结构错误负责；简介线索交给 agent 判断，不算失败。
        code = 1 if result["issues"] else 0
        if args.json:
            sys.stdout = saved
            emit_json("place_levels audit", book, code,
                      total=result["total"], roots=len(result["roots"]),
                      issues=len(result["issues"]), hints=len(result["hints"]),
                      neighbors=len(result["neighbors"]),
                      root_items=result["roots"], issue_items=result["issues"],
                      hint_items=result["hints"],
                      neighbor_items=result["neighbors"])
        return code

    todo = [p for p in places if not (isinstance(p.get("level"), int) and p.get("branch"))]
    rows = []
    # 父级可能自己也在待补列表里，所以按「能定几个定几个」反复扫，直到不再前进。
    while True:
        progressed = False
        for p in todo:
            if isinstance(p.get("level"), int) and p.get("branch"):
                continue
            got, why = derive(p, by_id, entities)
            if "level" not in got or not got.get("branch"):
                continue
            if not isinstance(p.get("level"), int):
                p["level"] = got["level"]
            p["branch"] = p.get("branch") or got["branch"]
            if got.get("parent") and not p.get("parent"):
                p["parent"] = got["parent"]
            rows.append((p, got, why, True))
            progressed = True
        if not progressed:
            break

    unknown = []
    for p in todo:
        if isinstance(p.get("level"), int) and p.get("branch"):
            continue
        got, why = derive(p, by_id, entities)
        rows.append((p, got, why, False))
        unknown.append((p, why))
    filled = [r for r in rows if r[3]]

    # 字段齐全也可能结构非法：L2+ 必须有 parent，否则 validate.py 规则9 会拒绝
    # 整个 data.json。这里提前拦住，避免 check 报「待补 0」却让后续流程卡死。
    broken = [p for p in places
              if isinstance(p.get("level"), int) and not isinstance(p.get("level"), bool)
              and p["level"] > 1 and not p.get("parent")]

    # 已有 level 的旧数据也要查：一间石屋/洞府被写成 L1 根节点，结构合法但语义
    # 荒唐，validate 拦不住。这里按名称类型把它拎出来，要求重挂父级。
    root_suspects = [p for p in places
                     if p.get("level") == 1 and not p.get("parent")
                     and not p.get("virtual")
                     and type_level(p.get("name") or "") == 4]

    _saved_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr

    for p, got, why, ok in rows:
        mark = "✓" if ok else "✗"
        lv = got.get("level", "-")
        br = got.get("branch", "-")
        if not args.quiet:
            print(f"  {mark} {p.get('id'):<26} {p.get('name', ''):<12} "
                  f"L{lv} {br:<10} {why}")

    print(f"\n待补 {len(todo)} 个地点：可推导 {len(filled)} · 需人工判定 {len(unknown)}"
          f"（总 {len(places)}）")
    if unknown:
        print("  需人工补 parent 或类型的地点：" +
              "、".join(f"{p.get('name')}({why})" for p, why in unknown[:8]) +
              ("…" if len(unknown) > 8 else ""))
    if broken:
        print("  层级结构错误：" +
              "、".join(f"{p.get('name')}({p.get('id')}) L{p['level']} 没有 parent"
                       for p in broken[:8]) +
              ("…" if len(broken) > 8 else ""))
    if root_suspects:
        print("  疑似缺父级的 L1 结构：" +
              "、".join(f"{p.get('name')}({p.get('id')})" for p in root_suspects[:8]) +
              ("…" if len(root_suspects) > 8 else ""))

    if args.write and filled:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8", newline="\n")
        print(f"  写入 {path}")
    elif args.write and not todo:
        print("  无需改动")

    if args.report:
        lines = ["# 地点层级推导报告", "",
                 f"- 数据：`{path.as_posix()}`",
                 f"- 待补 {len(todo)} · 可推导 {len(filled)} · 需人工 {len(unknown)}"
                 f" · 层级结构错误 {len(broken)} · L1 结构 {len(root_suspects)}", "",
                 "| id | 名称 | 父级 | 推导 level | 推导 branch | 依据 | 状态 |",
                 "|---|---|---|---|---|---|---|"]
        for p, got, why, ok in rows:
            lines.append("| `%s` | %s | %s | %s | %s | %s | %s |" % (
                p.get("id"), p.get("name"), p.get("parent") or "-",
                got.get("level", "-"), got.get("branch", "-"), why,
                "已推导" if ok else "需人工"))
        Path(args.report).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        print(f"  报告 {args.report}")

    code = 1 if broken or root_suspects or (args.check and unknown) else 0

    if args.json:
        sys.stdout = _saved_stdout
        emit_json(f"place_levels {args.mode}", book, code,
                  total=len(places), pending=len(todo),
                  derivable=len(filled), manual=len(unknown),
                  invalid_parent=len(broken), l1_structures=len(root_suspects),
                  written=str(path) if (args.write and filled) else None,
                  report_file=args.report or None,
                  items=[{"id": p.get("id"), "name": p.get("name"),
                          "parent": p.get("parent"), "level": got.get("level"),
                          "branch": got.get("branch"), "why": why, "ok": ok}
                         for p, got, why, ok in rows])
        return code

    if broken or root_suspects or (args.check and unknown):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
