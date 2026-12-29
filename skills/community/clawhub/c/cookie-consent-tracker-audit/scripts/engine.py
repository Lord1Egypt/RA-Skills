#!/usr/bin/env python3
"""网站与 App 同意状态及追踪清单离线预检。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "网站/App Cookie 同意横幅、第三方追踪脚本清单与 GDPR/个保法前置未授权投递审计器"
NOTICE = "仅供 GDPR/ePrivacy/个保法隐私运营辅助预检，不构成正式法律意见或最终审计结论。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
FLAGS = ("reject_all", "equal_prominence", "prechecked_nonessential")
IDENTITY = {"kind", "domain", "name"}
LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
TOKEN = r"[A-Za-z0-9_.:-]{1,128}"


class BannerConflict(ValueError):
    """横幅字段各自有效，但组合矛盾。"""


def quantity(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值必须为十进制数")
    raw = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,18})?", raw):
        raise ValueError("数值格式或位数无效")
    n = D(raw)
    if n < 0:
        raise ValueError("数值不能为负")
    return n or D(0)


def plain(n):
    return format(n.normalize(), "f")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_manifest(raw):
    return json.loads(raw, parse_int=quantity, parse_float=quantity,
                      parse_constant=quantity, object_pairs_hook=unique_object)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("对象字段缺失或多余，必填 " + ", ".join(sorted(required)))


def string(value, field):
    if not isinstance(value, str) or not value or any(
        ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
        or 0xd800 <= ord(c) <= 0xdfff for c in value
    ):
        raise ValueError(f"{field} 字符串无效")
    return value


def token(row, field):
    value = string(row[field], field)
    if not re.fullmatch(TOKEN, value):
        raise ValueError(f"{field} 标识无效")
    return value


def identity(row):
    kind = row["kind"]
    if kind not in ("cookie", "localStorage", "beacon", "sdk"):
        raise ValueError("kind 无效")
    domain = string(row["domain"], "domain")
    if len(domain) > 253 or not re.fullmatch(rf"{LABEL}(?:\.{LABEL})+", domain):
        raise ValueError("domain 须为完整 ASCII 域名")
    if domain.split(".")[-1].isdigit():
        raise ValueError("域名末段不能为纯数字")
    return kind, domain.lower(), token(row, "name")


def audit(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return _audit(data)


def _audit(data):
    fields(data, {"banner", "inventory", "events"}, {"ttl_cap_days"})
    cap = quantity(data.get("ttl_cap_days", "395"))
    if not cap:
        raise ValueError("ttl_cap_days 必须为正")
    banner = data["banner"]
    fields(banner, set(FLAGS))
    if any(type(banner[k]) is not bool for k in FLAGS):
        raise ValueError("横幅选项须为布尔值")
    if not isinstance(data["inventory"], list) or not isinstance(data["events"], list) or not data["events"]:
        raise ValueError("inventory 和 events 必须为数组，events 不得为空")
    declared = set()
    for row in data["inventory"]:
        fields(row, IDENTITY)
        key = identity(row)
        if key in declared:
            raise ValueError("披露清单重复")
        declared.add(key)

    alerts = []
    records = []
    seen = set()

    def alert(level, code, message, event_id=None):
        alerts.append(dict(level=level, code=code, message=message, event_id=event_id))

    if not banner["reject_all"]:
        alert("CRITICAL", "NO_REJECT_ALL", "横幅缺少全部拒绝入口")
    elif not banner["equal_prominence"]:
        alert("CRITICAL", "UNEQUAL_REJECT", "全部拒绝与全部接受未同等显著")
    if banner["prechecked_nonessential"]:
        alert("CRITICAL", "PRECHECKED", "非必要选项已预勾选")

    previous = None
    for row in data["events"]:
        required = IDENTITY | {"id", "purpose", "consent_state"}
        fields(row, required, {"ttl_days", "elapsed_ms"})
        eid = token(row, "id")
        if eid in seen:
            raise ValueError("事件 id 重复")
        seen.add(eid)
        kind, domain, name = key = identity(row)
        purpose, state = row["purpose"], row["consent_state"]
        if purpose not in ("necessary", "advertising", "analytics", "cross_site", "functional", "other"):
            raise ValueError("purpose 无效")
        if state not in ("none", "granted", "denied"):
            raise ValueError("consent_state 无效")
        if ("ttl_days" in row) != (kind == "cookie"):
            raise ValueError("仅 cookie 必须提供 ttl_days")
        ttl = quantity(row["ttl_days"]) if kind == "cookie" else None
        if ("elapsed_ms" in row) != ("elapsed_ms" in data["events"][0]):
            raise ValueError("elapsed_ms 须全部提供或全部省略")
        elapsed = None
        if "elapsed_ms" in row:
            elapsed = quantity(row["elapsed_ms"])
            if elapsed != elapsed.to_integral_value() or (previous is not None and elapsed < previous):
                raise ValueError("elapsed_ms 必须为非递减整数")
            previous = elapsed
        records.append(dict(id=eid, kind=kind, domain=domain, name=name, purpose=purpose,
                            consent_state=state, declared=key in declared,
                            ttl_days=plain(ttl) if ttl is not None else None,
                            elapsed_ms=plain(elapsed) if elapsed is not None else None))
        if purpose != "necessary":
            if state == "none":
                alert("CRITICAL", "PRE_CONSENT", "同意前发生非必要投递", eid)
            elif state == "denied":
                alert("CRITICAL", "AFTER_DENIAL", "拒绝后发生非必要投递", eid)
        if ttl is not None and ttl > cap:
            alert("WARN", "TTL_EXCEEDED", f"Cookie 期限超过{POLICY}上限 {plain(cap)} 天", eid)
        if key not in declared:
            alert("WARN", "UNDECLARED", "披露清单缺少此类型、域名和名称组合", eid)

    # 完成输入校验后再判定冲突，避免掩盖清单或事件格式错误。
    if not banner["reject_all"] and banner["equal_prominence"]:
        raise BannerConflict("缺少全部拒绝按钮时不能声明同等显著")

    status = "CRITICAL" if any(a["level"] == "CRITICAL" for a in alerts) else ("WARN" if alerts else "CLEAN")
    return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, ttl_cap_days=plain(cap),
                status=status, banner=banner, events=records, alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"结果 **{report['status']}**　Cookie 上限 {report['ttl_cap_days']} 天（{POLICY}）",
             "", "## 横幅检查", ""]
    for flag, label in zip(FLAGS, ("全部拒绝", "同等显著", "非必要预勾选")):
        lines.append(f"- {label}　{'是' if report['banner'][flag] else '否'}")
    lines += ["", "## 风险提示", ""]
    for a in report["alerts"]:
        ref = f"`{a['event_id']}`" if a["event_id"] is not None else "横幅"
        lines.append(f"- **{a['level']}** {a['code']}　关联项 {ref}　{a['message']}")
    if not report["alerts"]:
        lines.append("未触发预检规则。")
    lines += ["", "## 投递与披露核对", "",
              "|事件|毫秒|类型|域名|名称|用途|同意状态|天数|已披露|", "|---|---:|---|---|---|---|---|---:|---|"]
    for r in report["events"]:
        lines.append(f"|`{r['id']}`|{r['elapsed_ms'] or '—'}|{r['kind']}|{r['domain']}|`{r['name']}`|"
                     f"{r['purpose']}|{r['consent_state']}|{r['ttl_days'] or '—'}|{'是' if r['declared'] else '否'}|")
    return "\n".join(lines)


def demo():
    session = dict(kind="cookie", domain="example.com", name="session")
    return dict(banner=dict(reject_all=True, equal_prominence=False, prechecked_nonessential=True),
                inventory=[session],
                events=[dict(session, id="A", purpose="necessary", consent_state="none", ttl_days=0),
                        dict(id="B", kind="beacon", domain="pixel.example.com", name="view",
                             purpose="cross_site", consent_state="none"),
                        dict(id="C", kind="cookie", domain="stats.example.com", name="visit",
                             purpose="analytics", consent_state="granted", ttl_days=396)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 清单")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险或横幅值冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else load_manifest(args.input.read_text(encoding="utf-8-sig"))
        report = audit(data)
    except BannerConflict as exc:
        print(f"[ERROR] 横幅值冲突，{exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
