#!/usr/bin/env python3
"""单仪器、单质控水平的离线复核。"""
import argparse
import json
import re
import sys
from datetime import date, datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_EVEN, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "医学/检测实验室质控 Westgard 多规则失控判定、数值修约与仪器溯源超期审计器"
POLICY = "所有阈值与判定参数均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供实验室质控辅助核验，不用于临床诊断、认可实验室签发或最终审计。"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, places=12):
    require(not isinstance(value, bool) and isinstance(value, (str, int, D))
            and re.fullmatch(rf"-?(?:0|[1-9][0-9]{{0,12}})(?:\.[0-9]{{1,{places}}})?", str(value))
            and (abs(D(value)) <= D("1000000000000") if places == 23 else abs(D(value)) < D("1000000000000")),
            "十进制数格式或范围无效")
    return D(value) or D(0)


def positive(value):
    x = number(value)
    require(x > 0, "参数须大于零")
    return x


def plain(x):
    return format(x.copy_abs() if not x else x, "f")


def metric(x):
    unit = D(1).scaleb(min(-12, x.adjusted() - 11))
    return plain(x.quantize(unit, rounding=ROUND_HALF_UP).normalize())


def timestamp(value, day=False):
    pattern = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
    if not day:
        pattern += r"T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    require(isinstance(value, str) and re.fullmatch(pattern, value), "日期或时间格式错误")
    return (date if day else datetime).fromisoformat(value)


def rows(items, minimum=0):
    require(isinstance(items, list) and minimum <= len(items) <= 10000, "数组类型或长度错误")
    return items


def round_result(row, alert):
    fields(row, "id raw reported mode digits")
    raw, reported = number(row["raw"]), number(row["reported"], 23)
    mode, digits = row["mode"], row["digits"]
    require(mode in ("places", "significant") and type(digits) is int
            and (0 if mode == "places" else 1) <= digits <= 12, "修约方式或位数无效")
    exponent = -digits if mode == "places" else raw.adjusted() + 1 - digits
    expected = raw.quantize(D(1).scaleb(exponent), rounding=ROUND_HALF_EVEN)
    if mode == "significant" and expected.adjusted() > raw.adjusted():
        expected = expected.quantize(D(1).scaleb(exponent + 1), rounding=ROUND_HALF_EVEN)
    text = plain(expected)
    supplied = str(row["reported"])
    if not reported:
        supplied = supplied.lstrip("-")
    if reported != expected:
        alert("ROUND_VALUE", row["id"], "报告值与修约值冲突")
    elif supplied != text:
        alert("ROUND_SCALE", row["id"], "报告小数位不符", "WARNING")
    return dict(id=row["id"], raw=plain(raw), reported=supplied, expected=text,
                mode=mode, digits=digits)


