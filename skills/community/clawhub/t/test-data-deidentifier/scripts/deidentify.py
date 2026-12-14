#!/usr/bin/env python3
"""Apply a reviewed plan.json (profile_pii.py) to related CSV tables: consistent, format-preserving pseudonyms.

    python deidentify.py plan.json --key-file deid.key --out-dir deidentified/ [--date-shift-days 180]

The same value in the same domain always gets the same output (keyed HMAC-SHA256), so joins keep working and a re-run
with the same key reproduces the output. Keep the key secret and out of the output (a new one is created if missing).
Fakes are obviously unreal: 9xx SSNs, QQ NI numbers, test cards, valid-check IBANs, 10.x IPs, example.com emails,
reserved phone ranges (see references/actions.md).

Actions: keep, drop, redact, pseudonymise, fake_email, fake_phone, fake_ssn, fake_nino, fake_card, fake_iban,
fake_digits, fake_id_auto, fake_ip, shift_date, generalise_date (year), generalise_postcode, fake_first_name, fake_last_name,
fake_full_name, fake_address, generalise_age (10-year band), age_band (birth date -> 10-year age band),
generalise_rare (values held by fewer than "min_count" rows, default 5, become "Other"), scrub_text (PII inside text, with
text_pii.py, plus the names, emails and phones in other columns; "presidio" in the plan adds Microsoft Presidio if installed).
"""
import argparse, csv, hashlib, hmac, io, json, os, re, secrets, sys
from datetime import date, datetime, timedelta
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import text_pii
except ImportError:
    text_pii = None

NULLISH = {"null", "none", "n/a", "na", "nan", "nil", "-", "--", "#n/a", "(null)", "undefined"}
FIRSTS = "Alex Blake Casey Drew Ellis Finley Gray Harper Indie Jules Kai Logan Morgan Noel Oakley Parker Quinn Reese Sage Taylor Avery Brook Cameron Dana Emery Frankie Hayden Jordan Kendall Lane Marlow Nico Peyton Riley Rowan Skyler Tatum Val Wren Arden".split()
LASTS = "Ashby Bramley Calloway Dunmore Everly Fairbank Galloway Holloway Ingram Jessop Kingsley Lockwood Merriman Northcott Oakham Pembury Quarry Radley Stanmore Thornbury Underhill Vickery Westbrook Yardley Ambler Birchall Cresswell Dalton Elmore Foxley Greaves Hartwell Ivers Kettering Linford Marston Netherby Orwell Prescott Rainford".split()
STREETS = "Maple Cedar Willow Birch Alder Rowan Hazel Juniper Larch Elm Aspen Laurel Holly Poplar Linden".split()
SUFFIX = "Street Road Lane Avenue Close Way Drive Court".split()


