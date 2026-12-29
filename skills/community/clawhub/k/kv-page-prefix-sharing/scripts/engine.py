#!/usr/bin/env python3
"""推理前缀共享显存页核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "推理前缀共享显存页核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，须人工复核，不构成最终审计结论。"
ZERO, ONE = D("0"), D("1")


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"必须且仅可包含字段 {names}")


def records(obj, key):
    items = obj[key]
    if not isinstance(items, list) or not items:
        raise ValueError(f"{key} 必须为非空数组")
    return items


def identifier(value, seen, key):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError(f"{key} 仅允许非空 ASCII 字母、数字、下划线或短横线")
    if value in seen:
        raise ValueError(f"{key} 重复")
    seen.add(value)
    return value


def decimal_token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,64}(?:\.0{1,64})?", raw):
        raise ValueError("只接受普通十进制整数，整数部分和可选全零小数部分各最多 64 位")
    return D(raw)


def count(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为非负整数")
    n = decimal_token(str(value)) if not isinstance(value, D) else value
    if (not n.is_finite() or n < ZERO or n.adjusted() >= 64
            or n.as_tuple().exponent > 0 or n.as_tuple().exponent < -64
            or n != n.to_integral_value()):
        raise ValueError(f"{key} 必须为非负整数，最多 64 位")
    return n.copy_abs().quantize(ONE, rounding=ROUND_HALF_UP)


def batch_result(batch, batch_ids):
    fields(batch, "batch_id page_tokens page_bytes requests")
    name = identifier(batch["batch_id"], batch_ids, "batch_id")
    tokens = count(batch["page_tokens"], "page_tokens")
    size = count(batch["page_bytes"], "page_bytes")
    alerts = []
    for key, value in (("page_tokens", tokens), ("page_bytes", size)):
        if value == ZERO:
            alerts.append(dict(level="CRITICAL", code="ZERO_PAGE_SIZE", field=key,
                               message=f"{key} 为零，本批暂停核算。"))

    request_ids, unique, shared = set(), set(), set()
    references = private = ZERO
    rows = []
    for req in records(batch, "requests"):
        fields(req, "request_id full_page_ids tail_tokens")
        rid = identifier(req["request_id"], request_ids, "request_id")
        pages = req["full_page_ids"]
        if not isinstance(pages, list):
            raise ValueError("full_page_ids 必须为数组")
        seen = set()
        for page in pages:
            identifier(page, seen, "full_page_ids")
            if page in unique:
                shared.add(page)
            unique.add(page)
        tail = count(req["tail_tokens"], "tail_tokens")
        if alerts:
            continue
        # 逐请求整除并检查余数，避免先除后舍入吞掉末尾一个 token。
        whole, remainder = divmod(tail, tokens)
        reserved = whole + (ONE if remainder else ZERO)
        private += reserved
        full = D(len(pages))
        references += full
        rows.append(dict(request_id=rid, full_pages=str(full), tail_tokens=str(tail),
                         private_pages=str(reserved)))

    result = dict(batch_id=name, page_tokens=str(tokens), page_bytes=str(size),
                  alerts=alerts, requests=rows, totals=None)
    if alerts:
        return result
    distinct = D(len(unique))
    physical = (distinct + private) * size
    baseline = (references + private) * size
    saved = baseline - physical
    pct = (saved * D("100") / baseline).quantize(D("0.01"), rounding=ROUND_HALF_UP) if baseline else None
    result["totals"] = dict(full_page_refs=str(references), unique_full_pages=str(distinct),
                            shared_pages=str(D(len(shared))), private_pages=str(private),
                            physical_bytes=str(physical), unshared_bytes=str(baseline),
                            saved_bytes=str(saved), saved_pct=str(pct) if pct is not None else None)
    return result


def calculate(data):
    fields(data, "batches")
    with localcontext() as ctx:
        # 两个 64 位因子、数组长度及百分比取整所需的保护位。
        ctx.prec = 320
        ctx.rounding = ROUND_HALF_UP
        seen = set()
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    batches=[batch_result(b, seen) for b in records(data, "batches")])


def build_demo_data():
    return dict(batches=[
        dict(batch_id="A", page_tokens=16, page_bytes=4096, requests=[
            dict(request_id="R1", full_page_ids=["P", "Q"], tail_tokens=17),
            dict(request_id="R2", full_page_ids=["P"], tail_tokens=1)]),
        dict(batch_id="B", page_tokens=0, page_bytes=4096, requests=[
            dict(request_id="R3", full_page_ids=[], tail_tokens=8)])])


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"参数状态为{POLICY}。{NOTICE}"]
    for batch in report["batches"]:
        lines += ["", f"## 批次 `{batch['batch_id']}`", "",
                  f"每页 {batch['page_tokens']} token，{batch['page_bytes']} 字节。", ""]
        for alert in batch["alerts"]:
            lines.append(f"- **{alert['level']}** {alert['code']}　{alert['message']}")
        t = batch["totals"]
        if t is None:
            continue
        lines += ["|请求|完整页引用|尾部 token|私有页|", "|---|---:|---:|---:|"]
        for row in batch["requests"]:
            lines.append(f"|`{row['request_id']}`|{row['full_pages']}|{row['tail_tokens']}|"
                         f"{row['private_pages']}|")
        rate = f"{t['saved_pct']}%" if t["saved_pct"] is not None else "不适用（基线为零）"
        lines += ["", f"完整页引用 {t['full_page_refs']} 次，去重后 {t['unique_full_pages']} 页，"
                  f"其中共享 {t['shared_pages']} 页。另预留私有页 {t['private_pages']} 页。",
                  "", f"未共享 {t['unshared_bytes']} 字节，实际占用估算 {t['physical_bytes']} 字节，"
                  f"节省 {t['saved_bytes']} 字节，节省率 {rate}。"]
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_input(raw):
    return json.loads(raw, object_pairs_hook=unique_object, parse_int=decimal_token,
                      parse_float=decimal_token, parse_constant=decimal_token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_input(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(b["alerts"] for b in report["batches"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
