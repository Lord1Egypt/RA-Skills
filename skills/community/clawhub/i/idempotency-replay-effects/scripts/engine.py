#!/usr/bin/env python3
"""离线核查幂等窗口与库存提交记录。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "分布式交易幂等与重复执行核查"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核查，须经专业复核，不构成最终审计结论。"
KEY = ("operation", "caller_scope", "token")
ZERO = D("0")
LIMIT = D("100000")
LABELS = {
    "FINGERPRINT_CONFLICT": "同窗请求指纹与首条不符",
    "REPEATED_COMMIT": "同窗重复提交",
    "IN_FLIGHT": "截止时仍在途",
    "EXPIRED_IN_FLIGHT": "窗口已过期，仍无完成记录",
    "LATE_COMMIT": "到期后提交，归原窗口",
}


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def raw_number(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,6})?", token):
        raise ValueError("仅支持普通十进制，整数最多30位，小数最多6位")
    return D(token)


def load_json(text):
    return json.loads(text, parse_float=raw_number, parse_int=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def number(value, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值类型错误")
    n = raw_number(str(value))
    if n < ZERO or (positive and not n):
        raise ValueError("时间须非负，有效期和移动量须为正")
    return n or ZERO


def fmt(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"字段须完整且仅包含 {names}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[\w.:-]{1,128}", value):
        raise ValueError("标识须为1至128个字母、数字、下划线、点、冒号或短横线")
    return value


def validate(data):
    fields(data, "as_of ttl attempts")
    cutoff = number(data["as_of"])
    ttl = number(data["ttl"], True)
    rows = data["attempts"]
    if not isinstance(rows, list) or not rows or D(len(rows)) > LIMIT:
        raise ValueError("attempts 需要1至100000条记录")
    seen = set()
    previous = ZERO
    attempts = []
    for row in rows:
        fields(row, "id operation caller_scope token fingerprint start end status movements")
        for key in (*KEY, "id", "fingerprint"):
            identifier(row[key])
        if row["id"] in seen:
            raise ValueError("尝试 id 重复")
        seen.add(row["id"])
        start = number(row["start"])
        if not previous <= start <= cutoff:
            raise ValueError("start 须全局非递减且不超过截止时间")
        previous = start
        status = row["status"]
        if status not in ("COMMITTED", "FAILED", "IN_FLIGHT"):
            raise ValueError("未知状态")
        end = None if row["end"] is None else number(row["end"])
        if (status == "IN_FLIGHT") != (end is None):
            raise ValueError("状态与完成时间不符")
        if end is not None and not start <= end <= cutoff:
            raise ValueError("完成时间超出范围")
        moves = row["movements"]
        if not isinstance(moves, list) or (moves and status != "COMMITTED"):
            raise ValueError("仅实际提交可含移动明细，movements 须为数组")
        quantities = {}
        for move in moves:
            fields(move, "item quantity")
            item = identifier(move["item"])
            if item in quantities:
                raise ValueError("同次提交的物料须预先合并")
            quantities[item] = number(move["quantity"], True)
        attempts.append(dict(row, start=start, end=end, movements=quantities))
    return cutoff, ttl, attempts


def calculate(data):
    with localcontext() as ctx:
        # 30 位整数、6 位小数，最多十万次同物料累加，保留全部有效位。
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        cutoff, ttl, attempts = validate(data)
        return replay(cutoff, ttl, attempts)


def replay(cutoff, ttl, attempts):
    active = {}
    windows = []
    events = []
    for row in attempts:
        key = tuple(row[k] for k in KEY)
        if key not in active or row["start"] >= active[key][0]:
            expiry = row["start"] + ttl
            window = dict(zip(KEY, key))
            window.update(anchor=row["id"], fingerprint=row["fingerprint"],
                          start=fmt(row["start"]), expires=fmt(expiry),
                          first_commit=None, attempts=[])
            active[key] = expiry, window
            windows.append(window)
        expiry, window = active[key]
        window["attempts"].append(row["id"])
        # 同刻按输入顺序，单条先检查指纹再处理完成。
        events.append((row["start"], "start", window, expiry, row))
        if row["end"] is not None:
            events.append((row["end"], "end", window, expiry, row))
        else:
            events.append((cutoff, "pending", window, expiry, row))

    alerts = []
    excess = {}
    pending = []
    repeats = ZERO

    def alert(level, code, at, window, row):
        alerts.append(dict(level=level, code=code, at=fmt(at), anchor=window["anchor"],
                           id=row["id"], fingerprint=row["fingerprint"]))

    for at, event, window, expiry, row in sorted(events, key=lambda e: e[0]):
        if event == "start":
            if row["fingerprint"] != window["fingerprint"]:
                alert("CRITICAL", "FINGERPRINT_CONFLICT", at, window, row)
        elif event == "pending":
            pending.append(row["id"])
            code = "EXPIRED_IN_FLIGHT" if at >= expiry else "IN_FLIGHT"
            alert("WARNING", code, at, window, row)
        elif row["status"] == "COMMITTED":
            if at >= expiry:
                alert("WARNING", "LATE_COMMIT", at, window, row)
            if window["first_commit"] is None:
                window["first_commit"] = row["id"]
                continue
            repeats += D("1")
            alert("CRITICAL", "REPEATED_COMMIT", at, window, row)
            for item, qty in row["movements"].items():
                excess[item] = excess.get(item, ZERO) + qty

    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, as_of=fmt(cutoff),
                ttl=fmt(ttl), windows=windows, in_flight=pending,
                repeated_commits=fmt(repeats),
                excess_by_item={k: fmt(v) for k, v in sorted(excess.items())},
                alerts=alerts)


def build_demo_data():
    def attempt(uid, start, end, fp, qty=None):
        return dict(id=uid, operation="出库", caller_scope="域甲", token="T",
                    fingerprint=fp, start=start, end=end,
                    status="IN_FLIGHT" if end is None else "COMMITTED",
                    movements=[] if qty is None else [dict(item="物料甲", quantity=qty)])

    return dict(as_of=12, ttl=10, attempts=[
        attempt("A", 0, 8, "F1", "2.5"), attempt("B", 1, 3, "F1", "2.5"),
        attempt("C", 4, None, "F2"), attempt("D", 10, 11, "F3", 1)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"规则及有效期均为{POLICY}。{NOTICE}", "",
             f"截止 {r['as_of']} 秒，有效期 {r['ttl']} 秒，重复提交 {r['repeated_commits']} 次。",
             "", "## 幂等窗口", "", "|操作|调用域|令牌|起止秒（右开）|首指纹|尝试|首提交|",
             "|---|---|---|---|---|---|---|"]
    for w in r["windows"]:
        ids = "、".join(f'`{i}`' for i in w["attempts"])
        first = w["first_commit"]
        first_cell = "（未提交）" if first is None else f"`{first}`"
        lines.append(f"|`{w['operation']}`|`{w['caller_scope']}`|`{w['token']}`|"
                     f"{w['start']} 至 {w['expires']}|`{w['fingerprint']}`|{ids}|{first_cell}|")
    lines += ["", "## 超额库存移动量", ""]
    lines.extend(f"- `{k}`　{v}" for k, v in r["excess_by_item"].items())
    if not r["excess_by_item"]:
        lines.append("无超额移动。")
    lines += ["", "## 核查提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['at']} 秒，窗口 `{a['anchor']}`，"
                     f"尝试 `{a['id']}`，指纹 `{a['fingerprint']}`，{LABELS[a['code']]}。")
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="离线 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(
        a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
