#!/usr/bin/env python3
"""Write the embed code for an exported 3D logo file, sized from the file itself.

  MP4 / WebM / MOV  a muted, looping, inline <video> with its real width, height and duration (ffprobe when it is
                    installed, else the MP4 header is read directly)
  GIF               an <img> with its real size, and an email-signature check (shown 320 px wide or smaller)
  PNG               an <img> with its real size
  GLB / USDZ        a <model-viewer> element on a pinned version, with AR on Android (GLB) and iPhone (USDZ)

Each file is checked whole first, so a cut-off or empty export never gets embed code: a video needs a video track
with a sample description and frames in its media data (a WebM: Tracks and a Cluster with a block), a GIF an image and
its trailer, a PNG every chunk to its end chunk and image data that inflates to its size, a GLB a glTF 2.0 asset with
a mesh, a USDZ an uncompressed, 64-byte-aligned ZIP whose first file is a USD scene.

Python 3.9+ standard library only. Reads local files only and makes no network requests. It runs ffprobe for a
video's size when ffprobe is installed, and on Windows Git Bash's own cygpath and mount.exe to read a web path
(--poster, --src-prefix) as it was typed.
"""
import argparse
import base64
import html
import itertools
import json
import math
import operator
import os
import posixpath
import re
import shlex
import shutil
import struct
import subprocess
import sys
import urllib.parse
import zipfile
import zlib

VERSION = "1.0.10"
MODEL_VIEWER = "https://cdn.jsdelivr.net/npm/@google/model-viewer@4.4.0/dist/model-viewer.min.js"
EMAIL_MAX_WIDTH = 320
EMAIL_BUDGET_BYTES = 50 * 1024

EPILOG = """exit codes:
  0  the snippet was printed
  1  unexpected error
  2  the file is missing, cut off, empty or damaged (a video without a video track and its frames, a GIF or PNG
     without its image data or end, a GLB without a glTF 2.0 asset and a mesh, a USDZ that is not an uncompressed,
     aligned ZIP with a USD scene first), or its type is not one of MP4, WebM, MOV, GIF, PNG, GLB or USDZ; also a
     --usdz file that does not exist or is not a USDZ, and a --poster or --src-prefix that is a path on this
     computer (in Git Bash, a value that starts with / and is not under Git's own folder, or is under a folder Git
     Bash shows at two places, such as /bin and /usr/bin: put MSYS_NO_PATHCONV=1 in front of the command)

examples:
  python3 embed_snippet.py public/media/logo-1920x1080.mp4 --poster /media/logo-poster.png
  python3 embed_snippet.py public/media/logo.glb --usdz public/media/logo.usdz --alt "Acme logo in 3D"
  python3 embed_snippet.py signature/logo-spin.gif --use email
"""


_DRIVE_PATH_RE = re.compile(r"[A-Za-z]:[\\/]")
GIT_BASH_REWRITES = os.name == "nt"  # Git Bash rewrites arguments only on Windows; elsewhere a value is as typed
WEB_PATH_EXAMPLES = {"--poster": "/media/acme-logo.png", "--src-prefix": "/logos"}


def tool_output(argv, timeout=10):
    """What a program prints when run with this argument list (no shell), within timeout seconds; "" when it cannot
    run or does not finish in time. Every program this script runs goes through here: Git Bash's own cygpath and
    mount.exe, and ffprobe for a video's size."""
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


def mp4_info(path):
    """Width, height and duration from an MP4/MOV header (moov > mvhd, trak > tkhd)."""
    with open(path, "rb") as fh:
        data = fh.read(64 * 1024 * 1024)
    info = {}

    def walk(start, end, depth=0):
        pos = start
        while pos + 8 <= end and depth < 8:
            size, kind = struct.unpack(">I4s", data[pos:pos + 8])
            head = 8
            if size == 1:
                size = struct.unpack(">Q", data[pos + 8:pos + 16])[0]
                head = 16
            elif size == 0:
                size = end - pos
            if size < head:
                return
            body = pos + head
            if kind in (b"moov", b"trak", b"mdia"):
                walk(body, min(pos + size, end), depth + 1)
            elif kind == b"mvhd" and "duration" not in info:
                version = data[body]
                if version == 1:
                    timescale, duration = struct.unpack(">IQ", data[body + 20:body + 32])
                else:
                    timescale, duration = struct.unpack(">II", data[body + 12:body + 20])
                if timescale:
                    info["duration"] = round(duration / timescale, 2)
            elif kind == b"tkhd":
                # ISO/IEC 14496-12 TrackHeaderBox: version and flags (4); creation and modification times, track_ID,
                # reserved and duration (20 bytes, or 32 in version 1); reserved (8); layer, alternate_group, volume
                # and reserved (2 each); matrix (36); then width and height as 16.16 fixed point, at 76 (version 0)
                # or 88 (version 1)
                version = data[body]
                off = body + (88 if version == 1 else 76)
                if off + 8 > min(pos + size, end):
                    pos += size
                    continue
                w, h = struct.unpack(">II", data[off:off + 8])
                if w >> 16 and h >> 16 and "width" not in info:
                    info["width"], info["height"] = w >> 16, h >> 16
            pos += size

    try:
        walk(0, len(data))
    except (struct.error, IndexError):
        pass  # a cut-off file: keep what was read before the cut
    return info


def ffprobe_info(path):
    exe = shutil.which("ffprobe")
    if not exe:
        return None
    try:
        data = json.loads(tool_output([exe, "-v", "error", "-select_streams", "v:0", "-show_entries",
                                       "stream=width,height:format=duration", "-of", "json", path], 30) or "{}")
    except ValueError:
        return None
    stream = (data.get("streams") or [{}])[0]
    out = {}
    if stream.get("width") and stream.get("height"):
        out["width"], out["height"] = int(stream["width"]), int(stream["height"])
    try:
        out["duration"] = round(float((data.get("format") or {}).get("duration")), 2)
    except (TypeError, ValueError):
        pass
    return out or None


MAX_IMAGE_BYTES = 128 * 1024 * 1024
MAX_PNG_ROW_BYTES = 512 * 1024 * 1024
_PNG_DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
_PNG_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
_ADAM7 = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))


