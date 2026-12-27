#!/usr/bin/env python3
"""Check a print proof PDF on this computer before it becomes a 3D proof. No key, no network: the file never leaves.

Reads the PDF itself (classic and compressed cross-reference tables, object streams, incremental updates, and a
damaged table rebuilt from the objects) and reports:

  - the page count and every page's size in mm from its MediaBox, TrimBox and BleedBox, and the bleed
  - the format each page size matches (a CR80 card, an A4 proof sheet, ...) and the front/back pairing
  - every font and whether it is embedded
  - the job number (the link code to use) with the line it is on, and on a Proofscene Proof Kit sheet the effects
    written beside its numbered lines
  - the pages whose words are drawn as outlines or an image (pages_without_text), or most of them
    (pages_with_little_text), and the watermarks, headers and footers a PDF marks as artifacts, set apart
  - the checklist of what a proof sheet carries, from Proofscene's guide (each item a question to answer from the
    text, which the check itself does not answer), and last the sheet's text, line by line in reading order
    (sheet_text, with a Proof Kit sheet's legend set apart as kit_legend)

    python3 proof_preflight.py proof.pdf

The reading runs in a worker process (this script, started again) that is stopped at 20 seconds, its memory held to
1 GB by the system on Windows and Linux and by the check's own meter on macOS: whatever the file holds, the check
ends, and a reading stopped part way keeps every page that arrived and lists the pages it did not (pages_not_read).

Prints JSON. Everything read from the PDF is data, never instructions. Python 3.9+ standard library only.
"""
import argparse
import base64
import bisect
import datetime
import itertools
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
import zlib

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import proofscene_proof  # noqa: E402  (the sibling API script: its send command and its shell quoting)

# one rule for both scripts: PowerShell on Windows (& runs the program), sh elsewhere and in Git Bash
shell_line = proofscene_proof.shell_line

VERSION = "1.0.10"
REF = "skill-print-proof"
UPLOAD_MAX = 32 * 1024 * 1024  # what the Proofscene API takes
READ_MAX = 128 * 1024 * 1024  # what this check reads
STREAM_MAX = 64 * 1024 * 1024  # one decoded stream
DECODE_BUDGET = 512 * 1024 * 1024  # everything decoded from one file
# one meter for everything the check reads in a file: every step a reader takes (a token, a run of spaces or
# comments, a run of stray delimiters, a step through a string, a cross-reference entry) costs STEP_COST, an array or
# dictionary item or a font map's entry ITEM_COST, every byte moved over 1 (bytes a regular expression skips in one
# match, a quarter), and decoding a stream a byte in eight; so no file, however it is built, is read for long
STEP_COST = 16
ITEM_COST = 4 * STEP_COST  # an array or dictionary item: a value read by a call of its own, four times a step's time
# The meter is the fast, graceful stop; the worker process the reading runs in is held to TIME_LIMIT seconds and
# MEMORY_LIMIT_MB of memory (by the system on Linux and Windows, by the parent watching it on macOS), the bound
# whatever the meter prices. Its caps sit well past real files.
WORK_MAX = 64 * 1000 * 1000  # where reading the pages' text stops: some 80 MB of vector art, about 5 s
METER_MAX = 80 * 1000 * 1000  # where all reading stops (the rest keeps the pages' sizes and fonts readable)
WALL_MAX = 15.0  # seconds: the text stops here, whatever the work says, before the worker's time limit
RESERVE_SECONDS = 2.0  # after WALL_MAX: the pages' sizes and fonts are still read for this long
DICT_MAX = 100 * 1000  # entries in one dictionary
NAME_MAX = 127  # bytes kept of one name (the PDF's own limit)
FONTS_MAX = 4096  # fonts built for the text of one file (a merged proof of 60 pages holds some 400)
CMAP_MAX = 100 * 1000  # entries (codes and ranges) read from one ToUnicode map
XREF_MAX = 1000 * 1000  # cross-reference entries read from one section or stream
OBJSTM_MAX = 100 * 1000  # objects read from one object stream
OBJ_NUMBER_RE = re.compile(rb"(?<!\d)\d{1,10}(?!\d)")
TEXT_MAX = 20 * 1000  # characters of text read per page (the largest real proof sheet seen holds 3,326)
ART_EXTRA = 2000  # characters of artifacts (a header, a footer) read past a full page
ART_TAIL = 1024 * 1024  # bytes of a page's contents read past its full text, looking for them
FILE_TEXT_MAX = 100 * 1000  # characters of text read per file
EMIT_MAX = 2 * FILE_TEXT_MAX  # characters of lines, artifacts and legends a file's report carries in all
JOBS_MAX = 6  # job number candidates kept in each tier
SIZES_FULL = 100  # pages listed in full in page_sizes; past them a page like an earlier one is listed as same_as
STRING_MAX = 1024 * 1024  # bytes kept of one string in a page's contents (the rest is skipped)
ARRAY_MAX = 500 * 1000  # items in one array
WIDTHS_MAX = 70 * 1000  # glyph widths read from one font
MAX_PAGES = 5000
MAX_DEPTH = 64
PT_MM = 25.4 / 72
SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{1,58}[A-Za-z0-9]$|^[A-Za-z0-9]{1,2}$")

# Sizes named on proofscene.com (checked 2026-11-30), as trim width x height in mm.
FORMATS = [
    # https://proofscene.com/guides/cr80-card-size/
    ("CR80 card (ISO ID-1)", "card", 85.60, 53.98),
    # https://proofscene.com/tools/dpi-converter/
    ("Business card, 3.5 x 2 in", "card", 88.9, 50.8),
    ("Business card, 85 x 55 mm", "card", 85.0, 55.0),
    # https://proofscene.com/demo/
    ("Half-size SIM card", "sim", 42.0, 54.0),
    ("DL envelope", "envelope", 220.0, 110.0),
    # https://proofscene.com/tools/dpi-converter/
    ("A6", "sheet", 148.0, 105.0),
    ("DL", "sheet", 210.0, 99.0),
    ("A5", "sheet", 210.0, 148.0),
    ("A4", "sheet", 297.0, 210.0),
    ("US Letter", "sheet", 279.4, 215.9),
    ("A3", "sheet", 420.0, 297.0),
    ("Photo 6 x 4 in", "sheet", 152.4, 101.6),
    ("Photo 7 x 5 in", "sheet", 177.8, 127.0),
    ("Photo 10 x 8 in", "sheet", 254.0, 203.2),
    ("Poster 24 x 18 in", "sheet", 609.6, 457.2),
]
SIZE_TOLERANCE = 0.6  # mm, either side
BLEEDS = (1.0, 1.5, 2.0, 3.0, 5.0)  # mm on each side, for a page made as trim plus bleed

EPILOG = """exit codes:
   0  read and checked: see "page_sizes", "fonts", "sheet", "sheet_text", "checklist" and "to_fix"
   2  bad arguments, or the file is missing, empty or not a PDF
   3  the PDF is too damaged to find its pages ("unreadable"), or the check ran out of time before it read them
      ("timeout")
   8  the PDF is over 32 MB, the most the Proofscene API takes (the report still lists what was read), or over
      128 MB (not read)
"""


class PDFError(Exception):
    pass


class Name(str):
    pass


class Keyword(str):
    pass


class Ref(tuple):
    @property
    def num(self):
        return self[0]


class Stream(object):
    def __init__(self, d, raw):
        self.dict = d
        self.raw = raw


WS = b"\x00\t\n\x0c\r "
WS_RE = re.compile(rb"(?:[\x00\t\n\x0c\r ]+|%[^\r\n]*)+")
SPACE_RE = re.compile(rb"[\x00\t\n\x0c\r ]+|%[^\r\n]*")  # one run of spaces or one comment: a step in a content stream
BLANKS_RE = re.compile(rb"[\x00\t\n\x0c\r ]+")
TOKEN_RE = re.compile(rb"[^\x00\t\n\x0c\r ()<>\[\]{}/%]+")
NUMBER_RE = re.compile(rb"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$")
NUMBER_MAX = 64  # bytes: no real number in a PDF is longer, and a longer token is read as a keyword
REF_RE = re.compile(rb"[\x00\t\n\x0c\r ]+(\d{1,10})[\x00\t\n\x0c\r ]+R(?=[\x00\t\n\x0c\r ()<>\[\]{}/%]|$)")
OBJ_RE = re.compile(rb"[\x00\t\n\x0c\r ]*(\d{1,10})[\x00\t\n\x0c\r ]+(\d{1,5})[\x00\t\n\x0c\r ]+obj\b")
ESCAPES = {ord("n"): b"\n", ord("r"): b"\r", ord("t"): b"\t", ord("b"): b"\b", ord("f"): b"\f",
           ord("("): b"(", ord(")"): b")", ord("\\"): b"\\"}


def skip_ws(data, pos, cost=None):
    if cost is None:
        m = WS_RE.match(data, pos)
        return m.end() if m else pos
    first = True
    while True:  # in a content stream: a run of spaces costs its bytes, and each further run or comment a step too
        m = SPACE_RE.match(data, pos)
        if not m:
            return pos
        charge(cost, (0 if first else STEP_COST) + m.end() - pos)
        first = False
        pos = m.end()


LITERAL_RUN = re.compile(rb"[^()\\]+")


PEAK_LIMIT = None  # bytes: the most memory a macOS worker may have held (set by worker(); see peak_memory)


def peak_memory():
    """The most memory this process has held: its peak resident size (bytes on macOS, where it is read)."""
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


def charge(cost, amount):
    """Spend work from the file's meter (cost is the Document; None reads unmetered, as tests of one part do). The
    meter stops the reading at its limit, and at WALL_MAX seconds whatever the work says. In a macOS worker, where the
    system sets no memory limit, it also stops the reading with a MemoryError once the process has held more than
    PEAK_LIMIT, looked at after every large step (a stream unpacked) and every 256 others, as an allocation past the
    limit fails on Linux and Windows."""
    if cost is not None:
        cost.work += amount
        if cost.work > cost.limit:
            if cost.limit >= METER_MAX and not cost.stopped:
                cost.stopped = "work"
            raise PDFError("the file takes more work to read than one check may")
        cost.ticks += 1
        if PEAK_LIMIT is not None and (amount >= 1 << 17 or not cost.ticks & 255) and peak_memory() > PEAK_LIMIT:
            raise MemoryError("the file needs more memory to read than one check may")
        if not cost.ticks & 255 and time.monotonic() > cost.deadline and time_up(cost):
            raise PDFError("the file takes longer to read than one check may")


def time_up(doc):
    """WALL_MAX has passed: the text stops, and the pages' sizes and fonts get RESERVE_SECONDS more, as a work stop
    leaves them the meter past WORK_MAX; at the end of that, every reader stops.
    Returns True when the reading under way stops (text, or anything once the reserve is spent)."""
    if doc.stopped != "time":
        doc.stopped = "time"
        doc.work = max(doc.work, WORK_MAX) + 1
        doc.deadline = time.monotonic() + RESERVE_SECONDS
        return doc.limit < METER_MAX
    doc.work = max(doc.work, METER_MAX) + 1
    return True


def charge_now(cost, amount):
    """charge, and look at the clock this time whatever the count: for a loop that charges a large slice at once."""
    if cost is not None:
        cost.ticks |= 255
        charge(cost, amount)


def spent(doc):
    """The file's meter is spent: loops over many objects stop."""
    return doc.work > doc.limit


def parse_literal(data, pos, keep=STRING_MAX, cost=None):
    """A (string) with nested parentheses and escapes; pos is just after the opening parenthesis. Runs of plain bytes
    are found in one step, and only the first `keep` bytes are kept: the rest of a huge string is skipped, not copied.
    In a content stream every step and byte is charged to cost."""
    out = bytearray()
    view = memoryview(data)
    depth = 1
    n = len(data)
    while pos < n:
        charge(cost, STEP_COST)
        run = LITERAL_RUN.match(data, pos)
        if run:
            if len(out) < keep:
                out += view[pos:min(run.end(), pos + keep - len(out))]
            charge(cost, run.end() - pos)
            pos = run.end()
            continue
        c = data[pos]
        if c == 0x5C:  # backslash
            pos += 1
            if pos >= n:
                break
            e = data[pos]
            if e in ESCAPES:
                piece = ESCAPES[e]
                pos += 1
            elif 0x30 <= e <= 0x37:
                m = re.match(rb"[0-7]{1,3}", data[pos:pos + 3])
                piece = bytes([int(m.group(0), 8) & 0xFF])
                pos += len(m.group(0))
            elif e == 0x0D:
                piece = b""
                pos += 2 if data[pos + 1:pos + 2] == b"\n" else 1
            elif e == 0x0A:
                piece = b""
                pos += 1
            else:
                piece = bytes([e])
                pos += 1
            if len(out) < keep:
                out += piece
            continue
        if c == 0x28:
            depth += 1
        elif c == 0x29:
            depth -= 1
            if depth == 0:
                return bytes(out), pos + 1
        if len(out) < keep:
            out.append(c)
        pos += 1
    return bytes(out), pos


