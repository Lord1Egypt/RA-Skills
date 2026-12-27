#!/usr/bin/env python3
"""信创多芯部署栈 BOM 核验。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "信创一云多芯（鲲鹏/飞腾/海光/兆芯/龙芯）CPU-OS-数据库-中间件全栈兼容矩阵核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅依申报信息辅助核验，不构成最终审计结论或认证证明。"
CPU = {"鲲鹏": "ARM64", "飞腾": "ARM64", "海光": "x86_64", "兆芯": "x86_64", "龙芯": "LoongArch"}
PRODUCTS = {"cpu": CPU, "os": ("Kylin", "UOS", "openEuler"),
            "db": ("DM8", "KingbaseES", "OceanBase", "openGauss"),
            "middleware": ("TongWeb", "BES")}
PEERS = {"cpu": (), "os": ("cpu",), "db": ("os",), "middleware": ("os", "db"),
         "jdk": ("os", "middleware"), "browser": ("os",)}
ZERO = D("0")
HUNDRED = D("100")
CENT = D("0.01")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def token(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_.-]{0,63}", value):
        raise ValueError("标识或产品代号格式错误")
    if value.lower() in ("nan", "inf", "infinity", "none", "null", "unknown"):
        raise ValueError("不可用占位标识")
    return value


def number(value, key, limit, places=2):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    raw = str(value)
    if len(raw) > 32 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw):
        raise ValueError(f"{key} 数字格式无效")
    n = D(raw)
    if not ZERO <= n <= limit or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 超出范围或精度限制")
    return n.copy_abs()


def fixed(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def rows(value, low, high):
    if not isinstance(value, list) or not low <= len(value) <= high:
        raise ValueError(f"需要 {low} 至 {high} 条记录")
    return value


def register(value, seen):
    key = token(value)
    if key in seen:
        raise ValueError(f"重复 ID {key}")
    seen.add(key)
    return key


def validate_stack(stack, seen):
    fields(stack, "id components")
    items = rows(stack["components"], 6, 1000)
    core = {}
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("role"), str):
            raise ValueError("缺少组件角色")
        role = item["role"]
        extra = {"cpu": "", "dependency": " native parent"}.get(role, " native")
        fields(item, "id role product domestic qty unit_cost" + extra, "proofs")
        cid = register(item["id"], seen)
        if role != "dependency":
            if role not in PEERS or role in core:
                raise ValueError("核心角色无效或重复")
            core[role] = cid
        product = item["product"]
        if role in PRODUCTS:
            if not isinstance(product, str) or product not in PRODUCTS[role]:
                raise ValueError(f"{cid} 产品与角色不符")
        else:
            token(product)
        if type(item["domestic"]) is not bool:
            raise ValueError(f"{cid} domestic 需要布尔值")
        if role != "cpu":
            native = rows(item["native"], 0, 3)
            if any(isa not in CPU.values() for isa in native) or len(set(native)) != len(native):
                raise ValueError(f"{cid} 原生架构无效或重复")
    if core.keys() != PEERS.keys():
        raise ValueError("缺少核心角色")
    return core, items


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "stacks", "min_pct")
    minimum = number(data.get("min_pct", "80"), "min_pct", HUNDRED)
    alerts, matrix = [], []
    seen_stacks, seen_items = set(), set()
    total_qty = domestic_qty = total_cost = domestic_cost = ZERO

    def alert(level, code, message, stack_id=None, component_id=None):
        alerts.append(dict(level=level, code=code, message=message,
                           stack_id=stack_id, component_id=component_id))

    for stack in rows(data["stacks"], 1, 100):
        fields(stack, "id components")
        sid = register(stack["id"], seen_stacks)
        core, items = validate_stack(stack, seen_items)
        cpu = next(i["product"] for i in items if i["role"] == "cpu")
        target = CPU[cpu]
        for item in items:
            cid, role = item["id"], item["role"]
            qty = number(item["qty"], "qty", D("1000000000"), 0)
            if not qty:
                raise ValueError(f"{cid} 数量必须为正整数")
            cost = qty * number(item["unit_cost"], "unit_cost", D("1000000000000"))
            total_qty += qty
            total_cost += cost
            if item["domestic"]:
                domestic_qty += qty
                domestic_cost += cost

            if role == "dependency":
                parent = token(item["parent"])
                if parent not in core.values() or parent == core["cpu"]:
                    raise ValueError(f"{cid} 须关联本栈核心软件")
                peers = [parent]
            else:
                peers = [core[p] for p in PEERS[role]]
            proofs = item.get("proofs", {})
            if not isinstance(proofs, dict) or not proofs.keys() <= set(peers):
                raise ValueError(f"{cid} 互认证明对象无效")
            for ref in proofs.values():
                token(ref)
            missing = [p for p in peers if p not in proofs]
            native = item.get("native", [target])
            risk = "PASS"
            if missing:
                risk = "WARNING"
                alert(risk, "MISSING_PROOF", "缺少互认证书索引，关联 " + "、".join(missing), sid, cid)
            if target not in native:
                risk = "CRITICAL"
                alert(risk, "ISA_MISMATCH", f"未申报 {target} 原生构建", sid, cid)
            if role == "dependency" and not item["domestic"]:
                risk = "CRITICAL"
                alert(risk, "FOREIGN_DEPENDENCY", f"{parent} 引入非国产依赖", sid, cid)
            matrix.append(dict(stack_id=sid, component_id=cid, role=role, product=item["product"],
                               target=target, native=native, domestic=item["domestic"],
                               qty=str(qty), cost=fixed(cost), proofs=proofs,
                               missing_peers=missing, risk=risk))

    def ratio(part, total, code, label):
        if not total:
            alert("WARNING", "ZERO_COST", "总成本为零，成本占比无法核验")
            return None
        if part * HUNDRED < total * minimum:
            alert("CRITICAL", code, f"{label}国产化率低于拟议下限 {fixed(minimum)}%")
        return fixed(part * HUNDRED / total)

    summary = dict(total_qty=str(total_qty), domestic_qty=str(domestic_qty),
                   total_cost=fixed(total_cost), domestic_cost=fixed(domestic_cost),
                   qty_pct=ratio(domestic_qty, total_qty, "LOW_QTY", "数量"),
                   cost_pct=ratio(domestic_cost, total_cost, "LOW_COST", "成本"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, min_pct=fixed(minimum),
                summary=summary, matrix=matrix, alerts=alerts)


def build_demo_data():
    stacks = []
    for prefix, cpu in (("A", "鲲鹏"), ("B", "海光")):
        items = []
        for role, product, price in zip(PEERS, (cpu, "Kylin", "DM8", "TongWeb", "JDK-A", "Browser-A"),
                                        (8000, 600, 3000, 1200, 0, 0)):
            item = dict(id=prefix + role, role=role, product=product, domestic=True,
                        qty=2, unit_cost=price, proofs={prefix + p: "Demo-" + role + "-" + p
                                                       for p in PEERS[role]})
            if role != "cpu":
                item["native"] = [CPU[cpu]]
            items.append(item)
        if prefix == "A":
            items.append(dict(id="Adriver", role="dependency", parent="Adb", product="Driver-A",
                              domestic=False, native=["x86_64"], qty=2, unit_cost="29.95"))
        stacks.append(dict(id=prefix, components=items))
    return dict(stacks=stacks)


def render_markdown(r):
    s = r["summary"]
    cost_pct = "无法计算" if s["cost_pct"] is None else s["cost_pct"] + "%"
    lines = [f"# {TITLE}", "", NOTICE, "", f"核验规则及双项下限 {r['min_pct']}%（{POLICY}）",
             "", "## 国产替代率", "",
             f"- 数量 {s['domestic_qty']} / {s['total_qty']}，占比 {s['qty_pct']}%",
             f"- 成本 {s['domestic_cost']} / {s['total_cost']} 元，占比 {cost_pct}",
             "", "## 风险提示", ""]
    for a in r["alerts"]:
        location = f"{a['stack_id']} / {a['component_id']}" if a["stack_id"] else "整体"
        lines.append(f"- **{a['level']}** {location} {a['code']}　{a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 迁移风险矩阵", "", "|栈|组件|角色|产品|目标|原生|国产|数量|成本（元）|互认索引|缺证对象|风险|",
              "|" + "---|" * 12]
    for m in r["matrix"]:
        proof = "、".join(f"{p}={ref}" for p, ref in m["proofs"].items())
        cells = [m["stack_id"], m["component_id"], m["role"], m["product"], m["target"],
                 "、".join(m["native"]), "是" if m["domestic"] else "否", m["qty"], m["cost"],
                 proof, "、".join(m["missing_peers"]), m["risk"]]
        lines.append("|" + "|".join(c or "—" for c in cells) + "|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(raw):
    if "e" in raw.lower() or len(raw) > 32 or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("不接受指数、非有限或超长数值")
    return D(raw)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏模拟数据")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="发生严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_int=parse_number, parse_float=parse_number, parse_constant=parse_number)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
