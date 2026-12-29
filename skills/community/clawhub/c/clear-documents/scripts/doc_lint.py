#!/usr/bin/env python3
"""doc_lint.py - mechanical checks for a document someone will read without you there.

Usage:
  python3 doc_lint.py FILE.pdf [options]

Needs PyMuPDF (pip install pymupdf). It reads the PDF and any jargon file you
name, writes nothing and makes no network calls.

For each page it prints the title it found (the largest words on the page,
skipping big-number callouts such as "£26,000 installed"), the word count and
these flags:

  TOPIC   the title reads as a label ("Pricing", "Overview"), is under five
          words, or no title stands out from the body text. Write the page's
          takeaway as a sentence.
  SMALL   small type that is a footnote (a line starting with *, a dagger, or
          a raised or superscript number), or a small sentence about terms or
          conditions ("Prices exclude VAT.", "Savings are valued at 25p per
          kWh"). Move it next to the number it qualifies, at body size.
  SMALL?  other small type with figures, terms or a condition phrase that
          isn't a short label: a line opening with a terms word ("+VAT",
          "Per user, billed annually"), a label naming a condition ("Minimum
          12-month term"), a longer line with figures, or a footer with terms
          words ("Annual report 2026"). Read each one. A running footer that
          names the document is fine. A term is not.
          Short labels (chart subtitles, axis titles), sources, page numbers
          and company registration numbers raise nothing. A table row (two or
          more numbers in cells to its right) and any page from the first one
          whose title starts with "Appendix" only flag footnotes, source lines
          stating money terms and, in a table, a full sentence of terms ending
          in a full stop.
  LONG    a sentence over the word limit (default 25).
  JARGON  a word from the jargon list. Replace it, or explain it once.
  PUNCT   a colon, semicolon or em dash, only when you turn that house rule on.
  NOTEXT  a page with no readable text (an image or a scan). Check it by eye.

Then it prints the headline test (every title in page order) and totals.

Options:
  --jargon a,b,c        extra jargon words or phrases, comma separated
  --jargon-file PATH    extra jargon, one per line, # for comments
  --no-default-jargon   use only your own jargon list
  --skip REGEX          text to remove before checking, such as a running
                        header. Only the matched text is removed, so a caveat
                        sharing the footer line is still checked. Repeatable,
                        case-insensitive. The totals say how much was removed.
  --allow-small REGEX   small lines that are fine (a line repeated at body size
                        elsewhere). Repeatable.
  --small-ratio N       text at or below N times the body size is small
                        (default 0.95). The body size is set once for the
                        whole document: the most common page body size (larger on a tie),
                        leaving out titles, footers, footnotes and appendix
                        pages when measuring each page.
  --max-words N         sentence length that triggers LONG (default 25)
  --ban-colons, --ban-semicolons, --ban-dashes
                        house rules, off by default. Times (9:30), ratios,
                        URLs and mailto links are ignored.
  --json                print the findings as JSON instead of text

Exit code 0 means no gating flags, 1 means at least one SMALL or banned PUNCT
flag, 2 means bad usage or an unreadable file. TOPIC, SMALL?, LONG, JARGON and
NOTEXT are warnings. Read each one and fix it or keep it for a reason.

The checks are heuristics, so read the headline list and the small print
yourself. Known limits: a title that starts with a number can be taken for a
callout when a heading-sized line sits below it, and a letterhead set larger
than the title is taken as the title; a caveat written without figures or
terms words passes; in two columns, a note level with a table row
in the other column is read as part of that row; and a one-page document with
more footnote or lead-paragraph text than body text takes that size as its
body.
A clean run is a floor. The judgement checks (the Big Idea, so-what, vertical
logic, whether the reader can decide alone) still need a person or a cold
reader.
"""
import argparse
import json
import re
import statistics
import sys
import unicodedata

try:
    import pymupdf
except ImportError:  # older installs expose the same API as fitz
    try:
        import fitz as pymupdf
    except ImportError:
        pymupdf = None

TOPIC_TITLES = {
    "overview", "introduction", "summary", "executive summary", "pricing", "price", "prices", "fees",
    "investment", "next steps", "about us", "who we are", "options", "your options", "background",
    "findings", "key findings", "recommendations", "conclusion", "conclusions", "timeline", "terms",
    "terms and conditions", "contents", "method", "methodology", "results", "approach", "scope",
    "quote", "proposal", "appendix", "agenda", "objectives", "the problem", "the solution",
    "our solution", "why us", "costs", "budget", "risks", "status", "progress", "update",
}

