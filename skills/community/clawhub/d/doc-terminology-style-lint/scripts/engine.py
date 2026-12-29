#!/usr/bin/env python3
"""企业文档静态质检。"""
import argparse
import json
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path
from string import ascii_letters, digits

TITLE = "企业文档术语一致性、禁用/合规措辞红线与中英文可读性静态质检器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作编辑辅助工具，不构成法律意见或最终合规审计结论。"
CLAIMS = ["100% guaranteed", "zero failure", "best in industry", "绝对保证", "全网最佳", "行业第一", "零故障", "国家级", "最高级"]
JARGON = ["synergy", "leverage", "赋能", "闭环"]
CJK = (r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U000323af"
       r"\u3041-\u3096\u309d-\u309f\u30a1-\u30fa\u30fc-\u30ff"
       r"\u31f0-\u31ff\uff66-\uff9d\uac00-\ud7a3]")
EDGE = re.compile(rf"(?!{CJK})[\w\u2010\u2011-]")
# Unicode Zs plus BRAILLE PATTERN BLANK (So) and the in-memory layout tab.
HORIZONTAL_SPACES = ("\t \u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006"
                     "\u2007\u2008\u2009\u200a\u202f\u205f\u2800\u3000")
GROUPING_SPACES = "\u00a0\u2007\u2009\u202f"
PUNCTUATION_FOLDS = {"\ufe50": ",", "\ufe52": ".", "\ufe63": "-", "\ufe6a": "%", "\u066a": "%"}
# Unicode 15.1 General_Category=Cf, independent of the host's Unicode database.
FORMAT_CHAR = re.compile(
    r"[\u00ad\u0600-\u0605\u061c\u06dd\u070f\u0890-\u0891\u08e2\u180e"
    r"\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u206f\ufeff\ufff9-\ufffb"
    r"\U000110bd\U000110cd\U00013430-\U0001343f\U0001bca0-\U0001bca3"
    r"\U0001d173-\U0001d17a\U000e0001\U000e0020-\U000e007f]"
)
# Include reserved default-ignorables even when the runtime classifies them as Cn.
IGNORABLE_MARK = re.compile(
    r"[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180d\u180f\u2065\u3164"
    r"\ufe00-\ufe0f\uffa0\ufff0-\ufff8\U000e0000-\U000e0fff]"
)
WORD = r"(?<![A-Za-z0-9_])[A-Za-z]+(?:['’][A-Za-z]+)*(?![A-Za-z0-9_])"
PASSIVE = (r"(?<![A-Za-z0-9_])(?:am|is|are|was|were|be|been|being)[ \t]+"
           r"(?:[a-z]{2,}ed|sent|made|given|seen|done|built|shown|written|known|taken|held|set)"
           r"(?![A-Za-z0-9_])")
IDENT = r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}"
REFERENCE = (rf"\[(section|figure):({IDENT})\]|"
             rf"(?<![\w.-])(Section|Figure)[{HORIZONTAL_SPACES}]+"
             r"([0-9]+(?:\.[0-9]+)*)(?!\w|\.\w|-)")

# Fold quote and word characters only. Keep comment and fence syntax literal.
QUOTE_WIDTH = {ord(c) + 0xfee0: c for c in ascii_letters + digits + "_\"'"}
SINGLE_BODY = r"(?:\\[^\r\n]|[^'\\\r\n]|(?<=[A-Za-z])'(?=[A-Za-z]))*"
SINGLE_CLOSE = r"'(?![A-Za-z0-9_])"
# A later straight quote must not be a possible opener of a separate quotation.
SINGLE_CONTINUATION = re.compile(SINGLE_BODY + r"(?<=[A-Za-z0-9_])" + SINGLE_CLOSE)
# For asymmetric literals, cache failed searches to avoid rescanning the same suffix.
MASK = re.compile(
    r"<!--|/\*|[“‘「『]|(?<!:)//[^\r\n]*|"
    r"~~~(?s:.*?)~~~|"
    # Match whole backtick runs only. A stray single cannot borrow a fence's edge.
    r"(?<!`)```(?!`)(?s:.*?)(?<!`)```(?!`)|"
    r"(?<!`)`[^`\r\n]+`(?!`)|"
    r'(?<![\\\d])"(?:\\[^\r\n]|[^"\\\r\n])*"|'
    r"(?<![A-Za-z0-9_\\])'" + SINGLE_BODY + SINGLE_CLOSE
)
CLOSERS = {
    "<!--": re.compile("-->"), "/*": re.compile(r"\*/"),
    "“": re.compile("[”\r\n]"), "「": re.compile("[」\r\n]"), "『": re.compile("[』\r\n]"),
    "‘": re.compile(r"(?<![A-Za-z])’|’(?![A-Za-z])|[\r\n]"),
}
QUOTE_BREAK = re.compile(r"[‘.!?。！？]")


