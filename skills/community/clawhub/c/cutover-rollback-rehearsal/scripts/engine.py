#!/usr/bin/env python3
"""系统切换回退窗口核验，全部时刻使用同一原点的分钟数。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "系统切换回退窗口核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为离线辅助工具，不构成最终审计结论，须经专业人员复核。"
TICK = Decimal("0.001")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("时刻和耗时必须为十进制数")
    token = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,3})?", token):
        raise ValueError("分钟数格式错误，整数最多24位，小数最多3位")
    n = Decimal(token)
    if n < 0:
        raise ValueError("分钟数不得为负")
    return n.copy_abs()


def display(n):
    rounded = n.quantize(TICK, rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象须且仅须包含 {names}")


def events(data, key, seen):
    rows = data[key]
    if not isinstance(rows, list) or (key == "checkpoints" and not rows):
        raise ValueError(f"{key} 须为数组且检查点不能为空")
    previous = None
    for row in rows:
        fields(row, "id at" if key == "actions" else "id at restore validate")
        name = row["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", name):
            raise ValueError("事件 ID 格式错误")
        if name in seen:
            raise ValueError("事件 ID 重复")
        seen.add(name)
        at = number(row["at"])
        if previous is not None and at < previous:
            raise ValueError(f"{key} 时刻逆序")
        previous = at
        yield row, at


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "start reopen actions checkpoints")
    start, reopen = number(data["start"]), number(data["reopen"])
    if start >= reopen:
        raise ValueError("开窗时刻必须早于恢复开放时刻")
    seen = set()
    alerts = []
    actions = []
    checks = []

    def alert(name, code, message, level="CRITICAL"):
        alerts.append(dict(id=name, level=level, code=code, message=message))

    def in_window(name, at):
        if start <= at < reopen:
            return True
        alert(name, "OUTSIDE_WINDOW", "事件不在停机窗口内")
        return False

    cutoff = None
    for row, at in events(data, "actions", seen):
        name = row["id"]
        if cutoff is None:
            cutoff = at - TICK
        actions.append(dict(id=name, at=display(at), in_window=in_window(name, at)))

    for row, at in events(data, "checkpoints", seen):
        name = row["id"]
        inside = in_window(name, at)
        restore, validate = number(row["restore"]), number(row["validate"])
        if not restore or not validate:
            raise ValueError("恢复和验证耗时均须为正")
        validation_start = reopen - validate
        restore_start = validation_start - restore
        limit = restore_start if cutoff is None else min(restore_start, cutoff)
        if limit < start:
            alert(name, "NO_SAFE_SLOT", "窗口内无可用中止时刻")
        if at > restore_start:
            alert(name, "REOPEN_OVERRUN", "此时回退将超过恢复开放时刻")
        if cutoff is not None and at > cutoff:
            alert(name, "IRREVERSIBLE", "已到达或越过首个不可逆动作")
        if inside and at == limit:
            alert(name, "NO_SLACK", "已到最迟安全中止时刻", "WARNING")
        checks.append(dict(
            id=name, at=display(at), in_window=inside, restore=display(restore),
            validate=display(validate), latest_validation_start=display(validation_start),
            latest_restore_start=display(restore_start),
            last_safe_abort=display(limit) if limit >= start else None,
            slack=display(limit - at), projected_reopen=display(at + restore + validate),
            safe=inside and at <= limit))

    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, start=display(start),
                reopen=display(reopen), tick=display(TICK), actions=actions,
                checkpoints=checks, alerts=alerts)


def demo():
    return dict(start=0, reopen=120, actions=[dict(id="提交写入", at=95)],
                checkpoints=[dict(id="快照校核", at=20, restore=30, validate=10),
                             dict(id="数据比对", at=80, restore=30, validate=10),
                             dict(id="业务探测", at=96, restore=25, validate=10)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"全部规则与阈值均为{POLICY}。",
             f"停机窗口 [{r['start']}, {r['reopen']})，单位为分钟，刻度 {r['tick']}。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** `{a['id']}` {a['code']}　{a['message']}"
                 for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines.extend(["", "## 不可逆动作", ""])
    for a in r["actions"]:
        lines.append(f"- `{a['id']}`　{a['at']}（{'窗口内' if a['in_window'] else '窗口外'}）")
    if not r["actions"]:
        lines.append("未列入不可逆动作。")
    lines.extend(["", "## 检查点倒排", "",
                  "|检查点|时刻|窗口内|恢复耗时|验证耗时|最迟恢复开始|最迟验证开始|最迟安全中止|余量|预计开放|可中止|",
                  "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|"])
    for c in r["checkpoints"]:
        lines.append(f"|`{c['id']}`|{c['at']}|{'是' if c['in_window'] else '否'}|"
                     f"{c['restore']}|{c['validate']}|{c['latest_restore_start']}|"
                     f"{c['latest_validation_start']}|{c['last_safe_abort'] or '无'}|"
                     f"{c['slack']}|{c['projected_reopen']}|{'是' if c['safe'] else '否'}|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def numeric_token(token):
    if "e" in token.lower():
        raise ValueError("禁止科学计数法")
    return number(token)


def decode(raw):
    return json.loads(raw, parse_float=numeric_token, parse_int=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="脱敏演练")
    group.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == Path("-") else args.input.read_bytes()
            data = decode(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())