class Faker:
    def __init__(self, key, shift_days, avoid=None, ref_date=None):
        self.key, self.shift_days, self.names, self.avoid = key, shift_days, {}, avoid or {}
        self.ref_date = ref_date or datetime.now()

    def unclash(self, domain, value, make):
        """Re-draw until the pseudonym isn't some other real value in the same domain."""
        for i in range(50):
            out = make(f"{value}~{i}" if i else value)
            if out not in self.avoid.get(domain, ()) and out != value:
                return out
        return out

    def h(self, domain, value, n=16):
        return hmac.new(self.key, f"{domain}|{value}".encode(), hashlib.sha256).hexdigest()[:n]

    def num(self, domain, value, mod):
        return int(self.h(domain, value), 16) % mod

    def digits(self, domain, value, count):
        s, i = "", 0
        while len(s) < count:
            s += str(int(self.h(domain, f"{value}#{i}", 16), 16)); i += 1
        return s[:count]

    def shape(self, domain, value):
        """Same length and layout: digits -> digits, letters -> letters (case kept), other characters kept."""
        d = self.digits(domain, value, len(value) + 4)
        out = []
        for i, ch in enumerate(value):
            k = int(d[i])
            out.append(str(k) if ch.isdigit() else chr((ord("A") if ch.isupper() else ord("a")) + (k * 7 + i) % 26) if ch.isalpha() else ch)
        return "".join(out)

    def apply(self, action, value, domain, entity=None):
        v = value.strip()
        if not v or action == "keep" or v.lower() in NULLISH:
            return value
        if action == "redact":
            return "[REDACTED]"
        if action == "pseudonymise":
            m = re.match(r"^([A-Za-z]{1,4}[-_]?)?(.*)$", v)
            if not m.group(2):
                return self.unclash(domain, v, lambda x: self.shape(domain, x)[:len(v)])
            return self.unclash(domain, v, lambda x: (m.group(1) or "") + self.shape(domain, x[len(m.group(1) or ""):])[:len(m.group(2))])
        if action == "fake_email":
            return f"user{self.h('email', v.lower(), 8)}@example.com"
        if action == "fake_phone":
            return self.unclash("phone", v, lambda x: self.phone(v, re.sub(r"\D", "", v) + x[len(v):]))
        if action == "fake_ssn":
            d = self.digits("ssn", v, 6)
            return f"9{d[:2]}-{d[2:4]}-{d[4:6]}{self.digits('ssn2', v, 2)}"
        if action == "fake_nino":
            d = self.digits("nino", v.replace(" ", "").upper(), 6)
            sp = " " in v
            return f"QQ {d[:2]} {d[2:4]} {d[4:]} C" if sp else f"QQ{d}C"
        if action == "fake_card":
            raw = re.sub(r"\D", "", v); n = len(raw) or 16
            body = "400000" + self.digits("card", raw, max(n - 7, 1))
            body = body[:n - 1]
            for c in "0123456789":
                if luhn(body + c):
                    full = body + c; break
            it = iter(full)
            return "".join(next(it) if ch.isdigit() else ch for ch in v) if len(raw) == n else full
        if action == "fake_iban":
            raw = v.replace(" ", "").upper(); cc = raw[:2] if raw[:2].isalpha() else "GB"
            rest = self.shape("iban", raw[4:]).upper()
            chk = 98 - int("".join(str(int(c, 36)) for c in rest + cc + "00")) % 97
            out = f"{cc}{chk:02d}{rest}"
            return " ".join(out[i:i + 4] for i in range(0, len(out), 4)) if " " in v else out
        if action == "fake_id_auto":  # mixed national ids: pick the fake by each value's own format
            if RX_SSN.fullmatch(v):
                return self.apply("fake_ssn", v, domain)
            if RX_NINO.fullmatch(v) or re.fullmatch(r"[A-Z]{2} ?\d{2} ?\d{2} ?\d{2} ?[A-Z]", v, re.I):
                return self.apply("fake_nino", v, domain)
            return self.shape(domain, v)
        if action == "fake_digits":
            return self.unclash(domain, v, lambda x: self.shape(domain, x)[:len(v)])
        if action == "fake_ip":
            d = self.h("ip", v)
            return "10." + ".".join(str(int(d[i:i + 2], 16)) for i in (0, 2, 4))
        if action in ("shift_date", "generalise_date"):
            fmt, dt = parse_date(v)
            if not dt:  # unreadable: never leave it
                return "[REDACTED]"
            if action == "generalise_date":
                return str(dt.year)
            for i in range(20):  # never land on another real date in the same column
                days = self.num("shift", f"{entity or v}~{i}" if i else entity or v, 2 * self.shift_days + 1) - self.shift_days or 1
                out = (dt + timedelta(days=days)).strftime(fmt)
                f = re.search(r"\.(\d+)", v) if "%f" in fmt else None  # keep the original fraction and offset style
                out = re.sub(r"\.\d{6}", "." + out.split(".")[-1][:len(f.group(1))], out) if f else out
                out = out[:-2] + ":" + out[-2:] if "%z" in fmt and re.search(r"[+-]\d\d:\d\d$", v) else out
                if out not in self.avoid.get(domain, ()):
                    break
            return out
        if action == "generalise_postcode":
            m = re.match(r"^(\d{3})\d{2}", v)
            if m:
                return m.group(1) + "XX"
            m = re.match(r"^([A-Z]{1,2}\d[A-Z\d]?)\s*\d[A-Z]{2}$", v.upper())
            return m.group(1) if m else "[REDACTED]"
        if action == "age_band":  # a birth date -> 10-year age band at the reference date
            fmt, dt = parse_date(v)
            if not dt:
                return "[REDACTED]"
            ref = self.ref_date
            age = ref.year - dt.year - ((ref.month, ref.day) < (dt.month, dt.day))
            return f"{age // 10 * 10}-{age // 10 * 10 + 9}"
        if action == "generalise_age":
            try:
                a = int(float(v)); return f"{a // 10 * 10}-{a // 10 * 10 + 9}"
            except ValueError:
                return value
        if action in ("fake_first_name", "fake_last_name", "fake_full_name"):
            return self.name(action, v)
        if action == "fake_address":
            return f"{self.num('addr', v, 899) + 1} {STREETS[self.num('st', v, len(STREETS))]} {SUFFIX[self.num('sx', v, len(SUFFIX))]}"
        if action == "scrub_text":
            return self.scrub(value)
        if action == "drop":
            return None
        sys.exit(f"unknown action '{action}'")

    def phone(self, v, seed):
        dg = re.sub(r"\D", "", v)
        if (dg.startswith("447") and len(dg) == 12) or (dg.startswith("07") and len(dg) == 11):
            return ("+44 7700 900" if dg.startswith("44") else "07700 900") + self.digits("phone", seed, 3)
        if (dg.startswith("44") and len(dg) == 12) or (dg.startswith("0") and len(dg) == 11 and v.lstrip()[:1] != "+"):  # UK landline: drama range
            return ("+44 20 7946 0" if dg.startswith("44") else "020 7946 0") + self.digits("phone", seed, 3)
        if (len(dg) == 10 and dg[0] in "23456789") or (len(dg) == 11 and dg[0] == "1"):  # North American: reserved 555-01xx
            return f"555-01{self.digits('phone', seed, 2)}"
        keep = 2 if v.lstrip().startswith("+") else 1 if dg[:1] == "0" else 0  # elsewhere: keep the layout; "000" after the prefix is never assigned
        it = iter(dg[:keep] + "000" + self.digits("phone", seed, max(len(dg) - keep - 3, 1)))
        return "".join(next(it, "0") if ch.isdigit() else ch for ch in v.split("ext")[0].split("x")[0].rstrip())

    def pick(self, pool, kind, v):
        """A fake name from the pool that isn't any real name in the data."""
        real = self.avoid.get("__names__", set())
        i = self.num(kind, v.lower(), len(pool))
        for k in range(len(pool)):
            c = pool[(i + k) % len(pool)]
            if c.lower() not in real:
                return c
        return pool[i]

    def name(self, action, v):
        parts = v.split()
        if action == "fake_first_name":
            out = self.pick(FIRSTS, "first", v)
        elif action == "fake_last_name":
            out = self.pick(LASTS, "last", v)
        else:
            out = " ".join([self.pick(FIRSTS, "first", parts[0])] + [self.pick(LASTS, "last", p) for p in parts[1:]]) if parts else v
        for o, f in zip(parts if action == "fake_full_name" else [v], out.split() if action == "fake_full_name" else [out]):
            if len(o) > 1:
                self.names[o.lower()] = f
        self.names[v.lower()] = out
        return out

    def scrub(self, text):
        t = text_pii.replace(text, self, getattr(self, "presidio", None)) if text_pii else text
        t = RX_EMAIL.sub(lambda m: self.apply("fake_email", m.group(0), "email"), t)
        t = RX_SSN.sub(lambda m: self.apply("fake_ssn", m.group(0), "ssn"), t)
        t = RX_NINO.sub(lambda m: self.apply("fake_nino", m.group(0), "nino"), t)
        t = RX_CARD.sub(lambda m: self.apply("fake_card", m.group(0), "card") if luhn(re.sub(r"\D", "", m.group(0))) else m.group(0), t)
        t = RX_PHONE.sub(lambda m: self.apply("fake_phone", m.group(0), "phone") if 9 <= len(re.sub(r"\D", "", m.group(0))) <= 15 else m.group(0), t)
        t = RX_ADDR.sub(lambda m: self.apply("fake_address", m.group(0), "addr"), t)
        if self.names:
            keys = sorted((k for k in self.names if len(k) > 2), key=len, reverse=True)
            if keys:
                rx = re.compile(r"\b(" + "|".join(map(re.escape, keys)) + r")\b", re.I)
                t = rx.sub(lambda m: self.names[m.group(0).lower()], t)
            short = [k for k in self.names if len(k) == 2]  # two-letter names (Li, Wu, Lê) only when capitalised
            if short:
                t = re.sub(r"\b(" + "|".join(re.escape(k.title()) for k in short) + r")\b", lambda m: self.names[m.group(0).lower()], t)
        return t