def ignored(char):
    return FORMAT_CHAR.match(char) is not None or IGNORABLE_MARK.match(char) is not None


def quote_view(raw):
    """Skip invisible neighbors of quotes, escapes and colons, preserving delimiter runs."""
    scan = raw.translate(QUOTE_WIDTH)
    quotes = "\"'’"
    if scan.isascii() or ("//" not in scan and not any(q in scan for q in quotes)):
        return scan, range(len(scan))
    # An escape consumes the next visible character, including another backslash.
    # The colon exception looks past invisibles but the two slashes must touch.
    before_gap = quotes + "\\:"
    offsets = []
    copied = i = 0
    while i < len(scan):
        if not ignored(scan[i]):
            i += 1
            continue
        start = i
        while i < len(scan) and ignored(scan[i]):
            i += 1
        if (start and scan[start-1] in before_gap) or (i < len(scan) and scan[i] in quotes):
            offsets.extend(range(copied, start))
            copied = i
    if not copied:
        return scan, range(len(scan))
    offsets.extend(range(copied, len(scan)))
    return "".join(scan[j] for j in offsets), offsets


def plural_apostrophe(scan, pos):
    """Match a visible letter + s/S before the quote and a gap + letter after it."""
    # quote_view already skips invisible runs touching the apostrophe itself.
    if (pos < 2 or scan[pos-1] not in "sS"
            or pos+1 >= len(scan) or scan[pos+1] not in HORIZONTAL_SPACES):
        return False
    left = pos - 2
    while left >= 0 and ignored(scan[left]):
        left -= 1
    if left < 0 or scan[left] not in ascii_letters:
        return False
    right = pos + 2
    while right < len(scan) and (scan[right] in HORIZONTAL_SPACES or ignored(scan[right])):
        right += 1
    return right < len(scan) and scan[right] in ascii_letters


def single_quote_end(scan, end, *, straight):
    """Keep a possible plural possessive only if a later closer can finish this quote."""
    while plural_apostrophe(scan, end - 1):
        if straight:
            later = SINGLE_CONTINUATION.match(scan, end)
        else:
            later = CLOSERS["‘"].search(scan, end)
        if (later is None or scan[later.end() - 1] in "\r\n"
                or QUOTE_BREAK.search(scan, end, later.end() - 1)):
            break
        end = later.end()
    return end


def mask_literals(raw):
    scan, offsets = quote_view(raw)

    # Grouping apostrophes cannot open or close quotations. Substitute only
    # in the delimiter scan so the original digits and punctuation reach matches().
    def apostrophe(hit):
        i = hit.start()
        if 0 < i < len(scan) - 1 and scan[i-1].isdigit() and scan[i+1].isdigit():
            return "\0"
        return hit.group()

    if "'" in scan or "’" in scan:
        scan = re.sub("['’]", apostrophe, scan)
    pieces, unmatched_until = [], {}
    cursor = copied = 0
    while hit := MASK.search(scan, cursor):
        start, end = hit.span()
        marker = hit.group()
        if marker in CLOSERS:
            cursor = start + 1
            if start < unmatched_until.get(marker, 0):
                continue
            close = CLOSERS[marker].search(scan, end)
            if close is None or close.group() in ("\r", "\n"):
                unmatched_until[marker] = close.end() if close else len(scan)
                continue
            end = close.end()
        if scan[start] in "'‘":
            end = single_quote_end(scan, end, straight=scan[start] == "'")
        cursor = end
        start, end = offsets[start], offsets[end-1] + 1
        pieces.append(raw[copied:start])
        pieces.append(re.sub(r"[^\r\n]", "\0", raw[start:end]))
        copied = end
    pieces.append(raw[copied:])
    return "".join(pieces)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def array(value):
    if not isinstance(value, list):
        raise ValueError("须为数组")
    return value


