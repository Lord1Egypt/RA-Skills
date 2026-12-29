"""Read Kindle highlights: My Clippings.txt (any Kindle, several languages) and the Kindle app's
"Export notes" HTML. Returns a list of dicts: book, author, kind (highlight|note|bookmark), text,
page, loc_start, loc_end, added (ISO datetime or ''), added_raw, source.
Standard library only."""
import html
import re
from datetime import datetime
from html.parser import HTMLParser

SEP = "=========="
KINDS = {
    "highlight": ("highlight", "markierung", "surlignement", "subrayado", "evidenziazione", "destaque", "marcação",
                  "markering", "zakreślenie", "подчеркивание", "выделение", "markeringen"),
    "note": ("note", "notiz", "nota", "notitie", "notatka", "заметка", "anotação"),
    "bookmark": ("bookmark", "lesezeichen", "signet", "marcador", "segnalibro", "bladwijzer", "zakładka", "закладка"),
}
LOC_WORDS = r"(?:location|loc\.|position|emplacement|posición|posizione|posição|locatie|pozycja|позиция|положение)"
PAGE_WORDS = r"(?:page|seite|página|pagina|pagina's|strona|страница|стр\.)"
MONTHS = {}
for i, names in enumerate([
        "january jan janeiro janvier januar enero gennaio januari styczeń stycznia января",
        "february feb fevereiro février februar febrero febbraio februari luty lutego февраля",
        "march mar março mars märz marzo maart marzec marca марта",
        "april apr abril avril aprile kwiecień kwietnia апреля",
        "may mai mayo maggio mei maj maja мая",
        "june jun junho juin juni junio giugno czerwiec czerwca июня",
        "july jul julho juillet juli julio luglio lipiec lipca июля",
        "august aug agosto août augustus sierpień sierpnia августа",
        "september sep sept setembro septembre septiembre settembre wrzesień września сентября",
        "october oct outubro octobre oktober octubre ottobre październik października октября",
        "november nov novembro novembre noviembre listopad listopada ноября",
        "december dec dezembro décembre dezember diciembre dicembre grudzień grudnia декабря"], 1):
    for n in names.split():
        MONTHS.setdefault(n, i)


def _num_range(s):
    """'180-182' -> (180, 182); '1180-82' -> (1180, 1182) (old Kindles shorten the end)."""
    m = re.match(r"(\d+)(?:\s*-\s*(\d+))?", s)
    if not m:
        return None, None
    a = int(m.group(1))
    if not m.group(2):
        return a, a
    b_txt = m.group(2)
    b = int(b_txt)
    if b < a and len(b_txt) < len(m.group(1)):
        b = int(m.group(1)[:len(m.group(1)) - len(b_txt)] + b_txt)
        if b < a:  # '1995-05' means 1995-2005
            b += 10 ** len(b_txt)
    return a, max(a, b)


def parse_date(s):
    """Return ISO 'YYYY-MM-DDTHH:MM:SS' from an 'Added on ...' tail in any supported language, else ''.
    The clock is read and cut out first, so a day that equals the hour, minute or second isn't lost."""
    t = re.sub(r"\s+", " ", s.lower().replace(",", " "))
    clock = re.search(r"(午前|午後)?\s*(\d{1,2}):(\d{2})(?::(\d{2}))?(?:\s*(a\.?\s?m\.?|p\.?\s?m\.?|午前|午後))?", t)
    h = mi = se = 0
    if clock:
        h, mi, se = int(clock.group(2)), int(clock.group(3)), int(clock.group(4) or 0)
        ap = re.sub(r"[\s.]", "", clock.group(5) or clock.group(1) or "")
        if ap in ("pm", "午後") and h < 12:
            h += 12
        if ap in ("am", "午前") and h == 12:
            h = 0
        t = t[:clock.start()] + " " + t[clock.end():]
    m = re.search(r"(\d{4})[/.-](\d{1,2})[/.-](\d{1,2})", t)
    if m:  # numeric date: 2024/03/05
        year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        words = t.replace(".", " ").split()
        month = next((MONTHS[w] for w in words if w in MONTHS), None)
        year = next((int(w) for w in words if re.fullmatch(r"\d{4}", w)), None)
        day = next((int(w) for w in words if re.fullmatch(r"\d{1,2}", w)), None)
        if month is None or not year or not day:
            return ""
    try:
        return datetime(year, month, day, h, mi, se).isoformat()
    except ValueError:
        return ""


