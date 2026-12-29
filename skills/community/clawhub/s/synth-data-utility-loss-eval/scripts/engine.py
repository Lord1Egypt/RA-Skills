#!/usr/bin/env python3
"""脱敏与合成表的统计保真度检查。"""

import argparse
import json
import re
import sys
from collections import Counter
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, getcontext, localcontext
from pathlib import Path

TITLE = "脱敏/合成测试数据统计保真度、分布失真（TVD/JSD）与相关性损毁量化评估器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作数据效用评估辅助工具，不构成最终审计结论或隐私安全证明。"
ZERO, ONE = D(0), D(1)
DEFAULTS = dict(mean_shift_pct="10", std_ratio_delta="0.2", quantile_drift="5",
                wasserstein="5", ks="0.2", tvd="0.2", jsd="0.1", max_drift="0.3")
CAPS = dict(ks=ONE, tvd=ONE, jsd=ONE, max_drift=D(2))


def fixed(x):
    if x is None:
        return "未定义"
    if not x.is_finite():
        raise ValueError("非有限结果")
    s = format(x, "f") if x else "0"
    return s.rstrip("0").rstrip(".") if "." in s else s


def number(x):
    if isinstance(x, bool) or not isinstance(x, (str, int, D)):
        raise ValueError("需要十进制数")
    if isinstance(x, str) and not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,12})?", x):
        raise ValueError("十进制字符串格式错误")
    v = D(x)
    if not v.is_finite() or not -12 <= v.as_tuple().exponent <= 15 or abs(v) > D("1e15"):
        raise ValueError("数值超限")
    return v or ZERO


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("对象字段缺失或多余")


def label(x):
    if not isinstance(x, str) or not 1 <= len(x) <= 128 or x != x.strip() or not x.isprintable():
        raise ValueError("需要非空可打印标签")
    return x


def validate(data):
    fields(data, ("original", "synthetic", "numeric", "categorical", "primary_key"),
           ("foreign_keys", "thresholds"))
    num, cats = data["numeric"], data["categorical"]
    pk, fk = data["primary_key"], data.get("foreign_keys", {})
    if not isinstance(num, dict) or not isinstance(cats, list) or not isinstance(fk, dict):
        raise ValueError("列配置类型错误")
    names = [pk, *num, *cats, *fk]
    if any(not isinstance(k, str) or not re.fullmatch(r"[A-Za-z_\u4e00-\u9fff]\w{0,63}", k)
           for k in names) or len(set(names)) != len(names) or not (num or cats):
        raise ValueError("列名非法、重复或未指定统计列")
    domains = {}
    for k, spec in num.items():
        fields(spec, ("min", "max", "bin_width"))
        lo, hi, width = (number(spec[t]) for t in ("min", "max", "bin_width"))
        if lo > hi or width <= ZERO:
            raise ValueError(f"{k} 范围或箱宽无效")
        domains[k] = dict(min=lo, max=hi, bin_width=width)
    refs = {}
    for k, ids in fk.items():
        if not isinstance(ids, list) or not ids:
            raise ValueError("外键父表主键列表不能为空")
        refs[k] = set(map(label, ids))
        if len(refs[k]) != len(ids):
            raise ValueError(f"{k} 父表主键重复")
    overrides = data.get("thresholds", {})
    fields(overrides, (), DEFAULTS)
    limits = {k: number(v) for k, v in {**DEFAULTS, **overrides}.items()}
    for k, v in limits.items():
        if v < ZERO or (k in CAPS and v > CAPS[k]):
            raise ValueError(f"{k} 阈值越界")
    return names, domains, refs, limits


def read_table(rows, names, domains, refs, side, alerts):
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{side} 需要非空记录数组")
    columns = {k: [] for k in names}
    seen = set()
    for i, row in enumerate(rows, 1):
        fields(row, names)
        for k in names:
            v = number(row[k]) if k in domains else label(row[k])
            columns[k].append(v)
            if k in domains and not domains[k]["min"] <= v <= domains[k]["max"]:
                alerts.append(("CRITICAL", "DOMAIN", f"{side} 第{i}行 {k} 超出范围"))
            if k in refs and v not in refs[k]:
                alerts.append(("CRITICAL", "FOREIGN_KEY", f"{side} 第{i}行 {k} 外键悬空"))
        key = row[names[0]]
        if key in seen:
            raise ValueError(f"{side} 第{i}行 主键重复")
        seen.add(key)
    return columns