def string(value, *, allow_layout=False):
    if not isinstance(value, str) or not value.strip(HORIZONTAL_SPACES + "\r\n"):
        raise ValueError("须为非空有效文本")
    checked = re.sub(r"[\t\r\n]", "", value) if allow_layout else value
    if re.search(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff\u2028\u2029]", checked):
        raise ValueError("字符串含控制字符、代理码点或行段分隔符")
    return value


def identifier(value):
    if not re.fullmatch(IDENT, string(value)):
        raise ValueError("标识符格式无效")
    return value


def limit(value):
    if isinstance(value, bool) or not isinstance(value, (D, int)):
        raise ValueError("long_sentence_limit 须为整数")
    n = D(value)
    if not n.is_finite() or not D(0) <= n <= D(1000000) or n != n.to_integral_value():
        raise ValueError("long_sentence_limit 须为 0 至 1000000 的整数")
    return abs(n.to_integral_value())


def comparison_chars(text):
    space_at = None
    previous = ""
    for index, char in enumerate(text):
        if ignored(char):
            continue
        if char in HORIZONTAL_SPACES:
            if space_at is None:
                space_at = index
            continue
        if "\uff01" <= char <= "\uff5e":
            char = chr(ord(char) - 0xfee0)
        else:
            char = PUNCTUATION_FOLDS.get(char, char)
        # Only a digit and a percent sign can elide the intervening space.
        if space_at is not None:
            if not (char == "%" and previous.isdigit()):
                yield space_at, " "
            space_at = None
        previous = char
        yield index, char
    if space_at is not None:
        yield space_at, " "


def normalized(text):
    """Canonical caseless comparison, with a source span per output code point."""
    parts, spans = [], []
    width = 0
    for index, char in comparison_chars(text):
        # U+0F73 and similar characters start with a mark only after decomposition.
        part = unicodedata.normalize("NFD", char)
        if not width or not unicodedata.combining(part[0]):
            if width:
                spans.extend([(start, end)] * width)
            start, width = index, 0
        end = index + 1
        parts.append(char)
        # Reordering preserves the total folded length of a combining sequence.
        width += len(unicodedata.normalize("NFD", part.casefold()))
    if width:
        spans.extend([(start, end)] * width)

    # Order the entire string before folding U+0345 into a non-combining iota.
    ordered = unicodedata.normalize("NFD", "".join(parts))
    decomposed = unicodedata.normalize("NFD", ordered.casefold())
    key = unicodedata.normalize("NFC", decomposed)
    if key == decomposed:
        return key, spans
    # NFC can also compose across source boundaries (e.g. Hangul jamo).
    mapped = []
    pos = 0
    for char in key:
        end = pos + len(unicodedata.normalize("NFD", char))
        mapped.append((spans[pos][0], spans[end-1][1]))
        pos = end
    return key, mapped


def word_edge(text, index):
    return EDGE.match(text, index) or unicodedata.category(text[index]).startswith("M")


def numeric_suffix(text, start, spans, source):
    """Exclude decimal and grouped suffixes without merging ordinary word spaces."""
    if not start:
        return False
    separator = text[start-1]
    after_digit = start >= 2 and text[start-2].isdigit()
    if separator == " " and after_digit:
        # Only some of the collapsed spaces are numeric grouping marks.
        gap = source[spans[start-1][0]:spans[start][0]]
        return any(c in GROUPING_SPACES for c in gap)
    if separator == "\u066b" or (separator in ".,\u066c'’" and after_digit):
        return True
    return separator == "." and (start == 1 or not text[start-2].isalnum())


def phrases(items, seen):
    for value in array(items):
        term = string(value)
        key, _ = normalized(term)
        if key in seen or key != key.strip() or not re.search(r"[^\W_]", key):
            raise ValueError("词条重复、冲突或格式无效")
        seen.add(key)
        yield key, term


