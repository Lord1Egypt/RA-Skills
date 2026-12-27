#!/usr/bin/env python3
"""数字档案移交清单四性辅助筛查。"""

import argparse
import json
import re
import sys
from collections import Counter
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "政务与高校数字档案四性检测（真实/完整/可用/安全）批次移交核验器"
NOTICE = ("仅依据输入清单辅助筛查，非最终审计或验收结论。"
          "未读取原件、重算摘要、验签、鉴定格式或执行查毒。")
META = dict(code="档号", title="题名", creator="责任者", date="日期",
            retention="保管期限", classification="密级")
FORMATS = ("OFD", "PDF-A", "TIFF", "XML", "WAV")
LEVELS = ("公开", "内部", "秘密", "机密", "绝密")
MIN_DPI = D("300")
TEXT = "algorithm digest manifest_digest declared_format file_format"
FLAGS = "signature_present scanned virus_scan_passed"
REQUIRED = f"metadata {TEXT} {FLAGS} declared_pages actual_pages attachment_refs attachment_files"


def fields(obj, required, optional="", where="根对象"):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"{where} 必须是字段齐全且无额外键的对象")


def string(value, key):
    if not isinstance(value, str) or re.search(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff\u2028\u2029]", value):
        raise ValueError(f"{key} 必须为单行文本")
    return value.strip()


def numeric_token(token):
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", token):
        raise ValueError("须为普通十进制数，整数最多12位，小数最多6位")
    n = D(token)
    if n < 0:
        raise ValueError("不接受负数")
    return n if n else D(0)


def number(value, key):
    if type(value) not in (str, int, D):
        raise ValueError(f"{key} 须为十进制数")
    n = numeric_token(str(value))
    if key != "dpi" and n != n.to_integral_value():
        raise ValueError(f"{key} 页数须为整数")
    return n


def attachments(row, key):
    values = row[key]
    if not isinstance(values, list):
        raise ValueError(f"{key} 必须为数组")
    names = [string(v, key) for v in values]
    if "" in names:
        raise ValueError(f"{key} 不允许空标识")
    return names


def validate(row):
    fields(row, REQUIRED, "dpi", "档案记录")
    fields(row["metadata"], "", " ".join(META), "metadata")
    for key in FLAGS.split():
        if type(row[key]) is not bool:
            raise ValueError(f"{key} 必须为布尔值")
    for key in TEXT.split():
        string(row[key], key)
    return {k: string(row["metadata"].get(k, ""), k) for k in META}


def inspect_record(row, meta, codes, public):
    alerts = []

    def flag(prop, code, message, level="CRITICAL"):
        alerts.append(dict(property=prop, level=level, code=code, message=message))

    if row["algorithm"] not in ("SHA-256", "SM3"):
        flag("真实性", "ALGORITHM", "摘要算法须为 SHA-256 或 SM3")
    if not all(re.fullmatch(r"[0-9A-Fa-f]{64}", row[k]) for k in ("digest", "manifest_digest")):
        flag("真实性", "DIGEST_FORMAT", "文件或清单摘要不是64位十六进制串")
    elif row["digest"].lower() != row["manifest_digest"].lower():
        flag("真实性", "DIGEST_MISMATCH", "文件摘要与清单冲突")
    if not row["signature_present"]:
        flag("真实性", "SIGNATURE_MISSING", "缺少电子签名")
    if row["declared_format"] != row["file_format"]:
        flag("真实性", "FORMAT_MISMATCH", "著录格式与文件格式冲突")

    for key, label in META.items():
        if not meta[key]:
            flag("完整性", "MISSING_" + key.upper(), f"缺少{label}")
    if meta["code"] and codes[meta["code"]] > 1:
        flag("完整性", "DUPLICATE_CODE", "批内档号重复")
    stamp = meta["date"]
    if stamp:
        try:
            if re.fullmatch(r"[0-9]{4}", stamp):
                date.fromisoformat(stamp + "-01-01")
                flag("完整性", "YEAR_ONLY", "日期仅著录到年，请复核", "WARNING")
            elif re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", stamp):
                date.fromisoformat(stamp)
            else:
                raise ValueError
        except ValueError:
            flag("完整性", "INVALID_DATE", "著录日期无效")
    expected, actual = (number(row[k], k) for k in ("declared_pages", "actual_pages"))
    if expected != actual:
        flag("完整性", "PAGE_MISMATCH", f"著录 {expected:f} 页，实有 {actual:f} 页")
    if not actual and (row["scanned"] or row["file_format"] not in ("WAV", "XML")):
        flag("完整性", "NO_PAGES", "分页文件实有页数为零")
    refs = attachments(row, "attachment_refs")
    files = attachments(row, "attachment_files")
    wanted, found = set(refs), set(files)
    if len(wanted) != len(refs) or len(found) != len(files):
        flag("完整性", "DUPLICATE_ATTACHMENT", "附件引用或实存标识重复")
    if wanted - found:
        flag("完整性", "MISSING_ATTACHMENT", f"缺失附件 {len(wanted - found)} 个")
    if found - wanted:
        flag("完整性", "ORPHAN_ATTACHMENT", f"孤立附件 {len(found - wanted)} 个")

    if row["file_format"] not in FORMATS:
        flag("可用性", "UNSUPPORTED_FORMAT", "文件格式不在长期保存白名单")
    dpi = number(row["dpi"], "dpi") if "dpi" in row else None
    if row["scanned"]:
        if dpi is None:
            flag("可用性", "MISSING_DPI", "缺少扫描页最低 DPI")
        elif dpi < MIN_DPI:
            flag("可用性", "LOW_DPI", f"扫描页最低 {dpi:f} DPI，低于 {MIN_DPI:f} DPI")

    if not row["virus_scan_passed"]:
        flag("安全性", "VIRUS_SCAN_FAILED", "查毒未通过")
    level = meta["classification"]
    if level not in LEVELS:
        flag("安全性", "UNKNOWN_LEVEL", "密级缺失或无法识别")
    elif public and level != "公开":
        flag("安全性", "ISOLATION", "公开批次混入非公开档案")
    return alerts