RX_EMAIL = re.compile(r"\b[\w.+'-]+@[\w-]+(?:\.[\w-]+)+\b")
RX_SSN = re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b")
RX_NINO = re.compile(r"\b(?!BG|GB|NK|KN|TN|NT|ZZ|QQ)[A-CEGHJ-PR-TW-Z][A-CEGHJ-NPR-TW-Z] ?\d{2} ?\d{2} ?\d{2} ?[A-D]\b", re.I)
RX_CARD = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")
RX_PHONE = re.compile(r"(?:(?<!\w)(?<!\d\.)(?:\+?\d{1,3}[ .-]?)?(?:\(\d{2,5}\)[ .-]?)?\d{2,5}[ .-]?\d{3,6}(?:[ .-]?\d{3,4})?(?!\w|\.\d)|(?<![\w.])(?:\+\d{1,3}[ .]?(?:\(0\)[ .]?)?|0)\d{1,4}(?:[ .]\d{2,4}){2,5}(?![\w.]|\.\d))")
RX_ADDR = re.compile(r"\b\d{1,5}[A-Za-z]? [A-Za-z0-9 .'-]{2,40} (?:st|street|rd|road|ave|avenue|ln|lane|dr|drive|ct|court|blvd|way|pl|place|close|crescent|terrace|gardens|sq|square)\b\.?", re.I)
DATE_FMTS = ["%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%S%z",
             "%Y-%m-%dT%H:%M:%S.%f%z", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%d.%m.%Y", "%m/%d/%y", "%d/%m/%y", "%d.%m.%y", "%Y/%m/%d", "%Y%m%d",
             "%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y", "%d-%b-%Y", "%d-%b-%y"]


