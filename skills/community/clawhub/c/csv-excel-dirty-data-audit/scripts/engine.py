#!/usr/bin/env python3
"""业务报表与采集数据脏数据体检器。"""
import argparse
import csv
import io
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "业务报表与采集数据脏数据体检器（日期混用/科学计数截断/隐形字符/合计行不平核验）"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作数据清洗辅助工具，不构成最终审计结论。"
INVISIBLE = "\u200b\u200c\u200d\u2060"
REMOVE_HIDDEN = str.maketrans("", "", "\ufeff" + INVISIBLE)
SCI = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)[Ee][+-]?[0-9]+")
PLAIN = re.compile(r"[+-]?[0-9]{1,36}(?:\.[0-9]{1,18})?")
MESSAGES = {
    "BOM": "含字节顺序标记",
    "ZERO_WIDTH": "含零宽字符",
    "TRAILING_SPACE": "末尾含空白",
    "MOJIBAKE": "疑似编码乱码",
    "SCIENTIFIC_ID": "编号呈科学计数法，请核对原始位数",
    "SHORT_CODE": "编码过短，可能丢失前导零",
    "LONG_CODE": "编码过长",
    "INVALID_DATE": "日期无效或格式不支持",
    "MIXED_DATE": "与本列首个有效日期格式不同",
    "PLACEHOLDER": "数值列含占位符",
    "INVALID_NUMBER": "数值格式不可用",
    "DUPLICATE_ROW": "重复明细行",
    "DUPLICATE_ID": "明细编号重复",
    "UNVERIFIABLE": "数值不完整，无法核验",
    "TOTAL_MISMATCH": "报送值与明细精确和不符",
}


class InputError(ValueError):
    """仅向用户展示本引擎定义的输入错误。"""


def require(condition, message):
    if not condition:
        raise InputError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 键重复")
    return obj


class JsonDecimal(D):
    """保留 JSON 小数和指数原文，包括带符号或小数位的零。"""
    def __new__(cls, token):
        value = super().__new__(cls, token)
        value.token = token
        return value


def clean(s):
    return s.translate(REMOVE_HIDDEN).strip()


def cell(v):
    require(not isinstance(v, bool) and isinstance(v, (str, int, D, type(None))),
            "单元格须为文本、数字或空值")
    if isinstance(v, D):
        require(v.is_finite(), "不接受非有限数")
        if isinstance(v, JsonDecimal):
            return v.token
    return "" if v is None else str(v)


def names(items):
    require(isinstance(items, list) and all(isinstance(x, str) and clean(x) == x
            and x and x.isprintable() for x in items) and len(set(items)) == len(items),
            "列名须为唯一、非空且干净的字符串")
    return items


def table(data, base):
    require(isinstance(data, dict), "根节点须为对象")
    sources = data.keys() & {"rows", "csv_text", "csv_path"}
    require(len(sources) == 1 and data.keys() <= sources | {
        "columns", "id_column", "widths", "date_columns", "numeric_columns", "kind_column"
    }, "须指定唯一数据源，且不能有未知字段")
    bom = False
    if "rows" in data:
        rows = data["rows"]
        require(isinstance(rows, list) and rows, "需要非空行数组")
        if isinstance(rows[0], dict):
            require("columns" not in data, "对象行从首行取列名")
            cols = names(list(rows[0]))
            keys = set(cols)
            require(all(isinstance(r, dict) and r.keys() == keys for r in rows),
                    "对象行字段不一致")
            rows = [[r[c] for c in cols] for r in rows]
        else:
            cols = names(data.get("columns"))
    else:
        require("columns" not in data, "CSV 首行须为表头")
        if "csv_path" in data:
            name = data["csv_path"]
            require(isinstance(name, str) and re.fullmatch(r"[\w-][\w .-]*\.(?ai:csv)", name),
                    "仅允许同目录 CSV 文件名")
            path = base / name
            require(path.resolve().parent == base.resolve() and path.is_file(), "CSV 路径无效")
            text = path.read_bytes().decode("utf-8")
        else:
            text = data["csv_text"]
        require(isinstance(text, str), "CSV 须为文本")
        bom = text.startswith("\ufeff")
        reader = csv.reader(io.StringIO(text.removeprefix("\ufeff"), newline=""), strict=True)
        cols = names(next(reader, []))
        rows = list(reader)
    require(cols and 1 <= len(rows) <= 100000 and all(
        isinstance(r, list) and len(r) == len(cols) for r in rows),
        "须有列和 1 至 100000 条等宽数据行")
    return cols, rows, bom


