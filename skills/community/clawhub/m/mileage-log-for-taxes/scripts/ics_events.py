"""Read appointments from .ics calendars for mileage_log.py: repeating events (RRULE DAILY / WEEKLY / MONTHLY /
YEARLY with BYDAY, BYMONTHDAY, INTERVAL, COUNT, UNTIL; EXDATE; moved or cancelled single instances) are expanded,
cancelled events are dropped, and Outlook's Windows time zone names are mapped to IANA zones. Standard library only."""
import calendar
import re
from collections import defaultdict
from datetime import datetime, time, timedelta, timezone

# Windows zone name (without " Standard Time") -> IANA, for calendars exported from Outlook / Exchange
WIN = dict(x.split("=") for x in (
    "Eastern=America/New_York;US Eastern=America/Indianapolis;Central=America/Chicago;Mountain=America/Denver;"
    "US Mountain=America/Phoenix;Pacific=America/Los_Angeles;Alaskan=America/Anchorage;Hawaiian=Pacific/Honolulu;"
    "Atlantic=America/Halifax;Newfoundland=America/St_Johns;Canada Central=America/Regina;"
    "Central Standard Time (Mexico)=America/Mexico_City;SA Pacific=America/Bogota;E. South America=America/Sao_Paulo;"
    "Argentina=America/Buenos_Aires;GMT=Europe/London;Greenwich=Atlantic/Reykjavik;W. Europe=Europe/Berlin;"
    "Romance=Europe/Paris;Central Europe=Europe/Budapest;Central European=Europe/Warsaw;GTB=Europe/Bucharest;"
    "FLE=Europe/Kiev;E. Europe=Europe/Chisinau;Turkey=Europe/Istanbul;Israel=Asia/Jerusalem;Russian=Europe/Moscow;"
    "South Africa=Africa/Johannesburg;Egypt=Africa/Cairo;W. Central Africa=Africa/Lagos;Arabian=Asia/Dubai;"
    "Arab=Asia/Riyadh;India=Asia/Kolkata;Pakistan=Asia/Karachi;SE Asia=Asia/Bangkok;China=Asia/Shanghai;"
    "Singapore=Asia/Singapore;Taipei=Asia/Taipei;Tokyo=Asia/Tokyo;Korea=Asia/Seoul;W. Australia=Australia/Perth;"
    "AUS Central=Australia/Darwin;Cen. Australia=Australia/Adelaide;E. Australia=Australia/Brisbane;"
    "AUS Eastern=Australia/Sydney;Tasmania=Australia/Hobart;New Zealand=Pacific/Auckland;UTC=UTC").split(";"))
DAYS = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]


def _zone(tzid, vtz, fallback, warn):
    """TZID -> tzinfo; None means this computer's zone (DST-correct per date)."""
    name = tzid.strip('"')
    short = re.sub(r" (Standard|Daylight) Time$", "", name)
    tail = re.search(r"[A-Za-z]+/[A-Za-z_]+(?:/[A-Za-z_]+)?$", name)  # e.g. /mozilla.org/.../Europe/London
    for c in (name, WIN.get(short) or WIN.get(name), tail and tail.group(0)):
        if c:
            try:
                from zoneinfo import ZoneInfo
                return ZoneInfo(c)
            except Exception:
                pass
    offs = set(re.findall(r"TZOFFSETTO:([+-])(\d\d)(\d\d)", vtz.get(name, "")))
    if len(offs) == 1:  # a VTIMEZONE with one fixed offset
        s, h, m = offs.pop()
        return timezone((1 if s == "+" else -1) * timedelta(hours=int(h), minutes=int(m)))
    warn.append(f"calendar time zone '{name}' not recognised: read as " + (f"{fallback}" if fallback else "this computer's zone")
                + ("" if fallback else "; pass --tz"))
    return fallback