DEFAULT_JARGON = [
    "leverage", "synergy", "synergies", "holistic", "robust", "seamless", "best-in-class",
    "world-class", "cutting-edge", "end-to-end", "utilise", "utilize", "facilitate", "paradigm",
    "stakeholder", "stakeholders", "deliverables", "actionable", "value-add", "bandwidth",
    "going forward", "move the needle", "circle back", "low-hanging fruit", "best practice",
    "kpi", "kpis", "roi", "cta", "sla", "b2b", "b2c", "tco", "yoy",
]

# Phrases that make small type a caveat wherever it sits.
CAVEAT = re.compile(
    r"(\bassum(e|es|ed|ing)\b|minimum\s+(\d+[- ]?(day|week|month|year)s?\s+)?"
    r"(term|order|spend|period|charge|contract)|\d+[- ]?(months?|years?)\s+minimum|\bmin\.?\s+(\d+[- ]?(months?|years?)|term)|"
    r"lock-?in|valid (until|for)|expires?\b|expiry|cancel(lation)? (fee|charge|notice)|cancel (at|with|by|anytime)|"
    r"\d+ (days?|weeks?|months?)'? notice|notice period|not profit|before (your|costs|materials|expenses)|"
    r"subject to|only if|unless|auto-?renew|renews\b|in advance|non-refundable|counted from|from month|"
    r"based on|(valued|calculated|counted|estimated|priced|measured) at|at today's|"
    r"\d+[- ]?(month|year) (contract|agreement|commitment|term)|contract (term|length|period|ends|runs)|"
    r"early exit|deposit (of|is|due))",
    re.I)
# Money words. A small sentence with a verb and one of these is a caveat ("Prices exclude VAT").
MONEY = re.compile(
    r"([£$€¥]|\bvat\b|\btax|profit|revenue|\bsales\b|\bfees?\b|\bcosts?\b|\bprices?\b|\bpay(ment|able)?\b|"
    r"\bcharges?\b|deposit|refund|invoice|gross|\bnet\b|savings?\b)", re.I)
# Money words that make a small sentence a term ("Prices exclude VAT."). A
# small sentence about results ("Option B saves £20,000 a year") is only listed.
TERMS_MONEY = re.compile(r"(\bvat\b|\btax|\bprices?\b|\bfees?\b|\bcosts?\b|\bcharges?\b|deposit|payment|"
                         r"payable|\bpay\b|refund|invoice|profit|revenue|gross|\bnet\b)", re.I)
# Terms words. Small text with one of these is listed as SMALL? for a person to read.
STRONG = re.compile(
    MONEY.pattern + r"|(%|recommend|\bterms?\b|deadline|includ|exclud|\bexcl\b|\bincl\b|\bper\b|\bonly\b|annual|"
    r"yearly|monthly|billed|\bdue\b|\brate\b|\bplan\b|\bheld\b|rolling|estimate|forecast|scenario|agreement|"
    r"increase|commitment|introductory|goes up|ris(es|ing) to|lease|finance|tariff|contract|renew|guarantee|"
    r"liab|cancel|notice|minimum|valid)", re.I)
# Figures and periods. Chart subtitles and table rows are full of these.
WEAK = re.compile(r"(\d|month|year|week)", re.I)
VERB = re.compile(
    r"\b(is|are|was|were|be|been|will|would|may|can|could|must|should|has|have|had|does|do|assumes?|"
    r"includes?|excludes?|applies|apply|covers?|means?|counts?|starts?|ends?|pays?|paid|holds?|runs?|"
    r"changes?|stays?|rises?|falls?|goes|go|uses?|requires?|depends?|varies|vary)\b", re.I)
# A small line that opens with one of these is a price or terms condition.
TERMS_LEAD = re.compile(r"^\W*(\+|plus|excl|excluding|exclusive|incl|including|per|billed|payable|payment|"
                        r"first|then|after|from|until|rolling|lease|finance|deposit|quote held|prices? held)\b", re.I)
# A footnote marker at the start of a small line ties it to a figure elsewhere.
FOOTNOTE = re.compile("^\\s*([*\u2020\u2021\u00a7\u00b9\u00b2\u00b3\u2070-\u2079]|\\(\\d\\)|\\[\\d\\])\\s*")
# Company registration phrases are legal boilerplate. Only the phrase and its number are ignored.
COMPANY = re.compile(r"(registered (in|office|number)( \w+)?|company (no|number|reg\w*)|vat (no|number|reg\w*))"
                     r"[\s.:]*[A-Z]{0,2}[\d ]{6,}", re.I)
