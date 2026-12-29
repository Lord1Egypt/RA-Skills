"""Read reading-tracker exports into one book model: Goodreads (goodreads_library_export.csv), StoryGraph, and other
CSVs with title and author columns (Libib, LibraryThing, Calibre catalogs, spreadsheets). Standard library only.

Book: {"title", "authors": [..], "isbn10", "isbn13", "rating" (0-5, may be fractional), "status" (read,
currently-reading, to-read, did-not-finish, paused or a custom shelf), "date_read" (latest), "date_added" (date),
"dates_read" (every finished read: a sorted list of dates),
"read_count", "shelves": [..], "review", "notes", "pages", "year", "orig_year", "publisher", "binding", "owned",
"avg_rating", "source"}
"""
import csv
import io
import re
from datetime import date

GOODREADS = ["book id", "title", "author", "my rating", "exclusive shelf"]
STORYGRAPH = ["title", "authors", "read status", "star rating"]
ALIASES = {
    "title": ["title"], "authors": ["authors", "author", "creators", "primary author", "author(s)"],
    "additional": ["additional authors", "contributors", "secondary author"],
    "isbn": ["isbn13", "isbn", "isbn/uid", "ean_isbn13", "isbns", "upc_isbn10", "identifiers"],
    "rating": ["my rating", "star rating", "rating"], "status": ["exclusive shelf", "read status", "status", "collections"],
    "date_read": ["date read", "last date read", "completed", "date finished", "date completed", "finished"],
    "date_added": ["date added", "added", "date entered", "timestamp", "acquired"],
    "dates_read": ["dates read"], "read_count": ["read count"], "shelves": ["bookshelves", "tags", "moods"],
    "review": ["my review", "review"], "notes": ["private notes", "notes", "comments"],
    "pages": ["number of pages", "pages", "length", "page count"], "year": ["year published", "publish_date", "pubdate"],
    "orig_year": ["original publication year"], "publisher": ["publisher", "publication"], "binding": ["binding", "format", "media"],
    "owned": ["owned copies", "owned?", "copies"], "avg_rating": ["average rating"],
}
STATUS = {"read": "read", "finished": "read", "completed": "read", "currently-reading": "currently-reading",
          "currently reading": "currently-reading", "reading": "currently-reading", "in progress": "currently-reading",
          "to-read": "to-read", "to read": "to-read", "want to read": "to-read", "not begun": "to-read", "tbr": "to-read",
          "did-not-finish": "did-not-finish", "did not finish": "did-not-finish", "dnf": "did-not-finish",
          "abandoned": "did-not-finish", "paused": "paused"}


def norm(h):
    return re.sub(r"\s+", " ", (h or "").replace("\ufeff", "").strip().lower())


def clean_isbn(v):
    s = re.sub(r"[^0-9Xx]", "", (v or "").replace('="', "").replace('"', "")).upper()
    return s if len(s) in (10, 13) else ""


def isbn10_to_13(i):
    core = "978" + i[:9]
    total = sum(int(d) * (1 if k % 2 == 0 else 3) for k, d in enumerate(core))
    return core + str((10 - total % 10) % 10)


def isbn13_to_10(i):
    if not i.startswith("978"):
        return ""
    core = i[3:12]
    total = sum(int(d) * (10 - k) for k, d in enumerate(core))
    c = (11 - total % 11) % 11
    return core + ("X" if c == 10 else str(c))


def parse_date(v):
    s = (v or "").strip()
    m = re.match(r"(\d{4})[/-](\d{1,2})[/-](\d{1,2})", s)
    if m:
        try:
            return date(*map(int, m.groups()))
        except ValueError:
            return None
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        except ValueError:
            return None
    m = re.match(r"(\d{4})$", s)
    return date(int(s), 1, 1) if m else None


def number(v):
    m = re.search(r"\d+(?:[.,]\d+)?", v or "")
    return float(m.group(0).replace(",", ".")) if m else None


def integer(v):
    """'1,024', '1.024' and '1 024' are 1024 (thousands separators); '312 pages' is 312."""
    m = re.search(r"\d{1,3}(?:[,.\s\u00a0\u202f]\d{3})+(?!\d)|\d+", v or "")
    return int(re.sub(r"\D", "", m.group(0))) if m else None


