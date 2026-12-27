"""Read and write the few bits of photo and video metadata the Takeout fixer needs (standard library only).

JPEG: does it have EXIF, what is DateTimeOriginal, and add a new EXIF block (date, time zone offset, GPS) to a JPEG
that has none. Existing EXIF is never rewritten: maker notes inside it break if moved.
MP4/MOV: read the movie header's creation time and set it when it is zero (WhatsApp and some editors leave it 0).
"""
import os
import struct
from datetime import datetime, timedelta, timezone

MP4_EPOCH = datetime(1904, 1, 1, tzinfo=timezone.utc)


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
