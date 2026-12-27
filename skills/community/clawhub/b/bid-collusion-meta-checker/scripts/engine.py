#!/usr/bin/env python3
"""脱敏投标记录的离线交叉核验。"""

import argparse
import ipaddress
import json
import re
import sys
import unicodedata
from collections import defaultdict
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import combinations
from pathlib import Path

TITLE = "招投标防围标串标自检、文档元数据雷同与跨篇重复率红线核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助筛查，未提供的字段未核验。结果不构成最终审计结论或串标认定，请复核原始材料。"
MIN_LENGTH = D("40")
MIN_BIDDERS = D("3")
LIMIT = D("20.00")
HUNDRED = D("100")
CENT = D("0.01")
FINGERPRINTS = ("mac", "diskSerial", "motherboardId", "uploadIp", "caSerial")
META = ("author", "lastModifiedBy", "company", "tool")
FLAGS = ("hiddenComments", "revisions")
DEFAULTS = {"admin", "administrator", "user", "default", "owner", "windows user",
            "office user", "normal.dotm", "normal.dot", "默认用户", "管理员", "默认模板"}
CONTACT = re.compile(
    r"(?<![a-z0-9_*])(?:1[3-9][0-9][ -]?[0-9]{4}[ -]?[0-9]{4}"
    r"|0[0-9]{2,3}[ -]?[0-9]{7,8})(?![a-z0-9_*])"
    r"|(?<![a-z0-9._+*%-])[a-z0-9_+%-][a-z0-9._+%-]{0,63}@"
    r"(?:[a-z0-9][a-z0-9-]{0,62}\.)+[a-z]{2,63}(?![a-z0-9_-])"
)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required + optional):
        raise ValueError("对象字段缺失或多余，必填 " + ", ".join(required))


def clean(value, key):
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise ValueError(f"{key} 须为非空文本")
    value.encode("utf-8")
    if key != "paragraphs" and (len(value) > 256 or len((value + ".").splitlines()) != 1):
        raise ValueError(f"{key} 限单行 256 字符")
    return unicodedata.normalize("NFKC", value).strip().casefold()


def price(value):
    if type(value) not in (int, str, D) or not re.fullmatch(
            r"-?[0-9]{1,16}(?:\.[0-9]{1,2})?", str(value)):
        raise ValueError("price 须为普通十进制金额，最多两位小数")
    amount = D(value)
    if not D("0") <= amount <= D("1000000000000000"):
        raise ValueError("price 超出范围")
    return abs(amount).quantize(CENT, rounding=ROUND_HALF_UP)


def fingerprint(key, raw):
    s = clean(raw, key)
    if key == "mac":
        if not re.fullmatch(r"[a-f0-9]{12}|[a-f0-9]{2}([:-])[a-f0-9]{2}(?:\1[a-f0-9]{2}){4}"
                            r"|(?:[a-f0-9]{4}\.){2}[a-f0-9]{4}", s):
            raise ValueError("mac 格式无效")
        return re.sub("[:.-]", "", s)
    if key == "uploadIp":
        try:
            if "%" in s:
                raise ValueError
            ip = ipaddress.ip_address(s)
            return str(getattr(ip, "ipv4_mapped", None) or ip)
        except ValueError:
            raise ValueError("uploadIp 格式无效") from None
    if not re.fullmatch(r"[a-z0-9]+(?:[._:-][a-z0-9]+)*", s) or s in {"unknown", "none", "null"}:
        raise ValueError(f"{key} 序列号无效")
    return s


def inspect_document(row, alert):
    bid = row["id"]
    meta = row.get("metadata", {})
    fields(meta, (), META + FLAGS)
    values = {}
    contact = False
    for key in META:
        if key in meta:
            s = clean(meta[key], key)
            values[key] = s
            contact |= bool(CONTACT.search(s))
            if s in DEFAULTS:
                alert("DEFAULT_METADATA", [bid], f"{key} 疑似默认值")
    for key in FLAGS:
        if key in meta and type(meta[key]) is not bool:
            raise ValueError(f"{key} 须为布尔值")
        if meta.get(key):
            alert(key.upper(), [bid], "存在隐藏批注" if key == "hiddenComments" else "存在修订痕迹")

    paragraphs = row["paragraphs"]
    if not isinstance(paragraphs, list) or not paragraphs:
        raise ValueError("paragraphs 须为非空数组")
    seen, long_texts = set(), set()
    repeats = D("0")
    for raw in paragraphs:
        s = clean(raw, "paragraphs")
        contact |= bool(CONTACT.search(s))
        normalized = "".join(c for c in s if c.isalnum())
        if not normalized:
            continue
        if normalized in seen:
            repeats += D("1")
        seen.add(normalized)
        if D(len(normalized)) >= MIN_LENGTH:
            long_texts.add(normalized)
    if not seen:
        raise ValueError("文档缺少有效正文")
    if repeats:
        alert("INTRA_DUPLICATE", [bid], f"篇内重复段落 {repeats} 次")
    if contact:
        alert("CONTACT", [bid], "疑似未脱敏联系方式")
    return values, long_texts, int(repeats)


