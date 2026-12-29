#!/usr/bin/env python3
"""离线批次折纯、理论产量及溶剂平衡复核。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "化工批次收率与溶剂回收核算"
POLICY = "核算规则与阈值均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作事后核算辅助工具，须由专业人员复核，不构成最终审计结论。"
ZERO = D("0")
HUNDRED = D("100")
DEFAULTS = {"min_yield_pct": "90", "max_variance_pct": "2"}


def number(value, key="JSON", *, positive=False, percent=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    raw = str(value)
    if "e" in raw or "E" in raw or not re.fullmatch(
            r"-?[0-9]{1,18}(?:\.[0-9]{1,6})?", raw):
        raise ValueError(f"{key} 只允许普通十进制，整数最多18位，小数最多6位")
    n = D(raw)
    if n < ZERO or (positive and not n) or (percent and n > HUNDRED):
        raise ValueError(f"{key} 超出允许范围")
    return n or ZERO


def display(n):
    rounded = n.quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def fields(obj, required, optional=()):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional):
        raise ValueError(f"字段缺失或多余，必填项为 {required or '无'}")


def records(rows, key, schema, id_key):
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{key} 需要非空数组")
    seen = set()
    for row in rows:
        fields(row, schema)
        name = row[id_key]
        if not isinstance(name, str) or not re.fullmatch(
                r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", name):
            raise ValueError(f"{id_key} 标识无效")
        if name in seen:
            raise ValueError(f"{id_key} 重复")
        seen.add(name)
        yield row


def stoich_mass(row):
    return (number(row["coefficient"], "coefficient", positive=True)
            * number(row["kg_per_kmol"], "kg_per_kmol", positive=True))


def reconcile(batch, limits):
    product = batch["product"]
    fields(product, "coefficient kg_per_kmol accepted_kg")
    product_mass = stoich_mass(product)
    accepted = number(product["accepted_kg"], "accepted_kg")
    materials = []
    limiting = []
    total_mass = ZERO
    for item in records(batch["materials"], "materials",
                        "material_id issued_kg purity_pct coefficient kg_per_kmol",
                        "material_id"):
        issued = number(item["issued_kg"], "issued_kg", positive=True)
        purity = number(item["purity_pct"], "purity_pct", positive=True, percent=True)
        pure = issued * purity / HUNDRED
        mass = stoich_mass(item)
        total_mass += mass
        name = item["material_id"]
        materials.append(dict(material_id=name, pure_kg=display(pure)))
        # Compare reaction extents before division, retaining exact ties.
        if not limiting or pure * denominator < numerator * mass:
            numerator, denominator = pure, mass
            limiting = [name]
        elif pure * denominator == numerator * mass:
            limiting.append(name)

    if product_mass > total_mass:
        raise ValueError("目标产物计量质量超过全部反应物计量质量")
    output_num = numerator * product_mass
    actual_num = accepted * denominator

    solvent = batch["solvent"]
    fields(solvent, "issued_kg recovered_kg recorded_loss_kg")
    charged = number(solvent["issued_kg"], "issued_kg", positive=True)
    recovered = number(solvent["recovered_kg"], "recovered_kg")
    loss = number(solvent["recorded_loss_kg"], "recorded_loss_kg")
    variance = charged - recovered - loss
    alerts = []

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    if actual_num > output_num:
        alert("CRITICAL", "OVER_YIELD", "验收量超过理论产量")
    elif actual_num * HUNDRED < limits["min_yield_pct"] * output_num:
        alert("WARNING", "LOW_YIELD", "收率低于拟议下限")
    if variance < ZERO:
        alert("CRITICAL", "SOLVENT_CONFLICT", "回收与记录损耗之和超过领用量")
    elif variance * HUNDRED > charged * limits["max_variance_pct"]:
        alert("CRITICAL", "HIGH_VARIANCE", "未解释差额率超过拟议上限")

    return dict(batch_id=batch["batch_id"], materials=materials, limiting_ids=limiting,
                theoretical_kg=display(output_num / denominator), accepted_kg=display(accepted),
                yield_pct=display(actual_num * HUNDRED / output_num),
                solvent=dict(issued_kg=display(charged), recovered_kg=display(recovered),
                             recorded_loss_kg=display(loss), variance_kg=display(variance),
                             recovery_pct=display(recovered * HUNDRED / charged),
                             variance_pct=display(variance * HUNDRED / charged)),
                alerts=alerts)


def calculate(data):
    # At most 24 significant digits per input. Allow for products of five
    # factors, midpoint separation in division and six final decimal places.
    with localcontext(Context(prec=200, rounding=ROUND_HALF_UP)):
        fields(data, "batches", ("thresholds",))
        config = data.get("thresholds", {})
        fields(config, "", DEFAULTS)
        limits = {k: number(config.get(k, v), k, percent=True) for k, v in DEFAULTS.items()}
        batches = [reconcile(row, limits) for row in records(
            data["batches"], "batches", "batch_id materials product solvent", "batch_id")]
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    thresholds={k: display(v) for k, v in limits.items()}, batches=batches)


def build_demo_data():
    def sample(name, accepted, recovered):
        return dict(batch_id=name, materials=[
            dict(material_id="甲", issued_kg=125, purity_pct=80, coefficient=2, kg_per_kmol=50),
            dict(material_id="乙", issued_kg=55, purity_pct=100, coefficient=1, kg_per_kmol=50)],
            product=dict(coefficient=1, kg_per_kmol=150, accepted_kg=accepted),
            solvent=dict(issued_kg=200, recovered_kg=recovered, recorded_loss_kg=10))

    return dict(batches=[sample("A", 144, 190), sample("B", 120, 188), sample("C", 153, 180)])


def render_markdown(report):
    # Validated IDs cannot contain backticks. Keep underscores literal in GFM.
    def identifier(name):
        return f"`{name}`"

    t = report["thresholds"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"{POLICY}。收率下限 {t['min_yield_pct']}%，"
             f"未解释差额率上限 {t['max_variance_pct']}%。按未舍入值判定。"]
    for b in report["batches"]:
        s = b["solvent"]
        lines.extend(["", f"## 批次 {identifier(b['batch_id'])}", "", "|组分|折纯量 (kg)|",
                      "|---|---:|"])
        lines.extend(f"|{identifier(m['material_id'])}|{m['pure_kg']}|" for m in b["materials"])
        limiting = "、".join(map(identifier, b["limiting_ids"]))
        lines.extend(["", f"限量组分 {limiting}。理论产量 {b['theoretical_kg']} kg，"
                      f"验收 {b['accepted_kg']} kg，收率 {b['yield_pct']}%。", "",
                      f"溶剂领用 {s['issued_kg']} kg，回收 {s['recovered_kg']} kg，"
                      f"回收率 {s['recovery_pct']}%，记录损耗 {s['recorded_loss_kg']} kg，"
                      f"未解释差额 {s['variance_kg']} kg（{s['variance_pct']}%）。", ""])
        if not b["alerts"]:
            lines.append("无预警。")
        for a in b["alerts"]:
            lines.append(f"- **{a['level']}** {a['code']}　{a['message']}")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=number,
                      parse_float=number, parse_constant=number, object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, action="append", help="离线 UTF-8 JSON 文件，仅可指定一次")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突时返回 2")
    args = parser.parse_args(argv)
    if args.input and len(args.input) > 1:
        parser.error("--input 仅可指定一次")
    try:
        report = calculate(build_demo_data() if args.demo else load_input(args.input[0]))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for b in report["batches"] for a in b["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