def quantile(xs, p):
    pos = D(len(xs) - 1) * p
    i = int(pos)
    return xs[i] + (pos - i) * (xs[min(i + 1, len(xs) - 1)] - xs[i])


def distances(a, b, spec):
    # Common left-closed bins. Decimal // truncates towards zero.
    def bucket(x):
        offset, width = x - spec["min"], spec["bin_width"]
        idx = offset // width
        return idx - ONE if offset % width < ZERO else idx

    ca, cb = Counter(map(bucket, a)), Counter(map(bucket, b))
    n, m = D(len(a)), D(len(b))
    prev = gap = area = peak = ZERO
    for idx in sorted(ca.keys() | cb.keys()):
        area += abs(gap) * (idx - prev)
        gap += D(ca[idx]) * m - D(cb[idx]) * n
        peak = max(peak, abs(gap))
        prev = idx
    return area * spec["bin_width"] / (n * m), peak / (n * m)


def spread(xs):
    n = D(len(xs))
    total = sum(xs, ZERO)
    # n² times population variance, without rounding the mean.
    return total, n * sum((x*x for x in xs), ZERO) - total*total


def marginal(a, b, spec, sa, sb):
    n, m = D(len(a)), D(len(b))
    x, u = sa
    y, v = sb
    delta = y*n - x*m
    pct = delta * D(100) / (abs(x)*m) if x else None
    ratio = ((v*n*n) / (u*m*m)).sqrt() if u else None
    left, right = sorted(a), sorted(b)
    drift = {k: quantile(right, D(p)) - quantile(left, D(p))
             for k, p in (("p10", ".1"), ("p50", ".5"), ("p90", ".9"))}
    w, ks = distances(a, b, spec)
    return dict(mean_original=x/n, mean_synthetic=y/m, mean_shift_pct=pct,
                std_original=u.sqrt()/n, std_synthetic=v.sqrt()/m, std_ratio=ratio,
                quantile_drift=drift, wasserstein=w, ks=ks)


def categorical(a, b):
    left, right = Counter(a), Counter(b)
    n, m = D(len(a)), D(len(b))
    total = exclusive = ZERO
    pairs = Counter()
    for k in left.keys() | right.keys():
        x, y = D(left[k])*m, D(right[k])*n
        total += abs(x-y)
        if not x or not y:
            exclusive += x+y
        elif x != y:
            pairs[min(x, y), max(x, y)] += 1
    denom = D(2)*n*m
    # Order by frequencies only. Keep guard digits through cancellation of log terms.
    with localcontext() as ctx:
        ctx.prec *= 2
        divergence = ZERO
        for (x, y), count in sorted(pairs.items()):
            for z in (x, y):
                divergence += count * z * (D(2)*z/(x+y)).ln()
        if pairs:
            divergence /= D(2).ln()
        jsd = (exclusive + divergence) / denom
    return dict(tvd=total/denom, jsd=min(ONE, max(ZERO, +jsd)),
                missing=sorted(left.keys()-right.keys()), invented=sorted(right.keys()-left.keys()))


def pearson(cols, stats, x, y):
    sx, vx = stats[x]
    sy, vy = stats[y]
    if not vx or not vy:
        return None, ZERO, ZERO
    xy = sum((a*b for a, b in zip(cols[x], cols[y])), ZERO)
    cov = D(len(cols[x]))*xy - sx*sy
    # Keep the exact signed square r*|r| alongside the coefficient.
    num, den = cov*abs(cov), vx*vy
    return (abs(num)/den).sqrt().copy_sign(cov), num, den


