"""A small text-only PDF writer (standard library). Lays out paragraphs on A4 with wrapping, page breaks and page
numbers. Embeds a TrueType font found on the computer (Arial, Segoe UI, DejaVu, Noto, Liberation...) so any
language prints; without one it falls back to Helvetica, which covers Western European text only. Characters
the font lacks are written as their name in brackets for emoji ("[red heart]") or "?" otherwise, and counted.

    doc = PdfDoc()                  # or PdfDoc(font_path="C:/Windows/Fonts/arial.ttf")
    doc.text("Title", size=16, bold=True); doc.text("Body...", size=10, indent=12, color=(0.3, 0.3, 0.3))
    doc.rule(); doc.space(8); info = doc.save("out.pdf")   # {'pages':, 'font':, 'replaced':}
"""
import os
import struct
import unicodedata
import zlib

FONT_PATHS = [
    "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/calibri.ttf",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/noto/NotoSans-Regular.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/liberation-sans/LiberationSans-Regular.ttf"]
DROP = {0x200B, 0x200C, 0x200D, 0x200E, 0x200F, 0x2060, 0xFE0E, 0xFE0F, 0xFEFF}
# Helvetica widths for ASCII 32..126 (per 1000 em); other WinAnsi characters use 556.
HELV = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278] + [556] * 10 + \
       [278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778,
        667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556,
        278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334,
        260, 334, 584]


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


class TTF:
    def __init__(self, path):
        data = open(path, "rb").read()
        if data[:4] == b"ttcf" or data[:4] == b"OTTO":
            raise ValueError("font collections and CFF fonts aren't supported")
        n = struct.unpack(">H", data[4:6])[0]
        t = {}
        for i in range(n):
            tag, _, off, ln = struct.unpack(">4sIII", data[12 + 16 * i:28 + 16 * i])
            t[tag.decode("latin-1")] = (off, ln)
        for need in ("head", "hhea", "hmtx", "cmap", "maxp"):
            if need not in t:
                raise ValueError(f"font has no {need} table")
        if "OS/2" in t:
            fs = struct.unpack(">H", data[t["OS/2"][0] + 8:t["OS/2"][0] + 10])[0]
            if fs & 0x000F == 0x0002:
                raise ValueError("font licence doesn't allow embedding")
        h = t["head"][0]
        self.upem = struct.unpack(">H", data[h + 18:h + 20])[0]
        self.bbox = struct.unpack(">hhhh", data[h + 36:h + 44])
        hh = t["hhea"][0]
        self.ascent, self.descent = struct.unpack(">hh", data[hh + 4:hh + 8])
        nh = struct.unpack(">H", data[hh + 34:hh + 36])[0]
        mo = t["hmtx"][0]
        self.adv = [struct.unpack(">H", data[mo + 4 * i:mo + 4 * i + 2])[0] for i in range(nh)]
        self.cmap = self._cmap(data, t["cmap"][0])
        self.data = data
        self.name = os.path.splitext(os.path.basename(path))[0].replace(" ", "")

    @staticmethod
    def _cmap(data, base):
        n = struct.unpack(">H", data[base + 2:base + 4])[0]
        subs = {}
        for i in range(n):
            pid, eid, off = struct.unpack(">HHI", data[base + 4 + 8 * i:base + 12 + 8 * i])
            subs[(pid, eid)] = base + off
        for key in ((3, 10), (0, 4), (0, 6), (3, 1), (0, 3), (0, 1)):
            if key not in subs:
                continue
            o = subs[key]
            fmt = struct.unpack(">H", data[o:o + 2])[0]
            m = {}
            if fmt == 12:
                ng = struct.unpack(">I", data[o + 12:o + 16])[0]
                for g in range(ng):
                    s, e, gid = struct.unpack(">III", data[o + 16 + 12 * g:o + 28 + 12 * g])
                    for c in range(s, min(e, s + 70000) + 1):
                        m[c] = gid + c - s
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
                    for c in range(starts[i], ends[i] + 1):
                        if c == 0xFFFF:
                            continue
                        if ranges[i] == 0:
                            g = (c + deltas[i]) & 0xFFFF
                        else:
                            p = ro + 2 * i + ranges[i] + 2 * (c - starts[i])
                            g = struct.unpack(">H", data[p:p + 2])[0]
                            g = (g + deltas[i]) & 0xFFFF if g else 0
                        if g:
                            m[c] = g
                return m
        raise ValueError("font has no Unicode character map")

    def width(self, gid):
        return self.adv[gid] if gid < len(self.adv) else self.adv[-1]


def find_font(path=None):
    for p in ([path] if path else []) + FONT_PATHS:
        if p and os.path.exists(p):
            try:
                return TTF(p), p
            except (ValueError, struct.error, OSError):
                continue
    return None, None


