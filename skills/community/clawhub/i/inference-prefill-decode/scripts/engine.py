#!/usr/bin/env python3
"""推理首包与逐词时延可行域。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "推理首包与逐词时延可行域"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或性能承诺。"
ROOT = "prompt_tokens output_tokens fixed_ms first_deadline_ms completion_deadline_ms batches"
ROW = "id batch_size prefill_tps decode_tps"
MESSAGES = {
    "EMPTY_OUTPUT": "输出为空，无法定义首包",
    "ZERO_PREFILL": "预填充速率为零",
    "ZERO_DECODE": "解码速率为零",
    "FIRST_LATE": "首包超时",
    "COMPLETION_LATE": "完成超时",
    "NO_FEASIBLE_BATCH": "没有同时达标的实测批量",
}


def decimal_token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,18})?", raw):
        raise ValueError("仅接受普通十进制数，整数部分最多 30 位，小数部分最多 18 位")
    return D(raw)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def parse_json(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def fields(obj, expected):
    if not isinstance(obj, dict) or set(obj) != set(expected.split()):
        raise ValueError(f"对象须且仅须包含 {expected}")


def number(obj, key, count=False):
    v = obj[key]
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    n = decimal_token(v) if isinstance(v, str) else D(v)
    if (not n.is_finite() or n < 0 or n.adjusted() >= 30
            or not -18 <= n.as_tuple().exponent <= 0):
        raise ValueError(f"{key} 超出非负十进制范围")
    if count and n != n.to_integral_value():
        raise ValueError(f"{key} 必须是整数")
    return n if n else D(0)


def plain(n):
    return format(n.normalize(), "f")


def milliseconds(numerator, denominator):
    value = numerator / denominator
    return format(value.quantize(D("0.001"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    # 通分后各项最多含三个输入因子，精度覆盖乘积、求和及毫秒舍入保护位。
    with localcontext() as ctx:
        ctx.prec = 220
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, ROOT)
    prompt = number(data, "prompt_tokens", True)
    output = number(data, "output_tokens", True)
    fixed = number(data, "fixed_ms")
    first_limit = number(data, "first_deadline_ms")
    end_limit = number(data, "completion_deadline_ms")
    if first_limit > end_limit:
        raise ValueError("首包期限不能晚于完成期限")
    batches = data["batches"]
    if not isinstance(batches, list) or not batches:
        raise ValueError("batches 必须是非空数组")

    ids, sizes = set(), set()
    rows, alerts = [], []
    best = None

    def alert(level, code, identifier=None):
        alerts.append(dict(level=level, code=code, id=identifier, message=MESSAGES[code]))

    if not output:
        alert("CRITICAL", "EMPTY_OUTPUT")
    for batch in batches:
        fields(batch, ROW)
        identifier = batch["id"]
        if not isinstance(identifier, str) or not re.fullmatch(
                r"[A-Za-z0-9一-鿿][A-Za-z0-9一-鿿_.-]{0,63}", identifier):
            raise ValueError("批次 id 格式无效")
        size = number(batch, "batch_size", True)
        if not size:
            raise ValueError("batch_size 必须为正")
        if identifier in ids or size in sizes:
            raise ValueError("id 或 batch_size 重复")
        ids.add(identifier)
        sizes.add(size)
        p = number(batch, "prefill_tps")
        d = number(batch, "decode_tps")
        if not p:
            alert("CRITICAL", "ZERO_PREFILL", identifier)
        if not d:
            alert("CRITICAL", "ZERO_DECODE", identifier)

        tokens = prompt * size
        row = dict(id=identifier, batch_size=int(size), aggregate_prompt_tokens=int(tokens),
                   prefill_ms=None, step_ms=None, first_ms=None, completion_ms=None,
                   feasible=False)
        rows.append(row)
        if not (p and d and output):
            continue

        # 整批每步生成 size 个 token。通分后直接比较，避免循环小数影响等号。
        scale = D(1000)
        denominator = p * d
        step_num = scale * size * p
        first_num = fixed * denominator + scale * tokens * d + step_num
        end_num = first_num + (output - D(1)) * step_num
        row.update(prefill_ms=milliseconds(scale * tokens, p),
                   step_ms=milliseconds(scale * size, d),
                   first_ms=milliseconds(first_num, denominator),
                   completion_ms=milliseconds(end_num, denominator))
        first_ok = first_num <= first_limit * denominator
        end_ok = end_num <= end_limit * denominator
        if not first_ok:
            alert("WARNING", "FIRST_LATE", identifier)
        if not end_ok:
            alert("WARNING", "COMPLETION_LATE", identifier)
        row["feasible"] = first_ok and end_ok
        if row["feasible"] and (best is None or size > best):
            best = size

    if best is None:
        alert("CRITICAL", "NO_FEASIBLE_BATCH")
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                prompt_tokens=int(prompt), output_tokens=int(output), fixed_ms=plain(fixed),
                first_deadline_ms=plain(first_limit), completion_deadline_ms=plain(end_limit),
                largest_batch_size=int(best) if best is not None else None,
                batches=rows, alerts=alerts)


def render_markdown(report):
    r = report
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"期限（{POLICY}）为首包 {r['first_deadline_ms']} ms、完成 {r['completion_deadline_ms']} ms。",
             f"每请求输入 {r['prompt_tokens']}、输出 {r['output_tokens']} 个 token，固定延迟 {r['fixed_ms']} ms。",
             "", f"**最大可行批量**　{r['largest_batch_size'] or '无'}", "",
             "## 批次测算（毫秒，按未舍入值判定）", "",
             "|标识|批量|输入总量|预填充|逐词步长|首包|完成|达标|",
             "|---|---:|---:|---:|---:|---:|---:|---|"]
    for row in r["batches"]:
        times = "|".join(row[k] or "—" for k in ("prefill_ms", "step_ms", "first_ms", "completion_ms"))
        lines.append(f"|`{row['id']}`|{row['batch_size']}|{row['aggregate_prompt_tokens']}|"
                     f"{times}|{'是' if row['feasible'] else '否'}|")
    lines += ["", "## 风险提示", ""]
    for a in r["alerts"]:
        label = f"`{a['id']}`" if a["id"] is not None else "全局"
        lines.append(f"- **{a['level']}** {a['code']}　{label}　{a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def build_demo_data():
    return dict(prompt_tokens=256, output_tokens=8, fixed_ms=10,
                first_deadline_ms=150, completion_deadline_ms=300,
                batches=[dict(id="A", batch_size=2, prefill_tps=5120, decode_tps=100),
                         dict(id="B", batch_size=4, prefill_tps=6400, decode_tps=160),
                         dict(id="C", batch_size=8, prefill_tps=8000, decode_tps=0)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏模拟数据")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = (sys.stdin.buffer.read().decode("utf-8-sig") if args.input == Path("-")
                   else args.input.read_text(encoding="utf-8-sig"))
            data = parse_json(raw)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