def pearson_drift(left, right, limit):
    r, a, b = left
    s, c, d = right
    with localcontext() as exact:
        # At scale 10^12 each input has <= 28 digits. Even with 19-digit
        # row counts, scaled covariance has <= 94 digits, so the final
        # products (eight factors plus 48 threshold places) fit exactly.
        exact.prec = 1024
        p, q, den = a*d, c*b, b*d
        # (r-s)^2 > limit^2 iff residual > 2*r*s*den.
        # z -> z*|z| is strictly increasing and removes the radical.
        residual = abs(p) + abs(q) - limit*limit*den
        cross = 4*p*q
        exceeded = residual*abs(residual) > cross
        gap = abs(p-q)
    # Rationalize same-sign subtraction to preserve even very small changes.
    diff = gap / (den*abs(r+s)) if cross > ZERO else abs(r-s)
    return diff, exceeded


def correlation(a, b, sa, sb, limit, alerts):
    names = list(sa)
    original = {k: {} for k in names}
    synthetic = {k: {} for k in names}
    output = getcontext()
    squares = peak = ZERO
    count = 0
    exceeded = False
    with localcontext() as ctx:
        ctx.prec *= 2
        for i, x in enumerate(names):
            for y in names[i:]:
                left, right = pearson(a, sa, x, y), pearson(b, sb, x, y)
                r, s = left[0], right[0]
                original[x][y] = original[y][x] = output.plus(r) if r is not None else None
                synthetic[x][y] = synthetic[y][x] = output.plus(s) if s is not None else None
                if r is None or s is None:
                    if x == y and (r is None) != (s is None):
                        alerts.append(("CRITICAL", "VARIANCE_CHANGE", f"{x} 仅一侧为常量"))
                    continue
                diff, over = pearson_drift(left, right, limit)
                exceeded |= over
                weight = 1 if x == y else 2
                squares += weight*diff*diff
                peak = max(peak, diff)
                count += weight
        norm = squares.sqrt()
    if exceeded:
        alerts.append(("CRITICAL", "MAX_DRIFT", "相关矩阵 max_drift 偏差超过拟议阈值"))
    return dict(original=original, synthetic=synthetic, compared_cells=count,
                frobenius=+norm if count else None, max_drift=+peak if count else None)


def calculate(data):
    with localcontext(Context(prec=128, rounding=ROUND_HALF_UP)):
        names, domains, refs, limits = validate(data)
        alerts = []
        a, b = (read_table(data[t], names, domains, refs, t, alerts)
                for t in ("original", "synthetic"))
        sa, sb = ({k: spread(table[k]) for k in domains} for table in (a, b))
        nums, cats = {}, {}

        def check(k, metric, value):
            if value is not None and abs(value) > limits[metric]:
                alerts.append(("CRITICAL", metric.upper(), f"{k} {metric} 偏差超过拟议阈值"))

        for k, spec in domains.items():
            r = nums[k] = marginal(a[k], b[k], spec, sa[k], sb[k])
            for metric in ("mean_shift_pct", "wasserstein", "ks"):
                check(k, metric, r[metric])
            if r["mean_shift_pct"] is None:
                alerts.append(("WARNING", "ZERO_MEAN", f"{k} 原均值为零，百分比未定义"))
            if r["std_ratio"] is None:
                alerts.append(("WARNING", "ZERO_STD", f"{k} 原标准差为零，比值未定义"))
            else:
                check(k, "std_ratio_delta", r["std_ratio"] - ONE)
            check(k, "quantile_drift", max(map(abs, r["quantile_drift"].values())))
        for k in data["categorical"]:
            r = cats[k] = categorical(a[k], b[k])
            for metric in ("tvd", "jsd"):
                check(k, metric, r[metric])
            for kind, desc in (("missing", "缺失"), ("invented", "新增")):
                if r[kind]:
                    alerts.append(("WARNING", kind.upper(), f"{k} {desc}类别 {len(r[kind])} 项"))
        corr = correlation(a, b, sa, sb, limits["max_drift"], alerts)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, thresholds=limits,
                    domains=domains, primary_key=names[0], foreign_keys=list(refs),
                    original_rows=len(data["original"]), synthetic_rows=len(data["synthetic"]),
                    numeric=nums, categorical=cats, correlation=corr,
                    alerts=[dict(level=l, code=c, message=m) for l, c, m in alerts])


