#!/usr/bin/env python3
"""离线核对特权账号清单及已结束的提权与破窗会话。"""
import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "特权账号管理（PAM）JIT 临时提权超时、应急破窗（Break-Glass）审计链与常驻特权体检器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本辅助工具仅核对所提供的脱敏记录，不构成最终审计结论。"
HIGH = ("ROOT", "DOMAIN_ADMIN", "DBA")
ZERO = D("0")
HOUR = D("3600")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段错误，必填 {required}，可选 {optional or '无'}")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError("十进制精度无效")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅接受普通十进制数，整数最多 30 位，小数最多 12 位")
    n = D(token)
    return n if n else ZERO


def parse_token(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token)


def decimal_text(n):
    return format(n.normalize(), "f") if n else "0"


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", value):
        raise ValueError("标识符须为 1 至 64 位 ASCII 字母数字或 _.-，首位为字母数字")
    return value


def evidence(value):
    if value is None or value == "":
        return None
    return identifier(value)


def flag(value):
    if type(value) is not bool:
        raise ValueError("标志必须是布尔值")
    return value


def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise ValueError("时间需要 UTC 格式 YYYY-MM-DDTHH:MM:SSZ")
    return datetime.fromisoformat(value[:-1])


def seconds(start, end):
    delta = end - start
    if delta.days < 0:
        raise ValueError("时间顺序错误")
    return D(delta.days) * D("86400") + D(delta.seconds)


def records(rows, seen):
    if not isinstance(rows, list):
        raise ValueError("清单与日志必须是数组")
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("记录必须为对象")
        key = identifier(row.get("id")).casefold()
        if key in seen:
            raise ValueError("记录 ID 重复")
        seen.add(key)
        yield row


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "total_privileged_roles accounts jit_sessions break_glass", "max_jit_hours rotation_hours")
    total = number(data["total_privileged_roles"])
    ttl = number(data.get("max_jit_hours", 4))
    rotation = number(data.get("rotation_hours", 24))
    if total <= ZERO or total != total.to_integral_value() or min(ttl, rotation) <= ZERO:
        raise ValueError("角色总数须为正整数，时限须为正数")
    alerts = []
    sessions = []
    accounts = set()
    seen = set()
    permanent = ZERO

    def alert(row, code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, id=row["id"], message=message))

    for row in records(data["accounts"], accounts):
        fields(row, "id role permanent_admin interactive jit_enabled terminated")
        role = row["role"]
        if role not in (*HIGH, "OTHER"):
            raise ValueError("角色须为 ROOT、DOMAIN_ADMIN、DBA 或 OTHER")
        standing = flag(row["permanent_admin"])
        interactive = flag(row["interactive"])
        jit = flag(row["jit_enabled"])
        if flag(row["terminated"]):
            alert(row, "ORPHAN", "离职人员仍持有特权账号")
        if standing:
            permanent += D("1")
            if interactive and role in HIGH and not jit:
                alert(row, "STANDING_INTERACTIVE", f"{role} 常驻交互权限未启用 JIT")
            else:
                alert(row, "STANDING_ADMIN", "存在常驻管理权限，请复核必要性", "WARNING")
    if not accounts or D(len(accounts)) > total:
        raise ValueError("账号清单不能为空，每个账号至少占一个角色分配名额")

    for kind, extra in (("jit_sessions", "approver ticket"),
                        ("break_glass", "auto_alert recorded rotated_at review_closed")):
        for row in records(data[kind], seen):
            fields(row, "id account_id requester start end", extra)
            account = identifier(row["account_id"])
            if account.casefold() not in accounts:
                raise ValueError("会话引用未知账号")
            requester = identifier(row["requester"])
            end = timestamp(row["end"])
            duration = seconds(timestamp(row["start"]), end)
            if not duration:
                raise ValueError("会话时长必须大于零")
            detail = dict(kind=kind, id=row["id"], account_id=account,
                          duration_seconds=decimal_text(duration), rotation_seconds=None)
            sessions.append(detail)
            if kind == "jit_sessions":
                approver = evidence(row.get("approver"))
                if not approver:
                    alert(row, "NO_APPROVER", "缺少同级审批人")
                elif approver.casefold() == requester.casefold():
                    alert(row, "SELF_APPROVAL", "申请人与审批人为同一标识")
                ticket = evidence(row.get("ticket"))
                if not ticket or not re.fullmatch(r"(?:CHG|INC)-[A-Za-z0-9][A-Za-z0-9_.-]*", ticket):
                    alert(row, "NO_TICKET", "缺少有效变更或事件工单关联")
                if duration > ttl * HOUR:
                    alert(row, "TTL_EXCEEDED", "JIT 会话超过授权时限")
            else:
                if not flag(row.get("auto_alert", False)):
                    alert(row, "NO_ALERT", "缺少自动安全告警证据")
                if not flag(row.get("recorded", False)):
                    alert(row, "NO_RECORDING", "缺少会话录像")
                rotated = row.get("rotated_at")
                if rotated is None or rotated == "":
                    alert(row, "NO_ROTATION", "缺少使用后凭据轮换记录")
                else:
                    delay = seconds(end, timestamp(rotated))
                    detail["rotation_seconds"] = decimal_text(delay)
                    if delay > rotation * HOUR:
                        alert(row, "LATE_ROTATION", "使用后凭据轮换超时")
                if not flag(row.get("review_closed", False)):
                    alert(row, "OPEN_REVIEW", "缺少已关闭的事后复盘")

    ratio = (permanent / total).quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                max_jit_hours=decimal_text(ttl), rotation_hours=decimal_text(rotation),
                permanent_admin_accounts=int(permanent), total_privileged_roles=int(total),
                standing_admin_fraction=f"{int(permanent)}/{int(total)}",
                standing_admin_ratio=decimal_text(ratio), sessions=sessions, alerts=alerts)