DOMAIN = re.compile(r"\b(?:https?://)?(?:www\.)?[\w-]+(?:\.[\w-]+)*\.(?:com|net|org|io|co|uk|ca|au|de|fr|eu|info|biz)\b\S*",
                    re.I)
MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
DATE = re.compile(r"\b\d{1,2} (" + MONTHS + r") \d{4}\b|\b(" + MONTHS + r") \d{1,2},? \d{4}\b", re.I)
# A source, page number or copyright at the start of a clause may stay small. Only
# that phrase is exempt, up to the first separator. The rest is still checked.
SOURCE_PREFIX = re.compile(r"^\s*(?:(?:sources?|data from|figures from|built from|copyright)\b|page \d+|\u00a9)", re.I)
CLAUSE_SPLIT = re.compile(r"(?<=[.!?])\s+|\s+[|\u2022\u00b7\u2013\u2014-]\s+|;\s+")
# Full stops after these abbreviations don't end a clause ("Excl. VAT").
ABBREVIATION = re.compile(r"\b(excl|incl|inc|min|max|approx|ex|no|vs|est)\.", re.I)
PUNCT_SAFE = re.compile(r"\d:\d|https?:|mailto:|www\.", re.I)
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
BULLET_SPLIT = re.compile(r"\n\s*(?:[\u2022\u25aa\u25e6\u2023\u00b7*\-\u2013]|\d{1,2}[.)])\s+|[\u2022\u25aa\u25e6\u2023]")
# A table cell holds one number, or a short list of them ("54, 60, 66"). Phone
# numbers ("01632 960000") and dotted dates ("10.12.2026") are not cells.
CELL = re.compile(r"\s*[£$€¥]?\d{1,3}(,\d{3})*(\.\d+)?%?(,?\s+[£$€¥]?\d{1,3}(,\d{3})*(\.\d+)?%?)*\s*")
# A big-number callout starts with a figure ("£26,000 installed", "About 60%").
LEAD_FIGURE = re.compile(r"^\s*((about|around|over|under|nearly|almost|up to)\s+)?[£$€¥+\-~]?\d", re.I)
FIGURE = re.compile(r"[\d£$€¥]")
FOOTER_ZONE = 0.88  # below this share of the page height counts as footer


