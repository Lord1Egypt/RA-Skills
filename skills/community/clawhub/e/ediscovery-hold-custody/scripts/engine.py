#!/usr/bin/env python3
"""离线核验保全范围、采集覆盖及整批证据移交。"""

import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "诉讼保全与证据移交核验"
POLICY = "全部核验规则及阈值均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作离线辅助工具，非最终审计或法律意见，须由专业人员复核。"
ZERO = D("0")
DAY = timedelta(days=1)


def fields(row, required, optional=""):
    keys = set(required.split())
    if not isinstance(row, dict) or not keys <= row.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def rows(obj, key):
    items = obj[key]
    if not isinstance(items, list):
        raise ValueError(f"{key} 必须为数组")
    return items


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]{1,64}", value):
        raise ValueError("标识符无效")
    return value


def unique_id(row, seen):
    key = identifier(row["id"])
    if key in seen:
        raise ValueError(f"重复 ID {key}")
    seen.add(key)
    return key


def plain_number(token):
    if "e" in token.lower() or not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,6})?", token):
        raise ValueError("须使用普通十进制数，整数最多30位，小数最多6位")
    return D(token)


def volume(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("证据量须为十进制数")
    n = plain_number(str(value))
    if n < ZERO:
        raise ValueError("证据量不能为负")
    return n if n else ZERO


def fmt(n):
    return format(n.normalize(), "f") if n else "0"


def parse_time(value, day=False):
    pattern = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
    if not day:
        pattern += r"T[0-9]{2}:[0-9]{2}:[0-9]{2}Z"
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError("日期或 UTC 时间格式错误")
    return date.fromisoformat(value) if day else datetime.fromisoformat(value[:-1])


def interval(row):
    start, end = (parse_time(row[k], True) for k in ("start", "end"))
    if start > end:
        raise ValueError("日期范围倒置")
    return start, end


def gaps(start, end, spans):
    cursor = start
    for left, right in sorted(spans):
        if left > cursor:
            yield [cursor.isoformat(), (left - DAY).isoformat()]
        if right == end:
            return
        cursor = max(cursor, right + DAY)
    yield [cursor.isoformat(), end.isoformat()]


def check_batch(batch, owner, start, end, opened, seen, alert):
    fields(batch, "id start end collected_at mb handoffs")
    bid = unique_id(batch, seen)
    left, right = interval(batch)
    previous = parse_time(batch["collected_at"])
    if not start <= left <= right <= end or previous < opened or previous.date() < right:
        raise ValueError(f"{bid} 采集范围或采集时间无效")
    initial = volume(batch["mb"])
    last = tracked = initial
    events = rows(batch, "handoffs")
    if initial == ZERO and events:
        raise ValueError("空批次不能移交")
    if initial and not events:
        alert("WARNING", "NO_HANDOFF", bid, "未见移交记录，待核实是否仍由原保管人持有")
        tracked = ZERO
    for event in events:
        fields(event, "id at sender receiver sender_signed receiver_signed mb")
        eid = unique_id(event, seen)
        at = parse_time(event["at"])
        sender, receiver = identifier(event["sender"]), identifier(event["receiver"])
        if at < previous or sender == receiver:
            raise ValueError(f"{eid} 时间倒序或自移交")
        signatures = (event["sender_signed"], event["receiver_signed"])
        if any(type(flag) is not bool for flag in signatures):
            raise ValueError("签署状态必须是布尔值")
        current = volume(event["mb"])
        if sender != owner:
            alert("CRITICAL", "BROKEN_CHAIN", eid, f"应由 {owner} 移出，记录为 {sender}")
            tracked = ZERO
        if not all(signatures):
            alert("CRITICAL", "UNSIGNED", eid, "缺少移交方或接收方签署")
            tracked = ZERO
        if current != last:
            alert("CRITICAL", "VOLUME_CONFLICT", eid, f"上笔 {fmt(last)} MB，本笔 {fmt(current)} MB")
        tracked = min(tracked, current)
        previous, owner, last = at, receiver, current
    result = dict(id=bid, collected_mb=fmt(initial), tracked_mb=fmt(tracked),
                  unaccounted_mb=fmt(initial - tracked), last_holder=owner)
    return (left, right), initial, tracked, result


def check_hold(hold, seen, alerts):
    fields(hold, "id custodian repository start end opened_at release_after expected_mb collections",
           "released_at")
    hid = unique_id(hold, seen)
    owner = identifier(hold["custodian"])
    repo = identifier(hold["repository"])
    start, end = interval(hold)
    opened, allowed = (parse_time(hold[k]) for k in ("opened_at", "release_after"))
    if allowed < opened or allowed.date() < end:
        raise ValueError(f"{hid} 最早解除时间无效")

    def alert(level, code, ref, message):
        alerts.append(dict(level=level, code=code, hold_id=hid, ref=ref, message=message))

    active = "released_at" not in hold
    if not active:
        released = parse_time(hold["released_at"])
        if released < opened:
            raise ValueError(f"{hid} 解除早于启动")
        if released < allowed:
            alert("CRITICAL", "EARLY_RELEASE", hid, f"解除 {hold['released_at']} 早于 {hold['release_after']}")

    expected = volume(hold["expected_mb"])
    spans, batches = [], []
    collected = tracked = ZERO
    for batch in rows(hold, "collections"):
        span, amount, verified, result = check_batch(batch, owner, start, end, opened, seen, alert)
        spans.append(span)
        batches.append(result)
        collected += amount
        tracked += verified
    missing = list(gaps(start, end, spans))
    if missing:
        alert("CRITICAL", "DATE_GAP", hid, "采集日期未覆盖保全范围")
    if collected != expected:
        alert("CRITICAL", "COLLECTION_CONFLICT", hid, f"预期 {fmt(expected)} MB，采集 {fmt(collected)} MB")
    # 未采集部分与已采集但未连续签收部分互斥，超采不得冲抵后者。
    deficit = max(ZERO, expected - collected)
    loss = deficit + (collected - tracked)
    pct = None
    if expected:
        pct = fmt((collected * D("100") / expected).quantize(D("0.01"), rounding=ROUND_HALF_UP))
    result = dict(id=hid, active=active, custodian=owner, repository=repo,
                  start=hold["start"], end=hold["end"], gaps=missing, batches=batches,
                  expected_mb=fmt(expected), collected_mb=fmt(collected), collected_pct=pct,
                  uncollected_mb=fmt(deficit), tracked_mb=fmt(tracked), unaccounted_mb=fmt(loss))
    return result, loss


def calculate(data):
    fields(data, "holds")
    if not rows(data, "holds"):
        raise ValueError("holds 不能为空")
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        total = ZERO
        seen, holds, alerts = set(), [], []
        for hold in data["holds"]:
            result, loss = check_hold(hold, seen, alerts)
            holds.append(result)
            total += loss
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, holds=holds,
                    unaccounted_mb=fmt(total), alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             f"未核清合计 **{report['unaccounted_mb']} MB**（含未采集及未连续签收部分）。"]
    for h in report["holds"]:
        status = "生效中" if h["active"] else "已解除"
        gap_text = "、".join(" 至 ".join(pair) for pair in h["gaps"]) or "无"
        ratio = "不适用" if h["collected_pct"] is None else h["collected_pct"] + "%"
        lines += ["", f"## {h['id']}（{status}）", "",
                  f"保管人 {h['custodian']}，存储库 {h['repository']}，{h['start']} 至 {h['end']}。",
                  "", f"日期缺口：{gap_text}。", "",
                  f"预期 {h['expected_mb']} MB，已采集 {h['collected_mb']} MB（{ratio}），"
                  f"未采集 {h['uncollected_mb']} MB，连续签收 {h['tracked_mb']} MB，"
                  f"未核清 {h['unaccounted_mb']} MB。", "",
                  "|批次|记录末位持有人|采集 MB|连续签收 MB|未核清 MB|", "|---|---|---:|---:|---:|"]
        for b in h["batches"]:
            lines.append(f"|{b['id']}|{b['last_holder']}|{b['collected_mb']}|"
                         f"{b['tracked_mb']}|{b['unaccounted_mb']}|")
    lines += ["", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} [{a['hold_id']} / {a['ref']}] {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def demo():
    def hold(key):
        batch = dict(id="B"+key, start="2026-01-01", end="2026-01-03",
                     collected_at="2026-01-05T08:00:00Z", mb="64", handoffs=[])
        return dict(id="H"+key, custodian="C"+key, repository="R"+key,
                    start=batch["start"], end=batch["end"], opened_at="2026-01-04T00:00:00Z",
                    release_after="2026-02-01T00:00:00Z", expected_mb="64", collections=[batch])

    good, short, pending = map(hold, "ABC")
    for row, amount in ((good, "64"), (short, "50")):
        batch = row["collections"][0]
        batch["handoffs"].append(dict(id="T"+row["id"], at="2026-01-06T00:00:00Z",
                                      sender=row["custodian"], receiver="Vault",
                                      sender_signed=True, receiver_signed=True, mb=amount))
    short["released_at"] = "2026-01-07T00:00:00Z"
    short["collections"][0]["end"] = "2026-01-02"
    return dict(holds=[good, short, pending])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_json(raw):
    return json.loads(raw, parse_float=plain_number, parse_int=plain_number,
                      parse_constant=plain_number, object_pairs_hook=unique_object)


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
        data = demo() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