def _read_image(path):
    with open(path, "rb") as fh:
        data = fh.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError("the image is larger than %d MB" % (MAX_IMAGE_BYTES >> 20))
    return data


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
    """A whole GIF: header, screen descriptor and color table, then extensions and images (each with its LZW data)
    up to the trailer, with at least one image. Returns (width, height)."""
    if len(data) < 13:
        raise ValueError("the GIF is cut short")
    w, h, flags = struct.unpack("<HHB", data[6:11])
    pos, images, decoded = 13 + (3 << ((flags & 7) + 1) if flags & 0x80 else 0), 0, 0

    def blocks(p):
        while True:
            if p >= len(data):
                raise ValueError("the GIF is cut short (no trailer)")
            n = data[p]
            p += 1
            if not n:
                return p
            p += n

    while True:
        if pos >= len(data):
            raise ValueError("the GIF is cut short (no trailer)")
        kind = data[pos]
        if kind == 0x3B:
            break
        if kind == 0x21:
            pos = blocks(pos + 2)
        elif kind == 0x2C:
            if pos + 11 > len(data):
                raise ValueError("the GIF is cut short")
            iw, ih, iflags = struct.unpack("<HHB", data[pos + 5:pos + 10])
            pos += 10 + (3 << ((iflags & 7) + 1) if iflags & 0x80 else 0)
            if pos >= len(data) or not 2 <= data[pos] <= 8 or not (iw and ih):
                raise ValueError("the GIF has a damaged image")
            start = pos + 1
            pos = blocks(start)
            if pos - start < 2:
                raise ValueError("the GIF has an image without data")
            payload = b"".join(data[at + 1:at + 1 + data[at]] for at in _block_starts(data, start))
            decoded += len(payload)
            if decoded > MAX_GIF_DATA_BYTES:
                raise ValueError("the GIF is too large to check (over %d MB of image data)" % (MAX_GIF_DATA_BYTES >> 20))
            damaged = ValueError("the GIF's image data is damaged (an LZW code its table does not hold)")
            if _lzw_pixels(payload, data[start - 1], damaged) < iw * ih:
                raise ValueError("the GIF's image data ends before its pixels do")
            images += 1
        else:
            raise ValueError("the GIF is damaged (an unknown block)")
    if not images:
        raise ValueError("the GIF holds no image")
    if not (w and h):
        raise ValueError("the image's size is 0")
    return w, h


