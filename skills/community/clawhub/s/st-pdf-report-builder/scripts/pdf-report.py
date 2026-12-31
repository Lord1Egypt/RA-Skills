#!/usr/bin/env python3
"""Сборка PDF-отчёта из Markdown, CSV или JSON — только стандартная библиотека.

Использование:
    python3 pdf-report-builder-builder.py --md report.md --out report.pdf
    python3 pdf-report-builder-builder.py --data data.csv --out report.pdf --title "Отчёт"
    python3 pdf-report-builder-builder.py --demo

Что делает:
  * читает Markdown (заголовки, списки, таблицы, абзацы), CSV или JSON;
  * верстает страницы A4, кириллица — встроенным шрифтом DejaVu Sans;
  * пишет валидный PDF (проверяется pdftotext) и печатает сводку.

Сеть, API-ключи и внешние пакеты не нужны.
"""
from __future__ import annotations
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))

import argparse
import csv
import json
import struct
import zlib
from pathlib import Path

PAGE_W, PAGE_H = 595.0, 842.0
MARGIN = 48.0
LINE_GAP = 4.0

DEMO_MD = """# Отчёт по продажам за ноябрь

## Ключевые цифры

- Выручка: 42 300 000 ₽
- Сделок: 316
- Средний чек: 133 860 ₽
- Возвраты: 2,7 % (было 4,1 %)

## Итоги

Выручка выросла на 18 % к прошлому месяцу при росте числа сделок на 24 %.
Средний чек снизился на 5 %, что связано с ростом доли студийных объектов.

| Объект | Цена | Площадь |
|---|---|---|
| Объект А | 8 900 000 ₽ | 58 м² |
| Объект Б | 5 400 000 ₽ | 34 м² |
"""


# ---------------------------------------------------------------- шрифт (TTF)

class TrueType:
    """Минимальный разбор TTF: cmap (unicode -> glyph id) и ширины глифов."""

    def __init__(self, data: bytes):
        self.data = data
        num_tables = struct.unpack(">H", data[4:6])[0]
        self.tables = {}
        for i in range(num_tables):
            off = 12 + i * 16
            tag = data[off:off + 4].decode("latin-1")
            t_off, t_len = struct.unpack(">II", data[off + 8:off + 16])
            self.tables[tag] = (t_off, t_len)
        head_off = self.tables["head"][0]
        self.units_per_em = struct.unpack(">H", data[head_off + 18:head_off + 20])[0]
        hhea_off = self.tables["hhea"][0]
        self.ascender = struct.unpack(">h", data[hhea_off + 4:hhea_off + 6])[0]
        self.descender = struct.unpack(">h", data[hhea_off + 6:hhea_off + 8])[0]
        num_h = struct.unpack(">H", data[hhea_off + 34:hhea_off + 36])[0]
        hmtx_off = self.tables["hmtx"][0]
        self.advances = []
        for i in range(num_h):
            self.advances.append(struct.unpack(">H", data[hmtx_off + i * 4:hmtx_off + i * 4 + 2])[0])
        self.cmap = self._read_cmap()

    def _read_cmap(self) -> dict:
        data = self.data
        base = self.tables["cmap"][0]
        n = struct.unpack(">H", data[base + 2:base + 4])[0]
        best = None
        for i in range(n):
            off = base + 4 + i * 8
            pid, eid = struct.unpack(">HH", data[off:off + 4])
            sub = base + struct.unpack(">I", data[off + 4:off + 8])[0]
            fmt = struct.unpack(">H", data[sub:sub + 2])[0]
            rank = {(3, 10): 3, (0, 6): 3, (0, 4): 2, (3, 1): 1, (0, 3): 1}.get((pid, eid), 0)
            if rank and (best is None or rank > best[0]):
                best = (rank, sub, fmt)
        if best is None:
            raise ValueError("В шрифте нет таблицы cmap")
        _, sub, fmt = best
        if fmt == 4:
            return self._cmap4(sub)
        if fmt == 12:
            return self._cmap12(sub)
        raise ValueError("Неподдерживаемая версия cmap: %d" % fmt)

    def _cmap4(self, sub: int) -> dict:
        data = self.data
        seg_x2 = struct.unpack(">H", data[sub + 6:sub + 8])[0]
        seg = seg_x2 // 2
        end_off = sub + 14
        start_off = end_off + seg_x2 + 2
        delta_off = start_off + seg_x2
        range_off = delta_off + seg_x2
        ends = struct.unpack(">%dH" % seg, data[end_off:end_off + seg_x2])
        starts = struct.unpack(">%dH" % seg, data[start_off:start_off + seg_x2])
        deltas = struct.unpack(">%dh" % seg, data[delta_off:delta_off + seg_x2])
        ranges = struct.unpack(">%dH" % seg, data[range_off:range_off + seg_x2])
        out = {}
        for i in range(seg):
            for c in range(starts[i], min(ends[i], 0xFFFF) + 1):
                if ranges[i] == 0:
                    gid = (c + deltas[i]) & 0xFFFF
                else:
                    gi = range_off + i * 2 + ranges[i] + (c - starts[i]) * 2
                    if gi + 2 > len(data):
                        continue
                    gid = struct.unpack(">H", data[gi:gi + 2])[0]
                    if gid:
                        gid = (gid + deltas[i]) & 0xFFFF
                if gid:
                    out[c] = gid
        return out

    def _cmap12(self, sub: int) -> dict:
        data = self.data
        n = struct.unpack(">I", data[sub + 12:sub + 16])[0]
        out = {}
        off = sub + 16
        for _ in range(n):
            start, end, gid = struct.unpack(">III", data[off:off + 12])
            off += 12
            for i, c in enumerate(range(start, end + 1)):
                out[c] = gid + i
        return out

    def gid(self, ch: str) -> int:
        return self.cmap.get(ord(ch), 0)

    def width(self, ch: str) -> float:
        g = self.gid(ch)
        if g == 0 or not self.advances:
            return self.units_per_em * 0.55
        idx = g if g < len(self.advances) else len(self.advances) - 1
        return self.advances[idx] * 1000.0 / self.units_per_em