def check_prices(groups, alert):
    # 枚举不同价位的三元组，允许其间夹杂无关报价。乘积比较避免循环小数。
    for ids in groups.values():
        if D(len(ids)) >= MIN_BIDDERS:
            alert("EQUAL_PRICE", ids, "至少三方同价")
    for a, b, c in combinations(sorted(groups), 3):
        if b - a == c - b:
            alert("ARITHMETIC", groups[a] + groups[b] + groups[c], f"报价等差，间隔 {b-a:.2f} 元")
        if a and b * b == a * c:
            pct = ((b - a) * HUNDRED / a).quantize(CENT, rounding=ROUND_HALF_UP)
            alert("FIXED_PERCENT", groups[a] + groups[b] + groups[c], f"报价等比，增幅 {pct:.2f}%")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, ("bidders",))
    rows = data["bidders"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
        raise ValueError("bidders 须含 1 至 100 条记录")
    alerts, documents, pairs = [], [], []
    texts, prices = {}, defaultdict(list)
    matches = defaultdict(list)

    def alert(code, ids, message, level="WARNING"):
        alerts.append(dict(level=level, code=code, ids=ids, message=message))

    for row in rows:
        fields(row, ("id", "price", "paragraphs"), FINGERPRINTS + ("metadata",))
        bid = row["id"]
        if not isinstance(bid, str) or not re.fullmatch("[A-Z][A-Z0-9_-]{0,31}", bid) or bid in texts:
            raise ValueError("id 格式无效或重复")
        amount = price(row["price"])
        prices[amount].append(bid)
        for key in FINGERPRINTS:
            if key in row:
                matches[key, fingerprint(key, row[key])].append(bid)
        meta, texts[bid], repeats = inspect_document(row, alert)
        for key in ("author", "lastModifiedBy", "company"):
            if key in meta:
                group = "editor" if key != "company" else key
                ids = matches[group, meta[key]]
                if not ids or ids[-1] != bid:
                    ids.append(bid)
        documents.append(dict(id=bid, price=f"{amount:.2f}", unique_long=len(texts[bid]),
                              duplicate_count=repeats))

    for (key, _), ids in matches.items():
        if len(ids) < 2:
            continue
        if key in FINGERPRINTS:
            alert("COLLISION_" + key.upper(), ids, f"{key} 指纹一致", "CRITICAL")
        elif key == "company":
            alert("SHARED_COMPANY", ids, "文档单位相同")
        else:
            alert("SHARED_EDITOR", ids, "作者或最后修改者相同")
    check_prices(prices, alert)
    for left, right in combinations(texts, 2):
        shared = D(len(texts[left] & texts[right]))
        base = D(min(len(texts[left]), len(texts[right])))
        exceeded = shared * HUNDRED > LIMIT * base
        pct = (shared * HUNDRED / base).quantize(CENT, rounding=ROUND_HALF_UP) if base else None
        ids = [left, right]
        pairs.append(dict(ids=ids, shared=int(shared), base=int(base),
                          overlap_pct=None if pct is None else f"{pct:.2f}", exceeded=exceeded))
        if exceeded:
            alert("OVERLAP", ids, "跨篇重复率超过拟议阈值（按未舍入值判定）", "CRITICAL")
    return dict(policy=POLICY, disclaimer=NOTICE, min_chars=int(MIN_LENGTH), min_bidders=int(MIN_BIDDERS),
                limit_pct=f"{LIMIT:.2f}", documents=documents, pairs=pairs, alerts=alerts)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"{r['policy']}：规范化后至少 {r['min_chars']} 字符，跨篇重复率严格大于 "
             f"{r['limit_pct']}% 触发红线。报价按至少 {r['min_bidders']} 方筛查。", "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} （{'、'.join(a['ids'])}）{a['message']}")
    if not r["alerts"]:
        lines.append("已检查项无预警。")
    lines += ["", "## 文档自检", "", "|代号|报价（元）|去重长段|篇内重复次数|", "|---|---:|---:|---:|"]
    for d in r["documents"]:
        lines.append(f"|{d['id']}|{d['price']}|{d['unique_long']}|{d['duplicate_count']}|")
    lines += ["", "## 跨篇核验", "", "|双方|共有长段|较小长段数|重复率|超限|", "|---|---:|---:|---:|---|"]
    for p in r["pairs"]:
        rate = "不可计算" if p["overlap_pct"] is None else p["overlap_pct"] + "%"
        lines.append(f"|{'、'.join(p['ids'])}|{p['shared']}|{p['base']}|{rate}|{'是' if p['exceeded'] else '否'}|")
    return "\n".join(lines)


def demo():
    common = "三环境云资源按业务分区隔离部署，每周复核快照容量和备份保留周期，并将恢复演练结果纳入交付验收清单。"
    return {"bidders": [
        dict(id="A", price="310000", diskSerial="SYN-A", metadata=dict(author="user"),
             paragraphs=[common, common]),
        dict(id="B", price="320000", diskSerial="syn-a", metadata=dict(lastModifiedBy="user", revisions=True),
             paragraphs=[common]),
        dict(id="C", price="330000", diskSerial="SYN-C",
             paragraphs=["按计算节点负载分批调配存储空间，每月核对资源使用量和费用明细，独立记录扩容申请及审批状态。"])
    ]}


def unique_object(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,2})?", token):
        raise ValueError("JSON 数值格式无效")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令行参数无效，请使用 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="红线返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_float=parse_number, parse_int=parse_number, parse_constant=parse_number)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException, json.JSONDecodeError):
        print("[ERROR] 无法读取或解析输入，请检查路径、编码及 JSON 格式", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效：{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
