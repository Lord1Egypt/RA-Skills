"""TrueType fonts for pdf_text.py: reads .ttf and .ttc (PATH:N picks a face), checks the embedding licence, finds an
installed font for characters the main one lacks, and subsets fonts so PDFs carry only the glyphs used."""
import os
import struct
import sys
import unicodedata

FONT_PATHS = [
    "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/calibri.ttf",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/noto/NotoSans-Regular.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/liberation-sans/LiberationSans-Regular.ttf"]
DIRS = ["C:/Windows/Fonts", "~/AppData/Local/Microsoft/Windows/Fonts", "/System/Library/Fonts", "/Library/Fonts",
        "~/Library/Fonts", "/usr/share/fonts", "/usr/local/share/fonts", "~/.local/share/fonts", "~/.fonts"]
PREFER = ["arialuni", "msgothic", "yugoth", "meiryo", "msyh", "simsun", "malgun", "ipag", "wqyzenhei", "droidsansfallback",
          "nirmala", "mangal", "notosans", "arial", "segoeui", "dejavusans", "freeserif"]
STYLE = ("bold", "italic", "oblique", "light", "thin", "black", "heavy", "semi", "demi", "condensed", "narrow", "mono")
TT = ("use a TrueType font (.ttf, or a .ttc of TrueType fonts) such as msgothic.ttc or msyh.ttc (Windows), "
      "Arial Unicode.ttf (Mac), ipag.ttf or wqy-zenhei.ttc (Linux)")
SUGGEST = {"CJK": ("Chinese, Japanese or Korean", TT[4:] + "; NotoSansCJK .ttc/.otf won't do (CFF outlines)"),
           "ARABIC": ("Arabic", "arial.ttf or NotoSansArabic-Regular.ttf"),
           "HEBREW": ("Hebrew", "arial.ttf or NotoSansHebrew-Regular.ttf"),
           "DEVANAGARI": ("Devanagari (Hindi)", "Nirmala.ttf or NotoSansDevanagari-Regular.ttf")}
for _w in ("HIRAGANA", "KATAKANA", "HANGUL", "BOPOMOFO", "IDEOGRAPHIC"):
    SUGGEST[_w] = SUGGEST["CJK"]
_CACHE, _NONE, _WARNED, _FILES = {}, set(), set(), []


class FontError(ValueError):
    pass


def warn(msg):
    if msg not in _WARNED:
        _WARNED.add(msg)
        sys.stderr.write(f"warning: {msg}\n")


def _sfnt(tables):
    tags, n = sorted(tables), len(tables)
    es = n.bit_length() - 1
    head, body = struct.pack(">IHHHH", 0x10000, n, 16 << es, es, 16 * n - (16 << es)), b""
    for t in tags:
        d = bytes(tables[t]) + b"\0" * (-len(tables[t]) % 4)
        cs = sum(struct.unpack(f">{len(d) // 4}I", d)) & 0xFFFFFFFF
        head += struct.pack(">4sIII", t.encode(), cs, 12 + 16 * n + len(body), len(tables[t]))
        body += d
    return head + body


def _comps(d):
    """(offset, glyph id) of each component of a composite glyph."""
    out, p = [], 10
    while p + 4 <= len(d):
        fl, g = struct.unpack(">HH", d[p:p + 4])
        out.append((p + 2, g))
        p += 4 + (4 if fl & 1 else 2) + (2 if fl & 8 else 4 if fl & 0x40 else 8 if fl & 0x80 else 0)
        if not fl & 0x20:
            break
    return out


class TTF:
    def __init__(self, spec):
        path, idx = spec, 0
        if not os.path.isfile(path) and ":" in spec and spec.rsplit(":", 1)[1].isdigit():
            path, idx = spec.rsplit(":", 1)[0], int(spec.rsplit(":", 1)[1])
        if not os.path.isfile(path):
            raise FontError("file not found")
        self.path, self.keep = path, {}
        with open(path, "rb") as f:
            head = f.read(12)
            if head[:4] == b"ttcf":
                n = struct.unpack(">I", head[8:12])[0]
                if idx >= n:
                    raise FontError(f"the collection holds {n} fonts; pick one with PATH:0 to PATH:{n - 1}")
                f.seek(12 + 4 * idx)
                f.seek(struct.unpack(">I", f.read(4))[0])
                head = f.read(12)
            n = struct.unpack(">H", head[4:6])[0] if len(head) == 12 else 0
            d = f.read(16 * n)
        self.t = {d[i:i + 4].decode("latin-1"): struct.unpack(">II", d[i + 8:i + 16]) for i in range(0, len(d) - 15, 16)}
        if head[:4] == b"OTTO" or "CFF " in self.t or "CFF2" in self.t:
            raise FontError("it has PostScript (CFF) outlines, which can't be embedded here; " + TT)
        for need in ("head", "hhea", "hmtx", "cmap", "maxp", "glyf", "loca"):
            if need not in self.t:
                raise FontError(f"not a usable TrueType font (no {need} table)")
        if "OS/2" in self.t:
            fs = struct.unpack(">H", self.tab("OS/2")[8:10])[0]
            if fs & 0xF == 2 or fs & 0x200:
                raise FontError("the font's licence doesn't allow embedding it in a PDF")
        h = self.tab("head")
        self.upem, self.bbox = struct.unpack(">H", h[18:20])[0], struct.unpack(">hhhh", h[36:44])
        hh = self.tab("hhea")
        self.ascent, self.descent = struct.unpack(">hh", hh[4:8])
        self.nh = struct.unpack(">H", hh[34:36])[0]
        self.ng = struct.unpack(">H", self.tab("maxp")[4:6])[0]
        self.adv = list(struct.unpack(f">{2 * self.nh}H", self.tab("hmtx")[:4 * self.nh])[::2]) or [0]
        self.cmap = self._cmap(self.tab("cmap"))
        nm = os.path.splitext(os.path.basename(path))[0] + (f"-{idx}" if idx else "")
        self.name = "".join(c for c in nm if c.isascii() and (c.isalnum() or c in "-_")) or "Font"
        self.spec = spec

    def tab(self, tag):
        if tag in self.keep:
            return self.keep[tag]
        o, n = self.t[tag]
        with open(self.path, "rb") as f:
            f.seek(o)
            d = f.read(n)
        if tag in ("glyf", "loca"):  # kept for the next PDF made with this font
            self.keep[tag] = d
        return d

    @staticmethod
    def _cmap(data):
        subs = {}
        for i in range(struct.unpack(">H", data[2:4])[0]):
            pid, eid, off = struct.unpack(">HHI", data[4 + 8 * i:12 + 8 * i])
            subs[(pid, eid)] = off
        for key in ((3, 10), (0, 4), (0, 6), (3, 1), (0, 3), (0, 1)):
            if key not in subs:
                continue
            o, m = subs[key], {}
            fmt = struct.unpack(">H", data[o:o + 2])[0]
            if fmt == 12:
                for g in range(struct.unpack(">I", data[o + 12:o + 16])[0]):
                    s, e, gid = struct.unpack(">III", data[o + 16 + 12 * g:o + 28 + 12 * g])
                    m.update((c, gid + c - s) for c in range(s, min(e, s + 70000) + 1))
                return m
            if fmt == 4:
                seg = struct.unpack(">H", data[o + 6:o + 8])[0] // 2
                ends = struct.unpack(f">{seg}H", data[o + 14:o + 14 + 2 * seg])
                st = o + 16 + 2 * seg
                starts = struct.unpack(f">{seg}H", data[st:st + 2 * seg])
                deltas = struct.unpack(f">{seg}h", data[st + 2 * seg:st + 4 * seg])
                ro = st + 4 * seg
                ranges = struct.unpack(f">{seg}H", data[ro:ro + 2 * seg])
                for i in range(seg):
                    for c in range(starts[i], min(ends[i], 0xFFFE) + 1):
                        if ranges[i] == 0:
                            g = (c + deltas[i]) & 0xFFFF
                        else:
                            p = ro + 2 * i + ranges[i] + 2 * (c - starts[i])
                            g = struct.unpack(">H", data[p:p + 2])[0] if p + 2 <= len(data) else 0
                            g = (g + deltas[i]) & 0xFFFF if g else 0
                        if g:
                            m[c] = g
                return m
        raise FontError("it has no Unicode character map")

    def width(self, gid):
        return self.adv[min(gid, len(self.adv) - 1)]

    def subset(self, gids):
        """A TrueType font holding glyph 0, the given glyphs and their components; returns (bytes, old->new id)."""
        hd, n = bytearray(self.tab("head")), self.ng
        lf = struct.unpack(">h", hd[50:52])[0]
        loca = struct.unpack(f">{n + 1}{'I' if lf else 'H'}", self.tab("loca")[:(n + 1) * (4 if lf else 2)])
        loca = loca if lf else [x * 2 for x in loca]
        glyf = self.tab("glyf")

        def comp(d):
            return len(d) > 10 and struct.unpack(">h", d[:2])[0] < 0
        keep, todo = set(), [0] + list(gids)
        while todo:
            i = todo.pop()
            if i not in keep and i < n:
                keep.add(i)
                d = glyf[loca[i]:loca[i + 1]]
                todo += [c for _, c in _comps(d)] if comp(d) else []
        order = sorted(keep)
        new = {o: i for i, o in enumerate(order)}
        gl, lo, hm = bytearray(), [], self.tab("hmtx")
        for o in order:
            d = bytearray(glyf[loca[o]:loca[o + 1]])
            for p, c in _comps(d) if comp(d) else []:
                d[p:p + 2] = struct.pack(">H", new.get(c, 0))
            lo.append(len(gl))
            gl += d + b"\0" * (-len(d) % 4)
        lo.append(len(gl))
        nh = self.nh
        lsb = [hm[4 * o + 2:4 * o + 4] if o < nh else hm[2 * nh + 2 * o:2 * nh + 2 * o + 2] for o in order]
        hd[8:12], hd[50:52] = b"\0" * 4, b"\0\1"
        hh, mp = bytearray(self.tab("hhea")), bytearray(self.tab("maxp"))
        hh[34:36] = mp[4:6] = struct.pack(">H", len(order))
        t = {"head": hd, "hhea": hh, "maxp": mp, "glyf": gl, "loca": struct.pack(f">{len(lo)}I", *lo),
             "cmap": struct.pack(">4HI8H", 0, 1, 3, 1, 12, 4, 24, 0, 2, 2, 0, 0, 0xFFFF) + struct.pack(">4H", 0, 0xFFFF, 1, 0),
             "hmtx": b"".join(struct.pack(">H", self.width(o)) + (s if len(s) == 2 else b"\0\0") for o, s in zip(order, lsb))}
        for k in ("cvt ", "fpgm", "prep"):
            if k in self.t:
                t[k] = self.tab(k)
        return _sfnt(t), new


def load(spec, loud=False):
    if spec not in _CACHE:
        try:
            _CACHE[spec] = TTF(spec)
        except (FontError, struct.error, OSError, IndexError, UnicodeDecodeError) as e:
            _CACHE[spec] = None
            if loud:
                warn(f"--font {spec}: {e if isinstance(e, FontError) else 'not a readable font file'}; using another font")
    return _CACHE[spec]


def find_font(path=None):
    """The --font font if usable (else a warning), otherwise the first usable default."""
    for p in ([path] if path else []) + FONT_PATHS:
        f = (p == path or os.path.exists(p)) and load(p, loud=p == path)
        if f:
            return f
    return None


def _font_files():
    if not _FILES:
        fs = set()
        for d in DIRS:
            for root, _, names in os.walk(os.path.expanduser(d)):
                fs.update(os.path.join(root, n) for n in names if n.lower().endswith((".ttf", ".ttc", ".otf")))

        def key(p):
            n = os.path.basename(p).lower().replace(" ", "").replace("-", "")
            return next((i for i, w in enumerate(PREFER) if w in n), len(PREFER)), any(w in n for w in STYLE), n
        _FILES.extend(sorted(fs, key=key) or [""])
    return _FILES


def fallback(cp, skip=()):
    """An installed TrueType font (embedding allowed) that has the character, or None."""
    if cp >> 7 in _NONE:
        return None
    for p in _font_files():
        f = p and p not in skip and load(p)
        if f and cp in f.cmap:
            return f
    _NONE.add(cp >> 7)
    return None


def hint(chars):
    """Which font to pass with --font for letters no installed font has."""
    need = {}
    for c in chars:
        w = unicodedata.name(c, "?")
        if w.split()[0] in SUGGEST:
            w = w.split()[0]
        for kw in (" LETTER", " SYLLABLE", " CHARACTER", " SIGN", " VOWEL", " DIGIT", " CAPITAL", " SMALL"):
            w = w.split(kw)[0]
        lab, ex = SUGGEST.get(w, (w.title(), "a matching Noto Sans .ttf font"))
        need[lab] = ex
    if not need:
        return ""
    return ("No usable installed font has " + ", ".join(need) + " letters; pass --font with a TrueType font that does: "
            + "; ".join(f"{k}: {v}" for k, v in need.items()) + ".")