def deviation(row, alert):
    fields(row, "id values q_limit g_limit")
    xs = sorted(number(x) for x in rows(row["values"], 3))
    q, g = positive(row["q_limit"]), positive(row["g_limit"])
    require(q <= 1, "Q 阈值不能超过 1")
    width = xs[-1] - xs[0]
    result = dict(id=row["id"], q_limit=plain(q), g_limit=plain(g),
                  q=None, g=None, q_candidates=[], g_candidates=[])
    if not width:
        return result
    ends = (xs[0], xs[-1])
    gaps = (xs[1] - xs[0], xs[-1] - xs[-2])
    gap = max(gaps)
    # n 倍中心化，平方交叉比较以避免均值、开方或展示舍入影响临界判定。
    n, total = D(len(xs)), sum(xs, D(0))
    offsets = [abs(n * x - total) for x in xs]
    squares = sum((a * a for a in offsets), D(0))
    numerator = max(offsets) ** 2 * (n - 1)
    result.update(q=metric(gap / width), g=metric((numerator / squares).sqrt()))
    for code, hit, distances, key in (
        ("DIXON", gap > q * width, gaps, "q_candidates"),
        ("GRUBBS", numerator > g * g * squares, (offsets[0], offsets[-1]), "g_candidates"),
    ):
        if hit:
            result[key] = [plain(x) for x, d in zip(ends, distances) if d == max(distances)]
            alert(code, row["id"], "复核组内极值 " + "、".join(result[key]), "WARNING")
    return result


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "mean sd tea_pct bias_pct instrument runs", "results groups")
    mean, sd = positive(data["mean"]), positive(data["sd"])
    tea, bias = positive(data["tea_pct"]), number(data["bias_pct"])
    inst = data["instrument"]
    fields(inst, "id valid_from valid_until")
    start, end = (timestamp(inst[k], True) for k in ("valid_from", "valid_until"))
    require(start <= end, "证书起止日倒置")
    alerts, points, records = [], [], []
    seen = set()

    def identify(obj):
        key = obj.get("id") if isinstance(obj, dict) else None
        require(isinstance(key, str) and re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,31}", key)
                and key not in seen and key.lower() not in ("nan", "infinity", "inf"),
                "ID 无效或重复")
        seen.add(key)
        return key

    def alert(code, ref, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, ref=ref, message=message))

    identify(inst)
    history = []
    previous = None
    for run in rows(data["runs"], 1):
        fields(run, "id tested_at recorded_at values", "reviewed")
        rid = identify(run)
        tested, recorded = (timestamp(run[k]) for k in ("tested_at", "recorded_at"))
        require(previous is None or previous < tested, "检测时间须严格递增")
        previous = tested
        reviewed = run.get("reviewed", False)
        require(type(reviewed) is bool, "reviewed 须为布尔值")
        records.append(dict(id=rid, tested_at=run["tested_at"], recorded_at=run["recorded_at"],
                            reviewed=reviewed))
        if tested.date() > end:
            alert("EXPIRED", rid, "校准或检定证书已过期")
        if tested.date() < start:
            alert("NOT_VALID", rid, "证书尚未生效")
        if recorded < tested:
            alert("BACKDATED", rid, "记录早于检测，疑似倒签")
        if not reviewed:
            alert("NO_REVIEW", rid, "缺少复核签署", "WARNING")

        extremes = {}
        for i, value in enumerate(rows(run["values"], 1), 1):
            x = number(value)
            require(x >= 0, "质控浓度不能为负")
            delta = x - mean
            ref = f"{rid}/{i}"
            points.append(dict(ref=ref, value=plain(x), z=metric(delta / sd)))
            history.append((ref, delta))
            history = history[-10:]
            if abs(delta) > 2 * sd:
                alert("1_2s", ref, "单点超过 2SD", "WARNING")
                side = delta > 0
                if (not side) in extremes:
                    alert("R_4s", extremes[not side] + " ~ " + ref, "随机误差信号")
                extremes[side] = ref
            if abs(delta) > 3 * sd:
                alert("1_3s", ref, "随机或系统误差信号")
            for count, limit, code in ((2, 2, "2_2s"), (4, 1, "4_1s"), (10, 0, "10_x")):
                window = history[-count:]
                if len(window) == count and any(
                    all(sign * d > limit * sd for _, d in window) for sign in (1, -1)
                ):
                    alert(code, window[0][0] + " ~ " + ref, "系统误差信号")

    def section(name, check):
        output = []
        for item in rows(data.get(name, [])):
            identify(item)
            output.append(check(item, alert))
        return output

    results = section("results", round_result)
    groups = section("groups", deviation)
    critical = any(a["level"] == "CRITICAL" for a in alerts)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                status="CRITICAL" if critical else "WARNING" if alerts else "OK",
                mean=plain(mean), sd=plain(sd), tea_pct=plain(tea), bias_pct=plain(bias),
                cv_pct=metric(sd * 100 / mean), sigma=metric((tea - abs(bias)) * mean / (100 * sd)),
                instrument=inst, runs=records, points=points, results=results, groups=groups,
                alerts=alerts)


def render_markdown(r):
    inst = r["instrument"]
    lines = [f"# {TITLE}", "", NOTICE, "", POLICY, "", f"## 判定 {r['status']}", "",
             f"均值 {r['mean']}，SD {r['sd']}，TEa {r['tea_pct']}%，偏倚 {r['bias_pct']}%，"
             f"CV {r['cv_pct']}%，Sigma {r['sigma']}。", ""]
    lines.extend(f"- **{a['level']}** {a['code']} ｜ {a['ref']} ｜ {a['message']}"
                 for a in r["alerts"])
    if not r["alerts"]:
        lines.append("未发现异常。")
    lines += ["", "## 仪器溯源与记录", "",
              f"{inst['id']} 有效期 {inst['valid_from']} 至 {inst['valid_until']}。", ""]
    for run in r["runs"]:
        lines.append(f"- {run['id']} 检测 {run['tested_at']}，记录 {run['recorded_at']}，"
                     + ("已复核" if run["reviewed"] else "未复核"))
    lines += ["", "## 质控点", "", "|批次/序号|测量值|Z|", "|---|---:|---:|"]
    lines.extend(f"|{p['ref']}|{p['value']}|{p['z']}|" for p in r["points"])
    if r["results"]:
        lines += ["", "## 修约复核", "", "|编号|方式|位数|原值|报告|应报|", "|---|---|---:|---:|---:|---:|"]
        for item in r["results"]:
            keys = ("id", "mode", "digits", "raw", "reported", "expected")
            lines.append("|" + "|".join(str(item[k]) for k in keys) + "|")
    if r["groups"]:
        lines += ["", "## 组内偏差", ""]
        for group in r["groups"]:
            lines.append(f"- {group['id']}　Q {group['q'] or '不适用'}（限 {group['q_limit']}），"
                         f"G {group['g'] or '不适用'}（限 {group['g_limit']}）")
    return "\n".join(lines)


def demo():
    return dict(mean=100, sd=2, tea_pct=10, bias_pct=-1,
                instrument=dict(id="I", valid_from="2026-01-01", valid_until="2026-06-01"),
                runs=[dict(id="A", tested_at="2026-06-01T09:00:00", recorded_at="2026-06-01T09:05:00",
                           reviewed=True, values=[100, 101]),
                      dict(id="B", tested_at="2026-06-02T09:00:00", recorded_at="2026-06-02T08:59:00",
                           values=[105, 107, 95])],
                results=[dict(id="S", raw="2.345", reported="2.35", mode="places", digits=2)],
                groups=[dict(id="G", values=[10, 10, 11, 20], q_limit="0.8", g_limit="1.4")])


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 重复键")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重异常返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_float=str, parse_constant=number)
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
