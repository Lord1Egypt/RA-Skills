#!/usr/bin/env python3
"""脱敏 CCP 热处理记录、物料流与纠正措施复核。"""
import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "食品/制药 HACCP 关键控制点（CCP）热杀菌 F0 值/巴氏单位（PU）与批次追溯审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供 QA 辅助核验，不构成最终审计结论或监管批次放行签批。"
ZERO = D("0")
MODES = {"F0": (D("121.1"), D("10")), "PU": (D("60"), D("7"))}
STAGES = ("raw", "wip", "sku", "shipment")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"对象字段错误，必填 {required}，可选 {optional or '无'}")


def rows(value, key):
    if not isinstance(value, list):
        raise ValueError(f"{key} 必须是数组")
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", value):
        raise ValueError("标识符格式错误")
    return value


def number(value, key, low=ZERO, high=D("1e12"), positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, D, str)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError(f"{key} 数值格式错误")
    n = D(value)
    if (not n.is_finite() or not low <= n <= high or n.as_tuple().exponent < -12
            or (positive and not n)):
        raise ValueError(f"{key} 超出范围或精度")
    return n or ZERO


def fixed(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def thermal(batch, policy, alert):
    fields(batch, "id mode duration_min intervals", "deviation capa")
    key = identifier(batch["id"])
    mode = batch["mode"]
    if not isinstance(mode, str) or mode not in MODES:
        raise ValueError("mode 必须是 F0 或 PU")
    ref, z = MODES[mode]
    limit = policy["min_" + mode]
    duration = number(batch["duration_min"], "duration_min", positive=True)
    previous = total = ZERO
    gaps = []
    log_ten = D("10").ln()

    def gap(start, end, reason):
        gaps.append(dict(start_min=fixed(start), end_min=fixed(end), reason=reason))

    for row in rows(batch["intervals"], "intervals"):
        fields(row, "start_min end_min temp_c")
        start = number(row["start_min"], "start_min")
        end = number(row["end_min"], "end_min")
        temp = number(row["temp_c"], "temp_c", D("-273.15"), D("300"))
        if not previous <= start < end <= duration:
            raise ValueError("区间乱序、重叠、长度非正或超出批次")
        if start > previous:
            gap(previous, start, "MISSING")
        dt = end - start
        if dt > policy["max_interval_min"]:
            gap(start, end, "LONG")
        exponent = (temp - ref) / z
        # 整数幂直接移位，避免临界值受对数往返误差影响。
        factor = (D("10") ** exponent if exponent == exponent.to_integral_value()
                  else (exponent * log_ten).exp())
        total += dt * factor
        previous = end
    if previous < duration:
        gap(previous, duration, "MISSING")
    if gaps:
        alert(key, "MONITORING_GAP", "监测缺失或间隔超限，隔离复核")
    if total < limit:
        alert(key, "LOW_" + mode, f"{mode} 低于拟议下限，暂停放行并隔离")
    deviation = batch.get("deviation", False)
    if type(deviation) is not bool:
        raise ValueError("deviation 必须为布尔值")
    if deviation:
        alert(key, "DECLARED_DEVIATION", "已申报 CCP 偏差，暂停放行")
    capa = batch.get("capa", {})
    fields(capa, "", "disposition_ref quarantine_signoff_ref")
    for value in capa.values():
        identifier(value)
    complete = len(capa) == 2
    if (deviation or gaps or total < limit) and not complete:
        alert(key, "CAPA_MISSING", "缺少处置记录或隔离签批凭证")
    return dict(id=key, mode=mode, ref_c=fixed(ref), z_c=fixed(z), value=fixed(total),
                minimum=fixed(limit), gaps=gaps, capa=capa, deviation=deviation)


def trace(data, batches, tolerance, alert):
    nodes = {}
    for node in rows(data["lots"], "lots"):
        fields(node, "id stage kg", "scrap_kg customer")
        key = identifier(node["id"])
        stage = node["stage"]
        if key in nodes or stage not in STAGES:
            raise ValueError("批号重复或阶段错误")
        if stage == "shipment":
            fields(node, "id stage kg customer")
            identifier(node["customer"])
        elif "customer" in node:
            raise ValueError("仅出货记录可指定客户")
        kg = number(node["kg"], "kg", positive=True)
        scrap = number(node.get("scrap_kg", 0), "scrap_kg", high=kg)
        nodes[key] = (stage, kg, scrap, node.get("customer"))
    if set(batches) != {k for k, n in nodes.items() if n[0] == "wip"}:
        raise ValueError("每个在制批须唯一对应热处理记录")
    incoming = {k: {} for k in nodes}
    outgoing = {k: {} for k in nodes}
    for edge in rows(data["transfers"], "transfers"):
        fields(edge, "source target kg")
        a, b = identifier(edge["source"]), identifier(edge["target"])
        if a not in nodes or b not in nodes or b in outgoing[a]:
            raise ValueError("转移引用未知或重复")
        if STAGES.index(nodes[b][0]) != STAGES.index(nodes[a][0]) + 1:
            raise ValueError("转移必须指向下一阶段")
        outgoing[a][b] = incoming[b][a] = number(edge["kg"], "kg", positive=True)

    def endpoints(links, order):
        result = {}
        for stage in order:
            for key, node in nodes.items():
                if node[0] == stage:
                    result[key] = ({key} if stage == order[0] else
                                   {end for other in links[key] for end in result[other]})
        return result

    origins = endpoints(incoming, STAGES)
    destinations = endpoints(outgoing, STAGES[::-1])
    balances = []
    for key, (stage, kg, scrap, customer) in nodes.items():
        if not origins[key] or not destinations[key]:
            alert(key, "TRACE_GAP", "缺少完整原料至客户出货路径")
        received = sum(incoming[key].values(), ZERO) if stage != "raw" else kg
        sent = sum(outgoing[key].values(), ZERO) if stage != "shipment" else kg
        delta = sent + scrap - received
        allowed = kg * tolerance / D("100")
        # 同时核对台账，防止两侧相同的漏记互相抵消。
        worst = max(abs(delta), abs(received - kg), abs(sent + scrap - kg))
        if worst > allowed:
            alert(key, "MASS_CONFLICT", "收发、报废或台账质量差异超限")
        elif worst:
            alert(key, "MASS_WARNING", "存在容差内质量差异", "WARNING")
        balances.append(dict(id=key, stage=stage, customer=customer, kg=fixed(kg),
                             input_kg=fixed(received), output_kg=fixed(sent),
                             scrap_kg=fixed(scrap), delta_kg=fixed(delta),
                             allowed_kg=fixed(allowed), raw_ids=sorted(origins[key]),
                             shipment_ids=sorted(destinations[key])))
    return balances


def calculate(data):
    with localcontext(Context(prec=96, rounding=ROUND_HALF_UP)):
        fields(data, "policy batches lots transfers")
        params = data["policy"]
        fields(params, "min_F0 min_PU max_interval_min tolerance_pct")
        policy = {k: number(params[k], k, positive=True)
                  for k in ("min_F0", "min_PU", "max_interval_min")}
        tolerance = number(params["tolerance_pct"], "tolerance_pct", high=D("100"))
        if tolerance == D("100"):
            raise ValueError("容差必须小于 100%")
        policy["tolerance_pct"] = tolerance
        alerts = []

        def alert(key, code, message, level="CRITICAL"):
            alerts.append(dict(id=key, level=level, code=code, message=message))

        batches = {}
        for batch in rows(data["batches"], "batches"):
            result = thermal(batch, policy, alert)
            if result["id"] in batches:
                raise ValueError("热处理批号重复")
            batches[result["id"]] = result
        if not batches:
            raise ValueError("至少需要一个在制批")
        balances = trace(data, batches, tolerance, alert)
        return dict(policy_status=POLICY, disclaimer=NOTICE,
                    policy={k: fixed(v) for k, v in policy.items()},
                    batches=list(batches.values()), balances=balances, alerts=alerts)


def build_demo_data():
    return dict(
        policy=dict(min_F0=3, min_PU=5, max_interval_min=3, tolerance_pct="0.5"),
        batches=[
            dict(id="W1", mode="F0", duration_min=3,
                 intervals=[dict(start_min=0, end_min=3, temp_c="121.1")]),
            dict(id="W2", mode="PU", duration_min=5,
                 intervals=[dict(start_min=0, end_min=2, temp_c=60),
                            dict(start_min=3, end_min=5, temp_c=60)],
                 capa=dict(disposition_ref="D2"))],
        lots=[dict(id="R", stage="raw", kg=200),
              dict(id="W1", stage="wip", kg=100, scrap_kg=2),
              dict(id="W2", stage="wip", kg=100),
              dict(id="S1", stage="sku", kg=98),
              dict(id="S2", stage="sku", kg=100),
              dict(id="H1", stage="shipment", kg=98, customer="C1"),
              dict(id="H2", stage="shipment", kg=99, customer="C2")],
        transfers=[dict(source=a, target=b, kg=q) for a, b, q in
                   [("R", "W1", 100), ("R", "W2", 100), ("W1", "S1", 98),
                    ("W2", "S2", 100), ("S1", "H1", 98), ("S2", "H2", 99)]])


def render_markdown(report):
    p = report["policy"]
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"阈值均为{POLICY}。F0 下限 {p['min_F0']} 分钟，PU 下限 {p['min_PU']}，"
             f"最大间隔 {p['max_interval_min']} 分钟，质量容差 {p['tolerance_pct']}%。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['id']} {a['code']}　{a['message']}"
                 for a in report["alerts"])
    if not report["alerts"]:
        lines.append("未发现预警。")
    lines += ["", "## 热处理与纠正措施", "",
              "|批号|指标|参考温度/z（℃）|累计|下限|异常区间（分钟）|处置记录|隔离签批|",
              "|---|---|---|---:|---:|---|---|---|"]
    for b in report["batches"]:
        gaps = "、".join(f"{g['reason']} {g['start_min']}–{g['end_min']}" for g in b["gaps"])
        c = b["capa"]
        lines.append(f"|{b['id']}|{b['mode']}|{b['ref_c']}/{b['z_c']}|{b['value']}|"
                     f"{b['minimum']}|{gaps or '无'}|{c.get('disposition_ref', '—')}|"
                     f"{c.get('quarantine_signoff_ref', '—')}|")
    lines += ["", "## 双向追溯与质量平衡（kg）", "",
              "|批号|阶段|客户|台账|入|出|报废|净差|允许差|原料|出货|",
              "|---|---|---|---:|---:|---:|---:|---:|---:|---|---|"]
    for n in report["balances"]:
        cells = [n[k] or "—" for k in ("id", "stage", "customer", "kg", "input_kg",
                                       "output_kg", "scrap_kg", "delta_kg", "allowed_kg")]
        cells.extend("、".join(n[k]) or "—" for k in ("raw_ids", "shipment_ids"))
        lines.append("|" + "|".join(cells) + "|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=D, parse_int=D,
            object_pairs_hook=unique_object, parse_constant=D)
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
