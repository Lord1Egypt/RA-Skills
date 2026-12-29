#!/usr/bin/env python3
"""海空危险品装箱单辅助预筛。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import combinations
from pathlib import Path

TITLE = "海运/空运危险品（IMDG / IATA）隔离配载禁忌校验与锂电池瓦时（Wh）限额合规审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = ("仅供物流辅助预筛，非认证危险品托运申报或最终合规审核。"
          "须人工核对现行危险货物表、特殊规定、包装指令、隔离条件及承运人要求。")
# IMDG 42-24 7.2.4, upper triangle including diagonal.
GROUPS = ("1.1 1.2 1.5", "1.3 1.6", "1.4", "2.1", "2.2", "2.3", "3",
          "4.1", "4.2", "4.3", "5.1", "5.2", "6.1", "6.2", "7", "8", "9")
INDEX = {sub: i for i, group in enumerate(GROUPS) for sub in group.split()}
TABLE = (
    "***4" "2244" "4444" "2424X",
    "**4" "2243" "3444" "2422X",
    "*2" "1122" "2222" "X422X",
    "X" "XX21" "2222" "X421X",
    "XX1X" "1XX1" "X21XX",
    "X2X" "2XX2" "X21XX",
    "XX" "2222" "X32XX",
    "X" "1X12" "X321X",
    "X122" "1321X",
    "X22" "X221X",
    "X2" "1312X",
    "X" "1322X",
    "X1XXX", "X33X", "X2X", "XX", "X",
)
RULES = {
    "1": "Away From（远离）",
    "2": "Separated From（隔离）",
    "3": "Separated By Complete Compartment（以完整舱室或货舱隔开）",
    "4": "Separated Longitudinally（纵向以完整舱室或货舱隔开）",
    "X": "查危险货物表具体隔离要求",
    "*": "查爆炸品配装组",
    "!": "Incompatible（清单指定不相容）",
}
LITHIUM = ("UN3480", "UN3481", "UN3090", "UN3091")
PG = ("I", "II", "III", "NA")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def choice(value, options, key):
    if not isinstance(value, str) or value not in options:
        raise ValueError(f"{key} 枚举无效")
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", value):
        raise ValueError("标识格式无效")
    return value


def number(value, key, allow_zero=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,9})?", value):
        raise ValueError(f"{key} 格式无效")
    n = D(value)
    if (not n.is_finite() or not 0 <= n < D("1000000000")
            or n.as_tuple().exponent < -9 or (not allow_zero and not n)):
        raise ValueError(f"{key} 数值越界")
    return n if n else D(0)


def fixed(n):
    return format(n.normalize(), "f")


def battery(item, result, alert):
    b = item["lithium"]
    un = item["un"]
    ion = un in ("UN3480", "UN3481")
    air = item["mode"] != "SEA"
    required = "unit count packing " + ("voltage_v capacity_ah" if ion else "lithium_g")
    if air:
        required += " profile" + (" soc_pct" if ion else "")
    fields(b, required)
    cell = choice(b["unit"], ("cell", "battery"), "unit") == "cell"
    packing = choice(b["packing"], ("alone", "with", "in"), "packing")
    standalone = packing == "alone"
    if standalone != (un in ("UN3480", "UN3090")) or item["class"] != "9" or item["pg"] != "NA":
        alert("LI_CONFLICT", "锂电池 UN 与包装方式、类别或包装等级冲突")
    count = b["count"]
    if type(count) is not int or not 1 <= count <= 1000000:
        raise ValueError("count 须为 1 至 1000000 的整数")
    if ion:
        amount = number(b["voltage_v"], "voltage_v") * number(b["capacity_ah"], "capacity_ah")
        cap, unit = D("20" if cell else "100"), "Wh"
    else:
        amount = number(b["lithium_g"], "lithium_g")
        cap, unit = D("1" if cell else "2"), "g"
        if amount * D(count) > D(result["net_kg"]) * D("1000"):
            raise ValueError("锂含量超过整件净重")
    result.update(unit=b["unit"], count=count, packing=packing, measure=unit,
                  per_unit=fixed(amount), package_total=fixed(amount * D(count)))
    if not air:
        return
    small = choice(b["profile"], ("small", "full"), "profile") == "small"
    result["profile"] = b["profile"]
    if small:
        result["unit_cap"] = fixed(cap)
        if amount > cap:
            alert("UNIT_LIMIT", f"小型路径单体 {fixed(amount)} {unit} 超过 {fixed(cap)} {unit}")
    if ion:
        soc = number(b["soc_pct"], "soc_pct", True)
        if soc > D("100"):
            raise ValueError("soc_pct 不得超过 100")
        result.update(soc_pct=fixed(soc), soc_cap_pct="30")
        if soc > D("30"):
            mandatory = standalone or (packing == "with" and (not small or amount > D("2.7")))
            alert("SOC", f"荷电状态 {fixed(soc)}% 超过 30% " + ("限值" if mandatory else "建议值"),
                  "CRITICAL" if mandatory else "WARN")
    passenger = item["mode"] == "PAX"
    if passenger and standalone:
        alert("CAO_ONLY", "独立锂电池禁止按客机路径交运")
        kg = D(0)
    elif small and standalone:
        kg = D("10" if ion else "2.5")
    else:
        kg = D("5" if passenger or small else "35")
    result["air_cap_kg"] = fixed(kg)
    if kg and D(result["net_kg"]) > kg:
        alert("AIR_MASS", f"电池包件净重超过 {fixed(kg)} kg")


def package(item, alerts):
    fields(item, "id mode un class pg net_kg",
           "container hold expected_pg quantity limit_kg lithium")
    key = identifier(item["id"])
    mode = choice(item["mode"], ("SEA", "PAX", "CAO"), "mode")
    un = item["un"]
    if not isinstance(un, str) or not re.fullmatch(r"UN[0-9]{4}", un) or un == "UN0000":
        raise ValueError("UN 编号无效")
    choice(item["class"], INDEX, "class")
    choice(item["pg"], PG, "pg")
    net = number(item["net_kg"], "net_kg")
    result = {k: item[k] for k in ("id", "mode", "un", "class", "pg")}
    result["net_kg"] = fixed(net)
    locations = item.keys() & {"container", "hold"}
    if bool(locations) != (mode == "SEA"):
        raise ValueError("仅海运须提供箱号或舱号")
    for name in ("container", "hold"):
        if name in item:
            result[name] = identifier(item[name])

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, ids=[key], message=message))

    if "expected_pg" in item:
        result["expected_pg"] = choice(item["expected_pg"], PG, "expected_pg")
        if item["expected_pg"] != item["pg"]:
            alert("PG_CONFLICT", "包装等级与提供的条目要求冲突")
    result["quantity"] = choice(item.get("quantity", "NORMAL"), ("NORMAL", "LQ", "EQ"), "quantity")
    if result["quantity"] != "NORMAL":
        cap = number(item.get("limit_kg"), "limit_kg", True)
        result["limit_kg"] = fixed(cap)
        if net > cap:
            alert("QUANTITY", f"{result['quantity']} 包件净重超过 {fixed(cap)} kg")
        if un in LITHIUM:
            alert("LI_QUANTITY", "锂电池不按通用 LQ/EQ 路径放行")
    elif "limit_kg" in item:
        raise ValueError("普通包件不接受 limit_kg")
    if ("lithium" in item) != (un in LITHIUM):
        raise ValueError("lithium 与 UN 编号不匹配")
    if un in LITHIUM:
        battery(item, result, alert)
    return result


def segregation(rows, conflicts, alerts):
    sea = {r["id"]: r for r in rows if r["mode"] == "SEA"}
    forbidden = set()
    if not isinstance(conflicts, list):
        raise ValueError("incompatible 须为数组")
    for pair in conflicts:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("不相容对格式错误")
        ids = frozenset(map(identifier, pair))
        if len(ids) != 2 or not ids <= sea.keys() or ids in forbidden:
            raise ValueError("不相容对重复、自配或引用非海运记录")
        forbidden.add(ids)
    holds = {}
    for row in sea.values():
        if "container" in row and "hold" in row:
            if holds.setdefault(row["container"], row["hold"]) != row["hold"]:
                raise ValueError("同一箱号对应多个舱号")
    for row in sea.values():
        if row.get("container") in holds:
            row["hold"] = holds[row["container"]]
    pairs = []
    for a, b in combinations(sea.values(), 2):
        scope = next((k for k in ("container", "hold") if k in a and a[k] == b.get(k)), None)
        if not scope:
            continue
        ids = [a["id"], b["id"]]
        i, j = sorted((INDEX[a["class"]], INDEX[b["class"]]))
        symbol = TABLE[i][j-i]
        rule = "!" if frozenset(ids) in forbidden else symbol
        critical = rule == "!" or (rule in "1234" and (scope == "container" or rule in "34"))
        pairs.append(dict(ids=ids, scope=scope, location=a[scope], symbol=symbol, rule=RULES[rule]))
        message = f"{scope} {a[scope]} · {RULES[rule]}"
        if a["quantity"] != "NORMAL" or b["quantity"] != "NORMAL":
            message += "。未应用 LQ/EQ 隔离豁免，须人工复核适用条件。"
        alerts.append(dict(level="CRITICAL" if critical else "WARN", code="SEGREGATION",
                           ids=ids, message=message))
    return pairs


def calculate(data):
    fields(data, "items", "incompatible")
    if not isinstance(data["items"], list) or not 1 <= len(data["items"]) <= 300:
        raise ValueError("items 须有 1 至 300 项")
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        alerts = []
        rows = [package(item, alerts) for item in data["items"]]
        if len({r["id"] for r in rows}) != len(rows):
            raise ValueError("包件 ID 重复")
        pairs = segregation(rows, data.get("incompatible", []), alerts)
        critical = any(a["level"] == "CRITICAL" for a in alerts)
        return dict(policy=POLICY, disclaimer=NOTICE, status="CRITICAL" if critical else
                    ("WARN" if alerts else "CLEAN"), packages=rows, pairs=pairs, alerts=alerts)


def demo():
    return {"items": [
        {"id": "A", "mode": "SEA", "container": "C", "un": "UN1203", "class": "3",
         "pg": "II", "net_kg": "1"},
        {"id": "B", "mode": "SEA", "container": "C", "un": "UN1490", "class": "5.1",
         "pg": "II", "net_kg": "2"},
        {"id": "D", "mode": "CAO", "un": "UN3480", "class": "9", "pg": "NA",
         "net_kg": "3", "lithium": {"unit": "battery", "count": 4, "packing": "alone",
         "profile": "small", "voltage_v": "12", "capacity_ah": "9", "soc_pct": "31"}},
        {"id": "E", "mode": "PAX", "un": "UN3481", "class": "9", "pg": "NA",
         "net_kg": "1", "lithium": {"unit": "cell", "count": 2, "packing": "in",
         "profile": "small", "voltage_v": "4", "capacity_ah": "5", "soc_pct": "40"}},
    ]}


def markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"全部规则及阈值均为{POLICY}。结果 **{report['status']}**",
             "", "## 包件核算", "", "|编号|运输|UN|类别|包装等级|净重 kg|数量路径|单体 / 整件|空运上限 kg|",
             "|---|---|---|---|---|---:|---|---|---:|"]
    for r in report["packages"]:
        amount = (f"{r['per_unit']} / {r['package_total']} {r['measure']}" if "measure" in r else "—")
        lines.append(f"|{r['id']}|{r['mode']}|{r['un']}|{r['class']}|{r['pg']}|{r['net_kg']}|"
                     f"{r['quantity']}|{amount}|{r.get('air_cap_kg', '—')}|")
    lines += ["", "## 隔离与风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} {' / '.join(a['ids'])} · {a['message']}")
    return "\n".join(lines if report["alerts"] else lines + ["未触发预设规则。"])


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def invalid_constant(_):
    raise ValueError("不允许非有限数")


def decimal_literal(token):
    if "e" in token or "E" in token:
        raise ValueError("不允许科学计数法")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_literal,
            parse_constant=invalid_constant, object_pairs_hook=unique)
        report = calculate(data)
    except (OSError, UnicodeError, DecimalException, RecursionError, json.JSONDecodeError):
        print("[ERROR] 无法读取有效 UTF-8 JSON", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
