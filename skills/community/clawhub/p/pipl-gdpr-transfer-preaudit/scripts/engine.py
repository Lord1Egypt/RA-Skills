#!/usr/bin/env python3
"""个人数据流及出境路径辅助预审。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "个保法（PIPL）/ GDPR 个人数据流映射、敏感级别与跨境出境法定申报阈值预审器"
NOTICE = ("仅供隐私运营辅助预筛，不构成正式法律意见或最终审计结论。特殊豁免与适用法须人工复核。"
          "仅涉及成年人一般个人信息的出境流，即使无预警也不代表已核验同意记录。")
POLICY = "拟议 / PENDING_POLICY_PARAM"
LIMITS = dict(general_contract=D("100000"), general_assessment=D("1000000"),
              sensitive_assessment=D("10000"))
ROUTES = {"NO_EXPORT": "无出境", "EXEMPT": "按量免三项出境机制",
          "CONTRACT_OR_CERTIFICATION": "标准合同或认证",
          "CAC_ASSESSMENT": "须申报数据出境安全评估"}
FLAGS = "outbound important minors onward".split()
REQUIRED = set(FLAGS + "id source recipient general sensitive collected necessary".split())
CONTROLS = dict(basis="合法依据记录", transit="传输加密", at_rest="存储加密",
                pia="已完成的 PIA/DPIA 记录")
OPTIONAL = set(CONTROLS) | {"consent", "retention_days", "approved", "scc", "dpa",
                            "repeat_general", "repeat_sensitive", "under_14"}
DECIMAL_TOKEN = re.compile(r"-?(?:0|[1-9][0-9]{0,11})(?:\.0{1,12})?")


class ValueConflict(ValueError):
    """各字段单独有效，但取值相互矛盾，无法生成可靠报告。"""


def fields(obj, required, optional=frozenset()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required | optional:
        raise ValueError("对象字段缺失或多余")


def flag(value, key):
    if type(value) is not bool:
        raise ValueError(f"{key} 必须为布尔值")
    return value


def parse_decimal(token, key="JSON 数值"):
    # 在 Decimal 归一化之前校验原文，零值的指数也不能例外。
    if not DECIMAL_TOKEN.fullmatch(token):
        raise ValueError(f"{key} 格式无效")
    return D(token)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (D, int, str)):
        raise ValueError(f"{key} 必须为非负整数")
    n = parse_decimal(value, key) if isinstance(value, str) else D(value)
    if not n.is_finite() or not D(0) <= n <= D("999999999999") or n != n.to_integral_value():
        raise ValueError(f"{key} 须为至多十二位的非负整数")
    return n.copy_abs().quantize(D(1), rounding=ROUND_HALF_UP)


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def validate_flow(flow, seen):
    fields(flow, REQUIRED, OPTIONAL)
    for key in ("id", "source", "recipient"):
        token = flow[key]
        if not isinstance(token, str) or not re.fullmatch(r"[A-Z][A-Z0-9_-]{0,39}", token):
            raise ValueError(f"{key} 代号无效")
    fid = flow["id"]
    if fid in seen:
        raise ValueError("数据流 ID 重复")
    seen.add(fid)
    for key in sorted(set(FLAGS) | (flow.keys() & (set(CONTROLS) | {"consent", "approved", "under_14"}))):
        flag(flow[key], key)
    flow = flow.copy()
    for key in ("general", "sensitive", "collected", "necessary", "repeat_general", "repeat_sensitive"):
        flow[key] = number(flow.get(key, 0), key)
    if flow.get("retention_days") is not None:
        flow["retention_days"] = number(flow["retention_days"], "retention_days")
    for key in ("scc", "dpa"):
        if key in flow:
            agreement = flow[key]
            fields(agreement, {"start", "end"})
            flow[key] = day(agreement["start"]), day(agreement["end"])
    if not flow["collected"]:
        raise ValueError("采集字段数须为正")
    if not (flow["general"] or flow["sensitive"] or flow["important"]):
        raise ValueError("空数据流")
    if flow["minors"] and not flow["sensitive"] and "under_14" not in flow:
        raise ValueError("未成年人流的 sensitive 为零时须明确填报 under_14")
    return flow


def check_flow(flow, today, alerts):
    fid = flow["id"]
    g, s = flow["general"], flow["sensitive"]
    collected, necessary = flow["collected"], flow["necessary"]
    if necessary > collected:
        raise ValueConflict("必要字段数超过采集字段数")
    if flow["minors"] and not (g or s):
        raise ValueConflict("未成年人标记与人数冲突")
    if flow.get("under_14") and not flow["minors"]:
        raise ValueConflict("under_14 为 true 时 minors 须为 true")
    if flow.get("under_14") and not s:
        raise ValueConflict("不满十四周岁人员须计入 sensitive")

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(flow_id=fid, level=level, code=code, message=message))

    for key, label in CONTROLS.items():
        if not flow.get(key):
            alert(key.upper(), "缺少" + label)
    if (s or flow["minors"]) and not flow.get("consent"):
        alert("CONSENT", "缺少适用的单独同意或监护人同意记录")
    elif flow["outbound"] and g and flow.get("consent") is False:
        alert("CONSENT_REVIEW", "已填报 consent=false，请人工复核同意要求是否适用及留档情况", "WARNING")
    if not flow.get("retention_days"):
        alert("RETENTION", "未设正数保存期限")
    if flow["onward"] and not flow.get("approved"):
        alert("ONWARD", "再转移未经批准")
    for key in ("scc", "dpa"):
        if key in flow:
            start, end = flow[key]
            if start > end:
                raise ValueConflict(f"{key} 协议日期倒置")
            if today < start:
                alert(key.upper() + "_FUTURE", key.upper() + " 尚未生效")
            if today > end:
                alert(key.upper() + "_EXPIRED", key.upper() + " 已过期")
    if collected > necessary:
        alert("EXCESS", f"超出必要范围 {collected - necessary} 个字段", "WARNING")
    if flow["outbound"] and flow["important"]:
        alert("IMPORTANT", "重要数据出境，须复核安全评估申报")
    return dict(id=fid, source=flow["source"], recipient=flow["recipient"],
                outbound=flow["outbound"], general=str(g), sensitive=str(s),
                repeat_general=str(flow["repeat_general"]),
                repeat_sensitive=str(flow["repeat_sensitive"]),
                important=flow["important"], minors=flow["minors"],
                classification="敏感" if s else "一般" if g else "仅重要数据")


def annual_total(rows, category):
    total = D(0)
    for row in rows:
        count = D(row[category])
        repeated = D(row["repeat_" + category])
        if repeated > min(total, count) or (repeated and not row["outbound"]):
            raise ValueConflict("跨流重复人数与出境累计人数冲突")
        if row["outbound"]:
            total += count - repeated
    return total


def calculate(data):
    fields(data, {"as_of", "ciio", "flows"})
    today = day(data["as_of"])
    ciio = flag(data["ciio"], "ciio")
    if not isinstance(data["flows"], list) or not data["flows"]:
        raise ValueError("flows 须为非空数组")
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        alerts, seen = [], set()
        # 先校验整份清单，避免前一条流的冲突掩盖后续字段格式错误。
        flows = [validate_flow(f, seen) for f in data["flows"]]
        rows = [check_flow(f, today, alerts) for f in flows]
        exports = [r for r in rows if r["outbound"]]
        g = annual_total(rows, "general")
        s = annual_total(rows, "sensitive")

        def global_alert(code, message, level="CRITICAL"):
            alerts.append(dict(flow_id=None, level=level, code=code, message=message))

        if exports and ciio:
            global_alert("CIIO", "关键信息基础设施运营者出境，须复核安全评估申报")
        if g >= LIMITS["general_assessment"]:
            global_alert("GENERAL_LIMIT", "一般个人信息人数达到安全评估线")
        if s >= LIMITS["sensitive_assessment"]:
            global_alert("SENSITIVE_LIMIT", "敏感个人信息人数达到安全评估线")
        if not exports:
            route = "NO_EXPORT"
        elif (ciio or any(r["important"] for r in exports)
              or g >= LIMITS["general_assessment"] or s >= LIMITS["sensitive_assessment"]):
            route = "CAC_ASSESSMENT"
        elif g >= LIMITS["general_contract"] or s:
            route = "CONTRACT_OR_CERTIFICATION"
            global_alert("VERIFY_PATH", "核验标准合同或认证材料", "WARNING")
        else:
            route = "EXEMPT"
        return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY,
                    thresholds={k: str(v) for k, v in LIMITS.items()},
                    as_of=data["as_of"], ciio=ciio, general=str(g), sensitive=str(s),
                    route=route, flows=rows, alerts=alerts)


def render_markdown(r):
    def identifier(value):
        # 代号校验已排除反引号和竖线，行内代码可保留下划线。
        return f"`{value}`" if value is not None else "全局"

    t = r["thresholds"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"## 出境路径（{POLICY}）", "",
             f"当年 1 月 1 日至 {r['as_of']}，CIIO {'是' if r['ciio'] else '否'}。"
             f"一般 {r['general']} 人，敏感 {r['sensitive']} 人。**{ROUTES[r['route']]}**",
             "", f"一般合同线 {t['general_contract']} 人，安全评估线一般 "
             f"{t['general_assessment']} 人、敏感 {t['sensitive_assessment']} 人。",
             "", "## 数据流映射", "", "|代号|来源|接收方|出境|级别|一般人数|一般重复|敏感人数|敏感重复|未成年人|重要数据|",
             "|---|---|---|---|---|---:|---:|---:|---:|---|---|"]
    for row in r["flows"]:
        cells = [identifier(row[k]) for k in ("id", "source", "recipient")]
        cells.extend(row[k] for k in ("outbound", "classification", "general", "repeat_general",
                                      "sensitive", "repeat_sensitive", "minors", "important"))
        lines.append("|" + "|".join(("是" if v else "否") if type(v) is bool else v
                                    for v in cells) + "|")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {identifier(a['flow_id'])} · {a['code']}　{a['message']}"
                 for a in r["alerts"])
    if not r["alerts"]:
        lines.append("未触发预警。")
    return "\n".join(lines)


def build_demo_data():
    base = dict(id="SUPPORT", source="APP", recipient="SERVICE", outbound=True,
                general=95000, sensitive=0, important=False, minors=False, onward=False,
                collected=4, necessary=4, basis=True, transit=True, at_rest=True,
                pia=True, retention_days=30)
    return dict(as_of="2026-06-30", ciio=False, flows=[
        base, dict(base, id="ARCHIVE", recipient="STORAGE", general=5000, sensitive=10000,
                   minors=True, consent=False, onward=True, approved=False, collected=7,
                   pia=False, dpa=dict(start="2025-01-01", end="2026-06-29"))])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(_):
    raise ValueError("不允许非有限数值")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "命令参数无效，请使用 --help 查看用法。\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", action="append",
                        help="仅可指定一次。UTF-8 JSON 文件，仅单独的 - 表示标准输入，./- 表示文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险或数值、标记、日期冲突返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            if len(args.input) != 1:
                raise ValueError("--input 只能指定一次")
            path = args.input[0]
            # 先判断原始参数，Path 会将 ./- 归一化为 -。
            if path == "-":
                if sys.stdin is None:
                    raise ValueError("标准输入不可用")
                raw = sys.stdin.read()
            else:
                if any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f for c in path):
                    raise ValueError("输入路径含控制字符")
                raw = Path(path).read_text(encoding="utf-8-sig")
            data = json.loads(raw, parse_float=parse_decimal, parse_int=parse_decimal,
                              parse_constant=reject_constant,
                              object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException, OverflowError):
        print("输入读取失败或超出解析范围。", file=sys.stderr)
        return 1
    except ValueConflict as exc:
        print(f"取值冲突，{exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except ValueError as exc:
        print(f"输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    if sys.stdin is not None:
        sys.stdin.reconfigure(encoding="utf-8-sig", errors="strict")
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
