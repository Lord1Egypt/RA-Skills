"""Read and write the few bits of photo and video metadata the Takeout fixer needs (standard library only).

JPEG: does it have EXIF, what is DateTimeOriginal, and add a new EXIF block (date, time zone offset, GPS) to a JPEG
that has none. Existing EXIF is never rewritten in place (maker notes inside it break if moved): when it has no
date, the date goes into new copies of its directories appended at the end, and every existing byte stays put.
Dates: a date in a file name, and local time per date (daylight saving included) for EXIF.
MP4/MOV: read the movie header's creation time and set it when it is zero (WhatsApp and some editors leave it 0).
"""
import os
import re
import struct
import sys
import time
from datetime import datetime, timedelta, timezone

MP4_EPOCH = datetime(1904, 1, 1, tzinfo=timezone.utc)


# ---------------------------------------------------------------- dates and time zones
NAME_DATES = [  # (regex on the file stem, has time)
    (re.compile(r"(?:IMG|VID|PXL|MVIMG|PANO|BURST|Screenshot|Screen Shot|Snapchat)?[_ -]*(20\d\d)[-_]?(\d\d)[-_]?(\d\d)[_ -]+(\d\d)[-_.]?(\d\d)[-_.]?(\d\d)"), True),
    (re.compile(r"(?:IMG|VID|AUD|PTT|DOC|STK)-(20\d\d)(\d\d)(\d\d)-WA\d+"), False),  # WhatsApp: date only
    (re.compile(r"(?<!\d)(20\d\d)-(\d\d)-(\d\d)(?!\d)"), False),
]


def date_from_name(name):
    stem = os.path.splitext(os.path.basename(name))[0]
    for rx, has_time in NAME_DATES:
        m = rx.search(stem)
        if m:
            try:
                g = [int(x) for x in m.groups()]
                return datetime(*g[:3], *(g[3:6] if has_time else (12, 0, 0))), has_time
            except ValueError:
                continue
    return None, False


def local_zone(name):
    """A ZoneInfo for --tz, or None for this computer's zone (its own rules, daylight saving included)."""
    if not name:
        return None
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:
        sys.exit(f"unknown time zone {name!r} (use names like Europe/London; on Windows: pip install tzdata)")


def local_of(when_utc, tz):
    """Local time for a UTC moment, with the offset that applied on that date."""
    try:
        return when_utc.astimezone(tz) if tz else when_utc.astimezone()
    except (OSError, OverflowError, ValueError):  # dates the system can't convert (e.g. before 1970 on Windows)
        return when_utc.astimezone(datetime.now().astimezone().tzinfo)


def utc_of(naive, tz):
    try:
        loc = naive.replace(tzinfo=tz) if tz else naive.astimezone()
    except (OSError, OverflowError, ValueError):
        loc = naive.replace(tzinfo=datetime.now().astimezone().tzinfo)
    return loc.astimezone(timezone.utc)


def zone_label(tz):
    if tz:
        return getattr(tz, "key", str(tz))
    return f"this computer's time zone ({'/'.join(dict.fromkeys(time.tzname))}, daylight saving applied per date)"


# ---------------------------------------------------------------- JPEG
def jpeg_segments(data):
    """Yield (marker, start, length_incl_header) for segments before the image data."""
    if data[:2] != b"\xff\xd8":
        return
    i = 2
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            return
        mk = data[i + 1]
        if mk == 0xDA or mk == 0xD9:  # start of scan / end
            return
        if 0xD0 <= mk <= 0xD7 or mk == 0x01:
            i += 2
            continue
        ln = struct.unpack(">H", data[i + 2:i + 4])[0]
        yield mk, i, ln + 2
        i += ln + 2


def jpeg_exif(data):
    """Return the TIFF bytes of the Exif APP1 segment, or None."""
    for mk, st, ln in jpeg_segments(data):
        if mk == 0xE1 and data[st + 4:st + 10] == b"Exif\x00\x00":
            return data[st + 10:st + ln]
    return None


def _ifd_entries(t, off, end):
    n = struct.unpack(end + "H", t[off:off + 2])[0]
    for k in range(n):
        e = off + 2 + 12 * k
        yield struct.unpack(end + "HHI", t[e:e + 8]) + (t[e + 8:e + 12],)


def exif_date(tiff):
    """DateTimeOriginal (or DateTime) as a naive datetime, or None."""
    try:
        end = "<" if tiff[:2] == b"II" else ">"
        ifd0 = struct.unpack(end + "I", tiff[4:8])[0]
        found, exif_ptr = {}, None
        for tag, typ, cnt, raw in _ifd_entries(tiff, ifd0, end):
            if tag == 0x8769:
                exif_ptr = struct.unpack(end + "I", raw)[0]
            elif tag == 0x0132:
                found["dt"] = _ascii(tiff, end, cnt, raw)
        if exif_ptr:
            for tag, typ, cnt, raw in _ifd_entries(tiff, exif_ptr, end):
                if tag in (0x9003, 0x9004):
                    found.setdefault("dto" if tag == 0x9003 else "dtd", _ascii(tiff, end, cnt, raw))
        s = found.get("dto") or found.get("dtd") or found.get("dt")
        return datetime.strptime(s[:19], "%Y:%m:%d %H:%M:%S") if s and not s.startswith("0000") else None
    except (struct.error, ValueError, IndexError):
        return None


