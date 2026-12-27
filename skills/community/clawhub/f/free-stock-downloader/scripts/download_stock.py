#!/usr/bin/env python3
"""
Free Stock Asset Downloader
Searches and downloads free stock images, videos, and music from multiple sources,
and writes a provenance.json next to the assets (source, page, license, size, md5).

Usage:
  python download_stock.py --type image --keyword "sunset flowers" --output ./素材
  python download_stock.py --type video --keyword "ocean waves" --output ./素材 --limit 5
  python download_stock.py --type music --keyword "治愈 吉他" --output ./素材 --limit 3
  python download_stock.py --type all   --keyword "city night" --output ./素材 --limit 3
  python download_stock.py --list-sources

Supported sources (availability depends on network / API keys / rate limits):
  - Pexels  (images, videos)  official API, needs PEXELS_API_KEY
  - Pixabay (images, videos)  official API, needs PIXABAY_API_KEY
  - Wikimedia Commons (images, videos, audio) license metadata included
  - 360 图片 (images)          Chinese queries, license unknown
  - Bing 图片 (images)         fallback only, license unknown
  - Mixkit  (music)           direct MP3, Mixkit License
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import sources  # noqa: E402
from sources.base import BROWSER_UA, get_ua  # noqa: E402


def _safe_stdio() -> None:
    """Reconfigure stdout/stderr to UTF-8 with errors=replace.

    Chinese Windows consoles/pipes default to GBK (cp936), which cannot
    encode the emoji/symbols used in progress output. Letting that raise
    would crash the downloader on its first printed line (and, because
    UnicodeEncodeError is a ValueError subclass, even masquerade as an
    argparse failure).
    """
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(Exception):
            stream.reconfigure(encoding="utf-8", errors="replace")


_safe_stdio()

# ── Configuration ──────────────────────────────────────────────────────────

PROVENANCE_NAME = "provenance.json"
MIN_BYTES = {"image": 2048, "video": 8192, "music": 8192}
DOWNLOAD_TIMEOUT = {"image": 60, "video": 300, "music": 180}
KNOWN_EXTS = (".mp4", ".mov", ".webm", ".mkv", ".jpg", ".jpeg", ".png", ".webp",
              ".gif", ".bmp", ".mp3", ".wav", ".m4a", ".ogg", ".oga", ".flac")
DEFAULT_EXT = {"image": ".jpg", "video": ".mp4", "music": ".mp3"}

# ── Helpers ────────────────────────────────────────────────────────────────

def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def safe_filename(s: str, limit: int = 80) -> str:
    """Convert a string to a safe filename; long marketing titles get clipped."""
    s = re.sub(r'[\\/*?:"<>|｜]', '', s or "")
    s = re.sub(r'\s+', '_', s.strip())
    s = re.sub(r'[_\-.]+$', '', s)
    return s[:limit]


def guess_extension(url: str, asset_type: str = "image", hint: Optional[str] = None) -> str:
    """Guess the file extension from the URL path, then an explicit hint."""
    path = urllib.parse.urlparse(url).path.lower()
    for ext in KNOWN_EXTS:
        if path.endswith(ext):
            return ".jpg" if ext == ".jpeg" else ext
    if hint:
        hint = hint if hint.startswith(".") else "." + hint
        if hint.lower() in KNOWN_EXTS:
            return hint.lower()
    return DEFAULT_EXT.get(asset_type, ".bin")


def download_file(url: str, dest: Path, retries: int = 2, timeout: int = 180,
                  referer: Optional[str] = None, ua: Optional[str] = None) -> bool:
    """Download `url` to `dest` atomically (.part → rename). Returns success."""
    headers = {"User-Agent": ua or BROWSER_UA, "Accept": "*/*"}
    if referer:
        headers["Referer"] = referer
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")

    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            # Socket timeout is per blocking read; capping it stops a stalled
            # CDN from eating the whole 300s budget for one file.
            with urllib.request.urlopen(req, timeout=min(timeout, 45)) as resp, \
                    open(part, "wb") as fh:
                shutil.copyfileobj(resp, fh)
            size = part.stat().st_size
            if size < 1024:
                part.unlink(missing_ok=True)
                print(f"  ⚠ 文件过小 ({size} B)，跳过: {url[:90]}")
                return False
            part.replace(dest)
            print(f"  ✓ {dest.name} ({size / 1024:.0f} KB)")
            return True
        except urllib.error.HTTPError as exc:
            part.unlink(missing_ok=True)
            # 429/502/503 are transient throttling; honour Retry-After if given.
            wait = 5 * (attempt + 1) if exc.code in (429, 502, 503) else 2
            retry_after = (exc.headers or {}).get("Retry-After", "")
            if retry_after.isdigit():
                wait = min(60, int(retry_after))
            if attempt < retries:
                print(f"  ↻ 重试 {attempt + 1}/{retries}（HTTP {exc.code}，等 {wait}s）")
                time.sleep(wait)
            else:
                print(f"  ✗ 下载失败（HTTP {exc.code}）: {url[:90]}")
        except Exception as exc:  # noqa: BLE001 - network layer
            part.unlink(missing_ok=True)
            if attempt < retries:
                print(f"  ↻ 重试 {attempt + 1}/{retries}: {exc}")
                time.sleep(2)
            else:
                print(f"  ✗ 下载失败: {url[:90]} — {exc}")
    return False


def md5_file(path: Path) -> str:
    digest = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _magic_ok(path: Path, asset_type: str) -> bool:
    head = path.open("rb").read(16)
    if asset_type == "image":
        return (head.startswith(b"\xff\xd8\xff") or head.startswith(b"\x89PNG\r\n\x1a\n")
                or head.startswith(b"GIF8") or head.startswith(b"BM")
                or (head[:4] == b"RIFF" and head[8:12] == b"WEBP"))
    if asset_type == "video":
        return (head[4:8] == b"ftyp" or head[:4] == b"\x1a\x45\xdf\xa3"
                or head[:4] == b"RIFF")
    return (head.startswith(b"ID3") or head[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2")
            or head[:4] in (b"RIFF", b"OggS", b"fLaC") or head[4:8] == b"ftyp")


# Sentinel: ffprobe not installed at all (distinct from a real decode error).
FFPROBE_UNAVAILABLE = "__ffprobe_unavailable__"


def _ffprobe_info(path: Path) -> Tuple[dict, Optional[str]]:
    """Return (info, error). A missing ffprobe yields error=FFPROBE_UNAVAILABLE
    (a code, not a decode failure), so verify_media can downgrade to magic-only
    only when the decoder is genuinely absent — never when decoding failed."""
    exe = shutil.which("ffprobe")
    if not exe:
        return {}, FFPROBE_UNAVAILABLE
    try:
        proc = subprocess.run(
            [exe, "-v", "error", "-print_format", "json",
             "-show_format", "-show_streams", str(path)],
            capture_output=True, timeout=30,  # stdout decoded as UTF-8 below (never locale/cp936)
        )
    except Exception as exc:  # noqa: BLE001 - decoder optional
        return {}, f"ffprobe 调用失败: {exc}"
    if proc.returncode != 0:
        return {}, f"ffprobe 解码失败: {(proc.stderr or '').strip()[:160]}"
    try:
        data = json.loads(proc.stdout.decode("utf-8", "replace") or "{}")
    except json.JSONDecodeError:
        return {}, "ffprobe 输出无法解析"
    fmt = data.get("format", {})
    info: dict = {}
    duration = float(fmt.get("duration") or 0)
    if duration:
        info["duration"] = round(duration, 3)
    for stream in data.get("streams", []):
        if stream.get("codec_type") == "video" and stream.get("width"):
            info.setdefault("width", stream["width"])
            info.setdefault("height", stream["height"])
        if stream.get("codec_type") == "audio" and duration <= 0:
            info["duration"] = round(float(stream.get("duration") or 0), 3)
    return info, None


def verify_media(path: Path, asset_type: str) -> Tuple[bool, dict]:
    """Real verification: magic bytes + PIL decode (images) / ffprobe (av)."""
    if not path.exists():
        return False, {"reason": "文件不存在"}
    size = path.stat().st_size
    if size < MIN_BYTES.get(asset_type, 1024):
        return False, {"reason": f"文件过小 ({size} B)"}
    if not _magic_ok(path, asset_type):
        return False, {"reason": "文件头不匹配（可能是错误页）"}

    info: dict = {"bytes": size}
    if asset_type == "image":
        try:
            from PIL import Image
        except ImportError:
            return True, info
        try:
            with Image.open(path) as im:
                im.verify()
            with Image.open(path) as im:
                info["width"], info["height"] = im.size
            return True, info
        except Exception as exc:  # noqa: BLE001 - decoder tells us it is broken
            return False, {"reason": f"图片解码失败: {exc}"}

    probed, error = _ffprobe_info(path)
    if error == FFPROBE_UNAVAILABLE:
        # Tier 3: decoder genuinely absent → honest magic-only downgrade
        # (magic bytes + min size already passed above). Leave a trace in the
        # ledger so the downgrade is never hidden.
        info["verification"] = "magic-only"
        return True, info
    if error:
        # Tier 2: decoder present but decode failed → real corruption, reject.
        return False, {"reason": error}
    # Tier 1: decoder present and decode succeeded → require duration > 0.
    info.update(probed)
    if not info.get("duration"):
        return False, {"reason": "时长不可读"}
    info["verification"] = "ffprobe"
    return True, info


def unique_path(directory: Path, stem: str, ext: str) -> Path:
    candidate = directory / f"{stem}{ext}"
    index = 2
    while candidate.exists():
        candidate = directory / f"{stem}_{index}{ext}"
        index += 1
    return candidate


def cleanup_temp_files(directory: Path) -> int:
    """Remove stale .part files left by interrupted runs (path is explicit)."""
    removed = 0
    for part in Path(directory).glob("*.part"):
        try:
            part.unlink()
            removed += 1
        except OSError:
            pass
    if removed:
        print(f"  🧹 清理残留 .part: {removed} 个")
    return removed


# ── Quality filters ────────────────────────────────────────────────────────

ORIENTATIONS = ("any", "portrait", "landscape", "square")


def _orientation_ok(width: Optional[int], height: Optional[int], orientation: str) -> bool:
    if orientation == "any" or not width or not height:
        return True
    if orientation == "portrait":
        return height > width
    if orientation == "landscape":
        return width > height
    return 0.95 <= width / height <= 1.05


def quality_issue(width: Optional[int], height: Optional[int],
                  duration: Optional[float], min_width: int,
                  orientation: str, min_duration: float) -> str:
    """Return a human-readable reason when an asset fails the quality knobs."""
    if min_width and width and width < min_width:
        return f"宽度 {width} < {min_width}"
    if not _orientation_ok(width, height, orientation):
        return f"方向不符（{width}x{height}）"
    if min_duration and duration and duration < min_duration:
        return f"时长 {duration}s < {min_duration}s"
    return ""


# ── Cross-keyword reuse index ───────────────────────────────────────────────

INDEX_NAME = ".md5index.json"


def load_run_index(output_root: Path) -> Tuple[Path, dict]:
    path = Path(output_root) / INDEX_NAME
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            data.setdefault("files", {})
            data.setdefault("urls", {})
            return path, data
        except (json.JSONDecodeError, OSError):
            print(f"  ⚠ 旧索引无法解析，将重建: {path}")
    return path, {"files": {}, "urls": {}}


def save_run_index(path: Path, index: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")


# ── Provenance ─────────────────────────────────────────────────────────────

def load_provenance(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        print(f"  ⚠ 旧 provenance 无法解析，将重建: {path}")
        return {}


def write_provenance(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def build_entry(item: dict, dest: Path, info: dict, md5: str) -> dict:
    entry = {
        "file": dest.name,
        "path": str(dest.resolve()),
        "type": item["type"],
        "source": item["source"],
        "page": item.get("page", ""),
        "url": item["url"],
        "author": item.get("author", ""),
        "license": item.get("license", "unknown"),
        "width": info.get("width") or item.get("width"),
        "height": info.get("height") or item.get("height"),
        "duration": info.get("duration"),
        "verification": info.get("verification"),
        "bytes": info.get("bytes"),
        "md5": md5,
        "downloaded_at": now_iso(),
    }
    return {k: v for k, v in entry.items() if v not in (None, "")}


# ── Provenance audit ───────────────────────────────────────────────────────

def audit_provenance(target_dir: Path, prov_path: Path, verify: bool = True,
                     prune: bool = False,
                     summary_out: Optional[dict] = None) -> dict:
    """Check provenance.json against what is actually on disk.

    Rewrites md5 / width / height / duration when they drifted, and with
    `prune=True` drops entries whose file is missing or undecodable.
    """
    provenance = load_provenance(prov_path)
    items = provenance.get("items", [])
    report: dict = {
        "provenance": str(prov_path),
        "provenance_exists": Path(prov_path).exists(),
        "checked": len(items),
        "ok": 0,
        "missing": [],
        "md5_mismatch": [],
        "broken": [],
        "fields_fixed": 0,
        "pruned": 0,
    }
    kept = []
    changed = False

    for entry in items:
        name = entry.get("file", "")
        path = Path(entry.get("path") or (Path(target_dir) / name))
        if not path.exists() and name:
            # Stale recorded path but the file sits right in the keyword
            # folder: the output folder was moved since the entry was
            # written. Repair the path instead of reporting a loss.
            nearby = (Path(target_dir) / name).resolve()
            if nearby.exists():
                entry["path"] = str(nearby)
                path = nearby
                report["fields_fixed"] += 1
                changed = True
        if not path.exists():
            report["missing"].append(name)
            if prune:
                report["pruned"] += 1
                changed = True
            else:
                kept.append(entry)
            continue

        digest = md5_file(path)
        if entry.get("md5") and digest != entry["md5"]:
            report["md5_mismatch"].append(
                {"file": name, "expected": entry["md5"], "actual": digest})
            entry["md5"] = digest
            changed = True

        if verify:
            ok, info = verify_media(path, entry.get("type", "image"))
            if not ok:
                report["broken"].append({"file": name, "reason": info.get("reason")})
                if prune:
                    report["pruned"] += 1
                    changed = True
                    continue
            else:
                for key in ("width", "height", "duration"):
                    value = info.get(key)
                    if value and entry.get(key) != value:
                        entry[key] = value
                        report["fields_fixed"] += 1
                        changed = True

        report["ok"] += 1
        kept.append(entry)

    if prune:
        provenance["items"] = kept
    if changed:
        write_provenance(prov_path, provenance)
    if summary_out is not None:
        summary_out.update(report)
    return report


def print_audit(report: dict) -> None:
    print(f"\n🔍 provenance 巡检: {report['checked']} 条 -> {report['provenance']}")
    print(f"  正常 {report['ok']} | 缺失 {len(report['missing'])} | "
          f"md5 变化 {len(report['md5_mismatch'])} | 解码失败 {len(report['broken'])} | "
          f"字段修正 {report['fields_fixed']} | 剔除 {report['pruned']}")
    for name in report["missing"][:10]:
        print(f"    ✗ 文件缺失: {name}")
    for row in report["md5_mismatch"][:10]:
        print(f"    ≠ md5 已变: {row['file']}")
    for row in report["broken"][:10]:
        print(f"    ✗ 解码失败: {row['file']} — {row['reason']}")
    print()


# ── Main flow ──────────────────────────────────────────────────────────────

def search_and_download(
    asset_type: str,
    keyword: str,
    output_dir: Path,
    limit: int = 5,
    only_sources: Optional[List[str]] = None,
    dry_run: bool = False,
    verify: bool = True,
    provenance_path: Optional[Path] = None,
    licensed_only: bool = False,
    allow_unknown_license: bool = False,
    min_width: int = 0,
    orientation: str = "any",
    min_duration: float = 0.0,
    relevance: bool = True,
    cross_keyword_dedupe: bool = True,
    summary_out: Optional[dict] = None,
) -> Dict[str, List[Path]]:
    """Search all applicable sources, download, verify, dedupe, record provenance.

    Returns dict mapping asset type -> list of downloaded file paths.
    `summary_out`, when given, is filled with a machine-readable run summary
    (counts / files / provenance path / license warnings) for `--json`.
    """
    output_dir = Path(output_dir)
    target_dir = output_dir / safe_filename(keyword)
    downloaded: Dict[str, List[Path]] = {"image": [], "video": [], "music": []}
    summary: dict = {
        "keyword": keyword,
        "type": asset_type,
        "output": str(target_dir),
        "dry_run": dry_run,
        "counts": {},
        "total": 0,
        "existing": 0,
        "unknown_license": 0,
        "filtered_quality": 0,
        "reused": 0,
        "provenance": None,
        "files": {},
        "notes": [],
    }

    def finish() -> Dict[str, List[Path]]:
        summary["counts"] = {k: len(v) for k, v in downloaded.items() if v}
        summary["total"] = sum(summary["counts"].values())
        summary["files"] = {k: [p.name for p in v] for k, v in downloaded.items() if v}
        # Always emit one structured terminal line on stdout/stderr so a run
        # never ends with a 0-byte log — the platform reads that as "no output".
        status = "DRY-RUN" if dry_run else ("OK" if summary["total"] else "EMPTY")
        print(f"\n[RESULT] status={status} keyword={keyword!r} "
              f"total={summary['total']} counts={summary['counts']} "
              f"notes={len(summary['notes'])}")
        if summary_out is not None:
            summary_out.update(summary)
        return downloaded

    print(f"\n{'=' * 60}")
    print(f"  关键词: {keyword}")
    print(f"  类型  : {asset_type}")
    print(f"  目录  : {target_dir}")
    print(f"{'=' * 60}")

    source_stats: dict = {}
    results, notes = sources.search_all(keyword, asset_type, limit,
                                        only=only_sources, relevance=relevance,
                                        stats_out=source_stats)
    summary["source_stats"] = source_stats
    summary["notes"] = notes

    if licensed_only:
        kept = [r for r in results
                if not str(r.get("license", "")).lower().startswith("unknown")]
        dropped = len(results) - len(kept)
        if dropped:
            print(f"\n  🚫 --licensed-only 过滤掉 {dropped} 个许可未知结果（360/Bing）")
            notes.append({"status": "filtered_unknown_license", "count": dropped})
        results = kept

    if allow_unknown_license:
        # Explicit opt-in: the user confirms unknown-license assets may be a
        # final delivery. Recorded in notes so the ledger is honest either way.
        notes.append({
            "status": "unknown_license_accepted",
            "hint": "调用方已用 --allow-unknown-license 确认：许可未知素材可作为交付，"
                    "商用前仍建议人工核实版权",
        })

    # Metadata known before download (Commons / API sources) saves bandwidth;
    # 360/Bing report size but no orientation, so they are re-checked after verify.
    kept = []
    for item in results:
        reason = quality_issue(item.get("width"), item.get("height"), None,
                               min_width, orientation, min_duration)
        if reason:
            summary["filtered_quality"] += 1
            print(f"  ⤫ 跳过（{reason}）: {(item.get('title') or item['url'])[:60]}")
            continue
        kept.append(item)
    if summary["filtered_quality"]:
        notes.append({"status": "filtered_quality", "count": summary["filtered_quality"]})
    results = kept

    if not results:
        print("\n❌ 未找到任何素材" + ("（--licensed-only 过滤后为空）" if licensed_only else ""))
        for hint in {n.get("hint") for n in notes if n.get("hint")}:
            print(f"提示：{hint}")
        # Always leave an actionable note instead of a silent exit-1 that the
        # platform reads as "the skill produced nothing and said nothing".
        if not any(n.get("hint") for n in notes):
            generic = ("排查建议：设置 FSD_UA='FreeStockDownloader/1.1 (contact: 你的邮箱)'；"
                       "受限网络下设 FSD_COMMONS_MIRROR 备用 API；"
                       "或配置 PEXELS_API_KEY / PIXABAY_API_KEY；"
                       "或调大 FSD_RETRIES 后重试。")
            notes.append({"status": "empty_result", "hint": generic})
            print(f"提示：{generic}")
        return finish()

    print(f"\n📥 共 {len(results)} 个候选，按来源顺序下载（每类上限 {limit}）\n")

    if dry_run:
        for item in results:
            flag = "?" if item.get("license", "").startswith("unknown") else "✓"
            print(f"  {flag} [{item['source']}] {item['type']:<5} "
                  f"{(item.get('title') or '')[:40]}")
            print(f"     {item['url'][:110]}")
            if item.get("page"):
                print(f"     page: {item['page'][:110]}")
        print("\n(dry-run：未下载任何文件)\n")
        return finish()

    target_dir.mkdir(parents=True, exist_ok=True)
    cleanup_temp_files(target_dir)
    prov_path = Path(provenance_path) if provenance_path else target_dir / PROVENANCE_NAME
    previous = load_provenance(prov_path)
    entries: List[dict] = list(previous.get("items", []))
    known_md5 = {e.get("md5"): e.get("file") for e in entries if e.get("md5")}
    known_urls = {e.get("url") for e in entries if e.get("url")}
    duplicates: List[dict] = list(previous.get("duplicates", []))
    index_path, run_index = (load_run_index(output_dir) if cross_keyword_dedupe
                             else (Path(), {"files": {}, "urls": {}}))

    # Files left by an interrupted run (or copied in by hand) are not in the
    # provenance yet; hash them so de-duplication still works across runs.
    recorded = {e.get("file") for e in entries}
    for existing in target_dir.iterdir():
        if (not existing.is_file() or existing.name == PROVENANCE_NAME
                or existing.suffix in (".part", ".json") or existing.name in recorded):
            continue
        try:
            known_md5.setdefault(md5_file(existing), existing.name)
        except OSError:
            continue

    for item in results:
        atype = item["type"]
        if atype not in downloaded:
            continue
        if len(downloaded[atype]) >= limit:
            continue
        if item["url"] in known_urls:
            print(f"  ⧉ 已在 provenance 中，跳过 {item['url'][:80]}")
            continue
        if item.get("needs_resolve"):
            resolved = sources.resolve_item(item)
            if resolved is None:
                print(f"  ⚠ 无法解析直链，跳过: {(item.get('page') or item['url'])[:80]}")
                continue
            item = resolved

        title = safe_filename(item.get("title") or "", 45) or Path(
            urllib.parse.urlparse(item["url"]).path).stem
        title = title or f"stock_{int(time.time())}"
        ext = guess_extension(item["url"], atype, item.get("ext"))
        dest = unique_path(target_dir, f"{item['source']}_{title}", ext)

        # Cross-keyword reuse: the same URL was already fetched for another
        # keyword under this output root — hardlink instead of re-downloading.
        cached = run_index["urls"].get(item["url"]) if cross_keyword_dedupe else None
        reused = False
        if cached and Path(cached).exists():
            try:
                os.link(cached, dest)
            except OSError:
                shutil.copy2(cached, dest)
            reused = True
            print(f"  ♻ 复用已有文件（省一次下载）: {dest.name}")
        else:
            referer = "https://image.so.com/" if item["source"] == "so360" else None
            ua = get_ua() if item["source"] == "commons" else None
            if not download_file(item["url"], dest, referer=referer, ua=ua,
                                 timeout=DOWNLOAD_TIMEOUT.get(atype, 120)):
                continue

        if verify:
            ok, info = verify_media(dest, atype)
            if not ok:
                print(f"  ✗ 校验未通过（{info.get('reason')}），已删除 {dest.name}")
                dest.unlink(missing_ok=True)
                continue
        else:
            info = {"bytes": dest.stat().st_size}

        reason = quality_issue(info.get("width"), info.get("height"), info.get("duration"),
                               min_width, orientation, min_duration)
        if reason:
            print(f"  ⤫ 实际尺寸/时长不符（{reason}），已删除 {dest.name}")
            summary["filtered_quality"] += 1
            dest.unlink(missing_ok=True)
            continue

        digest = md5_file(dest)
        if digest in known_md5:
            print(f"  ⧉ 与已有文件重复（{known_md5[digest]}），跳过 {dest.name}")
            duplicates.append({"file": dest.name, "of": known_md5[digest],
                               "url": item["url"], "detected_at": now_iso()})
            known_urls.add(item["url"])
            dest.unlink(missing_ok=True)
            continue

        entry = build_entry(item, dest, info, digest)
        if reused:
            entry["reused_from"] = str(Path(cached).resolve())
            summary["reused"] += 1
        entries.append(entry)
        known_md5[digest] = dest.name
        known_urls.add(item["url"])
        run_index["urls"][item["url"]] = str(dest.resolve())
        run_index["files"][digest] = str(dest.resolve())
        downloaded[atype].append(dest)
        # Only pause after a real transfer; hardlinks cost nothing.
        if not reused:
            time.sleep(1.2 if item["source"] == "commons" else 0.3)

    if cross_keyword_dedupe:
        save_run_index(index_path, run_index)

    payload = {
        "keyword": keyword,
        "query": {"type": asset_type, "limit": limit,
                  "sources": only_sources or "auto"},
        "generated_at": now_iso(),
        "counts": {k: len(v) for k, v in downloaded.items() if v},
        "items": entries,
        "duplicates": duplicates,
        "notes": notes,
    }
    write_provenance(prov_path, payload)
    summary["provenance"] = str(prov_path)
    summary["existing"] = len(entries)
    # Report the whole folder, not just this run, so a rerun does not look clean.
    summary["unknown_license"] = sum(
        1 for entry in entries
        if str(entry.get("license", "")).lower().startswith("unknown"))

    print(f"\n{'=' * 60}")
    print("  下载完成")
    print(f"{'=' * 60}")
    for atype, files in downloaded.items():
        if not files:
            continue
        print(f"  {atype}: {len(files)} 个")
        for path in files:
            print(f"    - {path.name} ({path.stat().st_size / 1024:.0f} KB)")
    if duplicates:
        print(f"  ⧉ 跳过重复: {len(duplicates)} 个")
    if summary["filtered_quality"]:
        print(f"  ⤫ 尺寸/方向/时长过滤: {summary['filtered_quality']} 个")
    if summary["reused"]:
        print(f"  ♻ 跨关键词复用: {summary['reused']} 个（未重复下载）")
    if summary["unknown_license"]:
        print(f"  ⚠ {summary['unknown_license']} 个素材许可未知（360/Bing 索引），"
              f"商用前请核实版权或改用 --licensed-only")
    print(f"  📝 provenance: {prov_path}")
    print()
    return finish()


def _pad(text: str, width: int) -> str:
    shown = sum(2 if ord(ch) > 0x2E80 else 1 for ch in text)
    return text + " " * max(0, width - shown)


def print_sources() -> None:
    rows = sources.list_sources()
    print(f"\n{_pad('来源', 10)}{_pad('类型', 24)}{_pad('状态', 24)}说明")
    print("─" * 100)
    for row in rows:
        status = "可用" if row["available"] else "缺 " + (row["requires"] or "KEY")
        print(f"{_pad(row['name'], 10)}{_pad('/'.join(row['types']), 24)}"
              f"{_pad(status, 24)}{row['description']}")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Download free stock assets from multiple sources"
    )
    parser.add_argument(
        "--type", "-t",
        choices=["image", "video", "music", "all"],
        default="all",
        help="Asset type to search (default: all)"
    )
    parser.add_argument(
        "--keyword", "-k",
        help="Search keyword (required unless --list-sources)"
    )
    parser.add_argument(
        "--output", "-o",
        default="./素材",
        help="Output directory (default: ./素材)"
    )
    parser.add_argument(
        "--limit", "-l",
        type=int,
        default=5,
        help="Max downloads per asset type (default: 5)"
    )
    parser.add_argument(
        "--source", "-s",
        default="",
        help="Restrict to comma-separated sources, e.g. commons,so360 (default: auto)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List candidates without downloading"
    )
    parser.add_argument(
        "--no-verify",
        action="store_true",
        help="Skip PIL/ffprobe decoding (size + magic bytes only)"
    )
    parser.add_argument(
        "--provenance",
        default="",
        help=f"Override provenance path (default: <output>/<keyword>/{PROVENANCE_NAME})"
    )
    parser.add_argument(
        "--list-sources",
        action="store_true",
        help="Print the source registry and exit"
    )
    parser.add_argument(
        "--licensed-only",
        action="store_true",
        help="Drop results whose license is unknown (360/Bing)"
    )
    parser.add_argument(
        "--allow-unknown-license",
        action="store_true",
        help="Explicitly accept unknown-license assets as final delivery "
             "(default: warn and leave to manual review)"
    )
    parser.add_argument(
        "--min-width",
        type=int,
        default=0,
        help="Drop assets narrower than N px (default: 0 = off)"
    )
    parser.add_argument(
        "--orientation",
        choices=list(ORIENTATIONS),
        default="any",
        help="Keep only portrait / landscape / square assets (default: any)"
    )
    parser.add_argument(
        "--min-duration",
        type=float,
        default=0.0,
        help="Drop audio/video shorter than N seconds (default: 0 = off)"
    )
    parser.add_argument(
        "--no-relevance-filter",
        action="store_true",
        help="Keep loosely related Bing/360 titles (default: filtered)"
    )
    parser.add_argument(
        "--no-cross-dedupe",
        action="store_true",
        help="Do not reuse identical URLs already fetched for other keywords"
    )
    parser.add_argument(
        "--verify-existing",
        action="store_true",
        help="Audit provenance.json against files on disk, then exit"
    )
    parser.add_argument(
        "--prune",
        action="store_true",
        help="With --verify-existing: drop entries whose file is missing or broken"
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Disable the headless Playwright fallback (Pixabay music)"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print a machine-readable run summary to stdout (logs go to stderr)"
    )
    args = parser.parse_args()

    if args.no_browser:
        os.environ["FSD_DISABLE_BROWSER"] = "1"

    if args.list_sources:
        print_sources()
        return 0
    if not args.keyword:
        parser.error("the following arguments are required: --keyword/-k")

    only = [s.strip() for s in args.source.split(",") if s.strip()] if args.source else None
    if only:
        unknown = [s for s in only if s not in sources.names()]
        if unknown:
            parser.error(f"未知来源: {', '.join(unknown)}；可选: {', '.join(sources.names())}")

    if args.verify_existing:
        target = Path(args.output) / safe_filename(args.keyword)
        prov = Path(args.provenance) if args.provenance else target / PROVENANCE_NAME
        report: dict = {}
        audit_provenance(target, prov, verify=not args.no_verify,
                         prune=args.prune, summary_out=report)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print_audit(report)
        # With --prune the missing/broken entries are gone afterwards, so only
        # unresolvable problems (md5 drift) still count as a failure.
        missing = 0 if args.prune else len(report["missing"])
        broken = 0 if args.prune else len(report["broken"])
        problems = missing + broken + len(report["md5_mismatch"])
        if not report["provenance_exists"]:
            return 1
        return 0 if problems == 0 else 1

    summary: dict = {}
    kwargs = dict(
        asset_type=args.type,
        keyword=args.keyword,
        output_dir=Path(args.output),
        limit=args.limit,
        only_sources=only,
        dry_run=args.dry_run,
        verify=not args.no_verify,
        provenance_path=Path(args.provenance) if args.provenance else None,
        licensed_only=args.licensed_only,
        allow_unknown_license=args.allow_unknown_license,
        min_width=args.min_width,
        orientation=args.orientation,
        min_duration=args.min_duration,
        relevance=not args.no_relevance_filter,
        cross_keyword_dedupe=not args.no_cross_dedupe,
        summary_out=summary,
    )
    try:
        if args.json:
            # Human-readable progress must not pollute the JSON on stdout.
            with contextlib.redirect_stdout(sys.stderr):
                search_and_download(**kwargs)
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            search_and_download(**kwargs)
    except ValueError as exc:
        # Source layers raise SourceError/ValueError for bad input; a
        # UnicodeError (e.g. a console encoding bug) must surface as a
        # traceback, not as "invalid arguments".
        if isinstance(exc, UnicodeError):
            raise
        parser.error(str(exc))

    if args.dry_run:
        return 0
    # Exit 1 only when the keyword folder ends up with nothing at all; a rerun
    # that is fully de-duplicated still counts as success (existing > 0).
    return 0 if (summary.get("total") or summary.get("existing")) else 1


if __name__ == "__main__":
    sys.exit(main())
