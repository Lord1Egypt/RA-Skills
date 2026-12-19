#!/usr/bin/env python3
"""Check how extractable a page/article is for AI answer engines.

Analyses a local .md/.html/.txt file or an http(s) URL for the signals
that help ChatGPT/Claude/Perplexity-style answers quote it: a direct-
answer opening, question headings, scannable chunks, lists/tables, FAQ,
entity definitions, statistics/citations, and author/date signals.
Outputs a 0-100 score with itemized findings (severity/evidence/fix).

Python 3 standard library only. Examples:
  python3 check_extractability.py article.md --out report.json --md report.md
  python3 check_extractability.py https://YOUR-SITE-URL/page --md report.md

On Windows, use `py -3` instead of `python3`.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser

# ------------------------------------------------------------ text metrics
CJK_RE = re.compile(r"[㐀-鿿豈-﫿぀-ヿ가-힯]")
LATIN_WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*")


def count_units(text):
    """Word count where each CJK character counts as one word."""
    return len(CJK_RE.findall(text)) + len(LATIN_WORD_RE.findall(text))


def clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


# ------------------------------------------------------------ doc parsing
# Doc model: {title, headings:[(level,text)], paragraphs:[str],
#             list_items:int, tables:int, links:int, meta:{}, schema_text:str}

def parse_markdown(text):
    doc = {"title": "", "headings": [], "paragraphs": [], "list_items": 0, "tables": 0, "links": 0, "meta": {},
           "schema_text": "", "extra_text": ""}
    doc["links"] = len(re.findall(r"\[[^\]]+\]\([^)]+\)", text))
    in_table = False
    paragraph = []

    def flush():
        if paragraph:
            doc["paragraphs"].append(clean(" ".join(paragraph)))
            paragraph.clear()

    for line in text.splitlines():
        stripped = line.strip()
        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            flush()
            level, title = len(heading.group(1)), clean(heading.group(2))
            doc["headings"].append((level, title))
            if level == 1 and not doc["title"]:
                doc["title"] = title
            in_table = False
        elif re.match(r"^([-*+]|\d+[.)])\s+", stripped):
            flush()
            doc["list_items"] += 1
            doc["extra_text"] += " " + stripped
            in_table = False
        elif stripped.startswith("|") and stripped.endswith("|"):
            flush()
            doc["extra_text"] += " " + stripped
            if not in_table:
                doc["tables"] += 1
                in_table = True
        elif not stripped:
            flush()
            in_table = False
        elif stripped.startswith((">", "```", "---", "![", "<!--")):
            flush()
        else:
            paragraph.append(stripped)
    flush()
    doc["paragraphs"] = [p for p in doc["paragraphs"] if p]
    return doc


def parse_text(text):
    paragraphs = [clean(p) for p in re.split(r"\n\s*\n", text) if clean(p)]
    title = paragraphs[0] if paragraphs and count_units(paragraphs[0]) <= 20 else ""
    return {"title": title, "headings": [], "paragraphs": paragraphs,
            "list_items": 0, "tables": 0, "links": 0, "meta": {},
            "schema_text": "", "extra_text": ""}


class _HTMLDoc(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "aside"}
    BLOCKS = {"p", "li", "td", "th", "blockquote", "figcaption", "dd", "dt"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.doc = {"title": "", "headings": [], "paragraphs": [],
                    "list_items": 0, "tables": 0, "links": 0,
                    "meta": {}, "schema_text": "", "extra_text": ""}
        self._skip_depth = 0
        self._capture = None        # (kind, level) currently capturing
        self._buffer = []
        self._schema = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and "ld+json" in (attrs.get("type") or ""):
            self._capture, self._buffer = ("schema", 0), []
            return
        if tag in self.SKIP:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag == "meta":
            key = attrs.get("name") or attrs.get("property") or ""
            if key and attrs.get("content"):
                self.doc["meta"][key.lower()] = attrs["content"]
        elif tag == "a" and attrs.get("href"):
            self.doc["links"] += 1
        elif tag == "table":
            self.doc["tables"] += 1
        elif tag == "li":
            self.doc["list_items"] += 1
            self._capture, self._buffer = ("block", 0), []
        elif re.fullmatch(r"h[1-6]", tag) or tag == "title":
            level = 0 if tag == "title" else int(tag[1])
            self._capture, self._buffer = ("heading", level), []
        elif tag in self.BLOCKS:
            self._capture, self._buffer = ("block", 0), []

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._capture is None:
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if self._capture is None:
            return
        kind, level = self._capture
        text = clean(" ".join(self._buffer))
        if kind == "schema" and tag == "script":
            self._schema.append(text)
            self._capture = None
        elif kind == "heading" and (tag == "title" or re.fullmatch(r"h[1-6]", tag)):
            if text:
                if level == 0:
                    self.doc["title"] = text
                else:
                    self.doc["headings"].append((level, text))
                    if level == 1 and not self.doc["title"]:
                        self.doc["title"] = text
            self._capture = None
        elif kind == "block" and tag in self.BLOCKS:
            if text:
                self.doc["paragraphs"].append(text)
            self._capture = None

    def handle_data(self, data):
        if self._capture is not None and data.strip():
            self._buffer.append(data.strip())


def parse_html(html):
    parser = _HTMLDoc()
    parser.feed(html)
    parser.doc["schema_text"] = " ".join(parser._schema)
    return parser.doc


def load_input(source, timeout=15.0):
    """Return (doc, kind) for a URL or local file path."""
    if re.match(r"https?://", source):
        request = urllib.request.Request(
            source, headers={"User-Agent": "answer-ready-content/1.0 "
                                           "(extractability checker)"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read().decode("utf-8", errors="replace")
                final_url = response.geturl()
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"fetching {source} failed: HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise RuntimeError(f"fetching {source} failed: {exc}") from exc
        return parse_html(raw), f"url ({final_url})"
    try:
        with open(source, "r", encoding="utf-8", errors="replace") as handle:
            raw = handle.read()
    except OSError as exc:
        raise RuntimeError(f"cannot read {source}: {exc}") from exc
    lowered = source.lower()
    if lowered.endswith((".html", ".htm")):
        return parse_html(raw), "html file"
    if lowered.endswith((".md", ".markdown")):
        return parse_markdown(raw), "markdown file"
    if lowered.endswith(".txt"):
        return parse_text(raw), "text file"
    # Unknown extension: sniff.
    if re.search(r"<(html|body|h1|p)[\s>]", raw, re.I):
        return parse_html(raw), "html (sniffed)"
    if re.search(r"^#{1,6}\s", raw, re.M):
        return parse_markdown(raw), "markdown (sniffed)"
    return parse_text(raw), "text (sniffed)"


# ------------------------------------------------------------ signals
EN_QUESTION_STARTERS = ("how", "what", "why", "when", "where", "who",
                        "which", "can", "could", "does", "do", "is", "are",
                        "should", "will")
ZH_QUESTION_MARKERS = ("如何", "什麼", "什么", "為什麼", "为什么", "怎麼",
                       "怎么", "哪些", "哪裡", "哪里", "是否", "能不能",
                       "可不可以", "多少", "幾", "几")


def is_question_heading(text):
    stripped = text.strip()
    if stripped.endswith(("?", "？")):
        return True
    first = re.split(r"[\s:：]", stripped.lower(), maxsplit=1)[0]
    if first in EN_QUESTION_STARTERS:
        return True
    if any(marker in stripped for marker in ZH_QUESTION_MARKERS):
        return True
    return stripped.endswith(("嗎", "吗"))


EN_DEFINITION_RE = re.compile(
    r"\b([A-Z][A-Za-z0-9&'’-]*(?:\s+[A-Za-z0-9&'’-]+){0,3})\s+"
    r"(?:is|are|refers to|means)\s+(?:a|an|the)\b")
ZH_DEFINITION_RE = re.compile(
    r"([^\s，。：；、！？「」『』]{2,14}?)(?:指的是|是指|稱為|称为|是)(?=[^\s，。])")
ZH_DEF_STOP = ("這", "这", "那", "它", "他", "她", "我", "你", "就", "也", "都", "不")


def find_definitions(text):
    found = [m.group(0) for m in EN_DEFINITION_RE.finditer(text)]
    for match in ZH_DEFINITION_RE.finditer(text):
        subject = match.group(1)
        if not subject.startswith(ZH_DEF_STOP) and "的" not in subject[-3:]:
            found.append(match.group(0))
    return found


STAT_RE = re.compile(
    r"\d+(?:[.,]\d+)?\s*(?:%|percent|USD|NT\$|US\$|\$|元|萬|万|億|亿|倍|"
    r"kg|km|cm|mm|hours?|minutes?|days?|小時|小时|分鐘|分钟|天|年|人|家|款)")
SOURCE_MARKERS = ("according to", "research shows", "study", "survey",
                  "根據", "根据", "研究顯示", "研究显示", "調查", "调查",
                  "資料來源", "数据来源", "來源：", "来源：")
FAQ_HEADING_RE = re.compile(r"faq|frequently asked|常見問題|常见问题|問與答|问与答", re.I)
QA_PAIR_RE = re.compile(r"(?:^|\s)(?:Q|問|问)\s*[:：].{0,200}?(?:A|答)\s*[:：]", re.S)
AUTHOR_RE = re.compile(
    r"(?:\bBy\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?|作者\s*[:：]|撰文\s*[:：/／]|"
    r"文\s*[/／]\s*\S+)")
DATE_RE = re.compile(
    r"(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日|"
    r"(?:January|February|March|April|May|June|July|August|September|"
    r"October|November|December)\s+\d{1,2},?\s+\d{4})")


# ------------------------------------------------------------ analysis

def analyse(doc):
    paragraphs = doc["paragraphs"]
    headings = doc["headings"]
    full_text = clean(" ".join([doc["title"]]
                               + [t for _, t in headings] + paragraphs
                               + [doc.get("extra_text", "")]))
    para_units = [count_units(p) for p in paragraphs]
    word_count = count_units(full_text)

    findings = []

    def add(fid, category, title, points, max_points, evidence, fix):
        ratio = points / max_points if max_points else 1
        severity = ("info" if ratio >= 0.999 else
                    "minor" if ratio >= 0.5 else
                    "major" if ratio > 0 else "critical")
        findings.append({
            "id": fid, "category": category, "title": title,
            "severity": severity, "points": round(points, 1),
            "max_points": max_points, "evidence": evidence, "fix": fix})

    # 1. Direct-answer opening (20)
    first = paragraphs[0] if paragraphs else ""
    first_units = count_units(first)
    opening_defs = find_definitions(" ".join(paragraphs[:2]))
    points = 0
    if first:
        points += 8 if 20 <= first_units <= 120 else 4
    if opening_defs:
        points += 8
    if first and first_units <= 160:
        points += 4
    add("direct-answer-opening", "opening", "Direct-answer opening",
        points, 20,
        (f"First paragraph: {first_units} words/chars; "
         f"definition-like sentence in first 2 paragraphs: "
         f"{'yes (' + opening_defs[0][:60] + ')' if opening_defs else 'no'}"),
        "Open with the answer itself in 1-3 sentences (what it is / the "
        "bottom line) before background or storytelling; AI answers quote "
        "the opening chunk most.")

    # 2. Heading structure (20)
    question_headings = [t for _, t in headings if is_question_heading(t)]
    q_ratio = len(question_headings) / len(headings) if headings else 0
    skips = sum(1 for (a, _), (b, _) in zip(headings, headings[1:]) if b > a + 1)
    points = (8 if len(headings) >= 3 else 4 if headings else 0)
    points += 8 * min(1.0, q_ratio / 0.3) if headings else 0
    points += 4 if headings and skips == 0 else 0
    add("heading-structure", "structure", "Heading structure & question headings",
        points, 20,
        (f"{len(headings)} headings, {len(question_headings)} phrased as "
         f"questions ({q_ratio:.0%}), {skips} hierarchy skip(s)"),
        "Use H2/H3 headings phrased the way people ask (How…? / 如何…？), "
        "one topic per section, no skipped levels.")

    # 3. Scannable chunks (15)
    long_paras = sum(1 for u in para_units if u > 150)
    long_ratio = long_paras / len(para_units) if para_units else 1
    avg_units = sum(para_units) / len(para_units) if para_units else 0
    points = (4 if doc["list_items"] >= 3 else 2 if doc["list_items"] else 0)
    points += 4 if doc["tables"] >= 1 else 0
    points += 7 * (1 - long_ratio) if para_units else 0
    add("scannable-chunks", "structure", "Scannable chunks (lists, tables, short paragraphs)",
        points, 15,
        (f"{doc['list_items']} list items, {doc['tables']} table(s); "
         f"avg paragraph {avg_units:.0f} words/chars, "
         f"{long_ratio:.0%} over 150"),
        "Break walls of text into short paragraphs; put comparisons in a "
        "table and steps/options in a list — these extract cleanly.")

    # 4. FAQ (10)
    faq_heading = any(FAQ_HEADING_RE.search(t) for _, t in headings)
    qa_pairs = len(QA_PAIR_RE.findall(full_text))
    points = 10 if (faq_heading or qa_pairs >= 2) else 5 if qa_pairs == 1 else 0
    add("faq", "content", "FAQ block", points, 10,
        (f"FAQ heading: {'yes' if faq_heading else 'no'}; "
         f"Q/A pairs found: {qa_pairs}"),
        "Add a short FAQ answering the real follow-up questions, each "
        "answer self-contained in 1-3 sentences.")

    # 5. Entity / definition signals (10)
    definitions = find_definitions(full_text)
    points = 10 if len(definitions) >= 3 else 6 if definitions else 0
    add("definitions", "content", "Entity definitions", points, 10,
        (f"{len(definitions)} definition-like sentence(s)"
         + (f", e.g. “{definitions[0][:60]}”" if definitions else "")),
        "Define key terms explicitly (“X is …” / 「X 是…」) the first time "
        "they appear so an answer engine can lift the definition.")

    # 6. Statistics & citations (15)
    stats = STAT_RE.findall(full_text)
    sources = [m for m in SOURCE_MARKERS if m.lower() in full_text.lower()]
    points = (6 if len(stats) >= 3 else 3 if stats else 0)
    points += 5 if sources else 0
    points += 4 if doc["links"] >= 2 else 2 if doc["links"] == 1 else 0
    add("stats-citations", "evidence", "Statistics & citations", points, 15,
        (f"{len(stats)} number(s) with units/%; source mentions: "
         f"{', '.join(sources) if sources else 'none'}; "
         f"{doc['links']} link(s)"),
        "Add real, checkable numbers with their source named and linked. "
        "Never invent statistics — leave a marked placeholder instead.")

    # 7. Author / date (10)
    meta = doc["meta"]
    author = bool(AUTHOR_RE.search(full_text) or meta.get("author")
                  or '"author"' in doc["schema_text"])
    date = bool(DATE_RE.search(full_text)
                or any("date" in k or "time" in k for k in meta)
                or "datePublished" in doc["schema_text"])
    points = (5 if author else 0) + (5 if date else 0)
    add("author-date", "trust", "Author & date signals", points, 10,
        f"Author signal: {'yes' if author else 'no'}; date signal: "
        f"{'yes' if date else 'no'}",
        "Show who wrote it and when it was published/updated (byline + "
        "date, plus meta/schema where possible) — a trust signal for "
        "both readers and answer engines.")

    score = round(sum(f["points"] for f in findings))
    grade = ("A" if score >= 85 else "B" if score >= 70 else
             "C" if score >= 55 else "D" if score >= 40 else "F")
    metrics = {
        "word_count_cjk_aware": word_count,
        "headings": len(headings),
        "question_headings": len(question_headings),
        "question_heading_ratio": round(q_ratio, 3),
        "heading_hierarchy_skips": skips,
        "paragraphs": len(paragraphs),
        "avg_paragraph_units": round(avg_units, 1),
        "paragraphs_over_150_ratio": round(long_ratio, 3),
        "list_items": doc["list_items"],
        "tables": doc["tables"],
        "links": doc["links"],
        "definition_signals": len(definitions),
        "statistic_signals": len(stats),
        "faq_heading": faq_heading,
        "qa_pairs": qa_pairs,
        "author_signal": author,
        "date_signal": date,
        "first_paragraph_units": first_units,
    }
    return {"score": score, "max_score": 100, "grade": grade,
            "title": doc["title"], "metrics": metrics, "findings": findings}


def render_markdown(report):
    lines = [f"# Extractability report: {report['title'] or report['input']}",
             "",
             f"- Input: `{report['input']}` ({report['input_kind']})",
             f"- **Score: {report['score']}/100 (grade {report['grade']})**",
             "- Scope: this score measures ONLY how extractable this "
             "one page/article is as an AI answer (answer-first "
             "structure, headings, lists/tables, length, author/date "
             "signals). It does not measure site-wide technical "
             "readiness, so it can be much lower than the audit "
             "overall score for the same site.",
             f"- Word count (CJK-aware): "
             f"{report['metrics']['word_count_cjk_aware']}",
             "",
             "## Metrics",
             "",
             "| Metric | Value |",
             "|---|---|"]
    for key, value in report["metrics"].items():
        lines.append(f"| {key} | {value} |")
    lines += ["", "## Findings", ""]
    rank = {"critical": 0, "major": 1, "minor": 2, "info": 3}
    for finding in sorted(report["findings"],
                          key=lambda f: (rank[f["severity"]], -f["max_points"])):
        lines += [f"### [{finding['severity'].upper()}] {finding['title']} "
                  f"({finding['points']}/{finding['max_points']})",
                  "",
                  f"- Evidence: {finding['evidence']}",
                  f"- Fix: {finding['fix']}",
                  ""]
    return "\n".join(lines).rstrip() + "\n"


def check(source, timeout=15.0):
    doc, kind = load_input(source, timeout=timeout)
    report = analyse(doc)
    report["input"] = source
    report["input_kind"] = kind
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Score how extractable a page/article is for AI "
                    "answer engines (0-100, itemized findings).")
    parser.add_argument("input", help="local .md/.html/.txt file or http(s) URL")
    parser.add_argument("--out", metavar="FILE", help="write JSON report to FILE")
    parser.add_argument("--md", metavar="FILE", help="write Markdown report to FILE")
    parser.add_argument("--timeout", type=float, default=15.0,
                        help="fetch timeout in seconds (default 15)")
    args = parser.parse_args(argv)

    try:
        report = check(args.input, timeout=args.timeout)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8") as handle:
                json.dump(report, handle, ensure_ascii=False, indent=2)
                handle.write("\n")
        except OSError as exc:
            print(f"error: cannot write {args.out}: {exc}", file=sys.stderr)
            return 2
    if args.md:
        try:
            with open(args.md, "w", encoding="utf-8") as handle:
                handle.write(render_markdown(report))
        except OSError as exc:
            print(f"error: cannot write {args.md}: {exc}", file=sys.stderr)
            return 2
    if not args.out and not args.md:
        print(render_markdown(report))
    print(f"Score {report['score']}/100 (grade {report['grade']}) · "
          f"{report['input']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
