#!/usr/bin/env python3
"""dupe-clean: find near-duplicate documents in a folder.

Scans a folder of business documents (.txt, .md, .docx), groups documents
that are nearly the same text with small edits, recommends which copy to
keep and why, and moves the rest to a quarantine folder with a receipt,
so nothing is ever deleted and everything can be restored with one
command.

Similarity is word shingles (5 words) plus Jaccard. Exact duplicates
(same SHA256) are reported as exact groups. Dry run is the default.

Standard library only. No network. Nothing is deleted, ever.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import zipfile
from datetime import datetime

VERSION = "0.1.0"

READABLE_EXTENSIONS = (".txt", ".md", ".docx")
DEFAULT_EXCLUDES = (".git", "node_modules", "__pycache__", ".venv")
SHINGLE_SIZE = 5
MIN_WORDS = 50
DEFAULT_THRESHOLD = 0.6

WORD_RE = re.compile(r"[^a-z0-9]+")
DOCX_TEXT_RE = re.compile(r"<w:t[^>]*>(.*?)</w:t>", re.DOTALL)


def _normalize(text):
    """Lowercase, strip punctuation, split into words."""
    return WORD_RE.sub(" ", text.lower()).split()


def _shingles(words, size=SHINGLE_SIZE):
    """Set of word n-grams; empty when the text is too short."""
    if len(words) < size:
        return set()
    return {tuple(words[i:i + size]) for i in range(len(words) - size + 1)}


def _jaccard(left, right):
    """Jaccard similarity, 0.0-1.0, rounded to 3 decimals."""
    union = left | right
    if not union:
        return 0.0
    return round(len(left & right) / len(union), 3)


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_docx_text(path):
    """Paragraph text from a .docx file, stdlib zipfile plus regex."""
    with zipfile.ZipFile(path) as archive:
        xml = archive.read("word/document.xml").decode("utf-8", errors="replace")
    runs = DOCX_TEXT_RE.findall(xml)
    return " ".join(runs)


def _read_text(path):
    """Text of a readable file, or None when it cannot be read."""
    lower = path.lower()
    try:
        if lower.endswith(".docx"):
            return _read_docx_text(path)
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError, zipfile.BadZipFile, KeyError):
        return None


def _is_excluded(path, folder, excludes):
    parts = os.path.relpath(path, folder).split(os.sep)
    return any(part in excludes for part in parts)


def scan_folder(folder, threshold, excludes):
    """Scan a folder. Returns a plain-data dict."""
    folder_abs = os.path.abspath(folder)
    files = []
    ignored = 0
    unreadable = []
    for root, dirs, names in os.walk(folder_abs):
        dirs[:] = [d for d in dirs if d not in excludes]
        for name in sorted(names):
            path = os.path.join(root, name)
            if not name.lower().endswith(READABLE_EXTENSIONS):
                ignored += 1
                continue
            if _is_excluded(path, folder_abs, excludes):
                ignored += 1
                continue
            size = os.path.getsize(path)
            mtime = os.path.getmtime(path)
            text = _read_text(path)
            if text is None:
                unreadable.append(path)
                continue
            words = _normalize(text)
            files.append({
                "path": path,
                "size": size,
                "mtime": mtime,
                "words": len(words),
                "shingles": _shingles(words),
                "sha256": _sha256(path),
            })

    too_short = [f for f in files if f["words"] < MIN_WORDS]
    candidates = [f for f in files if f["words"] >= MIN_WORDS]

    exact_groups = []
    by_hash = {}
    for entry in candidates:
        by_hash.setdefault(entry["sha256"], []).append(entry)
    for members in by_hash.values():
        if len(members) > 1:
            exact_groups.append(members)

    in_exact = set()
    for members in exact_groups:
        for entry in members:
            in_exact.add(entry["path"])

    # Union-find over near-duplicate pairs.
    parent = {entry["path"]: entry["path"] for entry in candidates}

    def find(key):
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    def union(left, right):
        parent[find(left)] = find(right)

    for i, left in enumerate(candidates):
        for right in candidates[i + 1:]:
            if left["path"] in in_exact and right["path"] in in_exact:
                continue
            if _jaccard(left["shingles"], right["shingles"]) >= threshold:
                union(left["path"], right["path"])

    near_roots = {}
    for entry in candidates:
        if entry["path"] in in_exact:
            continue
        near_roots.setdefault(find(entry["path"]), []).append(entry)
    near_groups = [members for members in near_roots.values() if len(members) > 1]

    def build_group(members, kind):
        keeper, reason = _pick_keeper(members)
        items = []
        for entry in members:
            if entry is keeper:
                score = 1.0
            elif kind == "exact":
                score = 1.0
            else:
                score = _jaccard(entry["shingles"], keeper["shingles"])
            items.append({
                "path": entry["path"],
                "size": entry["size"],
                "mtime": entry["mtime"],
                "words": entry["words"],
                "similarity_to_keeper": score,
                "is_keeper": entry is keeper,
            })
        items.sort(key=lambda item: (not item["is_keeper"], item["path"]))
        reclaimable = sum(
            item["size"] for item in items if not item["is_keeper"]
        )
        return {
            "kind": kind,
            "keeper": keeper["path"],
            "keep_reason": reason,
            "members": items,
            "reclaimable_bytes": reclaimable,
        }

    exact_out = [build_group(members, "exact") for members in exact_groups]
    near_out = [build_group(members, "near") for members in near_groups]
    exact_out.sort(key=lambda group: group["keeper"])
    near_out.sort(key=lambda group: group["keeper"])

    return {
        "folder": folder_abs,
        "threshold": threshold,
        "scanned": len(files),
        "readable": len(candidates) + len(too_short),
        "ignored": ignored,
        "unreadable": unreadable,
        "too_short": [f["path"] for f in too_short],
        "exact_groups": exact_out,
        "near_groups": near_out,
        "total_reclaimable_bytes": sum(
            group["reclaimable_bytes"] for group in exact_out + near_out
        ),
    }


def _pick_keeper(members):
    """Newest wins; ties go to the longest text, then the shortest path."""
    newest = max(entry["mtime"] for entry in members)
    newest_members = [e for e in members if e["mtime"] == newest]
    if len(newest_members) == 1:
        return newest_members[0], "newest"
    longest = max(entry["words"] for entry in newest_members)
    longest_members = [e for e in newest_members if e["words"] == longest]
    if len(longest_members) == 1:
        return longest_members[0], "longest"
    keeper = min(longest_members, key=lambda e: len(e["path"]))
    return keeper, "shortest path"


def quarantine(result, qdir):
    """Move every non-keeper to the quarantine folder; write a receipt."""
    qdir_abs = os.path.abspath(qdir)
    folder_abs = result["folder"]
    if qdir_abs == folder_abs or qdir_abs.startswith(folder_abs + os.sep):
        raise ValueError(
            "quarantine folder must not be inside the scanned folder"
        )
    os.makedirs(qdir_abs, exist_ok=True)
    moved = []
    used_names = set()
    for group in result["exact_groups"] + result["near_groups"]:
        for item in group["members"]:
            if item["is_keeper"]:
                continue
            name = os.path.basename(item["path"])
            target = os.path.join(qdir_abs, name)
            counter = 1
            while (target in used_names
                   or os.path.exists(target)):
                base, ext = os.path.splitext(name)
                target = os.path.join(qdir_abs, "%s-%d%s" % (base, counter, ext))
                counter += 1
            used_names.add(target)
            shutil.move(item["path"], target)
            moved.append({
                "original": item["path"],
                "quarantined": target,
                "sha256": _sha256(target),
                "group": group["keeper"],
                "keep_reason": group["keep_reason"],
            })
    receipt = {
        "version": VERSION,
        "quarantine_dir": qdir_abs,
        "moved": moved,
    }
    receipt_path = os.path.join(qdir_abs, "receipt.json")
    with open(receipt_path, "w", encoding="utf-8") as handle:
        json.dump(receipt, handle, indent=2, ensure_ascii=False)
    return receipt_path, moved


def restore(receipt_path):
    """Move every file in a receipt back to its original path."""
    with open(receipt_path, encoding="utf-8") as handle:
        receipt = json.load(handle)
    moved = receipt.get("moved", [])
    for entry in moved:
        if os.path.exists(entry["original"]):
            raise ValueError(
                "refusing to overwrite existing file: %s" % entry["original"]
            )
    restored = []
    for entry in moved:
        parent = os.path.dirname(entry["original"])
        os.makedirs(parent, exist_ok=True)
        shutil.move(entry["quarantined"], entry["original"])
        restored.append(entry["original"])
    os.remove(receipt_path)
    return restored


def render_report(result):
    """Render the Markdown plan."""
    lines = []
    lines.append("# Duplicate document report")
    lines.append("")
    lines.append("Folder: %s - threshold %.2f, %d files scanned."
                 % (result["folder"], result["threshold"], result["scanned"]))
    lines.append("")
    lines.append(
        "Exact duplicate groups: %d. Near-duplicate groups: %d. "
        "Reclaimable space if the non-keeper copies go to quarantine: "
        "%d bytes."
        % (
            len(result["exact_groups"]),
            len(result["near_groups"]),
            result["total_reclaimable_bytes"],
        )
    )
    lines.append("")
    if result["too_short"]:
        lines.append(
            "%d file(s) were too short to judge (under %d words) and were "
            "left alone:"
            % (len(result["too_short"]), MIN_WORDS)
        )
        for path in result["too_short"]:
            lines.append("- %s" % path)
        lines.append("")
    if result["unreadable"]:
        lines.append("%d file(s) could not be read and were left alone:"
                    % len(result["unreadable"]))
        for path in result["unreadable"]:
            lines.append("- %s" % path)
        lines.append("")
    for group in result["exact_groups"] + result["near_groups"]:
        label = "Exact duplicates" if group["kind"] == "exact" else "Near duplicates"
        lines.append("## %s" % label)
        lines.append("")
        lines.append(
            "Keep: %s (%s). Reclaimable: %d bytes."
            % (group["keeper"], group["keep_reason"],
               group["reclaimable_bytes"])
        )
        lines.append("")
        lines.append("| File | Size | Similarity to keeper |")
        lines.append("|---|---|---|")
        for item in group["members"]:
            marker = " (keeper)" if item["is_keeper"] else ""
            lines.append("| %s%s | %d | %.3f |"
                         % (item["path"], marker, item["size"],
                            item["similarity_to_keeper"]))
        lines.append("")
    if not result["exact_groups"] and not result["near_groups"]:
        lines.append("No duplicate or near-duplicate groups found.")
        lines.append("")
    lines.append(
        "Similarity is a heuristic. A contract and its amendment can look "
        "near-identical and both be legally needed. Review each group "
        "before quarantining anything."
    )
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Find near-duplicate documents in a folder."
    )
    parser.add_argument("folder", nargs="?", default=None,
                        help="folder to scan")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD,
                        help="Jaccard threshold 0.0-1.0 (default 0.6)")
    parser.add_argument("--exclude", action="append", default=[],
                        help="extra path part to exclude (repeatable)")
    parser.add_argument("--quarantine", default=None,
                        help="move non-keeper files to this folder")
    parser.add_argument("--restore", default=None,
                        help="restore files from this receipt.json")
    parser.add_argument("--out", default=None,
                        help="save the Markdown report to this file")
    parser.add_argument("--json", action="store_true",
                        help="print machine-readable output")
    parser.add_argument("--version", action="version",
                        version="dupe-clean %s" % VERSION)
    args = parser.parse_args(argv)

    if args.restore:
        if args.quarantine or args.folder:
            parser.error("--restore cannot be used with --quarantine or a folder")
        try:
            restored = restore(args.restore)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print("error: restore failed: %s" % exc, file=sys.stderr)
            return 2
        print("restored %d file(s)" % len(restored))
        return 0

    if not args.folder:
        parser.error("a folder to scan is required")
    if not 0.0 <= args.threshold <= 1.0:
        parser.error("--threshold must be between 0.0 and 1.0")
    if args.quarantine and os.path.abspath(args.quarantine) == os.path.abspath(args.folder):
        parser.error("quarantine folder must not be the scanned folder")
    if not os.path.isdir(args.folder):
        print("error: folder not found: %s" % args.folder, file=sys.stderr)
        return 2

    excludes = tuple(DEFAULT_EXCLUDES) + tuple(args.exclude)
    result = scan_folder(args.folder, args.threshold, excludes)

    if args.quarantine:
        try:
            receipt_path, moved = quarantine(result, args.quarantine)
        except (OSError, ValueError) as exc:
            print("error: quarantine failed: %s" % exc, file=sys.stderr)
            return 2
        result["quarantined"] = len(moved)
        result["receipt"] = receipt_path

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        report = render_report(result)
        if args.quarantine:
            report += ("\nMoved %d file(s) to quarantine. Receipt: %s\n"
                       % (result["quarantined"], result["receipt"]))
        if args.out:
            with open(args.out, "w", encoding="utf-8") as handle:
                handle.write(report)
            print("report written to %s" % args.out)
        else:
            print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