def matches(view, key, source):
    text, spans = view
    cursor = 0
    while (start := text.find(key, cursor)) != -1:
        end = start + len(key)
        # A rejected candidate may overlap the next valid occurrence.
        cursor = start + 1
        if start and (spans[start-1][1] > spans[start][0] or word_edge(text, start-1)):
            continue
        if end < len(text) and (spans[end-1][1] > spans[end][0] or word_edge(text, end)):
            continue
        if key[0].isdigit() and numeric_suffix(text, start, spans, source):
            continue
        yield spans[start][0], spans[end-1][1]
        cursor = end


def syllables(word):
    word = word.lower().replace("'", "").replace("’", "")
    if word.endswith("e") and not re.search(r"[^aeiouy]le$", word):
        word = word[:-1]
    return D(max(1, len(re.findall("[aeiouy]+", word))))


def fixed(n):
    with localcontext() as ctx:
        # Decimal formatting rounds to the requested places independently of precision.
        ctx.rounding = ROUND_HALF_UP
        result = format(n, ".2f")
        return "0.00" if result == "-0.00" else result


def ratio(n, d):
    return fixed(n / d) if d else None


def calculate(data, *, allow_layout=True):
    """Keep multiline in-memory documents compatible. External JSON disallows controls."""
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return lint(data, allow_layout=allow_layout)


def lint(data, *, allow_layout=False):
    fields(data, "sections", "glossary forbidden jargon long_sentence_limit")
    sections = array(data["sections"])
    if not sections:
        raise ValueError("章节不能为空")
    threshold = limit(data.get("long_sentence_limit", 60))
    targets = {"section": set(), "figure": set()}
    for section in sections:
        fields(section, "id text", "figures")
        string(section["text"], allow_layout=allow_layout)
        for kind, ids in (("section", [section["id"]]), ("figure", array(section.get("figures", [])))):
            for key in ids:
                if identifier(key) in targets[kind]:
                    raise ValueError("章节或图号重复")
                targets[kind].add(key)

    terms = {}
    seen = set()
    glossary = data.get("glossary", {})
    if not isinstance(glossary, dict):
        raise ValueError("glossary 须为对象")
    for preferred, aliases in glossary.items():
        for key, term in phrases([preferred] + array(aliases), seen):
            terms[key] = (term, preferred)
    forbidden = list(phrases(data.get("forbidden", CLAIMS), set()))
    jargon = list(phrases(data.get("jargon", JARGON), set()))
    alerts = []
    usage = {}
    words = sentences = sounds = passive = D(0)
    chars = cjk_sentences = long_count = jargon_count = D(0)

    for section in sections:
        raw = section["text"]
        # NUL is forbidden in input. A mask must never join phrases on either side.
        masked = mask_literals(raw)
        offset = 0
        for number, row in enumerate(masked.splitlines(keepends=True), 1):
            line = row.rstrip("\r\n")

            def location(start, end):
                return dict(section=section["id"], line=number, column=start+1,
                            offset=offset+start, end=offset+end)

            def warn(code, detail, start, end):
                alerts.append(dict(level="CRITICAL" if code == "FORBIDDEN" else "WARN",
                                   code=code, detail=detail, **location(start, end)))

            view = normalized(line)
            for key, term in forbidden:
                for span in matches(view, key, line):
                    warn("FORBIDDEN", term, *span)
            for key, (term, preferred) in terms.items():
                for span in matches(view, key, line):
                    usage.setdefault(preferred, []).append((term, location(*span)))
                    if term != preferred:
                        warn("DEPRECATED", f"{term} → {preferred}", *span)
            for hit in re.finditer(REFERENCE, line, re.I | re.ASCII):
                kind, key = hit.groups()[:2] if hit[1] else hit.groups()[2:]
                if key not in targets[kind.lower()]:
                    warn("BROKEN_REFERENCE", hit.group(), *hit.span())

            prose = re.sub(REFERENCE, lambda m: "\0" * len(m.group()), line, flags=re.I | re.ASCII)
            prose_view = view if prose == line else normalized(prose)
            for key, _ in jargon:
                jargon_count += D(sum(1 for _ in matches(prose_view, key, prose)))
            passive += D(len(re.findall(PASSIVE, prose, re.I | re.ASCII)))
            for part in re.finditer(r"[^.!?。！？]+", prose):
                tokens = re.findall(WORD, part.group())
                if tokens:
                    sentences += D(1)
                    words += D(len(tokens))
                    sounds += sum(map(syllables, tokens), D(0))
                count = D(len(re.findall(CJK, part.group())))
                if count:
                    chars += count
                    cjk_sentences += D(1)
                    if count > threshold:
                        long_count += D(1)
                        start = part.start() + re.search(CJK, part.group()).start()
                        warn("LONG_SENTENCE", f"{count} 字", start, part.end())
            offset += len(row)

    for preferred, occurrences in usage.items():
        if len({term for term, _ in occurrences}) > 1:
            for term, loc in occurrences:
                alerts.append(dict(level="WARN", code="MIXED_TERM",
                                   detail=f"{term}（推荐 {preferred}）", **loc))
    order = {s["id"]: i for i, s in enumerate(sections)}
    alerts.sort(key=lambda a: (order[a["section"]], a["offset"], a["code"]))
    # Common denominator avoids premature rounding of the two component ratios.
    grade = ratio(D("0.39") * words * words + D("11.8") * sounds * sentences
                  - D("15.59") * words * sentences, words * sentences)
    metrics = dict(english_words=int(words), english_sentences=int(sentences),
                   syllables=int(sounds), fk_grade=grade, cjk_chars=int(chars),
                   cjk_sentences=int(cjk_sentences), cjk_average=ratio(chars, cjk_sentences),
                   long_sentences=int(long_count), long_ratio=ratio(long_count, cjk_sentences),
                   passive_hits=int(passive), passive_density=ratio(passive, words),
                   jargon_hits=int(jargon_count), jargon_density=ratio(jargon_count, words + chars))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, long_sentence_limit=int(threshold),
                metrics=metrics, alerts=alerts)


