"""A small text-only PDF writer (standard library). Lays out paragraphs on A4 with wrapping, page breaks and page
numbers. Embeds (a subset of) a TrueType font found on the computer, adds installed fonts for scripts it lacks
(Chinese, Arabic...), orders right-to-left text and joins Arabic letters; without any font it uses Helvetica. Characters
no font has are written as their name in brackets for emoji ("[red heart]") or "?" otherwise, and counted.

    doc = PdfDoc()                  # or PdfDoc(font_path="C:/Windows/Fonts/msgothic.ttc:0")
    doc.text("Title", size=16, bold=True); doc.text("Body...", size=10, indent=12, color=(0.3, 0.3, 0.3))
    doc.rule(); doc.space(8); info = doc.save("out.pdf")   # {'pages':, 'font':, 'replaced':, 'hint':}
"""
import struct
import unicodedata
import zlib

from pdf_fonts import fallback, find_font, hint, warn

DROP = {0x200B, 0x200C, 0x200D, 0x200E, 0x200F, 0x2060, 0xFE0E, 0xFE0F, 0xFEFF}
# Helvetica widths for ASCII 32..126 (per 1000 em); other WinAnsi characters use 556.
HELV = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278] + [556] * 10 + \
       [278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778,
        667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556,
        278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334,
        260, 334, 584]
MIRROR = dict(zip("()[]{}<>«»", ")(][}{><»«"))
FORMS, LIG = {}, {}  # Arabic letter -> {form: presentation char}; (alef, form) -> lam-alef ligature
for _cp in list(range(0xFE70, 0xFF00)) + list(range(0xFB50, 0xFC00)):
    _d = unicodedata.decomposition(chr(_cp)).split()
    if len(_d) == 2 and _d[0] in ("<isolated>", "<final>", "<initial>", "<medial>"):
        FORMS.setdefault(chr(int(_d[1], 16)), {}).setdefault(_d[0][1:-1], chr(_cp))
    elif len(_d) == 3 and _d[1] == "0644" and _cp > 0xFEF4:
        LIG[(chr(int(_d[2], 16)), _d[0][1:-1])] = chr(_cp)


