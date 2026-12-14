#!/usr/bin/env python3
"""Shared helpers for schedule-to-calendar: iCalendar (RFC 5545) writing and reading, time zones, repeat rules.

Standard library only (Python 3.9+). Named time zones come from the system time zone database; on Windows,
install it once with `pip install tzdata`.
"""
import hashlib, re
from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:  # Python 3.8
    ZoneInfo = None
    ZoneInfoNotFoundError = Exception

DAYS = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
DAY_WORDS = {"mon": "MO", "tue": "TU", "wed": "WE", "thu": "TH", "fri": "FR", "sat": "SA", "sun": "SU"}
FREQS = ("DAILY", "WEEKLY", "MONTHLY", "YEARLY")


class CalendarError(ValueError):
    pass


WINDOWS_ZONES = {  # names Outlook and Exchange write, mapped to IANA names (Unicode CLDR mapping, main zones)
    "GMT Standard Time": "Europe/London", "Greenwich Standard Time": "Atlantic/Reykjavik",
    "W. Europe Standard Time": "Europe/Berlin", "Romance Standard Time": "Europe/Paris",
    "Central Europe Standard Time": "Europe/Budapest", "Central European Standard Time": "Europe/Warsaw",
    "E. Europe Standard Time": "Europe/Chisinau", "GTB Standard Time": "Europe/Bucharest", "FLE Standard Time": "Europe/Kiev",
    "Russian Standard Time": "Europe/Moscow", "Turkey Standard Time": "Europe/Istanbul", "Israel Standard Time": "Asia/Jerusalem",
    "Arabian Standard Time": "Asia/Dubai", "India Standard Time": "Asia/Kolkata", "China Standard Time": "Asia/Shanghai",
    "Singapore Standard Time": "Asia/Singapore", "Tokyo Standard Time": "Asia/Tokyo", "Korea Standard Time": "Asia/Seoul",
    "AUS Eastern Standard Time": "Australia/Sydney", "E. Australia Standard Time": "Australia/Brisbane",
    "W. Australia Standard Time": "Australia/Perth", "New Zealand Standard Time": "Pacific/Auckland",
    "South Africa Standard Time": "Africa/Johannesburg", "Egypt Standard Time": "Africa/Cairo",
    "Eastern Standard Time": "America/New_York", "Central Standard Time": "America/Chicago",
    "Mountain Standard Time": "America/Denver", "US Mountain Standard Time": "America/Phoenix",
    "Pacific Standard Time": "America/Los_Angeles", "Alaskan Standard Time": "America/Anchorage",
    "Hawaiian Standard Time": "Pacific/Honolulu", "Atlantic Standard Time": "America/Halifax",
    "Newfoundland Standard Time": "America/St_Johns", "Central Standard Time (Mexico)": "America/Mexico_City",
    "SA Pacific Standard Time": "America/Bogota", "E. South America Standard Time": "America/Sao_Paulo",
    "Argentina Standard Time": "America/Argentina/Buenos_Aires", "UTC": "UTC",
}


def iana(name):
    """IANA name for a Windows zone name (as Outlook writes), else the name unchanged."""
    return WINDOWS_ZONES.get(str(name).strip(), name) if name else name


def tz(name):
    name = iana(name)
    if not name or name.upper() in ("UTC", "Z", "ETC/UTC"):
        return timezone.utc
    if ZoneInfo is None:
        raise CalendarError("named time zones need Python 3.9 or later")
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, KeyError):
        raise CalendarError(f"unknown time zone '{name}': use an IANA name such as Europe/London or America/New_York "
                            "(on Windows, run `pip install tzdata` once)")


def is_utc(name):
    return not name or name.upper() in ("UTC", "Z", "ETC/UTC")