def png_size(data):
    """A whole PNG: the header chunk first and valid, every chunk's length, name and checksum, a palette where needed,
    the image data in one run that inflates to exactly the rows the header promises, and the end chunk."""
    pos, ihdr, idat, plte, closed, trns, palette = 8, None, [], False, False, None, None
    while True:
        if pos + 12 > len(data):
            raise ValueError("the PNG is cut short (no end chunk)")
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        if length > 0x7FFFFFFF or pos + 12 + length > len(data):
            raise ValueError("the PNG is cut short")
        body = data[pos + 8:pos + 8 + length]
        if not kind.isalpha() or (ihdr is None) != (kind == b"IHDR"):
            raise ValueError("the PNG is damaged (it must start with one IHDR header chunk)")
        if zlib.crc32(kind + body) & 0xFFFFFFFF != struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])[0]:
            raise ValueError("a PNG chunk is damaged (its checksum is wrong)")
        if kind == b"IHDR":
            if length != 13:
                raise ValueError("the PNG header chunk is not valid")
            ihdr = body
        elif kind == b"PLTE":
            plte, palette = True, body
        elif kind == b"tRNS":
            if not idat:  # decoders ignore transparency given after the image data
                trns = body
        elif kind == b"IDAT":
            if closed:
                raise ValueError("the PNG image data is split by other chunks")
            idat.append(body)
        elif kind == b"IEND":
            break
        elif not kind[0] & 0x20:
            raise ValueError("the PNG has a critical chunk no decoder knows")
        closed = closed or bool(idat) and kind != b"IDAT"
        pos += 12 + length
    width, height, depth, color, compression, filtering, interlace = struct.unpack(">IIBBBBB", ihdr)
    if not (width and height):
        raise ValueError("the image's size is 0")
    if (depth not in _PNG_DEPTHS.get(color, ()) or compression or filtering or interlace > 1
            or (color == 3 and not plte)):
        raise ValueError("the PNG header is not valid")
    if not idat:
        raise ValueError("the PNG has no image data")
    bits, total, starts = _PNG_CHANNELS[color] * depth, 0, []
    for x0, y0, dx, dy in (_ADAM7 if interlace else ((0, 0, 1, 1),)):
        pw, ph = (width - x0 + dx - 1) // dx, (height - y0 + dy - 1) // dy
        if pw and ph:
            starts.append((total, (pw * bits + 7) // 8, ph))
            total += ph * ((pw * bits + 7) // 8 + 1)
    if total > MAX_PNG_ROW_BYTES:
        raise ValueError("the PNG is too large to check")
    rows = (start + r * (stride + 1) for start, stride, ph in starts for r in range(ph))
    next_row = next(rows, None)
    d, got, pending = zlib.decompressobj(), 0, b"".join(idat)
    try:
        while True:
            piece = d.decompress(pending, 1 << 20)
            pending = d.unconsumed_tail
            while next_row is not None and next_row < got + len(piece):
                if piece[next_row - got] > 4:
                    raise ValueError("the PNG image data is damaged (row filter %d)" % piece[next_row - got])
                next_row = next(rows, None)
            got += len(piece)
            if got > total or (not piece and (not pending or d.eof)):
                break
    except zlib.error:
        raise ValueError("the PNG image data is damaged")
    if got != total or not d.eof or d.unused_data:
        raise ValueError("the PNG image data is damaged (it does not inflate to the size its header gives)")
    blank = _png_blank(b"".join(idat), width, height, depth, color, interlace, trns, palette)
    if blank:
        raise ValueError(blank)
    return width, height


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


def gif_png_size(path):
    """(width, height) of a whole GIF or PNG, None for another type; ValueError when the file is damaged or cut
    short anywhere, not only in its header."""
    with open(path, "rb") as fh:
        head = fh.read(8)
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return gif_size(_read_image(path))
    if head == b"\x89PNG\r\n\x1a\n":
        return png_size(_read_image(path))
    return None


MAX_JSON_CHUNK = 64 * 1024 * 1024
MAX_MOOV_BYTES = 64 * 1024 * 1024
MAX_TOP_BOXES = 200000
MOV_FIRST_BOXES = (b"ftyp", b"moov", b"mdat", b"wide", b"free", b"skip", b"pnot")


def _boxes(read_at, start, end, label):
    """Yield (kind, body_start, box_end) for each box between start and end; every size must fit and the boxes must end
    exactly at end."""
    pos = start
    while pos < end:
        head = read_at(pos, 16)
        if len(head) < 8 or pos + 8 > end:
            raise ValueError("%s: a box header is cut off or %d stray bytes follow the last box" % (label, end - pos))
        size, kind = struct.unpack(">I4s", head[:8])
        hdr = 8
        if size == 1:
            if len(head) < 16:
                raise ValueError("%s: a 64-bit box size is cut off" % label)
            size = struct.unpack(">Q", head[8:16])[0]
            hdr = 16
        elif size == 0:
            size = end - pos
        if size < hdr:
            raise ValueError("%s: a box (%r) declares a size of %d bytes, smaller than its own header" % (label, kind, size))
        if pos + size > end:
            raise ValueError("%s: the box %r declares %d bytes but only %d remain; the file is cut off or not an MP4"
                             % (label, kind, size, end - pos))
        yield kind, pos + hdr, pos + size
        pos += size


def _child(data, start, end, kind):
    """(body_start, end) of the first child box of that kind inside data[start:end], else None."""
    for k, body, stop in _boxes(lambda p, n: data[p:p + n], start, end, "the video's %s box" % kind.decode()):
        if k == kind:
            return body, stop
    return None


def _video_track(moov, body, end):
    """The track facts of the first video track in a moov: its sample description count, sample count and the
    offsets of its first chunk; None when the moov holds no video track."""
    for kind, tbody, tend in _boxes(lambda p, n: moov[p:p + n], body, end, "the video's moov box"):
        if kind != b"trak":
            continue
        mdia = _child(moov, tbody, tend, b"mdia")
        hdlr = mdia and _child(moov, mdia[0], mdia[1], b"hdlr")
        if not hdlr or moov[hdlr[0] + 8:hdlr[0] + 12] != b"vide":
            continue
        minf = _child(moov, mdia[0], mdia[1], b"minf")
        stbl = minf and _child(moov, minf[0], minf[1], b"stbl")
        if not stbl:
            raise ValueError("the video track has no sample table")
        facts = {}
        for k, b, e in _boxes(lambda p, n: moov[p:p + n], stbl[0], stbl[1], "the video's sample table"):
            if k == b"stsd" and e - b >= 16:
                count, entry = struct.unpack(">I", moov[b + 4:b + 8])[0], struct.unpack(">I", moov[b + 8:b + 12])[0]
                facts["descriptions"] = count if 16 <= entry <= e - b - 8 else 0
            elif k in (b"stsz", b"stz2") and e - b >= 12:
                facts["samples"] = struct.unpack(">I", moov[b + 8:b + 12])[0]
            elif k in (b"stco", b"co64") and e - b >= 8:
                n = struct.unpack(">I", moov[b + 4:b + 8])[0]
                width = 4 if k == b"stco" else 8
                if b + 8 + n * width > e:
                    raise ValueError("the video's chunk offset table is cut short")
                facts["chunks"] = [int.from_bytes(moov[b + 8 + i * width:b + 8 + (i + 1) * width], "big")
                                   for i in range(min(n, 1000))]
        return facts
    return None


def mp4_ok(path):
    """The MP4/MOV holds a playable video track: box sizes add up to the file, an ftyp comes first (or a QuickTime
    atom in a MOV), and the moov holds an mvhd and a video track whose sample table has a sample description and
    samples whose data sit in an mdat (or, in a fragmented file, movie fragments with samples and data)."""
    total = os.path.getsize(path)
    with open(path, "rb") as fh:
        def read_at(pos, n):
            fh.seek(pos)
            return fh.read(n)
        first, moov, mdats, fragments = None, None, [], 0
        for i, (kind, body, end) in enumerate(_boxes(read_at, 0, total, "the video")):
            if i > MAX_TOP_BOXES:
                raise ValueError("the video has implausibly many boxes")
            if first is None:
                first = kind
            if kind == b"moov" and moov is None:
                moov = (body, end)
            elif kind == b"mdat" and end > body:
                mdats.append((body, end))
            elif kind == b"moof" and end - body <= 1 << 20:
                frag = read_at(body, end - body)
                traf = _child(frag, 0, len(frag), b"traf")
                trun = traf and _child(frag, traf[0], traf[1], b"trun")
                if trun and trun[1] - trun[0] >= 8 and struct.unpack(">I", frag[trun[0] + 4:trun[0] + 8])[0]:
                    fragments += 1
        if first is None:
            raise ValueError("the video file is empty")
        allowed = (b"ftyp",) if not path.lower().endswith(".mov") else MOV_FIRST_BOXES
        if first not in allowed:
            raise ValueError("not an MP4 or MOV file: it does not start with an ftyp box")
        if moov is None:
            raise ValueError("the video has no moov box (the file is cut off or not an MP4/MOV)")
        if moov[1] - moov[0] > MAX_MOOV_BYTES:
            raise ValueError("the video's moov box is implausibly large")
        data = read_at(moov[0], moov[1] - moov[0])
    kinds = {k for k, _, _ in _boxes(lambda p, n: data[p:p + n], 0, len(data), "the video's moov box")}
    for need in (b"mvhd", b"trak"):
        if need not in kinds:
            raise ValueError("the video's moov box has no %s box" % need.decode())
    track = _video_track(data, 0, len(data))
    if track is None:
        raise ValueError("the video has no video track")
    if not track.get("descriptions"):
        raise ValueError("the video track has no sample description (no codec)")
    if not mdats:
        raise ValueError("the video has no media data (no mdat box with content)")
    if b"mvex" in kinds and fragments:
        return
    if not track.get("samples") or not track.get("chunks"):
        raise ValueError("the video track has no samples")
    if not all(any(b <= off < e for b, e in mdats) for off in track["chunks"]):
        raise ValueError("the video track's samples point outside its media data")


def _ebml_id(read_at, pos):
    """(element id with its marker bits, length) at pos, or ValueError."""
    first = read_at(pos, 1)
    if not first or not first[0] or first[0] < 0x10:
        raise ValueError("not a WebM file (a damaged element id)")
    n = 8 - first[0].bit_length() + 1
    raw = read_at(pos, n)
    if len(raw) < n:
        raise ValueError("not a WebM file (cut short)")
    return int.from_bytes(raw, "big"), n


def _ebml_size(read_at, pos):
    """(size or None when unknown, length) of the size field at pos."""
    first = read_at(pos, 1)
    if not first or not first[0]:
        raise ValueError("not a WebM file (a damaged element size)")
    n = 8 - first[0].bit_length() + 1
    raw = read_at(pos, n)
    if len(raw) < n:
        raise ValueError("not a WebM file (cut short)")
    value = int.from_bytes(raw, "big") & ((1 << (7 * n)) - 1)
    return (None if value == (1 << (7 * n)) - 1 else value), n


def _vint(data, pos):
    """An EBML variable-size integer at pos: (value, length), or ValueError."""
    if pos >= len(data) or not data[pos]:
        raise ValueError("not a WebM file (a damaged EBML size)")
    first = data[pos]
    length = 8 - first.bit_length() + 1
    if pos + length > len(data):
        raise ValueError("not a WebM file (cut short)")
    value = first & (0xFF >> length)
    for b in data[pos + 1:pos + length]:
        value = (value << 8) | b
    return value, length


EBML_SEGMENT, EBML_TRACKS, EBML_TRACK_ENTRY, EBML_TRACK_TYPE = 0x18538067, 0x1654AE6B, 0xAE, 0x83
EBML_CLUSTER, EBML_SIMPLE_BLOCK, EBML_BLOCK_GROUP = 0x1F43B675, 0xA3, 0xA0
EBML_TOP = {0x114D9B74, 0x1549A966, EBML_TRACKS, EBML_CLUSTER, 0x1C53BB6B, 0x1941A469, 0x1043A770, 0x1254C367}
MAX_EBML_ELEMENTS = 100000


def _ebml_children(read_at, start, end, stop_ids=()):
    """Yield (id, body start, body end or None when the size is unknown) of the elements from start to end (None: the
    end of the file); an element of unknown size runs to the next element whose id is in stop_ids."""
    pos, count = start, 0
    while end is None or pos < end:
        if not read_at(pos, 1):
            return
        count += 1
        if count > MAX_EBML_ELEMENTS:
            raise ValueError("the WebM has implausibly many elements")
        ident, n = _ebml_id(read_at, pos)
        if ident in stop_ids:
            return
        size, m = _ebml_size(read_at, pos + n)
        body = pos + n + m
        if size is not None and end is not None and body + size > end:
            raise ValueError("the WebM is cut short (an element runs past its end)")
        yield ident, body, (body + size if size is not None else None)
        if size is None:
            return
        pos = body + size


def webm_ok(path):
    """An EBML header with a webm (or matroska) doctype, then the Segment, holding Tracks with a video track and a
    Cluster with at least one block of frames (sizes may be unknown, as in a live recording)."""
    total = os.path.getsize(path)
    with open(path, "rb") as fh:
        def read_at(pos, n):
            if pos >= total:
                return b""
            fh.seek(pos)
            return fh.read(n)
        head = read_at(0, 4096)
        if head[:4] != b"\x1a\x45\xdf\xa3":
            raise ValueError("not a WebM file (no EBML header)")
        size, n = _vint(head, 4)
        body = head[4 + n:4 + n + size]
        if len(body) < size or b"\x42\x82" not in body or (b"webm" not in body and b"matroska" not in body):
            raise ValueError("not a WebM file (no EBML header with a webm doctype)")
        seg_at = 4 + n + size
        if _ebml_id(read_at, seg_at)[0] != EBML_SEGMENT:
            raise ValueError("not a WebM file (no Segment after the header)")
        seg_size, m = _ebml_size(read_at, seg_at + 4)
        seg_body = seg_at + 4 + m
        seg_end = seg_body + seg_size if seg_size is not None else None
        if seg_end is not None and seg_end > total:
            raise ValueError("the WebM is cut short (its Segment runs past the end of the file)")
        video, block = False, False
        # a Segment or Cluster of unknown size (a live recording) still ends at the end of the file
        for ident, b, e in _ebml_children(read_at, seg_body, seg_end if seg_end is not None else total, ()):
            if ident == EBML_TRACKS and e is not None:
                for tid, tb, te in _ebml_children(read_at, b, e):
                    if tid == EBML_TRACK_ENTRY and te is not None:
                        for fid, fb, fe in _ebml_children(read_at, tb, te):
                            if fid == EBML_TRACK_TYPE and fe is not None and read_at(fb, fe - fb) == b"\x01":
                                video = True
            elif ident == EBML_CLUSTER:
                for cid, cb, ce in _ebml_children(read_at, b, e if e is not None else total, EBML_TOP):
                    if cid in (EBML_SIMPLE_BLOCK, EBML_BLOCK_GROUP) and ce is not None and ce > cb:
                        block = True
                        break
                if e is None:
                    break  # a cluster of unknown size: what follows is read only to here
            if video and block:
                return
        if video and block:
            return
        if not video:
            raise ValueError("the WebM has no video track")
        raise ValueError("the WebM holds no frames (no Cluster with a block)")


def glb_ok(path):
    """A binary glTF 2.0: magic, version 2, a declared length equal to the file length, a JSON chunk first that parses
    into a glTF document (an asset object with a 2.x version, at least one mesh with a primitive), a binary chunk at
    least as long as the buffer it holds, chunks that fill the file exactly, and a scene that shows a mesh whose
    vertices exist (plain, sparse, meshopt-compressed or Draco-compressed: see _shows_a_mesh)."""
    total = os.path.getsize(path)
    with open(path, "rb") as fh:
        head = fh.read(12)
        if len(head) < 12 or head[:4] != b"glTF":
            raise ValueError("not a binary glTF (.glb) file")
        version, length = struct.unpack("<II", head[4:12])
        if version != 2:
            raise ValueError("the GLB is version %d; glTF 2.0 is needed" % version)
        if length != total:
            raise ValueError("the GLB declares %d bytes but the file holds %d; it is cut off or damaged" % (length, total))
        pos, doc, binary, bin_at = 12, None, None, 0
        while pos < total:
            fh.seek(pos)
            ch = fh.read(8)
            if len(ch) < 8:
                raise ValueError("the GLB has a cut-off chunk header")
            clen, ctype = struct.unpack("<I4s", ch)
            if pos + 8 + clen > total or clen % 4:
                raise ValueError("a GLB chunk has an impossible length (%d bytes)" % clen)
            if doc is None:
                if ctype != b"JSON":
                    raise ValueError("the first GLB chunk is not JSON")
                if clen > MAX_JSON_CHUNK:
                    raise ValueError("the GLB's JSON chunk is implausibly large")
                try:
                    doc = json.loads(fh.read(clen).decode("utf-8"))
                except ValueError:
                    raise ValueError("the GLB's JSON chunk does not parse")
                if not isinstance(doc, dict):
                    raise ValueError("the GLB's JSON chunk is not a glTF document")
            elif ctype == b"BIN\0" and binary is None:
                binary, bin_at = clen, pos + 8
            pos += 8 + clen
        if doc is None:
            raise ValueError("the GLB has no JSON chunk")
    asset = doc.get("asset")
    if not isinstance(asset, dict) or not isinstance(asset.get("version"), str):
        raise ValueError("the GLB's glTF document has no asset object with a version")
    if not re.fullmatch(r"2\.\d+", asset["version"]):
        raise ValueError("the GLB's glTF document is version %s; 2.0 is needed" % asset["version"][:20])
    meshes = doc.get("meshes")
    if not isinstance(meshes, list) or not any(isinstance(m, dict) and isinstance(m.get("primitives"), list) and
                                               m["primitives"] for m in meshes):
        raise ValueError("the GLB holds no mesh to show")
    buffers = doc.get("buffers") if isinstance(doc.get("buffers"), list) else []
    first = buffers[0] if buffers and isinstance(buffers[0], dict) else None
    if first is not None and "uri" not in first:
        need = first.get("byteLength")
        if not isinstance(need, int) or need < 0 or binary is None or binary < need:
            raise ValueError("the GLB's binary chunk is missing or shorter than its buffer")
    if not _shows_a_mesh(doc, binary or 0, bin_at, path):
        raise ValueError("the GLB shows no mesh: no scene reaches a primitive whose POSITION accessor reads vertices "
                         "from a buffer that holds them")


_COMPONENT_BYTES = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
MAX_GLB_NODES = 100000


def _shows_a_mesh(doc, binary, bin_at, path):
    """True when the default scene (scene, else the first) reaches, through its nodes and their children, a mesh with
    a primitive whose POSITION vertices exist: an accessor of VEC3 vertices inside its buffer view, or a sparse
    accessor whose indices and values lie inside theirs, or a KHR_draco_mesh_compression primitive whose Draco data
    (starting DRACO) lies in its buffer view; each view inside a buffer that has those bytes: the binary chunk, a data:
    address, a file beside the GLB, or the buffer an EXT_meshopt_compression view names (its fallback buffer has none)."""
    base = os.path.dirname(os.path.abspath(path))

    def items(key):
        v = doc.get(key)
        return v if isinstance(v, list) else []

    def entry(key, i):
        v = items(key)
        return v[i] if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(v) and \
            isinstance(v[i], dict) else None

    def whole(v):
        return isinstance(v, int) and not isinstance(v, bool) and v >= 0

    def ext(obj, name):
        found = (obj.get("extensions") or {}).get(name) if isinstance(obj.get("extensions"), dict) else None
        return found if isinstance(found, dict) else None

    def buffer_bytes(i, start=0, size=0):
        """The buffer's length (-1 when it has no bytes); with size, also the bytes at start (b"" when unreadable)."""
        b = entry("buffers", i)
        if b is None or not whole(b.get("byteLength")):
            return -1, b""
        uri = b.get("uri")
        if uri is None:
            if ext(b, "EXT_meshopt_compression") or i != 0:
                return -1, b""
            if not size:
                return binary, b""
            with open(path, "rb") as fh:
                fh.seek(bin_at + start)
                return binary, fh.read(size)
        if not isinstance(uri, str):
            return -1, b""
        if uri.startswith("data:"):
            try:
                data = base64.b64decode(uri.split(",", 1)[1]) if ";base64," in uri[:200] else None
            except (ValueError, IndexError):
                data = None
            return (len(data), data[start:start + size]) if data is not None else (-1, b"")
        local = os.path.join(base, urllib.parse.unquote(uri))
        if "://" in uri or not os.path.isfile(local):
            return -1, b""
        if not size:
            return os.path.getsize(local), b""
        with open(local, "rb") as fh:
            fh.seek(start)
            return os.path.getsize(local), fh.read(size)

    def view_holds(i, need, magic=b""):
        """The buffer view exists, holds need bytes, and its bytes are in a buffer (starting with magic if given)."""
        view = entry("bufferViews", i)
        if view is None:
            return False
        length, voff = view.get("byteLength"), view.get("byteOffset", 0)
        if not (whole(length) and whole(voff)) or need > length:
            return False
        meshopt = ext(view, "EXT_meshopt_compression")
        if meshopt:  # the bytes come compressed from another buffer
            src, soff, slen = meshopt.get("buffer"), meshopt.get("byteOffset", 0), meshopt.get("byteLength")
            return whole(soff) and whole(slen) and slen > 0 and 0 <= soff + slen <= buffer_bytes(src)[0]
        size, head = buffer_bytes(view.get("buffer"), voff, len(magic))
        return voff + length <= size and head == magic

    def sparse_ok(acc, element):
        sparse = acc.get("sparse")
        if not isinstance(sparse, dict) or not whole(sparse.get("count")) or not sparse["count"]:
            return False
        idx, val = sparse.get("indices"), sparse.get("values")
        if not (isinstance(idx, dict) and isinstance(val, dict)) or idx.get("componentType") not in (5121, 5123, 5125):
            return False
        ioff, voff = idx.get("byteOffset", 0), val.get("byteOffset", 0)
        return (whole(ioff) and whole(voff) and
                view_holds(idx.get("bufferView"), ioff + sparse["count"] * _COMPONENT_BYTES[idx["componentType"]]) and
                view_holds(val.get("bufferView"), voff + sparse["count"] * element))

    def position_ok(prim):
        attrs = prim.get("attributes") if isinstance(prim, dict) else None
        acc = entry("accessors", attrs.get("POSITION")) if isinstance(attrs, dict) else None
        if acc is None or acc.get("type") != "VEC3" or acc.get("componentType") not in _COMPONENT_BYTES:
            return False
        count, offset = acc.get("count"), acc.get("byteOffset", 0)
        if not whole(count) or not count or not whole(offset):
            return False
        element = 3 * _COMPONENT_BYTES[acc["componentType"]]
        draco = ext(prim, "KHR_draco_mesh_compression")
        if draco is not None:  # the vertices are decoded from Draco data, the accessor only describes them
            names = draco.get("attributes")
            return isinstance(names, dict) and whole(names.get("POSITION")) and view_holds(
                draco.get("bufferView"), 5, b"DRACO")
        if "bufferView" not in acc:  # zeros, with a sparse part that sets some of them
            return sparse_ok(acc, element)
        view = entry("bufferViews", acc.get("bufferView"))
        if view is None:
            return False
        stride = view.get("byteStride", element)
        if not whole(stride) or stride < element:
            return False
        if not view_holds(acc["bufferView"], offset + (count - 1) * stride + element):
            return False
        return "sparse" not in acc or sparse_ok(acc, element)

    scene = entry("scenes", doc.get("scene", 0))
    todo = list(scene.get("nodes") or []) if scene is not None and isinstance(scene.get("nodes"), list) else []
    seen = set()
    while todo and len(seen) < MAX_GLB_NODES:
        i = todo.pop()
        node = entry("nodes", i)
        if node is None or i in seen:
            continue
        seen.add(i)
        mesh = entry("meshes", node.get("mesh"))
        if mesh is not None and isinstance(mesh.get("primitives"), list) and any(
                position_ok(prim) for prim in mesh["primitives"][:1000]):
            return True
        if isinstance(node.get("children"), list):
            todo.extend(node["children"])
    return False


USD_EXTS = (".usd", ".usda", ".usdc")


def usdz_ok(path):
    """A USDZ package as the format defines it: a ZIP whose files are stored without compression or encryption, each
    one's data starting on a 64-byte boundary, the first file a USD scene (.usd, .usda or .usdc) that reads as one: a
    text layer that starts with #usda and holds geometry, or a binary crate (PXR-USDC) whose table of contents lies
    inside it. Returns "usda", "usda-unread" (its geometry is in a layer not read here) or "usdc"."""
    try:
        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
            if not infos or len(infos) > 10000:
                raise ValueError("%s is a ZIP file but holds no .usd, .usda or .usdc scene" % path)
            with open(path, "rb") as fh:
                for info in infos:
                    if info.compress_type != zipfile.ZIP_STORED or info.flag_bits & 1:
                        raise ValueError("%s: a USDZ stores its files uncompressed and unencrypted (%s is not)"
                                         % (path, info.filename))
                    fh.seek(info.header_offset)
                    local = fh.read(30)
                    if len(local) < 30 or local[:4] != b"PK\x03\x04":
                        raise ValueError("%s is not a USDZ package (a damaged ZIP entry)" % path)
                    start = info.header_offset + 30 + sum(struct.unpack("<HH", local[26:30]))
                    if start % 64:
                        raise ValueError("%s: a USDZ aligns each file's data to 64 bytes (%s is not)"
                                         % (path, info.filename))
            first = infos[0]
            if not first.filename.lower().endswith(USD_EXTS):
                if any(i.filename.lower().endswith(USD_EXTS) for i in infos):
                    raise ValueError("%s: the first file of a USDZ must be its USD scene" % path)
                raise ValueError("%s is a ZIP file but holds no .usd, .usda or .usdc scene" % path)
            if first.file_size > MAX_JSON_CHUNK:
                raise ValueError("%s: its USD scene is implausibly large" % path)
            try:
                scene = z.read(first)  # the ZIP's checksum of the scene is checked as it is read
            except (zipfile.BadZipFile, zlib.error, EOFError):
                raise ValueError("%s: its USD scene %s is damaged (bad checksum); export the USDZ again"
                                 % (path, first.filename))
            if scene.startswith(b"#usda "):
                return _usda_geometry(path, z, first.filename, scene)
    except (zipfile.BadZipFile, OSError, EOFError):
        raise ValueError("%s is not a USDZ package (not a ZIP file)" % path)
    if scene.startswith(b"PXR-USDC") and len(scene) >= 88:
        toc = struct.unpack("<q", scene[16:24])[0]
        if 88 <= toc < len(scene):
            return "usdc"
    raise ValueError("%s: its first file %s is not a USD scene (no #usda text layer or PXR-USDC crate)"
                     % (path, first.filename))


_USDA_TOKEN_RE = re.compile(
    r'\s+|#[^\n]*|"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\''
    r'|@@@[\s\S]*?@@@|@[^@\n]*@|<[^<>\n]*>|[A-Za-z_][\w:.]*|[()\[\]{}]|[^\s"\'@<#()\[\]{}A-Za-z_]+')
_USDA_PAIRS = {")": "(", "]": "[", "}": "{"}


def _usda_problem(text, facts=None):
    """None when a USDA layer reads as one: a #usda version line, then tokens USD knows (strings, asset and prim paths,
    words, numbers, punctuation) with every (), [] and {} closed by its own kind, and at least one prim declared:
    def, over or class, an optional type, a quoted name, optional metadata in (), then a { body }. Else the reason.
    Given a dict, facts receives what the layer declares: "types" (of the prims it defines), "points" (whether a points
    attribute holds values) and "assets" (the paths of the files it names)."""
    if not re.match(r"#usda \d+\.\d+[ \t]*\r?\n", text):
        return "has no #usda version line"
    stack, state, meta_depth, prims, pos = [], 0, 0, 0, 0
    types, assets, points, spec, seen_points = set(), [], False, None, 0
    while pos < len(text):
        m = _USDA_TOKEN_RE.match(text, pos)
        if not m:
            return "is not USD text (an unfinished string, asset path or prim path near character %d)" % pos
        tok, pos = m.group(0), m.end()
        if tok[0].isspace() or tok[0] == "#":
            continue
        if tok[0] == "@":
            assets.append(tok.strip("@"))
        # points = [ a value ], or points.timeSamples = { ... }
        if seen_points == 3 and tok != "]" or seen_points == 2 and tok == "{":
            points = True
        seen_points = (1 if tok in ("points", "points.timeSamples") else
                       2 if seen_points == 1 and tok == "=" else 3 if seen_points == 2 and tok == "[" else 0)
        if tok in "([{":
            stack.append(tok)
            if state == 3 and tok == "(":
                state, meta_depth = 4, len(stack)
            elif state in (3, 5) and tok == "{":
                prims, state = prims + 1, 0
            elif state != 4:
                state = 0
            continue
        if tok in ")]}":
            if not stack or stack.pop() != _USDA_PAIRS[tok]:
                return "is not USD text (a %s closes nothing it opened)" % tok
            if state == 4 and len(stack) == meta_depth - 1:
                state = 5
            elif state != 4:
                state = 0
            continue
        if state == 4:
            continue
        quoted = tok[0] in "\"'"
        if tok in ("def", "over", "class"):
            state, spec = 1, tok
        elif state == 1 and not quoted and (tok[0].isalpha() or tok[0] == "_"):
            state = 2
            if spec == "def":
                types.add(tok)
        elif state in (1, 2) and quoted:
            state = 3
        else:
            state = 0
    if stack:
        return "is not USD text (a %s is never closed)" % stack[-1]
    if not prims:
        return "declares no prim (nothing to show)"
    if facts is not None:
        facts.update(types=types, points=points, assets=assets)
    return None


# prims that draw: shapes with a size of their own, and prims drawn from their points
USD_SHAPES = {"Cube", "Sphere", "Cylinder", "Cylinder_1", "Cone", "Capsule", "Capsule_1", "Plane"}
USD_POINT_PRIMS = {"Mesh", "Points", "BasisCurves", "NurbsCurves", "HermiteCurves", "NurbsPatch", "TetMesh",
                   "PointInstancer"}
MAX_USD_LAYERS = 64


def _usda_geometry(path, z, first, scene):
    """"usda" when the USDA scene, or a USDA layer of the package it pulls in (a reference, payload or sublayer), defines
    geometry: a shape (Cube, Sphere and the like) or a Mesh, Points or curves prim whose points hold values;
    "usda-unread" when it does not but pulls in a layer not read here (a binary layer, one outside the package);
    ValueError when it holds no geometry at all, or a layer is damaged."""
    names = set(z.namelist())
    todo, seen, unread = [(first, scene)], {first}, False
    while todo:
        name, data = todo.pop()
        kind = "scene" if name == first else "layer"
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("%s: its USD %s %s is not UTF-8 text" % (path, kind, name))
        facts = {}
        problem = _usda_problem(text, facts)
        if problem:
            raise ValueError("%s: its USD %s %s %s" % (path, kind, name, problem))
        if facts["types"] & USD_SHAPES or (facts["types"] & USD_POINT_PRIMS and facts["points"]):
            return "usda"
        for asset in facts["assets"]:
            if not asset.lower().endswith(USD_EXTS):
                continue  # a texture or another file that is not a layer
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), asset))
            if target in seen:
                continue
            seen.add(target)
            if asset.startswith("/") or ":" in asset or target not in names or len(seen) > MAX_USD_LAYERS:
                unread = True
                continue
            info = z.getinfo(target)
            if info.file_size > MAX_JSON_CHUNK:
                unread = True
                continue
            try:
                data = z.read(info)
            except (zipfile.BadZipFile, zlib.error, EOFError):
                raise ValueError("%s: its USD layer %s is damaged (bad checksum); export the USDZ again" % (path, target))
            if data.startswith(b"#usda "):
                todo.append((target, data))
            else:
                unread = True  # a binary layer
    if unread:
        return "usda-unread"
    raise ValueError("%s: its USD scene %s holds no geometry (no Mesh with points, curves or shape prim), so AR Quick Look "
                     "would show nothing; export the USDZ again with the logo in it" % (path, first))


