#!/usr/bin/env python3
"""时间序列预测精度基准评测器。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "时间序列预测精度基准评测器（MAPE / sMAPE / WAPE / MASE / RMSE / Bias 与朴素基线对比）"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供预测复核的辅助工具，不构成最终审计结论。"
ZERO, ONE, HUNDRED = D("0"), D("1"), D("100")
QUANTILES = {"p10": D("0.1"), "p50": D("0.5"), "p90": D("0.9")}
LABELS = {
    "mae": "MAE / MAD", "rmse": "RMSE", "mape_pct": "MAPE (%)",
    "smape_pct": "sMAPE (%)", "wape_pct": "WAPE (%)", "mpe_pct": "MPE (%)",
    "bias": "Bias 平均误差", "cumulative_error": "累计误差",
    "tracking_signal": "跟踪信号 TS", "scale_mae": "训练期季节朴素 MAE",
    "mase": "MASE", "naive_mae": "评测期滚动朴素 MAE",
    "fva": "FVA 绝对改善", "fva_pct": "FVA (%)",
    "pinball_p10": "P10 分位损失", "pinball_p50": "P50 分位损失",
    "pinball_p90": "P90 分位损失",
}


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值类型错误")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,8})?", value):
        raise ValueError("须填写普通十进制数")
    n = D(value)
    if not n.is_finite() or not ZERO <= n <= D("1E15") or n.as_tuple().exponent < -8:
        raise ValueError("数值须在 0 到 10^15 之间，最多八位小数")
    return n or ZERO


def fixed(n):
    if n is None:
        return None
    # Retain enough significant digits to distinguish near-threshold ratios.
    return format(n.normalize(), "f") if n else "0"


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("字段缺失或多余，应包含 " + ", ".join(sorted(required)))


def validate(data):
    fields(data, {"season", "history", "rows"}, {"ts_limit"})
    history, rows, m = data["history"], data["rows"], data["season"]
    for group in (history, rows):
        if not isinstance(group, list) or not 1 <= len(group) <= 100000:
            raise ValueError("history 和 rows 各须有 1 至 100000 条记录")
    if type(m) is not int or not 1 <= m < len(history):
        raise ValueError("season 须为正整数且小于训练期长度")
    limit = number(data.get("ts_limit", 4))
    if not limit:
        raise ValueError("ts_limit 须为正")
    actuals, forecasts, bands = [], [], []
    seen = set()
    previous = step = None
    for group in (history, rows):
        for row in group:
            keys = {"id", "date", "actual"}
            if group is rows:
                keys.add("forecast")
                if isinstance(row, dict) and row.keys() & QUANTILES.keys():
                    keys.update(QUANTILES)
                    band = tuple(number(row.get(k)) for k in QUANTILES)
                    if not band[0] <= band[1] <= band[2]:
                        raise ValueError("分位预测须满足 P10 ≤ P50 ≤ P90")
                    bands.append(band)
            fields(row, keys)
            key, stamp = row["id"], row["date"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key) or key in seen:
                raise ValueError("id 无效或重复")
            seen.add(key)
            if not isinstance(stamp, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", stamp):
                raise ValueError("date 须为 YYYY-MM-DD")
            current = date.fromisoformat(stamp)
            if previous is not None:
                delta = (current - previous).days
                if delta <= 0 or (step is not None and delta != step):
                    raise ValueError("日期须跨训练和评测期严格递增且等间隔")
                step = delta
            previous = current
            actuals.append(number(row["actual"]))
            if group is rows:
                forecasts.append(number(row["forecast"]))
    if bands and len(bands) != len(rows):
        raise ValueError("分位预测须覆盖整个评测期")
    return actuals, forecasts, bands, m, limit


def calculate(data):
    with localcontext(Context(prec=64, rounding=ROUND_HALF_UP)):
        return benchmark(*validate(data))


def benchmark(y, forecasts, bands, m, limit):
    start = len(y) - len(forecasts)
    count, pairs = D(len(forecasts)), D(start - m)
    scale = sum((abs(y[i] - y[i-m]) for i in range(m, start)), ZERO)
    ae = se = signed = volume = ape = pe = symmetric = baseline = ZERO
    losses = dict.fromkeys(QUANTILES, ZERO)
    valid = 0
    for j, f in enumerate(forecasts):
        i = start + j
        a = y[i]
        e = a - f
        signed += e
        ae += abs(e)
        se += e * e
        volume += abs(a)
        baseline += abs(a - y[i-m])
        if a:
            valid += 1
            ape += abs(e) / a
            pe += e / a
        if a + f:
            symmetric += D(2) * abs(e) / (a + f)
        if bands:
            for (key, q), prediction in zip(QUANTILES.items(), bands[j]):
                residual = a - prediction
                losses[key] += max(q * residual, (q - ONE) * residual)

    metrics = dict(
        mae=ae / count, rmse=(se / count).sqrt(),
        mape_pct=ape * HUNDRED / D(valid) if valid else None,
        smape_pct=symmetric * HUNDRED / count,
        wape_pct=ae * HUNDRED / volume if volume else None,
        mpe_pct=pe * HUNDRED / D(valid) if valid else None,
        bias=signed / count, cumulative_error=signed,
        tracking_signal=signed * count / ae if ae else None,
        scale_mae=scale / pairs, mase=ae * pairs / (scale * count) if scale else None,
        naive_mae=baseline / count, fva=(baseline - ae) / count,
        fva_pct=(baseline - ae) * HUNDRED / baseline if baseline else None,
    )
    for key, loss in losses.items():
        metrics["pinball_" + key] = loss / count if bands else None

    alerts = []

    def alert(code, message, level="WARN"):
        alerts.append(dict(level=level, code=code, message=message))

    if valid < len(forecasts):
        alert("ZERO_ACTUAL", "MAPE、MPE 跳过零实际值，全部为零时 WAPE 也不可算。")
    if not baseline:
        alert("ZERO_BASELINE", "评测期朴素误差为零，FVA 百分比不可算。")
    # Compare exact sums before division, including ties.
    if not scale:
        alert("ZERO_SCALE", "训练期朴素误差为零，MASE 不可算。")
        if ae:
            alert("ZERO_SCALE_LOSS", "模型误差大于零尺度，需复核。", "CRITICAL")
    elif ae * pairs >= scale * count:
        alert("MASE_LIMIT", "MASE ≥ 1，模型未优于训练期季节朴素尺度。", "CRITICAL")
    if ae and abs(signed) * count >= limit * ae:
        if signed > ZERO:
            alert("UNDER_FORECAST", "跟踪信号达到正限，存在持续低估风险。")
        else:
            alert("OVER_FORECAST", "跟踪信号达到负限，存在持续高估风险。")
    return dict(policy=POLICY, disclaimer=NOTICE, season=m, mase_limit=fixed(ONE),
                ts_limit=fixed(limit), history_count=start, count=len(forecasts),
                nonzero_count=valid, metrics={k: fixed(v) for k, v in metrics.items()},
                alerts=alerts)


def display(value):
    if value is None:
        return "不可算或未提供"
    with localcontext(Context(prec=12, rounding=ROUND_HALF_UP)):
        rounded = fixed(D(value))
    return value if rounded == value else "≈ " + rounded


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"{r['policy']}，MASE ≥ {r['mase_limit']}，跟踪信号绝对值 ≥ {r['ts_limit']}。",
             f"季节周期 {r['season']}，训练 {r['history_count']} 期，评测 {r['count']} 期，"
             f"非零实际值 {r['nonzero_count']} 期。误差为实际值减预测值，正值表示低估。",
             "", "|指标|结果|", "|---|---:|"]
    for key, label in LABELS.items():
        value = r["metrics"][key]
        lines.append(f"|{label}|{display(value)}|")
    lines += ["", "## 复核提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    return "\n".join(lines if r["alerts"] else lines + ["无告警。"])


def build_demo_data():
    history, rows = [], []
    for i, actual in enumerate([80, 100, 82, 102, 84, 104, 86, 106, 88, 108], 1):
        row = dict(id=f"d{i}", date=f"2025-01-{i:02}", actual=actual)
        if i <= 4:
            history.append(row)
        else:
            f = D(actual) - (D(12) if i > 5 else ZERO)
            rows.append(dict(row, forecast=f, p10=f-D(5), p50=f, p90=f+D(5)))
    return dict(history=history, rows=rows, season=2)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    if "e" in token.lower():
        raise ValueError("不接受科学计数法")
    return number(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=parse_number,
            parse_constant=parse_number, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, DecimalException, RecursionError, OSError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