def build_demo_data():
    return dict(glossary={"控制台": ["控制面板"]}, sections=[
        dict(id="1", figures=["1"], text="控制台见图 [figure:1]。“零故障”仅作为反例。\nThe file is saved."),
        dict(id="2", text="控制面板支持闭环管理，见 [section:3]。\n100% guaranteed!\n"
             "操作人员应在提交前逐项核对文档中的术语和相关说明，确认每个章节引用的图表均已更新并且所有修改均已通过内部复核后再提交发布申请。")])


def render_markdown(report):
    lines = [f"# {TITLE}", "", POLICY, NOTICE, "",
             f"长句判定为超过 {report['long_sentence_limit']} 字。", "",
             "## 可读性", "", "|指标|值|", "|---|---:|"]
    labels = ["英文词数", "英文句数", "估计音节", "FK 年级", "中日韩字符", "中日韩句数",
              "平均句长", "长句数", "长句占比", "被动命中", "被动密度", "行话命中", "行话密度"]
    for label, value in zip(labels, report["metrics"].values()):
        lines.append(f"|{label}|{value if value is not None else '无样本'}|")
    lines += ["", "## 质检提示", ""]
    for a in report["alerts"]:
        detail = re.sub(r"([\\\x60*_<>[\]()#!|~&])", r"\\\1", a["detail"])
        lines.append(f"- **{a['level']}** {a['code']} 章节 `{a['section']}` 第 {a['line']} 行"
                     f"第 {a['column']} 列 [{a['offset']}, {a['end']})　{detail}")
    return "\n".join(lines if report["alerts"] else lines + ["无预警。"])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def invalid_constant(_):
    raise ValueError("不支持非有限数")


def json_decimal(token):
    # JSON has already validated the token. Zero needs no representable exponent.
    if re.fullmatch(r"-?0(?:\.0+)?[eE][+-]?[0-9]+", token):
        return D(0)
    try:
        return D(token)
    except DecimalException:
        raise ValueError("JSON 数值超出 Decimal 表示范围") from None


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，仅单独的 - 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="禁用语命中时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            # Check the original argument before Path normalizes ./- to -.
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_float=json_decimal, parse_int=D,
                              parse_constant=invalid_constant, object_pairs_hook=unique_object)
        report = calculate(data, allow_layout=args.demo)
        print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
