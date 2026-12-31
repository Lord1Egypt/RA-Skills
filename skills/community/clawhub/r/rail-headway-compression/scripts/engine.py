#!/usr/bin/env python3
"""铁路运行图压缩占用测算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "铁路运行图压缩占用测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不作为最终审计结论或行车指令。"
ZERO = D("0")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("分钟数须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.as_tuple().exponent > 0 or value.adjusted() >= 30 or value.as_tuple().exponent < -18:
            raise ValueError("分钟数超出精度范围")
        value = format(value, "f")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", token):
        raise ValueError("分钟数限普通十进制，整数最多30位，小数最多18位")
    n = D(token)
    if n < ZERO:
        raise ValueError("分钟数不得为负")
    return n or ZERO


def parse_decimal(token):
    if "e" in token or "E" in token:
        raise ValueError("不支持科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_json(raw):
    return json.loads(raw, parse_float=parse_decimal, parse_int=parse_decimal,
                      parse_constant=parse_decimal, object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象必须且仅含 {names}")


def records(value, key):
    if not isinstance(value, list) or not value:
        raise ValueError(f"{key} 须为非空数组")
    return value


def identifier(value, seen, key):
    if (not isinstance(value, str) or not value or value.strip() != value
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                   or 0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ValueError(f"{key} 无效")
    if value in seen:
        raise ValueError(f"{key} 重复")
    seen.add(value)
    return value


def route(train):
    blocks = []
    seen = set()
    for block in records(train["blocks"], "blocks"):
        fields(block, "block_id entry release")
        bid = identifier(block["block_id"], seen, "block_id")
        entry, release = number(block["entry"]), number(block["release"])
        if release < entry:
            raise ValueError(f"{bid} 释放早于进入")
        if blocks and (entry < blocks[-1][1] or release < blocks[-1][2]):
            raise ValueError("同车进入和释放偏移须分别非递减")
        blocks.append((bid, entry, release))
    return blocks


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def calculate(data):
    fields(data, "study_span separation trains")
    span, gap = number(data["study_span"]), number(data["separation"])
    if not span:
        raise ValueError("study_span 须大于零")
    # 30 integer and 18 fractional input digits, plus accumulation and division guards.
    with localcontext() as ctx:
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        latest = {}
        schedule = []
        seen = set()
        start = ZERO
        for train in records(data["trains"], "trains"):
            fields(train, "train_id blocks")
            tid = identifier(train["train_id"], seen, "train_id")
            blocks = route(train)
            bounds = {bid: latest[bid] + gap - entry
                      for bid, entry, _ in blocks if bid in latest}
            start = max(start, max(bounds.values(), default=ZERO))
            binding = [bid for bid, bound in bounds.items() if bound == start]
            times = []
            for bid, entry, release in blocks:
                end = start + release
                # The shared-block bound guarantees end >= its prior release.
                latest[bid] = end
                times.append(dict(block_id=bid, entry=plain(start + entry), release=plain(end)))
            schedule.append(dict(train_id=tid, start=plain(start), binding_blocks=binding,
                                 blocks=times))
        last = max(latest.values())
        status = "CRITICAL" if last > span else "WARNING" if last == span else "OK"
        ratio = (last / span).quantize(D("0.000001"), rounding=ROUND_HALF_UP)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, study_span=plain(span),
                    separation=plain(gap), last_release=plain(last), occupancy_ratio=plain(ratio),
                    last_blocks=[bid for bid, end in latest.items() if end == last],
                    status=status, schedule=schedule)


def build_demo_data():
    return dict(study_span=20, separation="1.5", trains=[
        dict(train_id="甲", blocks=[dict(block_id="A", entry=0, release=5),
                                    dict(block_id="B", entry=4, release=12)]),
        dict(train_id="乙", blocks=[dict(block_id="A", entry=0, release=4)]),
        dict(train_id="丙", blocks=[dict(block_id="A", entry=0, release=6),
                                    dict(block_id="B", entry="1.5", release=10)])])


def cell(value):
    return re.sub(r"[^\w\u0080-\U0010ffff ]", lambda m: f"&#{ord(m[0])};", value)


def block_list(ids):
    # Keep the JSON readable inside a Markdown code span and a table cell.
    payload = json.dumps(ids, ensure_ascii=False)
    payload = payload.replace("|", r"\u007c").replace("`", r"\u0060")
    return f"`{payload}`"


def render_markdown(r):
    reason = {"OK": "尚有余量", "WARNING": "恰好占满", "CRITICAL": "超出研究时长"}
    lines = [f"# {TITLE}", "", NOTICE, "", f"间隔及占用判定均为{POLICY}。",
             "", f"研究时长 {r['study_span']} 分钟，最小间隔 {r['separation']} 分钟。",
             f"末次释放 {r['last_release']} 分钟，末次释放区段 {block_list(r['last_blocks'])}。",
             f"占用比 {r['occupancy_ratio']}，**{r['status']}**（{reason[r['status']]}）。",
             "", "## 压缩运行图（分钟）", "", "|列车|发车|约束区段|区段|进入|释放|",
             "|---|---:|---|---|---:|---:|"]
    for train in r["schedule"]:
        binding = block_list(train["binding_blocks"])
        for b in train["blocks"]:
            lines.append(f"|{cell(train['train_id'])}|{train['start']}|{binding}|"
                         f"{cell(b['block_id'])}|{b['entry']}|{b['release']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="脱敏演示")
    group.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="超出研究时长时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        result = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(result))
    return 2 if args.strict_exit and result["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