SAME_READ_DAYS = 7  # one read logged in two trackers a few days apart is still one read


def add_read(dates, d):
    if d and not any(abs((d - x).days) <= SAME_READ_DAYS for x in dates):
        dates.append(d)
        dates.sort()
    return dates


def read_dates(ranges, last):
    """StoryGraph 'Dates Read' ('2025/01/02-2025/01/20, 2026/02/01-2026/02/15') plus the last date read: one date per
    finished read. A range with no end (still reading) isn't a read."""
    out = []
    for seg in re.split(r"[,;]", ranges or ""):
        found = re.findall(r"\d{4}[/-]\d{1,2}[/-]\d{1,2}", seg)
        if found and not seg.strip().endswith("-"):
            add_read(out, parse_date(found[-1]))
    return add_read(out, last)


ROLE = re.compile(r"\s*\(([^()]*)\)\s*$")


def is_author(name):
    """StoryGraph and others list 'Ana Ruiz (Translator)', 'Leo Grant (Illustrator)': only authors are authors."""
    m = ROLE.search(name)
    return not m or m.group(1).strip().lower() in ("author", "authors", "writer")


def person(name):
    return ROLE.sub("", name).strip() if is_author(name) else name


def split_people(v):
    parts = [p.strip() for p in re.split(r";|\|| & |, (?=[A-Z][^,]*\s)", v or "") if p.strip()]
    return parts


def detect(header):
    h = set(header)
    if all(x in h for x in GOODREADS):
        return "goodreads"
    if all(x in h for x in STORYGRAPH):
        return "storygraph"
    if "title" in h and any(a in h for a in ALIASES["authors"]):
        return "generic"
    return None


def read_file(path):
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
        text = f.read()
    sample = text[:4000]
    delim = "\t" if sample.count("\t") > sample.count(",") else ","
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    if not rows:
        return None, []
    header = [norm(h) for h in rows[0]]
    kind = detect(header)
    if not kind:
        return None, []
    ix = {}
    for key, names in ALIASES.items():
        for n in names:
            if n in header:
                ix[key] = header.index(n)
                break
    books = []
    for r in rows[1:]:
        if not any(x.strip() for x in r):
            continue
        g = {k: (r[i].strip() if i < len(r) else "") for k, i in ix.items()}
        if not g.get("title"):
            continue
        authors = split_people(g.get("authors", "")) if kind != "goodreads" else [g.get("authors", "")]
        authors += [a for a in split_people(g.get("additional", "")) if a not in authors]
        authors = [person(a) for a in authors if is_author(a)]
        isbns = [clean_isbn(x) for x in re.split(r"[,; ]", g.get("isbn", "")) if clean_isbn(x)]
        if kind == "goodreads" and "isbn" in header:
            isbns.append(clean_isbn(r[header.index("isbn")]))
        i13 = next((i for i in isbns if len(i) == 13), "")
        i10 = next((i for i in isbns if len(i) == 10), "")
        if i10 and not i13:
            i13 = isbn10_to_13(i10)
        if i13 and not i10:
            i10 = isbn13_to_10(i13)
        status = STATUS.get(norm(g.get("status", "")), norm(g.get("status", "")) or "")
        rating = number(g.get("rating", ""))
        shelves = [s.strip() for s in re.split(r"[,;]", g.get("shelves", "")) if s.strip()]
        shelves = [s for s in shelves if norm(s) not in STATUS and norm(s) != status]
        dates = read_dates(g.get("dates_read", ""), parse_date(g.get("date_read", "")))
        dr = dates[-1] if dates else None
        owned = g.get("owned", "").strip().lower()
        pages = integer(g.get("pages", ""))
        year = number(g.get("year", ""))
        if status == "" and dr:
            status = "read"
        books.append({"title": g["title"], "authors": [a for a in authors if a], "isbn10": i10, "isbn13": i13,
                      "rating": rating if rating else None, "status": status or "to-read", "date_read": dr,
                      "date_added": parse_date(g.get("date_added", "")), "dates_read": dates,
                      "read_count": max(integer(g.get("read_count", "")) or 0, len(dates)), "shelves": shelves,
                      "review": g.get("review", ""), "notes": g.get("notes", ""), "pages": int(pages) if pages else None,
                      "year": int(year) if year and year > 999 else None, "orig_year": int(number(g.get("orig_year", "")) or 0) or None,
                      "publisher": g.get("publisher", ""), "binding": g.get("binding", ""),
                      "owned": owned not in ("", "0", "no", "false"), "avg_rating": number(g.get("avg_rating", "")),
                      "source": kind})
    if any((b["rating"] or 0) > 5 for b in books):  # a 0-10 scale (Calibre and others): halve the whole file
        for b in books:
            b["rating"] = b["rating"] / 2 if b["rating"] else b["rating"]
    return kind, books