def video_snippet(path, args):
    if path.lower().endswith(".webm"):
        webm_ok(path)
    else:
        mp4_ok(path)
    info = ffprobe_info(path)
    if not info and path.lower().endswith((".mp4", ".mov", ".m4v")):
        info = mp4_info(path)
    info = info or {}
    w, h = info.get("width"), info.get("height")
    ext = os.path.splitext(path)[1].lower()
    mime = {".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm"}[ext]
    attrs = ['autoplay', 'muted', 'loop', 'playsinline', 'preload="metadata"']
    if w and h:
        attrs += ['width="%d"' % w, 'height="%d"' % h]
    if args.poster:
        attrs.append('poster="%s"' % html.escape(args.poster, quote=True))
    label = html.escape(args.alt or "Logo animation", quote=True)
    snippet = ('<video %s aria-label="%s" style="max-width:100%%;height:auto">\n'
               '  <source src="%s" type="%s">\n'
               '</video>' % (" ".join(attrs), label, html.escape(web_src(path, args.src_prefix), quote=True), mime))
    notes = ["muted and playsinline let the video start by itself on phones; loop suits the Loop motion."]
    if not args.poster:
        notes.append("Add --poster with a still (a PNG from the same tool) so the first frame shows while it loads.")
    if not info:
        notes.append("Size not read: install ffprobe (part of ffmpeg) or set the width and height by hand.")
    return snippet, {"width": w, "height": h, "duration_s": info.get("duration")}, notes


