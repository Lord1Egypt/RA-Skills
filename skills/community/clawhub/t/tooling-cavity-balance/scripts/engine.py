"""多腔模具配套产量平衡。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "多腔模具配套产量平衡"
ONE = D("1")
ZERO = D("0")


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,64}(?:\.0+)?", token):
        raise ValueError("计数须为普通十进制整数，整数部分最多 64 位")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_data(source):
    return json.loads(source, parse_float=parse_number, parse_int=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def count(value, key, allow_zero=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为整数")
    n = parse_number(value) if isinstance(value, str) else D(value)
    if (not n.is_finite() or n.adjusted() >= 64 or n != n.to_integral_value()
            or n < (ZERO if allow_zero else ONE)):
        raise ValueError(f"{key} 超出允许的整数范围")
    return n.quantize(ONE, rounding=ROUND_HALF_UP) if n else ZERO


def fields(obj, expected):
    if not isinstance(obj, dict) or obj.keys() != set(expected.split()):
        raise ValueError(f"对象字段必须恰为 {expected}")


def calculate(data):
    with localcontext() as ctx:
        # 单项最多 64 位，需求乘积最多 128 位，实际产量受模次上限约束。
        ctx.prec = 132
        ctx.rounding = ROUND_HALF_UP
        return balance(data)


def balance(data):
    fields(data, "requested_kits shot_limit parts")
    target = count(data["requested_kits"], "requested_kits")
    limit = count(data["shot_limit"], "shot_limit", allow_zero=True)
    if not isinstance(data["parts"], list) or not data["parts"]:
        raise ValueError("parts 必须为非空数组")

    rows = []
    seen = set()
    for item in data["parts"]:
        fields(item, "part_id installed blocked pieces_per_kit")
        key = item["part_id"]
        if not isinstance(key, str) or not re.fullmatch(r"[\w.-]+", key):
            raise ValueError("part_id 仅允许字母、汉字、数字、下划线、点和短横线")
        if key in seen:
            raise ValueError("part_id 重复")
        seen.add(key)
        installed = count(item["installed"], "installed")
        blocked = count(item["blocked"], "blocked", allow_zero=True)
        per = count(item["pieces_per_kit"], "pieces_per_kit")
        active = installed - blocked
        if active <= ZERO:
            raise ValueError("封堵数必须小于安装腔数，每种零件均须有有效产能")
        needed = (target * per + active - ONE) // active
        rows.append(dict(part_id=key, installed=installed, blocked=blocked,
                         pieces_per_kit=per, active=active, required_shots=needed))

    minimum = max(row["required_shots"] for row in rows)
    shots = min(limit, minimum)
    for row in rows:
        row["produced"] = shots * row["active"]
    kits = min(row["produced"] // row["pieces_per_kit"] for row in rows)
    for row in rows:
        row["stranded"] = row["produced"] - kits * row["pieces_per_kit"]

    alerts = []
    if kits < target:
        alerts.append(dict(level="CRITICAL", code="KIT_SHORTFALL", message="模次上限不足以满足需求。"))
    if any(row["stranded"] for row in rows):
        alerts.append(dict(level="WARNING", code="STRANDED_PIECES", message="配齐全部可组套数后仍有余件。"))
    return dict(skill_id="489_tooling_cavity_balance", policy="拟议 / PENDING_POLICY_PARAM",
                disclaimer="仅作排产辅助工具，不作为最终审计或放行依据。",
                requested_kits=target, shot_limit=limit, minimum_shots=minimum,
                capped_shots=shots, complete_kits=kits, shortfall_kits=max(ZERO, target - kits),
                surplus_kits=max(ZERO, kits - target), parts=rows, alerts=alerts)


def build_demo_data():
    return dict(requested_kits=10, shot_limit=6, parts=[
        dict(part_id="壳体", installed=2, blocked=0, pieces_per_kit=1),
        dict(part_id="扣件", installed=4, blocked=1, pieces_per_kit=2),
    ])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"模次上限为{r['policy']}。",
             "", "## 配套结果", "",
             f"需求 {r['requested_kits']} 套，最低需要 {r['minimum_shots']} 模，"
             f"上限 {r['shot_limit']} 模，计划运行 {r['capped_shots']} 模。",
             f"可配 {r['complete_kits']} 套，缺口 {r['shortfall_kits']} 套，富余 {r['surplus_kits']} 套。",
             "", "## 零件明细", "",
             "|零件|安装腔数|封堵腔数|每套用量|有效腔数|所需模次|产量|余件|",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for row in r["parts"]:
        lines.append(f"|`{row['part_id']}`|{row['installed']}|{row['blocked']}|"
                     f"{row['pieces_per_kit']}|{row['active']}|{row['required_shots']}|"
                     f"{row['produced']}|{row['stranded']}|")
    lines.extend(["", "## 风险提示", ""])
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="运行脱敏演示")
    group.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="存在严重缺口时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_data(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=str, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