def date_style(s):
    match = re.fullmatch(r"([0-9]{4})([-/.]?)([0-9]{2})\2([0-9]{2})", s)
    if match:
        try:
            date(int(match[1]), int(match[3]), int(match[4]))
            return match[2]
        except ValueError:
            pass
    return None


def fixed(n):
    return None if n is None else format(n, "f") if n else "0"


def number(s):
    if s.casefold() in ("", "n/a", "null", "无", "--"):
        return None, "PLACEHOLDER"
    require(s.casefold().lstrip("+-") not in ("inf", "infinity", "nan", "snan"),
            "数值列不接受非有限数")
    if SCI.fullmatch(s):
        n = D(s)
        require(n.is_finite() and n >= 0 and n.adjusted() < 36 and
                n.as_tuple().exponent >= -18, "数值须非负且在精度范围内")
        return n or D(0), None
    if not PLAIN.fullmatch(s):
        require(not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", s), "数值超长")
        return None, "INVALID_NUMBER"
    value = D(s)
    require(value >= 0, "数值列要求非负")
    return value or D(0), None


def audit(data, base=Path(".")):
    with localcontext() as ctx:
        # 36 位整数、18 位小数，最多十万条，累加无需舍入。
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return inspect_table(data, base)


def inspect_table(data, base):
    cols, rows, bom = table(data, base)
    numeric = names(data.get("numeric_columns", []))
    dates = names(data.get("date_columns", []))
    widths = data.get("widths", {})
    require(isinstance(widths, dict) and all(type(w) is int and 1 <= w <= 256
            for w in widths.values()), "固定位宽须为 1 至 256 的整数")
    roles = numeric + dates + [data[k] for k in ("id_column", "kind_column") if k in data]
    index = {c: i for i, c in enumerate(cols, 1)}
    require(set(names(roles)) | set(widths) <= index.keys() and
            not set(widths).intersection(numeric + dates + [data.get("kind_column")]),
            "列引用无效或角色冲突")
    key, kind = data.get("id_column"), data.get("kind_column")
    require(not kind or numeric, "汇总核验须指定数值列")
    alerts, totals, dirty = [], [], set()
    seen, ids, styles = {}, {}, {}
    group = dict.fromkeys(numeric, D(0))
    overall = group.copy()
    start = 1

    def flag(row, column, code, first=None):
        level = "CRITICAL" if code in ("TOTAL_MISMATCH", "DUPLICATE_ID") else "WARNING"
        alerts.append(dict(row=row, column=index.get(column), code=code, level=level,
                           message=MESSAGES[code], first_row=first))
        if row:
            dirty.add(row)

    if bom:
        flag(0, cols[0], "BOM")
    for i, raw in enumerate(rows, 1):
        values = {}
        for c, v in zip(cols, raw):
            s = cell(v)
            if "\ufeff" in s:
                flag(i, c, "BOM")
            if any(ch in s for ch in INVISIBLE):
                flag(i, c, "ZERO_WIDTH")
            visible = s.translate(REMOVE_HIDDEN)
            if visible.rstrip() != visible:
                flag(i, c, "TRAILING_SPACE")
            if any(marker in s for marker in ("�", "锟斤拷", "ï»¿", "â€™", "Ã©")):
                flag(i, c, "MOJIBAKE")
            values[c] = visible.strip()
        tag = values[kind] if kind else "detail"
        require(tag in ("detail", "subtotal", "grand_total"), "行类型无效")
        if tag == "detail":
            signature = tuple(values.values())
            if signature in seen:
                flag(i, None, "DUPLICATE_ROW", seen[signature])
            seen.setdefault(signature, i)
            if key:
                identity = values[key]
                require(identity, "明细编号为空")
                if identity in ids:
                    flag(i, key, "DUPLICATE_ID", ids[identity])
                ids.setdefault(identity, i)
            for c, s in values.items():
                if (c == key or c in widths) and SCI.fullmatch(s):
                    flag(i, c, "SCIENTIFIC_ID")
                elif c in widths and len(s) != widths[c]:
                    flag(i, c, "SHORT_CODE" if len(s) < widths[c] else "LONG_CODE")
            for c in dates:
                style = date_style(values[c])
                if style is None:
                    flag(i, c, "INVALID_DATE")
                elif styles.setdefault(c, style) != style:
                    flag(i, c, "MIXED_DATE")
        elif tag == "subtotal":
            require(i > start, "小计前缺少本组明细")
        else:
            require(i == len(rows) and i > 1, "总计须位于明细之后且为末行")

        for c in numeric:
            value, issue = number(values[c])
            if issue:
                flag(i, c, issue)
            if tag == "detail":
                for sums in (group, overall):
                    sums[c] = None if sums[c] is None or value is None else sums[c] + value
                continue
            expected = (group if tag == "subtotal" else overall)[c]
            status = "OK"
            if expected is None or value is None:
                status = "UNVERIFIABLE"
            elif value != expected:
                status = "TOTAL_MISMATCH"
            if status != "OK":
                flag(i, c, status)
            totals.append(dict(row=i, column=index[c], kind=tag, reported=fixed(value),
                               expected=fixed(expected), status=status))
        if tag == "subtotal":
            group = dict.fromkeys(numeric, D(0))
            start = i + 1

    count = len(rows)
    score = ((D(count) - D(len(dirty))) * D(100) / D(count)).quantize(
        D("0.01"), rounding=ROUND_HALF_UP)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, row_count=count,
                affected_rows=len(dirty), cleanability_score=format(score, "f"),
                alerts=alerts, totals=totals)


