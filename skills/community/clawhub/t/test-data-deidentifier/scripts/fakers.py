"""Fake-value generators for deidentify.py: keyed, deterministic pseudonyms that keep each value's format."""
import hashlib, hmac, os, re, sys
from datetime import datetime, timedelta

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
        self.given, self.taken = {}, {}  # (domain, value) -> pseudonym; domain -> pseudonyms already used

    def unclash(self, domain, value, make):
        """Re-draw until the pseudonym is neither some other real value in the domain nor another value's pseudonym,
        so two different IDs never merge (short IDs keep their length, so plain hashing would collide)."""
        if (domain, value) in self.given:
            return self.given[(domain, value)]
        taken = self.taken.setdefault(domain, set())
        for i in range(200):
            out = make(f"{value}~{i}" if i else value)
            if out not in self.avoid.get(domain, ()) and out != value and out not in taken:
                break
        taken.add(out)
        self.given[(domain, value)] = out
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

def luhn(d):
    s, alt = 0, False
    for ch in reversed(d):
        n = int(ch)
        if alt:
            n = n * 2 - 9 if n > 4 else n * 2
        s += n; alt = not alt
    return s % 10 == 0
