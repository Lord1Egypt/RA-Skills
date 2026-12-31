#!/usr/bin/env python3
"""多变量过程联合偏移监测。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "多变量过程联合偏移监测"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作过程监测辅助工具，不作为最终审核或放行依据。"
PARAMS = "mean_x mean_y a b c control_limit"


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, D) and value.is_finite():
        value = format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,64}(?:\.[0-9]{1,64})?", str(value)):
        raise ValueError(f"{key} 仅接受普通十进制，整数和小数部分各最多 64 位")
    n = D(value)
    return n or D(0)


def numeric_token(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    number(token, "JSON 数字")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=numeric_token,
                      parse_int=numeric_token, parse_constant=numeric_token,
                      object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"对象必须且只能包含 {keys}")


def sample_id(value):
    if (not isinstance(value, str) or not value or value != value.strip()
            or any(ord(ch) < 32 or 0x7f <= ord(ch) <= 0x9f
                   or ch in "\u2028\u2029" or 0xd800 <= ord(ch) <= 0xdfff
                   for ch in value)):
        raise ValueError("sample_id 必须是无首尾空白、无控制字符的非空文本")
    return value


def plain(n):
    s = format(n or D(0), "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded(n):
    return plain(n.quantize(D("0.000001"), rounding=ROUND_HALF_UP))


def calculate(data):
    with localcontext() as ctx:
        # 每项最多 64+64 位，三次式有效数字少于 390 位。
        # 另留足除法保护位，判定和排名始终直接用精确分子。
        ctx.prec = 1024
        ctx.rounding = ROUND_HALF_UP
        fields(data, PARAMS + " samples")
        mx, my, a, b, c, limit = (number(data[k], k) for k in PARAMS.split())
        det = a*b - c*c
        if a <= 0 or b <= 0 or det <= 0:
            raise ValueError("方差 a、b 和行列式 ab-c² 必须为正")
        if limit < 0:
            raise ValueError("control_limit 不得为负")
        samples = data["samples"]
        if not isinstance(samples, list) or not samples:
            raise ValueError("samples 必须为非空数组")
        rows, hits, seen = [], [], set()
        for item in samples:
            fields(item, "sample_id reading_x reading_y")
            sid = sample_id(item["sample_id"])
            if sid in seen:
                raise ValueError("sample_id 重复")
            seen.add(sid)
            x = number(item["reading_x"], "reading_x") - mx
            y = number(item["reading_y"], "reading_y") - my
            numerator = b*x*x - D(2)*c*x*y + a*y*y
            delta = numerator - limit*det
            if delta > 0:
                hits.append((-delta, sid))
            rows.append(dict(sample_id=sid, x=plain(x), y=plain(y),
                             t2=rounded(numerator / det),
                             excess=rounded(delta / det) if delta > 0 else "0",
                             level="CRITICAL" if delta > 0 else "OK"))
        return dict(policy=POLICY, disclaimer=NOTICE, control_limit=plain(limit),
                    determinant=plain(det), sample_count=len(rows), critical_count=len(hits),
                    results=rows, ranking=[sid for _, sid in sorted(hits)])


def demo():
    return dict(mean_x=50, mean_y=20, a=4, b=2, c=1, control_limit=7,
                samples=[dict(sample_id="S1", reading_x=51, reading_y=20),
                         dict(sample_id="S2", reading_x=56, reading_y=18),
                         dict(sample_id="S3", reading_x=42, reading_y=24)])


def render_markdown(report):
    ranks = {sid: i for i, sid in enumerate(report["ranking"], 1)}
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"控制限 {report['control_limit']}（{report['policy']}），行列式 {report['determinant']}。",
             f"共 {report['sample_count']} 个样本，严格超限 {report['critical_count']} 个。",
             "", "## 样本明细", "", "超限排名按未舍入的超限量降序计算，显示值最多保留六位小数（T²、超限量）。",
             "", "|样本 ID|中心化 x|中心化 y|T²|超限量|状态|超限排名|",
             "|---|---:|---:|---:|---:|---|---:|"]
    for row in report["results"]:
        sid = row["sample_id"]
        label = "".join(ch if ch.isalnum() or ch == " " else f"&#{ord(ch)};" for ch in sid)
        lines.append(f"|{label}|{row['x']}|{row['y']}|{row['t2']}|{row['excess']}|"
                     f"{row['level']}|{ranks.get(sid, '—')}|")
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
    parser.add_argument("--strict-exit", action="store_true", help="超限时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(demo() if args.demo else load_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["critical_count"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