def _ascii(t, end, cnt, raw):
    b = raw[:cnt] if cnt <= 4 else t[struct.unpack(end + "I", raw)[0]:struct.unpack(end + "I", raw)[0] + cnt]
    return b.split(b"\x00")[0].decode("ascii", "replace")


def _rational(x, den=1):
    return (int(round(x * den)), den)


def build_exif(local_dt, offset_minutes=None, lat=None, lon=None, alt=None):
    """A complete little-endian Exif APP1 segment: DateTime, DateTimeOriginal, DateTimeDigitized, OffsetTime*,
    and GPS if given."""
    stamp = local_dt.strftime("%Y:%m:%d %H:%M:%S").encode() + b"\x00"
    off = None
    if offset_minutes is not None:
        sign = "+" if offset_minutes >= 0 else "-"
        off = f"{sign}{abs(offset_minutes) // 60:02d}:{abs(offset_minutes) % 60:02d}".encode() + b"\x00"
    ifd0 = [(0x0132, 2, stamp), (0x8769, 4, None)]
    exif = [(0x9000, 7, b"0232"), (0x9003, 2, stamp), (0x9004, 2, stamp)]
    if off:
        exif += [(0x9010, 2, off), (0x9011, 2, off)]
    gps = []
    if lat is not None and lon is not None:
        ifd0.append((0x8825, 4, None))

        def dms(v):
            v = abs(v)
            d = int(v)
            m = int((v - d) * 60)
            s = (v - d - m / 60) * 3600
            return [(d, 1), (m, 1), _rational(s, 10000)]
        gps = [(0x0000, 1, bytes([2, 3, 0, 0])), (0x0001, 2, (b"N" if lat >= 0 else b"S") + b"\x00"), (0x0002, 5, dms(lat)),
               (0x0003, 2, (b"E" if lon >= 0 else b"W") + b"\x00"), (0x0004, 5, dms(lon))]
        if alt is not None:
            gps += [(0x0005, 1, bytes([0 if alt >= 0 else 1, 0, 0, 0])), (0x0006, 5, [_rational(abs(alt), 100)])]
    ifd0.sort()
    # layout: header(8) | IFD0 | Exif IFD | GPS IFD | data
    sizes = [2 + 12 * len(x) + 4 for x in (ifd0, exif, gps) if x]
    p_ifd0 = 8
    p_exif = p_ifd0 + sizes[0]
    p_gps = p_exif + sizes[1]
    data_at = 8 + sum(sizes)
    blob = bytearray()

    def pack_ifd(entries, ptrs):
        nonlocal blob
        out = bytearray(struct.pack("<H", len(entries)))
        for tag, typ, val in entries:
            if val is None:
                out += struct.pack("<HHII", tag, 4, 1, ptrs[tag])
                continue
            if typ == 5:
                raw = b"".join(struct.pack("<II", a, b) for a, b in val)
                cnt = len(val)
            else:
                raw, cnt = bytes(val), len(val)
            if typ == 1 and tag in (0x0000, 0x0005):
                cnt = 4 if tag == 0 else 1
            if len(raw) <= 4:
                out += struct.pack("<HHI", tag, typ, cnt) + raw.ljust(4, b"\x00")
            else:
                out += struct.pack("<HHII", tag, typ, cnt, data_at + len(blob))
                blob += raw + (b"\x00" if len(raw) % 2 else b"")
        return out + struct.pack("<I", 0)
    ptrs = {0x8769: p_exif, 0x8825: p_gps}
    body = pack_ifd(ifd0, ptrs) + pack_ifd(exif, ptrs) + (pack_ifd(gps, ptrs) if gps else b"")
    tiff = b"II*\x00" + struct.pack("<I", 8) + body + blob
    seg = b"Exif\x00\x00" + tiff
    return b"\xff\xe1" + struct.pack(">H", len(seg) + 2) + seg


