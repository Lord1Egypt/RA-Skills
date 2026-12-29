#!/usr/bin/env python3
"""企业公务卡和备用金流水审计辅助工具。"""

import argparse
from bisect import bisect_right
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal as D, Context, DecimalException, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re
import sys
import unicodedata

TITLE = "企业公务卡/备用金拆单规避审批、节假日/夜间消费异常与商户类别（MCC）风控审计器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作审计辅助工具，异常线索须人工核实，不构成最终审计结论。"
MCC = {"7995": "博彩", "5921": "酒类", "5651": "个人零售（服饰）",
       "6010": "柜台取现", "6011": "自动取现"}
ZERO = D(0)
MIN_SAMPLE = D(200)
CUTOFF = D("15.507")
AGE = D(30)
NIGHT_START, NIGHT_END = D(22), D(6)
# 可打印的默认可忽略字符，另加可见为空白的盲文字符 U+2800。
MERCHANT_IGNORABLES = re.compile(
    r"[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180d\u180f"
    r"\u2800\u3164\ufe00-\ufe0f\uffa0\U000e0100-\U000e01ef]"
)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def array(obj, key):
    items = obj.get(key, [])
    if not isinstance(items, list):
        raise ValueError(f"{key} 必须为数组")
    return items


def token(value, pattern, key):
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError(f"{key} 格式错误")
    return value


def identifier(row, key):
    return token(row[key], r"[A-Za-z0-9_-]{1,64}", key)


