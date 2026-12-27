#!/usr/bin/env python3
"""Size customer, partner or integration logos to equal visual weight for a "trusted by" logo wall.

Each logo is scaled by the square root of its aspect ratio, so a wide wordmark and a square mark take the same area:
width = height * sqrt(ratio) and height = height / sqrt(ratio), where `--height` is the size of a square logo.
Reads the true size of SVG (viewBox), PNG, JPG, GIF and WebP files from the files themselves, after checking that
each file is whole (a damaged or cut-off file is named and refused, never sized from a bare header).

Python 3.9+ standard library only. Reads local files only and makes no network requests. On Windows it runs Git
Bash's own cygpath and mount.exe to read --src-prefix as it was typed.
"""
import argparse
import glob
import html
import itertools
import json
import math
import operator
import os
import re
import shutil
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
import zlib

VERSION = "1.0.10"

EPILOG = """exit codes:
  0  the wall was printed
  1  unexpected error
  2  a file is missing, damaged or cut short, or its size could not be read (named in the message); or
     --src-prefix is a path on this computer (in Git Bash, a value that starts with / and is not under Git's own
     folder, or is under a folder Git Bash shows at two places, such as /bin and /usr/bin: put MSYS_NO_PATHCONV=1
     in front of the command)

examples:
  python3 logo_wall.py public/logos/*.svg --height 32 --format html
  python3 logo_wall.py public/logos/stripe.com.svg public/logos/shopify.com.png --format react --grayscale
"""


class SizeError(ValueError):
    pass


MAX_BYTES = 32 * 1024 * 1024
MAX_PNG_ROW_BYTES = 256 * 1024 * 1024
_PNG_DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
_PNG_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
_ADAM7 = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))
_JPEG_SOF = set(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}


# the space after DOCTYPE is one character, then the class (which holds spaces too) reads the rest once
_PLAIN_DOCTYPE_RE = re.compile(r"<!DOCTYPE\s[^\[\]<>]*>", re.I)


def svg_size(data):
    text = data.decode("utf-8-sig", errors="replace")
    # a DOCTYPE with no internal subset (Illustrator's and potrace's plain SVG line) is dropped; any other is refused
    text = _PLAIN_DOCTYPE_RE.sub("", text, count=1)
    if re.search(r"<!DOCTYPE|<!ENTITY", text, re.I):
        raise SizeError("the SVG has a DTD or entities")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        raise SizeError("the SVG does not parse: %s" % e)
    if not isinstance(root.tag, str) or root.tag.rsplit("}", 1)[-1] != "svg":
        raise SizeError("the file's root element is not <svg>")
    vb = root.attrib.get("viewBox")
    if vb:
        nums = [float(n) for n in re.split(r"[\s,]+", vb.strip()) if n]
        if len(nums) == 4 and nums[2] > 0 and nums[3] > 0:
            return nums[2], nums[3]
    w = re.match(r"^\s*([\d.]+)", root.attrib.get("width", "") or "")
    h = re.match(r"^\s*([\d.]+)", root.attrib.get("height", "") or "")
    if w and h and float(w.group(1)) > 0 and float(h.group(1)) > 0:
        return float(w.group(1)), float(h.group(1))
    raise SizeError("the SVG has no viewBox and no width and height")


