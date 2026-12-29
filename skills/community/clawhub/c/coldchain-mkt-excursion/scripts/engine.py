#!/usr/bin/env python3
"""单条冷链记录序列的偏移、MKT 与稳定性预算审计。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "医药/食品冷链温湿度超温偏移、平均动力学温度（MKT）与剩余货架期安全审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供 QA 辅助复核，不构成 GMP/GSP 正式放行、最终审计或有效期认定。缺测段未计入驻留和热龄。"
ZERO = D("0")
K = D("273.15")
R = D("8.314462618")
TEN = D("10")
WORK_PREC = 60
LABELS = {"hot": "超温", "cold": "低温", "freeze": "低于冻结线",
          "dry": "湿度偏低", "wet": "湿度偏高"}
LIMITS = {
    "min_c": ("-200", "150"), "max_c": ("-200", "150"),
    "freeze_c": ("-200", "150"), "mkt_limit_c": ("-200", "150"),
    "reference_c": ("-200", "150"),
    "min_rh": ("0", "100"), "max_rh": ("0", "100"),
    "activation_j_mol": ("1", "500000"), "q10": ("1", "10"),
    "gap_limit_s": ("1", "86400"), "total_cap_s": ("0", "1000000000000"),
    "run_cap_s": ("0", "1000000000000"), "budget_s": ("0", "1000000000000"),
}


def fixed(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys):
        raise ValueError("字段必须恰为 " + ", ".join(sorted(keys)))


def number(value, key, low, high):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为数值")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError(f"{key} 格式错误")
    n = D(value)
    if not n.is_finite() or not D(low) <= n <= D(high) or n.as_tuple().exponent < -6:
        raise ValueError(f"{key} 应为 {low} 至 {high}，最多六位小数")
    return n or ZERO


class PolicyConflict(ValueError):
    """各字段单独有效，但策略参数之间存在冲突。"""


def validate(data):
    fields(data, ["policy", "readings"])
    raw = data["policy"]
    fields(raw, [*LIMITS, "freeze_sensitive", "model"])
    p = {key: number(raw[key], key, *bounds) for key, bounds in LIMITS.items()}
    if type(raw["freeze_sensitive"]) is not bool or raw["model"] not in ("Q10", "Arrhenius"):
        raise ValueError("冻结敏感标志或热龄模型无效")
    p.update(freeze_sensitive=raw["freeze_sensitive"], model=raw["model"])
    rows = data["readings"]
    if not isinstance(rows, list) or len(rows) < 2:
        raise ValueError("至少需要两条读数")
    seen = set()
    samples = []
    for row in rows:
        fields(row, ["id", "at", "temp_c", "rh"])
        key, at = row["id"], row["at"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", key) or key in seen:
            raise ValueError("读数 ID 无效或重复")
        seen.add(key)
        if not isinstance(at, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", at):
            raise ValueError("时间须为 UTC 整秒")
        stamp = datetime.fromisoformat(at[:-1])
        if samples and stamp <= samples[-1][1]:
            raise ValueError("时间必须严格递增")
        samples.append((key, stamp, number(row["temp_c"], "temp_c", "-200", "150"),
                        number(row["rh"], "rh", "0", "100")))
    if not p["min_c"] <= p["reference_c"] <= p["max_c"] or p["min_rh"] > p["max_rh"]:
        raise PolicyConflict("储存范围或参考温度冲突")
    if p["run_cap_s"] > p["total_cap_s"]:
        raise PolicyConflict("连续上限超过累计上限")
    return p, samples


def thermal_age(seconds, temp, p, a):
    ref = p["reference_c"]
    if p["model"] == "Q10":
        power = (temp - ref) / TEN
        # 负指数直接用秒数除以正幂，避免先把 1/3 等倒数舍入。
        if power < ZERO:
            return seconds / (p["q10"] ** -power)
        return seconds * p["q10"] ** power
    return seconds * (a * (temp - ref) / ((ref + K) * (temp + K))).exp()


def calculate(data):
    with localcontext(Context(prec=WORK_PREC, rounding=ROUND_HALF_UP)):
        p, samples = validate(data)
        return audit(p, samples)


def audit(p, samples):
    a = p["activation_j_mol"] / R
    alerts, gaps = [], []
    total, run, peak = ({k: ZERO for k in LABELS} for _ in range(3))
    age = unknown = observed = weights = ZERO
    # 给多段循环小数的累加保留保护位，汇总后再回到工作精度。
    age_precision = WORK_PREC + 20 if p["model"] == "Q10" else WORK_PREC

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    for i, (key, stamp, temp, rh) in enumerate(samples):
        weights += (-a / (temp + K)).exp()
        seconds = ZERO
        if i + 1 < len(samples):
            next_id, end = samples[i + 1][:2]
            delta = end - stamp
            seconds = D(delta.days) * D("86400") + D(delta.seconds)
            if seconds > p["gap_limit_s"]:
                gaps.append(dict(start_id=key, end_id=next_id, seconds=seconds))
                alert("WARNING", "GAP", f"{key} 至 {next_id} 缺测段 {fixed(seconds)} 秒")
                unknown += seconds
                seconds = ZERO
            observed += seconds
        active = dict(hot=temp > p["max_c"], cold=temp < p["min_c"],
                      freeze=temp < p["freeze_c"], dry=rh < p["min_rh"], wet=rh > p["max_rh"])
        for kind, breach in active.items():
            if not breach or not seconds:
                run[kind] = ZERO
            if breach:
                critical = kind == "freeze" and p["freeze_sensitive"]
                alert("CRITICAL" if critical else "WARNING", kind.upper(), f"{key} {LABELS[kind]}")
                total[kind] += seconds
                run[kind] += seconds
                peak[kind] = max(peak[kind], run[kind])
        if seconds and (active["hot"] or active["cold"]):
            with localcontext() as ctx:
                ctx.prec = age_precision
                age += thermal_age(seconds, temp, p, a)

    for kind in ("hot", "cold"):
        if total[kind] > p["total_cap_s"]:
            alert("CRITICAL", kind.upper() + "_TOTAL", LABELS[kind] + "累计时间超过上限")
        if peak[kind] > p["run_cap_s"]:
            alert("CRITICAL", kind.upper() + "_RUN", LABELS[kind] + "连续时间超过上限")

    temps = [sample[2] for sample in samples]
    # 恒温时直接取原值，避免 exp/ln 往返误差改变临界判定。
    mkt = temps[0] if min(temps) == max(temps) else -a / (weights / D(len(samples))).ln() - K
    if mkt > p["mkt_limit_c"]:
        alert("CRITICAL", "MKT", "MKT 超过稳定性上限")
    age = +age  # 仅在累计完成后将热龄舍入到工作精度。
    balance = p["budget_s"] - age
    if balance <= ZERO:
        alert("CRITICAL", "BUDGET", "稳定性预算已耗尽")
    status = "CRITICAL" if any(x["level"] == "CRITICAL" for x in alerts) else (
        "WARNING" if alerts else "OK")
    return dict(title=TITLE, policy_status=POLICY, disclaimer=NOTICE, policy=p, status=status,
                sample_count=len(samples), observed_s=observed, unknown_s=unknown, gaps=gaps,
                dwell={k: dict(total_s=total[k], longest_s=peak[k]) for k in LABELS},
                mkt_c=mkt, consumed_s=age, balance_s=balance, alerts=alerts)


def render_markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"**{r['status']}** · 所有策略参数均为{POLICY}",
             "", "## 策略与记录覆盖", "",
             f"储温 {fixed(p['min_c'])} 至 {fixed(p['max_c'])} °C，湿度 {fixed(p['min_rh'])} 至 "
             f"{fixed(p['max_rh'])} %RH，冻结线 {fixed(p['freeze_c'])} °C，"
             f"冻结敏感{'是' if p['freeze_sensitive'] else '否'}。",
             f"累计及连续上限分别为 {fixed(p['total_cap_s'])}、{fixed(p['run_cap_s'])} 秒，"
             f"记录间隔上限 {fixed(p['gap_limit_s'])} 秒。",
             f"共 {r['sample_count']} 点，有效 {fixed(r['observed_s'])} 秒，未知 {fixed(r['unknown_s'])} 秒。",
             "", "|偏移|累计秒|最长连续秒|", "|---|---:|---:|"]
    for k, label in LABELS.items():
        d = r["dwell"][k]
        lines.append(f"|{label}|{fixed(d['total_s'])}|{fixed(d['longest_s'])}|")

    def display(n):
        # 整数位、六位小数和舍入可能产生的一位进位。
        with localcontext(Context(prec=max(1, n.adjusted() + 1) + 7, rounding=ROUND_HALF_UP)):
            return fixed(n.quantize(D("0.000001")))

    lines += ["", "## MKT 与等效热龄", "",
              f"MKT {display(r['mkt_c'])} °C，上限 {fixed(p['mkt_limit_c'])} °C，"
              f"活化能 {fixed(p['activation_j_mol'])} J/mol。",
              f"{p['model']} 模型，Q10 参数 {fixed(p['q10'])}，参考温度 {fixed(p['reference_c'])} °C。",
              f"预算 {fixed(p['budget_s'])} 秒，消耗 {display(r['consumed_s'])} 秒，"
              f"余额 {display(r['balance_s'])} 秒。显示至六位小数，按舍入前数值判定。",
              "", "## 风险提示", ""]
    lines.extend(f"- **{x['level']}** {x['code']} {x['message']}" for x in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def build_demo_data():
    return dict(policy=dict(min_c=2, max_c=8, freeze_c=0, freeze_sensitive=True,
                            min_rh=35, max_rh=75, mkt_limit_c=8, activation_j_mol=83144,
                            reference_c=5, model="Q10", q10=2, gap_limit_s=600,
                            total_cap_s=900, run_cap_s=600, budget_s=3600),
                readings=[dict(id=key, at=f"2026-01-01T00:{minute}:00Z", temp_c=t, rh=h)
                          for key, minute, t, h in [("A", "00", 5, 50), ("B", "05", 15, 80),
                                                   ("C", "15", -1, 55), ("D", "20", 5, 50),
                                                   ("E", "40", 5, 50)]])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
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
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=D, parse_int=D,
            parse_constant=D, object_pairs_hook=unique_object)
        report = calculate(data)
        output = (json.dumps(report, default=fixed, ensure_ascii=False, indent=2, allow_nan=False)
                  if args.format == "json" else render_markdown(report))
    except PolicyConflict as exc:
        print(f"[ERROR] 策略冲突，{exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(output)
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