BRACKET = re.compile(r"\s*[(\[][^)\]]*[)\]]\s*")


def _title(t, brackets=True):
    t = t.lower() if brackets else BRACKET.sub(" ", t.lower())
    return re.sub(r"[^\w]+", " ", t).strip()


def _surname(b):
    a = re.sub(r"[^\w]+", " ", (b["authors"][0] if b["authors"] else "").lower()).strip().split()
    return a[-1] if a else ""


def keys(b):
    """Exact match keys: ISBN-13, and the full title (series number in brackets included) with the author's surname."""
    return ([("isbn", b["isbn13"])] if b["isbn13"] else []) + [("ta", _title(b["title"]), _surname(b))]


def loose(b):
    return ("base", _title(b["title"], False), _surname(b))


def bracketed(b):
    return bool(BRACKET.search(b["title"]))


def merge(lists):
    """Books from several exports: the same book (ISBN-13, or full title and author surname) becomes one record.
    Across files, 'Title' also matches 'Title (Series, #1)' when that is the only bracketed form on either side.
    Two books from the same file are never merged. Earlier files win on conflicts; empty fields are filled from
    later ones; shelves combine; every read is kept. Returns (books, conflicts as (title, field, kept, other))."""
    out, index, loose_ix, conflicts = [], {}, {}, []
    for j, books in enumerate(lists):
        same_file = {}
        for b in books:
            if bracketed(b):
                same_file[loose(b)] = same_file.get(loose(b), 0) + 1
        for b in books:
            hit = next((r for k in keys(b) for r in index.get(k, []) if j not in r["_files"]), None)
            if hit is None and (not bracketed(b) or same_file.get(loose(b)) == 1):
                cands = [r for r in loose_ix.get(loose(b), []) if bracketed(r) != bracketed(b)]
                if len(cands) == 1 and j not in cands[0]["_files"] and not (
                        b["isbn13"] and cands[0]["isbn13"] and b["isbn13"] != cands[0]["isbn13"]):
                    hit = cands[0]
            if hit is None:
                hit = dict(b, _files={j}, dates_read=list(b["dates_read"]), shelves=list(b["shelves"]))
                out.append(hit)
            else:
                hit["_files"].add(j)
                for f, v in b.items():
                    if f == "shelves":
                        hit[f] += [s for s in v if s not in hit[f]]
                    elif f in ("read_count", "dates_read", "date_read"):
                        continue
                    elif hit.get(f) in (None, "", [], False) and v not in (None, "", [], False):
                        hit[f] = v
                    elif f in ("rating", "status") and v not in (None, "") and hit.get(f) != v:
                        conflicts.append((hit["title"], f, hit[f], v))
                for d in b["dates_read"]:  # the same read dated a few days apart is reported, a new read is added
                    near = [x for x in hit["dates_read"] if abs((x - d).days) <= SAME_READ_DAYS]
                    if near and d not in near:
                        conflicts.append((hit["title"], "date read", near[0], d))
                    add_read(hit["dates_read"], d)
                hit["date_read"] = hit["dates_read"][-1] if hit["dates_read"] else hit["date_read"] or b["date_read"]
                hit["read_count"] = max(hit["read_count"], b["read_count"], len(hit["dates_read"]))
            for k in keys(b) + [loose(b)]:
                ix = loose_ix if k[0] == "base" else index
                if not any(x is hit for x in ix.setdefault(k, [])):
                    ix[k].append(hit)
    for r in out:
        r.pop("_files", None)
    return out, conflicts