def png_size(data):
    """Walk every chunk (the header first and valid, each chunk's length, name and checksum, a palette where needed,
    the image data in one run, the end chunk) and inflate the image data to exactly the rows the header promises."""
    pos, ihdr, idat, plte, closed, trns, palette = 8, None, [], False, False, None, None
    while True:
        if pos + 12 > len(data):
            raise SizeError("the PNG is cut short (no end chunk)")
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        if length > 0x7FFFFFFF or pos + 12 + length > len(data):
            raise SizeError("the PNG is cut short")
        body = data[pos + 8:pos + 8 + length]
        if not kind.isalpha() or (ihdr is None) != (kind == b"IHDR"):
            raise SizeError("the PNG is damaged (it must start with one IHDR header chunk)")
        if zlib.crc32(kind + body) & 0xFFFFFFFF != struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])[0]:
            raise SizeError("a PNG chunk is damaged (its checksum is wrong)")
        if kind == b"IHDR":
            if length != 13:
                raise SizeError("the PNG header chunk is not valid")
            ihdr = body
        elif kind == b"PLTE":
            plte, palette = True, body
        elif kind == b"tRNS":
            if not idat:  # decoders ignore transparency given after the image data
                trns = body
        elif kind == b"IDAT":
            if closed:
                raise SizeError("the PNG image data is split by other chunks")
            idat.append(body)
        elif kind == b"IEND":
            break
        elif not kind[0] & 0x20:
            raise SizeError("the PNG has a critical chunk no decoder knows")
        closed = closed or bool(idat) and kind != b"IDAT"
        pos += 12 + length
    width, height, depth, color, compression, filtering, interlace = struct.unpack(">IIBBBBB", ihdr)
    if (not (width and height) or depth not in _PNG_DEPTHS.get(color, ()) or compression or filtering or interlace > 1
            or (color == 3 and not plte)):
        raise SizeError("the PNG header is not valid")
    if not idat:
        raise SizeError("the PNG has no image data")
    bits = _PNG_CHANNELS[color] * depth
    total, starts = 0, []
    for x0, y0, dx, dy in (_ADAM7 if interlace else ((0, 0, 1, 1),)):
        pw, ph = (width - x0 + dx - 1) // dx, (height - y0 + dy - 1) // dy
        if pw and ph:
            starts.append((total, (pw * bits + 7) // 8, ph))
            total += ph * ((pw * bits + 7) // 8 + 1)
    if total > MAX_PNG_ROW_BYTES:
        raise SizeError("the PNG is too large to check")
    rows = (start + r * (stride + 1) for start, stride, ph in starts for r in range(ph))
    next_row = next(rows, None)
    d, got, pending = zlib.decompressobj(), 0, b"".join(idat)
    try:
        while True:
            piece = d.decompress(pending, 1 << 20)
            pending = d.unconsumed_tail
            while next_row is not None and next_row < got + len(piece):
                if piece[next_row - got] > 4:
                    raise SizeError("the PNG image data is damaged (row filter %d)" % piece[next_row - got])
                next_row = next(rows, None)
            got += len(piece)
            if got > total:
                break
            if not piece and (not pending or d.eof):
                break
    except zlib.error:
        raise SizeError("the PNG image data is damaged")
    if got != total or not d.eof or d.unused_data:
        raise SizeError("the PNG image data is damaged (it does not inflate to the size its header gives)")
    blank = _png_blank(b"".join(idat), width, height, depth, color, interlace, trns, palette)
    if blank:
        raise SizeError(blank)
    return float(width), float(height)


VISIBLE_ALPHA = 8            # a pixel shows when its alpha is at least this, of 255 (about 3 % opacity)
MIN_VISIBLE_SHARE = 0.0005   # of the pixels that must show: the rule the logo finder keeps


def _unfilter(ftype, line, prev):
    """One run of bytes (one channel, each byte filtered against the one before it) with its PNG filter undone."""
    n = len(line)
    if ftype == 0:
        return line
    if ftype == 2:  # Up: one big-integer addition, byte by byte
        low, high = int.from_bytes(b"\x7f" * n, "little"), int.from_bytes(b"\x80" * n, "little")
        x, y = int.from_bytes(line, "little"), int.from_bytes(prev, "little")
        return (((x & low) + (y & low)) ^ ((x ^ y) & high)).to_bytes(n, "little")
    if ftype == 1:  # Sub: running sums
        return bytes(map(operator.and_, itertools.accumulate(line), itertools.repeat(255)))
    out, a, c = bytearray(), 0, 0
    for x, b in zip(line, prev):
        if ftype == 3:
            a = (x + ((a + b) >> 1)) & 255
        else:
            pa = b - c if b > c else c - b
            pb = a - c if a > c else c - a
            pc = abs(a + b - c - c)
            a = (x + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
            c = b
        out.append(a)
    return bytes(out)


def _repeats(ftype, line, v):
    """Whether a filtered run of bytes decodes to the value v throughout when the run above it holds v throughout."""
    n = len(line)
    if ftype == 0:
        return line.count(v) == n
    if ftype in (2, 4):
        return line.count(0) == n
    return line[0] == (v if ftype == 1 else (v - (v >> 1)) & 255) and line.count(0, 1) == n - 1


def _png_blank(idat, width, height, depth, color, interlace, trns, palette):
    """None when at least MIN_VISIBLE_SHARE of a decoded PNG's pixels show (an alpha of VISIBLE_ALPHA or more, a
    palette entry that opaque, a color other than the see-through key), else the reason it is blank. Each byte position
    filters on its own, so only the channel that decides is read; a blank band is recognised at C speed."""
    if trns is not None and not (color == 0 and len(trns) == 2 or color == 2 and len(trns) == 6 or
                                 color == 3 and 0 < len(trns) <= len(palette or b"") // 3):
        trns = None  # decoders ignore a tRNS chunk of the wrong size
    bpp = max(1, _PNG_CHANNELS[color] * depth // 8)
    if color in (4, 6):  # the alpha channel's high byte
        offsets, hidden = [bpp - depth // 8], bytes(range(VISIBLE_ALPHA))

        def count(pw, rows):
            return len(rows[0].translate(None, hidden))
    elif trns is None:
        return None
    elif color in (0, 3) and depth <= 8:  # a palette index or gray value, several to a byte below 8 bits
        values = range(1 << depth)
        if color == 3:
            shows = [(trns[i] if i < len(trns) else 255) >= VISIBLE_ALPHA for i in values]
        else:
            key = int.from_bytes(trns, "big")
            shows = [i != key for i in values]
        per, mask = 8 // depth, (1 << depth) - 1
        table = bytes(sum(shows[(b >> (8 - depth * (k + 1))) & mask] for k in range(per)) for b in range(256))
        offsets = [0]

        def count(pw, rows):
            whole, rest = divmod(pw, per)
            tail = sum(shows[(rows[0][whole] >> (8 - depth * (k + 1))) & mask] for k in range(rest)) if rest else 0
            return sum(rows[0][:whole].translate(table)) + tail
    else:  # 16-bit gray or RGB: a pixel shows unless every byte matches the key's
        key = bytes(trns[:2]) if color == 0 else bytes(trns[1::2]) if depth == 8 else bytes(trns)
        offsets = list(range(bpp))
        tables = [bytes(int(b == key[o]) for b in range(256)) for o in offsets]

        def count(pw, rows):
            same = -1
            for row, table in zip(rows, tables):
                same &= int.from_bytes(row.translate(table), "big")
            return pw - bin(same).count("1")
    total = width * height
    need = max(1, int(math.ceil(total * MIN_VISIBLE_SHARE)))
    shown, d, pending, buf, at = 0, zlib.decompressobj(), idat, bytearray(), 0
    for x0, y0, dx, dy in (_ADAM7 if interlace else ((0, 0, 1, 1),)):
        pw, ph = (width - x0 + dx - 1) // dx, (height - y0 + dy - 1) // dy
        if not (pw and ph):
            continue
        stride = (pw * _PNG_CHANNELS[color] * depth + 7) // 8
        prev = [bytes(len(range(o, stride, bpp))) for o in offsets]
        flat = [0] * len(offsets)  # the row above the first is zeros
        for _ in range(ph):
            while len(buf) - at < stride + 1:
                piece = d.decompress(pending, 1 << 20)
                pending = d.unconsumed_tail
                if not piece:
                    return "the PNG image data is damaged (cut short)"
                del buf[:at]
                at = 0
                buf += piece
            ftype, line = buf[at], bytes(buf[at + 1:at + 1 + stride])
            at += stride + 1
            rows = []
            for i, o in enumerate(offsets):
                seq = line[o::bpp] if bpp > 1 else line
                if flat[i] is not None and _repeats(ftype, seq, flat[i]):
                    row = prev[i]
                else:
                    row = _unfilter(ftype, seq, prev[i])
                    flat[i] = row[0] if row.count(row[0]) == len(row) else None
                prev[i] = row
                rows.append(row)
            shown += count(pw, rows)
            if shown >= need:
                return None
    return "the PNG is blank: %d of its %d pixels show (a logo needs at least %d)" % (shown, total, need)


def jpeg_size(data):
    """Walk the JPEG's segments from its SOI marker: a frame header (SOF) with a size, then a scan (SOS) with image
    data, then the EOI marker that ends the image."""
    i, size = 2, None
    while True:
        if i + 2 > len(data) or data[i] != 0xFF:
            raise SizeError("the JPEG is cut short or damaged (a segment does not start with a marker)")
        while i < len(data) and data[i] == 0xFF:
            i += 1
        if i >= len(data):
            raise SizeError("the JPEG is cut short")
        marker = data[i]
        i += 1
        if 0xD0 <= marker <= 0xD7 or marker == 0x01:
            continue
        if marker in (0xD8, 0xD9):
            raise SizeError("the JPEG is damaged (it ends or starts again before its image data)")
        if i + 2 > len(data):
            raise SizeError("the JPEG is cut short")
        length = struct.unpack(">H", data[i:i + 2])[0]
        if length < 2 or i + length > len(data):
            raise SizeError("the JPEG is cut short (a segment runs past the end of the file)")
        if marker in _JPEG_SOF:
            if length < 8:
                raise SizeError("the JPEG frame header is not valid")
            h, w, parts = struct.unpack(">HHB", data[i + 3:i + 8])
            if not (w and h and 1 <= parts <= 4 and length >= 8 + 3 * parts):
                raise SizeError("the JPEG frame header is not valid")
            size = (float(w), float(h))
        if marker == 0xDA:
            if size is None:
                raise SizeError("the JPEG has image data but no frame header")
            end = data.rfind(b"\xff\xd9")
            if end < i + length + 1:
                raise SizeError("the JPEG is cut short (no end-of-image marker after its image data)")
            return size
        i += length


def _block_starts(data, p):
    """Where each data sub-block starts, from p up to the empty block that ends them (already checked to fit)."""
    while data[p]:
        yield p
        p += 1 + data[p]


MAX_GIF_DATA_BYTES = 32 * 1024 * 1024  # LZW data the GIF check decodes; an animated logo is a small fraction


def _lzw_pixels(data, min_size, err):
    """How many pixels GIF LZW data decodes to (up to its end code or the end of the data), keeping only the length of
    each table entry, never the pixels; err (the reason) at a code the table does not hold yet."""
    clear, end = 1 << min_size, (1 << min_size) + 1
    size, lengths, prev, pixels = min_size + 1, [1] * clear + [0, 0], None, 0
    acc = bits = pos = 0
    n = len(data)
    while True:
        while bits < size and pos < n:
            acc |= data[pos] << bits
            bits += 8
            pos += 1
        if bits < size:
            return pixels
        code = acc & ((1 << size) - 1)
        acc >>= size
        bits -= size
        if code == clear:
            size, prev = min_size + 1, None
            del lengths[end + 1:]
            continue
        if code == end:
            return pixels
        if prev is None:
            if code > clear:
                raise err
            pixels, prev = pixels + 1, code
            continue
        if code < len(lengths):
            pixels += lengths[code]
        elif code == len(lengths):
            pixels += lengths[prev] + 1
        else:
            raise err
        if len(lengths) < 4096:
            lengths.append(lengths[prev] + 1)
            if len(lengths) == 1 << size and size < 12:
                size += 1
        prev = code


def gif_size(data):
    """Read the GIF's blocks after its screen descriptor and color table: extensions and images (each with its LZW
    data), up to the trailer; at least one image."""
    if len(data) < 13:
        raise SizeError("the GIF is cut short")
    w, h, flags = struct.unpack("<HHB", data[6:11])
    pos = 13 + (3 << ((flags & 7) + 1) if flags & 0x80 else 0)
    images = decoded = 0

    def blocks(p):
        while True:
            if p >= len(data):
                raise SizeError("the GIF is cut short (no trailer)")
            n = data[p]
            p += 1
            if not n:
                return p
            p += n

    while True:
        if pos >= len(data):
            raise SizeError("the GIF is cut short (no trailer)")
        kind = data[pos]
        if kind == 0x3B:
            break
        if kind == 0x21:
            pos = blocks(pos + 2)
        elif kind == 0x2C:
            if pos + 11 > len(data):
                raise SizeError("the GIF is cut short")
            iw, ih, iflags = struct.unpack("<HHB", data[pos + 5:pos + 10])
            pos += 10 + (3 << ((iflags & 7) + 1) if iflags & 0x80 else 0)
            if pos >= len(data) or not 2 <= data[pos] <= 8 or not (iw and ih):
                raise SizeError("the GIF has a damaged image")
            start = pos + 1
            pos = blocks(start)
            if pos - start < 2:
                raise SizeError("the GIF has an image without data")
            payload = b"".join(data[at + 1:at + 1 + data[at]] for at in _block_starts(data, start))
            decoded += len(payload)
            if decoded > MAX_GIF_DATA_BYTES:
                raise SizeError("the GIF is too large to check (over %d MB of image data)" % (MAX_GIF_DATA_BYTES >> 20))
            damaged = SizeError("the GIF's image data is damaged (an LZW code its table does not hold)")
            if _lzw_pixels(payload, data[start - 1], damaged) < iw * ih:
                raise SizeError("the GIF's image data ends before its pixels do")
            images += 1
        else:
            raise SizeError("the GIF is damaged (an unknown block)")
    if not images:
        raise SizeError("the GIF holds no image")
    return float(w), float(h)


def webp_size(data):
    """Walk the WebP's RIFF chunks: a VP8 (lossy) or VP8L (lossless) picture with its signature, or a VP8X canvas
    followed by such a picture or animation frames."""
    if len(data) < 20:
        raise SizeError("the WebP is cut short")
    end = 8 + struct.unpack("<I", data[4:8])[0]
    if end > len(data) or end < 20:
        raise SizeError("the WebP is cut short (its RIFF size is larger than the file)")
    size, picture = None, False
    for kind, body, first in _riff_chunks(data, 12, end):
        if kind in (b"VP8 ", b"VP8L"):
            picture_size = _vp8_size(kind, body)  # checked even when a VP8X canvas already gave the size
            size = size or picture_size
            picture = True
        elif kind == b"VP8X":
            if len(body) < 10 or not first:
                raise SizeError("the WebP canvas header (VP8X) is damaged")
            size = (float(1 + int.from_bytes(body[4:7], "little")), float(1 + int.from_bytes(body[7:10], "little")))
        elif kind == b"ANMF" and len(body) > 16:
            for sub, frame, _ in _riff_chunks(body, 16, len(body)):
                if sub in (b"VP8 ", b"VP8L"):
                    _vp8_size(sub, frame)
                    picture = True
        elif first:
            raise SizeError("the WebP does not start with a VP8, VP8L or VP8X chunk")
    if not picture or not size:
        raise SizeError("the WebP holds no picture")
    return size


def _riff_chunks(data, pos, end):
    """(name, body, is the first) of each chunk between pos and end; every chunk must fit."""
    first = True
    while pos + 8 <= end:
        kind, n = data[pos:pos + 4], struct.unpack("<I", data[pos + 4:pos + 8])[0]
        if pos + 8 + n > end:
            raise SizeError("the WebP is cut short (a chunk runs past its end)")
        yield kind, data[pos + 8:pos + 8 + n], first
        first = False
        pos += 8 + n + (n & 1)


def _vp8_size(kind, body):
    """The size in a VP8 (lossy, a key frame with its start code) or VP8L (lossless, its signature) picture."""
    if kind == b"VP8 ":
        if len(body) < 10 or body[0] & 1 or body[3:6] != b"\x9d\x01\x2a":
            raise SizeError("the WebP picture (VP8) is damaged")
        w, h = struct.unpack("<HH", body[6:10])
        return float(w & 0x3FFF), float(h & 0x3FFF)
    if len(body) < 5 or body[0] != 0x2F:
        raise SizeError("the WebP picture (VP8L) is damaged")
    b = body[1:5]
    return (float(1 + (((b[1] & 0x3F) << 8) | b[0])),
            float(1 + (((b[3] & 0x0F) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))))


def image_size(path):
    """The width and height of an image file, both finite and above 0, or SizeError (never a traceback). The file's
    structure is checked first, so a damaged or cut-off file is refused rather than sized."""
    with open(path, "rb") as fh:
        data = fh.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise SizeError("the file is larger than %d MB" % (MAX_BYTES >> 20))
    try:
        w, h = _image_size(data)
    except SizeError:
        raise
    except (struct.error, IndexError, ValueError, OverflowError):
        raise SizeError("the file is cut short or damaged; its size could not be read")
    if not (math.isfinite(w) and math.isfinite(h) and w > 0 and h > 0):
        raise SizeError("the file gives no usable size (%sx%s)" % (w, h))
    return w, h


def _image_size(data):
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return png_size(data)
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return gif_size(data)
    if data[:3] == b"\xff\xd8\xff":
        return jpeg_size(data)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return webp_size(data)
    if b"<svg" in data[:4096].lower():
        return svg_size(data)
    raise SizeError("not an SVG, PNG, JPG, GIF or WebP file")


def company_name(path):
    """The company name for the alt text: the finder's manifest name when it sits beside the file, else the host."""
    base = os.path.basename(path)
    stem = re.sub(r"(-\d+)?\.(svg|png|jpe?g|gif|webp)$", "", base, flags=re.I)
    manifest = os.path.join(os.path.dirname(path), stem + ".logo.json")
    if os.path.isfile(manifest):
        try:
            with open(manifest, encoding="utf-8") as fh:
                data = json.load(fh)
            name = data.get("name") if isinstance(data, dict) else None
            if isinstance(name, str) and name.strip():
                return name.strip()[:80]
        except (OSError, ValueError):
            pass
    label = stem.split(".")[0] if "." in stem else stem
    return label.replace("-", " ").replace("_", " ").title() or base


_DRIVE_PATH_RE = re.compile(r"[A-Za-z]:[\\/]")
GIT_BASH_REWRITES = os.name == "nt"  # Git Bash rewrites arguments only on Windows; elsewhere a value is as typed
WEB_PATH_EXAMPLES = {"--poster": "/media/acme-logo.png", "--src-prefix": "/logos"}


def tool_output(argv, timeout=10):
    """What a program prints when run with this argument list (no shell), within timeout seconds; "" when it cannot
    run or does not finish in time. Every program this script runs goes through here: Git Bash's own cygpath and
    mount.exe."""
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False).stdout or ""
    except (OSError, subprocess.SubprocessError):
        return ""


def _msys_roots():
    """Where Git Bash (MSYS) puts / on this computer, most certain first: what cygpath says, the folder above $EXEPATH
    (Git Bash sets it to <Git>\\bin), then the usual Git for Windows installs."""
    roots = []
    cygpath = shutil.which("cygpath")
    if cygpath:
        said = tool_output([cygpath, "-m", "/"]).strip()
        if said:
            roots.append(said)
    # these are Windows paths whatever reads them, so they are taken apart with / and \\ alike, never os.path
    exepath = os.environ.get("EXEPATH", "").replace("\\", "/").rstrip("/")
    if "/" in exepath:
        roots.append(exepath.rsplit("/", 1)[0])
    for base in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)"):
        if os.environ.get(base):
            roots.append(os.environ[base].replace("\\", "/").rstrip("/") + "/Git")
    if os.environ.get("LOCALAPPDATA"):
        roots.append(os.environ["LOCALAPPDATA"].replace("\\", "/").rstrip("/") + "/Programs/Git")
    return [r.replace("\\", "/").rstrip("/") + "/" for r in roots]


def _msys_mounts():
    """(Windows folder, where Git Bash shows it) for each line of its mount table, read with the mount.exe beside
    cygpath (never Windows' own mount command); [] when there is no table to read."""
    cygpath = shutil.which("cygpath")
    mount = os.path.join(os.path.dirname(cygpath), "mount.exe") if cygpath else None
    if not mount or not os.path.isfile(mount):
        return []
    table = tool_output([mount])
    out = []
    for line in table.splitlines():
        folder, sep, rest = line.partition(" on ")
        if sep and rest.startswith("/"):
            out.append((folder.strip().replace("\\", "/"), rest.partition(" type ")[0]))
    return out


def _twice_shown(root):
    """{folder below Git's own folder (root): its second place} for each folder Git Bash shows twice: Git for Windows
    shows usr/bin at /bin too, and its mount table may add others (usr/lib at /lib). A value rewritten from either
    place arrives the same, so which one was written cannot be told."""
    found = {"usr/bin": "/bin"}
    base = root.rstrip("/").lower()
    for folder, shown in _msys_mounts():
        folder = folder.rstrip("/")
        if shown != "/" and folder.lower().startswith(base + "/"):
            below = folder[len(base) + 1:]
            if "/" + below.lower() != shown.rstrip("/").lower():
                found[below] = shown
    return found


def web_path_arg(value, option):
    """(the web path as written, a note or None). Git Bash on Windows rewrites an argument that starts with / into a
    path on this computer before python starts (/logos arrives as C:/Program Files/Git/logos); a value under Git's own
    folder is turned back. ValueError for any other path on this computer: it cannot be the web path meant. Off
    Windows nothing rewrites arguments, so every value is kept as given."""
    if not GIT_BASH_REWRITES or not value or not _DRIVE_PATH_RE.match(value):
        return value, None
    written = value.replace("\\", "/")
    for root in _msys_roots():
        if (written + "/").lower().startswith(root.lower()):
            rest = written[len(root):]
            for below, other in _twice_shown(root).items():
                if (rest + "/").lower().startswith(below.lower() + "/"):
                    raise ValueError("%s %s cannot be turned back: Git Bash shows that folder at two places (/%s and %s),"
                                     " so which web path was written cannot be told. Run the command with "
                                     "MSYS_NO_PATHCONV=1 in front, or give the web path the page uses, such as %s"
                                     % (option, value, below, other, WEB_PATH_EXAMPLES.get(option, "/logos")))
            fixed = "/" + rest
            return fixed, "Git Bash rewrote %s %s as %s; it is read as %s" % (option, fixed, value, fixed)
    raise ValueError("%s %s is a path on this computer, not a web path. Git Bash rewrites a value that starts with / "
                     "before the script sees it: run the command with MSYS_NO_PATHCONV=1 in front, or give the web "
                     "path the page uses, such as %s" % (option, value, WEB_PATH_EXAMPLES.get(option, "/logos")))


def web_src(path, prefix):
    """The address a page uses for the file: --src-prefix, else the path after a public/ or static/ folder."""
    p = path.replace(os.sep, "/")
    if prefix is not None:
        return prefix.rstrip("/") + "/" + os.path.basename(p)
    for lead in ("public", "static"):
        for start in (lead + "/", "./" + lead + "/"):
            if p.startswith(start):
                return "/" + p[len(start):]
        marker = "/" + lead + "/"
        if marker in p:
            return "/" + p.rsplit(marker, 1)[1]
    return p


IMAGE_EXTS = (".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp")


def expand(args):
    """Expand wildcards such as public/logos/*.svg: PowerShell and cmd pass them on as they are, unlike a POSIX shell.

    A pattern gives its image files in name order; a name that exists is kept as it is; each file is listed once.
    """
    out = []
    for arg in args:
        if not os.path.exists(arg) and re.search(r"[*?[]", arg):
            matches = sorted(m for m in glob.glob(arg) if os.path.isfile(m) and m.lower().endswith(IMAGE_EXTS))
            if not matches:
                raise SizeError("%s: no SVG, PNG, JPG, GIF or WebP file matches" % arg)
            out += matches
        else:
            out.append(arg)
    unique, seen = [], set()
    for path in out:
        key = os.path.normcase(os.path.abspath(path))
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def size_logos(paths, height, max_width):
    logos = []
    for path in paths:
        if not os.path.isfile(path):
            raise SizeError("%s: file not found" % path)
        try:
            w, h = image_size(path)
        except SizeError as e:
            raise SizeError("%s: %s" % (path, e))
        try:
            ratio = w / h
        except (OverflowError, ZeroDivisionError):
            ratio = math.inf
        if not (1e-3 <= ratio <= 1e3):
            raise SizeError("%s: its proportions (%g x %g) are not a logo's" % (path, w, h))
        out_w = height * math.sqrt(ratio)
        out_h = height / math.sqrt(ratio)
        if max_width and out_w > max_width:
            out_h *= max_width / out_w
            out_w = max_width
        logos.append({"file": path.replace(os.sep, "/"), "name": company_name(path), "ratio": round(ratio, 4),
                      "width": int(round(out_w)), "height": int(round(out_h))})
    return logos


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "logo"


WALL_CSS = """.logo-wall {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: {gap}px {gap2}px; list-style: none; margin: 0; padding: 0; }}
.logo-wall img {{ display: block; max-width: 100%; height: auto; }}"""
GRAY_CSS = """.logo-wall img {{ filter: grayscale(1); opacity: .7; transition: filter .2s, opacity .2s; }}
.logo-wall img:hover {{ filter: none; opacity: 1; }}
@media (prefers-reduced-motion: reduce) {{ .logo-wall img {{ transition: none; }} }}"""


def render(logos, fmt, height, grayscale, src_prefix):
    gap = max(16, int(round(height * 0.75)))
    css = WALL_CSS.format(gap=gap, gap2=gap * 2)
    if grayscale:
        css += "\n" + GRAY_CSS.format()
    if fmt == "json":
        return json.dumps({"height": height, "grayscale": grayscale, "logos": logos}, indent=2)
    if fmt == "css":
        rules = ["/* %s */\n.logo--%s { width: %dpx; height: %dpx; }" % (l["file"], slug(l["name"]), l["width"], l["height"])
                 for l in logos]
        return css + "\n" + "\n".join(rules)
    if fmt == "html":
        items = ['  <li><img src="%s" alt="%s logo" width="%d" height="%d" loading="lazy" decoding="async"></li>'
                 % (html.escape(web_src(l["file"], src_prefix), quote=True), html.escape(l["name"], quote=True), l["width"], l["height"])
                 for l in logos]
        return "<style>\n%s\n</style>\n<ul class=\"logo-wall\" aria-label=\"Trusted by\">\n%s\n</ul>" % (css, "\n".join(items))
    # react
    rows = ["  { src: %s, name: %s, width: %d, height: %d }," % (json.dumps(web_src(l["file"], src_prefix)), json.dumps(l["name"]),
                                                               l["width"], l["height"]) for l in logos]
    return ("// Put the CSS below in your stylesheet:\n// " + css.replace("\n", "\n// ") + "\n\n"
            "const LOGOS = [\n" + "\n".join(rows) + "\n];\n\n"
            "export function LogoWall() {\n"
            "  return (\n"
            "    <ul className=\"logo-wall\" aria-label=\"Trusted by\">\n"
            "      {LOGOS.map((logo) => (\n"
            "        <li key={logo.src}>\n"
            "          <img src={logo.src} alt={`${logo.name} logo`} width={logo.width} height={logo.height} loading=\"lazy\" decoding=\"async\" />\n"
            "        </li>\n"
            "      ))}\n"
            "    </ul>\n"
            "  );\n"
            "}\n")


def main(argv=None):
    p = argparse.ArgumentParser(prog="logo_wall.py", description="Size logos to equal visual weight for a logo wall.",
                                epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+", help="logo files (SVG, PNG, JPG, GIF or WebP)")
    p.add_argument("--height", type=float, default=32, help="the height in px a square logo gets (default 32)")
    p.add_argument("--max-width", type=float, default=0, help="cap any logo's width in px (default: no cap)")
    p.add_argument("--format", choices=["html", "css", "react", "json"], default="html", help="what to print (default html)")
    p.add_argument("--grayscale", action="store_true", help="show the logos in gray, in color on hover")
    p.add_argument("--src-prefix", help="the web path the files are served from, for example /logos (default: the path "
                                        "without a leading public/)")
    p.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    args = p.parse_args(argv)
    try:
        args.src_prefix, note = web_path_arg(args.src_prefix, "--src-prefix")
    except ValueError as e:
        sys.stderr.write("%s: %s\n" % (p.prog, e))
        return 2
    if note:
        sys.stderr.write("%s: %s\n" % (p.prog, note))
    if not math.isfinite(args.height) or args.height <= 0 or args.height > 1000:
        p.error("--height must be a number above 0 and at most 1000")
    if not math.isfinite(args.max_width) or args.max_width < 0:
        p.error("--max-width must be 0 (no cap) or a number above 0")
    try:
        logos = size_logos(expand(args.files), args.height, args.max_width)
    except SizeError as e:
        sys.stderr.write("logo_wall.py: %s\n" % e)
        return 2
    sys.stdout.write(render(logos, args.format, args.height, args.grayscale, args.src_prefix) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