def brief(x):
    with localcontext(Context(prec=12, rounding=ROUND_HALF_UP)):
        return fixed(+x if x is not None else None)


def md_text(text):
    # Underscore is the only Markdown delimiter allowed in column names.
    return text.replace("_", r"\_")


def markdown(r):
    lines = ["# " + TITLE, "", NOTICE, "", "## 检查范围与拟议阈值", "",
             f"原表 {r['original_rows']} 行，合成表 {r['synthetic_rows']} 行。"
             f"主键 {md_text(r['primary_key'])}，外键 {md_text('、'.join(r['foreign_keys'])) or '未配置'}。",
             "", POLICY, "", "，".join(f"{k}={fixed(v)}" for k, v in r["thresholds"].items()),
             "", "## 风险提示", ""]
    lines.extend([f"- **{a['level']}** {a['code']} {md_text(a['message'])}" for a in r["alerts"]] or ["无预警。"])
    lines += ["", "## 数值保真度（合成减原始）", ""]
    for k, v in r["numeric"].items():
        d = r["domains"][k]
        lines += [f"### {md_text(k)}", "", f"范围 [{fixed(d['min'])}, {fixed(d['max'])}]，箱宽 {fixed(d['bin_width'])}。",
                  "", "|原均值|合成均值|均值漂移 %|原标准差|合成标准差|标准差比|P10 漂移|P50 漂移|P90 漂移|W1|KS|",
                  "|---:" * 11 + "|",
                  "|" + "|".join(map(brief, [v["mean_original"], v["mean_synthetic"], v["mean_shift_pct"],
                     v["std_original"], v["std_synthetic"], v["std_ratio"], *v["quantile_drift"].values(),
                     v["wasserstein"], v["ks"]])) + "|", ""]
    lines += ["## 类别分布", ""]
    for k, v in r["categorical"].items():
        lines.append(f"- {md_text(k)} TVD {brief(v['tvd'])}，JSD {brief(v['jsd'])}，"
                     f"缺失 {len(v['missing'])} 项，新增 {len(v['invented'])} 项。")
    c = r["correlation"]
    lines += ["", "## Pearson 相关矩阵", "",
              f"可比单元 {c['compared_cells']}，Frobenius 范数 {brief(c['frobenius'])}，"
              f"最大绝对漂移 {brief(c['max_drift'])}。", ""]
    for side, title in (("original", "原表"), ("synthetic", "合成表")):
        mat = c[side]
        if mat:
            lines += [f"|{title}|" + "|".join(map(md_text, mat)) + "|", "|---|" + "---:|" * len(mat)]
            lines.extend(f"|{md_text(k)}|" + "|".join(map(brief, row.values())) + "|" for k, row in mat.items())
            lines.append("")
    return "\n".join(lines)


def demo():
    def rows(values):
        return [dict(id=str(i), units=x, hours=y, kind=z, group=g)
                for i, (x, y, z, g) in enumerate(values, 1)]
    spec = dict(min=0, max=10, bin_width=1)
    return dict(primary_key="id", numeric=dict(units=spec, hours=spec), categorical=["kind"],
                foreign_keys=dict(group=["A", "B"]),
                original=rows([(1, 2, "甲", "A"), (2, 4, "甲", "A"), (3, 6, "乙", "B")]),
                synthetic=rows([(1, 12, "甲", "A"), (2, 6, "丙", "A"), (3, 0, "丙", "C")]))


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def invalid_constant(_):
    raise ValueError("不允许非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_float=number, parse_int=number,
                              parse_constant=invalid_constant, object_pairs_hook=unique)
        report = calculate(data)
        print(markdown(report) if args.format == "md" else
              json.dumps(report, ensure_ascii=False, default=fixed, allow_nan=False, indent=2))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
