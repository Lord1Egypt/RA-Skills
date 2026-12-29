#!/usr/bin/env python3
"""多卡训练通信开销与算力利用率，离线方案比选。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "多卡训练通信开销与算力利用率"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作采购测算辅助工具，须经专业复核，不构成最终审计或采购结论。"
ROOT = "useful_flops tokens layouts"
COUNTS = "devices dp tp pp microbatches".split()
PARAMS = "step_ms peak_tflops collective_gb bandwidth_gbps overlap hourly_cost".split()
ZERO, ONE = D("0"), D("1")
BILLION = D("1000000000")


def decimal_token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,12})?", raw):
        raise ValueError("须用普通十进制数，整数最多30位，小数最多12位")
    value = D(raw)
    return value if value else ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(text):
    return json.loads(text, parse_float=decimal_token, parse_int=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失、多余或对象类型错误，必填 " + " ".join(required))


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    n = decimal_token(str(value) if not isinstance(value, D) else format(value, "f"))
    if key in ("overlap", "min_mfu"):
        if not ZERO <= n <= ONE:
            raise ValueError(f"{key} 须在 [0,1] 内")
    elif n < ZERO or (not n and key not in ("collective_gb", "hourly_cost")):
        raise ValueError(f"{key} 超出允许范围")
    if (key in COUNTS or key == "tokens") and n != n.to_integral_value():
        raise ValueError(f"{key} 须为正整数")
    return n


def display(n):
    if not n:
        return "0"
    # 保留至少18位小数精度，小量按有效位扩展，避免非零成本显示成零。
    unit = ONE.scaleb(min(-18, n.adjusted() - 17))
    rounded = n.quantize(unit, rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".")


def estimate(row, useful, tokens, floor):
    fields(row, ["id", *COUNTS, *PARAMS])
    name = row["id"]
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿][A-Za-z0-9一-鿿_.-]{0,63}", name):
        raise ValueError("id 须为1至64位安全标识符")
    devices, dp, tp, pp, batches = (number(row[k], k) for k in COUNTS)
    step, peak, volume, bandwidth, overlap, rate = (number(row[k], k) for k in PARAMS)
    required = dp * tp * pp
    slots = batches + pp - ONE
    # 分母为正。判定前保留带宽因子，避免循环小数在等号处误报。
    traffic = volume * D("1000")
    exposed_num = traffic * (ONE - overlap)
    remaining_num = step * bandwidth - exposed_num
    capacity = devices * peak * BILLION * step
    cost_num = rate * devices * step
    alerts = []

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    if required != devices:
        alert("CRITICAL", "DEVICE_MISMATCH", "并行维度乘积与卡数不一致")
    if useful > capacity:
        alert("CRITICAL", "PEAK_EXCEEDED", "有效计算量超过整步峰值容量")
    if remaining_num <= ZERO:
        alert("CRITICAL", "NO_COMPUTE_TIME", "暴露通信已占满或超过步时")
    elif useful <= capacity and useful * bandwidth * slots > devices * peak * BILLION * remaining_num * batches:
        alert("CRITICAL", "TIME_CONFLICT", "扣除通信和气泡后算力不足")
    if useful < floor * capacity:
        alert("WARNING", "LOW_MFU", "MFU 低于拟议阈值")
    bubble = None if remaining_num < ZERO else display(
        remaining_num * (pp - ONE) / (bandwidth * slots))
    result = dict(id=name, devices=display(devices), required_devices=display(required),
                  collective_ms=display(traffic / bandwidth),
                  exposed_ms=display(exposed_num / bandwidth), bubble_ms=bubble,
                  peak_flops=display(capacity), mfu=display(useful / capacity),
                  cost_per_token=display(cost_num / (D("3600000") * tokens)),
                  feasible=not any(a["level"] == "CRITICAL" for a in alerts), alerts=alerts)
    return result, cost_num


def calculate(data):
    fields(data, ROOT.split(), ["min_mfu"])
    if not isinstance(data["layouts"], list) or not data["layouts"]:
        raise ValueError("layouts 须为非空数组")
    with localcontext() as ctx:
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        useful = number(data["useful_flops"], "useful_flops")
        tokens = number(data["tokens"], "tokens")
        floor = number(data.get("min_mfu", "0.3"), "min_mfu")
        seen, results, costs = set(), [], []
        for row in data["layouts"]:
            result, cost = estimate(row, useful, tokens, floor)
            name = result["id"]
            if name in seen:
                raise ValueError("方案 id 重复")
            seen.add(name)
            results.append(result)
            if result["feasible"]:
                costs.append((cost, name))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, min_mfu=display(floor),
                    useful_flops=display(useful), tokens=display(tokens), layouts=results,
                    ranking=[name for _, name in sorted(costs)])


def build_demo_data():
    base = dict(devices=8, dp=2, tp=2, pp=2, microbatches=8, step_ms=100,
                peak_tflops=100, collective_gb=4, bandwidth_gbps=100,
                overlap="0.5", hourly_cost=12)
    return dict(useful_flops="40000000000000", tokens=8192,
                layouts=[dict(base, id="A"), dict(base, id="B", step_ms=200),
                         dict(base, id="C", dp=4)])


def render_markdown(report):
    def literal_id(name):
        # id 的允许字符不含反引号，单反引号即可保留原文。
        return f"`{name}`"

    lines = [f"# {TITLE}", "", NOTICE, "",
             f"模型及 MFU 下限 {report['min_mfu']} 均为{POLICY}。",
             f"每步有效 FLOPs {report['useful_flops']}，全局 token 数 {report['tokens']}。", "",
             "## 方案测算", "", "|方案|实配卡|所需卡|通信 ms|暴露 ms|气泡 ms|整步峰值 FLOPs|MFU|元/token|可行|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    warnings = []
    for row in report["layouts"]:
        name = literal_id(row["id"])
        cells = [name, row["devices"], row["required_devices"], row["collective_ms"],
                 row["exposed_ms"], row["bubble_ms"] or "无法估算", row["peak_flops"],
                 row["mfu"], row["cost_per_token"], "是" if row["feasible"] else "否"]
        lines.append("|" + "|".join(cells) + "|")
        warnings.extend(f"- {name} **{a['level']}** {a['code']} {a['message']}" for a in row["alerts"])
    ranking = " → ".join(literal_id(name) for name in report["ranking"])
    lines += ["", "## 可行方案成本升序", "", ranking or "无可行方案",
              "", "## 风险提示", "", *(warnings or ["无预警。"])]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="存在严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse_json(raw.decode("utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(not r["feasible"] for r in report["layouts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