_PS_WORD_RE = re.compile(r"^-{0,2}[A-Za-z_][A-Za-z0-9_./:\\=-]*$")


def _ps_quote(arg):
    """One argument for PowerShell: as it is when plain, else in single quotes, where nothing is expanded (the dollar
    sign and the backtick stay as they are) and a single quote (PowerShell also counts the curly ones) is written
    twice."""
    if _PS_WORD_RE.match(arg):
        return arg
    return "'" + re.sub("(['\u2018\u2019\u201a\u201b])", r"\1\1", arg) + "'"


def _cmd_line(argv):
    """The command for cmd.exe: every argument in double quotes (where & | < > ^ are plain text), a trailing backslash
    doubled so it does not escape the closing quote; None when an argument holds % (cmd.exe expands it even inside
    quotes), a double quote or a line break."""
    if any(ch in a for a in argv for ch in '%"\r\n'):
        return None
    return " ".join('"%s"' % (a.rstrip("\\") + "\\" * (2 * (len(a) - len(a.rstrip("\\"))))) for a in argv)


def _commands(argv, windows=None, msystem=None):
    """The command to show, every argument quoted so file names are taken as they are: for sh, bash and zsh (also in
    Git Bash on Windows), else for PowerShell (& runs the program) and for cmd.exe, since which of the two runs it is
    not known here."""
    windows = os.name == "nt" if windows is None else windows
    msystem = os.environ.get("MSYSTEM", "") if msystem is None else msystem
    if not windows or msystem:
        return " ".join(shlex.quote(a) for a in argv)
    powershell = "& " + " ".join(_ps_quote(a) for a in argv)
    cmd = _cmd_line(argv)
    if cmd is None:
        return powershell + " (PowerShell; in cmd.exe run the email_copy_args list, a file name here holds % or \")"
    return powershell + " (PowerShell); in cmd.exe: " + cmd


