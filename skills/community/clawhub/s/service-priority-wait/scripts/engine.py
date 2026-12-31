#!/usr/bin/env python3
"""单服务台非抢占优先队列的稳态平均排队时间。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "非抢占优先队列等待核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或服务承诺。"
ZERO, ONE = D("0"), D("1")
NUMBERS = ("rate", "mean", "second_moment", "limit")
PLAIN = re.compile(r"-?[0-9]{1,40}(?:\.[0-9]{1,40})?")


def numeric_token(raw):
    if "e" in raw or "E" in raw or not PLAIN.fullmatch(raw):
        raise ValueError("仅接受普通十进制数，整数和小数部分各最多 40 位")
    return D(raw)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = value if isinstance(value, D) else numeric_token(str(value))
    if (not n.is_finite() or n < ZERO or n.adjusted() >= 40
            or not -40 <= n.as_tuple().exponent <= 0):
        raise ValueError(f"{key} 必须为有效的非负十进制数")
    return n if n else ZERO


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_float=numeric_token, parse_int=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def validate(data):
    if not isinstance(data, dict) or set(data) != {"classes"}:
        raise ValueError("根对象仅应包含 classes")
    rows = data["classes"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("classes 须为 1 至 1000 项的数组")
    seen = set()
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != {"id", *NUMBERS}:
            raise ValueError(f"第 {i} 类字段缺失或多余")
        key = row["id"]
        if (not isinstance(key, str) or not key or key != key.strip()
                or re.search(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff]", key)):
            raise ValueError(f"第 {i} 类 id 无效")
        if key in seen:
            raise ValueError(f"第 {i} 类 id 重复")
        seen.add(key)
        rate, mean, second, limit = (number(row[k], k) for k in NUMBERS)
        if second < mean * mean or (not mean and second):
            raise ValueError(f"第 {i} 类服务时间矩不相容")
        yield key, rate, mean, second, limit


def calculate(data):
    with localcontext() as ctx:
        # 输入各 40 位整数和小数，负载小数最多 80 位，比较乘积最多 200 位小数。
        ctx.prec = 400
        ctx.rounding = ROUND_HALF_UP
        rows = list(validate(data))
        total = sum((r * m for _, r, m, _, _ in rows), ZERO)
        residual = sum((r * s for _, r, _, s, _ in rows), ZERO) / D("2")
        stable = total < ONE
        alerts = []
        if not stable:
            alerts.append(dict(level="CRITICAL", code="UNSTABLE_LOAD", id=None))
        results = []
        cumulative = ZERO
        for key, rate, mean, second, limit in rows:
            before = ONE - cumulative
            load = rate * mean
            cumulative += load
            through = ONE - cumulative
            wait = None
            status = "SKIPPED"
            if stable:
                denominator = before * through
                # 交叉相乘判定，避免显示舍入改变边界。
                exceeded = residual > limit * denominator
                status = "EXCEEDED" if exceeded else "OK"
                if exceeded:
                    alerts.append(dict(level="CRITICAL", code="WAIT_EXCEEDED", id=key))
                wait = plain((residual / denominator).quantize(
                    D("0.000001"), rounding=ROUND_HALF_UP))
            results.append(dict(id=key, rate=plain(rate), mean=plain(mean),
                                second_moment=plain(second), limit=plain(limit),
                                load=plain(load), spare_before=plain(before),
                                spare_through=plain(through), wait=wait, status=status))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, stable=stable,
                    total_load=plain(total), residual=plain(residual),
                    classes=results, alerts=alerts)


def build_demo_data():
    return {"classes": [
        dict(id="紧急工单", rate="0.2", mean=1, second_moment=2, limit=1),
        dict(id="常规工单", rate="0.2", mean=2, second_moment=5, limit=2),
    ]}


def cell(value):
    return re.sub(r"([\\|\x60*_<>&\[\]~!])", r"\\\1", value)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, f"所有等待上限均为{POLICY}。", "",
             f"总负载 {report['total_load']}，残余工作量 {report['residual']} 分钟。",
             "", "## 风险提示", ""]
    if not report["alerts"]:
        lines.append("无超限。")
    for alert in report["alerts"]:
        if alert["code"] == "UNSTABLE_LOAD":
            lines.append("- **CRITICAL** UNSTABLE_LOAD 总负载达到或超过 1，暂停全部等待核算。")
        else:
            lines.append(f"- **CRITICAL** WAIT_EXCEEDED {cell(alert['id'])} 平均等待超过拟议上限。")
    lines += ["", "## 按优先级从高到低", "",
              "等待和上限单位为分钟。等待最多显示六位小数，按未舍入值判定。", "",
              "|类别|负载|此前剩余容量|含本类剩余容量|平均等待|拟议上限|判定|",
              "|---|---:|---:|---:|---:|---:|---|"]
    labels = {"OK": "未超限", "EXCEEDED": "超限", "SKIPPED": "暂停"}
    for row in report["classes"]:
        lines.append(f"|{cell(row['id'])}|{row['load']}|{row['spare_before']}|"
                     f"{row['spare_through']}|{row['wait'] or '—'}|{row['limit']}|"
                     f"{labels[row['status']]}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