def build_demo_data():
    base = dict(account_id="A1", requester="U1", start="2026-01-01T08:00:00Z",
                end="2026-01-01T12:00:00Z")
    return dict(total_privileged_roles=4, accounts=[
        dict(id="A1", role="DBA", permanent_admin=False, interactive=True, jit_enabled=True, terminated=False),
        dict(id="A2", role="ROOT", permanent_admin=True, interactive=True, jit_enabled=False, terminated=True),
        dict(id="A3", role="OTHER", permanent_admin=True, interactive=False, jit_enabled=False, terminated=False)],
        jit_sessions=[dict(base, id="J1", approver="U2", ticket="CHG-1"),
                      dict(base, id="J2", approver="U1", start="2026-01-01T07:59:59Z")],
        break_glass=[dict(base, id="B1", auto_alert=True, recorded=True,
                          rotated_at="2026-01-02T12:00:00Z", review_closed=True),
                     dict(base, id="B2", auto_alert=False, recorded=False, review_closed=False)])


def render_markdown(r):
    lines = [f"# {r['title']}", "", r["disclaimer"], "",
             f"时限（{r['policy']}）为 JIT {r['max_jit_hours']} 小时、破窗轮换 {r['rotation_hours']} 小时。", "",
             f"常驻管理员占比（账号数 / 角色分配总数）为 {r['standing_admin_fraction']}，"
             f"小数表示为 {r['standing_admin_ratio']}。", "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** `{a['id']}` `{a['code']}` {a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 会话明细", "", "|类型|会话|账号|时长（秒）|结束至轮换（秒）|", "|---|---|---|---:|---:|"]
    for s in r["sessions"]:
        label = "JIT" if s["kind"] == "jit_sessions" else "破窗"
        lines.append(f"|{label}|`{s['id']}`|`{s['account_id']}`|{s['duration_seconds']}|"
                     f"{s['rotation_seconds'] or '—'}|")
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
    parser.add_argument("--strict-exit", action="store_true", help="发现严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_int=parse_token, parse_float=parse_token, parse_constant=parse_token)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