# ---------- text ----------
def escape(text):
    return (str(text).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
            .replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n"))


def unescape(text):
    out, i = [], 0
    while i < len(text):
        c = text[i]
        if c == "\\" and i + 1 < len(text):
            n = text[i + 1]
            out.append("\n" if n in "nN" else n)
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def fold(line):
    """Fold a content line at 75 octets without splitting a UTF-8 character (RFC 5545 3.1)."""
    b = line.encode("utf-8")
    if len(b) <= 75:
        return line
    parts, cur, limit = [], b"", 75
    for ch in line:
        e = ch.encode("utf-8")
        if len(cur) + len(e) > limit:
            parts.append(cur)
            cur, limit = b"", 74  # continuation lines start with a space
        cur += e
    parts.append(cur)
    return "\r\n ".join(p.decode("utf-8") for p in parts)


def unfold(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return re.sub(r"\n[ \t]", "", text).split("\n")


def uid(*parts):
    return hashlib.sha1("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:20] + "@schedule-to-calendar"


# ---------- dates ----------
def parse_dt(value, field="start"):
    """'2027-01-09' -> date; '2027-01-09T10:30' or '2027-01-09 10:30' -> naive datetime."""
    v = str(value).strip().replace(" ", "T", 1)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        return date.fromisoformat(v)
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})T(\d{1,2}):(\d{2})(?::(\d{2}))?", v)
    if m:
        d = date.fromisoformat(m.group(1))
        return datetime(d.year, d.month, d.day, int(m.group(2)), int(m.group(3)), int(m.group(4) or 0))
    raise CalendarError(f"{field} '{value}' is not YYYY-MM-DD or YYYY-MM-DDTHH:MM")


def fmt_date(d):
    return d.strftime("%Y%m%d")


def fmt_local(dt):
    return dt.strftime("%Y%m%dT%H%M%S")


def fmt_utc(dt):
    return dt.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def local_issue(naive, zone):
    """'gap' if the local time doesn't exist (clocks go forward), 'fold' if it happens twice, else None."""
    if is_utc(zone):
        return None
    z = tz(zone)
    a = naive.replace(tzinfo=z, fold=0)
    b = naive.replace(tzinfo=z, fold=1)
    if a.utcoffset() == b.utcoffset():
        return None
    back = a.astimezone(timezone.utc).astimezone(z).replace(tzinfo=None)
    return "gap" if back != naive else "fold"


# ---------- VTIMEZONE ----------
def _offset(z, utc_dt):
    return utc_dt.astimezone(z).utcoffset()


def _fmt_off(td):
    s = int(td.total_seconds())
    sign = "+" if s >= 0 else "-"
    s = abs(s)
    return f"{sign}{s // 3600:02d}{(s % 3600) // 60:02d}" + (f"{s % 60:02d}" if s % 60 else "")


def vtimezone(name, first_year, last_year):
    """VTIMEZONE lines covering first_year..last_year, with one observance per actual transition."""
    z = tz(name)
    start = datetime(first_year, 1, 1, tzinfo=timezone.utc)
    end = datetime(last_year + 1, 1, 1, tzinfo=timezone.utc)
    obs = []
    prev = _offset(z, start)
    first_local = start.astimezone(z)
    obs.append(("DAYLIGHT" if first_local.dst() else "STANDARD", first_local.replace(tzinfo=None, month=1, day=1, hour=0, minute=0, second=0),
                prev, prev, first_local.tzname()))
    t = start
    while t < end:
        nxt = t + timedelta(hours=6)
        o = _offset(z, nxt)
        if o != prev:
            lo, hi = t, nxt  # find the exact minute
            while hi - lo > timedelta(minutes=1):
                mid = lo + (hi - lo) / 2
                if _offset(z, mid) == prev:
                    lo = mid
                else:
                    hi = mid
            hi = hi.replace(second=0, microsecond=0)
            if _offset(z, hi) == prev:
                hi += timedelta(minutes=1)
            loc = hi.astimezone(z)
            local_before = (hi + prev).replace(tzinfo=None)  # wall time in the old offset
            obs.append(("DAYLIGHT" if loc.dst() else "STANDARD", local_before, prev, o, loc.tzname()))
            prev = o
        t = nxt
    lines = ["BEGIN:VTIMEZONE", f"TZID:{name}"]
    for kind, local, frm, to, abbr in obs:
        lines += [f"BEGIN:{kind}", f"DTSTART:{fmt_local(local)}", f"TZOFFSETFROM:{_fmt_off(frm)}", f"TZOFFSETTO:{_fmt_off(to)}"]
        if abbr:
            lines.append(f"TZNAME:{escape(abbr)}")
        lines.append(f"END:{kind}")
    lines.append("END:VTIMEZONE")
    return lines


# ---------- repeat rules ----------
def day_code(word):
    w = str(word).strip().lower()[:3]
    if w.upper() in DAYS:
        return w.upper()
    if w in DAY_WORDS:
        return DAY_WORDS[w]
    raise CalendarError(f"unknown weekday '{word}'")


def build_rrule(rep, start, zone):
    """rep: {"freq", "interval"?, "days"?, "until"?, "count"?, "month_day"?, "nth"?} -> RRULE value."""
    freq = str(rep.get("freq", "")).upper()
    if freq not in FREQS:
        raise CalendarError(f"repeat.freq must be one of {', '.join(FREQS)}")
    parts = [f"FREQ={freq}"]
    if int(rep.get("interval", 1)) != 1:
        parts.append(f"INTERVAL={int(rep['interval'])}")
    days = [day_code(d) for d in rep.get("days") or []]
    if days:
        nth = rep.get("nth")
        parts.append("BYDAY=" + ",".join((f"{int(nth)}" if nth else "") + d for d in days))
    if rep.get("month_day"):
        parts.append(f"BYMONTHDAY={int(rep['month_day'])}")
    if rep.get("count") and rep.get("until"):
        raise CalendarError("repeat has both count and until: keep one")
    if rep.get("count"):
        parts.append(f"COUNT={int(rep['count'])}")
    if rep.get("until"):
        u = parse_dt(rep["until"], "repeat.until")
        ud = u if isinstance(u, date) and not isinstance(u, datetime) else u.date()
        sd = start if not isinstance(start, datetime) else start.date()
        if ud < sd:
            raise CalendarError(f"repeat.until {ud} is before the first date {sd}")
        if not isinstance(start, datetime):
            parts.append(f"UNTIL={fmt_date(ud)}")
        else:  # inclusive: the end of that local day, in UTC (RFC 5545 3.3.10)
            last = datetime(ud.year, ud.month, ud.day, 23, 59, 59)
            parts.append("UNTIL=" + (fmt_utc(last.replace(tzinfo=tz(zone)))))
    return ";".join(parts)


def parse_rrule(value):
    rule = {}
    for p in value.split(";"):
        if "=" in p:
            k, v = p.split("=", 1)
            rule[k.upper()] = v
    return rule


def _add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    return d.year + y, m + 1


def _nth_weekday(year, month, wd, n):
    first = date(year, month, 1)
    if n > 0:
        d = first + timedelta(days=(wd - first.weekday()) % 7 + 7 * (n - 1))
        return d if d.month == month else None
    nm = date(year + (month == 12), month % 12 + 1, 1)
    last = nm - timedelta(days=1)
    d = last - timedelta(days=(last.weekday() - wd) % 7 + 7 * (-n - 1))
    return d if d.month == month else None


SUPPORTED = {"FREQ", "INTERVAL", "COUNT", "UNTIL", "BYDAY", "BYMONTHDAY", "WKST"}


def expand(start, rule, exdates=(), limit=5000, until_override=None):
    """Occurrence start dates/datetimes (naive, local) for the common RRULE subset; raises on other parts."""
    extra = set(rule) - SUPPORTED
    if extra:
        raise CalendarError("repeat rule parts not expanded here: " + ", ".join(sorted(extra)))
    freq, interval = rule["FREQ"], int(rule.get("INTERVAL", 1))
    count = int(rule["COUNT"]) if "COUNT" in rule else None
    until = None
    if "UNTIL" in rule:
        u = rule["UNTIL"]
        until = date(int(u[:4]), int(u[4:6]), int(u[6:8]))  # compare by date: UNTIL is the end of that day
    if until_override and (until is None or until_override < until):
        until = until_override
    is_dt = isinstance(start, datetime)
    sd = start.date() if is_dt else start
    tod = start.time() if is_dt else None
    byday = []
    for tok in (rule.get("BYDAY") or "").split(","):
        if tok:
            m = re.fullmatch(r"([+-]?\d{1,2})?(MO|TU|WE|TH|FR|SA|SU)", tok)
            if not m:
                raise CalendarError(f"bad BYDAY '{tok}'")
            byday.append((int(m.group(1)) if m.group(1) else 0, DAYS.index(m.group(2))))
    bymd = [int(x) for x in rule["BYMONTHDAY"].split(",")] if rule.get("BYMONTHDAY") else []
    ex = set(exdates)
    out, n_seen, i = [], 0, 0

    def emit(d):
        nonlocal n_seen
        if d < sd:
            return True
        if until and d > until:
            return False
        n_seen += 1
        if count and n_seen > count:
            return False
        occ = datetime.combine(d, tod) if is_dt else d
        if occ not in ex and d not in ex:
            out.append(occ)
        return True

    while len(out) < limit and i < 100000:
        if freq == "DAILY":
            cands = [sd + timedelta(days=i * interval)]
        elif freq == "WEEKLY":
            week0 = sd - timedelta(days=sd.weekday())
            wk = week0 + timedelta(weeks=i * interval)
            cands = sorted(wk + timedelta(days=wd) for _, wd in byday) if byday else [sd + timedelta(weeks=i * interval)]
        elif freq == "MONTHLY":
            y, m = _add_months(sd, i * interval)
            cands = []
            if byday:
                for n, wd in byday:
                    if n:
                        d = _nth_weekday(y, m, wd, n)
                        if d:
                            cands.append(d)
                    else:
                        d = date(y, m, 1)
                        while d.month == m:
                            if d.weekday() == wd:
                                cands.append(d)
                            d += timedelta(days=1)
            else:
                for md in bymd or [sd.day]:
                    try:
                        cands.append(date(y, m, md))
                    except ValueError:
                        pass  # 31st in a short month: skipped, as RFC 5545 requires
            cands.sort()
        else:  # YEARLY
            y = sd.year + i * interval
            try:
                cands = [date(y, sd.month, sd.day)]
            except ValueError:
                cands = []
        stop = False
        for d in cands:
            if not emit(d):
                stop = True
                break
        if stop or (count and n_seen >= count):
            break
        if not count and not until and i * interval > 3650:
            break
        i += 1
    return out


# ---------- reading .ics ----------
def parse_ics(text):
    """Return {"calendar": {...}, "events": [...], "timezones": set(), "raw_lines": [...]} from iCalendar text."""
    lines = unfold(text)
    cal, events, tzids, stack, cur = {}, [], set(), [], None
    for ln in lines:
        if not ln.strip():
            continue
        m = re.match(r"([A-Za-z0-9-]+)((?:;[^:]*)?):(.*)$", ln)
        if not m:
            continue
        name, params, value = m.group(1).upper(), m.group(2), m.group(3)
        pdict = {}
        for p in re.findall(r';([A-Za-z0-9-]+)=("[^"]*"|[^;]*)', params):
            pdict[p[0].upper()] = p[1].strip('"')
        if name == "BEGIN":
            stack.append(value.upper())
            if value.upper() == "VEVENT":
                cur = {"props": []}
            continue
        if name == "END":
            if stack:
                stack.pop()
            if value.upper() == "VEVENT" and cur is not None:
                events.append(cur)
                cur = None
            continue
        if stack and stack[-1] == "VTIMEZONE" and name == "TZID":
            tzids.add(value)
        if cur is not None and stack and stack[-1] == "VEVENT":
            cur["props"].append((name, pdict, value))
        elif stack == ["VCALENDAR"]:
            cal[name] = value
    return {"calendar": cal, "events": events, "timezones": tzids}


def prop(ev, name):
    for n, p, v in ev["props"]:
        if n == name:
            return p, v
    return None, None


def props(ev, name):
    return [(p, v) for n, p, v in ev["props"] if n == name]


def ics_value_to_dt(params, value):
    """-> (date or naive datetime, tzid or 'UTC' or None)."""
    v = value.strip()
    if params.get("VALUE", "").upper() == "DATE" or re.fullmatch(r"\d{8}", v):
        return date(int(v[:4]), int(v[4:6]), int(v[6:8])), None
    m = re.fullmatch(r"(\d{8})T(\d{6})(Z?)", v)
    if not m:
        raise CalendarError(f"bad date-time '{value}'")
    d, t = m.group(1), m.group(2)
    dt = datetime(int(d[:4]), int(d[4:6]), int(d[6:8]), int(t[:2]), int(t[2:4]), int(t[4:6]))
    if m.group(3):
        return dt, "UTC"
    return dt, params.get("TZID")
