#!/usr/bin/env python3
"""Load the Harmonized Tariff Schedule of the United States (HTSUS) from USITC's own export, and look things up in it.

The schedule is public domain and USITC publishes it at hts.usitc.gov. Use the current export, because rates and
statistical suffixes change several times a year. Either:
- on hts.usitc.gov, Export, then JSON or CSV (the whole schedule), or
- the same export from the command line (see SKILL.md for the address).

Reads both formats (the JSON export and the REST search answer share field names: htsno, indent, description,
general, special, other, units, footnotes; the CSV export has "HTS Number", "Indent", "Description", ...).
Every line gets its full path ("Men's or boys' shirts, knitted or crocheted > Of cotton > ..."), the general duty
rate that applies to it (statistical lines inherit their 8-digit line's rate), and the Chapter 99 provisions its
footnotes point to (Section 301, 232 and other additional duties). Standard library only.

    python hts_data.py hts.json            # summary of the file: lines, chapters, reportable codes
"""
import csv, io, json, os, re, sys
from datetime import datetime


def digits(code):
    return re.sub(r"\D", "", str(code or ""))


def fmt(code):
    """'6109100012' -> '6109.10.00.12'; '610910' -> '6109.10'."""
    c = digits(code)
    parts = [c[:4], c[4:6], c[6:8], c[8:10]]
    return ".".join(p for p in parts if p)


def clean(s):
    s = re.sub(r"<[^>]+>", " ", str(s or ""))
    return re.sub(r"\s+", " ", s).strip()


CH99 = re.compile(r"\b99\d\d\.\d\d\.\d\d(?:\.\d\d)?\b")


class Line:
    __slots__ = ("code", "indent", "desc", "path", "general", "special", "other", "units", "notes", "parent",
                 "children", "row")

    def __init__(self, code, indent, desc, general, special, other, units, notes, row):
        self.code, self.indent, self.desc = code, indent, desc
        self.general, self.special, self.other = general, special, other
        self.units, self.notes, self.row = units, notes, row
        self.path, self.parent, self.children = [], None, []


class Schedule:
    def __init__(self, rows, source):
        self.source = source
        self.lines = {}      # digits -> Line (codes as printed in the schedule: 4, 6, 8 or 10 digits)
        self.order = []
        self.rows = []       # every row in schedule order, coded or not: (code, indent, desc, general)
        stack = []           # (indent, Line or None, desc)
        for n, r in enumerate(rows):
            ind = int(float(r.get("indent") or 0))
            desc = clean(r.get("description"))
            code = digits(r.get("htsno"))
            stack = [s for s in stack if s[0] < ind]
            path = [s[2] for s in stack if s[2]]
            parent = next((s[1] for s in reversed(stack) if s[1] is not None), None)
            line = None
            self.rows.append((code, ind, desc, clean(r.get("general"))))
            if code and len(code) in (4, 6, 8, 10):
                notes = r.get("footnotes") or []
                if isinstance(notes, str):
                    notes = [notes]
                notes = [clean(x.get("value") if isinstance(x, dict) else x) for x in notes]
                units = r.get("units") or []
                if isinstance(units, str):
                    units = [u.strip() for u in re.split(r"[,;]", units) if u.strip()]
                line = Line(code, ind, desc, clean(r.get("general")), clean(r.get("special")), clean(r.get("other")),
                            units, [x for x in notes if x], n)
                line.path = path + [desc]
                line.parent = parent
                if code in self.lines:  # the same 8-digit printed again with a suffix: keep the first
                    code = code + "#%d" % n
                self.lines[code] = line
                self.order.append(line)
                if parent:
                    parent.children.append(line)
            stack.append((ind, line, desc))
        # reportable codes: 10-digit lines, and 4/6/8-digit lines with no coded line under them (reported with zeros)
        self.reportable = {}
        for ln in self.order:
            if "#" in ln.code:
                continue
            if len(ln.code) == 10:
                self.reportable[ln.code] = ln
            elif not ln.children:
                self.reportable[ln.code.ljust(10, "0")] = ln
        self.headings = {ln.code: ln for ln in self.order if len(ln.code) == 4}
        for ln in self.order:  # headings printed straight at 6 or 8 digits (e.g. 9617.00) have no 4-digit row
            h = ln.code[:4]
            if h not in self.headings and h.isdigit():
                self.headings[h] = ln

    # ---------- lookups ----------
    def get(self, code):
        """Exact line for a code (any length); a 10-digit code ending in zeros also finds its 8-digit line."""
        c = digits(code)
        if c in self.lines:
            return self.lines[c]
        if len(c) == 10 and c in self.reportable:
            return self.reportable[c]
        return None

    def is_reportable(self, code):
        return digits(code) in self.reportable

    def reportable_under(self, code):
        c = digits(code)
        return [k for k in self.reportable if k.startswith(c)]

    def rate(self, line):
        """General (column 1) rate that applies: the line's own, or the nearest coded line above it."""
        x = line
        while x is not None:
            if x.general:
                return x.general, x.code
            x = x.parent
        return "", None

    def special(self, line):
        x = line
        while x is not None:
            if x.special:
                return x.special
            x = x.parent
        return ""

    def chapter99(self, line):
        """Chapter 99 provisions named in the footnotes of this line or the lines above it."""
        refs, x = [], line
        while x is not None:
            for n in x.notes:
                for m in CH99.findall(n):
                    if m not in refs:
                        refs.append(m)
            x = x.parent
        out = []
        for m in refs:
            ln = self.get(m)
            rate = self.rate(ln)[0] if ln else ""
            rate = re.sub(r"^The duty provided in the applicable subheading\s*", "", rate).strip() or rate
            out.append({"code": m, "description": (ln.desc if ln else ""), "rate": rate})
        return out

    def heading_of(self, code):
        return self.headings.get(digits(code)[:4])

    def describe(self, code):
        ln = self.get(code)
        return " > ".join(p.rstrip(":") for p in ln.path) if ln else ""

    def chapters(self):
        return sorted({k[:2] for k in self.reportable})