def load_font(script_dir: Path) -> TrueType:
    candidates = [
        script_dir.parent.parent / "fonts" / "DejaVuSans.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/dejavu/DejaVuSans.ttf"),
    ]
    for p in candidates:
        if p.exists():
            return TrueType(p.read_bytes())
    raise SystemExit("Не найден шрифт DejaVuSans.ttf (ожидался в fonts/ или в /usr/share/fonts)")


# ------------------------------------------------------------------ разбор входа

def parse_markdown(text: str) -> list:
    """Markdown -> список блоков: ('h', level, text) | ('p', text) | ('li', text) | ('table', rows)."""
    blocks = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("#"):
            level = len(stripped) - len(stripped.lstrip("#"))
            blocks.append(("h", min(level, 3), stripped[level:].strip()))
            i += 1
            continue
        if stripped.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(set(c) <= set("-: ") and c for c in cells):
                    rows.append(cells)
                i += 1
            if rows:
                blocks.append(("table", rows))
            continue
        if stripped.startswith(("- ", "* ", "• ")):
            blocks.append(("li", stripped[2:].strip()))
            i += 1
            continue
        para = [stripped]
        i += 1
        while i < len(lines) and lines[i].strip() and not lines[i].strip().startswith(("#", "|", "- ", "* ")):
            para.append(lines[i].strip())
            i += 1
        blocks.append(("p", " ".join(para)))
    return blocks


def data_to_markdown(path: Path) -> str:
    if path.suffix.lower() == ".csv":
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        if not rows:
            return ""
        header, body = rows[0], rows[1:]
        out = ["| " + " | ".join(header) + " |", "|" + "|".join(["---"] * len(header)) + "|"]
        for r in body:
            out.append("| " + " | ".join(r) + " |")
        return "\n".join(out)
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = [data]
    if not data:
        return ""
    keys = list(data[0].keys())
    out = ["| " + " | ".join(keys) + " |", "|" + "|".join(["---"] * len(keys)) + "|"]
    for row in data:
        out.append("| " + " | ".join(str(row.get(k, "")) for k in keys) + " |")
    return "\n".join(out)


# ------------------------------------------------------------------- верстка PDF