def timestamp(value):
    return datetime.fromisoformat(token(value, r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}", "时间"))


def normalize_iota(text):
    """仅在 α、η、ω 引出的连续 ι 序列内统一组合符号位置。"""
    if "ι" not in text:
        return text
    result, marks = [], []
    after_vowel = False
    for char in text:
        # 重复的 U+0345 可展开成多个 ι，暂存符号直到整个序列结束。
        if after_vowel and unicodedata.combining(char):
            marks.append(char)
        elif after_vowel and char == "ι":
            result.append(char)
        else:
            result.extend(marks)
            marks.clear()
            result.append(char)
            after_vowel = char in "αηω"
    result.extend(marks)
    # 规范排序后，若首个符号为气息符号，仍将它放在首元音上。
    ordered = unicodedata.normalize("NFD", "".join(result))
    return re.sub(r"([αηω])(ι+)([\u0313\u0314])", r"\1\3\2", ordered)


def merchant_key(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 128 or not value.isprintable():
        raise ValueError("商户名须为 1 至 128 个可打印字符")
    # 先移除干扰字符，避免阻断组合符号的规范排序。
    value = MERCHANT_IGNORABLES.sub("", value)
    # U+0345 折叠成独立的 ι 后，重音等符号就无法再越过它排序。
    folded = unicodedata.normalize("NFD", value).casefold()
    # 兼容分解可能引入新的大写字母，仍需再次折叠。
    folded = unicodedata.normalize("NFKD", folded).casefold()
    # 无点 ı 的大写为 I，但 casefold 不合并两者。兼容分解后再映射，保留组合符号。
    folded = folded.replace("\u0131", "i")
    folded = normalize_iota(folded)
    key = " ".join(unicodedata.normalize("NFKC", folded).split())
    if not key:
        raise ValueError("商户名为空")
    return key


def numeric(raw):
    token(raw, r"-?[0-9]{1,12}(?:\.[0-9]{1,2})?", "十进制数")
    value = D(raw)
    return value if value else ZERO


def positive(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D) and (not value.is_finite() or value.as_tuple().exponent not in (0, -1, -2)):
        raise ValueError(f"{key} 精度或数值无效")
    number = numeric(str(value))
    if number <= ZERO:
        raise ValueError(f"{key} 必须为正")
    return number


def fixed(value, unit="0.01"):
    rounded = value.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else abs(rounded), "f")


def travel_index(data):
    intervals = defaultdict(list)
    for row in array(data, "travel"):
        fields(row, "holder start end")
        start, end = timestamp(row["start"]), timestamp(row["end"])
        if start > end:
            raise ValueError("出差授权起止时间倒置")
        intervals[identifier(row, "holder")].append((start, end))
    index = {}
    for holder, spans in intervals.items():
        starts, ends = [], []
        for start, end in sorted(spans):
            if ends and start <= ends[-1]:
                ends[-1] = max(ends[-1], end)
            else:
                starts.append(start)
                ends.append(end)
        index[holder] = starts, ends
    return index


def elapsed(delta):
    return D(delta.days) * D(86400) + D(delta.seconds)


class WindowIDs:
    """共享分组流水，按需遍历窗口内的交易代号。"""

    def __init__(self, rows, left, right):
        self.rows = rows
        self.indices = range(left, right + 1)

    def __iter__(self):
        return (self.rows[i][2] for i in self.indices)


def split_windows(rows, seconds, limit, *, compact=False):
    """只输出极大窗口，保留互不包含的重叠窗口。"""
    left, total = 0, ZERO
    for right, (at, amount, _) in enumerate(rows):
        total += amount
        while elapsed(at - rows[left][0]) > seconds:
            total -= rows[left][1]
            left += 1
        if total <= limit:
            continue
        if right + 1 < len(rows) and elapsed(rows[right + 1][0] - rows[left][0]) <= seconds:
            continue
        ids = WindowIDs(rows, left, right)
        yield (ids if compact else list(ids)), total


def benford(counts):
    size = sum(counts, ZERO)
    result = dict(sample=int(size), counts=list(map(int, counts)), chi_square=None,
                  status="INSUFFICIENT")
    if size < MIN_SAMPLE:
        return result
    stat = ZERO
    for digit, observed in enumerate(counts, 1):
        expected = size * (D(1) + D(1) / D(digit)).log10()
        stat += (observed - expected) ** 2 / expected
    result.update(chi_square=fixed(stat, "0.000001"),
                  status="DEVIATION" if stat > CUTOFF else "OK")
    return result


def calculate(data, *, compact=False):
    """默认返回普通 JSON 数据；CLI 延迟展开重叠窗口的交易代号。"""
    with localcontext(Context(prec=50, rounding=ROUND_HALF_UP)):
        return audit(data, compact=compact)


def audit(data, *, compact=False):
    fields(data, "as_of transactions", "threshold window_hours holidays travel")
    cutoff = timestamp(data["as_of"])
    limit = positive(data.get("threshold", "5000"), "threshold")
    hours = positive(data.get("window_hours", "48"), "window_hours")
    if not D(24) <= hours <= D(72) or hours != hours.to_integral_value():
        raise ValueError("窗口须为 24 至 72 整小时")
    holidays = {date.fromisoformat(token(day, r"[0-9]{4}-[0-9]{2}-[0-9]{2}", "节假日"))
                for day in array(data, "holidays")}
    travel = travel_index(data)
    rows = array(data, "transactions")
    if not rows:
        raise ValueError("流水不能为空")
    policy = dict(tag=TAG, threshold=fixed(limit), window_hours=int(hours),
                  receipt_days=int(AGE), night_start=int(NIGHT_START), night_end=int(NIGHT_END),
                  restricted_mcc=MCC.copy(), benford_min=int(MIN_SAMPLE), chi_limit=str(CUTOFF))
    alerts, seen, duplicates = [], set(), {}
    groups = defaultdict(list)
    risks = defaultdict(lambda: {"CRITICAL": ZERO, "WARNING": ZERO})
    digits = [ZERO] * 9
    previous = datetime.min

    def alert(level, code, holder, ids, message):
        alerts.append(dict(level=level, code=code, holder=holder, ids=ids, message=message))
        if holder is not None:
            risks[holder][level] += D(1)

    for row in rows:
        fields(row, "id holder source merchant amount at mcc submitted")
        tid, holder = identifier(row, "id"), identifier(row, "holder")
        if tid in seen:
            raise ValueError("交易 ID 重复")
        seen.add(tid)
        if row["source"] not in ("card", "cash") or type(row["submitted"]) is not bool:
            raise ValueError("来源或票据提交标志错误")
        at = timestamp(row["at"])
        if not previous <= at <= cutoff:
            raise ValueError("流水须按时间升序且不晚于审计时点")
        previous = at
        day = at.date()
        merchant = merchant_key(row["merchant"])
        amount = positive(row["amount"], "amount")
        mcc = token(row["mcc"], r"[0-9]{4}", "MCC")
        if amount < limit:
            groups[holder, merchant].append((at, amount, tid))
        if mcc in MCC:
            alert("CRITICAL", "RESTRICTED_MCC", holder, [tid], f"受限商户 {mcc}（{MCC[mcc]}）")
        starts, ends = travel.get(holder, ([], []))
        pos = bisect_right(starts, at) - 1
        if pos < 0 or ends[pos] < at:
            reasons = []
            if day.weekday() >= 5:
                reasons.append("周末")
            if day in holidays:
                reasons.append("节假日")
            if D(at.hour) >= NIGHT_START or D(at.hour) < NIGHT_END:
                reasons.append("夜间")
            if reasons:
                alert("WARNING", "OFF_HOURS", holder, [tid], "、".join(reasons) + "消费无出差授权覆盖")
        key = merchant, amount, day
        if key in duplicates:
            alert("WARNING", "DUPLICATE", holder, [duplicates[key], tid],
                  f"{day} 同商户同额 {fixed(amount)} 元，疑似重复入账")
        else:
            duplicates[key] = tid
        if not row["submitted"] and elapsed(cutoff - at) > AGE * D(86400):
            alert("WARNING", "AGED_RECEIPT", holder, [tid], f"{at.isoformat()} 消费票据逾期未交")
        if row["source"] == "card":
            digit = int(amount.as_tuple().digits[0])
            digits[digit - 1] += D(1)

    for (holder, _), entries in groups.items():
        for ids, total in split_windows(entries, hours * D(3600), limit, compact=compact):
            alert("CRITICAL", "SPLIT", holder, ids,
                  f"同商户窗口内各笔低于门槛，合计 {fixed(total)} 元，疑似拆单")
    screen = benford(digits)
    if screen["status"] == "DEVIATION":
        alert("WARNING", "BENFORD", None, [], "公务卡全账首位数字分布偏离预期")
    ranking = [dict(holder=h, critical=int(v["CRITICAL"]), warning=int(v["WARNING"]))
               for h, v in risks.items()]
    ranking.sort(key=lambda item: (-D(item["critical"]), -D(item["warning"]), item["holder"]))
    return dict(as_of=data["as_of"], transactions=len(rows), policy=policy, disclaimer=NOTICE,
                alerts=alerts, benford=screen, ranking=ranking)


def build_demo_data():
    return dict(as_of="2026-03-10T12:00:00", holidays=["2026-01-10"], transactions=[
        dict(id="T1", holder="A", source="card", merchant="Shop A", amount="3100",
             at="2026-01-09T15:00:00", mcc="5111", submitted=True),
        dict(id="T2", holder="A", source="cash", merchant="ＳＨＯＰ  a", amount="2200",
             at="2026-01-10T23:00:00", mcc="5111", submitted=False),
        dict(id="T3", holder="B", source="card", merchant="店乙", amount="80",
             at="2026-03-09T10:00:00", mcc="5921", submitted=True),
        dict(id="T4", holder="B", source="card", merchant="店乙", amount="80",
             at="2026-03-09T10:01:00", mcc="5921", submitted=True),
        dict(id="T5", holder="C", source="card", merchant="店丙", amount="125.50",
             at="2026-03-10T09:00:00", mcc="5111", submitted=True)])


def markdown_lines(report):
    p, b = report["policy"], report["benford"]
    yield from [
        f"# {TITLE}", "", report["disclaimer"], "",
        f"截至 {report['as_of']}，共 {report['transactions']} 笔。", "",
        f"## 政策参数（{p['tag']}）", "",
        f"单笔门槛 {p['threshold']} 元，滚动窗口 {p['window_hours']} 小时，"
        f"票据期限 {p['receipt_days']} 天，夜间 {p['night_start']}:00 至次日 {p['night_end']:02}:00。",
        "受限 MCC 为 " + "、".join(p["restricted_mcc"]) + "。", "", "## 风险提示", "",
    ]
    for a in report["alerts"]:
        holder = f"`{a['holder']}`" if a["holder"] is not None else "全账"
        refs = "、".join(f"`{tid}`" for tid in a["ids"]) or "全账"
        yield f"- **{a['level']}** {a['code']}（{holder} / {refs}）{a['message']}"
    if not report["alerts"]:
        yield "无预警。"
    yield from [
        "", "## 本福特首位数字检验", "",
        f"样本 {b['sample']} 笔，最低 {p['benford_min']} 笔，卡方值 "
        f"{b['chi_square'] or '未计算'}，界值 {p['chi_limit']}，状态 {b['status']}。",
        f"首位 1 至 9 的频数为 {b['counts']}。", "", "## 持卡人风险排序", "",
        "|代号|严重|提醒|", "|---|---:|---:|",
    ]
    for r in report["ranking"]:
        yield f"|`{r['holder']}`|{r['critical']}|{r['warning']}|"


def render_markdown(report):
    return "\n".join(markdown_lines(report))


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="count", default=0, help="脱敏演示，仅可指定一次")
    source.add_argument("--input", action="append", default=[],
                        help="仅可指定一个 UTF-8 JSON 文件，- 表示标准输入，./- 读取文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    if args.demo + len(args.input) != 1:
        parser.error("输入来源只能指定一次")
    try:
        if args.demo:
            data = build_demo_data()
        else:
            # Path 会将 ./- 规范化为 -，须先判断原始参数。
            path = args.input[0]
            raw = (sys.stdin.buffer.read().decode("utf-8-sig") if path == "-"
                   else Path(path).read_text(encoding="utf-8-sig"))
            data = json.loads(raw, parse_float=numeric, parse_int=numeric,
                              parse_constant=numeric, object_pairs_hook=unique_object)
        report = calculate(data, compact=True)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    if args.format == "json":
        # 编码器仅在写到当前窗口时将 WindowIDs 展开为数组。
        json.dump(report, sys.stdout, default=list, ensure_ascii=False, allow_nan=False, indent=2)
        print()
    else:
        for line in markdown_lines(report):
            print(line)
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
