#!/usr/bin/env python3
"""工程与研发项目挣值管理审计器。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "工程与研发项目挣值管理（EVM: CPI/SPI/EAC/TCPI）成本进度偏差与完工预测审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本辅助工具仅供复核，不构成最终审计结论。"
WARN = D("0.90")
LOW = D("0.80")
HIGH = D("1.15")
ZERO = D("0")
TOTALS = ("bac", "pv", "ev", "ac")
WBS_ID = re.compile(r"[A-Za-z0-9_-]{1,48}")
METHODS = {"typical": "延续 CPI", "atypical": "按预算完成余项",
           "composite": "CPI 与 SPI 联合", "bottom_up": "自下而上"}
RULES = (f"CPI 或 SPI < {WARN} 为 WARN，CPI < {LOW} 或 TCPI > {HIGH} 为 CRITICAL。"
         "成本红线提示原范围和预算下难以恢复，需复核范围或预算。")


def fields(obj, *keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("对象字段应为 " + ", ".join(keys))


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -10 <= value.as_tuple().exponent <= 20:
            raise ValueError(f"{key} 数值无效")
        raw = format(value, "f")
    else:
        raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,20}(?:\.[0-9]{1,10})?", raw):
        raise ValueError(f"{key} 十进制格式或长度错误")
    n = D(raw)
    places = 10 if key == "ev" else 6 if key == "complete_pct" else 2
    if n.as_tuple().exponent < -places or (n < ZERO and key != "ac"):
        raise ValueError(f"{key} 精度或符号错误")
    if key == "bac" and not n:
        raise ValueError("bac 必须为正")
    return n or ZERO


def fixed(n, unit=None):
    if n is None:
        return None
    if unit:
        n = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    result = format(n or ZERO, "f")
    return result.rstrip("0").rstrip(".") if "." in result else result


def ratio(a, b):
    return fixed(a / b, "0.000001") if b else None


def metrics(values):
    pv, ev, ac = (values[k] for k in ("pv", "ev", "ac"))
    result = {key: fixed(n) for key, n in values.items()}
    result.update(cv=fixed(ev - ac), sv=fixed(ev - pv),
                  cpi=ratio(ev, ac), spi=ratio(ev, pv))
    return result


def forecast(t, etc, alert):
    bac, pv, ev, ac = (t[k] for k in TOTALS)
    work, budget = bac - ev, bac - ac
    # 直接使用原始金额交叉相乘，避免已显示指数的舍入影响判定。
    if ac and ev < LOW * ac:
        alert("CRITICAL", "CPI_LOW", "成本效率低于严重阈值")
    elif ac and ev < WARN * ac:
        alert("WARN", "CPI_WARN", "成本效率偏低")
    if pv and ev < WARN * pv:
        alert("WARN", "SPI_WARN", "进度落后")
    if budget <= ZERO and work:
        alert("CRITICAL", "NO_BUDGET", "尚有未完工作，剩余预算已耗尽")
    elif budget > ZERO and work > HIGH * budget:
        alert("CRITICAL", "TCPI_HIGH", "剩余工作所需成本效率过高")

    estimates = {
        "typical": bac * ac / ev if ac and ev else None,
        "atypical": ac + work,
        "composite": ac + work * ac * pv / (ev * ev) if ac and pv and ev else None,
        "bottom_up": ac + etc,
    }
    forecasts = {}
    for key, eac in estimates.items():
        vac = bac - eac if eac is not None else None
        forecasts[key] = dict(eac=fixed(eac, "0.01"), vac=fixed(vac, "0.01"))
    return dict(**metrics(t), etc=fixed(etc), tcpi=ratio(work, budget) if budget > ZERO else None,
                forecasts=forecasts)


def calculate(data):
    with localcontext() as ctx:
        # 最多 10000 项、单项 20 位整数，保留复合预测所需的乘积及除法保护位。
        ctx.prec = 180
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "totals", "wbs", "etc")
    fields(data["totals"], *TOTALS)
    declared = {k: number(data["totals"][k], k) for k in TOTALS}
    etc = number(data["etc"], "etc")
    rows = data["wbs"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError("wbs 应含 1 至 10000 个叶节点")
    alerts, leaves = [], []
    seen = set()
    totals = dict.fromkeys(TOTALS, ZERO)

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    if declared["ac"] < ZERO:
        alert("CRITICAL", "NEGATIVE_AC", "申报 AC 为负")
    for row in rows:
        fields(row, "id", "bac", "pv", "complete_pct", "ac")
        key = row["id"]
        if not isinstance(key, str) or not WBS_ID.fullmatch(key) or key in seen:
            raise ValueError("WBS 编号无效或重复")
        seen.add(key)
        bac, pv, pct, ac = (number(row[k], k) for k in ("bac", "pv", "complete_pct", "ac"))
        if pv > bac:
            raise ValueError("叶节点 pv 超过 bac")
        if pct > D("100"):
            alert("CRITICAL", "OVER_COMPLETE", f"{key} 完成率超过 100%")
        if ac < ZERO:
            alert("CRITICAL", "NEGATIVE_AC", f"{key} 实际成本为负")
        values = dict(bac=bac, pv=pv, ev=bac * pct / D("100"), ac=ac)
        for k in TOTALS:
            totals[k] += values[k]
        leaves.append(dict(id=key, complete_pct=fixed(pct), **metrics(values)))
    invalid = bool(alerts)
    for k in TOTALS:
        if declared[k] != totals[k]:
            alert("CRITICAL", "MISMATCH_" + k.upper(), f"{k.upper()} 申报与汇总不符")
    project = None if invalid else forecast(totals, etc, alert)
    return dict(policy=POLICY, rules=RULES, disclaimer=NOTICE,
                declared={k: fixed(v) for k, v in declared.items()},
                rollup={k: fixed(v) for k, v in totals.items()},
                wbs=leaves, project=project, alerts=alerts)


def build_demo_data():
    return dict(totals=dict(bac=1000000, pv=600000, ev=450000, ac=600000), etc=620000,
                wbs=[dict(id="Design", bac=300000, pv=300000, complete_pct=100, ac=300000),
                     dict(id="Build", bac=500000, pv=300000, complete_pct=30, ac=300000),
                     dict(id="Test", bac=200000, pv=0, complete_pct=0, ac=0)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f'{r["policy"]}。{r["rules"]}',
             "", "金额单位为元，— 表示不适用或无法计算。", "", "## 风险提示", ""]
    for a in r["alerts"]:
        message = a["message"]
        if a["code"] in ("OVER_COMPLETE", "NEGATIVE_AC"):
            # 叶节点告警以编号开头，申报 AC 告警没有编号。仅在 Markdown 中加行内代码。
            key, _, detail = message.partition(" ")
            if WBS_ID.fullmatch(key):
                message = f"`{key}` {detail}"
        lines.append(f'- **{a["level"]}** {a["code"]}　{message}')
    if not r["alerts"]:
        lines.append("无预警。")

    def cells(row, keys):
        return "|".join(row[k] or "—" for k in keys)

    lines += ["", "## 申报与汇总", "", "|来源|BAC|PV|EV|AC|", "|---|---:|---:|---:|---:|",
              f'|申报|{cells(r["declared"], TOTALS)}|', f'|汇总|{cells(r["rollup"], TOTALS)}|',
              "", "## 挣值明细", "", "|WBS|完成率 %|BAC|PV|EV|AC|CV|SV|CPI|SPI|",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    keys = TOTALS + ("cv", "sv", "cpi", "spi")
    for row in r["wbs"]:
        lines.append(f'|`{row["id"]}`|{row["complete_pct"]}|{cells(row, keys)}|')
    p = r["project"]
    if p is None:
        return "\n".join(lines + ["", "原始数据异常，明细仅供核对，暂停项目预测。"])
    lines += [f"|汇总|—|{cells(p, keys)}|", "", "## 完工预测（按叶节点汇总）", "",
              f'剩余估算 ETC 为 {p["etc"]}，TCPI 为 {p["tcpi"] or "—"}。', "",
              "|方法|EAC|VAC|", "|---|---:|---:|"]
    for key, label in METHODS.items():
        lines.append(f'|{label}|{cells(p["forecasts"][key], ("eac", "vac"))}|')
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(token):
    raise ValueError("JSON 数值必须有限")


def parse_decimal(token):
    if "e" in token.lower() or len(token) > 32:
        raise ValueError("请使用限定长度的普通十进制记法")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_float=parse_decimal, parse_int=parse_decimal,
                              parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