def _occurrences(base, rule, limit, exdates):
    """Expand an RRULE from base (naive wall time) up to limit (naive)."""
    r = dict(p.split("=", 1) for p in rule.upper().split(";") if "=" in p)
    freq, step = r.get("FREQ"), max(1, int(r.get("INTERVAL", 1)))
    count = int(r["COUNT"]) if "COUNT" in r else None
    if "UNTIL" in r:
        u = r["UNTIL"]
        limit = min(limit, datetime.strptime(u[:15], "%Y%m%dT%H%M%S") if "T" in u else datetime.combine(datetime.strptime(u[:8], "%Y%m%d"), time.max))
    byday = [re.match(r"([+-]?\d*)(MO|TU|WE|TH|FR|SA|SU)$", x) for x in r.get("BYDAY", "").split(",") if x]
    byday = [m for m in byday if m]
    bymd = [int(x) for x in r.get("BYMONTHDAY", "").split(",") if re.fullmatch(r"-?\d+", x)]
    at = lambda y, m, d: datetime(y, m, d, base.hour, base.minute, base.second)  # noqa: E731
    out, n = [], 0
    for k in range(5000):
        if freq == "DAILY":
            cands = [base + timedelta(days=k * step)]
            cands = [c for c in cands if not byday or DAYS[c.weekday()] in [b.group(2) for b in byday]]
        elif freq == "WEEKLY":
            mon = base - timedelta(days=base.weekday()) + timedelta(weeks=k * step)
            cands = sorted(mon + timedelta(days=DAYS.index(b.group(2))) for b in byday) if byday else [base + timedelta(weeks=k * step)]
        elif freq in ("MONTHLY", "YEARLY"):
            mi = base.month - 1 + k * step * (12 if freq == "YEARLY" else 1)
            y, mo = base.year + mi // 12, mi % 12 + 1
            last = calendar.monthrange(y, mo)[1]
            days = set()
            for b in byday if freq == "MONTHLY" else []:
                ds = [d for d in range(1, last + 1) if calendar.weekday(y, mo, d) == DAYS.index(b.group(2))]
                o = int(b.group(1) or 0)
                days |= set(ds if not o else ds[o - 1:o] if o > 0 else ds[o:len(ds) + o + 1])
            days |= {d if d > 0 else last + d + 1 for d in bymd}
            if not days:
                days = {base.day}
            cands = [at(y, mo, d) for d in sorted(days) if 1 <= d <= last]
        else:
            return [base]
        for c in cands:
            if c < base:
                continue
            n += 1
            if c > limit or (count and n > count):
                return out
            if c not in exdates:
                out.append(c)
    return out


def read_ics(path, horizon=None, fallback=None, warn=None):
    """-> [(start, end, summary, location)] with aware datetimes. horizon: last date to expand repeats to;
    fallback: tzinfo for floating times and unknown zones (--tz), else this computer's zone."""
    warn = [] if warn is None else warn
    text = re.sub(r"\r?\n[ \t]", "", open(path, encoding="utf-8-sig").read().replace("\r\n", "\n"))
    vtz = {m.group(1).strip(): m.group(0) for m in re.finditer(r"BEGIN:VTIMEZONE\nTZID[^:]*:([^\n]*)\n.*?END:VTIMEZONE", text, re.S)}
    zones = {}

    def when(k, v):
        """-> (naive wall time, tzinfo or None for this computer's zone), or None for an all-day value."""
        v = v.strip()
        if not re.match(r"\d{8}T\d{6}", v):
            return None  # all-day: no time to match trips against
        d = datetime.strptime(v[:15], "%Y%m%dT%H%M%S")
        if v.endswith("Z"):
            return d, timezone.utc
        m = re.search(r"TZID=([^;:]+)", k)
        if m and m.group(1) not in zones:
            zones[m.group(1)] = _zone(m.group(1), vtz, fallback, warn)
        return d, zones[m.group(1)] if m else fallback

    aware = lambda d, z: d.replace(tzinfo=z) if z else d.astimezone()  # noqa: E731
    unesc = lambda v: v.replace("\\,", ",").replace("\\;", ";").replace("\\n", " ").strip()  # noqa: E731
    evs, moved = [], set()
    for block in re.findall(r"BEGIN:VEVENT\n(.*?)\nEND:VEVENT", text, re.S):
        f = defaultdict(list)
        for line in block.split("\n"):
            if ":" in line:
                k, v = line.split(":", 1)
                f[k.split(";")[0].upper()].append((k, v))
        one = lambda key: f[key][0] if f[key] else ("", "")  # noqa: E731
        rid = when(*one("RECURRENCE-ID")) if f["RECURRENCE-ID"] else None
        if rid:
            moved.add((one("UID")[1].strip(), rid[0]))
        evs.append((f, rid))
    out = []
    for f, rid in evs:
        one = lambda key: f[key][0] if f[key] else ("", "")  # noqa: E731
        s = when(*one("DTSTART"))
        if not s or one("STATUS")[1].strip().upper() == "CANCELLED":
            continue
        e = when(*one("DTEND"))
        dur = aware(*e) - aware(*s) if e else timedelta(hours=1)
        starts = [s[0]]
        if f["RRULE"] and not rid:
            limit = datetime.combine(horizon, time.max) if horizon else s[0] + timedelta(days=731)
            ex = {w[0] for k, v in f["EXDATE"] for w in [when(k, x) for x in v.split(",")] if w}
            uid = one("UID")[1].strip()
            starts = [x for x in _occurrences(s[0], one("RRULE")[1], limit, ex) if (uid, x) not in moved]
        for x in starts:
            st = aware(x, s[1])
            out.append((st, st + dur, unesc(one("SUMMARY")[1]), unesc(one("LOCATION")[1])))
    return out