def calculate(data):
    fields(data, "batch_type records")
    if data["batch_type"] not in ("公开", "受限"):
        raise ValueError("batch_type 须为公开或受限")
    rows = data["records"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("records 必须为非空数组")
    metadata = [validate(row) for row in rows]
    codes = Counter(m["code"] for m in metadata)
    results = []
    for index, (row, meta) in enumerate(zip(rows, metadata), 1):
        try:
            alerts = inspect_record(row, meta, codes, data["batch_type"] == "公开")
        except ValueError as exc:
            raise ValueError(f"第 {index} 件，{exc}") from exc
        passed = not any(a["level"] == "CRITICAL" for a in alerts)
        results.append(dict(index=index, passed=passed, alerts=alerts))
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        total = D(len(rows))
        count = sum((D(1) for r in results if r["passed"]), D(0))
        rate = (count * D(100) / total).quantize(D("0.01"), rounding=ROUND_HALF_UP)
        return dict(title=TITLE, policy="拟议 / PENDING_POLICY_PARAM", disclaimer=NOTICE,
                    min_scan_dpi=format(MIN_DPI, "f"), allowed_formats=list(FORMATS),
                    batch_type=data["batch_type"], total=int(total), passed=int(count),
                    failed=int(total - count), pass_rate_pct=format(rate, "f"),
                    verdict="ACCEPT" if count == total else "REJECT", results=results)


def render_markdown(r):
    decision = "建议接收" if r["verdict"] == "ACCEPT" else "建议拒收"
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"规则适用状态为 {r['policy']}。扫描页最低 {r['min_scan_dpi']} DPI，"
             f"允许格式为 {'、'.join(r['allowed_formats'])}。", "",
             f"## {r['batch_type']}批次 · {decision}（{r['verdict']}）", "",
             f"共 {r['total']} 件，通过 {r['passed']} 件，未通过 {r['failed']} 件，"
             f"通过率 {r['pass_rate_pct']}%。", "",
             "|序号|结论|检测维度|级别|规则|说明|", "|---:|---|---|---|---|---|"]
    for item in r["results"]:
        prefix = f"|{item['index']}|{'通过' if item['passed'] else '未通过'}|"
        if not item["alerts"]:
            lines.append(prefix + "四性|—|—|未发现异常|")
        for a in item["alerts"]:
            lines.append(prefix + "{property}|{level}|{code}|{message}|".format(**a))
    return "\n".join(lines)


def build_demo_data():
    records = []
    for code, level, dpi in (("样例甲", "公开", 300), ("样例乙", "公开", 320), ("样例丙", "秘密", 280)):
        records.append(dict(metadata=dict(code=code, title="移交登记表", creator="归档组",
                                          date="2025" if code == "样例乙" else "2025-04-01",
                                          retention="永久", classification=level),
                            algorithm="SM3" if level == "秘密" else "SHA-256",
                            digest="ab" * 32, manifest_digest="ab" * 32,
                            signature_present=True, declared_format="OFD", file_format="OFD",
                            declared_pages=2, actual_pages=2, attachment_refs=["附表"],
                            attachment_files=["附表"], scanned=True, dpi=dpi, virus_scan_passed=True))
    records[-1].update(manifest_digest="cd" * 32, attachment_files=[])
    return dict(batch_type="公开", records=records)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="移交清单 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="建议拒收时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=numeric_token,
            parse_float=numeric_token, parse_constant=numeric_token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, ValueError, RecursionError, DecimalException) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["verdict"] == "REJECT" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
