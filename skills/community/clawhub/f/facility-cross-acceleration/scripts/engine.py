#!/usr/bin/env python3
"""债务交叉加速触发核算。"""

import argparse
import json
import re
import sys
from collections import defaultdict
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "债务交叉加速触发核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作情景核算辅助工具，不构成最终审计结论或加速到期认定。"
ZERO = Decimal("0")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    if "e" in token or "E" in token or len(token) > 128:
        raise ValueError("禁止科学计数法或过长数值")
    return Decimal(token)


def reject_constant(token):
    raise ValueError("禁止非有限数值")


def load_json(raw):
    return json.loads(raw, parse_float=parse_number, parse_int=parse_number,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)


def amount(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{field} 必须为十进制数")
    if isinstance(value, Decimal):
        if not value.is_finite() or not -126 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{field} 数值无效")
        token = format(value, "f")
    else:
        token = str(value)
    if len(token) > 128 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError(f"{field} 数值格式无效")
    n = Decimal(token)
    if n < ZERO:
        raise ValueError(f"{field} 不能为负数")
    return n if n else ZERO


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.\-一-鿿]{1,64}", value):
        raise ValueError("标识符无效")
    return value


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象字段应为 {names}")


def array(value, field):
    if not isinstance(value, list):
        raise ValueError(f"{field} 必须为数组")
    return value


def money(n):
    return format(n.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    fields(data, "facilities")
    rows = array(data["facilities"], "facilities")
    if not rows:
        raise ValueError("facilities 不能为空")
    principal = {}
    rounds = {}
    for row in rows:
        fields(row, "id principal initially_accelerated groups")
        fid = identifier(row["id"])
        if fid in principal:
            raise ValueError("债务 ID 重复")
        principal[fid] = amount(row["principal"], "principal")
        if type(row["initially_accelerated"]) is not bool:
            raise ValueError("initially_accelerated 须为布尔值")
        if row["initially_accelerated"]:
            rounds[fid] = 0

    thresholds = {}
    watchers = defaultdict(list)
    for row in rows:
        fid = row["id"]
        for group in array(row["groups"], "groups"):
            fields(group, "id peers threshold")
            key = (fid, identifier(group["id"]))
            if key in thresholds:
                raise ValueError("同一债务内触发组 ID 重复")
            limit = amount(group["threshold"], "threshold")
            if not limit:
                raise ValueError("触发阈值必须为正")
            thresholds[key] = limit
            peers = {identifier(p) for p in array(group["peers"], "peers")}
            if not peers or peers.difference(principal):
                raise ValueError("关联债务列表为空或存在未知 ID")
            for peer in peers - {fid}:
                watchers[peer].append(key)

    with localcontext() as ctx:
        # 最多 128 位整数与 126 位小数并存，另留累加进位。
        ctx.prec = 260 + len(str(len(rows)))
        ctx.rounding = ROUND_HALF_UP
        sums = dict.fromkeys(thresholds, ZERO)
        hits = defaultdict(list)
        frontier = set(rounds)
        wave = 0
        newly = ZERO
        while frontier:
            # 本轮所有贡献入账后才提交下一轮，已触发组保留判定时的快照。
            following = set()
            for peer in frontier:
                for key in watchers[peer]:
                    fid, gid = key
                    if fid in rounds:
                        continue
                    before = sums[key]
                    sums[key] += principal[peer]
                    if before < thresholds[key] <= sums[key]:
                        hits[fid].append(gid)
                        following.add(fid)
            wave += 1
            for fid in following:
                rounds[fid] = wave
                newly += principal[fid]
            frontier = following

        results = []
        for fid, value in principal.items():
            triggered = bool(rounds.get(fid))
            results.append(dict(id=fid, principal=money(value), trigger_round=rounds.get(fid),
                                trigger_groups=sorted(hits.get(fid, [])),
                                newly_callable_principal=money(value if triggered else ZERO)))
        groups = [dict(facility_id=fid, id=gid, threshold=money(limit),
                       accelerated_principal=None if rounds.get(fid) == 0 else money(sums[fid, gid]))
                  for (fid, gid), limit in thresholds.items()]
        return dict(policy=POLICY, disclaimer=NOTICE, level="CRITICAL" if hits else "WARNING"
                    if thresholds else "OK", newly_callable_principal=money(newly),
                    facilities=results, groups=groups)


def build_demo_data():
    return {"facilities": [
        dict(id="甲", principal="800000", initially_accelerated=True, groups=[]),
        dict(id="乙", principal="300000.005", initially_accelerated=False, groups=[
            dict(id="关联组", peers=["甲", "甲", "乙"], threshold=800000)]),
        dict(id="丙", principal=500000, initially_accelerated=False, groups=[
            dict(id="合计组", peers=["甲", "乙"], threshold=1000000)]),
        dict(id="丁", principal=200000, initially_accelerated=False, groups=[
            dict(id="观察组", peers=["丙"], threshold=600000)])]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "", f"阈值均为{report['policy']}。",
             f"风险等级 **{report['level']}**，新增可要求偿还本金合计 **{report['newly_callable_principal']} 元**。",
             "", "## 债务明细（元）", "", "第 0 轮为初始加速，破折号表示未触发或不适用。",
             "", "|债务|本金|触发轮次|命中组|新增可要求偿还本金|", "|---|---:|---:|---|---:|"]
    for row in report["facilities"]:
        wave = row["trigger_round"]
        lines.append(f"|{row['id']}|{row['principal']}|{wave if wave is not None else '—'}|"
                     f"{'、'.join(row['trigger_groups']) or '—'}|{row['newly_callable_principal']}|")
    lines += ["", "## 触发判定或收敛时的组明细（元）", "", "按原值比较，展示金额四舍五入。",
              "", "|债务|组|关联加速本金|拟议阈值|", "|---|---|---:|---:|"]
    for group in report["groups"]:
        lines.append(f"|{group['facility_id']}|{group['id']}|"
                     f"{group['accelerated_principal'] or '—'}|{group['threshold']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="新增触发时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