def parse_date(v):
    for f in DATE_FMTS:
        try:
            return f, datetime.strptime(v, f)
        except ValueError:
            pass
    return None, None



def sniff(path):
    """Encoding, BOM, delimiter, quoting and line ending of a delimited text file, so output can match it."""
    raw = open(path, "rb").read()
    encs = ["utf-16"] if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig", "cp1252", "latin-1"]
    for enc in encs:
        try:
            text = raw.decode(enc); break
        except UnicodeDecodeError:
            pass
    lines = text.splitlines()[:50]
    best = (0, ",")
    for d in (",", ";", "\t", "|"):
        counts = [len(r) for r in csv.reader(lines, delimiter=d)]
        if counts and counts[0] > 1:
            score = counts[0] * sum(c == counts[0] for c in counts) / len(counts)
            best = max(best, (score, d))
    d = best[1]; head = lines[0] if lines else ""
    fmt = {"encoding": "utf-8" if enc == "utf-8-sig" else enc, "bom": raw[:3] == b"\xef\xbb\xbf", "delimiter": d,
           "newline": "\r\n" if "\r\n" in text[:5000] else "\n", "quote_all": bool(head) and all(x.startswith('"') for x in head.split(d))}
    rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=d))
    return rows, fmt


def luhn(d):
    s, alt = 0, False
    for ch in reversed(d):
        n = int(ch)
        if alt:
            n = n * 2 - 9 if n > 4 else n * 2
        s += n; alt = not alt
    return s % 10 == 0


