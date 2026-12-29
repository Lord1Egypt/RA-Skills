#!/usr/bin/env python3
"""训练特征时点穿越排查。"""
import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "训练特征时点穿越排查"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作离线辅助排查，不构成最终审计结论，须由专业人员复核。"
MESSAGES = {
    "OBSERVED_LATE": "观测晚于预测截止",
    "PUBLISHED_LATE": "发布晚于预测截止",
    "HELD_OUT": "编码包含留出折成员，须重算",
    "IMMATURE": "编码成员标签在截止时尚未成熟",
    "SHORT_LEAD": "可用提前量不足",
}


class ValueConflict(ValueError):
    """Individually valid declarations disagree across records."""


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数")
    token = str(value)
    if "e" in token or "E" in token or not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", token):
        raise ValueError("仅接受普通十进制数")
    n = D(token)
    return n if n else D(0)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_float=number, parse_int=number, parse_constant=number,
                      object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def items(value, key):
    if not isinstance(value, list) or not value:
        raise ValueError(f"{key} 须为非空数组")
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff.-]{1,64}", value):
        raise ValueError("标识符格式无效")
    return value


def register(seen, value):
    key = identifier(value)
    if key in seen:
        raise ValueError(f"标识符重复 {key}")
    seen.add(key)
    return key


def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise ValueError("时间须为 UTC 整秒 YYYY-MM-DDTHH:MM:SSZ")
    datetime.fromisoformat(value[:-1])
    return value


def summary(total, bad):
    pct = (D(bad) * D(100) / D(total)).quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return dict(rows=total, contaminated_rows=bad, contaminated_pct=format(pct, "f"))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "rows", "labels min_lead_seconds")
    lead = number(data.get("min_lead_seconds", 0))
    if lead < 0 or lead != lead.to_integral_value():
        raise ValueError("min_lead_seconds 须为非负整数")
    labels = {}
    if "labels" in data:
        for label in items(data["labels"], "labels"):
            fields(label, "id fold mature_at")
            key = identifier(label["id"])
            if key in labels:
                raise ValueError("标签 ID 重复")
            labels[key] = identifier(label["fold"]), timestamp(label["mature_at"])

    rows = items(data["rows"], "rows")
    seen_rows, bad_rows = set(), set()
    groups, details = {}, []
    # Finish validating the input so malformed fields always take precedence.
    conflict = None
    for row in rows:
        fields(row, "id fold cutoff features")
        rid = register(seen_rows, row["id"])
        fold = identifier(row["fold"])
        if conflict is None and rid in labels and labels[rid][0] != fold:
            conflict = f"{rid} 的折声明冲突"
        cutoff = timestamp(row["cutoff"])
        seen_features = set()
        for feature in items(row["features"], "features"):
            fields(feature, "id observed_at published_at", "members")
            fid = register(seen_features, feature["id"])
            observed = timestamp(feature["observed_at"])
            published = timestamp(feature["published_at"])
            if observed > published:
                raise ValueError(f"{rid}/{fid} 发布早于观测")
            encoded = "members" in feature
            group = groups.setdefault(fid, dict(encoded=encoded, uses=[], bad=set()))
            if conflict is None and group["encoded"] != encoded:
                conflict = f"{fid} 编码类型不一致"
            alerts = []

            def alert(code, member=None):
                level = "WARN" if code == "SHORT_LEAD" else "CRITICAL"
                alerts.append(dict(level=level, code=code, member=member, message=MESSAGES[code]))

            if observed > cutoff:
                alert("OBSERVED_LATE")
            if published > cutoff:
                alert("PUBLISHED_LATE")
            ready = published
            blocked = False
            if encoded:
                members = set()
                for value in items(feature["members"], "members"):
                    mid = register(members, value)
                    if mid not in labels:
                        raise ValueError(f"缺少标签 {mid}")
                    source_fold, mature = labels[mid]
                    if source_fold == fold:
                        alert("HELD_OUT", mid)
                        blocked = True
                    if mature > cutoff:
                        alert("IMMATURE", mid)
                    ready = max(ready, mature)

            if alerts:
                bad_rows.add(rid)
                group["bad"].add(rid)
            else:
                delta = datetime.fromisoformat(cutoff[:-1]) - datetime.fromisoformat(ready[:-1])
                if D(delta.days) * D(86400) + D(delta.seconds) < lead:
                    alert("SHORT_LEAD")
            usable = None if blocked else ready
            group["uses"].append(usable)
            details.append(dict(row_id=rid, feature_id=fid, cutoff=cutoff,
                                earliest_usable_at=usable, alerts=alerts))

    if conflict is not None:
        raise ValueConflict(conflict)

    features = []
    for fid, group in groups.items():
        uses = group["uses"]
        features.append(dict(feature_id=fid, earliest_usable_at=None if None in uses else max(uses),
                             **summary(len(uses), len(group["bad"]))))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                min_lead_seconds=format(lead.to_integral_value(), "f"),
                summary=summary(len(rows), len(bad_rows)), features=features, details=details)


def build_demo_data():
    early = "2025-01-01T00:00:00Z"
    cutoff = "2025-01-02T00:00:00Z"
    late = "2025-01-03T00:00:00Z"
    return dict(min_lead_seconds=60, labels=[
        dict(id="L1", fold="A", mature_at=early), dict(id="L2", fold="B", mature_at=late)],
        rows=[
            dict(id="R1", fold="A", cutoff=cutoff, features=[
                dict(id="访问量", observed_at=early, published_at=early),
                dict(id="转化编码", observed_at=early, published_at=cutoff, members=["L1", "L2"])]),
            dict(id="R2", fold="B", cutoff=cutoff, features=[
                dict(id="访问量", observed_at=late, published_at=late)]),
            dict(id="R3", fold="B", cutoff=cutoff, features=[
                dict(id="转化编码", observed_at=early, published_at=cutoff, members=["L1"])])])


def render_markdown(report):
    s = report["summary"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"规则与阈值均为{POLICY}。最小提前量 {report['min_lead_seconds']} 秒。",
             f"污染 {s['contaminated_rows']} / {s['rows']} 行（{s['contaminated_pct']}%）。",
             "", "## 特征汇总", "", "|特征|覆盖行|污染行|污染率|全部可用时间（UTC）|",
             "|---|---:|---:|---:|---|"]
    for f in report["features"]:
        lines.append(f"|`{f['feature_id']}`|{f['rows']}|{f['contaminated_rows']}|"
                     f"{f['contaminated_pct']}%|{f['earliest_usable_at'] or '须重算'}|")
    lines += ["", "## 逐行排查", "", "|行|特征|截止时间|最早可用时间|结果|", "|---|---|---|---|---|"]
    for d in report["details"]:
        findings = "；".join(f"{a['level']} {a['code']} {a['message']}"
                            + (f"（`{a['member']}`）" if a["member"] else "")
                            for a in d["alerts"])
        lines.append(f"|`{d['row_id']}`|`{d['feature_id']}`|{d['cutoff']}|"
                     f"{d['earliest_usable_at'] or '须重算'}|{findings or '通过'}|")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重风险或值冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except ValueConflict as exc:
        print(f"[ERROR] 值冲突，{exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["summary"]["contaminated_rows"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
