#!/usr/bin/env python3
"""A/B 实验设计与读数核验。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "A/B 实验样本量规划、SRM 分流比例失衡卡方检验与统计功效确定性核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助核验，不构成最终审计结论。"
ZERO, ONE = D(0), D(1)
SRM_LIMIT = D("0.001")
# π split into groups to keep mathematical constants distinct from identifiers.
PI = D("3.14159265" "35897932" "38462643" "38327950" "28841971" "69399375" "10582097" "49445923" "07816406" "28620899" "86280348")
EPS = D("1e-68")


def chi_tail(stat, df):
    """Regularized upper gamma Q(df/2, stat/2) for positive integer df."""
    a, x = D(df) / 2, stat / 2
    if not x:
        return ONE
    # Monotonic upper bound beyond the reporting range (df <= 63).
    x = min(x, D(1000))
    shape = D("0.5") if df % 2 else ONE
    gamma = PI.sqrt() if df % 2 else ONE
    while shape < a:
        gamma *= shape
        shape += ONE
    factor = (a * x.ln() - x).exp() / gamma
    if x < a + ONE:
        term = total = ONE / a
        for i in range(1, 4000):
            term *= x / (a + i)
            total += term
            if term < total * EPS:
                return ONE - factor * total
    else:
        # Modified Lentz recurrence for the upper incomplete gamma.
        b = x + ONE - a
        c, d = ONE / EPS, ONE / b
        h = d
        for i in range(1, 4000):
            an = D(i) * (a - i)
            b += 2
            d = ONE / (b + an * d)
            c = b + an / c
            delta = c * d
            h *= delta
            if abs(delta - ONE) < EPS:
                return factor * h
    raise ValueError("尾概率未收敛")


def quantile(p):
    """Inverse standard normal CDF, using the smaller tail."""
    if p == D("0.5"):
        return ZERO
    target = 2 * min(p, ONE - p)
    lo, hi = ZERO, D(12)
    z = ONE
    for _ in range(100):
        err = chi_tail(z * z, 1) - target
        if abs(err) < EPS:
            return z if p > D("0.5") else -z
        if err > ZERO:
            lo = z
        else:
            hi = z
        candidate = z + err * (PI / 2).sqrt() * (z * z / 2).exp()
        z = candidate if lo < candidate < hi else (lo + hi) / 2
    raise ValueError("分位数未收敛")


def fmt(n):
    if not n:
        return "0"
    rounded = n.quantize(ONE.scaleb(n.adjusted() - 19), rounding=ROUND_HALF_UP)
    s = format(rounded, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def probability(p):
    return "<0." + "0" * 59 + "1" if p < D("1e-60") else fmt(p)


def ceil(n):
    return int(n) + int(n > int(n))


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(row, key, low=ZERO, high=D("1e12"), default=None):
    v = row.get(key, default)
    if isinstance(v, bool) or not isinstance(v, (D, int, str)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(v, str) and not re.fullmatch(r"-?[0-9]{1,13}(?:\.[0-9]{1,12})?", v):
        raise ValueError(f"{key} 格式错误")
    n = D(v)
    if not n.is_finite() or not -12 <= n.as_tuple().exponent <= 12 or not low <= n <= high:
        raise ValueError(f"{key} 越界或超过 12 位小数")
    return n or ZERO


def count(row, key, low=0):
    v = row.get(key)
    if type(v) is not int or not low <= v <= 10**12:
        raise ValueError(f"{key} 必须为范围内整数")
    return D(v)


def variants(rows, metric):
    if not isinstance(rows, list) or not 2 <= len(rows) <= 64:
        raise ValueError("variants 需要 2 至 64 组")
    seen, arms = set(), []
    for row in rows:
        fields(row, "id share", "n conversions" if metric == "conversion" else "n mean variance")
        key = row["id"]
        if (not isinstance(key, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,31}", key)
                or key.lower() in ("nan", "infinity", "inf") or key in seen):
            raise ValueError("组 ID 无效或重复")
        seen.add(key)
        share = number(row, "share", D("1e-12"), ONE)
        n = count(row, "n") if "n" in row else None
        mean = var = None
        if "conversions" in row:
            successes = count(row, "conversions")
            if not n or successes > n:
                raise ValueError("转化数与样本量冲突")
            mean = successes / n
            var = mean * (ONE - mean)
        if "mean" in row or "variance" in row:
            if n is None or n < 2:
                raise ValueError("连续指标至少需要两个样本")
            mean = number(row, "mean", D("-1e12"))
            var = number(row, "variance")
        arms.append(dict(id=key, share=share, n=n, mean=mean, var=var))
    if sum(a["share"] for a in arms) != ONE:
        raise ValueError("share 合计必须等于 1")
    for key in ("n", "mean"):
        if len({a[key] is None for a in arms}) != 1:
            raise ValueError("各组观测字段须一致")
    return arms


def plan(arms, conversion, base, effect, alpha, power, daily):
    za = quantile(ONE - alpha / (2 * (len(arms) - 1)))
    zb = quantile(power)
    traffic = ZERO
    for arm in arms[1:]:
        s, t = arms[0]["share"], arm["share"]
        if conversion:
            alt = base + effect
            pooled = (s * base + t * alt) / (s + t)
            null = pooled * (ONE - pooled) * (ONE / s + ONE / t)
            alternative = base * (ONE - base) / s + alt * (ONE - alt) / t
        else:
            null = alternative = base * (ONE / s + ONE / t)
        traffic = max(traffic, ((za * null.sqrt() + zb * alternative.sqrt()) / effect) ** 2)
    for arm in arms:
        arm["required"] = max(2, ceil(traffic * arm["share"]))
    return max(ceil(D(a["required"]) / (daily * a["share"])) for a in arms)


def audit_srm(arms, alerts):
    total = sum(a["n"] for a in arms)
    if not total:
        raise ValueError("总样本量须为正")
    stat = ZERO
    for a in arms:
        expected = total * a["share"]
        a["expected"] = expected
        stat += (a["n"] - expected) ** 2 / expected
    df = len(arms) - 1
    p = chi_tail(stat, df)
    if p < SRM_LIMIT:
        alerts.append(dict(level="CRITICAL", code="SRM", message="实验读数无效，排查分流和埋点故障。"))
    if any(a["expected"] < 5 for a in arms):
        warn(alerts, "SPARSE", "期望数不足 5，卡方近似可信度有限。")
    return dict(chi_square=fmt(stat), df=df, p=probability(p))


def warn(alerts, code, message):
    alerts.append(dict(level="WARN", code=code, message=message))


def adjust(values, method):
    size = len(values)
    result = [None] * size
    running = ZERO
    for rank, i in enumerate(sorted(range(size), key=values.__getitem__)):
        multiplier = size - rank if method == "holm" else size
        running = max(running, min(ONE, values[i] * multiplier))
        result[i] = running
    return result


def compare(arms, alpha, method, alerts):
    control = arms[0]
    z95 = quantile(D("0.975"))
    results, values = [], []
    for a in arms[1:]:
        diff = a["mean"] - control["mean"]
        lift = fmt(diff / control["mean"] * 100) if control["mean"] else None
        se = (control["var"] / control["n"] + a["var"] / a["n"]).sqrt()
        z = diff / se if se else None
        if z is None:
            warn(alerts, "ZERO_SE", a["id"] + " 标准误为零，无法检验。")
        values.append(ONE if z is None else chi_tail(z * z, 1))
        results.append(dict(id=a["id"], difference=fmt(diff), lift_pct=lift, se=fmt(se),
                            z=fmt(z) if se else None,
                            ci95=[fmt(diff - z95 * se), fmt(diff + z95 * se)] if se else None))
    for row, p, adj in zip(results, values, adjust(values, method)):
        valid = row["z"] is not None
        row.update(p=probability(p) if valid else None,
                   adjusted_p=probability(adj) if valid else None,
                   significant=valid and adj <= alpha)
    return results


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 84
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "metric baseline mde daily_traffic variants",
           "alpha power adjustment elapsed_days planned_days")
    metric = data["metric"]
    method = data.get("adjustment", "holm")
    if metric not in ("conversion", "continuous") or method not in ("holm", "bonferroni"):
        raise ValueError("metric 或 adjustment 无效")
    conversion = metric == "conversion"
    base = number(data, "baseline", D("1e-12"))
    effect = number(data, "mde", D("1e-12"))
    if conversion and base + effect > ONE:
        raise ValueError("基线率与绝对 MDE 之和不能超过 1")
    daily = count(data, "daily_traffic", 1)
    alpha = number(data, "alpha", D("1e-12"), D("0.5"), "0.05")
    power = number(data, "power", D("0.5"), ONE - D("1e-12"), "0.80")
    arms = variants(data["variants"], metric)
    days = plan(arms, conversion, base, effect, alpha, power, daily)
    planned = count(data, "planned_days", 1) if "planned_days" in data else None
    elapsed = count(data, "elapsed_days") if "elapsed_days" in data else None
    alerts, comparisons, srm = [], [], None
    if planned is not None and planned < days:
        warn(alerts, "SHORT_PLAN", "计划天数低于所需天数。")
    if arms[0]["n"] is not None:
        srm = audit_srm(arms, alerts)
        short = [a["id"] for a in arms if a["n"] < a["required"]]
        if short:
            warn(alerts, "UNDERPOWERED", "未达目标样本量组 " + ", ".join(short))
        if arms[0]["mean"] is not None:
            if elapsed is None:
                raise ValueError("指标读数需要 elapsed_days")
            if elapsed < (planned or days) or short:
                warn(alerts, "PEEKING", "未到计划终点或样本未齐，避免提前决策。")
            comparisons = compare(arms, alpha, method, alerts)
    elif elapsed is not None:
        raise ValueError("elapsed_days 需要观测样本")
    status = "CRITICAL" if any(a["level"] == "CRITICAL" for a in alerts) else (
        "WARN" if alerts else "OK")
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, status=status,
                metric=metric, baseline=fmt(base), mde=fmt(effect), daily_traffic=int(daily),
                alpha=fmt(alpha), power=fmt(power), adjustment=method, srm_threshold=fmt(SRM_LIMIT),
                required_days=days, planned_days=int(planned) if planned else days,
                elapsed_days=int(elapsed) if elapsed is not None else None,
                variants=[dict(id=a["id"], share=fmt(a["share"]), required_n=a["required"],
                               n=int(a["n"]) if a["n"] is not None else None,
                               expected_n=fmt(a["expected"]) if srm else None,
                               mean=fmt(a["mean"]) if comparisons else None) for a in arms],
                srm=srm, comparisons=comparisons, alerts=alerts)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"## 核验结果 {r['status']}", "",
             f"参数与阈值均为{POLICY}。SRM 红线 p < {r['srm_threshold']}。"]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']}　{a['message']}")
    lines += ["", "## 样本量规划", "",
              f"{r['metric']}，基线 {r['baseline']}，绝对 MDE {r['mde']}，"
              f"α {r['alpha']}，目标功效 {r['power']}，日流量 {r['daily_traffic']}。",
              f"需 {r['required_days']} 天，计划 {r['planned_days']} 天，"
              f"已过 {r['elapsed_days'] if r['elapsed_days'] is not None else '—'} 天。", "",
              "|组|占比|所需样本|实际样本|期望样本|均值|", "|---|---:|---:|---:|---:|---:|"]
    for a in r["variants"]:
        lines.append("|" + "|".join(str(v) if v is not None else "—" for v in a.values()) + "|")
    if r["srm"]:
        lines += ["", "## SRM 分流检验", "",
                  "χ² = {chi_square}，自由度 {df}，p 值 {p}".format(**r["srm"])]
    if r["comparisons"]:
        lines += ["", "## 双侧比较", "",
                  f"对照组 {r['variants'][0]['id']}，{r['adjustment']} 校正。显著性仅为数值判定，须结合风险提示。",
                  "", "|组|差值|提升 %|标准误|z|差值 95% CI|p|校正 p|显著|",
                  "|---|---:|---:|---:|---:|---|---:|---:|---|"]
        for c in r["comparisons"]:
            ci = " 至 ".join(c["ci95"]) if c["ci95"] else "—"
            lines.append(f"|{c['id']}|{c['difference']}|{c['lift_pct'] or '—'}|{c['se']}|"
                         f"{c['z'] or '—'}|{ci}|{c['p'] or '—'}|{c['adjusted_p'] or '—'}|"
                         f"{'是' if c['significant'] else '否'}|")
    return "\n".join(lines)


def demo():
    return dict(metric="conversion", baseline="0.1", mde="0.02", daily_traffic=2000,
                elapsed_days=4, variants=[
                    dict(id="A", share="0.4", n=4000, conversions=400),
                    dict(id="B", share="0.3", n=3200, conversions=384),
                    dict(id="C", share="0.3", n=2800, conversions=280)])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 键重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "参数错误，请使用 --help 查看用法。\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=D,
            parse_constant=D, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, DecimalException, RecursionError, OverflowError):
        print("输入文件、编码或数值无效。", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
