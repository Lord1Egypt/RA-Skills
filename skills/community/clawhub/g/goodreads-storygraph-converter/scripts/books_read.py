"""Read reading-tracker exports into one book model: Goodreads (goodreads_library_export.csv), StoryGraph, and other
CSVs with title and author columns (Libib, LibraryThing, Calibre catalogs, spreadsheets). Standard library only.

Book: {"title", "authors": [..], "isbn10", "isbn13", "rating" (0-5, may be fractional), "status" (read,
currently-reading, to-read, did-not-finish, paused or a custom shelf), "date_read", "date_added" (date), "dates_read",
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
        if rating is not None and rating > 5:
            rating = rating / 2  # 0-10 scales (Calibre)
        shelves = [s.strip() for s in re.split(r"[,;]", g.get("shelves", "")) if s.strip()]
        shelves = [s for s in shelves if norm(s) not in STATUS and norm(s) != status]
        dates_read = g.get("dates_read", "")
        dr = parse_date(g.get("date_read", "")) or (parse_date(dates_read.split("-")[-1]) if re.search(r"\d{4}", dates_read) else None)
        owned = g.get("owned", "").strip().lower()
        pages = number(g.get("pages", ""))
        year = number(g.get("year", ""))
        if status == "" and dr:
            status = "read"
        books.append({"title": g["title"], "authors": [a for a in authors if a], "isbn10": i10, "isbn13": i13,
                      "rating": rating if rating else None, "status": status or "to-read", "date_read": dr,
                      "date_added": parse_date(g.get("date_added", "")), "dates_read": dates_read,
                      "read_count": int(number(g.get("read_count", "")) or (1 if dr else 0)), "shelves": shelves,
                      "review": g.get("review", ""), "notes": g.get("notes", ""), "pages": int(pages) if pages else None,
                      "year": int(year) if year and year > 999 else None, "orig_year": int(number(g.get("orig_year", "")) or 0) or None,
                      "publisher": g.get("publisher", ""), "binding": g.get("binding", ""),
                      "owned": owned not in ("", "0", "no", "false"), "avg_rating": number(g.get("avg_rating", "")),
                      "source": kind})
    return kind, books


def key(b):
    if b["isbn13"]:
        return ("isbn", b["isbn13"])
    t = re.sub(r"\s*[(\[].*?[)\]]\s*", " ", b["title"].lower())  # drop series markers like (Book 2)
    t = re.sub(r"[^\w]+", " ", t).strip()
    a = re.sub(r"[^\w]+", " ", (b["authors"][0] if b["authors"] else "").lower()).strip().split()
    return ("ta", t, a[-1] if a else "")


def merge(lists):
    """Books from several exports: the same book (ISBN-13, or title and author surname) becomes one record. Earlier
    files win on conflicts; empty fields are filled from later ones; read counts and shelves combine."""
    out, index, conflicts = [], {}, 0
    for books in lists:
        for b in books:
            ks = [key(b)] + ([("ta",) + key(dict(b, isbn13=""))[1:]] if b["isbn13"] else [])
            hit = next((index[k] for k in ks if k in index), None)
            if hit is None:
                out.append(dict(b))
                for k in ks:
                    index[k] = out[-1]
                continue
            for f, v in b.items():
                if f in ("shelves",):
                    hit[f] += [s for s in v if s not in hit[f]]
                elif f == "read_count":
                    hit[f] = max(hit[f], v)
                elif hit.get(f) in (None, "", [], False) and v not in (None, "", [], False):
                    hit[f] = v
                elif f in ("rating", "status", "date_read") and v not in (None, "") and hit.get(f) != v:
                    conflicts += 1
            for k in ks:
                index.setdefault(k, hit)
    return out, conflicts