def markdown(r):
    lines = [f"# {TITLE}", "", f"{POLICY}。{NOTICE}", "",
             f"共 {r['row_count']} 行，异常 {r['affected_rows']} 行，可清洗性评分 {r['cleanability_score']}。",
             "", "## 异常定位", ""]
    for a in r["alerts"]:
        ref = f"（首次在第 {a['first_row']} 行）" if a["first_row"] else ""
        pos = "表头" if not a["row"] else f"第 {a['row']} 行"
        if a["column"]:
            pos += f"第 {a['column']} 列"
        lines.append(f"- **{a['level']}** {pos} {a['code']} {a['message']}{ref}")
    if not r["alerts"]:
        lines.append("未发现异常。")
    lines += ["", "## 汇总核验", ""]
    if r["totals"]:
        lines += ["|行|列|类型|报送值|明细和|结果|", "|---:|---:|---|---:|---:|---|"]
        for t in r["totals"]:
            label = "小计" if t["kind"] == "subtotal" else "总计"
            lines.append(f"|{t['row']}|{t['column']}|{label}|{t['reported'] or '—'}|"
                         f"{t['expected'] or '—'}|{t['status']}|")
    else:
        lines.append("无汇总行。")
    return "\n".join(lines)


def demo():
    return dict(columns=["类型", "编号", "编码", "日期", "金额"], kind_column="类型",
                id_column="编号", widths={"编码": 4}, date_columns=["日期"],
                numeric_columns=["金额"], rows=[
                    ["detail", "A01", "0012", "2024-01-01", "0.10"],
                    ["detail", "1.10105E+17", "13\u200b ", "2024/01/02", "0.20"],
                    ["subtotal", "", "", "", "0.30"],
                    ["grand_total", "", "", "", "0.31"]])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help\n")


def main():
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args()
    try:
        if args.demo:
            report = audit(demo())
        else:
            raw = args.input.read_text(encoding="utf-8-sig")
            data = json.loads(raw, parse_float=JsonDecimal, parse_constant=D,
                              object_pairs_hook=unique)
            report = audit(data, args.input.parent)
    except (OSError, csv.Error, RuntimeError, DecimalException, OverflowError, ValueError) as exc:
        reason = str(exc) if isinstance(exc, InputError) else "文件或数据格式错误"
        print(f"[ERROR] 输入无效，{reason}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