def image_snippet(path, args):
    size = gif_png_size(path)
    if not size:
        raise ValueError("not a GIF or PNG file")
    w, h = size
    nbytes = os.path.getsize(path)
    show_w, show_h = w, h
    notes, extra = [], {}
    if args.use == "email":
        if w > EMAIL_MAX_WIDTH:
            show_w = EMAIL_MAX_WIDTH
            show_h = int(round(h * EMAIL_MAX_WIDTH / w))
        if nbytes > EMAIL_BUDGET_BYTES:
            copy = ["ffmpeg", "-i", path, "-vf", "fps=15,scale=%d:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]"
                    "paletteuse" % show_w, os.path.splitext(path)[0] + "-email.gif"]
            extra["email_copy_args"] = copy
            notes.append("%d KB: email signature images are best kept small (under 50 KB where you can). A smaller copy "
                         "at the shown width: %s" % (nbytes // 1024, _commands(copy)))
        notes.append("Upload the file to a public address (email cannot embed a local file) and use that address as src.")
    alt = html.escape(args.alt or "Logo", quote=True)
    snippet = '<img src="%s" alt="%s" width="%d" height="%d" loading="lazy" decoding="async">' % (
        html.escape(web_src(path, args.src_prefix), quote=True), alt, show_w, show_h)
    info = {"width": w, "height": h, "shown_width": show_w, "shown_height": show_h, "bytes": nbytes}
    info.update(extra)
    return snippet, info, notes


def model_snippet(path, args):
    ext = os.path.splitext(path)[1].lower()
    glb = path if ext == ".glb" else None
    usdz = args.usdz if ext == ".glb" else path
    if glb:
        glb_ok(glb)
    if usdz:
        if not os.path.isfile(usdz):
            raise ValueError("%s: the --usdz file does not exist" % usdz)
        scene = usdz_ok(usdz)
    alt = html.escape(args.alt or "Logo in 3D", quote=True)
    attrs = []
    if glb:
        attrs.append('src="%s"' % html.escape(web_src(glb, args.src_prefix), quote=True))
    if usdz:
        attrs.append('ios-src="%s"' % html.escape(web_src(usdz, args.src_prefix), quote=True))
    attrs += ['alt="%s"' % alt, "camera-controls", "auto-rotate", "ar", 'ar-modes="webxr scene-viewer quick-look"',
              'shadow-intensity="1"', 'style="width:100%;height:420px;background:transparent"']
    snippet = ('<script type="module" src="%s"></script>\n<model-viewer %s></model-viewer>' % (MODEL_VIEWER, " ".join(attrs)))
    notes = ["model-viewer is pinned to 4.4.0; keep the exact version so the page never changes by itself."]
    if not glb:
        notes.append("Add the GLB too (src) so Android and desktop browsers show the model; USDZ alone opens only on "
                     "iPhone and iPad.")
    if glb and not usdz:
        notes.append("Add --usdz with the USDZ export so iPhone and iPad open it in AR Quick Look.")
    info = {"glb": bool(glb), "usdz": bool(usdz)}
    if usdz:
        info["usdz_scene"] = {
            "usda": "a USDA scene with geometry (a Mesh with points or another shape prim)",
            "usda-unread": "a USDA scene whose geometry is in a layer not read here (a binary layer or one outside the "
                           "package; its contents are not read)",
            "usdc": "a binary USD scene (its header and table of contents checked; its contents are not read)"}[scene]
        if scene != "usda":
            notes.append("The USDZ package is checked (stored, aligned, a USD scene first); its %s is not read here, so "
                         "open the file on an iPhone or iPad once to see it in AR Quick Look."
                         % ("binary scene" if scene == "usdc" else "layer that holds the geometry"))
    return snippet, info, notes


def main(argv=None):
    p = argparse.ArgumentParser(prog="embed_snippet.py", description="Embed code for an exported 3D logo video, GIF, PNG, "
                                "GLB or USDZ, sized from the file.", epilog=EPILOG,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", help="the exported file")
    p.add_argument("--poster", help="video: the poster image's web path (written as given, not checked on disk)")
    p.add_argument("--usdz", help="GLB: the matching USDZ file on disk (must exist), for AR on iPhone and iPad")
    p.add_argument("--alt", help="the text that describes it, for example \"Acme logo turning in 3D\"")
    p.add_argument("--use", choices=["web", "email"], default="web", help="GIF or PNG: web page (default) or email signature")
    p.add_argument("--src-prefix", help="the web path the file is served from (default: the path without public/ or static/)")
    p.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    args = p.parse_args(argv)
    written = {}
    for option, value in (("--poster", args.poster), ("--src-prefix", args.src_prefix)):
        try:
            written[option], note = web_path_arg(value, option)
        except ValueError as e:
            sys.stderr.write("%s: %s\n" % (p.prog, e))
            return 2
        if note:
            sys.stderr.write("%s: %s\n" % (p.prog, note))
    args.poster, args.src_prefix = written["--poster"], written["--src-prefix"]

    path = args.file
    if not os.path.isfile(path):
        sys.stderr.write("embed_snippet.py: %s: file not found\n" % path)
        return 2
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext in (".mp4", ".m4v", ".mov", ".webm"):
            snippet, info, notes = video_snippet(path, args)
        elif ext in (".gif", ".png"):
            snippet, info, notes = image_snippet(path, args)
        elif ext in (".glb", ".usdz"):
            snippet, info, notes = model_snippet(path, args)
        else:
            sys.stderr.write("embed_snippet.py: %s: use an MP4, WebM, MOV, GIF, PNG, GLB or USDZ file (for STL or 3MF "
                             "run stl_info.py)\n" % path)
            return 2
    except (OSError, ValueError, struct.error, zipfile.BadZipFile) as e:
        sys.stderr.write("embed_snippet.py: %s: %s\n" % (path, e))
        return 2
    sys.stdout.write(json.dumps({"file": path.replace(os.sep, "/"), "info": info, "html": snippet, "notes": notes}, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
