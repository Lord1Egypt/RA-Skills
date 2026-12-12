#!/usr/bin/env python3
"""Get slides and photos ready for a record.

  prepare_assets.py --slides 簡報.pdf --photos 照片資料夾/ \
      --recording-start "2026-12-10 19:00" --out record-work/assets

Writes into --out:
  manifest.json   every asset: id (photo-01, slide-03, img-01), file, size, and for photos the
                  time it was taken and, with --recording-start, where that falls in the recording
  slides.md       the text and speaker notes of each slide, with suggested --terms at the top
  photo-01.jpg …  photos shrunk to 1600px on the long edge, EXIF (GPS, camera) removed
  slide-03.jpg …  one picture per slide page (PDF needs pdftoppm; PPTX needs LibreOffice for page
                  pictures, otherwise the pictures inside the deck are kept as slide-03-a.jpg …)

Only the Python 3 standard library is required. ffmpeg, pdftotext / pdftoppm (poppler) and
LibreOffice are used when present, and the script says what it skipped when they are not.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

PHOTO_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".tif", ".tiff"}
LONG_EDGE = 1600


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def fmt_ts(ms: int) -> str:
    s = int(ms // 1000)
    return f"{s // 3600}:{(s % 3600) // 60:02d}:{s % 60:02d}"


# ───────────────────────── EXIF (stdlib) ─────────────────────────


def _tiff_ifd(buf: bytes, off: int, endian: str) -> dict[int, tuple[int, int, bytes]]:
    out: dict[int, tuple[int, int, bytes]] = {}
    if off + 2 > len(buf):
        return out
    (n,) = struct.unpack(endian + "H", buf[off:off + 2])
    for i in range(min(n, 500)):
        e = off + 2 + i * 12
        if e + 12 > len(buf):
            break
        tag, typ, count = struct.unpack(endian + "HHI", buf[e:e + 8])
        out[tag] = (typ, count, buf[e + 8:e + 12])
    return out


def _ascii(buf: bytes, entry: tuple[int, int, bytes], endian: str) -> str | None:
    typ, count, raw = entry
    if typ != 2:
        return None
    if count <= 4:
        data = raw[:count]
    else:
        (p,) = struct.unpack(endian + "I", raw)
        data = buf[p:p + count]
    return data.split(b"\0")[0].decode("ascii", "ignore").strip() or None


def exif_from_tiff(buf: bytes) -> dict[str, str]:
    if len(buf) < 8 or buf[:2] not in (b"II", b"MM"):
        return {}
    endian = "<" if buf[:2] == b"II" else ">"
    (ifd0,) = struct.unpack(endian + "I", buf[4:8])
    tags = _tiff_ifd(buf, ifd0, endian)
    out: dict[str, str] = {}
    if 0x0132 in tags:
        out["DateTime"] = _ascii(buf, tags[0x0132], endian) or ""
    if 0x8769 in tags:
        (sub,) = struct.unpack(endian + "I", tags[0x8769][2])
        st = _tiff_ifd(buf, sub, endian)
        for tag, name in ((0x9003, "DateTimeOriginal"), (0x9011, "OffsetTimeOriginal")):
            if tag in st:
                out[name] = _ascii(buf, st[tag], endian) or ""
    return {k: v for k, v in out.items() if v}


def read_exif(path: Path) -> dict[str, str]:
    data = path.read_bytes()
    if data[:2] == b"\xff\xd8":  # JPEG: find APP1 Exif
        i = 2
        while i + 4 <= len(data) and data[i] == 0xFF:
            marker = data[i + 1]
            if marker in (0xD9, 0xDA):
                break
            (length,) = struct.unpack(">H", data[i + 2:i + 4])
            seg = data[i + 4:i + 2 + length]
            if marker == 0xE1 and seg[:6] == b"Exif\0\0":
                return exif_from_tiff(seg[6:])
            i += 2 + length
        return {}
    if data[:2] in (b"II", b"MM"):
        return exif_from_tiff(data)
    k = data.find(b"Exif\0\0")  # HEIC / PNG eXIf / WebP: look for the TIFF block
    if k >= 0:
        return exif_from_tiff(data[k + 6:])
    k = data.find(b"eXIf")
    if k >= 0:
        return exif_from_tiff(data[k + 4:])
    return {}


def taken_at(path: Path) -> dt.datetime | None:
    ex = read_exif(path)
    raw = ex.get("DateTimeOriginal") or ex.get("DateTime")
    if not raw:
        return None
    try:
        return dt.datetime.strptime(raw[:19], "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None


def strip_jpeg_metadata(data: bytes) -> bytes:
    """Drop APP1-APP15 and COM segments (EXIF, GPS, XMP) from a JPEG without re-encoding."""
    if data[:2] != b"\xff\xd8":
        return data
    out = bytearray(data[:2])
    i = 2
    while i + 4 <= len(data) and data[i] == 0xFF:
        marker = data[i + 1]
        if marker == 0xDA:
            out += data[i:]
            return bytes(out)
        (length,) = struct.unpack(">H", data[i + 2:i + 4])
        if not (0xE1 <= marker <= 0xEF or marker == 0xFE):
            out += data[i:i + 2 + length]
        i += 2 + length
    out += data[i:]
    return bytes(out)


# ───────────────────────── images ─────────────────────────


def image_size(path: Path) -> tuple[int, int] | None:
    data = path.read_bytes()[:256 * 1024]
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            (length,) = struct.unpack(">H", data[i + 2:i + 4])
            i += 2 + length
    return None


def shrink(src: Path, dst: Path) -> Path:
    """Resize to LONG_EDGE (never up), apply EXIF rotation, drop metadata. Returns the written path."""
    if shutil.which("ffmpeg"):
        dst = dst.with_suffix(".png" if src.suffix.lower() == ".png" else ".jpg")
        vf = (f"scale='if(gt(iw,ih),min({LONG_EDGE},iw),-2)':'if(gt(iw,ih),-2,min({LONG_EDGE},ih))'")
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", vf, "-map_metadata", "-1", "-frames:v", "1"]
        if dst.suffix == ".jpg":
            cmd += ["-q:v", "3"]
        r = subprocess.run(cmd + [str(dst)], capture_output=True, text=True)
        if r.returncode == 0 and dst.exists():
            return dst
        log(f"提醒：ffmpeg 處理不了 {src.name}（{r.stderr.strip()[:120]}），改成直接複製。")
    ext = src.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        dst = dst.with_suffix(".jpg")
        dst.write_bytes(strip_jpeg_metadata(src.read_bytes()))
        return dst
    if ext in (".png", ".webp"):
        dst = dst.with_suffix(ext)
        shutil.copyfile(src, dst)
        return dst
    log(f"略過 {src.name}：沒有 ffmpeg 就無法轉換 {ext} 檔，可以先轉成 JPG。")
    return Path()


# ───────────────────────── slides ─────────────────────────


def pdf_pages(pdf: Path) -> list[str]:
    if not shutil.which("pdftotext"):
        log("提醒：找不到 pdftotext（poppler），簡報文字沒有讀。可安裝 poppler-utils 後重跑。")
        return []
    r = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"], capture_output=True)
    text = r.stdout.decode("utf-8", "replace")
    pages = text.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    return [re.sub(r"[ \t]{2,}", "  ", p).strip() for p in pages]


def pdf_pictures(pdf: Path, out: Path, stem: str) -> list[Path]:
    if not shutil.which("pdftoppm"):
        log("提醒：找不到 pdftoppm（poppler），簡報頁沒有轉成圖片。")
        return []
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-jpeg", "-jpegopt", "quality=82", "-scale-to", str(LONG_EDGE), str(pdf), f"{tmp}/p"], check=True, stderr=subprocess.DEVNULL)
        files = sorted(Path(tmp).glob("p-*.jpg"), key=lambda p: int(re.findall(r"(\d+)", p.stem)[-1]))
        result = []
        for f in files:
            n = int(re.findall(r"(\d+)", f.stem)[-1])
            dst = out / f"{stem}-{n:02d}.jpg"
            shutil.move(str(f), dst)
            result.append(dst)
        return result


NS_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
NS_R = "{http://schemas.openxmlformats.org/package/2006/relationships}"


def _xml_text(z: zipfile.ZipFile, name: str) -> str:
    try:
        root = ET.fromstring(z.read(name))
    except (KeyError, ET.ParseError):
        return ""
    paras = []
    for p in root.iter(f"{NS_A}p"):
        t = "".join(x.text or "" for x in p.iter(f"{NS_A}t")).strip()
        if t:
            paras.append(t)
    return "\n".join(paras)


def _rels(z: zipfile.ZipFile, part: str) -> list[tuple[str, str]]:
    d, f = part.rsplit("/", 1)
    try:
        root = ET.fromstring(z.read(f"{d}/_rels/{f}.rels"))
    except KeyError:
        return []
    out = []
    for r in root.iter(f"{NS_R}Relationship"):
        target = r.get("Target", "")
        if r.get("TargetMode") == "External":
            continue
        parts = (d + "/" + target).split("/")
        norm: list[str] = []
        for p in parts:
            if p == "..":
                norm and norm.pop()
            elif p and p != ".":
                norm.append(p)
        out.append((r.get("Type", "").rsplit("/", 1)[-1], "/".join(norm)))
    return out


def pptx_slides(pptx: Path) -> list[dict]:
    """[{n, text, notes, media:[zip names]}] in deck order."""
    with zipfile.ZipFile(pptx) as z:
        order: list[str] = []
        try:
            pres = ET.fromstring(z.read("ppt/presentation.xml"))
            rels = {}
            for r in ET.fromstring(z.read("ppt/_rels/presentation.xml.rels")).iter(f"{NS_R}Relationship"):
                rels[r.get("Id")] = "ppt/" + r.get("Target", "").lstrip("/").removeprefix("ppt/")
            rid = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
            for s in pres.iter("{http://schemas.openxmlformats.org/presentationml/2006/main}sldId"):
                if s.get(rid) in rels:
                    order.append(rels[s.get(rid)])
        except KeyError:
            pass
        if not order:
            order = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                           key=lambda n: int(re.findall(r"\d+", n)[-1]))
        slides = []
        for i, part in enumerate(order, 1):
            rels = _rels(z, part)
            notes = next((_xml_text(z, t) for typ, t in rels if typ == "notesSlide"), "")
            notes = "\n".join(ln for ln in notes.split("\n") if not re.fullmatch(r"\d{1,3}", ln.strip()))
            media = [t for typ, t in rels if typ == "image" and t in z.namelist()]
            slides.append({"n": i, "text": _xml_text(z, part), "notes": notes, "media": media})
        return slides


def pptx_to_pdf(pptx: Path, tmp: Path) -> Path | None:
    office = shutil.which("soffice") or shutil.which("libreoffice")
    if not office:
        return None
    r = subprocess.run([office, "--headless", "--convert-to", "pdf", "--outdir", str(tmp), str(pptx)], capture_output=True, timeout=600)
    pdf = tmp / (pptx.stem + ".pdf")
    return pdf if r.returncode == 0 and pdf.exists() else None


# ───────────────────────── term suggestions ─────────────────────────

STOP_EN = {"the", "and", "for", "with", "from", "this", "that", "you", "are", "our", "your", "into", "about", "what", "how",
           "why", "when", "who", "can", "will", "not", "all", "more", "new", "use", "using", "page", "slide", "agenda", "q&a", "thank", "thanks"}


def suggest_terms(texts: list[str], limit: int = 30) -> list[str]:
    counter: collections.Counter[str] = collections.Counter()
    for t in texts:
        for m in re.findall(r"\b[A-Z][A-Za-z0-9.+#-]*(?:\s+[A-Z][A-Za-z0-9.+#-]*){0,3}\b|\b[a-z]+[A-Z][A-Za-z0-9]*\b|\b[A-Z]{2,}[0-9]*\b", t):
            w = m.strip()
            if len(w) >= 2 and w.lower() not in STOP_EN and not w.isdigit():
                counter[w] += 1
        for m in re.findall(r"[「『《〈]([^」』》〉\n]{2,16})[」』》〉]", t):
            counter[m] += 2
    ranked = [w for w, _ in counter.most_common(limit * 2)]
    out: list[str] = []
    for w in ranked:  # drop a phrase's parts when the whole phrase is there
        if any(w != o and w in o.split() for o in ranked[:limit]) and counter[w] <= 1:
            continue
        out.append(w)
    return out[:limit]


# ───────────────────────── main ─────────────────────────


def parse_start(text: str | None) -> dt.datetime | None:
    if not text:
        return None
    for f in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"):
        try:
            return dt.datetime.strptime(text.strip(), f)
        except ValueError:
            continue
    sys.exit("錯誤：--recording-start 的格式要像 \"2026-12-10 19:00\"")


def collect(paths: list[str], exts: set[str]) -> list[Path]:
    files: list[Path] = []
    for p in paths:
        path = Path(p)
        if path.is_dir():
            files += sorted(f for f in path.rglob("*") if f.suffix.lower() in exts and not f.name.startswith("."))
        elif path.is_file():
            files.append(path)
        else:
            log(f"略過 {p}：找不到")
    return files


def main() -> None:
    ap = argparse.ArgumentParser(description="整理簡報和照片：輸出 manifest.json、slides.md 和縮好的圖片。")
    ap.add_argument("--slides", nargs="*", default=[], help="簡報檔（.pdf 或 .pptx），可以給多個")
    ap.add_argument("--photos", nargs="*", default=[], help="現場照片，檔案或資料夾")
    ap.add_argument("--images", nargs="*", default=[], help="其他圖片（圖表、海報、截圖），不算拍攝時間")
    ap.add_argument("--recording-start", help="錄音開始的時間，例如 \"2026-12-10 19:00\"，用來算照片在錄音裡的時間點")
    ap.add_argument("--duration", help="錄音長度（H:MM:SS），超出範圍的照片會被標出來；也可以給 transcript.json")
    ap.add_argument("--out", default="record-work/assets")
    args = ap.parse_args()
    if not (args.slides or args.photos or args.images):
        ap.error("至少給 --slides、--photos 或 --images 其中一個")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    start = parse_start(args.recording_start)
    duration_ms = None
    if args.duration:
        if Path(args.duration).is_file():
            duration_ms = int(json.loads(Path(args.duration).read_text(encoding="utf-8")).get("durationMs") or 0) or None
        else:
            m = re.fullmatch(r"(?:(\d+):)?(\d+):(\d{2})", args.duration.strip())
            duration_ms = ((int(m.group(1) or 0) * 60 + int(m.group(2))) * 60 + int(m.group(3))) * 1000 if m else None

    assets: list[dict] = []
    slide_md: list[str] = []
    slide_texts: list[str] = []
    slide_no = 0

    for deck in collect(args.slides, {".pdf", ".pptx"}):
        log(f"簡報：{deck.name}")
        slide_md.append(f"## {deck.name}\n")
        with tempfile.TemporaryDirectory() as tmp:
            if deck.suffix.lower() == ".pdf":
                pages = [{"n": i + 1, "text": t, "notes": "", "media": []} for i, t in enumerate(pdf_pages(deck))]
                pdf = deck
            else:
                pages = pptx_slides(deck)
                pdf = pptx_to_pdf(deck, Path(tmp))
                if pdf is None:
                    log("提醒：沒有 LibreOffice，PPTX 無法轉成整頁圖片，改為保留簡報裡的圖片。")
            pics: list[Path] = []
            if pdf is not None:
                stem = f"tmp-{slide_no}"
                pics = pdf_pictures(pdf, out, stem)
                if not pages:
                    pages = [{"n": i + 1, "text": "", "notes": "", "media": []} for i in range(len(pics))]
            with zipfile.ZipFile(deck) if deck.suffix.lower() == ".pptx" else _null() as z:
                for page in pages:
                    slide_no += 1
                    sid = f"slide-{slide_no:02d}"
                    pic = next((p for p in pics if int(re.findall(r"\d+", p.stem)[-1]) == page["n"]), None)
                    entry = {"id": sid, "kind": "slide", "source": f"{deck.name} 第 {page['n']} 頁"}
                    if pic:
                        final = out / f"{sid}.jpg"
                        pic.rename(final)
                        entry["file"] = final.name
                        size = image_size(final)
                        if size:
                            entry["width"], entry["height"] = size
                    title = next((ln for ln in page["text"].split("\n") if ln.strip()), "").strip()[:60]
                    if title:
                        entry["title"] = title
                    if pic:
                        assets.append(entry)
                    if not pic and z is not None:
                        for k, name in enumerate(page.get("media", [])[:6]):
                            info = z.getinfo(name)
                            if info.file_size < 8_000:
                                continue  # icons and bullets
                            mid = f"{sid}-{chr(97 + k)}"
                            with tempfile.NamedTemporaryFile(suffix=Path(name).suffix, delete=False) as f:
                                f.write(z.read(name))
                            written = shrink(Path(f.name), out / mid)
                            Path(f.name).unlink(missing_ok=True)
                            if written.name:
                                e = {"id": mid, "kind": "slide-image", "file": written.name, "source": f"{deck.name} 第 {page['n']} 頁裡的圖片"}
                                if title:
                                    e["title"] = title
                                size = image_size(written)
                                if size:
                                    e["width"], e["height"] = size
                                assets.append(e)
                    slide_md.append(f"### {sid}（第 {page['n']} 頁）" + (f"｜{title}" if title else ""))
                    slide_md.append(page["text"].strip() or "（這頁沒有文字）")
                    if page["notes"].strip():
                        slide_md.append("\n講者備忘稿：\n" + page["notes"].strip())
                    slide_md.append("")
                    slide_texts.append(page["text"] + "\n" + page["notes"])
            for leftover in out.glob("tmp-*.jpg"):
                leftover.unlink()

    photos = collect(args.photos, PHOTO_EXT)
    dated: list[tuple[dt.datetime | None, Path]] = [(taken_at(p), p) for p in photos]
    dated.sort(key=lambda x: (x[0] is None, x[0] or dt.datetime.min, x[1].name))
    for k, (when, src) in enumerate(dated, 1):
        pid = f"photo-{k:02d}"
        written = shrink(src, out / pid)
        if not written.name:
            continue
        e: dict = {"id": pid, "kind": "photo", "file": written.name, "source": src.name}
        size = image_size(written)
        if size:
            e["width"], e["height"] = size
        if when:
            e["takenAt"] = when.isoformat()
            if start:
                ms = int((when - start).total_seconds() * 1000)
                e["atMs"] = ms
                if ms < 0:
                    e["at"] = "錄音開始前"
                elif duration_ms and ms > duration_ms:
                    e["at"] = "錄音結束後"
                else:
                    e["at"] = f"約 {fmt_ts(ms)}"
        else:
            e["at"] = "拍攝時間不明"
        assets.append(e)
    if photos and not start:
        log("提醒：沒有給 --recording-start，照片只記拍攝時間，沒有換算成錄音裡的時間點。")

    for k, src in enumerate(collect(args.images, PHOTO_EXT), 1):
        iid = f"img-{k:02d}"
        written = shrink(src, out / iid)
        if written.name:
            e = {"id": iid, "kind": "image", "file": written.name, "source": src.name}
            size = image_size(written)
            if size:
                e["width"], e["height"] = size
            assets.append(e)

    manifest = {"recordingStart": start.isoformat() if start else None, "assets": assets}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    if slide_md:
        terms = suggest_terms(slide_texts)
        head = ["# 簡報內容", ""]
        if terms:
            head += ["建議放進 --terms 的詞（從簡報抓的，挑真的會講到的）：", "", "、".join(terms), ""]
        (out / "slides.md").write_text("\n".join(head + slide_md) + "\n", encoding="utf-8")
    kinds = collections.Counter(a["kind"] for a in assets)
    log(f"完成：{out / 'manifest.json'}（" + "、".join(f"{k} {v}" for k, v in kinds.items()) + "）")


class _null:
    def __enter__(self):
        return None

    def __exit__(self, *a):
        return False


if __name__ == "__main__":
    main()