class PdfDoc:
    W, H, M = 595.28, 841.89, 50

    def __init__(self, font_path=None, title="", footer=""):
        self.font, self.font_path = find_font(font_path)
        self.title, self.footer = title, footer
        self.pages, self.ops, self.y = [], [], None
        self.used = {}
        self.replaced = 0
        self.images = []
        self._new_page()

    # --- text shaping -------------------------------------------------------------------------------------------
    def _clean(self, s):
        out = []
        for ch in s.replace("\t", "    "):
            cp = ord(ch)
            if ch == "\n":
                out.append(ch)
                continue
            if cp in DROP or 0x1F3FB <= cp <= 0x1F3FF or unicodedata.category(ch) in ("Cc", "Cf") and ch != "\n":
                continue
            if self._has(ch):
                out.append(ch)
                continue
            self.replaced += 1
            name = unicodedata.name(ch, "")
            rep = f"[{name.lower()}]" if name and unicodedata.category(ch) == "So" else "?"
            out.append(rep if all(self._has(c) for c in rep) else "?")
        return "".join(out)

    def _has(self, ch):
        if self.font:
            return ord(ch) in self.font.cmap
        try:
            ch.encode("cp1252")
            return True
        except UnicodeEncodeError:
            return False

    def _w(self, s, size):
        if self.font:
            f = self.font
            return sum(f.width(f.cmap.get(ord(c), 0)) for c in s) * size / f.upem
        return sum(HELV[ord(c) - 32] if 32 <= ord(c) <= 126 else 556 for c in s) * size / 1000

    def _enc(self, s):
        if self.font:
            gids = []
            for c in s:
                g = self.font.cmap.get(ord(c), 0)
                self.used[g] = c
                gids.append(g)
            return "<" + "".join(f"{g:04X}" for g in gids) + ">"
        b = s.encode("cp1252", "replace")
        return "(" + b.decode("latin-1").replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ")"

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
        lead = size * 1.3
        for line in self._wrap(s, size, self.W - 2 * self.M - indent - right):
            if self.y - lead < self.M + 20:
                self._new_page()
            self.y -= lead
            mode = "2 Tr 0.3 w" if bold else "0 Tr"
            self.ops.append(f"BT {color[0]:.2f} {color[1]:.2f} {color[2]:.2f} rg {color[0]:.2f} {color[1]:.2f} "
                            f"{color[2]:.2f} RG {mode} /F1 {size} Tf {self.M + indent:.2f} {self.y:.2f} Td {self._enc(line)} Tj ET")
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
            foot.append(ops + [f"BT 0.5 0.5 0.5 rg 0 Tr /F1 8 Tf {self.M} 28 Td {self._enc(txt)} Tj ET"])
        objs = []

        def add(body):
            objs.append(body)
            return len(objs)

        def stream(raw, extra=""):
            z = zlib.compress(raw)
            return b"<< /Length %d /Filter /FlateDecode %s>>\nstream\n" % (len(z), extra.encode()) + z + b"\nendstream"

        font_id = self._font_objects(add, stream)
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
                            f"/Resources << /Font << /F1 {font_id} 0 R >>{xobj} >> /Contents {c} 0 R >>".encode()))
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
        return {"pages": len(pages), "font": self.font_path or "Helvetica (built in)", "replaced": self.replaced}

    def _font_objects(self, add, stream):
        if not self.font:
            return add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        f = self.font
        k = 1000 / f.upem
        ff = add(stream(f.data, f"/Length1 {len(f.data)} "))
        desc = add((f"<< /Type /FontDescriptor /FontName /{f.name} /Flags 32 /FontBBox [{' '.join(str(int(v * k)) for v in f.bbox)}] "
                    f"/ItalicAngle 0 /Ascent {int(f.ascent * k)} /Descent {int(f.descent * k)} /CapHeight {int(f.ascent * k)} "
                    f"/StemV 80 /FontFile2 {ff} 0 R >>").encode())
        used = sorted(self.used)
        w = " ".join(f"{g} [{int(f.width(g) * k)}]" for g in used)
        cid = add((f"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /{f.name} /CIDSystemInfo << /Registry (Adobe) "
                   f"/Ordering (Identity) /Supplement 0 >> /FontDescriptor {desc} 0 R /W [{w}] /CIDToGIDMap /Identity >>").encode())
        cmap = ["/CIDInit /ProcSet findresource begin", "12 dict begin", "begincmap",
                "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def", "/CMapName /Adobe-Identity-UCS def",
                "/CMapType 2 def", "1 begincodespacerange", "<0000> <FFFF>", "endcodespacerange"]
        pairs = [(g, self.used[g]) for g in used]
        for i in range(0, len(pairs), 100):
            chunk = pairs[i:i + 100]
            cmap.append(f"{len(chunk)} beginbfchar")
            cmap += [f"<{g:04X}> <{c.encode('utf-16-be').hex().upper()}>" for g, c in chunk]
            cmap.append("endbfchar")
        cmap += ["endcmap", "CMapName currentdict /CMap defineresource pop", "end", "end"]
        tu = add(stream("\n".join(cmap).encode()))
        return add(f"<< /Type /Font /Subtype /Type0 /BaseFont /{f.name} /Encoding /Identity-H /DescendantFonts [{cid} 0 R] "
                   f"/ToUnicode {tu} 0 R >>".encode())