def _kind(meta):
    low = meta.lower()
    first = low.split("|")[0]
    for k in ("bookmark", "note", "highlight"):  # 'note' before 'highlight'? both rare together; bookmark first
        if any(w in first for w in KINDS[k]):
            return k
    return "highlight" if "highlight" in low else "unknown"


def split_title(line):
    """'Title (Author)' -> (title, author); the author is the last bracketed group."""
    line = line.lstrip("\ufeff").strip()
    m = re.match(r"^(.*)\(([^()]*)\)\s*$", line)
    if m and m.group(1).strip():
        return m.group(1).strip(), m.group(2).strip()
    return line, ""


def parse_clippings(text, source="My Clippings.txt"):
    items, problems = [], []
    text = text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    for n, block in enumerate(text.split(SEP), 1):
        lines = [l for l in block.strip("\n").split("\n")]
        while lines and not lines[0].strip():
            lines.pop(0)
        if not lines or not any(l.strip() for l in lines):
            continue
        if len(lines) < 2 or not lines[1].lstrip().startswith("-"):
            problems.append(f"entry {n}: not in the usual layout, skipped: {lines[0][:60]!r}")
            continue
        book, author = split_title(lines[0])
        meta = lines[1].strip().lstrip("-").strip()
        body = "\n".join(lines[2:]).strip()
        parts = [p.strip() for p in meta.split("|")]
        kind = _kind(meta)
        page = ""
        loc = (None, None)
        pm = re.search(PAGE_WORDS + r"\s*([\dxivlc-]+)", meta, re.I)
        if pm:
            page = pm.group(1)
        lm = re.search(LOC_WORDS + r"\s*(\d+(?:\s*-\s*\d+)?)", meta, re.I)
        if lm:
            loc = _num_range(lm.group(1))
        added_raw = parts[-1] if len(parts) > 1 else ""
        items.append({"book": book, "author": author, "kind": kind, "text": body, "page": page,
                      "loc_start": loc[0], "loc_end": loc[1], "added": parse_date(added_raw),
                      "added_raw": added_raw, "source": source, "color": ""})
        if kind == "unknown":
            problems.append(f"entry {n} ({book[:40]}): couldn't tell highlight from note, kept as a highlight: {meta[:60]!r}")
    return items, problems


class _NotebookHTML(HTMLParser):
    """Kindle app 'Export notes' HTML: bookTitle, authors, noteHeading, noteText divs."""

    def __init__(self):
        super().__init__()
        self.cls = None
        self.buf = []
        self.book = self.author = ""
        self.items = []
        self.heading = None

    def handle_starttag(self, tag, attrs):
        c = dict(attrs).get("class", "") or ""
        for k in ("bookTitle", "authors", "noteHeading", "noteText", "sectionHeading"):
            if k in c.split():
                self._flush()
                self.cls, self.buf = k, []

    def handle_endtag(self, tag):
        if tag == "div":
            self._flush()

    def handle_data(self, data):
        if self.cls:
            self.buf.append(data)

    def _flush(self):
        if not self.cls:
            return
        val = re.sub(r"\s+", " ", "".join(self.buf)).strip()
        k, self.cls, self.buf = self.cls, None, []
        if k == "bookTitle":
            self.book = val
        elif k == "authors":
            self.author = val
        elif k == "noteHeading":
            self.heading = val
        elif k == "noteText" and self.heading is not None:
            h = self.heading
            self.heading = None
            low = h.lower()
            kind = "note" if low.startswith(("note", "notiz", "nota")) else "bookmark" if "bookmark" in low else "highlight"
            color = (re.search(r"\((\w+)\)", h) or [None, ""])[1]
            page = (re.search(PAGE_WORDS + r"\s*([\dxivlc]+)", h, re.I) or [None, ""])[1]
            lm = re.search(LOC_WORDS + r"\s*(\d+)", h, re.I)
            loc = int(lm.group(1)) if lm else None
            self.items.append({"book": self.book, "author": self.author, "kind": kind, "text": val, "page": page,
                               "loc_start": loc, "loc_end": loc, "added": "", "added_raw": "",
                               "source": "Kindle notebook export", "color": color.lower()})


def parse_notebook_html(text):
    p = _NotebookHTML()
    p.feed(html.unescape(text) if "&lt;div" in text else text)
    p._flush()
    return p.items, ([] if p.items else ["no highlights found in the HTML (is it a Kindle 'Export notes' file?)"])


def read_any(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if "noteText" in text or "bookTitle" in text:
        return parse_notebook_html(text)
    return parse_clippings(text, source=path.replace("\\", "/").split("/")[-1])
