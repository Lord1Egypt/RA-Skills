"""商业地产容积率与车位配比。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, ROUND_CEILING, localcontext
from pathlib import Path

TITLE = "商业地产容积率与车位配比"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供可研辅助，须由专业人员复核，不构成最终审计或审批结论。"
ZERO = D("0")
ONE = D("1")
MODES = {"ceil": ROUND_CEILING, "half_up": ROUND_HALF_UP}
MESSAGES = {"FAR": "计容面积超限", "DENSITY": "建筑基底超限", "PARKING": "车位不足"}


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,18}(?:[.][0-9]{1,6})?", raw):
        raise ValueError("仅接受普通十进制数，整数最多18位，小数最多6位")
    return D(raw)


def number(row, key, *, positive=False, ratio=False):
    v = row[key]
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 必须是数值")
    n = token(str(v))
    if n < ZERO or (positive and not n) or (ratio and n > ONE):
        raise ValueError(f"{key} 超出允许范围")
    return n or ZERO


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象字段须恰为 {names}")


def rows(obj, key, names):
    items = obj[key]
    if not isinstance(items, list) or not 1 <= len(items) <= 1000:
        raise ValueError(f"{key} 须有1至1000项")
    seen = set()
    for item in items:
        fields(item, "id " + names)
        name = item["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]{1,64}", name):
            raise ValueError(f"{key} 标识无效")
        if name in seen:
            raise ValueError(f"{key} 标识重复")
        seen.add(name)
        yield name, item


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_json(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def build_demo_data():
    def layout(name, retail, office, footprint, spaces):
        return dict(id=name, footprint=footprint, spaces=spaces, uses=[
            dict(id="零售", gross=retail, excluded=200, usable=D(retail) - D("300")),
            dict(id="办公", gross=office, excluded=100, usable=D(office) - D("250"))])

    return dict(parcel=5200, land_excluded=200, max_far="2", max_density="0.4",
                rules=[dict(id="零售", per_100="1.5", share="0.8", rounding="ceil"),
                       dict(id="办公", per_100="1", share="1", rounding="half_up")],
                variants=[layout("紧凑", 3200, 5100, 1750, 95),
                          layout("均衡", 4200, 6100, 2000, 108),
                          layout("扩建", 4800, 6500, 2100, 90)])


def evaluate(name, layout, rules, land, far_cap, base_cap):
    base = number(layout, "footprint", positive=True)
    spaces = number(layout, "spaces")
    if spaces != spaces.to_integral_value() or base > land:
        raise ValueError("车位须为整数，基底不得超过净地")
    gross = counted = usable = required = ZERO
    uses = []
    for uid, u in rows(layout, "uses", "gross excluded usable"):
        if uid not in rules:
            raise ValueError("用途缺少配套规则")
        area = number(u, "gross", positive=True)
        excluded = number(u, "excluded")
        net = number(u, "usable")
        if max(excluded, net) > area:
            raise ValueError("免计面积或可用面积超过建筑面积")
        included = area - excluded
        rule = rules[uid]
        raw = included * rule["per_100"] * rule["share"] / D("100")
        need = raw.quantize(ONE, rounding=MODES[rule["rounding"]])
        uses.append(dict(id=uid, gross=area, excluded=excluded, counted=included,
                         usable=net, raw_spaces=raw, required=need))
        gross += area
        counted += included
        usable += net
        required += need
    if base > gross:
        raise ValueError("基底超过总建筑面积")
    margins = dict(FAR=far_cap - counted, DENSITY=base_cap - base, PARKING=spaces - required)
    violations = [k for k, v in margins.items() if v < ZERO]
    status = "CRITICAL" if violations else "WARN" if ZERO in margins.values() else "OK"
    return dict(id=name, status=status, violations=violations, margins=margins,
                footprint=base, spaces=spaces, gross=gross, counted=counted, usable=usable,
                far=(counted / land).quantize(D("0.000001"), rounding=ROUND_HALF_UP),
                density=(base / land).quantize(D("0.000001"), rounding=ROUND_HALF_UP),
                required=required, uses=uses)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        fields(data, "parcel land_excluded max_far max_density rules variants")
        parcel = number(data, "parcel", positive=True)
        excluded = number(data, "land_excluded")
        land = parcel - excluded
        if land <= ZERO:
            raise ValueError("净地面积须大于零")
        far = number(data, "max_far", positive=True)
        density = number(data, "max_density", positive=True, ratio=True)
        far_cap, base_cap = land * far, land * density
        rules = {}
        for uid, r in rows(data, "rules", "per_100 share rounding"):
            mode = r["rounding"]
            if not isinstance(mode, str) or mode not in MODES:
                raise ValueError("rounding 仅支持 ceil 或 half_up")
            rules[uid] = dict(id=uid, per_100=number(r, "per_100"),
                              share=number(r, "share", positive=True, ratio=True), rounding=mode)
        variants = [evaluate(name, v, rules, land, far_cap, base_cap)
                    for name, v in rows(data, "variants", "footprint spaces uses")]
        eligible = [v for v in variants if not v["violations"]]
        eligible.sort(key=lambda v: (-v["usable"], v["id"]))
        return dict(policy=POLICY, disclaimer=NOTICE, parcel=parcel, land_excluded=excluded,
                    land=land, max_far=far, max_density=density, far_cap=far_cap,
                    base_cap=base_cap, rules=list(rules.values()), variants=variants,
                    ranking=[v["id"] for v in eligible])


def markdown_id(name):
    # rows() excludes backticks, whitespace and table delimiters.
    return f"`{name}`"


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"全部规则与阈值均为{POLICY}。{NOTICE}", "",
             "## 用地与配建规则", "",
             f"宗地 {r['parcel']} ㎡，扣除 {r['land_excluded']} ㎡，净地 {r['land']} ㎡。",
             f"容积率上限 {r['max_far']}，计容上限 {r['far_cap']} ㎡。"
             f"密度上限 {r['max_density']}，基底上限 {r['base_cap']} ㎡。", ""]
    for rule in r["rules"]:
        lines.append(f"- {markdown_id(rule['id'])} 每百计容平方米 {rule['per_100']} 位，"
                     f"共享后保留系数 {rule['share']}，取整 {rule['rounding']}。")
    ranking = " → ".join(markdown_id(name) for name in r["ranking"])
    lines += ["", "## 达标方案按可用面积降序", "", ranking or "无达标方案",
              "", "等于任一限值且无超限时标记 WARN。面积单位为平方米。"]
    for v in r["variants"]:
        reason = "、".join(MESSAGES[k] for k in v["violations"])
        m = v["margins"]
        lines += ["", f"## {markdown_id(v['id'])} · {v['status']} {reason}".rstrip(), "",
                  f"总建筑面积 {v['gross']}，计容 {v['counted']}，容积率 {v['far']}，"
                  f"基底 {v['footprint']}，密度 {v['density']}，可用 {v['usable']}。",
                  f"车位需求 {v['required']}，供给 {v['spaces']}。"
                  f"余量分别为计容 {m['FAR']}、基底 {m['DENSITY']}、车位 {m['PARKING']}。", "",
                  "|用途|建筑面积|免计|计容|可用|共享后未取整|所需车位|", "|---|---:|---:|---:|---:|---:|---:|"]
        for u in v["uses"]:
            lines.append(f"|{markdown_id(u['id'])}|{u['gross']}|{u['excluded']}|{u['counted']}|"
                         f"{u['usable']}|{u['raw_spaces']}|{u['required']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 路径")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="有超限方案时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else read_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        output = json.dumps(report, default=plain, ensure_ascii=False, indent=2)
        print(output if args.format == "json" else render_markdown(json.loads(output)))
        return 2 if args.strict_exit and any(v["violations"] for v in report["variants"]) else 0
    except (ValueError, DecimalException, OSError, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())

