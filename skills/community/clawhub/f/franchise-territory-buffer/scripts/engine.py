#!/usr/bin/env python3
"""加盟商圈保护与选址冲突，离线单日评审。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import combinations
from pathlib import Path

TITLE = "加盟商圈保护与选址冲突"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作选址辅助工具，不构成最终审计结论，须由专业人员复核。"
ZERO = D("0")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数")
    token = str(value)
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,18}(?:\.[0-9]{1,6})?", token):
        raise ValueError("仅支持普通十进制，整数部分最多18位，小数最多6位")
    return D(token) or ZERO


def plain(value):
    token = format(value or ZERO, "f")
    return token.rstrip("0").rstrip(".") if "." in token else token


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse(raw):
    return json.loads(raw, parse_float=number, parse_int=number, parse_constant=number,
                      object_pairs_hook=unique_object)


def fields(row, names):
    if not isinstance(row, dict) or set(row) != set(names.split()):
        raise ValueError(f"字段须恰为 {names}")


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def sites(rows, existing, seen):
    if not isinstance(rows, list) or not ((0 <= len(rows) <= 500) if existing
                                         else (1 <= len(rows) <= 12)):
        raise ValueError("存量点须为0至500条，候选点须为1至12条")
    result = {}
    for row in rows:
        fields(row, "id x y radius " + ("start end" if existing else "contribution"))
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Z][A-Z0-9-]{0,23}", key):
            raise ValueError("请使用大写字母开头的匿名编号，限大写字母、数字和短横线，最多24位")
        if key in seen:
            raise ValueError("点位编号重复")
        seen.add(key)
        site = {k: number(row[k]) for k in ("x", "y", "radius")}
        if site["radius"] < ZERO:
            raise ValueError("半径不得为负")
        if existing:
            site.update(start=day(row["start"]), end=day(row["end"]))
            if site["start"] > site["end"]:
                raise ValueError("保护期起止倒置")
        else:
            site["contribution"] = number(row["contribution"])
            if site["contribution"] < ZERO:
                raise ValueError("贡献不得为负")
        result[key] = site
    return dict(sorted(result.items()))


def distance_sq(a, b):
    dx, dy = a["x"] - b["x"], a["y"] - b["y"]
    return dx * dx + dy * dy


def ranking(candidates, blocked, edges):
    available = [key for key in candidates if key not in blocked]
    feasible = []
    for size in range(1, len(available) + 1):
        for ids in combinations(available, size):
            if any(pair in edges for pair in combinations(ids, 2)):
                continue
            total = sum((candidates[key]["contribution"] for key in ids), ZERO)
            feasible.append((total, ids))
    feasible.sort(key=lambda item: (-item[0], item[1]))
    return [dict(ids=list(ids), total=plain(total)) for total, ids in feasible]


def calculate(data):
    # Two squared differences of 18+6 digit coordinates fit exactly in 51 digits.
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return review(data)


def review(data):
    fields(data, "as_of boundary existing candidates")
    when = day(data["as_of"])
    boundary = data["boundary"]
    if boundary not in ("inclusive", "exclusive"):
        raise ValueError("boundary 仅限 inclusive 或 exclusive")
    seen = set()
    existing = sites(data["existing"], True, seen)
    candidates = sites(data["candidates"], False, seen)
    active = [k for k, v in existing.items() if v["start"] <= when <= v["end"]]
    inactive = [k for k in existing if k not in active]
    radii = {k: v["radius"] * v["radius"] for k, v in {**existing, **candidates}.items()}

    def hit(d2, key):
        return d2 <= radii[key] if boundary == "inclusive" else d2 < radii[key]

    conflicts = []
    blocked = set()
    edges = set()
    for a in active:
        for b, site in candidates.items():
            d2 = distance_sq(existing[a], site)
            if hit(d2, a):
                blocked.add(b)
                conflicts.append(dict(kind="existing", ids=[a, b], distance_sq=plain(d2),
                                      owners=[a]))
    for a, b in combinations(candidates, 2):
        d2 = distance_sq(candidates[a], candidates[b])
        owners = [k for k in (a, b) if hit(d2, k)]
        if owners:
            edges.add((a, b))
            conflicts.append(dict(kind="pair", ids=[a, b], distance_sq=plain(d2),
                                  owners=owners))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, as_of=when.isoformat(),
                boundary=boundary, active=active, inactive=inactive,
                radius_sq={k: plain(v) for k, v in radii.items()},
                level="CRITICAL" if conflicts else "WARNING" if inactive else "OK",
                conflicts=conflicts, blocked=sorted(blocked),
                ranking=ranking(candidates, blocked, edges))


def demo():
    return dict(as_of="2026-06-01", boundary="inclusive",
                existing=[dict(id="E1", x=0, y=0, radius=500,
                               start="2026-01-01", end="2026-06-01"),
                          dict(id="E2", x=2000, y=0, radius=300,
                               start="2025-01-01", end="2025-12-31")],
                candidates=[dict(id="A", x=300, y=400, radius=100, contribution=90),
                            dict(id="B", x=900, y=0, radius=200, contribution="75.25"),
                            dict(id="C", x=1050, y=0, radius=100, contribution=70),
                            dict(id="D", x=2000, y=0, radius=100, contribution=60)])


def markdown(r):
    def labels(ids):
        return "、".join(ids) or "无"

    mode = "含边界" if r["boundary"] == "inclusive" else "不含边界"
    lines = [f"# {TITLE}", "", NOTICE, "", f"保护规则、阈值及排序口径均为{POLICY}。",
             "", f"评审日 {r['as_of']}，{mode}，等级 **{r['level']}**。",
             "", f"有效存量点为 {labels(r['active'])}。保护期外点为 {labels(r['inactive'])}。",
             "", f"受存量保护限制的候选点为 {labels(r['blocked'])}。",
             "", "## 冲突明细", "", "|类型|点位|距离平方（平方米）|命中方及半径平方（平方米）|",
             "|---|---|---:|---|"]
    for c in r["conflicts"]:
        kind = "存量保护" if c["kind"] == "existing" else "候选互斥"
        owners = "、".join(f"{k}（{r['radius_sq'][k]}）" for k in c["owners"])
        lines.append(f"|{kind}|{labels(c['ids'])}|{c['distance_sq']}|{owners}|")
    if not r["conflicts"]:
        lines.append("|无|—|—|—|")
    lines += ["", "## 可行组合", "", "|排名|候选点|贡献合计|", "|---:|---|---:|"]
    for i, row in enumerate(r["ranking"], 1):
        lines.append(f"|{i}|{labels(row['ids'])}|{row['total']}|")
    if not r["ranking"]:
        lines.append("|—|无可行非空组合|—|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


class InputPath(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error("--input 只能指定一次")
        if re.search(r"[\x00-\x1f\x7f-\x9f]", values):
            parser.error("输入路径含控制字符")
        setattr(namespace, self.dest, Path(values))


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", action=InputPath, help="指定一个 JSON 文件，仅限一次，路径禁用控制字符")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        reason = "无法读取输入文件" if isinstance(exc, OSError) else str(exc)
        print(f"[ERROR] 输入无效，{reason}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