def load_jargon(args):
    words = [] if args.no_default_jargon else list(DEFAULT_JARGON)
    words += [w.strip().lower() for w in args.jargon.split(",") if w.strip()]
    if args.jargon_file:
        with open(args.jargon_file, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line and not line.startswith("#"):
                    words.append(line.lower())
    return sorted(set(words))


def clean(text):
    # NFKC turns typographic ligatures (the single "fi" glyph in "profit") back
    # into plain letters, so word checks don't miss them.
    return unicodedata.normalize("NFKC", text)


def page_spans(page, skips):
    """(size, text, bbox, baseline y) for every non-empty text span, with --skip text removed."""
    out, removed = [], 0
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for index, span in enumerate(line["spans"]):
                # Typed superscript marks (¹ ² ³) would become plain digits in
                # clean(), so mark them as a footnote first.
                text = clean(re.sub("^(\\s*)[\u00b9\u00b2\u00b3\u2070-\u2079]+", "\\1* ", span["text"]))
                for pattern in skips:
                    text, n = pattern.subn("", text)
                    removed += n
                text = text.strip()
                if not text:
                    continue
                baseline = span["origin"][1]
                after = line["spans"][index + 1] if index + 1 < len(line["spans"]) else None
                raised = after is not None and span["size"] < after["size"] * 0.9 and \
                    0 < after["origin"][1] - baseline <= 6
                if re.fullmatch(r"[\d*\u2020\u2021]+", text) and (span["flags"] & 1 or raised):
                    # A raised footnote mark ("1" set small above the line) marks the
                    # line it sits on as a footnote, so give it that line's baseline.
                    text = "*"
                    baseline = max(s["origin"][1] for s in line["spans"])
                out.append((round(span["size"], 1), text, span["bbox"], baseline))
    return out, removed


def body_weights(spans):
    """Characters of running text per type size on one page. Running text is a
    line of six or more words that isn't a footnote or a table row (two or more
    cells holding a single number each)."""
    lines = {}
    for sp in spans:
        lines.setdefault(round(sp[3] / 1.5), []).append(sp)
    weight = {}
    for line in lines.values():
        line.sort(key=lambda sp: sp[2][0])
        text = " ".join(sp[1] for sp in line)
        cells = sum(1 for sp in line if CELL.fullmatch(sp[1]))
        widely_spaced = len(line) >= 3 and all(b[2][0] - a[2][2] > 3 * b[0]
                                                       for a, b in zip(line, line[1:]))
        if len(text.split()) < 6 or FOOTNOTE.match(text) or cells >= 2 or widely_spaced:
            continue
        for sp in line:
            weight[sp[0]] = weight.get(sp[0], 0) + len(sp[1])
    return weight


def body_size(spans, weight=None):
    """The type size that carries the most running text. Falls back to the
    median size weighted by characters when there is no running text."""
    weight = body_weights(spans) if weight is None else weight
    if weight:
        return max(weight, key=weight.get)
    sizes = [sp[0] for sp in spans for _ in sp[1]]
    return statistics.median(sizes) if sizes else 0


def is_callout(text):
    """A big number with a few words, such as "£26,000" or "£26,000 installed,
    paid back in about 16 months". Short figure-led phrases can be callouts."""
    words = len(text.split())
    return bool(FIGURE.search(text)) and (words <= 3 or (LEAD_FIGURE.search(text) and words <= 10))


def find_title(spans, body):
    """The title is the largest words on the page. A callout level is skipped when
    it is clearly larger than a heading-sized level below it. Title lines are
    joined only while they follow each other closely. Returns "" when nothing
    stands out from the body text."""
    wordy = [sp for sp in spans if re.search(r"[A-Za-z]{3}", sp[1])] or spans
    sizes = sorted({sp[0] for sp in wordy}, reverse=True)
    while len(sizes) > 1:
        level = " ".join(sp[1] for sp in wordy if sp[0] == sizes[0])
        if is_callout(level) and sizes[0] >= sizes[1] * 1.2 and sizes[1] >= body * 1.3:
            sizes.pop(0)
        else:
            break
    biggest = sizes[0]
    top_words = sum(len(sp[1].split()) for sp in wordy if sp[0] >= biggest * 0.9)
    smaller = any(sp[0] < biggest * 0.9 for sp in wordy)
    if biggest <= body * 1.1 and not (smaller and top_words <= 25):
        # Nothing stands out from the body text. (A cover page, where the title
        # is most of the text, still has a title when anything smaller is present.)
        return "", biggest
    parts = sorted((sp for sp in wordy if biggest * 0.9 <= sp[0] <= biggest), key=lambda sp: (sp[3], sp[2][0]))
    chosen, last = [], None
    for sp in parts:
        if last is not None and sp[3] - last > biggest * 1.6:
            break
        chosen.append(sp)
        last = sp[3]
    return " ".join(sp[1] for sp in chosen), biggest


def small_lines(spans, limit, height):
    """Join small spans into lines. Spans share a line when their baselines are
    within 1.5pt and the gap between them is less than three times the type size.
    A line is a table row when it ends in two or more numbers, or its baseline
    also carries two or more numbers in other spans."""
    figure_only = [(sp[3], len(re.findall(r"\d[\d,.]*", sp[1])), sp[2][0]) for sp in spans if CELL.fullmatch(sp[1])]
    small = sorted((sp for sp in spans if sp[0] <= limit), key=lambda sp: (round(sp[3]), sp[2][0]))
    lines = []
    for sp in small:
        if lines:
            prev = lines[-1][-1]
            if abs(sp[3] - prev[3]) <= 1.5 and sp[2][0] - prev[2][2] < 3 * sp[0]:
                lines[-1].append(sp)
                continue
        lines.append([sp])
    out = []
    for line in lines:
        base = line[0][3]
        text = " ".join(sp[1] for sp in line)
        # Table cells come out as separate spans, so a row has numbers in other
        # spans on its baseline. A typed footnote is one run of text and never a row.
        numbers = sum(n for y, n, x0 in figure_only if abs(y - base) <= 1.5 and x0 > line[-1][2][2])
        row = base < height * FOOTER_ZONE and not FOOTNOTE.match(text) and numbers >= 2
        out.append((text, min(sp[2][1] for sp in line), row))
    return out


def small_flag(line, in_footer, table_row, appendix, allows):
    """Return "SMALL" for small type that is a footnote or a sentence about money
    or conditions, "SMALL?" for other small type with figures or terms that a
    person should read, or None for labels, table rows, sources, page numbers and
    registration lines. On appendix pages only footnotes count."""
    if any(a.search(line) for a in allows):
        return None
    marker = FOOTNOTE.match(line)
    text = line[marker.end():] if marker else re.sub(r"^\s*\d{1,2}[.)]?\s+(?=[A-Z])", "", line)
    text = DOMAIN.sub("", DATE.sub("", text))
    text = COMPANY.sub("", ABBREVIATION.sub(r"\1", text))
    result = None
    for raw in CLAUSE_SPLIT.split(text):
        clause = re.sub(r"\s+\d{1,3}\s*$", "", raw).strip(" ,.")
        if not re.search(r"[A-Za-z]{2}", clause):
            continue
        words = clause.split()
        verb = VERB.search(clause)
        terms = STRONG.search(clause) or WEAK.search(clause) or CAVEAT.search(clause)
        sentence = verb and (len(words) >= 5 or raw.rstrip().endswith("."))
        amount = re.search(r"[£$€¥]\s?\d|\d,\d{3}", clause)
        label = not verb and len(words) <= 8 and not TERMS_LEAD.search(clause) and not amount
        if SOURCE_PREFIX.search(clause):
            # A source line may name its data and period. It only counts when it
            # states something about the figures.
            if sentence and (CAVEAT.search(clause) or TERMS_MONEY.search(clause)):
                return "SMALL"
            if CAVEAT.search(clause):
                result = "SMALL?"
            continue
        if marker:
            return "SMALL"
        if re.match(r"^\s*\d{1,2}[.)]?\s+[A-Z]", line) and STRONG.search(clause):
            result = "SMALL?"
        if appendix or table_row:
            # Table rows and appendix pages only count a full sentence of terms.
            if not appendix and verb and raw.rstrip().endswith(".") and \
                    (CAVEAT.search(clause) or TERMS_MONEY.search(clause)):
                return "SMALL"
            continue
        if sentence and (CAVEAT.search(clause) or TERMS_MONEY.search(clause)):
            return "SMALL"
        if CAVEAT.search(clause) or (terms and (not label or (in_footer and STRONG.search(clause)))):
            result = "SMALL?"
    return result


def lint_page(page, args, jargon, skips, allows, doc_body, in_appendix=False):
    spans, removed = page_spans(page, skips)
    if not spans:
        return {"title": "", "words": 0, "body_pt": 0, "title_pt": 0, "skipped": removed,
                "flags": [("NOTEXT", "no text found. Check this page by eye, since images and scans aren't read.")]}
    # Every page is measured against the document's body size, so a cover, a
    # page that is mostly a table and a page of footnotes are judged alike.
    body = doc_body or body_size(spans)
    height = page.rect.height
    title, top = find_title(spans, body)
    words = sum(len(sp[1].split()) for sp in spans)
    flags = []

    norm = re.sub(r"[^a-z ]", "", title.lower()).strip()
    if not title:
        flags.append(("TOPIC", "no title found. Every page needs a takeaway title larger than the body text."))
    elif norm in TOPIC_TITLES or len(title.split()) < 5:
        flags.append(("TOPIC", f"title '{title}' reads as a label. Write the takeaway as a sentence."))

    appendix = in_appendix or bool(re.match(r"\W*appendix", title, re.I))
    for line, y0, table_row in small_lines(spans, body * args.small_ratio, page.rect.height):
        kind = small_flag(line, y0 > height * FOOTER_ZONE, table_row, appendix, allows)
        if kind == "SMALL":
            flags.append(("SMALL", f"'{line[:140]}' is small type but reads as a caveat or terms. "
                                   "Move it next to its number at body size."))
        elif kind == "SMALL?":
            flags.append(("SMALL?", f"'{line[:140]}' is small type with figures or terms. "
                                    "Read it. If it changes the decision, move it into the body."))

    for block in page.get_text("blocks"):
        if block[6] != 0:  # image block
            continue
        raw = clean(block[4])
        for pattern in skips:
            raw = pattern.sub("", raw)
        if not raw.strip():
            continue
        for item in BULLET_SPLIT.split(raw):
            item = re.sub(r"\s+", " ", item).strip()
            for sentence in SENTENCE_SPLIT.split(item):
                n = len(sentence.split())
                if n > args.max_words:
                    flags.append(("LONG", f"{n} words: '{sentence[:110]}...'"))

    banned = ""
    if args.ban_colons:
        banned += ":"
    if args.ban_semicolons:
        banned += ";"
    if args.ban_dashes:
        banned += "\u2014"
    if banned:
        pattern = re.compile("[" + re.escape(banned) + "]")
        for sp in spans:
            if pattern.search(PUNCT_SAFE.sub("", sp[1])):
                flags.append(("PUNCT", f"'{sp[1][:110]}'"))

    low = " ".join(sp[1] for sp in spans).lower()
    hits = [j for j in jargon if re.search(r"(?<![a-z0-9])" + re.escape(j) + r"(?![a-z0-9])", low)]
    if hits:
        flags.append(("JARGON", ", ".join(hits) + " (replace, or explain once in a few words)"))

    return {"title": title, "words": words, "body_pt": body, "title_pt": top, "skipped": removed,
            "appendix": appendix, "flags": flags}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Mechanical checks for a read-alone PDF.")
    ap.add_argument("pdf")
    ap.add_argument("--jargon", default="")
    ap.add_argument("--jargon-file")
    ap.add_argument("--no-default-jargon", action="store_true")
    ap.add_argument("--skip", action="append", default=[])
    ap.add_argument("--allow-small", action="append", default=[])
    ap.add_argument("--small-ratio", type=float, default=0.95)
    ap.add_argument("--max-words", type=int, default=25)
    ap.add_argument("--ban-colons", action="store_true")
    ap.add_argument("--ban-semicolons", action="store_true")
    ap.add_argument("--ban-dashes", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if pymupdf is None:
        print("doc_lint: PyMuPDF is not installed. Install it with: pip install pymupdf", file=sys.stderr)
        return 2
    try:
        jargon = load_jargon(args)
        skips = [re.compile(s, re.I) for s in args.skip]
        allows = [re.compile(s, re.I) for s in args.allow_small]
    except (OSError, re.error) as exc:
        print(f"doc_lint: {exc}", file=sys.stderr)
        return 2
    try:
        doc = pymupdf.open(args.pdf)
    except Exception as exc:  # PyMuPDF raises several types for unreadable files
        print(f"doc_lint: cannot open {args.pdf}: {exc}", file=sys.stderr)
        return 2

    # The body size comes from the decision pages. Titles, footers and appendix
    # pages (from the first page whose title starts with "Appendix") are left out.
    votes, in_appendix, all_spans = {}, False, []
    for page in doc:
        spans = page_spans(page, skips)[0]
        if not spans:
            continue
        title_text, title_size = find_title(spans, body_size(spans))
        if re.match(r"\W*appendix", title_text, re.I):
            in_appendix = True
        if in_appendix:
            continue
        all_spans += spans
        running = [sp for sp in spans if sp[2][1] <= page.rect.height * FOOTER_ZONE
                   and not (title_text and title_size * 0.9 <= sp[0] <= title_size)]
        weights = body_weights(running)
        if weights:
            size = body_size(running, weights)
            votes[size] = votes.get(size, 0) + 1
    doc_body = max(votes, key=lambda size: (votes[size], size)) if votes else body_size(all_spans)
    pages, in_appendix = [], False
    for number, page in enumerate(doc, 1):
        result = lint_page(page, args, jargon, skips, allows, doc_body, in_appendix)
        in_appendix = in_appendix or result.get("appendix", False)
        result["page"] = number
        pages.append(result)
    gating = sum(1 for p in pages for kind, _ in p["flags"] if kind in ("SMALL", "PUNCT"))
    total_words = sum(p["words"] for p in pages)

    if args.json:
        print(json.dumps({"pages": pages, "words": total_words, "gating_flags": gating}, indent=2))
    else:
        for p in pages:
            print(f"\n--- page {p['page']}  ({p['words']} words, body {p['body_pt']}pt, title {p['title_pt']}pt)")
            print(f"    TITLE   {p['title']}")
            for kind, message in p["flags"]:
                print(f"    {kind:<7} {message}")
        print("\n=== Headline test. Read these in order. Do they tell the whole story?")
        for p in pages:
            print(f"  {p['page']}. {p['title'] or '(no title)'}")
        skipped = sum(p.get("skipped", 0) for p in pages)
        note = f", {skipped} --skip matches removed" if skipped else ""
        warns = sum(1 for p in pages for kind, _ in p["flags"] if kind == "SMALL?")
        note += f", {warns} SMALL? lines to read" if warns else ""
        print(f"\n=== {len(pages)} pages, {total_words} words, {gating} gating flags (SMALL or PUNCT){note}")
    return 1 if gating else 0


if __name__ == "__main__":
    sys.exit(main())
