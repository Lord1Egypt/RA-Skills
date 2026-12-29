#!/usr/bin/env python3
"""地下直管段净距与覆土辅助审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import combinations
from pathlib import Path

TITLE = "燃气/电力/给排水/通信地下三维管线净距规范校验与交叉碰撞风险分级审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助筛查，非最终审计结论。GB 50289 仅作参考，所有限值须经项目复核。"
ZERO, ONE = D(0), D(1)
KINDS = ("gas", "power", "water", "sewage", "heat", "telecom")
# 上三角，含同类。全部为拟议 / PENDING_POLICY_PARAM 示意值（米）。
H = ("1 1 1 1 1.5 1", "0.5 0.5 0.5 1 0.5", "0.5 1 1 0.5",
     "0.5 1 0.5", "1 1", "0.5")
V = ("0.3 0.5 0.3 0.3 0.5 0.3", "0.2 0.3 0.3 0.5 0.3", "0.2 0.4 0.3 0.2",
     "0.2 0.3 0.2", "0.3 0.3", "0.2")
LIMITS = {(kind, other): (D(h), D(v))
          for i, kind in enumerate(KINDS)
          for other, h, v in zip(KINDS[i:], H[i].split(), V[i].split(), strict=True)}
COVER = dict(zip(KINDS, map(D, "0.9 0.7 0.7 0.7 0.8 0.6".split()), strict=True))


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, D, int)):
        raise ValueError("需要十进制数")
    if not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError("数值限整数部分九位、小数六位，禁止指数")
    return D(value) or ZERO


def display(value):
    rounded = value.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError("字段须为 " + keys)


def point(raw):
    if not isinstance(raw, list) or len(raw) != 3:
        raise ValueError("端点须为三维坐标数组")
    return tuple(map(number, raw))


def parse(data):
    fields(data, "road_z pipes")
    road = number(data["road_z"])
    rows = data["pipes"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 200:
        raise ValueError("pipes 须有 1 至 200 条管段")
    pipes = {}
    for row in rows:
        fields(row, "id type start end diameter")
        key, kind = row["id"], row["type"]
        if (not isinstance(key, str) or not re.fullmatch("[A-Z][A-Z0-9]{0,9}", key)
                or key in pipes):
            raise ValueError("管段编号无效或重复")
        if kind not in KINDS:
            raise ValueError("管线类型无效")
        p, q = point(row["start"]), point(row["end"])
        diameter = number(row["diameter"])
        if p == q or diameter <= ZERO:
            raise ValueError("管长与外径须为正")
        pipes[key] = (kind, p, q, diameter / D(2))
    return road, pipes


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def dot(a, b):
    return sum((x * y for x, y in zip(a, b)), ZERO)


def nearest(p, q, r, s, dimensions):
    """Minimize |w + t*u - k*v|² on the unit square. Keep a common denominator."""
    u, v, w = sub(q, p), sub(s, r), sub(p, r)
    x, y, z = (vec[:dimensions] for vec in (u, v, w))
    a, b, c = dot(x, x), dot(x, y), dot(y, y)
    d, e = dot(x, z), dot(y, z)
    det = a * c - b * b
    candidates = []
    # Each edge contributes its clamped point projection, even for vertical shafts.
    for fixed in (ZERO, ONE):
        for t, k, den in ((fixed * c, e + fixed * b, c),
                          (fixed * b - d, fixed * a, a)):
            if den:
                candidates.append((min(den, max(ZERO, t)), min(den, max(ZERO, k)), den))
        candidates.extend((fixed, end, ONE) for end in (ZERO, ONE))
    t, k = b * e - c * d, a * e - b * d
    if det and ZERO <= t <= det and ZERO <= k <= det:
        candidates.append((t, k, det))

    best = None
    heights = []
    for t, k, den in candidates:
        delta = tuple(wi * den + ui * t - vi * k for wi, ui, vi in zip(w, u, v))
        sq = dot(delta[:dimensions], delta[:dimensions])
        denom = den * den
        if best is None or sq * best[1] < best[0] * denom:
            best = sq, denom
            heights.clear()
        if sq * best[1] == best[0] * denom:
            heights.append((delta[2], den))
    # Parallel projected segments can have a continuum of minimizers.
    # Signed height is affine on it, so a sign change implies zero separation.
    low = high = heights[0]
    for h, n in heights[1:]:
        if h * low[1] < low[0] * n:
            low = h, n
        if h * high[1] > high[0] * n:
            high = h, n
    height = low if low[0] > ZERO else (-high[0], high[1]) if high[0] < ZERO else (ZERO, ONE)
    return best, height


def check_pair(i, j, left, right):
    first, p, q, ra = left
    second, r, s, rb = right
    radius = ra + rb
    h, v = LIMITS.get((first, second)) or LIMITS[second, first]
    (xy, n), (dz, m) = nearest(p, q, r, s, 2)
    (space, den), _ = nearest(p, q, r, s, 3)
    vertical = xy <= radius * radius * n
    breach = dz < (radius + v) * m if vertical else xy < (radius + h) ** 2 * n
    collision = space <= radius * radius * den
    level, code = "OK", "PASS"
    if collision:
        level, code = "CRITICAL", "COLLISION"
    elif breach:
        level = "CRITICAL" if {"gas", "power"} & {first, second} else "WARNING"
        code = "VERTICAL" if vertical else "HORIZONTAL"
    return dict(ids=[i, j], horizontal=display((xy / n).sqrt() - radius),
                vertical=display(dz / m - radius), spatial=display((space / den).sqrt() - radius),
                min_horizontal=display(h), min_vertical=display(v),
                axis="vertical" if vertical else "horizontal", level=level, code=code)


def calculate(data):
    with localcontext() as ctx:
        # Cross-products for squared distance comparisons have degree at most 18.
        ctx.prec, ctx.rounding = 320, ROUND_HALF_UP
        road, pipes = parse(data)
        covers, pairs, clashes = [], [], []
        for key in sorted(pipes):
            kind, p, q, radius = pipes[key]
            depth = road - max(p[2], q[2]) - radius
            level = "CRITICAL" if depth <= ZERO else "WARNING" if depth < COVER[kind] else "OK"
            covers.append(dict(id=key, type=kind, cover=display(depth),
                               min_cover=display(COVER[kind]), level=level))
            if level != "OK":
                clashes.append(dict(ids=[key], level=level, code="COVER"))
        for i, j in combinations(sorted(pipes), 2):
            pair = check_pair(i, j, pipes[i], pipes[j])
            pairs.append(pair)
            if pair["level"] != "OK":
                clashes.append({key: pair[key] for key in ("ids", "level", "code")})
        clashes.sort(key=lambda row: (row["level"], row["code"] != "COLLISION", row["ids"]))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, road_z=display(road),
                    covers=covers, pairs=pairs, clashes=clashes)


def build_demo_data():
    return dict(road_z=0, pipes=[
        dict(id="G", type="gas", start=[0, 0, -2], end=[10, 0, -2], diameter="0.4"),
        dict(id="P", type="power", start=[4, -2, "-1.5"], end=[4, 2, "-1.5"], diameter="0.2"),
        dict(id="W", type="water", start=[8, -2, -2], end=[8, 2, -2], diameter="0.3"),
        dict(id="T", type="telecom", start=[0, 5, "-0.6"], end=[10, 5, "-0.5"], diameter="0.2")
    ])


def render_markdown(report):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             f"单位为米，路面高程 {report['road_z']}。判级使用舍入前数值。",
             "", "## 风险清单", ""]
    labels = {"COLLISION": "接触或碰撞", "COVER": "覆土不足",
              "VERTICAL": "垂直净距不足", "HORIZONTAL": "水平净距不足"}
    for item in report["clashes"]:
        lines.append(f"- **{item['level']}** {' / '.join(item['ids'])}　{labels[item['code']]}")
    if not report["clashes"]:
        lines.append("未触发风险。")
    lines += ["", "## 管段覆土", "", "|编号|类型|最小覆土|限值|等级|", "|---|---|---:|---:|---|"]
    for row in report["covers"]:
        lines.append("|{id}|{type}|{cover}|{min_cover}|{level}|".format(**row))
    lines += ["", "## 管对净距", "", "水平与垂直栏依次列计算值和拟议下限。仅校验所选方向，三维接触独立判定。",
              "", "|管对|水平|垂直|三维|方向|等级|", "|---|---:|---:|---:|---|---|"]
    for row in report["pairs"]:
        axis = "水平" if row["axis"] == "horizontal" else "垂直"
        lines.append(("|{ids[0]} / {ids[1]}|{horizontal} / {min_horizontal}|"
                      "{vertical} / {min_vertical}|{spatial}|{direction}|{level}|")
                     .format(direction=axis, **row))
    return "\n".join(lines)


def unique_object(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("JSON 含重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数错误，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="出现 CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=number, parse_float=number,
            parse_constant=number, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError, DecimalException):
        print("[ERROR] 无法读取或解析 UTF-8 JSON 输入", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(x["level"] == "CRITICAL" for x in report["clashes"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