class PdfBuilder:
    def __init__(self, font: TrueType):
        self.font = font
        self.pages = []
        self.used_gids = set()

    def _wrap(self, text: str, size: float, width: float) -> list:
        words = text.split()
        if not words:
            return [""]
        lines, cur = [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if self._measure(trial, size) <= width or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
        return lines

    def _measure(self, text: str, size: float) -> float:
        return sum(self.font.width(ch) for ch in text) * size / 1000.0

    def _encode(self, text: str) -> str:
        gids = []
        for ch in text:
            g = self.font.gid(ch)
            if g == 0:
                g = self.font.gid("?")
            gids.append(g)
            self.used_gids.add(g)
        return "".join("%04X" % g for g in gids)

    def _page_ops(self, items: list, width: float) -> str:
        ops = []
        for size, indent, text in items:
            ops.append("BT /F1 %.1f Tf 1 0 0 1 %.2f %.2f Tm <%s> Tj ET"
                       % (size, MARGIN + indent, 0, self._encode(text)))
        return "\n".join(ops)

    def build(self, blocks: list, title: str, subtitle: str = "") -> bytes:
        items = []  # (size, indent, text) в порядке отрисовки; y считаем при раскладке
        for kind, *rest in blocks:
            if kind == "h":
                level, text = rest
                size = {1: 19.0, 2: 15.0, 3: 13.0}[level]
                for line in self._wrap(text, size, PAGE_W - 2 * MARGIN):
                    items.append((size, 0.0, line))
                items.append(("gap", 6.0, ""))
            elif kind == "p":
                for line in self._wrap(rest[0], 11.0, PAGE_W - 2 * MARGIN):
                    items.append((11.0, 0.0, line))
                items.append(("gap", 5.0, ""))
            elif kind == "li":
                for line in self._wrap(rest[0], 11.0, PAGE_W - 2 * MARGIN - 14):
                    items.append((11.0, 14.0, line))
                items.append(("gap", 2.0, ""))
            elif kind == "table":
                rows = rest[0]
                cols = max(len(r) for r in rows)
                col_w = (PAGE_W - 2 * MARGIN) / cols
                for r_i, row in enumerate(rows):
                    size = 10.0 if r_i else 10.5
                    for c_i in range(cols):
                        cell = row[c_i] if c_i < len(row) else ""
                        text = cell
                        while self._measure(text, size) > col_w - 8 and text:
                            text = text[:-1]
                        items.append((size, c_i * col_w, text))
                    items.append(("gap", 3.0, ""))

        # разбивка по страницам
        pages = []
        cur, y = [], PAGE_H - MARGIN
        for item in items:
            size, indent, text = item
            if size == "gap":
                y -= indent
                if y < MARGIN:
                    pages.append(cur)
                    cur, y = [], PAGE_H - MARGIN
                continue
            if y - size * 1.25 < MARGIN:
                pages.append(cur)
                cur, y = [], PAGE_H - MARGIN
            y -= size * 1.25
            cur.append((size, indent, text, y))
        if cur:
            pages.append(cur)
        if not pages:
            pages = [[]]

        content_streams = []
        for page in pages:
            ops = ["BT /F1 %.1f Tf" % 11.0]
            for size, indent, text, y in page:
                ops.append("BT /F1 %.1f Tf 1 0 0 1 %.2f %.2f Tm <%s> Tj ET"
                           % (size, MARGIN + indent, y, self._encode(text)))
            content_streams.append("\n".join(ops).encode("latin-1"))

        return self._assemble(pages, content_streams, title, subtitle)

    def _assemble(self, pages, content_streams, title, subtitle) -> bytes:
        objs = []

        def add(body: bytes) -> int:
            objs.append(body)
            return len(objs)

        raw_font = self.font.data
        comp_font = zlib.compress(raw_font, 9)
        font_file = add(b"<< /Length %d /Length1 %d /Filter /FlateDecode >>\nstream\n"
                        % (len(comp_font), len(raw_font)) + comp_font + b"\nendstream")

        head = self.font.tables["head"][0]
        bbox = struct.unpack(">hhhh", self.font.data[head + 36:head + 44])
        ascent = int(self.font.ascender * 1000 / self.font.units_per_em)
        descent = int(self.font.descender * 1000 / self.font.units_per_em)
        desc = add(("<< /Type /FontDescriptor /FontName /DejaVuSans /Flags 4 "
                    "/FontBBox [%d %d %d %d] /ItalicAngle 0 /Ascent %d /Descent %d "
                    "/CapHeight %d /StemV 80 /FontFile2 %d 0 R >>"
                    % (bbox[0], bbox[1], bbox[2], bbox[3], ascent, descent, ascent, font_file)).encode("latin-1"))

        widths = []
        for gid in sorted(self.used_gids):
            idx = gid if gid < len(self.font.advances) else len(self.font.advances) - 1
            w = int(self.font.advances[idx] * 1000 / self.font.units_per_em) if self.font.advances else 500
            widths.append("%d [%d]" % (gid, w))
        cid_font = add(("<< /Type /Font /Subtype /CIDFontType2 /BaseFont /DejaVuSans "
                        "/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> "
                        "/FontDescriptor %d 0 R /DW 1000 /W [%s] /CIDToGIDMap /Identity >>"
                        % (desc, " ".join(widths))).encode("latin-1"))

        # ToUnicode CMap
        rev = {}
        for code, gid in self.font.cmap.items():
            rev.setdefault(gid, code)
        pairs = []
        for gid in sorted(self.used_gids):
            code = rev.get(gid)
            if code is None:
                continue
            pairs.append("<%04X> <%04X>" % (gid, code))
        cmap_body = ("/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n"
                     "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n"
                     "/CMapName /Adobe-Identity-UCS def\n/CMapType 2 def\n"
                     "1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n"
                     "%d beginbfchar\n%s\nendbfchar\nendcmap\nCMapName currentdict /CMap defineresource pop\n"
                     "end\nend" % (len(pairs), "\n".join(pairs))).encode("latin-1")
        tounicode = add(b"<< /Length %d >>\nstream\n" % len(cmap_body) + cmap_body + b"\nendstream")

        font = add(("<< /Type /Font /Subtype /Type0 /BaseFont /DejaVuSans /Encoding /Identity-H "
                    "/DescendantFonts [%d 0 R] /ToUnicode %d 0 R >>" % (cid_font, tounicode)).encode("latin-1"))

        title_hex = b"\xfe\xff" + title.encode("utf-16-be")
        info = add(("<< /Title <%s> /Author (Spru) /Creator (pdf-report-builder-builder skill) >>"
                    % title_hex.hex()).encode("latin-1"))

        page_ids = []
        for content in content_streams:
            comp = zlib.compress(content, 9)
            stream_id = add(b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(comp) + comp + b"\nendstream")
            page_ids.append(add(("<< /Type /Page /Parent 0 0 R /MediaBox [0 0 %d %d] "
                                 "/Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>"
                                 % (PAGE_W, PAGE_H, font, stream_id)).encode("latin-1")))

        pages_obj = add(("<< /Type /Pages /Count %d /Kids [%s] >>"
                         % (len(page_ids), " ".join("%d 0 R" % p for p in page_ids))).encode("latin-1"))
        for pid in page_ids:
            objs[pid - 1] = objs[pid - 1].replace(b"/Parent 0 0 R", ("/Parent %d 0 R" % pages_obj).encode("latin-1"))

        root = add(("<< /Type /Catalog /Pages %d 0 R >>" % pages_obj).encode("latin-1"))

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for i, body in enumerate(objs, 1):
            offsets.append(len(out))
            out += ("%d 0 obj\n" % i).encode("latin-1") + body + b"\nendobj\n"
        xref = len(out)
        out += b"xref\n0 %d\n" % (len(objs) + 1)
        out += b"0000000000 65535 f \n"
        for off in offsets:
            out += ("%010d 00000 n \n" % off).encode("latin-1")
        out += ("trailer\n<< /Size %d /Root %d 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n"
                % (len(objs) + 1, root, info, xref)).encode("latin-1")
        return bytes(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Сборка PDF-отчёта из Markdown, CSV или JSON")
    ap.add_argument("--md", default="", help="исходный Markdown")
    ap.add_argument("--data", default="", help="исходный CSV или JSON")
    ap.add_argument("--out", default="", help="путь к PDF-файлу")
    ap.add_argument("--title", default="Отчёт", help="заголовок отчёта")
    ap.add_argument("--demo", action="store_true", help="оффлайн-пример")
    args = ap.parse_args(argv)

    if args.demo or not (args.md or args.data):
        md = DEMO_MD
        title = "Отчёт по продажам за ноябрь"
    elif args.md:
        md = Path(args.md).expanduser().read_text(encoding="utf-8")
        title = args.title
    else:
        md = data_to_markdown(Path(args.data).expanduser())
        title = args.title

    blocks = parse_markdown(md)
    font = load_font(Path(__file__).resolve().parent)
    pdf = PdfBuilder(font).build(blocks, title)

    out = Path(args.out).expanduser() if args.out else Path("report.pdf")
    out.write_bytes(pdf)
    lines = sum(1 for b in blocks if b[0] != "table") + sum(len(b[1]) for b in blocks if b[0] == "table")
    print("Источник: %s" % ("--demo" if (args.demo or not (args.md or args.data))
                            else (args.md or args.data)))
    print("Заголовок: %s" % title)
    print("Блоков: %d, строк: %d" % (len(blocks), lines))
    print("PDF: %s (%d байт)" % (out.resolve(), len(pdf)))
    print("Шрифт: DejaVuSans (встроен), страниц: %d" % pdf.count(b"/Type /Page "))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
