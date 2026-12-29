#!/usr/bin/env python3
"""嵌入前的知识库切片审计。"""
import argparse
import hashlib
import json
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "知识库文档切片（Chunking）长度分布、重叠率、Token 预算与近重复碎片污染审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本辅助工具仅估算嵌入风险，不构成最终审计结论，请用目标模型复核。"
CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
DEFAULTS = dict(context_limit=512, min_tokens=16, overlap_min="0.10",
                overlap_max="0.25", shingle_size=5, near_threshold="0.85")
MESSAGES = {
    "OVER_LIMIT": "估算超出上下文，存在静默截断风险",
    "MICRO": "低于最小 Token 数",
    "MISSING_DOC_ID": "缺少文档标识",
    "MISSING_SECTION": "缺少章节",
    "MISSING_PAGE": "缺少页码",
    "LOW_OVERLAP": "重叠率低于下限",
    "HIGH_OVERLAP": "重叠率高于上限",
    "TABLE_SPLIT": "疑似跨片表格",
    "CODE_SPLIT": "代码围栏跨片",
    "HEADING_SPLIT": "疑似标题与正文分离",
    "EXACT": "归一化文本重复",
    "NEAR": "疑似近重复模板",
}


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("对象类型错误、字段缺失或存在未知字段")


def decimal_value(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError(f"{key} 数值格式无效")
    n = D(value)
    return n if n else D(0)


def positive(value, key, upper=1000000000):
    n = decimal_value(value, key)
    if not 1 <= n <= upper or n != n.to_integral_value():
        raise ValueError(f"{key} 须为 1 至 {upper} 的整数")
    return int(n)


def settings(raw):
    fields(raw, (), DEFAULTS)
    values = {**DEFAULTS, **raw}
    for key in ("context_limit", "min_tokens", "shingle_size"):
        values[key] = positive(values[key], key, 64 if key == "shingle_size" else 1000000000)
    for key in ("overlap_min", "overlap_max", "near_threshold"):
        values[key] = decimal_value(values[key], key)
    if not (values["min_tokens"] <= values["context_limit"]
            and 0 <= values["overlap_min"] <= values["overlap_max"] <= 1
            and 0 < values["near_threshold"] <= 1):
        raise ValueError("Token 或比例范围冲突")
    return values


def label(value, key):
    if value is None:
        return ""
    if not isinstance(value, str) or len(value) > 128 or CONTROL.search(value):
        raise ValueError(f"{key} 标识无效")
    trimmed = value.strip()
    if not trimmed.isprintable():
        raise ValueError(f"{key} 标识无效")
    return trimmed


def tokens(text):
    count = D(0)
    for part in re.findall(r"[A-Za-z0-9]+|[^\s]", text):
        count += (D(len(part)) + 3) // 4
    return int(count)


def distribution(rows, key):
    values = sorted(row[key] for row in rows)
    result = {}
    for p in (10, 50, 90):
        rank = (D(len(values)) * p + 99) // 100
        result[f"p{p}"] = values[int(rank) - 1]
    return dict(result, max=values[-1], total=int(sum(map(D, values), D(0))))


def overlap(left, right):
    # KMP 前缀函数，独立哨兵不会与正文字符相等。
    size = min(len(left), len(right))
    seq = [*right[:size], None, *left[-size:]]
    prefix = [0] * len(seq)
    for i in range(1, len(seq)):
        j = prefix[i - 1]
        while j and seq[i] != seq[j]:
            j = prefix[j - 1]
        prefix[i] = j + 1 if seq[i] == seq[j] else 0
    return prefix[-1]


def new_lines(text, shared):
    """跳过正文已覆盖的行，保留部分重叠行的真实行首和新增空行。"""
    if not shared:
        return text.splitlines(), ""
    if shared == len(text):
        return [], ""
    lines, prefix = [], ""
    start = 0
    for raw in text.splitlines(keepends=True):
        line = raw.rstrip("\r\n\u2028\u2029")
        if start >= shared:
            lines.append(line)
        elif start + len(line) > shared:
            prefix = text[start:shared]
            lines.append(line)
        start += len(raw)
    return lines, prefix


def table_row(line):
    return bool(re.fullmatch(r" {0,3}\|[^|\r\n]*(?:\|[^|\r\n]*)+\|[ \t]*", line))


class MarkdownScanner:
    def __init__(self):
        self.fence = None
        self.comment = False
        self.last = ""
        self.before_last = ("", None, False)

    def scan(self, text, shared):
        lines, prefix = new_lines(text, shared)
        if not lines:
            return None

        code = None
        if self.fence:
            code = "CODE_SPLIT"
        elif table_row(self.last) and table_row(lines[0]):
            code = "TABLE_SPLIT"
        elif re.fullmatch(r" {0,3}#{1,6}(?:[ \t]+.*)?", self.last):
            code = "HEADING_SPLIT"

        # 末行被续写时，从该行之前的状态重读，避免同一围栏既开启又关闭。
        if prefix and prefix == self.before_last[0]:
            _, self.fence, self.comment = self.before_last
        for line in lines:
            self.before_last = line, self.fence, self.comment
            self.last = ""
            if self.fence:
                if re.fullmatch(r" {0,3}" + re.escape(self.fence[0]) +
                                "{" + str(len(self.fence)) + r",}[ \t]*", line):
                    self.fence = None
                continue
            if self.comment:
                if "-->" in line:
                    self.comment = False
                continue
            if line.lstrip().startswith("<!--"):
                self.comment = "-->" not in line
                continue
            match = re.fullmatch(r" {0,3}(\x60{3,}|~{3,})(.*)", line)
            if match and not (match[1][0] == chr(96) and chr(96) in match[2]):
                self.fence = match[1]
            else:
                self.last = line
        return code


def ratio(a, b):
    return format((D(a) / D(b)).quantize(D("0.000001"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, ("chunks",), ("config",))
    cfg = settings(data.get("config", {}))
    chunks = data["chunks"]
    if not isinstance(chunks, list) or not 1 <= len(chunks) <= 1000:
        raise ValueError("chunks 需要 1 至 1000 条记录")
    seen, previous, hashes, shingles = set(), {}, {}, {}
    rows, edges, duplicates, alerts = [], [], [], []
    total = D(0)

    def alert(code, cid, peer=None):
        level = "CRITICAL" if code == "OVER_LIMIT" else "WARN"
        alerts.append(dict(level=level, code=code, chunk_id=cid, peer_id=peer,
                           message=MESSAGES[code]))

    for item in chunks:
        fields(item, ("chunk_id", "text"), ("doc_id", "section", "page"))
        cid = label(item["chunk_id"], "chunk_id")
        if not re.fullmatch(r"[\w.-]+", cid) or cid in seen:
            raise ValueError("chunk_id 无效或重复")
        seen.add(cid)
        doc = label(item.get("doc_id"), "doc_id")
        section = label(item.get("section"), "section")
        page = item.get("page")
        if isinstance(page, str) and not page.strip() and not CONTROL.search(page):
            page = None
        if page is not None:
            page = positive(page, "page")
        for key, value in (("DOC_ID", doc), ("SECTION", section), ("PAGE", page)):
            if not value:
                alert("MISSING_" + key, cid)
        text = item["text"]
        if (not isinstance(text, str) or not text.strip()
                or CONTROL.search(text.replace("\r\n", "").replace("\n", ""))):
            raise ValueError("text 须为非空正文，控制字符仅允许 LF 或 CRLF 换行")
        text.encode("utf-8")
        total += D(len(text))
        if total > 1000000 or len(text) > 100000:
            raise ValueError("正文超过批次或单片字符限制")
        count = tokens(text)
        rows.append(dict(chunk_id=cid, chars=len(text), tokens=count))
        if count > cfg["context_limit"]:
            alert("OVER_LIMIT", cid)
        elif count < cfg["min_tokens"]:
            alert("MICRO", cid)

        if doc:
            peer, last_page, shared = None, None, 0
            if doc in previous:
                peer, left, last_page, scanner = previous[doc]
                if page and last_page and page < last_page:
                    raise ValueError("同一文档页码倒序")
                shared = overlap(left, text)
                base = min(len(left), len(text))
                edges.append(dict(left_id=peer, right_id=cid, overlap_chars=shared,
                                  overlap_ratio=ratio(shared, base)))
                if D(shared) < cfg["overlap_min"] * base:
                    alert("LOW_OVERLAP", cid, peer)
                elif D(shared) > cfg["overlap_max"] * base:
                    alert("HIGH_OVERLAP", cid, peer)
            else:
                scanner = MarkdownScanner()
            split = scanner.scan(text, shared)
            if split:
                alert(split, cid, peer)
            previous[doc] = cid, text, page or last_page, scanner

        normal = " ".join(unicodedata.normalize("NFKC", text).casefold().split())
        digest = hashlib.sha256(normal.encode("utf-8")).digest()
        if digest in hashes:
            peer = hashes[digest]
            duplicates.append(dict(kind="EXACT", left_id=peer, right_id=cid, similarity="1.000000"))
            alert("EXACT", cid, peer)
            continue
        hashes[digest] = cid
        k = cfg["shingle_size"]
        if len(normal) < k:
            continue
        current = {normal[i:i+k] for i in range(len(normal) - k + 1)}
        for peer, other in shingles.items():
            if min(len(current), len(other)) < cfg["near_threshold"] * max(len(current), len(other)):
                continue
            common = D(len(current & other))
            union = D(len(current)) + D(len(other)) - common
            if common >= cfg["near_threshold"] * union:
                duplicates.append(dict(kind="NEAR", left_id=peer, right_id=cid,
                                       similarity=ratio(common, union)))
                alert("NEAR", cid, peer)
        shingles[cid] = current

    return dict(policy=POLICY, disclaimer=NOTICE,
                config={k: format(v, "f") if isinstance(v, D) else v for k, v in cfg.items()},
                chars=distribution(rows, "chars"), tokens=distribution(rows, "tokens"),
                chunks=rows, adjacent=edges, duplicates=duplicates, alerts=alerts)


def build_demo_data():
    texts = ["归档前请核对文件目录和来源标记。", "来源标记。\n## 复核步骤",
             "检查记录是否完整并保留原始版本。" * 4, "附注", "附注",
             "本资料仅用于内部培训和操作演练，请在使用前核对最新版本及适用范围甲",
             "本资料仅用于内部培训和操作演练，请在使用前核对最新版本及适用范围乙"]
    return dict(config=dict(context_limit=40, min_tokens=6),
                chunks=[dict(chunk_id=f"C{i}", text=t, doc_id="A" if i <= 3 else f"D{i}",
                             page=i, section="手册" if i != 4 else None)
                        for i, t in enumerate(texts, 1)])


def render_markdown(r):
    c = r["config"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"阈值均为{r['policy']}。",
             f"Token 范围 {c['min_tokens']}–{c['context_limit']}，重叠率 {c['overlap_min']}–{c['overlap_max']}，"
             f"字符窗口 {c['shingle_size']}，近重复下限 {c['near_threshold']}。",
             "", "## 长度分布与嵌入预算", "", "|指标|P10|P50|P90|最大|合计|", "|---|---:|---:|---:|---:|---:|"]
    for key, name in (("chars", "字符"), ("tokens", "估算 Token")):
        lines.append(f"|{name}|" + "|".join(map(str, r[key].values())) + "|")
    lines += ["", "## 切片明细", "", "|切片|字符|估算 Token|", "|---|---:|---:|"]
    lines.extend("|`{chunk_id}`|{chars}|{tokens}|".format(**row) for row in r["chunks"])
    lines += ["", "## 相邻重叠", ""]
    lines.extend("- `{left_id}` → `{right_id}`，{overlap_chars} 字符，比例 {overlap_ratio}".format(**e)
                 for e in r["adjacent"])
    if not r["adjacent"]:
        lines.append("无相邻切片。")
    lines += ["", "## 重复候选", ""]
    lines.extend("- {kind} `{left_id}` / `{right_id}`，相似度 {similarity}".format(**d)
                 for d in r["duplicates"])
    if not r["duplicates"]:
        lines.append("无重复候选。")
    lines += ["", "## 风险提示", ""]
    for a in r["alerts"]:
        peer = f"（关联 `{a['peer_id']}`）" if a["peer_id"] else ""
        lines.append(f"- **{a['level']}** {a['code']} `{a['chunk_id']}`{peer} {a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return result


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_value_json,
            parse_int=decimal_value_json, parse_constant=decimal_value_json,
            object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


def decimal_value_json(raw):
    return decimal_value(raw, "JSON")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
