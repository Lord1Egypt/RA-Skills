#!/usr/bin/env python3
"""网页体验与资源体积回归门禁，离线计算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_CEILING, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "网页体验与资源体积回归门禁"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助工具，须由专业人员复核，不作为最终审计结论。"
METRICS = ("lcp_ms", "inp_ms", "cls")
LIMITS = dict(lcp_ms=2500, inp_ms=200, cls="0.1", bytes=300000)
ZERO = D("0")
HUNDRED = D("100")


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError(f"字段缺失或多余，必填 {', '.join(required)}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        raise ValueError("标识仅允许 1 至 64 位 ASCII 字母、数字、下划线或短横线")
    return value


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 数值格式或精度无效")
    n = D(token)
    if n < ZERO or (key in ("bytes", "min_samples") and n != n.to_integral_value()):
        raise ValueError(f"{key} 不得为负，字节数与样本门槛必须为整数")
    return n if n else ZERO


def plain(n):
    return format(n.normalize(), "f") if n else "0"


def compare(current, baseline, limit, tolerance):
    delta = current - baseline
    # 判定使用精确交叉乘积，百分比仅供展示。
    flags = []
    if current > limit:
        flags.append("OVER_LIMIT")
    if delta * HUNDRED > baseline * tolerance:
        flags.append("REGRESSION")
    change = (delta * HUNDRED / baseline).quantize(D("0.01"), rounding=ROUND_HALF_UP) if baseline else None
    return dict(current=plain(current), baseline=plain(baseline), limit=plain(limit),
                delta=plain(delta), change_pct=None if change is None else plain(change),
                flags=flags, status="CRITICAL" if flags else "PASS")


def rows(value, name):
    if not isinstance(value, list):
        raise ValueError(f"{name} 必须为数组")
    return value


def segment(item, limits, percentile, minimum, tolerance):
    fields(item, ("page", "device", "baseline", "samples"))
    page, device = identifier(item["page"]), identifier(item["device"])
    fields(item["baseline"], METRICS)
    baseline = {k: number(item["baseline"][k], k) for k in METRICS}
    samples = rows(item["samples"], "samples")
    columns = {k: [] for k in METRICS}
    seen = set()
    for sample in samples:
        fields(sample, ("id", *METRICS))
        sid = identifier(sample["id"])
        if sid in seen:
            raise ValueError("分组内样本 id 重复")
        seen.add(sid)
        for k in METRICS:
            columns[k].append(number(sample[k], k))
    count = D(len(samples))
    result = dict(page=page, device=device, count=plain(count), rank=None,
                  status="WITHHELD", metrics={})
    if count < minimum:
        return result
    rank = (count * percentile / HUNDRED).to_integral_value(rounding=ROUND_CEILING)
    result["rank"] = plain(rank)
    result["status"] = "PASS"
    for k, values in columns.items():
        current = sorted(values)[int(rank) - 1]
        check = compare(current, baseline[k], limits[k], tolerance)
        result["metrics"][k] = check
        if check["flags"]:
            result["status"] = "CRITICAL"
    return result


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return evaluate_release(data)


def evaluate_release(data):
    fields(data, ("segments", "assets"), ("policy",))
    policy = data.get("policy", {})
    fields(policy, (), ("percentile", "min_samples", "max_growth_pct", "limits"))
    percentile = number(policy.get("percentile", 75), "percentile")
    minimum = number(policy.get("min_samples", 30), "min_samples")
    tolerance = number(policy.get("max_growth_pct", 5), "max_growth_pct")
    if not ZERO < percentile <= HUNDRED or not minimum:
        raise ValueError("百分位须在 (0,100]，样本门槛须为正整数")
    overrides = policy.get("limits", {})
    fields(overrides, (), LIMITS)
    limits = {k: number(overrides.get(k, v), k) for k, v in LIMITS.items()}
    effective = dict(tag=POLICY, percentile=plain(percentile), min_samples=plain(minimum),
                     max_growth_pct=plain(tolerance), limits={k: plain(v) for k, v in limits.items()})
    groups, assets = {}, {}
    for item in rows(data["segments"], "segments"):
        group = segment(item, limits, percentile, minimum, tolerance)
        key = group["page"], group["device"]
        if key in groups:
            raise ValueError("页面与设备组合重复")
        groups[key] = group
    for asset in rows(data["assets"], "assets"):
        fields(asset, ("id", "bytes", "baseline_bytes"))
        aid = identifier(asset["id"])
        if aid in assets:
            raise ValueError("资源 id 重复")
        check = compare(number(asset["bytes"], "bytes"), number(asset["baseline_bytes"], "bytes"),
                        limits["bytes"], tolerance)
        assets[aid] = dict(id=aid, **check)
    if not groups and not assets:
        raise ValueError("至少需要一个分组或资源")
    statuses = {row["status"] for row in (*groups.values(), *assets.values())}
    status = "CRITICAL" if "CRITICAL" in statuses else "WARNING" if "WITHHELD" in statuses else "PASS"
    return dict(title=TITLE, disclaimer=NOTICE, policy=effective, status=status,
                segments=list(groups.values()), assets=list(assets.values()))


def build_demo_data():
    baseline = dict(lcp_ms=2100, inp_ms=180, cls="0.08")
    samples = [dict(id=sid, lcp_ms=lcp, inp_ms=inp, cls=cls) for sid, lcp, inp, cls in (
        ("a", 1800, 140, "0.04"), ("b", 2000, 155, "0.07"),
        ("c", 2700, 185, "0.08"), ("d", 3100, 220, "0.12"))]
    return dict(policy=dict(min_samples=4), segments=[
        dict(page="detail", device="mobile", baseline=baseline, samples=samples),
        dict(page="detail", device="desktop", baseline=baseline.copy(), samples=[samples[0].copy()])],
        assets=[dict(id="bundle", bytes=245000, baseline_bytes=240000),
                dict(id="style", bytes=54000, baseline_bytes=48000)])


def render_markdown(report):
    p = report["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"## 总体状态 {report['status']}", "",
             f"规则与阈值均为{POLICY}。P{p['percentile']}，最低样本数 {p['min_samples']}，"
             f"允许增长 {p['max_growth_pct']}%。",
             "上限为 " + "，".join(f"{k} {v}" for k, v in p["limits"].items()) + "。",
             "OVER_LIMIT 表示超限，REGRESSION 表示回归。零基线的变化率记为 —。"]

    def table(entries):
        lines.extend(["", "|指标或资源|当前|基线|上限|差值|变化率 %|状态|原因|",
                      "|---|---:|---:|---:|---:|---:|---|---|"])
        for label, c in entries:
            lines.append(f"|`{label}`|{c['current']}|{c['baseline']}|{c['limit']}|{c['delta']}|"
                         f"{c['change_pct'] or '—'}|{c['status']}|{', '.join(c['flags']) or '—'}|")

    for s in report["segments"]:
        lines.extend(["", f"## `{s['page']}` / `{s['device']}`　{s['status']}", "",
                      f"样本数 {s['count']}，" + (f"升序位次 {s['rank']}。" if s["rank"] else "样本不足，暂缓判定。")])
        if s["metrics"]:
            table(s["metrics"].items())
    if report["assets"]:
        lines.extend(["", "## 压缩资源（字节）"])
        table((a["id"], a) for a in report["assets"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def numeric_token(token):
    if "e" in token or "E" in token or token in ("Infinity", "-Infinity", "NaN"):
        raise ValueError("禁止科学计数法与非有限数")
    # 保留原始小数位和类型，避免将数字误当作标识。
    return number(token, "JSON")


def load_json(raw):
    return json.loads(raw, parse_float=numeric_token, parse_int=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="count", default=0, help="脱敏演示")
    source.add_argument("--input", action="append", default=[], help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重回归或超限时返回 2")
    args = parser.parse_args(argv)
    if args.demo + len(args.input) != 1:
        parser.error("来源参数 --demo 或 --input 只能指定一次")
    try:
        if args.demo:
            data = build_demo_data()
        else:
            path = args.input[0]
            raw = sys.stdin.buffer.read() if path == "-" else Path(path).read_bytes()
            data = load_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