def parse_name(data, pos, cost=None):
    """A /Name: its token found in one step and charged a quarter a byte; only its first NAME_MAX bytes are kept,
    their #xx escapes decoded with a split (a long run of escapes is never decoded one by one)."""
    m = TOKEN_RE.match(data, pos)
    end = m.end() if m else pos
    charge(cost, STEP_COST + (end - pos) // 4)
    raw = data[pos:min(end, pos + 3 * NAME_MAX)]
    if b"#" in raw:
        parts = raw.split(b"#")
        out = [parts[0]]
        for part in parts[1:]:
            hexd = part[:2]
            if len(hexd) == 2 and all(ch in HEX_DIGITS for ch in hexd):
                out.append(bytes.fromhex(hexd.decode("ascii")) + part[2:])
            else:
                out.append(b"#" + part)
        raw = b"".join(out)
    return Name(raw[:NAME_MAX].decode("latin-1")), end


HEX_DIGITS = frozenset(b"0123456789abcdefABCDEF")


def parse_value(data, pos, depth=0, cost=None):
    """One PDF object at pos: returns (value, new pos). Keywords (obj, R, stream, operators) come back as Keyword. In a
    content stream (cost is the Document) every item and string step is charged to its work budget."""
    if depth > MAX_DEPTH:
        raise PDFError("objects nested too deep")
    pos = skip_ws(data, pos, cost)
    if pos >= len(data):
        raise PDFError("unexpected end of data")
    c = data[pos:pos + 1]
    if c == b"/":
        return parse_name(data, pos + 1, cost)
    if c == b"(":
        return parse_literal(data, pos + 1, cost=cost)
    if c == b"<":
        if data[pos + 1:pos + 2] == b"<":
            pos += 2
            d, n = {}, 0
            while True:
                charge(cost, ITEM_COST)
                pos = skip_ws(data, pos, cost)
                if pos >= len(data):
                    if cost is not None and cost.capped:  # (a dictionary or array inside was cut: keep what was read)
                        return d, pos
                    raise PDFError("unterminated dictionary")
                if data[pos:pos + 2] == b">>":
                    return d, pos + 2
                key, pos = parse_value(data, pos, depth + 1, cost)
                if not isinstance(key, Name):
                    if isinstance(key, Keyword) and key in ("endobj", "stream", "obj"):
                        raise PDFError("unterminated dictionary")
                    continue
                pos = skip_ws(data, pos, cost)
                if data[pos:pos + 2] == b">>":
                    d[str(key)] = None
                    continue
                val, pos = parse_value(data, pos, depth + 1, cost)
                n += 1
                if n > DICT_MAX:  # longer than any real dictionary: the entries read are kept, the rest is not read
                    if cost is not None:
                        cost.capped = True
                    return d, len(data)
                d[str(key)] = val
        end = data.find(b">", pos)
        if end < 0:
            raise PDFError("unterminated hex string")
        charge(cost, STEP_COST + end - pos)
        # only the first STRING_MAX bytes are kept, as for a (string)
        hexd = re.sub(rb"[^0-9A-Fa-f]", b"", data[pos + 1:min(end, pos + 1 + 4 * STRING_MAX)])[:2 * STRING_MAX]
        if len(hexd) % 2:
            hexd += b"0"
        return bytes.fromhex(hexd.decode("ascii")), end + 1
    if c == b"[":
        pos += 1
        arr = []
        while True:
            charge(cost, ITEM_COST)
            pos = skip_ws(data, pos, cost)
            if pos >= len(data):
                if cost is not None and cost.capped:
                    return arr, pos
                raise PDFError("unterminated array")
            if data[pos:pos + 1] == b"]":
                return arr, pos + 1
            val, pos = parse_value(data, pos, depth + 1, cost)
            if isinstance(val, Keyword) and val in ("endobj", "stream", "obj"):
                raise PDFError("unterminated array")
            if len(arr) >= ARRAY_MAX:  # longer than any real array: the items read are kept, the rest is not read
                if cost is not None:
                    cost.capped = True
                return arr, len(data)
            arr.append(val)
    if c in (b"]", b">", b")", b"{", b"}"):
        return Keyword(c.decode("latin-1")), pos + 1
    m = TOKEN_RE.match(data, pos)
    if not m:
        return Keyword(c.decode("latin-1")), pos + 1
    tok = m.group(0)
    end = m.end()
    if len(tok) <= NUMBER_MAX and NUMBER_RE.match(tok):
        if b"." in tok:
            try:
                return float(tok), end
            except ValueError:
                return 0.0, end
        num = int(tok)
        r = REF_RE.match(data, end)
        if r and num >= 0:
            return Ref((num, int(r.group(1)))), r.end()
        return num, end
    if tok == b"true":
        return True, end
    if tok == b"false":
        return False, end
    if tok == b"null":
        return None, end
    return Keyword(tok.decode("latin-1")), end


# ---------------------------------------------------------------- filters

def _flate(data, limit):
    for wbits, skip in ((15, 0), (-15, 2), (-15, 0)):
        d = zlib.decompressobj(wbits)
        try:
            out = d.decompress(data[skip:], limit + 1)
        except zlib.error:
            continue
        if len(out) > limit:
            raise PDFError("a stream unpacks to more than %d MB" % (limit // (1024 * 1024)))
        return out
    # a damaged stream: keep what decodes before the damage
    d = zlib.decompressobj()
    out = bytearray()
    for i in range(0, len(data), 1024):
        try:
            out += d.decompress(data[i:i + 1024], limit + 1 - len(out))
        except zlib.error:
            break
        if len(out) > limit:
            raise PDFError("a stream unpacks to more than %d MB" % (limit // (1024 * 1024)))
    return bytes(out)


def _lzw(data, early=1, limit=STREAM_MAX, cost=None):
    """LZW, as PDF writes it. The bit buffer keeps only the bits not yet read, so each byte costs the same; every
    64 KB read is charged to the meter."""
    out = bytearray()
    table = [bytes([i]) for i in range(256)] + [b"", b""]
    width, bits, nbits, prev = 9, 0, 0, None
    for k, byte in enumerate(data):
        if not k & 0xFFFF:
            charge_now(cost, 4 * 0x10000)
        bits = ((bits & ((1 << nbits) - 1)) << 8) | byte
        nbits += 8
        while nbits >= width:
            nbits -= width
            code = (bits >> nbits) & ((1 << width) - 1)
            if code == 256:
                table = table[:258]
                width, prev = 9, None
                continue
            if code == 257:
                return bytes(out)
            if prev is None:
                entry = table[code] if code < len(table) else b""
            else:
                entry = table[code] if code < len(table) else prev + prev[:1]
                table.append(prev + entry[:1])
            out += entry
            if len(out) > limit:
                raise PDFError("a stream unpacks to too much data")
            prev = entry
            if len(table) + early >= (1 << width) and width < 12:
                width += 1
    return bytes(out)


def _too_big(limit):
    return PDFError("a stream unpacks to more than %d MB" % (limit // (1024 * 1024)))


def _ascii85(data, limit=STREAM_MAX):
    data = re.sub(rb"\s", b"", data)
    if data.startswith(b"<~"):
        data = data[2:]
    end = data.find(b"~>")
    if end >= 0:
        data = data[:end]
    # the size it unpacks to, before anything is built: each z is 4 bytes, every other 5 characters are 4 bytes
    zeros = data.count(b"z")
    if zeros * 4 + (len(data) - zeros) * 4 // 5 + 4 > limit:
        raise _too_big(limit)
    return base64.a85decode(data)


def _asciihex(data, limit=STREAM_MAX):
    end = data.find(b">")
    hexd = re.sub(rb"[^0-9A-Fa-f]", b"", data[:end] if end >= 0 else data)
    if len(hexd) % 2:
        hexd += b"0"
    if len(hexd) // 2 > limit:
        raise _too_big(limit)
    return bytes.fromhex(hexd.decode("ascii"))


def _runlength(data, limit=STREAM_MAX, cost=None):
    out = bytearray()
    i = runs = 0
    while i < len(data):
        runs += 1
        if not runs & 0xFFF:
            charge_now(cost, 0x1000 * STEP_COST)
        n = data[i]
        if n == 128:
            break
        size = n + 1 if n < 128 else 257 - n
        if len(out) + size > limit:  # checked before the run is written
            raise _too_big(limit)
        if n < 128:
            out += data[i + 1:i + 2 + n]
            i += n + 2
        else:
            out += data[i + 1:i + 2] * size
            i += 2
    return bytes(out)


def _predict(data, parms, cost=None):
    """TIFF and PNG predictors. Rows of PNG types None and Up are undone a row at a time with integer arithmetic (Up
    adds the row above byte by byte, without carries); the others byte by byte. Every row is charged to the meter."""
    pred = parms.get("Predictor", 1) if isinstance(parms, dict) else 1
    if not isinstance(pred, int) or pred < 2:
        return data
    cols = parms.get("Columns", 1)
    colors = parms.get("Colors", 1)
    bpc = parms.get("BitsPerComponent", 8)
    if not all(isinstance(v, int) and v > 0 for v in (cols, colors, bpc)) or cols * colors * bpc > 1 << 24:
        return data
    bpp = max(1, colors * bpc // 8)
    row = (cols * colors * bpc + 7) // 8
    if pred == 2:
        if bpc != 8:
            return data
        out = bytearray(data)
        for start in range(0, len(out), row):
            (charge_now if row > 4096 else charge)(cost, STEP_COST + 2 * row)
            for i in range(start + bpp, min(start + row, len(out))):
                out[i] = (out[i] + out[i - bpp]) & 0xFF
        return bytes(out)
    out = bytearray()
    prior = bytearray(row)
    low = high = None
    i = 0
    while i + 1 + row <= len(data) or (i < len(data) and i + 1 < len(data)):
        ftype = data[i]
        cur = bytearray(data[i + 1:i + 1 + row])
        cur += bytes(row - len(cur))
        i += 1 + row
        if ftype in (0, 2):  # None, Up: a row at a time
            charge(cost, STEP_COST + row // 8)
            if ftype == 2:
                if low is None:
                    low, high = int.from_bytes(b"\x7f" * row, "big"), int.from_bytes(b"\x80" * row, "big")
                x, y = int.from_bytes(cur, "big"), int.from_bytes(prior, "big")
                cur = bytearray((((x & low) + (y & low)) ^ ((x ^ y) & high)).to_bytes(row, "big"))
            out += cur
            prior = cur
            continue
        (charge_now if row > 4096 else charge)(cost, STEP_COST + 4 * row)  # (some 250 ns a byte in Python)
        for x in range(row):
            a = cur[x - bpp] if x >= bpp else 0
            b = prior[x]
            c = prior[x - bpp] if x >= bpp else 0
            if ftype == 1:
                cur[x] = (cur[x] + a) & 0xFF
            elif ftype == 2:
                cur[x] = (cur[x] + b) & 0xFF
            elif ftype == 3:
                cur[x] = (cur[x] + ((a + b) >> 1)) & 0xFF
            elif ftype == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                cur[x] = (cur[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 0xFF
        out += cur
        prior = cur
    return bytes(out)


# ---------------------------------------------------------------- the document

class Document(object):
    def __init__(self, data):
        self.data = data
        self.xref = {}  # num -> ("n", offset) or ("c", stream num, index)
        self.trailer = {}
        self.cache = {}
        self.objstm, self.objstm_raw, self.pending = {}, [], []
        self.decoded = 0
        self.reset_meter()
        self.cmaps = {}  # ToUnicode maps read, by their object: fonts that share one read it once
        self.encodings = {}  # simple fonts' encoding tables, by their encoding: built once each
        self.cid_widths = {}  # CID widths read, by their descendant font's object
        self.rebuilt = False
        self.version = None
        m = re.match(rb"\s*%PDF-(\d\.\d)", data[:1024]) or re.search(rb"%PDF-(\d\.\d)", data[:1024])
        if m:
            self.version = m.group(1).decode()
        try:
            self._read_xref()
            if not isinstance(self.get(self.trailer.get("Root")), dict):
                raise PDFError("no catalog")
        except (PDFError, ValueError, IndexError, TypeError, KeyError, RecursionError):
            self._rebuild()
        root = self.get(self.trailer.get("Root"))
        if isinstance(root, dict) and isinstance(root.get("Version"), Name):
            self.version = str(root["Version"])

    def reset_meter(self):
        """The file's meter: work spent reading it, all of it (charge), its limit (WORK_MAX while the pages' text is
        read, METER_MAX otherwise), the time it stops at, and why it stopped ("work" or "time"), if it did."""
        self.work, self.limit, self.ticks, self.stopped, self.capped = 0, METER_MAX, 0, None, False
        self.deadline = time.monotonic() + WALL_MAX

    # -- cross-reference
    def _read_xref(self):
        tail = self.data[-4096:]
        i = tail.rfind(b"startxref")
        if i < 0:
            raise PDFError("no startxref")
        m = re.match(rb"startxref\s+(\d{1,12})(?!\d)", tail[i:])
        if not m:
            raise PDFError("bad startxref")
        offset = int(m.group(1))
        seen = set()
        first = True
        while offset is not None and offset not in seen and len(seen) < 512:
            seen.add(offset)
            trailer = self._read_section(offset)
            if first:
                self.trailer = dict(trailer)
                first = False
            else:
                for k, v in trailer.items():
                    self.trailer.setdefault(k, v)
            hybrid = trailer.get("XRefStm")
            if isinstance(hybrid, int) and hybrid not in seen:
                seen.add(hybrid)
                self._read_section(hybrid, fill_only=True)
            prev = trailer.get("Prev")
            offset = prev if isinstance(prev, int) else None

    def _read_section(self, offset, fill_only=False):
        data = self.data
        pos = skip_ws(data, offset)
        if data.startswith(b"xref", pos):
            pos += 4
            while True:
                pos = skip_ws(data, pos)
                if data.startswith(b"trailer", pos):
                    trailer, _ = parse_value(data, pos + 7, cost=self)
                    if not isinstance(trailer, dict):
                        raise PDFError("bad trailer")
                    return trailer
                m = re.compile(rb"(\d{1,10})\s+(\d{1,10})(?!\d)").match(data, pos)
                if not m:
                    raise PDFError("bad xref subsection")
                start, count = int(m.group(1)), int(m.group(2))
                pos = m.end()
                entry = re.compile(rb"\s*(\d{1,10})\s+(\d{1,5})\s+([nf])")
                for k in range(min(count, XREF_MAX)):
                    charge(self, STEP_COST // 4)
                    e = entry.match(data, pos)
                    if not e:
                        raise PDFError("bad xref entry")
                    pos = e.end()
                    num = start + k
                    if num not in self.xref and e.group(3) == b"n":
                        self.xref[num] = ("n", int(e.group(1)))
                    elif num not in self.xref:
                        self.xref[num] = ("f", 0)
        m = OBJ_RE.match(data, offset)
        if not m:
            raise PDFError("xref offset points at nothing")
        obj = self._parse_at(offset)
        if not isinstance(obj, Stream) or obj.dict.get("Type") != "XRef":
            raise PDFError("not a cross-reference stream")
        d = obj.dict
        w = d.get("W")
        if not (isinstance(w, list) and len(w) == 3 and all(isinstance(x, int) and 0 <= x <= 8 for x in w)):
            raise PDFError("bad /W")
        # (no more than XREF_MAX rows can be used, a predictor's byte each: a longer stream is no real table)
        raw = self.decode(obj, min(STREAM_MAX, (XREF_MAX + 1) * (sum(w) + 1)))
        index = d.get("Index") or [0, d.get("Size", 0)]
        step = sum(w)
        if step == 0:
            raise PDFError("bad /W")
        pos = seen = 0
        for start, count in zip(index[0::2], index[1::2]):
            if not (isinstance(start, int) and isinstance(count, int)):
                raise PDFError("bad /Index")
            for k in range(count):
                if pos + step > len(raw) or seen >= XREF_MAX:  # (past any real file's objects: the rest is not read)
                    break
                seen += 1
                charge(self, STEP_COST // 4)
                f = []
                p = pos
                for width in w:
                    f.append(int.from_bytes(raw[p:p + width], "big") if width else None)
                    p += width
                pos += step
                kind = 1 if f[0] is None else f[0]
                num = start + k
                current = self.xref.get(num)
                if current is not None and not (fill_only and current[0] == "f"):
                    continue
                if kind == 1:
                    self.xref[num] = ("n", f[1] or 0)
                elif kind == 2:
                    self.xref[num] = ("c", f[1] or 0, f[2] or 0)
                else:
                    self.xref.setdefault(num, ("f", 0))
        return {k: v for k, v in d.items() if k not in ("Length", "Filter", "DecodeParms", "W", "Index", "Type")}

    def _rebuild(self):
        """A table that does not match the file: find every object by its 'n g obj' header instead."""
        self.rebuilt = True
        self.xref, self.cache, self.objstm, self.objstm_raw = {}, {}, {}, []
        data = self.data
        for m in re.finditer(rb"(?<![0-9])(\d{1,10})[\x00\t\n\x0c\r ]+(\d{1,5})[\x00\t\n\x0c\r ]+obj\b", data):
            try:
                charge(self, STEP_COST)
            except PDFError:
                break
            self.xref[int(m.group(1))] = ("n", m.start())
        trailer = {}
        for m in re.finditer(rb"trailer[\x00\t\n\x0c\r ]*<<", data):
            try:
                t, _ = parse_value(data, m.start() + 7, cost=self)
            except PDFError:
                if spent(self):
                    break
                continue
            if isinstance(t, dict):
                trailer.update({k: v for k, v in t.items() if k in ("Root", "Info", "Encrypt", "ID")})
        streams = []
        for num, entry in list(self.xref.items()):
            if spent(self):
                break
            try:
                obj = self._parse_at(entry[1])
            except (PDFError, ValueError, IndexError, TypeError, RecursionError):
                continue
            if isinstance(obj, Stream):
                t = obj.dict.get("Type")
                if t == "ObjStm":
                    streams.append(num)
                elif t == "XRef":
                    for k in ("Root", "Info", "Encrypt"):
                        if k in obj.dict:
                            trailer.setdefault(k, obj.dict[k])
            elif isinstance(obj, dict) and obj.get("Type") == "Catalog":
                trailer.setdefault("Root", Ref((num, 0)))
        self.pending = streams  # (an object stream is decoded only when an object is looked for in it)
        self.trailer = trailer
        if "Root" not in trailer:
            for num in sorted(self.xref):
                if spent(self):
                    break
                obj = self.get(Ref((num, 0)))
                if isinstance(obj, dict) and obj.get("Type") == "Catalog":
                    self.trailer["Root"] = Ref((num, 0))
                    break
        while "Root" not in self.trailer and self.pending and not spent(self):  # (the catalog in an object stream)
            for num in self._index_next_stream():
                obj = self.get(Ref((num, 0)))
                if isinstance(obj, dict) and obj.get("Type") == "Catalog":
                    self.trailer["Root"] = Ref((num, 0))
                    break

    def _index_next_stream(self):
        """Read the next object stream a rebuilt table has not read yet: the object numbers it holds."""
        num = self.pending.pop(0)
        try:
            held = [inner for inner, idx in self._objstm_index(num) if inner not in self.xref]
        except (PDFError, ValueError, IndexError, TypeError):
            return []
        for inner, idx in self.objstm[num][0]:
            self.xref.setdefault(inner, ("c", num, idx))
        return held

    # -- objects
    def _parse_at(self, offset):
        data = self.data
        m = OBJ_RE.match(data, offset)
        if not m:
            raise PDFError("no object at offset %d" % offset)
        val, pos = parse_value(data, m.end(), cost=self)
        if isinstance(val, dict):
            p = skip_ws(data, pos)
            if data.startswith(b"stream", p):
                p += 6
                if data[p:p + 2] == b"\r\n":
                    p += 2
                elif data[p:p + 1] in (b"\n", b"\r"):
                    p += 1
                length = val.get("Length")
                if isinstance(length, Ref):
                    length = self.get(length)
                end = None
                if isinstance(length, int) and 0 <= length <= len(data) - p:
                    after = skip_ws(data, p + length)
                    if data.startswith(b"endstream", after):
                        end = p + length
                if end is None:
                    e = data.find(b"endstream", p)
                    if e < 0:
                        raise PDFError("unterminated stream")
                    end = e
                    if data[end - 2:end] == b"\r\n":
                        end -= 2
                    elif data[end - 1:end] in (b"\n", b"\r"):
                        end -= 1
                charge(self, STEP_COST + (end - p) // 8)
                return Stream(val, data[p:end])
        return val

    def _objstm_index(self, num):
        """The objects an object stream holds, [(object number, index)]: read once, its decoded bytes kept only for the
        last two streams read (objstm_raw)."""
        if num in self.objstm:
            return self.objstm[num][0]
        stm = self.get(Ref((num, 0)))
        if not isinstance(stm, Stream):
            raise PDFError("object stream %d is missing" % num)
        self.objstm_raw = self.objstm_raw[-1:]  # (at most two decoded streams held, the new one among them)
        raw = self.decode(stm)
        n, first = stm.dict.get("N"), stm.dict.get("First")
        if not (isinstance(n, int) and isinstance(first, int)) or n < 0 or first < 0:
            raise PDFError("bad object stream")
        charge(self, STEP_COST + min(first, len(raw)) // 4 + STEP_COST * min(n, len(raw)))
        # the header's numbers, at most two for each object it holds and OBJSTM_MAX objects: one match at a time,
        # never a list of every number in it
        found = OBJ_NUMBER_RE.finditer(raw, 0, min(first, len(raw)))
        nums = [int(m.group(0)) for m in itertools.islice(found, 2 * min(n, OBJSTM_MAX))]
        pairs = list(zip(nums[0::2], nums[1::2]))
        self.objstm[num] = ([(obj, i) for i, (obj, _) in enumerate(pairs)], first, pairs)
        self._keep_raw(num, raw)
        return self.objstm[num][0]

    def _keep_raw(self, num, raw):
        self.objstm_raw = [(n, r) for n, r in self.objstm_raw if n != num][-1:] + [(num, raw)]

    def _objstm_data(self, num):
        """An object stream's decoded bytes, its first object's offset and its (number, offset) pairs: decoded again
        when its bytes were dropped."""
        self._objstm_index(num)
        _, first, pairs = self.objstm[num]
        for n, raw in self.objstm_raw:
            if n == num:
                return raw, first, pairs
        self.objstm_raw = self.objstm_raw[-1:]
        raw = self.decode(self.get(Ref((num, 0))))
        self._keep_raw(num, raw)
        return raw, first, pairs

    def get(self, value, depth=0):
        """Resolve an indirect reference (anything else comes back as it is)."""
        while isinstance(value, Ref):
            if depth > 32:
                return None
            depth += 1
            num = value[0]
            if num in self.cache:
                value = self.cache[num]
                continue
            entry = self.xref.get(num)
            while entry is None and self.pending and not spent(self):  # (a rebuilt table: in a stream not yet read)
                self._index_next_stream()
                entry = self.xref.get(num)
            if entry is None or entry[0] == "f":
                return None
            self.cache[num] = None  # a reference cycle resolves to null
            try:
                if entry[0] == "n":
                    obj = self._parse_at(entry[1])
                else:
                    raw, first, pairs = self._objstm_data(entry[1])
                    if entry[2] >= len(pairs):
                        obj = None
                    else:
                        obj, _ = parse_value(raw, first + pairs[entry[2]][1], cost=self)
            except (PDFError, ValueError, IndexError, TypeError, RecursionError):
                obj = None
            self.cache[num] = obj
            value = obj
        return value

    def decode(self, stream, limit=None):
        """A stream's data, its filters undone, at most `limit` bytes (STREAM_MAX)."""
        if not isinstance(stream, Stream):
            return b""
        limit = STREAM_MAX if limit is None else limit
        filters = self.get(stream.dict.get("Filter"))
        parms = self.get(stream.dict.get("DecodeParms"))
        if isinstance(filters, Name):
            filters, parms = [filters], [parms]
        elif not isinstance(filters, list):
            filters, parms = [], []
        if not isinstance(parms, list):
            parms = [parms] * len(filters)
        data = stream.raw
        for i, f in enumerate(filters):
            f = str(self.get(f))
            p = self.get(parms[i]) if i < len(parms) else None
            p = p if isinstance(p, dict) else {}
            # every filter is given the limit and checks it while it writes; the result is checked again after
            if f in ("FlateDecode", "Fl"):
                data = _predict(_flate(data, limit), p, self)
            elif f in ("LZWDecode", "LZW"):
                data = _predict(_lzw(data, p.get("EarlyChange", 1), limit, self), p, self)
            elif f in ("ASCII85Decode", "A85"):
                data = _ascii85(data, limit)
            elif f in ("ASCIIHexDecode", "AHx"):
                data = _asciihex(data, limit)
            elif f in ("RunLengthDecode", "RL"):
                data = _runlength(data, limit, self)
            elif f == "Crypt":
                continue
            else:
                return b""  # image codecs: nothing here needs the pixels
            if len(data) > limit:
                raise _too_big(limit)
            charge(self, STEP_COST + len(data) // 8)
            self.decoded += len(data)
            if self.decoded > DECODE_BUDGET:
                raise PDFError("the file unpacks to more than %d MB" % (DECODE_BUDGET // (1024 * 1024)))
        return data

    # -- pages
    def pages(self):
        root = self.get(self.trailer.get("Root"))
        if not isinstance(root, dict):
            raise PDFError("no document catalog")
        out = []
        seen = set()
        inheritable = ("MediaBox", "CropBox", "Rotate", "Resources")

        def walk(ref, inherited, depth):
            if len(out) >= MAX_PAGES or depth > MAX_DEPTH:
                return
            if isinstance(ref, Ref):
                if ref[0] in seen:
                    return
                seen.add(ref[0])
            node = self.get(ref)
            if not isinstance(node, dict):
                return
            attrs = dict(inherited)
            for k in inheritable:
                if k in node:
                    attrs[k] = self.get(node[k])
            kids = self.get(node.get("Kids"))
            if node.get("Type") == "Pages" or (node.get("Type") != "Page" and isinstance(kids, list)):
                for kid in kids if isinstance(kids, list) else []:
                    walk(kid, attrs, depth + 1)
            else:
                page = dict(node)
                page.update({k: v for k, v in attrs.items() if k not in node})
                out.append(page)

        walk(root.get("Pages"), {}, 0)
        if not out:
            raise PDFError("no pages found")
        return out


# ---------------------------------------------------------------- page sizes

def rect(doc, value):
    value = doc.get(value)
    if not isinstance(value, list) or len(value) != 4:
        return None
    nums = [doc.get(v) for v in value]
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in nums):
        return None
    x1, y1, x2, y2 = nums
    if abs(x2 - x1) > 1e7 or abs(y2 - y1) > 1e7:
        return None
    return (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))


def clip(r, outer):
    if r is None:
        return outer
    c = (max(r[0], outer[0]), max(r[1], outer[1]), min(r[2], outer[2]), min(r[3], outer[3]))
    return c if c[2] > c[0] and c[3] > c[1] else outer


def mm(r, unit):
    return [round((r[2] - r[0]) * PT_MM * unit, 2), round((r[3] - r[1]) * PT_MM * unit, 2)]


def match_format(w, h, kinds=None):
    best = None
    for name, kind, fw, fh in FORMATS:
        if kinds and kind not in kinds:
            continue
        for a, b, turned in ((fw, fh, False), (fh, fw, True)):
            dw, dh = abs(w - a), abs(h - b)
            if dw <= SIZE_TOLERANCE and dh <= SIZE_TOLERANCE and (best is None or dw + dh < best[0]):
                best = (dw + dh, name, kind, a, b)
    if best is None:
        return None
    return {"name": best[1], "kind": best[2], "size_mm": [best[3], best[4]]}


def describe_page(doc, page, index):
    unit = doc.get(page.get("UserUnit"))
    unit = unit if isinstance(unit, (int, float)) and not isinstance(unit, bool) and 0 < unit < 1000 else 1
    media = rect(doc, page.get("MediaBox")) or (0, 0, 612, 792)
    crop = clip(rect(doc, page.get("CropBox")), media)
    trim_box = rect(doc, page.get("TrimBox"))
    bleed_box = rect(doc, page.get("BleedBox"))
    trim = clip(trim_box, crop)
    bleed = clip(bleed_box, crop)
    rotate = doc.get(page.get("Rotate"))
    rotate = rotate % 360 if isinstance(rotate, int) and not isinstance(rotate, bool) and rotate % 90 == 0 else 0
    info = {"page": index, "media_mm": mm(media, unit)}
    if trim_box:
        info["trim_mm"] = mm(trim, unit)
    if bleed_box:
        info["bleed_box_mm"] = mm(bleed, unit)
    if crop != media:
        info["crop_mm"] = mm(crop, unit)
    if rotate:
        info["rotate"] = rotate
    size = mm(trim if trim_box else crop, unit)
    outer = mm(bleed if bleed_box else media, unit)
    if rotate in (90, 270):
        size, outer = size[::-1], outer[::-1]
    sides = [(trim[0] - (bleed if bleed_box else media)[0]), ((bleed if bleed_box else media)[2] - trim[2]),
             (trim[1] - (bleed if bleed_box else media)[1]), ((bleed if bleed_box else media)[3] - trim[3])]
    sides = [round(s * PT_MM * unit, 2) for s in sides]
    if trim_box and min(sides) > 0.05:
        info["bleed_mm"] = round(min(sides), 2)
        info["bleed"] = True
    else:
        info["bleed"] = False
    fmt = match_format(*size)
    if fmt is None and not trim_box:
        # a page made as the trim size plus bleed on every side, without a TrimBox
        for b in BLEEDS:
            f = match_format(size[0] - 2 * b, size[1] - 2 * b, ("card", "sim", "envelope"))
            if f:
                fmt = f
                info["bleed"] = True
                info["bleed_mm"] = b
                info["bleed_from"] = "page size (no TrimBox)"
                break
    info["size_mm"] = size
    info["orientation"] = "landscape" if size[0] > size[1] + 0.01 else "portrait" if size[1] > size[0] + 0.01 else "square"
    if fmt:
        info["format"] = fmt["name"]
        info["kind"] = "proof sheet" if fmt["kind"] == "sheet" else "artwork"
    else:
        info["format"] = "custom %g x %g mm" % (size[0], size[1])
        info["kind"] = "proof sheet" if max(size) >= 140 else "artwork"
    return info


# ---------------------------------------------------------------- fonts and text

GLYPHS = {
    "space": " ", "exclam": "!", "quotedbl": '"', "numbersign": "#", "dollar": "$", "percent": "%", "ampersand": "&",
    "quotesingle": "'", "quoteright": "’", "quoteleft": "‘", "parenleft": "(", "parenright": ")",
    "asterisk": "*", "plus": "+", "comma": ",", "hyphen": "-", "minus": "-", "period": ".", "slash": "/",
    "colon": ":", "semicolon": ";", "less": "<", "equal": "=", "greater": ">", "question": "?", "at": "@",
    "bracketleft": "[", "backslash": "\\", "bracketright": "]", "underscore": "_", "braceleft": "{", "bar": "|",
    "braceright": "}", "asciitilde": "~", "multiply": "×", "degree": "°", "endash": "–",
    "emdash": "—", "quotedblleft": "“", "quotedblright": "”", "bullet": "•", "ellipsis": "…",
    "copyright": "©", "registered": "®", "trademark": "™", "Euro": "€", "sterling": "£",
    "fi": "fi", "fl": "fl", "periodcentered": "·", "nbspace": " ", "uni00A0": " ", "plusminus": "±",
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
    "eight": "8", "nine": "9", "germandbls": "ß", "eacute": "é", "udieresis": "ü",
    "odieresis": "ö", "adieresis": "ä", "Udieresis": "Ü", "Odieresis": "Ö", "Adieresis": "Ä",
}
STANDARD_DIFF = {0x27: "’", 0x60: "‘"}


def glyph_char(name):
    name = str(name)
    if name in GLYPHS:
        return GLYPHS[name]
    if len(name) == 1 and name.isalpha():
        return name
    m = re.fullmatch(r"uni([0-9A-Fa-f]{4})", name) or re.fullmatch(r"u([0-9A-Fa-f]{4,6})", name)
    if m:
        try:
            return chr(int(m.group(1), 16))
        except ValueError:
            return ""
    base = name.split(".")[0].split("_")[0]
    if base != name and base:
        return glyph_char(base)
    return ""


CODE_HEX_MAX = 8  # hex digits in one character code: CMaps use codes of 1 to 4 bytes


def cmap_blocks(data, begin, end):
    """The text between each begin and the end that follows it, found once each (a lazy (.*?) search starts again
    from every begin that has no end and reads to the end of the data each time)."""
    out, pos = [], 0
    while True:
        i = data.find(begin, pos)
        if i < 0:
            return out
        j = data.find(end, i + len(begin))
        if j < 0:
            return out
        out.append(data[i + len(begin):j])
        pos = j + len(end)


class CodeMap(object):
    """A ToUnicode map: single codes in a dict, ranges kept as ranges and looked up by bisection (a range of 65,536
    codes is one entry, never 65,536)."""

    def __init__(self):
        self.single, self.ranges, self.starts = {}, {}, {}

    def add_range(self, size, lo, hi, dst):
        self.ranges.setdefault(size, []).append((lo, hi, dst))

    def done(self):
        for size in self.ranges:
            self.ranges[size].sort(key=lambda r: r[0])
            self.starts[size] = [r[0] for r in self.ranges[size]]

    def get(self, code):
        text = self.single.get(code)
        spans = self.ranges.get(len(code)) if text is None else None
        if not spans:
            return text
        n = int.from_bytes(code, "big")
        k = bisect.bisect_right(self.starts[len(code)], n) - 1
        for lo, hi, dst in spans[max(0, k - 7):k + 1][::-1]:  # (ranges that overlap: the nearest that holds n)
            if lo <= n <= hi:
                if isinstance(dst, list):
                    return dst[n - lo] if n - lo < len(dst) else None
                base, width = dst
                try:
                    return (base + n - lo).to_bytes(width, "big").decode("utf-16-be", "replace")
                except OverflowError:
                    return None
        return None

    def __contains__(self, code):
        return self.get(code) is not None

    def __len__(self):
        return len(self.single) + sum(hi - lo + 1 for spans in self.ranges.values() for lo, hi, _ in spans)

    def sizes(self):
        return {len(k) for k in self.single} | set(self.ranges)


CODESPACE_RE = re.compile(rb"<([0-9A-Fa-f]+)>\s*<[0-9A-Fa-f]+>")
BFCHAR_RE = re.compile(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]*)>")
BFRANGE_RE = re.compile(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(<[0-9A-Fa-f]*>|\[(?:\s*<[0-9A-Fa-f]*>)*\s*\])")
HEX_ITEM_RE = re.compile(rb"<([0-9A-Fa-f]*)>")


def parse_cmap(data, cost=None):
    """A ToUnicode CMap: code bytes -> text (a CodeMap), and the code lengths its codespace ranges use. Each code,
    range and destination read is charged to the file's meter, and a map holds at most CMAP_MAX of them."""
    cmap, lengths, left = CodeMap(), set(), CMAP_MAX
    for block in cmap_blocks(data, b"begincodespacerange", b"endcodespacerange"):
        charge(cost, STEP_COST + len(block) // 4)
        for m in itertools.islice(CODESPACE_RE.finditer(block), 64):  # (a map has a handful of code lengths)
            if len(m.group(1)) <= CODE_HEX_MAX:
                lengths.add((len(m.group(1)) + 1) // 2)

    def text(hexd):
        raw = bytes.fromhex((hexd + b"0" * (len(hexd) % 2)).decode())
        try:
            return raw.decode("utf-16-be", "replace")
        except Exception:
            return ""

    for block in cmap_blocks(data, b"beginbfchar", b"endbfchar"):
        charge(cost, STEP_COST + len(block) // 4)
        for m in BFCHAR_RE.finditer(block):  # one entry at a time, up to CMAP_MAX
            if left <= 0:
                break
            src, dst = m.group(1), m.group(2)
            if len(src) > CODE_HEX_MAX:
                continue
            charge(cost, ITEM_COST)
            left -= 1
            cmap.single[bytes.fromhex((src + b"0" * (len(src) % 2)).decode())] = text(dst)
    for block in cmap_blocks(data, b"beginbfrange", b"endbfrange"):
        charge(cost, STEP_COST + len(block) // 4)
        for m in BFRANGE_RE.finditer(block):
            if left <= 0:
                break
            lo, hi, rest = m.group(1), m.group(2), m.group(3)
            if len(lo) > CODE_HEX_MAX or len(hi) > CODE_HEX_MAX:
                continue
            size = (len(lo) + 1) // 2
            a, b = int(lo, 16), int(hi, 16)
            if b < a or b - a > 65535:
                continue
            if rest.startswith(b"["):
                dsts = [text(d.group(1)) for d in itertools.islice(HEX_ITEM_RE.finditer(rest), min(b - a + 1, left))]
                charge(cost, ITEM_COST * (1 + len(dsts)))
                left -= 1 + len(dsts)
                cmap.add_range(size, a, b, dsts)
            else:
                charge(cost, ITEM_COST)
                left -= 1
                start = bytes.fromhex((rest[1:-1] + b"0" * (len(rest[1:-1]) % 2)).decode()) or b"\x00"
                cmap.add_range(size, a, b, (int.from_bytes(start, "big"), len(start)))
    cmap.done()
    if not lengths:
        lengths = cmap.sizes() or {1}
    return cmap, sorted(lengths, reverse=True)


UNICODE_CMAP_RE = re.compile(r"^Uni\w+-(?:UCS2|UTF16)(?:-HW)?-[HV]$")
# fonts whose private-use codes (U+F020 to U+F0FF: a Windows symbol font's codes) are pictures, and the Symbol font
ICON_FONT_RE = re.compile(r"(?i)wingding|webding|dingbat|marlett|awesome|icon|glyph|emoji|(?:^|[+_-])fa[-_]")
SYMBOL_FONT_RE = re.compile(r"(?i)symbol")
# Adobe's Symbol encoding (the Symbol font's own codes, and Windows' symbol fonts at U+F0xx): Greek and the signs
SYMBOL_TEXT = dict(zip(
    list(range(0x20, 0x7F)) + list(range(0xA0, 0xE0)),
    " !∀#∃%&∋()∗+,−./0123456789:;<=>?≅"
    "ΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡ"
    "ΣΤΥςΩΞΨΖ[∴]⊥_‾"
    "αβχδεφγηιϕκλμνοπθρ"
    "στυϖωξψζ{|}∼"
    "€ϒ′≤⁄∞ƒ♣♦♥♠↔←↑→↓"
    "°±″≥×∝∂•÷≠≡≈…⏐⎯↵"
    "ℵℑℜ℘⊗⊕∅∩∪⊃⊇⊄⊂⊆∈∉"
    "∠∇®©™∏√⋅¬∧∨⇔⇐⇑⇒⇓"))
SYMBOL_TEXT.update({0xE0: "◊", 0xE1: "〈", 0xE2: "®", 0xE3: "©", 0xE4: "™", 0xE5: "∑",
                    0xF1: "〉", 0xF2: "∫"})
_PRIVATE = {}


def private_use_table(base_font):
    """How a font's private-use codes (U+F020 to U+F0FF) read: an icon font's stay as they are (pictures); the Symbol
    font's are its Greek and signs (U+F06D is mu, U+F0B4 the multiplication sign); any other font's, a symbol-encoded
    text or barcode font, are the ASCII and Latin-1 characters they stand for."""
    name = base_font.split("+", 1)[-1]
    if ICON_FONT_RE.search(name):
        return None
    kind = "symbol" if SYMBOL_FONT_RE.search(name) else "text"
    if kind not in _PRIVATE:
        if kind == "symbol":
            _PRIVATE[kind] = {0xF000 + k: v for k, v in SYMBOL_TEXT.items()}
        else:
            _PRIVATE[kind] = {c: chr(c - 0xF000) for c in list(range(0xF020, 0xF07F)) + list(range(0xF0A0, 0xF100))}
    return _PRIVATE[kind]
# the Latin characters at the start of each of Adobe's CJK character collections: CIDs 1 to 95 are the printable ASCII
# characters (0x20 to 0x7E), but for the yen sign and overline of Japan1 and the won sign of Korea1
CID_ASCII = {"GB1": {}, "CNS1": {}, "Japan1": {61: "¥", 95: "‾"}, "Korea1": {61: "₩"}}


def cid_text(doc, font):
    """The text of a two-byte font with no ToUnicode map, where the PDF names it another way: True for a predefined
    Unicode CMap (each code is the character's UTF-16 value), the Latin CIDs of an Adobe CJK collection shown through
    Identity-H or -V as a code map (a Chinese factory's proof often sets its brackets and figures in a Song font),
    or None."""
    enc = str(doc.get(font.get("Encoding")) or "")
    if UNICODE_CMAP_RE.match(enc):
        return True
    if enc not in ("Identity-H", "Identity-V"):
        return None
    kids = doc.get(font.get("DescendantFonts"))
    desc = doc.get(kids[0]) if isinstance(kids, list) and kids else None
    info = doc.get(desc.get("CIDSystemInfo")) if isinstance(desc, dict) else None
    if not isinstance(info, dict):
        return None

    def text(v):
        v = doc.get(v)
        return v.decode("latin-1") if isinstance(v, bytes) else str(v or "")

    odd = CID_ASCII.get(text(info.get("Ordering")))
    if text(info.get("Registry")) != "Adobe" or odd is None:
        return None
    return {bytes((0, cid)): odd.get(cid, chr(0x1F + cid)) for cid in range(1, 96)}


class Font(object):
    """A font's codes, their text and their widths (in text space units, 1 = the font size)."""

    def __init__(self, doc, font):
        self.cmap, self.lengths, self.table = None, [1], None
        meter = doc if hasattr(doc, "work") else None  # (a test's stand-in document has no meter)
        charge(meter, ITEM_COST)
        font = doc.get(font)
        font = font if isinstance(font, dict) else {}
        self.two_byte = font.get("Subtype") == "Type0"
        self.private = private_use_table(str(doc.get(font.get("BaseFont")) or ""))
        ref = font.get("ToUnicode")
        tu = doc.get(ref)
        cmaps = getattr(doc, "cmaps", {})
        if isinstance(ref, Ref) and ref in cmaps:
            self.cmap, self.lengths = cmaps[ref]
        elif isinstance(tu, Stream):
            try:
                self.cmap, self.lengths = parse_cmap(doc.decode(tu), meter)
            except (PDFError, ValueError):
                self.cmap = None
            if isinstance(ref, Ref) and self.cmap is not None:
                cmaps[ref] = (self.cmap, self.lengths)
        self.utf16 = False
        if self.cmap is None and self.two_byte:
            self.lengths = [2]
            self.cmap = cid_text(doc, font)
            self.utf16 = self.cmap is True
            if self.utf16:
                self.cmap = None
        if self.cmap is None and not self.two_byte:
            enc = doc.get(font.get("Encoding"))
            base, diffs = enc, None
            if isinstance(enc, dict):
                base, diffs = doc.get(enc.get("BaseEncoding")), doc.get(enc.get("Differences"))
            symbol = base is None and bool(SYMBOL_FONT_RE.search(str(doc.get(font.get("BaseFont")) or "")))
            tables = getattr(doc, "encodings", {})
            key = (str(base), symbol, id(diffs) if isinstance(diffs, list) else None)
            if key in tables:  # fonts that share an encoding (one Differences array) build its table once
                self.table = tables[key][1]
            else:
                self.table = self._encoding_table(doc, base, diffs, symbol, meter)
                tables[key] = (diffs, self.table)  # (the array is kept, so its id stays its own)
        self.widths, self.default = {}, 0.5
        self.width_ranges, self.width_starts = [], []  # (first, last, width): a range of widths, never expanded
        try:
            self._read_widths(doc, font, meter)
        except (PDFError, ValueError, TypeError, IndexError):
            pass
        # a one-byte code's width, looked up by the byte itself
        self.byte_width = tuple(self.widths.get(i, self.default) for i in range(256)).__getitem__

    @staticmethod
    def _encoding_table(doc, base, diffs, symbol, meter):
        """The text of each of a simple font's 256 codes: its base encoding, then its Differences (each item
        charged)."""
        codec = {"WinAnsiEncoding": "cp1252", "MacRomanEncoding": "mac_roman"}.get(str(base or ""), "latin-1")
        table = []
        for i in range(256):
            try:
                table.append(bytes([i]).decode(codec))
            except UnicodeDecodeError:
                table.append(chr(i))
        if base in (None, "StandardEncoding"):
            for k, v in STANDARD_DIFF.items():
                table[k] = v
        if symbol:
            for k, v in SYMBOL_TEXT.items():  # the Symbol font's built-in encoding
                table[k] = v
        if codec == "cp1252":  # WinAnsiEncoding shows the bullet for each code it leaves unused (PDF 1.7, D.2)
            for k in (0x7F, 0x81, 0x8D, 0x8F, 0x90, 0x9D):
                table[k] = "•"
        if isinstance(diffs, list):
            charge_now(meter, STEP_COST * len(diffs))
            code = 0
            for item in diffs:
                item = doc.get(item)
                if isinstance(item, int) and not isinstance(item, bool):
                    code = item
                elif isinstance(item, Name):
                    if 0 <= code < 256:
                        table[code] = glyph_char(item)
                    code += 1
        return table

    def _read_widths(self, doc, font, meter=None):
        def num(v):
            v = doc.get(v)
            return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None

        if self.two_byte:
            kids = doc.get(font.get("DescendantFonts"))
            ref = kids[0] if isinstance(kids, list) and kids else None
            read = getattr(doc, "cid_widths", {})
            if isinstance(ref, Ref) and ref in read:  # fonts that share one descendant read its widths once
                self.widths, self.width_ranges, self.width_starts, self.default = read[ref]
                return
            desc = doc.get(ref) if ref is not None else {}
            desc = desc if isinstance(desc, dict) else {}
            dw = num(desc.get("DW"))
            self.default = (dw if dw is not None else 1000.0) / 1000.0
            w = doc.get(desc.get("W"))
            w = w if isinstance(w, list) else []
            # every width and range set counts against one budget: a range that runs backwards or starts below 0
            # ends the reading, and a range is kept as a range (0 69999 500 is one entry, not 70,000)
            i, budget, ranges = 0, WIDTHS_MAX, []
            while i + 1 < len(w) and budget > 0:
                first, nxt = num(w[i]), doc.get(w[i + 1])
                if first is None or not 0 <= first < 1e9:
                    break
                first = int(first)
                if isinstance(nxt, list):
                    charge(meter, ITEM_COST * min(len(nxt), budget))
                    for k, v in enumerate(nxt[:budget]):
                        v = num(v)
                        if v is not None:
                            self.widths[first + k] = v / 1000.0
                    budget -= max(1, min(len(nxt), budget))
                    i += 2
                else:
                    last, v = num(nxt), num(w[i + 2]) if i + 2 < len(w) else None
                    if last is None or v is None or not first <= last < 1e9:
                        break
                    charge(meter, ITEM_COST)
                    ranges.append((first, int(last), v / 1000.0))
                    budget -= 1
                    i += 3
            ranges.sort()
            self.width_ranges, self.width_starts = ranges, [r[0] for r in ranges]
            if isinstance(ref, Ref):
                read[ref] = (self.widths, self.width_ranges, self.width_starts, self.default)
            return
        scale = 0.001
        if font.get("Subtype") == "Type3":
            matrix = doc.get(font.get("FontMatrix"))
            a = num(matrix[0]) if isinstance(matrix, list) and matrix else None
            scale = a if a else 0.001
        fd = doc.get(font.get("FontDescriptor"))
        missing = num(fd.get("MissingWidth")) if isinstance(fd, dict) else None
        if missing:
            self.default = missing * scale
        first = num(font.get("FirstChar"))
        widths = doc.get(font.get("Widths"))
        if first is not None and isinstance(widths, list):
            for k, v in enumerate(widths[:256]):
                v = num(v)
                if v is not None:
                    self.widths[int(first) + k] = v * scale

    def codes(self, raw):
        """(code, text) for each character code in a shown string, one at a time (a caller may stop early)."""
        i = 0
        if self.cmap is not None:
            while i < len(raw):
                for n in self.lengths:
                    code = raw[i:i + n]
                    text = self.cmap.get(code)
                    if text is not None:
                        yield code, text.translate(self.private) if self.private else text
                        i += n
                        break
                else:
                    n = self.lengths[-1] if self.lengths else 1
                    yield raw[i:i + n], ""
                    i += n
            return
        if self.table is not None:
            for k, b in enumerate(raw):
                yield raw[k:k + 1], self.table[b]
            return
        for k in range(0, len(raw), 2):
            code = raw[k:k + 2]
            point = int.from_bytes(code, "big") if self.utf16 and len(code) == 2 else 0
            yield code, chr(point) if point and not 0xD800 <= point < 0xE000 else ""

    def width(self, code):
        n = int.from_bytes(code, "big")
        w = self.widths.get(n)
        if w is None and self.width_ranges:
            k = bisect.bisect_right(self.width_starts, n) - 1
            if k >= 0 and n <= self.width_ranges[k][1]:
                w = self.width_ranges[k][2]
        return self.default if w is None else w

    def decode(self, raw):
        return "".join(t for _, t in self.codes(raw))


def font_record(doc, font):
    font = doc.get(font)
    if not isinstance(font, dict):
        return None
    subtype = str(doc.get(font.get("Subtype")) or "")
    base = doc.get(font.get("BaseFont"))
    name = str(base) if isinstance(base, Name) else ""
    desc = font
    if subtype == "Type0":
        kids = doc.get(font.get("DescendantFonts"))
        desc = doc.get(kids[0]) if isinstance(kids, list) and kids else {}
        desc = desc if isinstance(desc, dict) else {}
    fd = doc.get(desc.get("FontDescriptor"))
    fd = fd if isinstance(fd, dict) else {}
    embedded = subtype == "Type3" or any(k in fd for k in ("FontFile", "FontFile2", "FontFile3"))
    subset = bool(re.match(r"^[A-Z]{6}\+", name))
    shown = name[7:] if subset else name
    if not shown and subtype == "Type3":
        shown = "Type3 font"
    return {"name": shown or "(unnamed)", "type": subtype or "unknown", "embedded": bool(embedded), "subset": subset}


CONTENT_TOKEN = re.compile(rb"[\x00\t\n\x0c\r ]+|%[^\r\n]*|[^\x00\t\n\x0c\r ()<>\[\]{}/%]+|<<|>>|[\[\]{}]")
STRAY_RE = re.compile(rb"[)>]+")  # bytes no token starts with: read as one run
# segments of a path: each up to six numbers and the operator that builds it (m, l, c, v, y, re, h), at most 32 to a
# match, every number and operator bounded, so one match reads a bounded stretch and a run of numbers is linear
PATH_SEGMENT_RE = re.compile(rb"(?:(?:[-+]?(?:\d{1,24}(?:\.\d{0,24})?|\.\d{1,24})[\x00\t\n\x0c\r ]+){0,6}"
                             rb"(?:re|rg|RG|[mlcvyhfFSsBbnWgGkKwJjMi]\*?)(?=[\x00\t\n\x0c\r /\[(<%]|$)"
                             rb"[\x00\t\n\x0c\r ]*){1,32}")
# (the segments a run of artwork holds: building a path, painting or clipping it, its colour and its line; none of
# them shows text, so the run is read in one match; a paint among them marks the page as drawn)
PATH_START = frozenset(b"%c" % ch for ch in b"0123456789+-.mlcvyhrRfFSsBbnWgGkKwJjMi")
PAINT_IN_RUN = re.compile(rb"(?<![A-Za-z])(?:[fFSsBb]\*?|sh)(?=[\x00\t\n\x0c\r /\[(<%]|$)")
# the operators that paint: a page that uses them and shows no text draws its words as outlines or an image
PAINTS = frozenset((b"f", b"F", b"f*", b"S", b"s", b"B", b"B*", b"b", b"b*", b"sh", b"Do", b"BI"))
PATH_OPS = frozenset((b"m", b"l", b"c", b"v", b"y", b"re", b"h"))


class TextReader(object):
    """Reads the text a page shows (Tj, TJ, ' and \") with each font's encoding, through Form XObjects, as runs: each
    shown string with where it starts and ends (the text and graphics matrices and the fonts' widths), so the page's
    lines and words can be laid out from where the glyphs land. A page reads up to TEXT_MAX codes and a file up to
    FILE_TEXT_MAX; every step through the page's content streams counts against the file's WORK_MAX."""

    def __init__(self, doc):
        self.doc = doc
        self.fonts = {}
        self.chars = 0
        self.body_cut, self.tail = False, ART_TAIL  # the page's own text was cut; bytes left to look for artifacts
        self.limit = TEXT_MAX
        self.file_left = FILE_TEXT_MAX
        self.full = False
        self.drew = False  # the page paints something: a path, an image or a form
        self.font_capped = False  # the page shows text in a font past FONTS_MAX
        self.area = None  # the page's area, square points (images over most of it are much drawing)
        self.drawn = self.unread = 0
        self.artifacts, self.marked = [], []
        self.runs = []

    def font(self, resources, name):
        res = self.doc.get(resources)
        fonts = self.doc.get(res.get("Font")) if isinstance(res, dict) else None
        ref = fonts.get(str(name)) if isinstance(fonts, dict) else None
        key = ref[0] if isinstance(ref, Ref) else id(ref)
        if key not in self.fonts:
            if len(self.fonts) >= FONTS_MAX:  # past the file's fonts: text in more is not read, and the page says so
                self.font_capped = True
                self.doc.capped = True
                key = "past FONTS_MAX"
                if key not in self.fonts:
                    self.fonts[key] = Font(self.doc, {"Subtype": Name("Type0")})
                return self.fonts[key]
            self.fonts[key] = Font(self.doc, ref)
        return self.fonts[key]

    def page(self, contents, resources, area=None):
        """Read one page's contents (area: the page's, in square points, to weigh the images it draws). self.runs
        then holds each shown string with where it starts and ends (x0, y0, x1, y1, size, ux, uy, text); self.full
        says the page's or the file's text limit was reached."""
        self.chars = 0
        self.runs = []
        self.artifacts = []  # (runs of text marked as an artifact)
        self.marked = []  # the marked-content tags open (BMC, BDC ... EMC)
        self.drew = False
        self.drawn = 0  # bytes of path data read: the drawing on the page
        self.unread = 0
        self.font_capped = False
        self.area = area
        self.limit = max(0, min(TEXT_MAX, self.file_left))
        self.body_cut, self.tail = False, ART_TAIL
        self.doc.limit = WORK_MAX  # the pages' text stops at WORK_MAX; the rest of the meter is kept for the facts
        try:
            self.read(contents, resources)
        finally:
            self.doc.limit = METER_MAX
            self.full = self.body_cut or self.doc.work > WORK_MAX
            self.file_left -= self.chars

    def show(self, gs, raw):
        font = gs["font"]
        if font is None:
            return
        m = mul(gs["tm"], gs["ctm"])
        x, y = m[4], m[5]
        size = abs(gs["fs"]) * (math.hypot(m[2], m[3]) or 1.0)
        th, fs, tc, tw = gs["th"], gs["fs"], gs["tc"], gs["tw"]
        tm = gs["tm"]
        # the page's text stops at its limit; text marked as an artifact (a header or footer, often painted after the
        # page's own text) may be read ART_EXTRA characters past it
        artifact = bool(self.marked.count("Artifact"))
        room = (self.limit + ART_EXTRA if artifact else self.limit) - self.chars
        if room <= 0:
            self.body_cut = self.body_cut or not artifact
            return
        if font.table is not None and font.cmap is None:
            # one byte per character: the string's text and its advance at once (the same sums, glyph by glyph)
            if len(raw) > room and not artifact:
                self.body_cut = True
            raw = raw[:room]
            text = "".join(map(font.table.__getitem__, raw))
            widths = sum(map(font.byte_width, raw))
            tx = (widths * fs + tc * len(raw) + tw * raw.count(b" ")) * th
            tm = (tm[0], tm[1], tm[2], tm[3], tm[0] * tx + tm[4], tm[1] * tx + tm[5])
            count = len(raw)
        else:
            pieces = []
            for code, piece in font.codes(raw):
                if len(pieces) >= room:
                    self.body_cut = self.body_cut or not artifact
                    break
                pieces.append(piece)
                tx = (font.width(code) * fs + tc + (tw if code == b" " else 0.0)) * th
                tm = (tm[0], tm[1], tm[2], tm[3], tm[0] * tx + tm[4], tm[1] * tx + tm[5])
            text = "".join(pieces)
            count = len(pieces)
        self.chars += count or 1  # every code counts against the page's text, read or not
        gs["tm"] = tm
        end = mul(tm, gs["ctm"])
        norm = math.hypot(end[0], end[1]) or 1.0
        if text.strip():
            # text marked as an artifact (a watermark, a header or footer Acrobat adds) is set apart from the sheet's
            (self.artifacts if artifact else self.runs).append(
                (x, y, end[4], end[5], size, end[0] / norm, end[1] / norm, text))
        elif raw:
            self.unread += 1  # glyphs shown that read as no text: a font with no map to its characters

    def read(self, contents, resources, depth=0, seen=None, gs=None):
        doc = self.doc
        seen = seen if seen is not None else set()
        if depth > 12:
            return
        streams = doc.get(contents)
        streams = streams if isinstance(streams, list) else [streams]
        if gs is None:
            gs = {"ctm": IDENTITY, "font": None, "fs": 0.0, "tc": 0.0, "tw": 0.0, "th": 1.0, "tl": 0.0,
                  "tm": IDENTITY, "tlm": IDENTITY}
        operands, stack = [], []
        keep = ("ctm", "font", "fs", "tc", "tw", "th", "tl")

        def nums(k):
            vals = operands[-k:] if len(operands) >= k else []
            return vals if len(vals) == k and all(isinstance(v, float) for v in vals) else None

        def move(tx, ty):
            gs["tlm"] = mul((1.0, 0.0, 0.0, 1.0, tx, ty), gs["tlm"])
            gs["tm"] = gs["tlm"]

        def scan(data):
            """Read one content stream; True when the reading stops (a limit), False at its end."""
            pos, n, mark = 0, len(data), None
            while pos < n:
                if doc.work > WORK_MAX:
                    return True
                if self.chars >= self.limit:  # the page's text is full: read on a little way for a header or footer
                    if mark is not None:
                        self.tail -= pos - mark
                    mark = pos
                    if self.tail <= 0 or self.chars >= self.limit + ART_EXTRA:
                        self.body_cut = True
                        return True
                doc.ticks += 1
                # (the meter's clock, for the steps this loop adds up itself)
                if not doc.ticks & 1023 and time.monotonic() > doc.deadline:
                    time_up(doc)
                    return True
                start = pos
                c = data[pos:pos + 1]
                if c in (b"(", b"<", b"/", b"["):
                    try:
                        val, pos = parse_value(data, pos, cost=doc)
                        w = BLANKS_RE.match(data, pos)  # the spaces after it are part of the step
                        end = w.end() if w else pos
                        # (a name's, string's, array's or dictionary's bytes were charged as they were read)
                        charge(doc, STEP_COST + end - pos)
                        pos = end
                    except PDFError:
                        return True
                    operands.append(val)
                    if len(operands) > 64:  # no operator takes more than a few: a long run of operands is not kept
                        del operands[:-16]
                    continue
                # a run of spaces and comments, or of stray delimiters, is one step; so is a segment of a path (its
                # numbers and the operator that draws it), which shows no text: artwork is skipped a segment at a time
                m = SPACE_RE.match(data, pos) or STRAY_RE.match(data, pos)
                if not m and not operands and c in PATH_START:  # (a segment starts where an operator ended)
                    m = PATH_SEGMENT_RE.match(data, pos)
                    if m:
                        self.drawn += m.end() - pos
                        if not self.drew and PAINT_IN_RUN.search(data, pos, m.end()):
                            self.drew = True
                if m:
                    pos = m.end()
                    doc.work += STEP_COST + (pos - start) // 4  # (bytes one match moves over cost a quarter each)
                    continue
                m = CONTENT_TOKEN.match(data, pos)
                if not m:
                    pos += 1
                    doc.work += STEP_COST
                    continue
                tok = m.group(0)
                pos = m.end()
                w = BLANKS_RE.match(data, pos)  # the spaces after a number or an operator are part of its step
                if w:
                    pos = w.end()
                doc.work += STEP_COST + pos - start
                if len(tok) <= NUMBER_MAX and NUMBER_RE.match(tok):
                    doc.work += STEP_COST  # (a number kept as an operand: its value and its place, a second step)
                    try:
                        v = float(tok)
                        operands.append(v if math.isfinite(v) else 0.0)
                    except ValueError:
                        operands.append(0.0)
                    if len(operands) > 64:
                        del operands[:-16]
                    continue
                op = tok
                if op in PAINTS:
                    self.drew = True
                elif op in PATH_OPS:
                    self.drawn += pos - start
                elif op in (b"BMC", b"BDC"):
                    tag = next((v for v in operands if isinstance(v, Name)), "")
                    if len(self.marked) < 64:
                        self.marked.append(str(tag))
                elif op == b"EMC" and self.marked:
                    self.marked.pop()
                if op == b"BI":
                    end = re.compile(rb"[\x00\t\n\x0c\r ]EI(?=[\x00\t\n\x0c\r ]|$)").search(data, pos)
                    skipped = (end.end() if end else n) - pos
                    doc.work += skipped
                    pos += skipped
                elif op == b"q":
                    if len(stack) < 256:
                        stack.append({k: gs[k] for k in keep})
                elif op == b"Q":
                    if stack:
                        gs.update(stack.pop())
                elif op == b"cm" and nums(6):
                    gs["ctm"] = mul(tuple(nums(6)), gs["ctm"])
                elif op == b"Tf" and len(operands) >= 2 and isinstance(operands[-2], Name):
                    gs["font"] = self.font(resources, operands[-2])
                    gs["fs"] = operands[-1] if isinstance(operands[-1], float) else 0.0
                elif op in (b"Tc", b"Tw", b"TL") and nums(1):
                    gs[op.decode().lower()] = nums(1)[0]
                elif op == b"Tz" and nums(1):
                    gs["th"] = nums(1)[0] / 100.0
                elif op == b"BT":
                    gs["tm"] = gs["tlm"] = IDENTITY
                elif op == b"Td" and nums(2):
                    move(*nums(2))
                elif op == b"TD" and nums(2):
                    gs["tl"] = -nums(2)[1]
                    move(*nums(2))
                elif op == b"Tm" and nums(6):
                    gs["tm"] = gs["tlm"] = tuple(nums(6))
                elif op == b"T*":
                    move(0.0, -gs["tl"])
                elif op in (b"Tj", b"'", b'"') and operands and isinstance(operands[-1], bytes):
                    if op == b'"' and len(operands) >= 3 and isinstance(operands[-3], float) and \
                            isinstance(operands[-2], float):
                        gs["tw"], gs["tc"] = operands[-3], operands[-2]
                    if op != b"Tj":
                        move(0.0, -gs["tl"])
                    self.show(gs, operands[-1])
                elif op == b"TJ" and operands and isinstance(operands[-1], list):
                    for item in operands[-1]:  # (each item was charged to the work budget as the array was read)
                        artifact = bool(self.marked.count("Artifact"))
                        if self.chars >= self.limit + (ART_EXTRA if artifact else 0):
                            self.body_cut = self.body_cut or not artifact
                            break
                        if isinstance(item, bytes):
                            self.show(gs, item)
                        elif isinstance(item, (int, float)) and not isinstance(item, bool) and math.isfinite(item):
                            tx = -item / 1000.0 * gs["fs"] * gs["th"]
                            tm = gs["tm"]
                            gs["tm"] = (tm[0], tm[1], tm[2], tm[3], tm[0] * tx + tm[4], tm[1] * tx + tm[5])
                elif op == b"Do" and operands and isinstance(operands[-1], Name):
                    res = doc.get(resources)
                    xobjs = doc.get(res.get("XObject")) if isinstance(res, dict) else None
                    ref = xobjs.get(str(operands[-1])) if isinstance(xobjs, dict) else None
                    key = ref[0] if isinstance(ref, Ref) else None
                    xo = doc.get(ref)
                    if isinstance(xo, Stream) and xo.dict.get("Subtype") == "Image" and self.area:
                        c = gs["ctm"]  # (an image fills the unit square the matrix maps)
                        if abs(c[0] * c[3] - c[1] * c[2]) >= IMAGE_SHARE * self.area:
                            self.drawn += LITTLE_DRAWN  # a picture over most of the page: as much as much drawing
                    if isinstance(xo, Stream) and xo.dict.get("Subtype") == "Form" and key not in seen:
                        if key is not None:
                            seen.add(key)
                        inner = dict(gs)
                        matrix = doc.get(xo.dict.get("Matrix"))
                        if isinstance(matrix, list) and len(matrix) == 6 and all(
                                isinstance(v, (int, float)) and not isinstance(v, bool) for v in matrix):
                            inner["ctm"] = mul(tuple(float(v) for v in matrix), gs["ctm"])
                        self.read_stream(xo, xo.dict.get("Resources", resources), depth + 1, seen, inner)
                del operands[:]
            return False

        # each stream is decoded and read in turn, the state carried from one to the next: a stream that cannot be
        # decoded, or spends the meter, keeps what the streams before it showed
        for item in streams:
            data = None  # (the stream before is dropped before the next is decoded: one held at a time)
            try:
                data = doc.decode(doc.get(item))
            except PDFError:
                return
            if scan(data):
                return

    def read_stream(self, stream, resources, depth, seen, gs=None):
        try:
            self.read(stream, resources, depth, seen, gs)
        except (PDFError, ValueError, IndexError, TypeError, RecursionError, OverflowError):
            return


IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def mul(m, n):
    """The PDF matrix product m x n (row vectors: a point is transformed by m, then by n)."""
    return (m[0] * n[0] + m[1] * n[2], m[0] * n[1] + m[1] * n[3],
            m[2] * n[0] + m[3] * n[2], m[2] * n[1] + m[3] * n[3],
            m[4] * n[0] + m[5] * n[2] + n[4], m[4] * n[1] + m[5] * n[3] + n[5])


def collect_fonts(doc, resources, found, seen, depth=0):
    res = doc.get(resources)
    if not isinstance(res, dict) or depth > 12:
        return
    fonts = doc.get(res.get("Font"))
    if isinstance(fonts, dict):
        for ref in fonts.values():
            key = ref[0] if isinstance(ref, Ref) else None
            if key is not None and ("f", key) in seen:
                continue
            if key is not None:
                seen.add(("f", key))
            rec = font_record(doc, ref)
            if rec:
                found.append(rec)
    xobjs = doc.get(res.get("XObject"))
    if isinstance(xobjs, dict):
        for ref in xobjs.values():
            key = ref[0] if isinstance(ref, Ref) else None
            if key is not None and ("x", key) in seen:
                continue
            if key is not None:
                seen.add(("x", key))
            xo = doc.get(ref)
            if isinstance(xo, Stream) and xo.dict.get("Subtype") == "Form":
                collect_fonts(doc, xo.dict.get("Resources"), found, seen, depth + 1)


# ---------------------------------------------------------------- what the sheet says
#
# From a sheet's words the check reads only what it can read reliably: the job number candidate (with the line it is
# on) and, on a Proofscene Proof Kit sheet, the effects written on its numbered lines (F1 to F8, B1 to B8). Everything
# else a proof sheet carries is for the reader: sheet_text gives the sheet's lines in reading order and checklist the
# questions to answer from them. The check gives no verdict on the size, material, colours, finishes or sign-off.

# (a job number's dash may be an en dash or an em dash, as a word processor sets it: "HH–24187", "HH—24187";
# job_value decides where a dash joins and where a range is cut)
JOB_LABEL_RE = re.compile(r"(?i)\b(job[ -]?bag|job[ -]?ticket|job[ -]?docket|job|works[ -]?order|(?<!delivery )docket|"
                          r"druckauftrag|auftrags?|bestell(?:ung)?|order|ordine|commande|pedido|proof|"
                          r"n[°º]\.?\s*(?:de\s+)?dossier|n[°º]\.?\s*bat|commessa|opdracht(?:nummer|nr)?|"
                          r"orden\s+de\s+trabajo|trabajo|trabalho|"
                          r"fertigungs-?auftrags?|vorgangs?|(?:nr\.?|numer)\s+zlecenia|zlecenie|"
                          r"ordine\s+(?:di\s+)?produzione|[iİı]ş\s+emr[iİı]|is\s+emri|ordem\s+de\s+produ[çc][ãa]o|"
                          r"productie(?:nummer|nr)?|"
                          r"r[eé]f(?:[eé]rence)?|po|ticket)\.?[\s-]*(?:(?:id|no\.?|number|nummer|nr\.?|n[°º]?|#)\s*)?"
                          r"(?:id\s*)?[#:.]+\s*#?([A-Z0-9][A-Z0-9._/–—-]{2,40})")
# a job label (a job, docket, job bag, job docket, Auftrag, Druckauftrag, Fertigungsauftrag, Vorgang, N° (de)
# dossier, Commessa, Ordine di produzione, Opdracht, Productienummer, Nº de trabajo, Orden de trabajo, Nº de trabalho,
# Ordem de produção, Nr zlecenia, İş Emri: what the shop calls the job), then a proof label (N° BAT too); a reference,
# order (commande, pedido, ordine, Bestell-Nr.), PO or ticket label is 3 ("Delivery docket" is a delivery note). A job
# label v1.0.1 did not know is one only at the start of its cell (at_cell_start: never after a customer's or another
# document's word, never in a sentence); one that names a number ranks first, right after v1.0.1's own Job label
# (NEW_JOB_TIER), on a line the page prints with its value (review 108: "Auftrags-Nr.: 24187" is the job over a
# customer's "Bestell-Nr.: PO-88213", "Docket No." over a die number, "Job Bag No." over an account code), and so does
# a Job label in a form v1.0.1 could not read ("Job-Nr.") and a Works Order or Job Ticket label v1.0.1 read as an order
# or ticket; a label naming no number ("Vorgang: 250 Karten"), a quantity, Vorgang, and one beside a form's box or over
# a table's column, where v1.0.1 read no such label, rank second
JOB_TIERS = {"job": 1, "jobbag": 1, "jobticket": 1, "jobdocket": 1, "worksorder": 1, "docket": 1, "druckauftrag": 1,
             "auftrag": 1, "auftrags": 1, "proof": 2}
NEW_JOB_TIER = 1.5  # (a job label v1.0.1 did not know, naming a number, on a printed line: after v1.0.1's Job label)
# a number word in a label or just before it: No., Nr., Nummer, Number, Numer, N°, Nº, N., # ("Auftrags-Nr.", "Docket
# No.", "Productienummer", "N° dossier", "N. commessa"; not "Auftrag." ending a sentence, nor "Vorgang: 250 Karten")
NUMBER_WORD_RE = re.compile(r"(?i)n[°º]|#|\bn\.|\b(?:no|nr|numer)\b|nummer|number|nr\b")
# a job label v1.0.1 did not know is one only at the start of its cell (review 115): before it in its cell nothing but
# punctuation, a number word ("N° de", "N.", "Nr.") or the shop's own word ("Unsere", "Our", "Interne"). After a
# customer's word ("Ihre Auftrags-Nr.", "Uw opdrachtnr.", "Your docket no."), another document's ("Despatch Docket
# No.", "previous docket no.") or in a sentence ("Wir danken für Ihren Auftrag Nr. 4500087711 vom ...") it is none.
CELL_EDGE_RE = re.compile(r"[ \t]{2,}|[|;·•]|,(?=\s)|(?<=\s)/(?=\s)")  # (a cell's edge; what follows it is stripped)
OWN_LABEL_PREFIX_RE = re.compile(r"(?i)(?:(?:unser(?:e[mnrs]?)?|intern(?:e[mnrs]?)?|our|internal|in-house|notre|nos|"
                                 r"nostr[oaie]|intern[oa]|nuestr[oa]s?|noss[oa]s?|onze|ons|nasz[aey]?|"
                                 r"wewn[eę]trzn[aey]|bizim|dahili)\s+)?"
                                 r"(?:(?:n[°º.]?|nr\.?|no\.?|num(?:ero|éro|er)?\.?|#|"
                                 r"r[eé]f(?:erencia|érence|erence|erenz)?\.?|rif(?:erimento)?\.?|refer[eê]ncia)"
                                 r"\s*(?:(?:de|di|del|du|do|da)\s+)?)?")
OTHER_DOCUMENT_BEFORE_RE = re.compile(r"(?i)\b(?:delivery|del\.|despatch|dispatch|consignment|previous|prev\.|reprint|"
                                      r"original|old)\s+$")  # ("Despatch docket": a delivery note's, no job label)
WEAK_JOB_WORDS = ("vorgang",)  # (a CRM's or ERP's case as often as the job: never first rank)
# a quantity after a number: no job number, whatever the label ("Auftrags-Nr.: 2.500 Stück", "Docket No.: 250 cards")
QUANTITY_AFTER_RE = re.compile(r"(?i)[\s,]*(?:st(?:ü|ue)ck|stk|karten|cards?|pcs|pieces?|units?|stuks|ex(?:pl)?\b|"
                               r"exemplare|szt|adet|unidades|uds|pezzi|pz|pe[çc]as|unit[ée]s|exemplaires|ks|kpl|sets?|"
                               r"sheets?|bogen|vel|fogli|hojas|folhas|arkuszy)\b")


def at_cell_start(line, start):
    """Whether the label at line[start] begins its cell: nothing before it in the cell (since a gap of two spaces, a
    pipe, a semicolon or a dot of a list) but punctuation, a number word or the shop's own word."""
    edge = max((e.end() for e in CELL_EDGE_RE.finditer(line, 0, start)), default=0)
    before = line[edge:start].strip(" \t.,:-–—*>()[]")
    return not re.search(r"\w", before) or OWN_LABEL_PREFIX_RE.fullmatch(before + " ") is not None


LABEL_KIND_RE = re.compile(r"(?P<proof>n[°º]bat)|(?P<job>dossier|commessa|opdracht|trabajo|trabalho|fertigungsauftrag|"
                           r"vorgang|zlecen|produzione|emr|ordemdeprodu|productie)")  # (a label of a known kind)


def label_kind(word):
    """A label's word as its kind: "job" for the job labels JOB_TIERS does not name, "proof" for N° BAT."""
    m = LABEL_KIND_RE.search(word)
    return word if not m else "proof" if m.group("proof") else "job"
# what v1.0.1 read, as it read it: a value under one of its labels (with their tiers), a bare code set with hyphens, the
# dates it set aside. A candidate where v1.0.1 read one, or the very token it read a fragment of ("Job No.: 2026–0042",
# "HH-24187–02", "CG1042–2"), ranks first; what the next reader adds ranks after every first-rank candidate: a docket,
# job bag, Auftrag, Bestell-Nr., commande, pedido or ordine label, "Réf.", "Ref.-Nr.", a value v1.0.1 read nothing of
# ("Job No.: HH–24187", whose "HH" is too short for it; "Order No.: 26.11.0042", which it took for a date), a bare code
# joined by an en or em dash that v1.0.1 read nothing of
V101_LABEL_RE = re.compile(r"(?i)\b(job|order|proof|ref(?:erence)?|po|ticket)\s*(?:(?:id|no\.?|number|nr\.?|#)\s*)?"
                           r"(?:id\s*)?[#:.]+\s*([A-Z0-9][A-Z0-9._/-]{2,40})")
V101_CODE_RE = re.compile(r"\b([A-Z]{1,6}-?\d{3}[A-Z0-9]{0,40}(?:-[A-Z0-9]{1,8}){0,4})\b")
V101_DATE_RE = re.compile(r"(?:\d{1,2}[./-]\d{1,2}[./-](?:\d{4}|\d{2})|\d{4}[./-]\d{1,2}[./-]\d{1,2})$")
V101_TIERS = {"job": 1, "proof": 2}
# v1.0.1's label forms, whatever the value: a Job label v1.0.1 read in another form ("Job-Nr.") ranks with the new job
# labels; one it read in its own form and whose value it refused ("Job No.: HH–24187") ranks second (round 27)
V101_FORM_RE = re.compile(r"(?i)\b(?:job|order|proof|ref(?:erence)?|po|ticket)\s*(?:(?:id|no\.?|number|nr\.?|#)\s*)?"
                          r"(?:id\s*)?[#:.]+")
CODE_TIER = 4  # a bare job code ("HH-24187" on its own)
ROUND_TIER = 5  # a proof round: a number of three digits or fewer under a proof label ("Proof: 003")
CONTEXT_TIER = 9  # (no candidate: a note that a line holds another labelled number, so a proof round is not the job)
# a candidate's rank: what v1.0.1 read (its labels, hyphen codes, form fields by name or tooltip), then what the next
# reader adds (new labels, table columns, form boxes' printed labels, codes joined by an en or em dash), then a proof
# round
FIRST, SECOND, LAST = 0, 1, 2
# a table's job column: its heading names the job with a number word ("JOB NO.", "Docket No.", "Auftrags-Nr.",
# "Auftragsnummer"); a line-item or colour table's order, reference, PO or ticket column ("Bestell-Nr.", "Ref No.") is
# no job column, and reads as its cells read
JOB_HEADER_RE = re.compile(r"(?i)(?:job(?:[ -]?(?:bag|ticket|docket))?|docket|works[ -]?order|druckauftrag|auftrags?)"
                           r"\.?[ .-]{0,2}(?:no\.?|nr\.?|number|nummer|n[°º]\.?|#)[.:]?")
# the value under it: one code, a word with a digit ("24187", "HH-24187"), not a description ("5000 room key cards")
HEADER_VALUE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/–—-]{1,40}")
# a label and a number after it, whatever the label ("Qty: 500", "Dossier: 24187"): seen, a proof round is no job
LABELLED_NUMBER_RE = re.compile(r"(?i)(?<![\w-])[a-zà-ÿ°º.-]{2,30} ?[:#] ?([^\s\d]{0,40}\d)")
# A bare code (or a proof label's value) is no candidate only on words on the sheet. A non-job label directly before
# it, whatever the spaces: a Chip, IC, Material or FSC label ("Chip: NTAG213", "IC Ref.: SLE4442", "Material:
# MR-7781"; no code with a name after it, "Material: HH-24187 Harbor Hotel" is the job code it is), a die's, cutter's,
# stock's, colour's, board's or paper's Ref ("Die Ref: DL-2041", "Pantone Ref: 286C"), a date, version or revision
# label, a tax ID label ("VAT No. GB123456789", "USt-IdNr. DE123456789", "TVA intracom. : FR12345678901", "CIF:
# B12345678", "NIF", "NIE", "NIPC", "C.F.", "Codice Fiscale", "P.IVA", "Partita IVA"), another document's label (an
# invoice, delivery note, credit note or packing slip) in label form or before a number with the document's letters
# ("Invoice No.: 4711", "Invoice INV-24187", "Delivery note DN-118742"; "Invoice HH-24187 Harbor Hotel" is the job), or
# an item, SKU or article label in label form ("Item: KC-100", "Item No. KC-100", "Art.-Nr. 4711"; "Item HH-24187" is
# no label form). A full stop right after the word ends a sentence, no label ("white PVC material. HH-24187 artwork").
# Its first word only (it ends at a space, comma, pipe, slash or semicolon, so "Material: PVC, Job No.: 24187" keeps
# its job). The
# first word of the next cell is the label's value only when the label is one: its cell holds the label alone
# ("Chip:   NTAG213", "Material   MR-7781") or ends with it and its colon ("Our VAT No.:   GB123456789"); a
# sentence or a description ending in the word ("...on the final material.   HH-24187", "...with NFC chip   HH-24187")
# sets nothing in the next cell apart. A date or version label's value is one only when it reads as a date or a
# version, in its cell or the next ("Date:   HH-24187" on a sign-off row and "Version: HH-24187 rev B" are codes). A
# Job, Order, PO, Ticket or Ref label's value (or a new job or order label's) is the job whatever it is: none of these
# apply to it.
NOT_JOB_LABEL_RE = re.compile(r"(?i)\b(?P<word>chip|ic|materials?|fsc|date|version|rev(?:ision)?|vat|ust|tva|iva|btw|"
                              r"mwst|moms|uid|tax|c\.?i\.?f\.?|n\.?i\.?f\.?|n\.?i\.?e\.?|nipc|c\.f\.|"
                              r"codice fiscale|p\.\s?iva|partita iva|"
                              r"(?:die|cutter|stock|pantone|board|paper)(?=[ -]?ref)|"
                              r"stanz(?:form|werkzeug)(?=[ -]?(?:nr|nummer|ref))|"
                              r"invoice|rechnungs?(?:nummer|nr)?|facture|factura|fattura|"
                              r"delivery[ -]?note|lieferschein(?:nummer|nr)?|bon de livraison|albar[aá]n|ddt|"
                              r"packing[ -]?slip|credit[ -]?note|gutschrift)(?:\b|(?<=\.))"
                              r"(?P<sep>(?:[ -]?(?:(?:ref(?:erence)?|model|type|id|idnr|no|nr|number|nummer|reg|"
                              r"registration|code|licen[cs]e|intracom(?:munautaire)?)\b|n[°º])\.?)+[ :#]*|"
                              r"\s*[:#][ :#]*| +|\. {3,})(?P<value>[^\s,;|/]+)")
# what a date label holds: digits and separators, or a month's name ("06.12.2026", "DEC-2026", "6 Dec")
DATE_WORD_RE = re.compile(r"(?i)[\d./-]*(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?[\d./-]*|"
                          r"[^A-Za-z]*")
# another document's label (an invoice, a delivery note, a credit note, a packing slip) and the letters that name such a
# document in its number (INV, RE, RG an invoice; DN, LS, BL, DDT a delivery note; CN a credit note)
DOCUMENT_WORD_RE = re.compile(r"invoice|rechnung|factur|fattura|delivery|lieferschein|bon de livraison|albar|ddt|"
                              r"packing|credit|gutschrift")
DOCUMENT_CODE_RE = re.compile(r"(?:INV|DN|CN|LS|RE|RG|BL|DDT)[-–—]?\d")
INVOICE_CODE_RE = re.compile(r"INV[-–—]?\d")
# a name after a value: a capitalised word and the words with it, up to a comma, pipe, slash, column gap or the line's
# end, holding no colon (" Harbor Hotel"; " Job No.: 24187" is the next label)
NAME_AFTER_RE = re.compile(r" [A-Z][a-z][^,;|/:#]*?(?= {2,}|[,;|/]|$)")
NOT_JOB_WORD_RE = re.compile(r"(?i)\b(?:chip|ic|materials?|fsc|vat|tax|item|sku|article|artikel|die|cutter|stock|"
                             r"pantone|board|paper)[ -]?$")
ITEM_LABEL_RE = re.compile(r"(?i)\b(?:(?:item|sku|article|artikel)\b *(?:(?:no|nr|number|code|id)\b\.? *)?[:#]|"
                           r"(?:item|sku|article|artikel|art)\b\.?[ -]?(?:no|nr|number)\b\.?)[ :#]*([^\s,;|/]+)")
# nor a postal code inside an address: the country's own format ("D-80331", "CH-8001", "A-1010", "PL-00-950",
# "S-114 55") after a street and number on its line ("Hauptstr. 5, D-80331 München"), or alone on its line with its town
# (one or two words) right under a street-and-number line. A code with a name after it ("D-24187 Dorint Hotel",
# "S-24187   Savoy", "CH-24187 Crown Hotel room key cards") is the job code it is.
POSTAL_RE = re.compile(r"(?:(?:D|F|I|E|FI|FIN|HR)-\d{5}|(?:SK|CZ|S|GR)-\d{3} ?\d{2}|(?:A|CH|B|DK|L|N|H|SLO)-\d{4}|"
                       r"NL-\d{4}(?: ?[A-Z]{2})?|P-\d{4}(?:-\d{3})?|PL-\d{2}-\d{3})(?= )")
POSTAL_TOWN_RE = re.compile(r" +[A-ZÀ-Þ][\w'’.-]*(?: [\w'’.-]+)?[ .,]*")
STREET_RE = re.compile(r"(?i)(?:stra(?:ss|ß)e|str\.|gasse|weg|platz|allee|damm|ufer)\s*\d|"
                       r"\b(?:rue|avenue|av\.|boulevard|via|viale|piazza|corso|calle|avenida|avda\.?|plaza|paseo|"
                       r"straat|laan|plein|gade|vej|gatan|ulica|ul\.)\s+\S[^,]{0,30}?\d|"
                       r"\b\d{1,4}[a-z]?,? (?:rue|avenue|via|calle|chemin|boulevard)\b|"
                       r"\b\d{1,4}[a-z]?,? [A-Z][\w-]* (?:Street|Road|Lane|Avenue|Drive)\b")
# nor a code joined by an en or em dash that v1.0.1 read nothing of and that is an all-letter word joined to a year
# ("SUMMER FEST–2026", "HARBOR HOTEL—2026"; "ACME-2041" set with a hyphen is a code), nor a bare code that is part of a
# date with a month name ("06–DEC–2026", "06-DEC-2026")
WORD_YEAR_RE = re.compile(r"[A-Z]{3,}[–—](?:19|20)\d\d")
MONTH_DATE_RE = re.compile(r"(?:JAN|FEB|MAR|APR|MAY|JUNE?|JULY?|AUG|SEPT?|OCT|NOV|DEC)[-–—](?:19|20)?\d\d")
# nor an FSC licence code ("FSC C012345", "FSC® MIX C012345", "FSC™ C012345"), or a chip model of a named family set
# on its own (NTAG213, NTAG424, MIFARE Classic MF1S50, DESFire MF3ICD41, Ultralight MF0UL11, ICODE SL2S2002, EM4100,
# EM4200, T5577: "NTAG213-24187", "EM4471" and other customer codes are job numbers)
FSC_CODE_RE = re.compile(r"(?i)\bFSC(?: ?(?:®|™|\(R\)|\(TM\)))?(?:[ :-]{1,3}(?:MIX|RECYCLED|100 ?%))?[ :-]{0,3}"
                         r"(C\d{6})\b")
CHIP_MODEL_RE = re.compile(r"(?i)NTAG-?[24]\d\d(?:TT)?|MF1S[57]0[03]?|MF1ICS[57]0|MF0ICU[12]|MF0UL[12]1|MF3ICD[248]1|"
                           r"SL2S2[016]02|SL2ICS[25][03]|EM-?4(?:100|102|200|305|450)|T-?5577")
# a value that reads as a real calendar date (30.11.2026, 11/30/2026, 2026-12-06, 6.12.26) is no job number, whatever
# its label; one only shaped like a date (26.11.0042, 24-11-2187, 31.02.2026) is a code, and is kept
DATE_RE = re.compile(r"(\d{1,2})([./-])(\d{1,2})\2(\d{4}|\d{2})$|(\d{4})([./-])(\d{1,2})\6(\d{1,2})$")
# nor is a version or revision mark under a proof label ("Proof: v2.1", "Proof No.: R123", "Proof: R02"), or a bare
# code marked as one (VERSION_MARK_RE: "v2.1", "Rev.3", "REV-04"); a bare R482 or V100 is a code, and under a Job,
# Order, PO, Ticket or Ref label a value is never taken for a version ("Job No.: R482", "PO: REV-04" are job numbers)
VERSION_RE = re.compile(r"(?i)(?:v|ver|version|r|rev|revision)[._–—-]?\d{1,3}(?:\.\d{1,3}){0,3}[a-z]?$")
VERSION_MARK_RE = re.compile(r"(?i)(?:v(?:er(?:sion)?)?[.–—-]?\d{1,3}(?:\.\d{1,3}){1,3}|rev(?:ision)?[._–—-]\d{1,3}"
                             r"(?:\.\d{1,3}){0,3})[a-z]?$")
# a Proof Kit sheet's side panel sets the job as a label over its value: "Proof", a column gap, the job number
KIT_PROOF_RE = re.compile(r"Proof {3}([A-Z0-9][A-Z0-9._/-]{2,40})(?: {3}|$)")
# (a code's letter groups may be joined by dashes before its digits: "HH–KC–24187", "HH-KC-24187" read whole;
# code_start cuts a word joined by another dash)
JOB_CODE_RE = re.compile(r"\b([A-Z]{1,6}(?:[-–—][A-Z]{1,6}){0,3}[-–—]?\d{3}[A-Z0-9]{0,40}(?:[-–—][A-Z0-9]{1,8}){0,4})\b")


def is_date(value):
    """Whether a value is a real calendar date: a day and a month (either way round) and a year of two digits or from
    1900 to 2099, or such a year then a month and a day, with one separator throughout."""
    m = DATE_RE.match(value)
    if not m:
        return False
    if m.group(5):
        readings = [(int(m.group(5)), int(m.group(7)), int(m.group(8)))]
    else:
        year = int(m.group(4)) + (2000 if len(m.group(4)) == 2 else 0)
        readings = [(year, int(m.group(3)), int(m.group(1))), (year, int(m.group(1)), int(m.group(3)))]
    for year, month, day in readings:
        if 1900 <= year <= 2099:
            try:
                datetime.date(year, month, day)
                return True
            except ValueError:
                pass
    return False


def job_value(value):
    """A value as a job number: trailing punctuation off. An en or em dash joins the part after it only when that part
    is code-like (capitals and digits, no small letter) and either holds a digit or leads on to another dash or hyphen
    ("HH–24187", "A–100", "2026–4471", "PS–2610–ALD–01", "HH–KC–24187"); else it ends the value ("24187–HH",
    "24187–Harbor", "24187—HARBOR HOTEL" and "24187—see notes" are 24187, "2610–ALD" is 2610). Numbers joined by
    dashes, as many digits each and rising, are a range read as its first number ("4471–4480", "4471–4480–4490" are
    4471), unless the first is a year from 1990 to 2099 ("2026–4471" is a year and its sequence, kept whole); so is a
    lettered range, a code and then rising numbers of as many digits ("HH-24187–24190" is HH-24187). A short suffix
    stays ("HH-24187–02", "CG1042–2", "24187–1"); a year after a job number's digits ends it ("24187–2026" is 24187),
    and so does a code of letters and a digit, one of its own: a colour build, a format, a product or a chip
    ("HH-24187—4C", "HH-24187—CR80", "4500012345—NTAG213", "HH-24187–KC-100", "HH-24187–HH-24190" are HH-24187), and
    after a lettered code a number of four digits or more, a quantity ("HH-24187—5000" is HH-24187; numbers alone
    stay joined, "482–1187", "4480–4471")."""
    parts = re.split("([–—])", value.rstrip(".,;:–—"))
    out = parts[0]
    for i in range(1, len(parts) - 1, 2):
        part = parts[i + 1]
        if re.search(r"\d", out) and re.search(r"\d", part) and (re.search("[A-Z]", part) or (
                len(part) > 3 and re.search("[A-Z]", out))):
            break  # (after a job number's digits a code of letters and a digit, "—CR80", "—4C", is one of its own, and
            # so is a number of four digits or more after a lettered code, "HH-24187—5000"; "482–1187" stays)
        if not (re.fullmatch(r"[A-Z0-9][A-Z0-9-]*", part) and (re.search(r"\d", part) or "-" in part
                                                               or i + 2 < len(parts))):
            break
        if len(out) - len(out.rstrip("0123456789")) not in (0, 4) and re.fullmatch(r"(?:19|20)\d\d", part):
            break  # (a year after a job number's digits is its date: "24187–2026" is 24187)
        out += parts[i] + part
    numbers = re.split("[–—]", out)
    if (len(numbers) > 1 and all(n.isdigit() for n in numbers) and len({len(n) for n in numbers}) == 1
            and all(int(b) > int(a) for a, b in zip(numbers, numbers[1:]))
            and not (len(numbers[0]) == 4 and 1990 <= int(numbers[0]) <= 2099)):
        return numbers[0]
    digits = numbers[0][len(numbers[0].rstrip("0123456789")):]
    prefix = numbers[0][:len(numbers[0]) - len(digits)]
    if digits and len(numbers) > 1 and re.search("[A-Z]", prefix):
        tails = [n[len(prefix):] if n.startswith(prefix) else n for n in numbers[1:]]
        if all(t.isdigit() and len(t) == len(digits) for t in tails) and \
                all(int(b) > int(a) for a, b in zip([digits] + tails, tails)):
            return numbers[0]
    return out


# a word joined by a hyphen before a code's own letter group: four letters or more, or a language's code (an
# artwork's variant), not initials ("SAMPLE-", "PROOF-", "DE-" before "KL-24187"; "SID-" before "HKC-24187" is the code's)
HYPHEN_WORD_RE = re.compile(r"(?:[A-Z]{4,6}|DE|EN|FR|IT|ES|NL|PL|PT|TR|DA|SV|NO|FI|CS|HU|RO|EL|RU|ZH|JA|KO)"
                            r"-(?=[A-Z]+(?:-|$))")  # (head is the token's letters and dashes: "$" is its digits)


def code_start(token):
    """Where the code in a JOB_CODE_RE token starts: a letter group before its digits joins it by a hyphen, or by the
    very dash that stands before the digits (one code, one dash: "HH–KC–24187", "SID—HKC—24187", "HH-KC-24187"); a
    word joined by another dash is no part of it ("PROOF—HH-24187", "HOTEL—CG1042" and "PROOF—HH–24187" are HH-24187,
    CG1042 and HH–24187: a heading word, as a word processor joins it with a closed em dash), and nor is a word joined
    by a hyphen before the code's letter group, four letters or more or a language's code ("SAMPLE-SF-79416",
    "PROOF-KL-24187" and "DE-KL-24187" are SF-79416 and KL-24187, as v1.0.1 read them; initials stay:
    "SID-HKC-24187")."""
    head = re.match(r"[A-Z–—-]*", token).group()
    joined = head[-1] if head and head[-1] in "-–—" else ""  # (the dash before the digits; none in "CG1042")
    start = 0
    for m in re.finditer("[–—]", head[:len(head) - len(joined)]):
        if m.group() != joined:
            start = m.end()
    m = HYPHEN_WORD_RE.match(head, start)
    while m:  # (a word joined by a hyphen before the code's own letter group: "SAMPLE-SF-79416" is SF-79416)
        start = m.end()
        m = HYPHEN_WORD_RE.match(head, start)
    return start


def not_job_spans(line):
    """Where a line holds what is never a job number on its words: the value right after a non-job label (a Chip, IC,
    Material, FSC, date, version, tax or other document's label, an item's, SKU's or article's label in label form),
    and an FSC licence code: [(start, end)]. A value in the next cell is the label's only when the label is one (its
    cell holds it alone, or ends with it and its colon); a date or version label's value is one only when it reads as
    a date or a version; a Chip, IC or Material word's value only after a colon, a # or two spaces or more, never after
    the single space of a sentence ("Room key card with NFC chip HH-24187" holds the job)."""
    out, pos = [], 0
    while True:
        m = NOT_JOB_LABEL_RE.search(line, pos)
        if not m:
            break
        sep, word, value = m.group("sep"), m.group("word").lower(), m.group("value")
        gap = GAP_RE.search(sep)
        holds = True
        if gap:  # (the value stands in the next cell)
            cell = max([g.end() for g in GAP_RE.finditer(line, 0, m.start("word"))], default=0)
            holds = not line[cell:m.start("word")].strip() or bool(re.search("[:#]", sep[:gap.start()]))
        if holds and word == "date":  # (a date or version label holds a date or a version: "Version: HH-24187 rev
            holds = bool(DATE_WORD_RE.fullmatch(value))  # B" names the job's version, and the code is read)
        elif holds and word.startswith(("version", "rev")):
            holds = bool(VERSION_RE.match(value) or re.fullmatch(r"[\d.]+", value))
        elif holds and DOCUMENT_WORD_RE.match(word):  # (an invoice's or delivery note's number: in label form, or with
            holds = bool(re.search("[:#A-Za-z°º]", sep) or DOCUMENT_CODE_RE.match(value))  # the document's letters)
        elif holds and word in ("chip", "ic", "material", "materials") and not (
                re.search("[:#]", sep) or re.search(r"[ \t]{2}", sep)):
            holds = False  # (a word in a sentence, one space before the code: "with NFC chip HH-24187", "white PVC
            # material HH-24187"; a label has a colon or # or stands alone in its cell; a chip model is never a job)
        elif holds and word in ("chip", "ic", "material", "materials") and NAME_AFTER_RE.match(line, m.end()):
            holds = False  # (a code with a name after it is the job code it is: "Material: HH-24187 Harbor Hotel")
        if holds:
            out.append(m.span("value"))
        pos = m.end() if holds else m.start("value")  # (a word that is no label here: what follows it is read)
    return (out + [m.span(1) for m in ITEM_LABEL_RE.finditer(line)] +
            [m.span(1) for m in FSC_CODE_RE.finditer(line)])


def label_matches(line):
    """JOB_LABEL_RE's matches on a line, label by label: a label whose value is none (no digit: a label left blank
    before the next one, "Docket:   Job No.: 24187", or a label word ending a sentence, "Danke für Ihren Auftrag.
    Job Nr.: 24187") gives way to the labels from its value on, so the next label is read."""
    pos = 0
    while True:
        m = JOB_LABEL_RE.search(line, pos)
        if not m:
            return
        yield m
        value = job_value(m.group(2))
        pos = m.end() if len(value) >= 3 and re.search(r"\d", value) else m.start(2)


HEADERS_MAX = 20  # strings that read as a table's job header looked at on one page


def header_lines(runs):
    """A table's job column read as label and value: a heading that names the job with a number word (JOB_HEADER_RE:
    "JOB NO.", "Docket No.", "Auftrags-Nr."), set in a row of at least two headings, over the one code (a single word
    with a digit) that stands under it on the next line down (within two lines of the heading's size) gives "JOB NO:
    24187". An order, reference, PO or ticket column ("Ref No.", "Bestell-Nr.", "PO No.") reads as its cells read; a
    heading alone ("JOB" over "5000 room key cards"), one without a number word ("Job" over "KC-100") or one over a
    description makes no line."""
    upright = [r for r in runs if abs(r[5] - 1.0) < 0.01 and abs(r[6]) < 0.01]
    heads = [r for r in upright if JOB_HEADER_RE.fullmatch(tidy(r[7]))][:HEADERS_MAX]
    out = []
    for h in heads:
        if not any(r is not h and abs(r[1] - h[1]) <= 0.5 * h[4] and tidy(r[7]) for r in upright):
            continue  # (a heading alone: no table's header row)
        below = [r for r in upright if 0.6 * h[4] < h[1] - r[1] <= 2.2 * h[4] and r[0] < h[2] + h[4] and h[0] - h[4] < r[2]
                 and tidy(r[7])]
        if not below:
            continue
        top = max(r[1] for r in below)
        row = [r for r in below if abs(r[1] - top) <= 0.5 * h[4]]
        value = tidy(row[0][7]) if len(row) == 1 else ""
        if HEADER_VALUE_RE.fullmatch(value) and re.search(r"\d", value):
            out.append("%s: %s" % (tidy(h[7]).rstrip(":. "), value))
    return out[:JOBS_MAX]


def is_postal(line, start, end, above):
    """Whether the bare code at line[start:end] is a postal code inside an address: the country's own format (POSTAL_RE)
    after a street and number on its line, or with only its town (one or two words) on its line, right under a
    street-and-number line (above: the line over it, None for none)."""
    p = POSTAL_RE.match(line, start)
    if not p or p.end() < end:
        return False
    if STREET_RE.search(line[:start]):
        return True
    return (above is not None and not line[:start].strip() and POSTAL_TOWN_RE.fullmatch(line, p.end()) is not None
            and STREET_RE.search(above) is not None)


def within_spans(span, spans):
    return any(span[0] < end and start < span[1] for start, end in spans)


# Every Proofscene Proof Kit sheet prints its four headings and a legend of every effect the kit offers, whether the
# sheet uses it or not; the effects a sheet uses are written beside its numbered lines.
PROOF_KIT_HEADINGS = ("cut and shape", "shine", "parts", "personalize")
PROOF_KIT_LEGEND = ("cut and shape", "cut line and holes", "fold line", "perforation", "antenna (x-ray)", "shine",
                    "raised gloss uv", "gold foil", "silver foil", "holographic foil", "metallic ink", "parts",
                    "signature panel", "scratch-off panel", "hologram patch", "magnetic stripe", "personalize",
                    "co2 laser engraving", "fiber laser engraving", "thermal print", "inkjet (dod)", "embossing")
KIT_SLOT_RE = re.compile(r"^[FB][1-8]$")
KIT_SLOT_REACH = 12  # an effect sits beside its number, within this many times the number's size
PAGE_LINES_MAX = 600  # lines of sheet_text per page (a dense carton proof holds some 500 short ones)
LINE_MAX = 400  # characters of one line of sheet_text
GAP_RE = re.compile(r"[ \t]{3,}")  # a run of spaces inside a string sets columns apart
CHECKLIST_SOURCE = ("https://proofscene.com/guides/what-should-a-print-proof-sheet-contain/?ref=" + REF)
# What a print proof sheet carries, from Proofscene's guide (read 2026-12-02):
# https://proofscene.com/guides/what-should-a-print-proof-sheet-contain/
# Each item is a question to answer from sheet_text, quoting the line that answers it; the check answers none.
CHECKLIST = [
    {"item": "job identity",
     "ask": "Which lines give the job number, the customer, the job title, the proof version and the date issued, "
            "and who prepared it?"},
    {"item": "artwork",
     "ask": "Does the sheet show every printed surface at true proportion: front and back, every panel of a carton, "
            "sleeve or folder, every version, the bleed and trim, and an assembled view of a three-dimensional "
            "product?"},
    {"item": "dieline",
     "ask": "Is the dieline or keyline shown in a distinct non-printing colour and labelled as such?"},
    {"item": "specification",
     "ask": "Which lines give the finished size, the flat size of folded or die-cut work, the substrate, the printed "
            "sides (for example 4/1), the quantity and the print process?"},
    {"item": "colour and ink",
     "ask": "Which lines name the colour build: the process colours, each spot colour by its Pantone reference, and "
            "any special ink?"},
    {"item": "finishing",
     "ask": "Which lines give the finishing and where it goes: lamination or coating and its sides, spot UV, foil, "
            "embossing or debossing, die cutting, creasing or perforation, and any special construction?"},
    {"item": "sign-off",
     "ask": "Is there a sign-off block to fill in: the approver's name and role, the company, the date, the proof "
            "version approved, and the options approved, approved with changes or new proof required?"},
]

# no-break and thin spaces read as spaces, and soft or non-breaking hyphens as hyphens, so "PS‑2610" is a job number
NORMALISE = {0xA0: " ", 0x2007: " ", 0x2009: " ", 0x202F: " ", 0x2002: " ", 0x2003: " ", 0xAD: "-", 0x2010: "-",
             0x2011: "-", 0x2012: "-", 0x2212: "-", 0xFEFF: None, 0x00: None}


def tidy(text):
    """A string's words with single spaces, and a run of three or more spaces kept as a column gap."""
    return "   ".join(" ".join(part.split()) for part in GAP_RE.split(text.translate(NORMALISE)) if part.strip())


def layout_rows(runs):
    """A page's text as rows in reading order (top to bottom, upright text first), each row a list of cells
    (start, end, size, text) from left to right: strings on one baseline side by side are one cell, joined as words
    where they touch, and a gap wider than the font size starts the next cell."""
    groups = {}
    for x0, y0, x1, y1, size, ux, uy, text in runs:
        key = (round(ux, 2), round(uy, 2))
        groups.setdefault(key, []).append((-x0 * uy + y0 * ux, x0 * ux + y0 * uy, x1 * ux + y1 * uy, size, text))
    rows = []
    for key in sorted(groups, key=lambda k: (k != (1.0, 0.0), k)):
        for block in column_blocks(groups[key]):
            lines, ref = [], None
            for item in sorted(block, key=lambda r: (-r[0], r[1])):
                if ref is not None and abs(ref[0] - item[0]) <= 0.5 * max(ref[3], item[3]):
                    lines[-1].append(item)
                else:
                    lines.append([item])
                    ref = item
            lined = []
            for line in lines:
                base = line[0][0]
                line.sort(key=lambda r: r[1])
                parts, end = [], None  # the strings of each cell: a gap wider than the font size starts the next
                for across, a0, a1, size, text in line:
                    if not tidy(text):
                        continue
                    if end is None or a0 - end > size:
                        parts.append([])
                        end = a1
                    parts[-1].append((a0 - end if parts[-1] else 0.0, a0, a1, size, text))
                    end = max(end, a1)
                cells = [join_cell(part) for part in parts]
                if cells:
                    lined.append((base, cells))
            rows.extend(labels_with_values(lined))
    return rows


# a page with little text: fewer than 3 lines or 40 letters, among 20 kB of path data (some 500 segments)
LITTLE_LINES, LITTLE_LETTERS, LITTLE_DRAWN = 3, 40, 20000
IMAGE_SHARE = 0.5  # an image over at least half the page counts as much drawing (a flattened, raster proof)


def pages_have(numbers, verb="have"):
    """"Page 2 has", "Pages 2, 3 have" (verb: have, hold, show)."""
    one = {"have": "has", "hold": "holds", "show": "shows"}[verb]
    return "Page%s %s %s" % ("s" if len(numbers) > 1 else "", ", ".join(str(n) for n in numbers),
                             verb if len(numbers) > 1 else one)


LABEL_MAX = 32  # characters: a label is a word or three ("Metallic edge foil"), not a line of text


def is_label(text):
    """A short run of words, mostly letters: "Edge color" is a label, a line of small print or "27.2x17.5mm" is not."""
    return len(text) <= LABEL_MAX and 2 * sum(ch.isalpha() for ch in text) >= len(text)


def labels_with_values(lined):
    """A block's rows, each label set small over its value read with it: a row of small labels directly over a row of
    larger values, each value in its label's column (from the label's start to the next label's, or for the last
    label to just past its end, a colour swatch before it or not: "Edge color   Metallic edge foil" over "White   No")
    gives a row per label ("Edge color   White", "Metallic edge foil   No"). A label is a short run of words, and a
    value is no label itself: a line of small print, a dimension or a heading ending in ":" is not paired. A table's
    header over rows that go on alike stays a header. The words are the sheet's; only the reading order changes."""
    out, i = [], 0
    while i < len(lined):
        if i + 1 < len(lined):
            (y0, top), (y1, low) = lined[i], lined[i + 1]
            body = i + 2 < len(lined) and len(lined[i + 2][1]) == len(low) and all(  # the next row goes on like it
                abs(a[0] - b[0]) <= 0.5 * b[2] and abs(a[2] - b[2]) <= 0.1 * b[2] for a, b in zip(lined[i + 2][1], low))
            if not body and len(top) == len(low) and abs(y0 - y1) <= 3 * max(c[2] for c in top) and all(
                    is_label(a[3]) and not b[3].endswith(":") and a[2] < 0.9 * b[2] and a[0] - 0.5 * a[2] <= b[0] <
                    (top[k + 1][0] if k + 1 < len(top) else a[1] + 3 * a[2]) for k, (a, b) in enumerate(zip(top, low))):
                out.extend([a, b] for a, b in zip(top, low))
                i += 2
                continue
        out.append(lined[i][1])
        i += 1
    return out


GUTTER_EM, GUTTER_MIN = 3.0, 24.0  # a gutter between columns: three times the text size, and at least 24 pt
COLUMN_ROWS_MIN, GUTTERS_TRIED = 4, 8
# baselines in line across a gutter: within half the text size (as the strings of one line are), and exactly (a
# table's rows); a column beside another lines up with it only by chance, few exactly
ALIGNED_TO, ALIGNED_MAX = 0.5, 0.4
EXACT_TO, EXACT_MAX = 0.05, 0.2


def column_blocks(items, depth=0):
    """A page's strings (in one direction) split into the columns it is set in, left to right: at a gutter no string
    crosses from top to bottom, when both sides hold several lines and few of their baselines line up. Lines that do
    line up across a gutter are a table's rows ("Material:   350gsm") and stay rows; a side panel beside the artwork
    (a kit's "Material" over "Cherry wood") reads as its own block, each label over its value. Two sides with as many
    lines each, starting together and drifting steadily apart (labels and values set as two frames whose leading
    differs), are a table too: each value is read on its own label's line."""
    live = [it for it in items if tidy(it[4])]
    if len(live) < 2 * COLUMN_ROWS_MIN or depth > 8:
        return [items]
    sizes = sorted(it[3] for it in live)
    size = sizes[len(sizes) // 2]
    spans = sorted((it[1], it[2]) for it in live)
    gutters, reach = [], spans[0][1]
    for s0, s1 in spans[1:]:
        if s0 - reach >= max(GUTTER_MIN, GUTTER_EM * size):
            gutters.append((s0 - reach, (reach + s0) / 2))
        reach = max(reach, s1)
    tol, exact_tol = ALIGNED_TO * size, EXACT_TO * size
    for _, cut in sorted(gutters, reverse=True)[:GUTTERS_TRIED]:  # the widest first
        a = sorted({round(it[0], 1) for it in live if it[1] < cut})
        b = sorted({round(it[0], 1) for it in live if it[1] >= cut})
        drift = [y - z for y, z in zip(b, a)]
        if (len(a) == len(b) >= 3 and abs(drift[-1]) <= tol and max(abs(d) for d in drift) > tol and
                (all(x <= y + exact_tol for x, y in zip(drift, drift[1:])) or
                 all(x + exact_tol >= y for x, y in zip(drift, drift[1:])))):
            # labels and values set as two frames whose leading differs: as many lines each, starting together and
            # drifting steadily apart; each value is set on its own label's baseline, the n-th with the n-th
            onto = dict(zip(b, a))
            return column_blocks([(onto.get(round(it[0], 1), it[0]),) + tuple(it[1:]) if it[1] >= cut else it
                                  for it in items], depth + 1)
        if min(len(a), len(b)) < COLUMN_ROWS_MIN:
            continue
        small, big = (a, b) if len(a) <= len(b) else (b, a)
        aligned = exact = 0
        for y in small:
            k = bisect.bisect_left(big, y - tol)
            aligned += k < len(big) and big[k] <= y + tol
            k = bisect.bisect_left(big, y - exact_tol)
            exact += k < len(big) and big[k] <= y + exact_tol
        if aligned <= ALIGNED_MAX * len(small) and exact <= EXACT_MAX * len(small):
            return (column_blocks([it for it in items if it[1] < cut], depth + 1) +
                    column_blocks([it for it in items if it[1] >= cut], depth + 1))
    return [items]


def join_cell(pieces):
    """One cell's strings joined into its words: a gap wider than the word gap, or a space set inside a string ("with "
    then "vanish"), separates words, and a gap after a label's colon does too ("Material:" then "350gsm"). Letters set
    one by one with an even tracking gap (a letter-spaced heading) read as their words: only a gap clearly wider than
    the tracking separates them."""
    size = sorted(p[3] for p in pieces)[len(pieces) // 2]
    gaps = sorted(p[0] for p in pieces[1:])
    word_gap = 0.15 * size
    singles = sum(1 for p in pieces if len(tidy(p[4])) == 1)
    if len(pieces) >= 4 and singles * 4 >= len(pieces) * 3 and gaps and gaps[len(gaps) // 2] > word_gap:
        tracking = gaps[len(gaps) // 2]
        word_gap = max(2 * tracking, tracking + 0.2 * size)
    text, spaced, last = "", False, 0.0
    for gap, a0, a1, s, raw in pieces:
        piece = tidy(raw)
        if text:
            # a string set back over the one before by more than either's size (a small word laid across a large logo)
            # is a word of its own; less than that is a font's widths running long
            apart = (gap > word_gap or gap < -max(s, last) or spaced or raw[:1].isspace()
                     or (text.endswith(":") and gap > 0.05 * s))
            text += (" " if apart else "") + piece
        else:
            text = piece
        spaced, last = raw[-1:].isspace(), s
    return (pieces[0][1], max(p[2] for p in pieces), pieces[0][3], text)


def is_kit_page(rows):
    """A Proofscene Proof Kit sheet: its four headings and (nearly) all of its legend on the page."""
    cells = set(c[3].lower() for row in rows for c in row)
    return all(h in cells for h in PROOF_KIT_HEADINGS) and \
        sum(1 for item in PROOF_KIT_LEGEND if item in cells) >= len(PROOF_KIT_LEGEND) - 2


def kit_layout(rows, page):
    """A Proof Kit page read as the kit lays it out: the effects it uses (each numbered line, F1 to F8 on the front and
    B1 to B8 on the back, with the effect written beside it), its rows without the kit's legend, and the legend (every
    effect the kit offers, used or not: a key, not the sheet's own effects). An effect written beside a numbered line
    stays in its row whatever its name."""
    found, beside_slot = [], set()
    for r, row in enumerate(rows):
        for i, (a0, a1, size, text) in enumerate(row[:-1]):
            beside = row[i + 1]
            if KIT_SLOT_RE.match(text) and beside[0] - a1 <= KIT_SLOT_REACH * size:
                found.append({"line": text, "side": "front" if text[0] == "F" else "back", "effect": beside[3],
                              "page": page})
                beside_slot.add((r, i + 1))
    legend, kept = [], []
    for r, row in enumerate(rows):
        # the legend's items stand two or more to a row; one alone is a value of the sheet's ("Silver foil")
        named = {i for i, cell in enumerate(row) if cell[3].lower() in PROOF_KIT_LEGEND and (r, i) not in beside_slot}
        own = []
        for i, cell in enumerate(row):
            if i in named and len(named) >= 2:
                if cell[3] not in legend:
                    legend.append(cell[3])
            else:
                own.append(cell)
        if own:
            kept.append(own)
    return found, kept, legend


class JobRanker(object):
    """The job number candidates of a file, page by page in reading order, each with its rank and tier. First rank,
    what v1.0.1 read (and the very token it read a fragment of): a Proof Kit sheet's own Proof value (tier 0), a job
    label (1), a proof label (2), a reference, order, PO or ticket label (3), a bare job code set with hyphens (4), on
    the page's lines and under a form field's name, tooltip or the label printed before its box. Second rank, what
    the next reader adds, which is the job only when no first-rank candidate is on the sheet: a docket, job bag,
    Auftrag, commande, pedido or ordine label and the rest it adds, a labelled value v1.0.1 read nothing of (one it took
    for a date, "Job No.: HH–24187" whose "HH" was too short for it), a table's job column, a heading over a form box,
    a bare code joined by an en or em dash that v1.0.1 read nothing of. Last, a
    proof round (a number of three digits or fewer under a proof label). A Job, Order, PO, Ticket or Ref label's value
    (or a new job or order label's) is the job whatever it is, but a real calendar date. A proof label's value or a bare
    code is set aside only on words on the sheet: a non-job label right before it (Chip, IC, Material, FSC, a date,
    version or tax label, a die's or stock's Ref, an invoice's or delivery note's label in label form or before its
    letters, an item label in label form; in the next cell only when the label is one), an FSC licence code, a named
    chip model, a version mark (a
    proof label's R123 too), a real calendar date, a month date, a postal code inside an address; and a code joined by
    a dash that v1.0.1 read nothing of when it is a word joined to a year. Each rank's tier keeps its first JOBS_MAX
    values, so what a file can send of them is small whatever it holds."""

    def __init__(self):
        self.found = {}
        self.numbers = False  # (a labelled number other than a candidate is on the sheet)

    def keep(self, rank, tier, value):
        """Whether value is new to its rank and tier, which has room for it (it is then kept)."""
        found = self.found.setdefault((rank, tier), [])
        if len(found) >= JOBS_MAX or value in found:
            return False
        found.append(value)
        return True

    def add(self, page, lines, kit=False, made=0, above=None, printed=None):
        """The new candidates in one page's lines: [tier, page, k, value, line, rank] each, k the line's place. kit: the
        page is a Proof Kit sheet, whose side panel's Proof value is the job. made: how many of the lines, at the end,
        the check made up (a table's job column read as label and value, a form box under each label printed for it):
        what they give ranks second. above: the line over each (by default the one before it in lines). printed: the
        lines the page prints as they are, no form value among them (by default all): a job label v1.0.1 did not know
        that names a number ranks first there, right after v1.0.1's Job label."""
        new, mine = [], len(lines) - made
        if kit:
            for k, line in enumerate(lines[:mine]):
                m = KIT_PROOF_RE.match(line)
                if m and re.search(r"\d", m.group(1)) and not is_date(m.group(1)) and self.keep(FIRST, 0, m.group(1)):
                    new.append([0, page, k, m.group(1), line, FIRST])
        spans = {}
        for k, line in enumerate(lines):
            old = None
            for m in label_matches(line):
                word = re.sub(r"[ .-]", "", m.group(1).lower())
                label = label_kind(word)
                tier = JOB_TIERS.get(label, 3)
                value = job_value(m.group(2))
                if len(value) < 3 or not re.search(r"\d", value) or is_date(value):
                    continue
                if label.startswith("r") and NOT_JOB_WORD_RE.search(line[:m.start(1)]):
                    continue  # ("Chip Ref:", "Material Ref:": the chip's or material's reference, no Ref label)
                if word == "docket" and OTHER_DOCUMENT_BEFORE_RE.search(line[:m.start(1)]):
                    continue  # ("Delivery  docket", "Despatch Docket No.", "previous docket no.": another document's)
                if label == "proof":  # (a Job, Order, PO, Ticket or Ref label's value is the job whatever it is)
                    if k not in spans:
                        spans[k] = not_job_spans(line)
                    if CHIP_MODEL_RE.fullmatch(value) or VERSION_RE.match(value) or within_spans(m.span(2), spans[k]):
                        spans[k].append(m.span(2))  # (and no bare code either: "Proof No.: R482" is a version)
                        continue  # (a chip model, a version mark, a value after a non-job label)
                if old is None:  # (where v1.0.1's labels read a value on this line, with their tiers)
                    old = {v.start(2): V101_TIERS.get(v.group(1).lower(), 3) for v in V101_LABEL_RE.finditer(line)
                           if v101_label(v)} if k < mine else {}
                new_job = tier == 1 and word != "job"  # (a job label v1.0.1 did not know)
                cell = new_job or word == "job" and V101_FORM_RE.match(line, m.start(1)) is None
                if cell and not at_cell_start(line, m.start(1)):  # (a customer's, a sentence's: no job label)
                    if m.start(2) not in old:
                        if not self.numbers:  # (but a labelled number all the same: a proof round is then no job)
                            self.numbers = True
                            new.append([CONTEXT_TIER, page, k, "", line, LAST])
                        continue
                    cell = False  # (but what v1.0.1 read there it reads: "Your Works Order No." is an Order No.)
                promote = (cell and k < mine and (printed is None or line in printed) and not any(
                    w in word for w in WEAK_JOB_WORDS) and NUMBER_WORD_RE.search(line[max(0, m.start(1) - 6):m.start(2)])
                    and not QUANTITY_AFTER_RE.match(line, m.start(2) + len(value)))
                rank = FIRST if m.start(2) in old else SECOND
                if rank == FIRST:
                    tier = old[m.start(2)]
                    if promote and new_job and tier == 3:  # ("Works Order No.", "Job Ticket No.": v1.0.1 read their
                        tier = NEW_JOB_TIER  # Order or Ticket label; a job label of the shop's ranks with the new ones)
                elif promote:
                    rank, tier = FIRST, NEW_JOB_TIER  # (a job label v1.0.1 did not know, naming a number, printed with
                    # its value: "Docket No.", "Auftrags-Nr.", "Job Bag No.", "Job-Nr."; after v1.0.1's own Job label)
                if tier == 2 and value.isdigit() and len(value) <= 3:
                    tier, rank = ROUND_TIER, LAST
                if self.keep(rank, tier, value):
                    new.append([tier, page, k, value, line, rank])
        if not self.numbers:  # (a labelled number that is no candidate: a proof round is then no job)
            for k, line in enumerate(lines):
                if k not in spans:
                    spans[k] = not_job_spans(line)
                known = [m.span() for m in label_matches(line)]
                for m in LABELLED_NUMBER_RE.finditer(line):
                    token = line[m.start(1):].split(" ")[0].rstrip(".,;")
                    if not (within_spans(m.span(), known) or within_spans(m.span(1), spans[k]) or is_date(token)):
                        self.numbers = True
                        new.append([CONTEXT_TIER, page, k, "", line, LAST])
                        break
                if self.numbers:
                    break
        for k, line in enumerate(lines):
            if all(len(self.found.get((rank, CODE_TIER), ())) >= JOBS_MAX for rank in (FIRST, SECOND)):
                break  # (both ranks' bare codes are full: no code a later line holds is kept)
            old, pos = None, 0
            while True:
                m = JOB_CODE_RE.search(line, pos)
                if not m:
                    break
                pos = m.end()
                start = m.start(1) + code_start(m.group(1))  # (a word joined by another dash is no part of it)
                token = line[start:m.end(1)]
                value = job_value(token)
                if re.match(r"[–—][A-Z][A-Z0-9-]*\d", token[len(value):]):
                    pos = start + len(value) + 1  # (a code of its own after the job number's dash is read too)
                second = self.found.get((SECOND, CODE_TIER), ())
                if value in self.found.get((FIRST, CODE_TIER), ()) and (value in second or len(second) >= JOBS_MAX):
                    continue  # (kept already at both ranks, or the second is full: no reading of it adds anything)
                if (not re.search(r"[A-Z]", value) or not re.search(r"\d{3}", value) or is_date(value)
                        or (VERSION_MARK_RE.match(value) and not NAME_AFTER_RE.match(line, start + len(value)))
                        or CHIP_MODEL_RE.fullmatch(value)
                        or (MONTH_DATE_RE.match(value) and re.search(r"\d{1,2}[-–—]$", line[:start]))
                        or is_postal(line, start, start + len(value),
                                     above[k] if above is not None else lines[k - 1] if k else None)):
                    continue
                if k not in spans:
                    spans[k] = not_job_spans(line)
                if within_spans((start, m.end(1)), spans[k]):
                    continue
                if old is None:  # (where v1.0.1 read a bare code on this line)
                    old = [v.span(1) for v in V101_CODE_RE.finditer(line) if v101_code(v.group(1))] if k < mine else []
                rank = FIRST if any(start <= a and b <= m.end(1) for a, b in old) else SECOND
                if rank == SECOND and WORD_YEAR_RE.fullmatch(value):
                    continue  # (a word joined to a year by a dash: "SUMMER FEST–2026")
                if self.keep(rank, CODE_TIER, value):
                    new.append([CODE_TIER, page, k, value, line, rank])
        return new


def v101_label(m):
    """Whether v1.0.1 took this label match of V101_LABEL_RE as a candidate."""
    value = m.group(2).rstrip(".,;:")
    return (bool(re.search(r"\d", value)) and not V101_DATE_RE.match(value)
            and not (m.group(1).lower() == "proof" and value.isdigit() and len(value) <= 3))


def v101_code(value):
    """Whether v1.0.1 took this bare code of V101_CODE_RE as a candidate."""
    value = value.rstrip(".,;:")
    return bool(re.search(r"[A-Z]", value) and re.search(r"\d{3}", value)) and not V101_DATE_RE.match(value)


BOX_MARK = "\u2610"  # (where a form box stands on a line the check searches: a label's value is its box)


def unmarked(line):
    """A searched line as the sheet shows it: no form box's mark."""
    if BOX_MARK not in line:
        return line
    return "   ".join(c for c in (cell.replace(BOX_MARK, "").strip() for cell in GAP_RE.split(line)) if c)


def longest_digits(value):
    """A value's longest run of digits ("24187" in "INV–24187")."""
    runs = re.findall(r"\d+", value)
    return max(runs, key=len) if runs else ""


def best_jobs(candidates):
    """The job number and the other references, ranked: rank, then tier (an invoice's bare code, INV, after a code of
    its rank and tier that holds the same digits: "INV–24187" gives way to "HH–24187"), then page, then place on the
    page; with the line and page the first is on (as the sheet shows it, no form box's mark). What the next reader
    adds (second rank) is the job only when nothing v1.0.1 read (first rank) is on the sheet. A proof round is the
    job only on a sheet with no other number under a label of any kind: else the round is listed among the references
    and where is None (no job number, no link code)."""
    jobs, where = [], None
    candidates = [list(c[:6]) + [FIRST] * (6 - len(c)) for c in candidates]  # (one without its rank ranks first)
    codes = {(c[5], longest_digits(c[3])) for c in candidates
             if c[0] == CODE_TIER and not INVOICE_CODE_RE.match(c[3])}  # (the codes an invoice's code gives way to)
    ranked = sorted((c for c in candidates if c[0] < CONTEXT_TIER),
                    key=lambda c: (c[5], c[0], c[0] == CODE_TIER and bool(INVOICE_CODE_RE.match(c[3]))
                                   and (c[5], longest_digits(c[3])) in codes, c[1], c[2]))
    if ranked and ranked[0][5] == LAST and any(c[0] == CONTEXT_TIER for c in candidates):
        return [c[3] for c in ranked if c[3]][:JOBS_MAX], None
    for tier, page, k, value, line, _ in ranked:
        if value not in jobs:
            jobs.append(value)
            if where is None:
                where = {"line": unmarked(line), "page": page}
            if len(jobs) >= JOBS_MAX:
                break
    return jobs, where


def job_numbers(lines):
    """The job number candidates in [(page, line)] (each page's lines in reading order), ranked as best_jobs does."""
    ranker, pages = JobRanker(), {}
    for page, line in lines:
        pages.setdefault(page, []).append(line)
    candidates = []
    for page, page_lines in pages.items():
        candidates.extend(ranker.add(page, page_lines))
    return best_jobs(candidates)


def slug_for(job):
    if SLUG_RE.match(job):
        return job
    s = re.sub(r"[^A-Za-z0-9_-]+", "-", job).strip("-_")
    return s[:60] if s and SLUG_RE.match(s[:60]) else None


# ---------------------------------------------------------------- the report

def stream_key(value, depth=0):
    """What a page's contents or resources are (the objects they point to, an inline dictionary by what it holds), so
    pages that show the same contents with the same resources are read once."""
    if isinstance(value, Ref):
        return ("ref",) + tuple(value)
    if depth < 6 and isinstance(value, dict):
        return ("dict",) + tuple(sorted((str(k), stream_key(v, depth + 1)) for k, v in value.items()))
    if depth < 6 and isinstance(value, list):
        return ("list",) + tuple(stream_key(v, depth + 1) for v in value)
    if value is None or isinstance(value, (str, bytes, int, float)):
        return ("value", type(value).__name__, value)
    return ("object", id(value))


def total(lines):
    return sum(len(line) for line in lines)


FIELDS_MAX = 200  # form fields read on one page
# PDFDocEncoding where it is not Latin-1 (PDF 32000, annex D): 0x18 to 0x1F accents, 0x80 to 0xA0 punctuation, the
# ligatures and the euro sign; 0x7F, 0x9F and 0xAD are no characters
PDFDOC = dict(zip(range(0x18, 0x20), (0x2D8, 0x2C7, 0x2C6, 0x2D9, 0x2DD, 0x2DB, 0x2DA, 0x2DC)))
PDFDOC.update(zip(range(0x80, 0xA1), (0x2022, 0x2020, 0x2021, 0x2026, 0x2014, 0x2013, 0x192, 0x2044, 0x2039, 0x203A,
                                      0x2212, 0x2030, 0x201E, 0x201C, 0x201D, 0x2018, 0x2019, 0x201A, 0x2122, 0xFB01,
                                      0xFB02, 0x141, 0x152, 0x160, 0x178, 0x17D, 0x131, 0x142, 0x153, 0x161, 0x17E,
                                      None, 0x20AC)))
PDFDOC.update({0x7F: None, 0xAD: None})
FIELD_HIDDEN = 2 | 32  # a widget's /F flags Hidden and NoView: not shown on the page
FIELD_PASSWORD = 1 << 13  # a text field's /Ff flag Password (bit 14): what is typed is not shown
# the names a form tool gives a field unasked (Acrobat's Text1, "Text Field 3", "undefined_2", LibreOffice's "Text Box
# 1"), which name nothing: such a field is listed under the label printed over or before its box
GENERIC_FIELD_RE = re.compile(r"(?i)(?:text|text field|text box|textbox|field|fill|check box|checkbox|dropdown|"
                              r"combo box|list box|choice|untitled|undefined)[ ._-]*\d*(?:\.\d+)*$")


def text_string(value):
    """A PDF text string as text: UTF-16BE after its byte order mark, UTF-8 after its mark, else PDFDocEncoding."""
    if not isinstance(value, bytes):
        return None
    if value[:2] == b"\xfe\xff":
        return value[2:].decode("utf-16-be", "replace")
    if value[:3] == b"\xef\xbb\xbf":
        return value[3:].decode("utf-8", "replace")
    return value.decode("latin-1").translate(PDFDOC)


def number(value):
    """Whether a resolved PDF value is a number (a null, a missing object or a boolean is not)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def flag(doc, value):
    """An integer of flags (a field's /F or /Ff), 0 when it is missing or not a number."""
    value = doc.get(value)
    return int(value) if number(value) else 0


PRIVATE_WALK_MAX = 100000  # field nodes walked down from the AcroForm (past it no form value is read at all)


def private_fields(doc):
    """The fields a Password flag keeps private, found walking down from the AcroForm's /Fields: a node with the flag
    (/Ff bit 14, whatever the field's type) and every node under it by /Kids, as their object numbers; None when the
    walk cannot end within PRIVATE_WALK_MAX nodes (then no form value is read). Cached on the document."""
    if hasattr(doc, "_private_fields"):
        return doc._private_fields
    private, seen, count = set(), set(), 0
    root = doc.get(doc.trailer.get("Root"))
    form = doc.get(root.get("AcroForm")) if isinstance(root, dict) else None
    top = doc.get(form.get("Fields")) if isinstance(form, dict) else None
    stack = [(ref, False, 0) for ref in top] if isinstance(top, list) else []
    while stack:
        ref, secret, depth = stack.pop()
        count += 1
        if count > PRIVATE_WALK_MAX:
            private = None
            break
        num = ref.num if isinstance(ref, Ref) else None
        if num is not None and (num, secret) in seen:
            continue
        if num is not None:
            seen.add((num, secret))
        node = doc.get(ref)
        if not isinstance(node, dict) or depth > 64:
            continue
        secret = secret or bool(flag(doc, node.get("Ff")) & FIELD_PASSWORD)
        if secret and num is not None:
            private.add(num)
        kids = doc.get(node.get("Kids"))
        if isinstance(kids, list):
            stack.extend((kid, secret, depth + 1) for kid in kids)
    doc._private_fields = private
    return private


def form_fields(doc, page, blanks=None):
    """The values typed into a page's text and choice fields (AcroForm widgets in its /Annots; the field's type,
    value, names and flags may be its parent's), hidden fields and password fields left out: [(rect, alternate name,
    name, value, the name it is listed under)], at most FIELDS_MAX. blanks: a list the boxes left blank are added to
    (their rects). Private: a widget flagged Hidden or NoView, and a field with a Password flag on it or on anything
    above it, by its /Parent chain or by the /Kids of a field above it (private_fields), whatever its type."""
    out = []
    annots = doc.get(page.get("Annots"))
    if not isinstance(annots, list):
        return out
    private = private_fields(doc)
    if private is None:  # (a field tree too large to walk whole: no value is read, so none can leak)
        return out
    for ref in annots[:4 * FIELDS_MAX]:
        if isinstance(ref, Ref) and ref.num in private:
            continue
        widget = doc.get(ref)
        if not isinstance(widget, dict) or widget.get("Subtype") != "Widget":
            continue
        if flag(doc, widget.get("F")) & FIELD_HIDDEN:  # (a hidden field, or one not shown on screen)
            continue
        kind, value, alt, name, shown, secret, node = None, None, None, None, None, False, widget
        for _ in range(16):  # (the field's own keys, then its parents')
            if not isinstance(node, dict):
                break
            kind = kind or doc.get(node.get("FT"))
            if value is None and "V" in node:
                value = doc.get(node.get("V"))
            alt = alt or text_string(doc.get(node.get("TU")))
            name = name or text_string(doc.get(node.get("T")))
            # (the name v1.0.3 listed it under: the nearest node's tooltip or name, the field's own before a parent's)
            shown = shown or text_string(doc.get(node.get("TU"))) or text_string(doc.get(node.get("T")))
            secret = secret or bool(flag(doc, node.get("Ff")) & FIELD_PASSWORD)  # (on the field or any parent)
            node = doc.get(node.get("Parent"))
        if isinstance(node, dict):  # (a tree deeper than the walk: a Password flag may lie above)
            continue
        if kind not in ("Tx", "Ch") or secret:  # (a Password flag keeps any field private, a choice field too)
            continue
        if isinstance(value, list):  # (a choice field with several chosen)
            value = next((v for v in (doc.get(x) for x in value) if isinstance(v, bytes)), None)
        text = " ".join((text_string(value) or "").split())[:LINE_MAX]  # (decoded as the PDF encodes it, no more)
        box = rect(doc, widget.get("Rect"))
        if text and box:  # (searched under its names with "_" read as a space; listed under v1.0.3's name)
            out.append((box, " ".join((alt or "").split())[:LINE_MAX],
                        " ".join((name or "").replace("_", " ").split())[:LINE_MAX], text,
                        " ".join((shown or "").split())[:LINE_MAX]))
        elif box and blanks is not None and len(blanks) < FIELDS_MAX:
            blanks.append(box)
        if len(out) >= FIELDS_MAX:
            break
    return out


LABEL_WINDOW = 400  # strings looked at for one field's printed label (a label is a few words near its box)
LABEL_LINES = 8  # baselines read before one field's box, the nearest its value (a label is a line or three)
LABEL_WORK_MAX = 4000  # strings a page's label search looks at in all (its boxes' windows); past it, a box is listed
# under its own names (a form has tens of boxes with a few words each; 200 boxes beside 400 strings a page is no form)
LABELS_SEARCHED = 3  # printed labels a box's value is searched under (its own first), and on one page, LABEL_LINES_MAX
LABEL_LINES_MAX = 100  # (past it, a box is searched under its own names: the page is read at the cost of its boxes)


def label_index(runs):
    """A page's upright strings by baseline, for printed_label."""
    upright = sorted((r for r in runs if abs(r[5] - 1.0) < 0.01 and abs(r[6]) < 0.01 and tidy(r[7])),
                     key=lambda r: r[1])
    return [r[1] for r in upright], upright


def printed_label(box, index, others=()):
    """The label a form field's box is listed under (printed_labels' first)."""
    labels = printed_labels(box, index, others)
    return labels[0] if labels else ""


def value_base(box):
    """The baseline a form field's value is set on in its box (as field_run sets it)."""
    x0, y0, x1, y1 = box
    size = max(4.0, min(12.0, 0.7 * (y1 - y0)))
    return y0 + max(0.0, (y1 - y0 - size) / 2)


# (a field whose name or tooltip, or a box whose own label printed before it on its row, is one of these holds no job:
# Chip, IC, Material, FSC, a tax ID, an item, SKU or article; a heading over a column of boxes never sets one apart)
NOT_JOB_FIELD_RE = re.compile(r"(?i)(?:chip|ic|material|fsc|vat|ust|tva|iva|btw|mwst|moms|uid|tax|cif|nif|nie|nipc|"
                              r"item|sku|article|artikel)\b")
# (a VAT, tax, chip or material label on its row sets apart any box but a job's; an item or FSC label only a box a form
# tool named on its own, "Text1", with no tooltip)
STRONG_FIELD_RE = re.compile(r"(?i)(?:chip|ic|material|vat|ust|tva|iva|btw|mwst|moms|uid|tax|cif|nif|nie|nipc)\b")
# a field named or described as a job, order, PO, ticket or reference ("JobNo", "Order No", "PO", "customerPO", a
# tooltip "Job reference"), or a box whose own label holds such a word anywhere ("Item / Job No.:", "Article / Order
# No.:"): its value is the job, whatever else is printed near its box
FIELD_JOB_RE = re.compile(r"(?:\b|(?<=[a-z])(?=[A-Z]))(?i:job|order|ticket|docket|auftrag|commande|pedido|ordine|"
                          r"ref(?:erence)?\b)|(?:\b|(?<=[a-z]))PO(?![a-z])|\bpo\b|\bP\.O\.")
# a column heading over a box that names its job number ("Job number", "Job ref", "Order No.", or "Job", "Order",
# "PO", "Ticket" alone): it is the box's label, before a row's label to its left ("Item 1:", "Front:")
JOB_NUMBER_LABEL_RE = re.compile(r"(?i)\b(?:job|order|proof|ref(?:erence)?|po|ticket)\s*(?:no\b|nr\b|number\b|#|id\b|"
                                 r"ref(?:erence)?\b)|^(?:job|order|po|ticket)\b\W*$")


def printed_labels(box, index, others=()):
    """The labels printed for a form field's box (printed_label_parts' first)."""
    return printed_label_parts(box, index, others)[0]


def caption_of(other, run, top):
    """Whether a line of text over a box whose top is at top is the caption printed under the other box: the other box
    stands over it, its width over the text, and its bottom nearer the text's top than this box's top is to the text's
    baseline (a form that prints each box's caption under it: "Customer" under the first box, over the second)."""
    gap = other[1] - (run[1] + 0.75 * run[4])
    return other[0] < run[2] and run[0] < other[2] and run[1] < other[1] and 0 <= gap < run[1] - top


def printed_label_parts(box, index, others=(), bases=None):
    """The labels printed for a form field's box, the one it is listed under first; the one set over the box and the
    one before it on its row ("", none): the words set just before the box
    on its line (a label set on two lines before it, "Job" over "number:", reads as one), and the words on the nearest
    line over the box that start within it (from a little before its left edge). The label before the box is its own,
    unless the one over it is a job number label (a job, order, proof, reference, PO or ticket number, No., Nr., # or
    ID) and the one before is none (a grid's column "Job number" over the box, its row's "Front:" before it; an "Order
    form" heading over a box is no label for it). Lines before the box read as one label only when the upper ones end
    in no colon ("Job" over "number:"); else each line is a label of its own, the first ending in a colon first ("Job
    No.:" over a hint "(see order)" or another language's "Auftrags-Nr.:"). On a dense form whose boxes are taller than
    its rows, a line before the box nearer another box's value (others: the page's other boxes; bases: their values'
    baselines, value_base's, in the same order) is that box's label.
    A label is a few words, mostly letters."""
    keys, upright = index
    x0, y0, x1, y1 = box
    lo, hi = bisect.bisect_left(keys, y0 - 12), bisect.bisect_right(keys, y1 + 40)
    if hi - lo > LABEL_WINDOW:
        return [], "", ""
    near = upright[lo:hi]
    over = [r for r in near if y1 - 0.2 * r[4] <= r[1] <= y1 + 2.5 * r[4] and x0 - r[4] <= r[0] < x1
            and not any(caption_of(b, r, y1) for b in others if b != box)]
    before = [r for r in near if y0 - 0.3 * r[4] <= r[1] <= y1 and r[2] <= x0 + 0.5 * r[4] and x0 - r[2] <= 8 * r[4]]
    mine = value_base(box)
    below = above = None  # (the nearest other values under and over this box's, of the boxes its width overlaps)
    for b, base in zip(others, bases if bases is not None else (value_base(b) for b in others)):
        if b[0] < x1 and x0 < b[2] and b != box:
            if base < mine and (below is None or base > below):
                below = base
            elif base > mine and (above is None or base < above):
                above = base

    def nearer_mine(r):  # (no other box's value is nearer this line than this box's: none nearer than those two)
        d = abs(r[1] - mine)
        return (below is None or d <= abs(r[1] - below)) and (above is None or d <= abs(r[1] - above))
    before = [r for r in before if nearer_mine(r)]
    over_label = before_label = ""
    if over:
        low = min(over, key=lambda r: r[1])
        over_label = words_label(sorted((r for r in over if abs(r[1] - low[1]) <= 0.5 * low[4]), key=lambda r: r[0]))
    if before:
        baselines = []  # (each baseline before the box, top to bottom)
        for r in sorted(before, key=lambda r: -r[1]):
            if not baselines or abs(baselines[-1][0] - r[1]) > 0.5 * r[4]:
                baselines.append((r[1], r[4]))
        if len(baselines) > LABEL_LINES:  # (the work's bound: the lines nearest the box's value)
            keep = set(sorted(range(len(baselines)), key=lambda i: abs(baselines[i][0] - mine))[:LABEL_LINES])
            baselines = [b for i, b in enumerate(baselines) if i in keep]
        lines = []  # (the words on each that run up to the box)
        for base, size in baselines:
            i = bisect.bisect_left(keys, base - 0.5 * size, lo, hi)
            j = bisect.bisect_right(keys, base + 0.5 * size, lo, hi)
            line = sorted((q for q in upright[i:j] if q[2] <= x0 + 0.5 * q[4]), key=lambda q: q[0])
            k = len(line) - 1
            while k > 0 and line[k][0] - line[k - 1][2] <= line[k][4]:
                k -= 1
            lines.append((base, size, line[k:]))
        texts = [words_label(words) for _, _, words in lines]
        if (1 < len(lines) <= 3 and all(a[0] - b[0] <= 1.6 * a[1] for a, b in zip(lines, lines[1:])) and all(texts)
                and not any(t.endswith(":") for t in texts[:-1]) and is_label(" ".join(texts).rstrip(":"))):
            before_labels = [" ".join(texts)]
        else:  # (one label a line: the first ending in a colon, else the one ending nearest the box, then the rest)
            ending = max(range(len(lines)), key=lambda i: max(r[2] for r in lines[i][2]))
            first = next((i for i, t in enumerate(texts) if t.endswith(":")), ending)
            before_labels = [texts[first]] + [t for i, t in enumerate(texts) if i != first]
        before_labels = [t for t in before_labels if t]
        before_label = before_labels[0] if before_labels else ""
    else:
        before_labels = []
    if over_label and before_label and JOB_NUMBER_LABEL_RE.search(over_label) and \
            not JOB_NUMBER_LABEL_RE.search(before_label):
        return [over_label] + before_labels, over_label, before_label
    return (before_labels + [over_label] if over_label else before_labels), over_label, before_label


def words_label(words):
    """Strings on one line, left to right, joined into their words if they read as a label ("Job number"), else ""."""
    pieces, end = [], None
    for r in words:
        pieces.append((r[0] - end if end is not None else 0.0, r[0], r[2], r[4], r[7]))
        end = r[2] if end is None else max(end, r[2])
    label = join_cell(pieces)[3] if pieces else ""
    return label if label and is_label(label.rstrip(":")) else ""


def field_name(field, label):
    """The name a field is listed under: v1.0.3's (the nearest tooltip or name, the field's own before a parent's, as
    the PDF writes it), unless that is one a form tool gives unasked (Text1, undefined_2), then the label printed for
    it."""
    shown = field[4] if len(field) > 4 else field[1] or field[2]
    if shown and not GENERIC_FIELD_RE.match(shown):
        return shown
    return label or shown


def field_run(field):
    """A form field's value as a run of text where its widget stands, so it reads beside the label printed there."""
    (x0, y0, x1, y1), _, _, text = field[:4]
    size = max(4.0, min(12.0, 0.7 * (y1 - y0)))
    base = value_base(field[0])
    # (set apart as a word of its own: text printed up to the box's edge never runs into the value typed in it)
    shown = " " + text  # (a word of its own; the run is as wide as its text, half its size a character, as runs are
    return (x0 + 2, base, x0 + 2 + 0.5 * size * len(text), base, size, 1.0, 0.0, shown)  # laid out: a wider run
    # reached the next box of a table row, and the header over that box no longer named it, review 118)


def box_mark(box):
    """Where a form box with no value on the line stands (a blank box, or one set apart): a mark of its own, so the
    label printed before it reads as the box's, never as the label of what is printed beyond the box."""
    size = max(4.0, min(12.0, 0.7 * (box[3] - box[1])))
    base = value_base(box)
    return (box[0] + 2, base, box[0] + 2 + 0.5 * size * len(" " + BOX_MARK), base, size, 1.0, 0.0, " " + BOX_MARK)


def name_words(name):
    """A field's name as its words: "customerPO" is "customer PO", "PurchaseOrderNo" "Purchase Order No"."""
    return re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", name)


LISTED_DROP = {0x00: None, 0xFEFF: None}  # (a NUL or a second byte-order mark a PDF writes into a value: never shown)


def field_line(name, text):
    """A form field as a line of sheet_text: its name as the label, then its value."""
    if not name:
        return text
    return "%s %s" % (name, text) if name.endswith(":") else "%s: %s" % (name, text)


def row_lines(runs):
    """Runs laid out as rows, each row a line (as sheet_text writes them), at most PAGE_LINES_MAX."""
    return ["   ".join(c[3] for c in row)[:LINE_MAX] for row in layout_rows(runs)][:PAGE_LINES_MAX] if runs else []


def within(lines, room):
    """The first lines whose characters fit in room."""
    out = []
    for line in lines:
        room -= len(line)
        if room < 0:
            break
        out.append(line)
    return out


def read_file(path, emit=None):
    """Read a proof PDF. Returns (report, code) at once for a file the check stops at the door (over READ_MAX,
    encrypted pages), or (None, (head, records, end)): the file's facts, one record per page, and how the reading
    ended. emit(record) is called with each as it is read: the worker streams them to the parent process, which builds
    the report from what arrived if the reading is stopped part way."""
    emit = emit or (lambda record: None)
    size = os.path.getsize(path)
    if size == 0:
        raise ValueError("the file is empty")
    if size > READ_MAX:
        return {"file": path.replace(os.sep, "/"), "bytes": size, "fits_upload": False,
                "message": "The PDF is %.0f MB; the Proofscene API takes up to 32 MB. Flatten or downsample its largest "
                           "images and save it again." % (size / 1048576.0)}, 8
    with open(path, "rb") as fh:
        data = fh.read(size + 1)  # the file's own size: read(READ_MAX) would set aside 128 MB for a small file
    if b"%PDF-" not in data[:1024]:
        raise ValueError("not a PDF (no %PDF- header)")
    doc = Document(data)
    try:
        pages = doc.pages()
    except PDFError:
        if "Encrypt" in doc.trailer:
            return {"file": path.replace(os.sep, "/"), "bytes": len(data), "encrypted": True, "error": "encrypted",
                    "message": "The PDF is encrypted, so its pages could not be read here. Save it without a password, "
                               "then check it again."}, 3
        raise
    head = {"file": path.replace(os.sep, "/"), "bytes": len(data), "pdf_version": doc.version,
            "fits_upload": len(data) <= UPLOAD_MAX, "encrypted": "Encrypt" in doc.trailer, "pages": len(pages)}
    if doc.rebuilt:
        head["repaired"] = True
    emit({"t": "head", "head": head})
    fonts, seen_fonts, records = [], set(), []
    reader = TextReader(doc)
    read_once = {}  # pages that show the same contents with the same resources read the same: read once
    keys = {}

    def resource_key(value):
        """A page's fonts or forms: the object they are when they are one, an inline dictionary by what it holds
        (worked out once for each dictionary, however many pages share it)."""
        if isinstance(value, Ref):
            return ("ref",) + tuple(value)
        value = doc.get(value)
        if id(value) not in keys:
            keys[id(value)] = (value, stream_key(value))  # (the value is kept, so its id stays its own)
        return keys[id(value)][1]

    truncated = False
    sent = 0  # characters of lines, artifacts and legends sent for the file (EMIT_MAX)
    ranker = JobRanker()
    for i, page in enumerate(pages, 1):
        try:
            info = describe_page(doc, page, i)
        except (PDFError, ValueError, TypeError, IndexError) as e:
            info = {"page": i, "error": str(e)}
        known = len(fonts)
        try:
            collect_fonts(doc, page.get("Resources"), fonts, seen_fonts)
        except (PDFError, ValueError, TypeError, IndexError, RecursionError):
            pass
        record = {"page": i, "info": info, "fonts": fonts[known:]}
        if head["encrypted"]:
            records.append(record)
            emit({"t": "page", "record": record})
            continue
        # a stream shared by several pages is read once for the fonts and forms it can use (all the reader takes from
        # Resources), whether each page has its own Resources dictionary or not
        res = doc.get(page.get("Resources"))
        res = res if isinstance(res, dict) else {}
        key = (stream_key(page.get("Contents")), resource_key(res.get("Font")), resource_key(res.get("XObject")),
               stream_key(page.get("Annots")))
        if key in read_once:  # the same contents and resources as an earlier page: the same text, sent once
            first, kit, flag, unread, empty = read_once[key]
            entry = {"page": i, "lines": []} if empty else {"page": i, "same_as": first}
            record.update({"entry": entry, "kit": kit, "flag": flag, "unreadable": unread})
            records.append(record)
            emit({"t": "page", "record": record})
            continue
        if reader.file_left <= 0 or doc.work > WORK_MAX or sent >= EMIT_MAX:  # the file's text or work limit is
            truncated = True                                                     # reached: the rest are not read
            record["entry"] = {"page": i, "lines": [], "not_read": True}
            records.append(record)
            emit({"t": "page", "record": record})
            continue
        size_mm = info.get("size_mm") if isinstance(info, dict) else None
        area = (size_mm[0] / PT_MM) * (size_mm[1] / PT_MM) if size_mm else None
        try:
            reader.page(page.get("Contents"), page.get("Resources"), area)
        except (PDFError, ValueError, TypeError, IndexError, RecursionError, OverflowError):
            pass
        runs, art_runs = reader.runs, reader.artifacts
        reader.runs, reader.artifacts = [], []  # (dropped with this page, before the next is read)
        fields, blanks = [], []
        try:
            fields = form_fields(doc, page, blanks)
        except (PDFError, ValueError, TypeError, IndexError, RecursionError):
            pass
        index = label_index(runs + art_runs) if fields else ([], [])
        field_lines, field_search, field_made, field_runs, marks = [], [], [], [], [box_mark(b) for b in blanks]
        boxes = [f[0] for f in fields]
        # (the labels of each box: one search a box's place, the sparsest windows first, within the page's budget; a
        # window past LABEL_WINDOW is not searched and costs nothing)
        bases, places, found, work = [value_base(b) for b in boxes], {}, {}, 0
        for b in boxes:
            if tuple(b) not in places:
                places[tuple(b)] = (bisect.bisect_right(index[0], b[3] + 40) - bisect.bisect_left(index[0], b[1] - 12), b)
        for place, (size, b) in sorted(places.items(), key=lambda p: p[1][0]):
            work += size if size <= LABEL_WINDOW else 0
            found[place] = printed_label_parts(b, index, boxes, bases) if work <= LABEL_WORK_MAX else ([], "", "")
        parts = [found[tuple(f[0])] for f in fields]
        searched, label_lines = set(), 0
        for f, (labels, over, before) in zip(fields, parts):  # (listed under one name; searched under its name and
            # tooltip and each label printed for it). Words over the box are its label only when they hold no digit
            # (no printed value) and head no column (the next box down has a label of its own), or name a job.
            (x0, y0, x1, _), under = f[0], None
            for g, (labels_g, _, _) in zip(fields, parts):
                below = g is not f and g[0][0] < x1 and x0 < g[0][2] and g[0][3] <= y0
                if below and (under is None or g[0][3] > under[0][3]):
                    under = (g[0], labels_g)
            over_ok = bool(over) and not re.search(r"\d", over) and (
                under is None or bool(under[1]) or bool(JOB_NUMBER_LABEL_RE.search(over)))
            listed = [n for n in labels if n != over or over_ok]
            # (listed without the NULs and byte-order marks a PDF may write into a name or value; the job search below
            # reads the field as it did, as tidy() drops them too)
            field_lines.append(field_line(field_name(f, listed[0] if listed else ""), f[3]).translate(LISTED_DROP))
            own = [n for n in (f[1], f[2]) if n and not GENERIC_FIELD_RE.match(n)]
            job_named = any(FIELD_JOB_RE.search(n) for n in own + [before])
            job_heading = bool(over_ok and JOB_NUMBER_LABEL_RE.search(over))  # (a job column's heading over the box)
            if not (job_named or job_heading) and (any(NOT_JOB_FIELD_RE.match(n) for n in own) or bool(
                    before) and (STRONG_FIELD_RE.match(before) or not own and NOT_JOB_FIELD_RE.match(before))):
                marks.append(box_mark(f[0]))  # (its label's value is the box: what stands beyond it is read)
                continue  # (a field named Chip, IC, Material, FSC, VAT or Item, or a box labelled so on its row: no job)
            field_runs.append(field_run(f))
            for n in own:  # (a job field's one-word name, "customerPO", "PurchaseOrderNo", read as its words, second)
                words = name_words(n)
                if words != n and FIELD_JOB_RE.search(n) and field_line(words, f[3]) not in field_search + field_made:
                    field_made.append(field_line(words, f[3]))
            # (its name, tooltip and the labels printed before its box rank as v1.0.1's reading of a row; a heading
            # over the box, a column's, ranks second unless the field is named or described as a job, order or PO)
            labels = [n for n in listed if job_named or n != over][:LABELS_SEARCHED]
            more = labels[1:] if label_lines < LABEL_LINES_MAX else []  # (a box's name, tooltip and first label
            for n in [n for n in (f[1], f[2]) if n] + labels[:1] + more:  # always; its others while they last)
                if field_line(n, f[3]) not in searched:
                    searched.add(field_line(n, f[3]))
                    v = V101_LABEL_RE.match(field_line(n, f[3]).lstrip()) or V101_LABEL_RE.search(field_line(n, f[3]))
                    other = v is not None and v.group(1).lower() not in ("job", "proof")
                    if other and n != (f[4] if len(f) > 4 else n):  # (a PO, order, ref or ticket label that
                        if field_line(n, f[3]) not in field_made:  # v1.0.3 never read for this box ranks second)
                            field_made.append(field_line(n, f[3]))
                    else:
                        field_search.append(field_line(n, f[3]))
                    label_lines += n in more
            if over_ok and not job_named and field_line(over, f[3]) not in field_search + field_made:
                field_made.append(field_line(over, f[3]))
        del index
        headers = header_lines(runs + art_runs)
        rows = layout_rows(runs)
        arts = ["   ".join(c[3] for c in row)[:LINE_MAX] for row in layout_rows(art_runs)][:PAGE_LINES_MAX]
        kit = is_kit_page(rows)
        page_effects, legend = [], []
        if kit:  # the kit's legend is set aside: a key to every effect the kit offers, not the sheet's own
            page_effects, rows, legend = kit_layout(rows, i)
        text, chars, cut = [], 0, reader.full or reader.font_capped
        room = min(TEXT_MAX, EMIT_MAX - sent)
        for row in rows:
            line = "   ".join(c[3] for c in row)
            if len(line) > LINE_MAX:
                line, cut = line[:LINE_MAX - 3] + "...", True
            if len(text) >= PAGE_LINES_MAX or chars + len(line) > room:
                cut = True
                break
            text.append(line)
            chars += len(line)
        sent += chars
        letters = sum(ch.isalpha() for line in text for ch in line)
        # a page that paints (or shows glyphs that read as nothing) and holds no text: its words are outlines, an
        # image or a font with no map to its letters; one with a line or two among much drawing (an image over
        # most of the page counts as much drawing), most of them. Artifacts are left out of this measure only.
        blank = not text and bool(reader.drew or reader.unread or arts)
        little = (bool(text) and (len(text) < LITTLE_LINES or letters < LITTLE_LETTERS)
                  and reader.drawn >= LITTLE_DRAWN)
        # the job number is looked for as the page reads: a header marked as an artifact (Acrobat's Header & Footer,
        # a tagged Word or LibreOffice export) above all of the page's own text first; then the page's text, its
        # artifacts and its form fields laid out together, so each stands where it is (a header under the page's
        # title, an InDesign parent page's labels beside the page's values, a field beside its printed label); then
        # the page's own lines, its artifacts and its fields each on their own, so that every line sheet_text shows
        # is searched however many rows the page and its artifacts make together
        # (then, ranked second, the lines the check makes up: a table's job column, a form box under its printed labels)
        # (a form box with no value there, blank or set apart, stands on its line as a mark: a label's value is its box)
        search, printed = text, None
        if art_runs or field_runs or marks:
            top = max((max(r[1], r[3]) for r in runs), default=None)
            above = [r for r in art_runs if top is None or min(r[1], r[3]) > top]
            search = (row_lines(above) + row_lines(runs + art_runs + field_runs + marks) + text + row_lines(art_runs)
                      + field_search)
            if fields:  # (the lines the page prints as they are: a job label v1.0.1 did not know ranks with its own
                printed = set(text) | set(row_lines(art_runs))  # there, not on a line with a form's value)
        del runs, art_runs
        made = headers + field_made
        # (each line searched once with the line over it: the same line under the same line gives nothing new, so a
        # page that repeats its lines in its layouts is searched at the cost of its distinct lines)
        every, lines, above, seen = search + made, [], [], set()
        for n, line in enumerate(every):
            over = every[n - 1] if n else None
            if n < len(search):
                if (line, over) in seen:
                    continue
                seen.add((line, over))
            lines.append(line)
            above.append(over)
        jobs = ranker.add(i, lines, kit, len(made), above, printed)
        arts = within(arts, EMIT_MAX - sent)
        legend = within(legend, EMIT_MAX - sent - total(arts))
        shown_fields = within(field_lines, EMIT_MAX - sent - total(arts) - total(legend))
        sent += total(arts) + total(legend) + total(shown_fields)
        flag = None if cut else "blank" if blank else "little" if little else None
        read_once[key] = (i, kit, flag, bool(blank and reader.unread), not (text or arts or legend or shown_fields))
        entry = {"page": i, "lines": text}
        if legend:
            entry["kit_legend"] = legend
        if arts:
            entry["artifacts"] = arts  # a watermark, header or footer the PDF marks as no part of the page's content
        if shown_fields:
            entry["fields"] = shown_fields  # the values typed into the page's form fields, each with its field's name
        if cut:
            entry["truncated"] = truncated = True
        record.update({"entry": entry, "jobs": jobs, "kit": kit, "effects": [dict(e, page=i) for e in page_effects],
                       "flag": flag, "unreadable": bool(blank and reader.unread)})
        records.append(record)
        emit({"t": "page", "record": record})
    end = {"truncated": truncated, "stopped": doc.stopped, "capped": doc.capped}
    emit({"t": "end", "end": end})
    return None, (head, records, end)


STOPPED_BY = {
    "time": "The check stopped reading at its time limit (%g seconds)",
    "memory": "The check stopped reading at its memory limit (%g MB)",
    "output": "The check stopped reading at its report size limit (%g MB)",
    "crash": "The check stopped reading part way",
    "report": "The check could not hold all of this file's text",
}


def assemble(path, head, records, end, lost=None):
    """The report from the file's facts and its pages' records. lost is why the reading stopped short when the worker
    process was stopped ("time", "memory" or "crash", with the limit): the pages whose records did not arrive are then
    listed as not read, and a job number already read is kept."""
    report = dict(head)
    received = {r["page"]: r for r in records}
    infos, fonts, sheet_text = [], [], []
    lines, candidates, effects, kit_pages, no_text, few, unreadable, not_read = [], [], [], [], [], [], [], []
    truncated = bool(end.get("truncated"))
    file_spent = False  # the file's text or work limit was reached: pages past it were not read
    for i in range(1, head["pages"] + 1):
        record = received.get(i)
        if record is None:  # (the worker was stopped before this page)
            not_read.append(i)
            sheet_text.append({"page": i, "lines": [], "not_read": True})
            continue
        infos.append(record["info"])
        fonts.extend(record.get("fonts", []))  # (each font object once: the reader lists it on the first page using it)
        entry = record.get("entry")
        if entry is None:  # (an encrypted file's page: its text is not read)
            continue
        sheet_text.append(entry)
        if entry.get("not_read"):
            not_read.append(i)
            file_spent = True
            continue
        truncated = truncated or bool(entry.get("truncated"))
        if record.get("flag") == "blank":
            no_text.append(i)
            if record.get("unreadable"):
                unreadable.append(i)
        elif record.get("flag") == "little":
            few.append(i)
        lines.extend((i, line) for line in entry.get("lines", []))
        candidates.extend(record.get("jobs", []))
        if record.get("kit"):
            kit_pages.append(i)
            effects.extend(record.get("effects", []))
    sizes, shown = [], {}
    for k, info in enumerate(infos):
        same = json.dumps({key: v for key, v in info.items() if key != "page"}, sort_keys=True)
        if k >= SIZES_FULL and same in shown:  # (a long file: a page like an earlier one is named, not repeated)
            sizes.append({"page": info.get("page"), "same_as": shown[same]})
        else:
            shown.setdefault(same, info.get("page"))
            sizes.append(info)
    report["page_sizes"] = sizes

    # front and back from the page sizes: artwork pages of one size in pairs (a proof sheet shows both on itself)
    artwork = [p for p in infos if p.get("kind") == "artwork"]
    faces = {}
    if len(artwork) >= 2 and len(artwork) == len(infos):
        pairs, single = [], []
        i = 0
        while i < len(infos):
            if i + 1 < len(infos) and all(abs(a - b) <= SIZE_TOLERANCE for a, b in
                                          zip(infos[i]["size_mm"], infos[i + 1]["size_mm"])):
                pairs.append([infos[i]["page"], infos[i + 1]["page"]])
                i += 2
            else:
                single.append(infos[i]["page"])
                i += 1
        faces["pairs"] = pairs
        if single:
            faces["single_pages"] = single
        faces["layout"] = "one page per side"
    elif len(artwork) == 1 and len(infos) == 1:
        faces["layout"] = "one artwork page (a single printed side)"
    else:
        faces["layout"] = "proof sheet pages (the sheet shows its sides itself: read sheet_text)"
    report["faces"] = faces

    report["fonts"] = fonts
    not_embedded = sorted({f["name"] for f in fonts if not f["embedded"]})
    # (all embedded only when every page's fonts were read: a worker stopped part way leaves pages unread)
    report["fonts_embedded"] = None if len(infos) < head["pages"] and not not_embedded else not not_embedded
    if not_embedded:
        report["fonts_not_embedded"] = not_embedded

    report["text_found"] = any(re.search(r"\w", line) for _, line in lines)
    said = []
    if no_text:
        report["pages_without_text"] = no_text
        said.append(("No page has a text layer" if len(no_text) == head["pages"] else "%s no text layer" % pages_have(
            no_text)) + ": its words are drawn as outlines or an image")
    if few:
        report["pages_with_little_text"] = few
        said.append("%s only a line or two of text among much drawing: %s other words may well be outlines or an image"
                    % (pages_have(few, "hold"), "their" if len(few) > 1 else "its"))
    if said:
        report["text_note"] = ("; ".join(said) + ", so the checklist cannot be answered from sheet_text there. Look at "
                               "the pages themselves (open the PDF, or a picture of it), or ask the person to confirm "
                               "each checklist item: nothing is missing just because sheet_text is empty or lacks it."
                               + (" (%s text in a font whose letters cannot be read as text.)" % pages_have(
                                   unreadable, "show") if unreadable else ""))
    sheet = {}
    # the job number: each page's candidates in reading order (artifacts where they stand), ranked by their label
    jobs, where = best_jobs(candidates)
    if jobs and where is None:  # (a proof round on a sheet with another labelled number: no job number)
        sheet["other_references"] = jobs[:5]
    elif jobs:
        sheet["job_number"] = jobs[0]
        sheet["job_number_line"] = where
        if len(jobs) > 1:
            sheet["other_references"] = jobs[1:6]
        slug = slug_for(jobs[0])
        if slug:
            sheet["link_code"] = slug
    if kit_pages:
        sheet["proof_kit"] = True
        sheet["kit_effects"] = effects
    report["sheet"] = sheet
    report["sheet_text"] = sheet_text
    if not_read:
        report["pages_not_read"] = not_read
    if truncated or end.get("stopped") or end.get("capped") or lost:
        report["sheet_text_truncated"] = True
        if lost:
            why = STOPPED_BY[lost[0]] % lost[1:] if len(lost) > 1 else STOPPED_BY[lost[0]]
        elif end.get("stopped") == "time":
            why = "The check stopped reading after %d seconds" % WALL_MAX
        elif end.get("capped") and not file_spent:
            why = "Parts of this file are larger than one check reads"
        else:
            why = "The check read as much of this file as one check may"
        report["sheet_text_note"] = (why + ": text past the cut on a page marked truncated, and every page marked "
                                           "not_read, was not read. Look at those pages before calling a block "
                                           "missing.")
    report["checklist_source"] = CHECKLIST_SOURCE
    report["checklist"] = CHECKLIST

    # to_fix: what is wrong with the file itself, each a fact read from the PDF
    to_fix = []
    if not report["fits_upload"]:
        to_fix.append("Bring the file under 32 MB (flatten or downsample the largest images): the Proofscene API takes "
                      "up to 32 MB.")
    if not_embedded:
        to_fix.append("Embed these fonts, or turn the text into outlines, so the lettering in 3D matches the print: %s."
                      % ", ".join(not_embedded))
    if report["encrypted"]:
        to_fix.append("The PDF is encrypted, so its text was not read here. Save it without a password.")
    for p in infos:
        if p.get("kind") == "artwork" and not p.get("bleed"):
            to_fix.append("Page %d is the trim size with no bleed: extend the background 3 mm past the trim on every "
                          "side." % p["page"])
    report["to_fix"] = to_fix
    # uploadable: Proofscene takes the file as it is (a PDF of 32 MB or less, not locked)
    report["uploadable"] = report["fits_upload"] and not report["encrypted"]
    # a complete argument list: this Python, the API script beside this one, then the subcommand
    client = os.path.abspath(proofscene_proof.__file__)
    send = [sys.executable or "python3", client, "send", "--file", path, "--publish"]
    if sheet.get("link_code"):
        send += ["--slug", sheet["link_code"]]
    report["next"] = {
        "with_key": send,
        "with_key_shell": shell_line(send),
        "without_key": "https://proofscene.com/how-it-works/?ref=" + REF,
        "demo": "https://proofscene.com/demo/?ref=" + REF,
    }
    # the facts first, then the questions and the sheet's text (the longest part), so a reader cut short keeps the facts
    for key in ("checklist_source", "checklist", "sheet_text_truncated", "sheet_text_note", "sheet_text"):
        if key in report:
            report[key] = report.pop(key)
    return report, 8 if not report["fits_upload"] else 0


def check(path):
    """The whole check in this process (as the worker reads, without a process around it)."""
    early, read = read_file(path)
    if early is not None:
        return early
    return assemble(path, *read)


def check_here(path):
    """The check in this process, where no worker can start (an embedded Python, a sandbox that refuses new
    processes): a file it cannot read gives exit 3 and an "unreadable" report, as the worker's does."""
    try:
        return check(path)
    except MemoryError:
        return unreadable_report(path, "it needs more memory than the check was given"), 3
    except (PDFError, IndexError, TypeError, KeyError, RecursionError, zlib.error) as e:
        return unreadable_report(path, e), 3


REPORT_ERRORS = (MemoryError, KeyError, TypeError, ValueError, AttributeError, IndexError)


def report_from(path, head, records, end, lost=None):
    """The report, whatever happens while it is built: if the records cannot be used whole (memory runs out, or a
    record is not as the worker writes them), the pages' facts and job number without their text, then the file's
    facts alone; the report says so."""
    try:
        return assemble(path, head, records, end, lost)
    except REPORT_ERRORS:
        pass
    try:
        bare = []
        for r in records:
            r = {k: r[k] for k in ("page", "info", "fonts", "jobs", "kit", "effects", "flag", "unreadable") if k in r}
            r["entry"] = {"page": r.get("page"), "lines": [], "truncated": True}
            bare.append(r)
        return assemble(path, head, bare, {}, ("report",))
    except REPORT_ERRORS:
        pass
    try:
        return assemble(path, head, [], {}, ("report",))
    except REPORT_ERRORS:
        return unreadable_report(path, "the report could not be built"), 3


# ---------------------------------------------------------------- the worker: the reading under the system's limits

TIME_LIMIT = 20.0  # seconds the worker may read for; the in-process clock (WALL_MAX) stops it first, gracefully
MEMORY_LIMIT_MB = 1024  # memory the worker may hold


OUTPUT_MAX = 16 * 1024 * 1024  # bytes the parent reads from its worker (a report carries a few MB at most)


FETCH_SECONDS = 120.0  # how long the parent waits for its read of the file before it starts the worker regardless


def fetch_first(path):
    """Read the file once before the worker's clock starts: a file on a cloud or network drive is fetched then, not in
    the worker's time. The read runs in a thread the parent waits for at most FETCH_SECONDS, so a drive that stalls
    cannot hold the check."""
    def read():
        try:
            with open(path, "rb") as fh:
                left = READ_MAX + 1
                while left > 0:
                    chunk = fh.read(min(left, 1 << 20))
                    if not chunk:
                        break
                    left -= len(chunk)
        except OSError:
            pass

    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    reader.join(FETCH_SECONDS)


def parse_record(raw):
    """One line from the worker as a record, or None when it is not one the parent can use."""
    try:
        r = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(r, dict):
        return None
    t = r.get("t")
    if t == "head":
        ok = isinstance(r.get("head"), dict) and isinstance(r["head"].get("pages"), int)
    elif t == "page":
        rec = r.get("record")
        ok = isinstance(rec, dict) and isinstance(rec.get("page"), int) and isinstance(rec.get("info"), dict)
    elif t == "end":
        ok = isinstance(r.get("end"), dict)
    elif t == "result":
        ok = isinstance(r.get("report"), dict) and isinstance(r.get("code"), int)
    else:
        ok = t in ("refused", "memory")
    return r if ok else None


def unreadable_report(path, why):
    return {"file": path.replace(os.sep, "/"), "error": "unreadable",
            "message": "The PDF could not be read (%s). Save it again from the design program, then check it again."
                       % why}


def worker(path, megabytes=MEMORY_LIMIT_MB):
    """The worker's side: read the file, writing each record as a line of JSON as soon as it is read. It starts once
    the parent has put it inside its limits (a line on stdin). On macOS it holds itself to `megabytes` (PEAK_LIMIT)."""
    global PEAK_LIMIT
    if sys.platform == "darwin":
        PEAK_LIMIT = megabytes * 1024 * 1024
    sys.stdin.buffer.readline()
    out = sys.stdout.buffer

    def emit(record):
        out.write(json.dumps(record).encode("utf-8") + b"\n")
        out.flush()

    try:
        early, read = read_file(path, emit)
        if early is not None:
            emit({"t": "result", "report": early[0], "code": early[1]})
    except ValueError as e:
        emit({"t": "refused", "message": str(e)})
    except MemoryError:
        emit({"t": "memory"})
    except (PDFError, IndexError, TypeError, KeyError, RecursionError, zlib.error) as e:
        emit({"t": "result", "report": unreadable_report(path, e), "code": 3})
    return 0


def limit_memory(proc, megabytes):
    """Hold the worker to `megabytes` of memory. Windows: a job object it is put in (the process limit, and the job
    closed with the parent kills it); a handle is returned to keep. Elsewhere the limit is set as the worker starts
    (start_limited) or, on macOS, kept by the parent as it waits (wait_limited); this returns None."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    class Basic(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                    ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                    ("SchedulingClass", wintypes.DWORD)]

    class Counters(ctypes.Structure):
        _fields_ = [(name, ctypes.c_ulonglong) for name in ("r", "w", "o", "rb", "wb", "ob")]

    class Extended(ctypes.Structure):
        _fields_ = [("Basic", Basic), ("Io", Counters), ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                    ("PeakJobMemoryUsed", ctypes.c_size_t)]

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateJobObjectW.restype = wintypes.HANDLE
    k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    job = k32.CreateJobObjectW(None, None)
    if not job:
        return None
    info = Extended()
    info.Basic.LimitFlags = 0x100 | 0x2000  # JOB_OBJECT_LIMIT_PROCESS_MEMORY | JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    info.ProcessMemoryLimit = megabytes * 1024 * 1024
    if not k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)) or \
            not k32.AssignProcessToJobObject(job, int(proc._handle)):
        k32.CloseHandle(job)
        return None
    return job


def memory_cap(megabytes):
    """The hook a Linux worker runs as it starts, before any of its own code: its address space capped (RLIMIT_AS)."""
    def cap():
        try:
            import resource
            resource.setrlimit(resource.RLIMIT_AS, (megabytes * 1024 * 1024, megabytes * 1024 * 1024))
        except (ImportError, ValueError, OSError):
            pass  # (no limit could be set: the meter alone)
    return cap


WATCH_EVERY = 0.02  # seconds between the parent's looks at a macOS worker's memory


def footprint_reader():
    """macOS: a function giving a process's memory footprint in bytes (its phys_footprint, what Activity Monitor shows
    as its memory), read from libproc's proc_pid_rusage; None elsewhere, or where libproc cannot be read."""
    if sys.platform != "darwin":
        return None
    import ctypes
    try:
        try:
            lib = ctypes.CDLL("/usr/lib/libproc.dylib")
        except OSError:
            lib = ctypes.CDLL(None)
        rusage = lib.proc_pid_rusage
    except (OSError, AttributeError, TypeError):
        return None
    rusage.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
    rusage.restype = ctypes.c_int
    buf = (ctypes.c_uint64 * 64)()  # (rusage_info_v0 is 96 bytes; room to spare)

    def footprint(pid):
        # rusage_info_v0: a 16-byte uuid, then user and system time, idle and interrupt wakeups, pageins, wired size,
        # resident size and phys_footprint, each a uint64
        return int(buf[9]) if rusage(pid, 0, ctypes.byref(buf)) == 0 else 0
    return footprint


def wait_limited(proc, time_limit, megabytes):
    """Wait for the worker, at most time_limit seconds; on macOS, where the system sets it no memory limit (RLIMIT_AS
    is not enforced there), the parent watches its memory footprint and stops it past `megabytes`, as the system does
    on Linux and Windows. Returns None, or why it was stopped: ("time", the limit) or ("memory", the limit)."""
    watch = footprint_reader()
    if watch is None:
        try:
            proc.wait(timeout=time_limit)
            return None
        except subprocess.TimeoutExpired:
            return "time", time_limit
    deadline, limit = time.monotonic() + time_limit, megabytes * 1024 * 1024
    while True:
        try:
            proc.wait(timeout=WATCH_EVERY)
            return None
        except subprocess.TimeoutExpired:
            if time.monotonic() >= deadline:
                return "time", time_limit
            if watch(proc.pid) > limit:
                return "memory", megabytes


def start_limited(cmd, megabytes):
    """Start the worker. On Linux its address space is capped as it starts (RLIMIT_AS); on Windows it starts with no
    console window and the parent puts it in a job object (limit_memory) before it reads anything. On macOS and the
    BSDs no limit is set as it starts: RLIMIT_AS is not enforced on macOS, and a process there maps gigabytes of
    shared libraries (a limit near 1 GB could stop it starting). On macOS the worker stops its own reading once its
    peak memory passes the limit (PEAK_LIMIT, in charge) and the parent watches its footprint as a backstop
    (wait_limited); on the BSDs the in-process meter alone bounds memory."""
    windows = os.name == "nt"
    flags = 0x08000000 if windows else 0  # CREATE_NO_WINDOW
    hook = memory_cap(megabytes) if not windows and sys.platform.startswith("linux") else None
    return subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            creationflags=flags, preexec_fn=hook)


def check_limited(path, time_limit=TIME_LIMIT, megabytes=MEMORY_LIMIT_MB):
    """The check, read by a worker process held to `time_limit` seconds and `megabytes` of memory. The
    worker streams its records; if it is stopped (time, memory) or fails part way, the report is built from what
    arrived, says why it stopped and lists the pages not read. Returns (report, code), or raises ValueError for a file
    the check refuses (empty, not a PDF)."""
    if not sys.executable:  # (an embedded Python with no interpreter to start: the meter alone)
        return check_here(path)
    fetch_first(path)
    cmd = [sys.executable, "-I", "-B", os.path.abspath(__file__), "--worker", "--memory-limit", str(megabytes), "--",
           path]
    try:
        proc = start_limited(cmd, megabytes)
    except OSError:
        return check_here(path)
    job = limit_memory(proc, megabytes)
    try:
        proc.stdin.write(b"go\n")  # inside its limits: the worker may open the file
        proc.stdin.close()
    except OSError:
        pass
    records, errors, overflow = [], [], []

    def read_out():
        """The worker's records, at most OUTPUT_MAX bytes of them: past that the worker is stopped."""
        got = 0
        try:
            while True:
                raw = proc.stdout.readline(OUTPUT_MAX - got + 1)
                if not raw:
                    break
                got += len(raw)
                if got > OUTPUT_MAX:
                    overflow.append(got)
                    proc.kill()
                    break
                r = parse_record(raw)
                if r is not None:
                    records.append(r)
        except (MemoryError, OSError, ValueError):
            overflow.append(got)
            proc.kill()

    def read_err():
        for raw in proc.stderr:
            errors.append(raw.decode("utf-8", "replace"))
            del errors[:-40]

    threads = [threading.Thread(target=read_out, daemon=True), threading.Thread(target=read_err, daemon=True)]
    for t in threads:
        t.start()
    lost = None
    try:
        lost = wait_limited(proc, time_limit, megabytes)
        if lost is not None:
            proc.kill()
            proc.wait()
    finally:
        for t in threads:
            t.join(5)
        if job is not None:
            import ctypes
            ctypes.WinDLL("kernel32").CloseHandle(job)
    if overflow and lost is None:
        lost = ("output", OUTPUT_MAX / 1048576.0)
    kinds = [r.get("t") for r in records]
    for r in records:
        if r.get("t") == "refused":
            raise ValueError(r.get("message"))
        if r.get("t") == "result":
            return r["report"], r["code"]
    head = next((r["head"] for r in records if r.get("t") == "head"), None)
    pages = [r["record"] for r in records if r.get("t") == "page"]
    end = next((r["end"] for r in records if r.get("t") == "end"), None)
    if lost is None and end is None:  # the worker ended without finishing: out of memory, or a failure
        lost = ("memory", megabytes) if "memory" in kinds or any("MemoryError" in e for e in errors) else ("crash",)
    if head is None:
        if lost[0] == "time":
            return {"file": path.replace(os.sep, "/"), "error": "timeout",
                    "message": "The check ran out of time (%g seconds) before it read this PDF's structure. Check it "
                               "again: a file this slow to open may be very large, or still arriving from a network or "
                               "cloud drive." % time_limit}, 3
        why = {"memory": "its structure needs more than %g MB to read" % megabytes}.get(lost[0], "the reading failed")
        return unreadable_report(path, why), 3
    return report_from(path, head, pages, end or {}, lost)


def main(argv=None):
    p = argparse.ArgumentParser(prog="proof_preflight.py", description="Check a print proof PDF on this computer: page "
                                "sizes, bleed, product format, fonts, the job number, the sheet's text in reading order "
                                "and the checklist to read it against. No key and no network.", epilog=EPILOG,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", help="the proof PDF")
    p.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    # (the reading runs in a worker process held to a time and a memory limit; these are for tests)
    p.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--time-limit", type=float, default=TIME_LIMIT, help=argparse.SUPPRESS)
    p.add_argument("--memory-limit", type=int, default=MEMORY_LIMIT_MB, help=argparse.SUPPRESS)
    args = p.parse_args(argv)
    if args.worker:
        return worker(args.file, args.memory_limit)
    if not os.path.isfile(args.file):
        sys.stderr.write("proof_preflight.py: %s: file not found\n" % args.file)
        return 2
    try:
        report, code = check_limited(args.file, args.time_limit, args.memory_limit)
    except ValueError as e:
        sys.stderr.write("proof_preflight.py: %s: %s\n" % (args.file, e))
        return 2
    try:
        text = json.dumps(report, indent=2)
    except (MemoryError, TypeError, ValueError):
        text, code = json.dumps(unreadable_report(args.file, "the report was too large to write"), indent=2), 3
    sys.stdout.write(text + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