def tiff_add_date(t, local_dt, offset_minutes=None):
    """Copy of the TIFF block `t` (from jpeg_exif) with DateTime, DateTimeOriginal, DateTimeDigitized and OffsetTime*
    set. Nothing already there moves: new copies of IFD0 and the Exif IFD go at the end and the header points at
    them, so maker notes and other offsets stay valid. None if the structure can't be read."""
    try:
        end = {b"II": "<", b"MM": ">"}.get(bytes(t[:2]))
        if not end:
            return None

        def read(off):
            n = struct.unpack(end + "H", t[off:off + 2])[0]
            ents = {}
            for k in range(n):
                e = t[off + 2 + 12 * k:off + 14 + 12 * k]
                if len(e) != 12:
                    raise ValueError("short IFD")
                ents[struct.unpack(end + "H", e[:2])[0]] = bytes(e)
            nxt = bytes(t[off + 2 + 12 * n:off + 6 + 12 * n])
            if len(nxt) != 4:
                raise ValueError("short IFD")
            return ents, nxt
        e0, next0 = read(struct.unpack(end + "I", t[4:8])[0])
        exif_at = struct.unpack(end + "I", e0[0x8769][8:12])[0] if 0x8769 in e0 else None
        ee, nexte = read(exif_at) if exif_at else ({}, b"\x00" * 4)
    except (struct.error, ValueError, IndexError):
        return None
    blob = bytearray(t) + (b"\x00" if len(t) % 2 else b"")
    stamp = local_dt.strftime("%Y:%m:%d %H:%M:%S").encode() + b"\x00"
    p_stamp = len(blob)
    blob += stamp
    off = None
    if offset_minutes is not None:
        sign = "+" if offset_minutes >= 0 else "-"
        off = f"{sign}{abs(offset_minutes) // 60:02d}:{abs(offset_minutes) % 60:02d}".encode() + b"\x00"
        p_off = len(blob)
        blob += off + b"\x00"

    def ent(tag, typ, cnt, val):
        return struct.pack(end + "HHII", tag, typ, cnt, val)
    for tag in (0x9003, 0x9004, 0x9010, 0x9011, 0x9012):
        ee.pop(tag, None)
    ee[0x9003] = ent(0x9003, 2, len(stamp), p_stamp)
    ee[0x9004] = ent(0x9004, 2, len(stamp), p_stamp)
    if off:
        ee[0x9010] = ent(0x9010, 2, len(off), p_off)
        ee[0x9011] = ent(0x9011, 2, len(off), p_off)
    if 0x9000 not in ee:
        ee[0x9000] = struct.pack(end + "HHI", 0x9000, 7, 4) + b"0232"
    p_ifd0 = len(blob)
    p_exif = p_ifd0 + 2 + 12 * (len(e0) + (0x8769 not in e0) + (0x0132 not in e0)) + 4
    e0[0x0132] = ent(0x0132, 2, len(stamp), p_stamp)
    e0[0x8769] = ent(0x8769, 4, 1, p_exif)
    for ents, nxt in ((e0, next0), (ee, nexte)):
        blob += struct.pack(end + "H", len(ents)) + b"".join(ents[k] for k in sorted(ents)) + nxt
    blob[4:8] = struct.pack(end + "I", p_ifd0)
    return bytes(blob)


def jpeg_set_exif(data, tiff):
    """Replace the TIFF block of the JPEG's Exif APP1 segment; None if it no longer fits in one segment."""
    seg = b"Exif\x00\x00" + tiff
    if len(seg) + 2 > 0xFFFF:
        return None
    for mk, st, ln in jpeg_segments(data):
        if mk == 0xE1 and data[st + 4:st + 10] == b"Exif\x00\x00":
            return data[:st] + b"\xff\xe1" + struct.pack(">H", len(seg) + 2) + seg + data[st + ln:]
    return None


def jpeg_add_exif(data, segment):
    """Insert an Exif APP1 after SOI and any JFIF APP0. Caller checks the JPEG has no Exif yet."""
    at = 2
    for mk, st, ln in jpeg_segments(data):
        if mk == 0xE0:
            at = st + ln
        break
    return data[:at] + segment + data[at:]


# ---------------------------------------------------------------- MP4 / MOV
def _boxes(f, start, end):
    pos = start
    while pos + 8 <= end:
        f.seek(pos)
        hdr = f.read(16)
        size, kind = struct.unpack(">I4s", hdr[:8])
        hl = 8
        if size == 1:
            size, hl = struct.unpack(">Q", hdr[8:16])[0], 16
        elif size == 0:
            size = end - pos
        if size < hl:
            return
        yield kind, pos, size, hl
        pos += size


def mvhd_location(path):
    """(offset_of_creation_time, version) of the movie header, or None."""
    end = os.path.getsize(path)
    with open(path, "rb") as f:
        for kind, pos, size, hl in _boxes(f, 0, end):
            if kind == b"moov":
                for k2, p2, s2, h2 in _boxes(f, pos + hl, pos + size):
                    if k2 == b"mvhd":
                        f.seek(p2 + h2)
                        version = f.read(1)[0]
                        return p2 + h2 + 4, version
    return None


def mp4_created(path):
    loc = mvhd_location(path)
    if not loc:
        return None
    with open(path, "rb") as f:
        f.seek(loc[0])
        v = struct.unpack(">Q" if loc[1] == 1 else ">I", f.read(8 if loc[1] == 1 else 4))[0]
    return None if v == 0 else MP4_EPOCH + timedelta(seconds=v)


def mp4_set_created(path, when_utc):
    """Overwrite creation and modification time in place (same size, nothing moves)."""
    loc = mvhd_location(path)
    if not loc:
        return False
    secs = int((when_utc - MP4_EPOCH).total_seconds())
    with open(path, "r+b") as f:
        f.seek(loc[0])
        if loc[1] == 1:
            f.write(struct.pack(">QQ", secs, secs))
        else:
            f.write(struct.pack(">II", secs, secs))
    return True