def _rows_from_csv(text):
    rd = csv.reader(io.StringIO(text))
    rows = list(rd)
    head = None
    for i, r in enumerate(rows[:10]):
        low = [x.strip().lower() for x in r]
        if any("hts" in x and ("number" in x or x == "hts" or "no" in x) for x in low) and "indent" in low:
            head = i
            break
    if head is None:
        raise ValueError("CSV export needs columns 'HTS Number' and 'Indent' (USITC export format)")
    h = [x.strip().lower() for x in rows[head]]

    def col(*names):
        for n in names:
            for i, x in enumerate(h):
                if x == n or x.startswith(n):
                    return i
        return None
    ix = {"htsno": col("hts number", "hts no", "htsno", "hts"), "indent": col("indent"), "description": col("description"),
          "units": col("unit of quantity", "units", "unit"), "general": col("general rate", "general"),
          "special": col("special rate", "special"), "other": col("column 2", "other"), "footnotes": col("footnote")}
    out = []
    for r in rows[head + 1:]:
        if not any(x.strip() for x in r):
            continue
        g = lambda k: (r[ix[k]] if ix[k] is not None and ix[k] < len(r) else "")
        out.append({"htsno": g("htsno"), "indent": g("indent") or 0, "description": g("description"),
                    "units": g("units"), "general": g("general"), "special": g("special"), "other": g("other"),
                    "footnotes": [g("footnotes")] if g("footnotes") else []})
    return out


def load(path):
    raw = open(path, "rb").read()
    text = raw.decode("utf-8-sig", "replace")
    st = text.lstrip()
    if st[:1] in "[{":
        data = json.loads(st)
        if isinstance(data, dict):  # some answers wrap the list
            data = next((v for v in data.values() if isinstance(v, list)), [])
        rows = data
    else:
        rows = _rows_from_csv(text)
    if not rows:
        raise ValueError(f"{path}: no tariff lines found")
    when = datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d")
    return Schedule(rows, {"file": os.path.basename(path), "file_date": when, "lines": len(rows)})


def find_schedule(arg=None):
    """The schedule file: --hts, or hts.json / hts.csv in the current folder."""
    for p in (arg, "hts.json", "hts.csv"):
        if p and os.path.exists(p):
            return load(p)
    sys.exit("ERROR   no tariff schedule file: looked for --hts FILE, then hts.json and hts.csv in this folder. Download the "
             "current schedule from hts.usitc.gov (Export > JSON) as hts.json (see SKILL.md, step 1)")


if __name__ == "__main__":
    s = find_schedule(sys.argv[1] if len(sys.argv) > 1 else None)
    ten = sum(1 for k, v in s.reportable.items() if len(v.code) == 10)
    print(f"{s.source['file']} (saved {s.source['file_date']}): {s.source['lines']} rows, {len(s.headings)} headings, "
          f"{len(s.reportable)} reportable codes ({ten} with statistical suffixes), chapters {s.chapters()[0]}-{s.chapters()[-1]}")