ORDER = {"fake_first_name": 0, "fake_last_name": 0, "fake_full_name": 0}  # names first, so free text can reuse them


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan"); ap.add_argument("--key-file", required=True); ap.add_argument("--out-dir", required=True)
    ap.add_argument("--date-shift-days", type=int, default=180)
    ap.add_argument("--reference-date", help="date for age_band (YYYY-MM-DD; default today)")
    a = ap.parse_args()
    plan = json.load(open(a.plan, encoding="utf-8"))
    if not os.path.exists(a.key_file):
        with open(a.key_file, "w") as f:
            f.write(secrets.token_hex(32))
        print(f"Created a new key in {a.key_file}: keep it secret and don't share it with the output")
    key = bytes.fromhex(open(a.key_file).read().strip())
    os.makedirs(a.out_dir, exist_ok=True)
    if os.path.abspath(os.path.dirname(a.key_file) or ".") == os.path.abspath(a.out_dir):
        sys.exit("Keep the key file outside the output folder.")
    base = os.path.dirname(os.path.abspath(a.plan))
    srcs = {os.path.splitext(os.path.basename(p))[0]: p if os.path.isabs(p) else os.path.join(base, p) for p in plan["sources"]}
    loaded, fmts = {}, {}
    for t, info in plan["tables"].items():
        r, fmts[t] = sniff(srcs[t])
        loaded[t] = (r[0], r[1:], {c["column"]: c for c in info["columns"]})
    avoid = {}  # real values: fakes must not equal them
    for t, (head, rows, cols) in loaded.items():
        for i, c in enumerate(head):
            spec = cols.get(c, {})
            if spec.get("action") in ("pseudonymise", "fake_digits", "fake_phone", "shift_date"):
                dom = "phone" if spec["action"] == "fake_phone" else spec.get("domain") or f"{t}.{c}"
                avoid.setdefault(dom, set()).update(r[i].strip() for r in rows if i < len(r))
            if spec.get("action") in ("fake_first_name", "fake_last_name", "fake_full_name"):
                avoid.setdefault("__names__", set()).update(w.lower() for r in rows if i < len(r) for w in r[i].split())
    fk = Faker(key, a.date_shift_days, avoid, datetime.strptime(a.reference_date, "%Y-%m-%d") if a.reference_date else None)
    fk.presidio = plan.get("presidio")
    # pass 1: names (scrub_text reuses them); pass 2: the rest
    out = {t: [list(row) for row in rows] for t, (head, rows, cols) in loaded.items()}
    summary = {}
    for p in (0, 1):
        for t, (head, rows, cols) in loaded.items():
            ent = next((i for i, c in enumerate(head) if cols.get(c, {}).get("entity")), None)
            if ent is None:
                ent = next((i for i, c in enumerate(head) if cols.get(c, {}).get("type") == "identifier"), None)
            for i, c in enumerate(head):
                spec = cols.get(c, {"action": "keep", "domain": f"{t}.{c}"})
                act = spec["action"]
                if (ORDER.get(act, 1) != p) or act in ("keep", "drop"):
                    continue
                if act == "generalise_rare":
                    n = int(spec.get("min_count", 5)); cnt = {}
                    for row in rows:
                        if i < len(row):
                            cnt[row[i].strip()] = cnt.get(row[i].strip(), 0) + 1
                    for k, row in enumerate(rows):
                        if i < len(row) and row[i].strip() and cnt[row[i].strip()] < n:
                            out[t][k][i] = "Other"
                    summary.setdefault(t, {})[c] = act
                    continue
                for k, row in enumerate(rows):
                    if i < len(row):
                        out[t][k][i] = fk.apply(act, row[i], spec.get("domain") or f"{t}.{c}", row[ent] if ent is not None and ent < len(row) else None)
                summary.setdefault(t, {})[c] = act
    for t, (head, rows, cols) in loaded.items():
        keep = [i for i, c in enumerate(head) if cols.get(c, {}).get("action") != "drop"]
        fm = fmts[t]; buf = io.StringIO()
        w = csv.writer(buf, delimiter=fm["delimiter"], lineterminator=fm["newline"], quoting=csv.QUOTE_ALL if fm["quote_all"] else csv.QUOTE_MINIMAL)
        w.writerow([head[i] for i in keep])
        for row in out[t]:
            w.writerow([row[i] if i < len(row) else "" for i in keep])
        try:  # same encoding, BOM, delimiter, quoting and line endings as the source
            data = buf.getvalue().encode(fm["encoding"])
        except UnicodeEncodeError:
            data = buf.getvalue().encode("utf-8"); print(f"note: {t} written as UTF-8 (a value didn't fit {fm['encoding']})")
        open(os.path.join(a.out_dir, os.path.basename(srcs[t])), "wb").write((b"\xef\xbb\xbf" if fm["bom"] else b"") + data)
        dropped = [c for c in head if cols.get(c, {}).get("action") == "drop"]
        print(f"{t}: {len(rows)} rows; " + ", ".join(f"{c}={act}" for c, act in summary.get(t, {}).items()) + (f"; dropped {', '.join(dropped)}" if dropped else ""))
    print(f"Written to {a.out_dir}. Next: python risk_report.py {a.plan} {a.out_dir}")


if __name__ == "__main__":
    main()