def _jpeg_size(b):
    """(width, height, components) from a JPEG's SOF marker, or None."""
    if b[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 < len(b):
        if b[i] != 0xFF:
            i += 1
            continue
        mk = b[i + 1]
        if mk in (0xD8, 0x01) or 0xD0 <= mk <= 0xD7:
            i += 2
            continue
        ln = struct.unpack(">H", b[i + 2:i + 4])[0]
        if mk in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", b[i + 5:i + 9])
            return w, h, b[i + 9]
        i += 2 + ln
    return None


def shape(s, has=lambda c: True):
    """Arabic letters to their joined presentation forms (initial, medial, final, isolated, lam-alef)."""
    if not any("\u0600" <= c <= "\u06ff" for c in s):
        return s
    out, i, n = [], 0, len(s)

    def nb(j, step):
        j += step
        while 0 <= j < n and unicodedata.category(s[j]) == "Mn":
            j += step
        return s[j] if 0 <= j < n else ""

    def dual(c):
        return c == "\u0640" or "medial" in FORMS.get(c, ())
    while i < n:
        c, f = s[i], FORMS.get(s[i])
        if not f:
            out.append(c)
            i += 1
            continue
        a = dual(nb(i, -1)) and "final" in f
        lig = c == "\u0644" and i + 1 < n and LIG.get((s[i + 1], "final" if a else "isolated"))
        if lig and has(lig):
            out.append(lig)
            i += 2
            continue
        x = nb(i, 1)
        b = "initial" in f and (x == "\u0640" or "final" in FORMS.get(x, ()))
        g = f.get(("medial" if b else "final") if a else ("initial" if b else "isolated"), c)
        out.append(g if has(g) else c)
        i += 1
    return "".join(out)


def visual(s):
    """Basic bidi for one line: (text in drawing order, right-to-left line?). Numbers and Latin keep their order."""
    k = []
    for c in s:
        b = unicodedata.bidirectional(c)
        k.append("R" if b in ("R", "AL") else "EN" if b in ("EN", "AN") else b if b in ("L", "ES", "CS", "ET") else "")
    if "R" not in k:
        return s, False
    n = len(k)
    for i in range(1, n - 1):
        if k[i] in ("ES", "CS") and k[i - 1] == k[i + 1] == "EN":
            k[i] = "EN"
    for rng in (range(n), range(n - 1, -1, -1)):
        prev = ""
        for i in rng:
            if k[i] == "ET" and prev == "EN":
                k[i] = "EN"
            prev = k[i]
    base = next(x for x in k if x in ("L", "R"))
    last = base
    for i in range(n):
        if k[i] in ("L", "R"):
            last = k[i]
        elif k[i] == "EN" and last == "L":
            k[i] = "L"
    i = 0
    while i < n:
        if k[i] in ("L", "R", "EN"):
            i += 1
            continue
        j = i
        while j < n and k[j] not in ("L", "R", "EN"):
            j += 1
        a = "R" if i and k[i - 1] in ("R", "EN") else k[i - 1] if i else base
        b = "R" if j < n and k[j] in ("R", "EN") else k[j] if j < n else base
        k[i:j] = [a if a == b else base] * (j - i)
        i = j
    lv = [{"L": 2 if base == "R" else 0, "R": 1, "EN": 2}[x] for x in k]
    ch = [MIRROR.get(c, c) if v % 2 else c for c, v in zip(s, lv)]
    for lev in range(max(lv), 0, -1):
        i = 0
        while i < n:
            j = i
            while j < n and lv[j] >= lev:
                j += 1
            if j > i:
                ch[i:j], lv[i:j] = ch[i:j][::-1], lv[i:j][::-1]
            i = max(j, i + 1)
    return "".join(ch), base == "R"


class PdfDoc:
    W, H, M = 595.28, 841.89, 50

    def __init__(self, font_path=None, title="", footer=""):
        self.fonts = [find_font(font_path)]  # index 0 None = Helvetica
        self.font_path = self.fonts[0] and self.fonts[0].spec
        self.title, self.footer = title, footer
        self.pages, self.ops, self.y = [], [], None
        self.used, self.fi, self.cw, self.missing = [{}], {}, {}, set()
        self.replaced = 0
        self.images = []
        self._new_page()

    # --- text shaping -------------------------------------------------------------------------------------------
    def _pick(self, ch):
        """Index of the font that draws ch (adding an installed one if needed), or None."""
        if ch not in self.fi:
            cp, r = ord(ch), None
            for i, f in enumerate(self.fonts):
                if f and cp in f.cmap or i == 0 and not f and ch.encode("cp1252", "ignore"):
                    r = i
                    break
            if r is None and cp > 127 and unicodedata.category(ch)[0] in "LMNP":
                f = fallback(cp, {x.path for x in self.fonts if x})
                if f:
                    self.fonts.append(f)
                    self.used.append({})
                    r = len(self.fonts) - 1
            self.fi[ch] = r
        return self.fi[ch]

    def _has(self, ch):
        return self._pick(ch) is not None

    def _clean(self, s):
        out = []
        for ch in shape(s.replace("\t", "    "), self._has):
            cp = ord(ch)
            if ch != "\n" and (cp in DROP or 0x1F3FB <= cp <= 0x1F3FF or unicodedata.category(ch) in ("Cc", "Cf")):
                continue
            if ch == "\n" or self._has(ch):
                out.append(ch)
                continue
            self.replaced += 1
            name = unicodedata.name(ch, "")
            if unicodedata.category(ch)[0] in "LMN":
                self.missing.add(ch)
            rep = f"[{name.lower()}]" if name and unicodedata.category(ch) == "So" else "?"
            out.append(rep if all(self._has(c) for c in rep) else "?")
        return "".join(out)

    def _w(self, s, size):
        t = 0
        for c in s:
            if c not in self.cw:
                i, o = self._pick(c), ord(c)
                f = self.fonts[i or 0]
                self.cw[c] = f.width(f.cmap.get(o, 0)) * 1000 / f.upem if f else HELV[o - 32] if 32 <= o <= 126 else 556
            t += self.cw[c]
        return t * size / 1000

    def _enc(self, s, size):
        runs = []
        for c in s:
            i = self._pick(c) or 0
            if runs and runs[-1][0] == i:
                runs[-1][1].append(c)
            else:
                runs.append((i, [c]))
        out = []
        for i, cs in runs:
            f = self.fonts[i]
            if f:
                gids = [f.cmap.get(ord(c), 0) for c in cs]
                self.used[i].update(zip(gids, cs))
                code = "<" + "".join(f"{g:04X}" for g in gids) + ">"
            else:
                b = "".join(cs).encode("cp1252", "replace").decode("latin-1")
                code = "(" + b.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ")"
            out.append(f"/F{i} {size} Tf {code} Tj")
        return " ".join(out)

    # --- layout -------------------------------------------------------------------------------------------------
    def _new_page(self):
        if self.ops:
            self.pages.append(self.ops)
        self.ops, self.y = [], self.H - self.M

    def _wrap(self, text, size, width):
        lines = []
        for para in text.split("\n"):
            words, cur = para.split(" "), ""
            for w in words:
                cand = w if not cur else cur + " " + w
                if self._w(cand, size) <= width:
                    cur = cand
                    continue
                if cur:
                    lines.append(cur)
                while self._w(w, size) > width and len(w) > 1:  # break a very long word
                    k = len(w)
                    while k > 1 and self._w(w[:k], size) > width:
                        k -= 1
                    lines.append(w[:k])
                    w = w[k:]
                cur = w
            lines.append(cur)
        return lines

    def text(self, s, size=10, indent=0, color=(0, 0, 0), bold=False, gap=2, right=0):
        s = self._clean(str(s))
        lead, width = size * 1.3, self.W - 2 * self.M - indent - right
        for line in self._wrap(s, size, width):
            if self.y - lead < self.M + 20:
                self._new_page()
            self.y -= lead
            vis, rtl = visual(line)
            x = self.M + indent + (width - self._w(line, size) if rtl else 0)
            c = " ".join(f"{v:.2f}" for v in color)
            self.ops.append(f"BT {c} rg {c} RG {'2 Tr 0.3 w' if bold else '0 Tr'} {x:.2f} {self.y:.2f} Td {self._enc(vis, size)} ET")
        self.y -= gap

    def space(self, h):
        self.y -= h
        if self.y < self.M + 20:
            self._new_page()

    def rule(self, color=(0.8, 0.8, 0.8)):
        self.space(4)
        self.ops.append(f"{color[0]} {color[1]} {color[2]} RG 0.5 w {self.M} {self.y:.2f} m {self.W - self.M} {self.y:.2f} l S")
        self.space(6)

    def image(self, jpeg, max_w=260, max_h=260, indent=0):
        """Place a JPEG (passed through as-is). Returns False for anything that isn't a baseline/progressive JPEG."""
        size = _jpeg_size(jpeg)
        if not size:
            return False
        w, h, comps = size
        scale = min(max_w / w, max_h / h, 1.0)
        dw, dh = w * scale, h * scale
        if self.y - dh < self.M + 20:
            self._new_page()
        self.y -= dh + 2
        self.images.append((jpeg, w, h, comps))
        self.ops.append(f"q {dw:.2f} 0 0 {dh:.2f} {self.M + indent:.2f} {self.y:.2f} cm /Im{len(self.images)} Do Q")
        self.y -= 4
        return True

    def need(self, h):
        """Start a new page unless h points still fit."""
        if self.y - h < self.M + 20:
            self._new_page()

    # --- file ---------------------------------------------------------------------------------------------------
    def save(self, path):
        pages = self.pages + ([self.ops] if self.ops else [])
        foot = []
        for i, ops in enumerate(pages, 1):
            txt = self._clean(f"{self.footer}  ·  page {i} of {len(pages)}" if self.footer else f"page {i} of {len(pages)}")
            foot.append(ops + [f"BT 0.5 0.5 0.5 rg 0 Tr {self.M} 28 Td {self._enc(visual(txt)[0], 8)} ET"])
        objs = []

        def add(body):
            objs.append(body)
            return len(objs)

        def stream(raw, extra=""):
            z = zlib.compress(raw)
            return b"<< /Length %d /Filter /FlateDecode %s>>\nstream\n" % (len(z), extra.encode()) + z + b"\nendstream"

        fonts = " ".join(f"/F{i} {self._font_objects(add, stream, f, u)} 0 R" for i, (f, u) in enumerate(zip(self.fonts, self.used))
                         if u or not i)
        imgs = []
        for data, w, h, comps in self.images:
            cs = {1: "/DeviceGray", 3: "/DeviceRGB", 4: "/DeviceCMYK"}.get(comps, "/DeviceRGB")
            dec = " /Decode [1 0 1 0 1 0 1 0]" if comps == 4 else ""
            imgs.append(add(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace %s /BitsPerComponent 8%s "
                            b"/Filter /DCTDecode /Length %d >>\nstream\n" % (w, h, cs.encode(), dec.encode(), len(data)) + data + b"\nendstream"))
        xobj = (" /XObject << " + " ".join(f"/Im{i} {o} 0 R" for i, o in enumerate(imgs, 1)) + " >>") if imgs else ""
        kids = []
        pages_id = len(objs) + 1 + 2 * len(foot)  # reserved below
        for ops in foot:
            c = add(stream("\n".join(ops).encode("latin-1")))
            kids.append(add(f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {self.W} {self.H}] "
                            f"/Resources << /Font << {fonts} >>{xobj} >> /Contents {c} 0 R >>".encode()))
        assert add(f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>".encode()) == pages_id
        info = add(("<< /Producer (pdf_text.py) /Title <FEFF" + self.title.encode("utf-16-be").hex().upper() + "> >>").encode())
        cat = add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode())
        out = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
        offs = []
        for i, body in enumerate(objs, 1):
            offs.append(len(out))
            out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
        x = len(out)
        out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
        out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offs)
        out += f"trailer\n<< /Size {len(objs) + 1} /Root {cat} 0 R /Info {info} 0 R >>\nstartxref\n{x}\n%%EOF\n".encode()
        open(path, "wb").write(bytes(out))
        names = [f.spec for f, u in zip(self.fonts, self.used) if f and u]
        tip = hint(self.missing)
        if tip:
            warn(tip)
        return {"pages": len(pages), "font": ", ".join(names) or "Helvetica (built in)", "replaced": self.replaced, "hint": tip}

    @staticmethod
    def _font_objects(add, stream, f, used):
        if not f:
            return add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        k, cids = 1000 / f.upem, sorted(used)
        data, new = f.subset(cids)
        crc = zlib.crc32(data)
        name = "".join(chr(65 + (crc >> 5 * i) % 26) for i in range(6)) + "+" + f.name
        ff = add(stream(data, f"/Length1 {len(data)} "))
        desc = add((f"<< /Type /FontDescriptor /FontName /{name} /Flags 32 /FontBBox [{' '.join(str(int(v * k)) for v in f.bbox)}] "
                    f"/ItalicAngle 0 /Ascent {int(f.ascent * k)} /Descent {int(f.descent * k)} /CapHeight {int(f.ascent * k)} "
                    f"/StemV 80 /FontFile2 {ff} 0 R >>").encode())
        gmap = bytearray(2 * (cids[-1] + 1 if cids else 1))
        for c in cids:
            gmap[2 * c:2 * c + 2] = struct.pack(">H", new.get(c, 0))
        w = " ".join(f"{g} [{int(f.width(g) * k)}]" for g in cids)
        cid = add((f"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /{name} /CIDSystemInfo << /Registry (Adobe) /Ordering "
                   f"(Identity) /Supplement 0 >> /FontDescriptor {desc} 0 R /W [{w}] /CIDToGIDMap {add(stream(bytes(gmap)))} 0 R >>").encode())
        cmap = ["/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) "
                "/Supplement 0 >> def /CMapName /Adobe-Identity-UCS def /CMapType 2 def 1 begincodespacerange <0000> <FFFF> endcodespacerange"]
        for i in range(0, len(cids), 100):
            chunk = cids[i:i + 100]
            cmap += [f"{len(chunk)} beginbfchar"] + [f"<{g:04X}> <{used[g].encode('utf-16-be').hex().upper()}>" for g in chunk] + ["endbfchar"]
        cmap += ["endcmap CMapName currentdict /CMap defineresource pop end end"]
        return add(f"<< /Type /Font /Subtype /Type0 /BaseFont /{name} /Encoding /Identity-H /DescendantFonts [{cid} 0 R] "
                   f"/ToUnicode {add(stream(chr(10).join(cmap).encode()))} 0 R >>".encode())
