#!/usr/bin/env python3
"""正态互换期权权利金核算。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "正态互换期权权利金核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论或交易建议。"
REQUIRED = ("forward", "strike", "normal_vol", "expiry", "scaled_annuity")
OPTIONAL = {"id", "reported_premium"}
CENT = D("0.01")
ZERO = D(0)
WORK = Context(prec=160, rounding=ROUND_HALF_UP)


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -24 <= value.as_tuple().exponent <= 0:
            raise ValueError("十进制数无效")
        raw = format(value, "f")
    else:
        raw = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,24})?", raw):
        raise ValueError("十进制格式或位数无效")
    return D(raw) or ZERO


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("禁止科学计数法")
    return number(raw)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_float=token, parse_int=token,
                      parse_constant=token, object_pairs_hook=unique)


def plain(n):
    if not n:
        return "0"
    raw = format(n, "f")
    return raw.rstrip("0").rstrip(".") if "." in raw else raw


def money(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def peak_density():
    # 算术几何平均法计算 π，避免引入低精度常数。
    a, b, t, p = D(1), D("0.5").sqrt(), D("0.25"), D(1)
    for _ in range(9):
        mid = (a + b) / 2
        t -= p * (a - mid) ** 2
        a, b, p = mid, (a * b).sqrt(), p * 2
    pi = (a + b) ** 2 / (4 * t)
    return 1 / (2 * pi).sqrt()


with localcontext(WORK):
    PEAK = peak_density()


def normal(d):
    x = abs(d)
    # 年金 × s < 10^75，φ(24) < 4×10^-126。省略的时间价值小于
    # 内在价值到下一个半分舍入边界的最小正间距 10^-48。
    if x >= 24:
        return D(d > 0), ZERO
    square = x * x
    density = PEAK * (-square / 2).exp()
    # Φ(x) - 1/2 = φ(x) (x + x³/3 + x⁵/(3·5) + ...)
    term = total = x
    for odd in range(3, 4096, 2):
        term *= square / D(odd)
        updated = total + term
        if updated == total:
            break
        total = updated
    else:
        raise ValueError("分布级数未收敛")
    area = density * total
    return D("0.5") + (area if d >= 0 else -area), density


def price(row, seen, alerts):
    if not isinstance(row, dict) or not set(REQUIRED) <= row.keys() <= set(REQUIRED) | OPTIONAL:
        raise ValueError("定价字段缺失或多余")
    key = row.get("id", "A")
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", key):
        raise ValueError("无效 id")
    if key in seen:
        raise ValueError("重复 id")
    seen.add(key)
    values = {k: number(row[k]) for k in REQUIRED}
    f, k, vol, expiry, annuity = values.values()
    if min(vol, expiry, annuity) < 0:
        raise ValueError("波动率、到期年限和缩放年金须非负")
    spread = f - k
    s = vol * expiry.sqrt()
    d = cdf = density = None
    if s:
        d = spread / s
        cdf, density = normal(d)
        premium = annuity * (spread * cdf + s * density)
    else:
        premium = annuity * max(ZERO, spread)
        alerts.append(dict(id=key, level="WARNING", code="INTRINSIC",
                           message="总波动为零，按内在价值核算。"))
    amount = money(premium)
    reported = None
    if "reported_premium" in row:
        value = number(row["reported_premium"])
        if value < 0:
            raise ValueError("申报权利金须非负")
        reported = money(value)
        if reported != amount:
            alerts.append(dict(id=key, level="CRITICAL", code="PREMIUM_CONFLICT",
                               message="申报与核算权利金按分比较不一致。"))
    result = dict(id=key, **{name: plain(n) for name, n in values.items()},
                  spread=plain(spread), payer_premium=amount, reported_premium=reported)
    for name, n in (("s", s), ("d", d), ("cdf", cdf), ("density", density)):
        result[name] = None if n is None else plain(n.quantize(D("1e-36")))
    return result


def calculate(data):
    rows = data if isinstance(data, list) else [data]
    if not 1 <= len(rows) <= 1000:
        raise ValueError("需要 1 至 1000 条记录")
    if isinstance(data, list) and any(not isinstance(r, dict) or "id" not in r for r in rows):
        raise ValueError("数组每条记录须有 id")
    seen, alerts = set(), []
    with localcontext(WORK):
        results = [price(row, seen, alerts) for row in rows]
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results, alerts=alerts)


def build_demo_data():
    base = dict(forward="0.025", strike="0.025", normal_vol="0.01",
                expiry=1, scaled_annuity=1000000)
    return [dict(base, id="A"), dict(base, id="B", expiry=0, strike="0.02"),
            dict(base, id="C", reported_premium=4000)]


def render_markdown(report):
    lines = ["# " + TITLE, "", POLICY, "", NOTICE, "", "## 核算明细", "",
             "|编号|远期|执行|正态波动率|年限|缩放年金|利差|s|d|Φ(d)|φ(d)|支付方权利金|申报值|",
             "|---|" + "---:|" * 12]
    for row in report["results"]:
        keys = (*REQUIRED, "spread", "s", "d", "cdf", "density",
                "payer_premium", "reported_premium")
        lines.append(f"|`{row['id']}`|" + "|".join(row[k] or "—" for k in keys) + "|")
    lines += ["", "## 复核提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** `{a['id']}` {a['code']} {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="存在严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        reason = str(exc) if type(exc) is ValueError else "请检查文件路径、编码及 JSON 格式"
        print("[ERROR] 输入无效，" + reason, file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
