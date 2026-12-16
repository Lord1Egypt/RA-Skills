"""Fingerprint reviewed source spans and locate claims that need another read."""

import base64
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re

from probe import MAX_TEXT_BYTES, read_text
from source_scope import excluded, link_or_junction, source_path

# Lines on each side of a cited block whose change is worth a skim: an annotation, a guard or a new argument.
NEAR = 5
# Files beside the cited ones that are fingerprinted, per folder. A larger folder is left out.
FOLDER_LIMIT = 200


PREFIX = "<!-- code-handover evidence-v1:"
HEADER = re.compile(re.escape(PREFIX) + r"([A-Za-z0-9+/=]+) -->\n")


def fingerprint(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def unpack(body):
    if not body.startswith(PREFIX):
        return None, body
    match = HEADER.match(body)
    if not match:
        raise ValueError("Malformed evidence header")
    data = json.loads(base64.b64decode(match[1], validate=True).decode())
    if not isinstance(data, dict) or not isinstance(data.get("claims"), dict) or not data.get("source"):
        raise ValueError("Invalid evidence record")
    return data, body[match.end():]


class SourceBlocks:
    def __init__(self, root):
        self.root = root
        self.files = {}
        self.starts = {}
        self.coverage = {"files_read": [], "bytes_read": 0, "skipped": {}}

    def read(self, name):
        if not isinstance(name, str) or not name or "\\" in name or Path(name).as_posix() != name:
            raise ValueError(f"Expected a source-relative POSIX path: {name}")
        if name not in self.files:
            try:
                lines = read_text(self.root, Path(name), self.coverage)
            except (ValueError, OSError) as exc:
                self.coverage["skipped"][name] = str(exc)
                lines = None
            self.files[name] = lines
        return self.files[name]

    def capture(self, item):
        path, line, text = item["path"], item["line"], item["text"]
        if type(line) is not int or line < 1 or not isinstance(text, str) or not text.strip():
            raise ValueError("Each source span needs a positive line and its exact reviewed text")
        block = text.replace("\r\n", "\n").split("\n")
        lines = self.read(path)
        if lines is None:
            raise ValueError(f"Cannot read {path}: {self.coverage['skipped'].get(path, 'unreadable')}")
        if lines[line - 1:line - 1 + len(block)] != block:
            found = lines[line - 1] if line <= len(lines) else f"(the file has only {len(lines)} lines)"
            raise ValueError(f"Reviewed excerpt does not match {path}:{line}; the file has {found[:80]!r} there")
        # The window keeps its full length past the end of the file, so lines added at the end count as nearby.
        start = max(1, line - NEAR)
        length = line + len(block) + NEAR - start
        span = {"path": path, "line": line, "length": len(block), "first": fingerprint(block[0]),
                "sha256": fingerprint("\n".join(block)),
                "near": fingerprint("\n".join(lines[start - 1:start - 1 + length])), "near_from": start,
                "near_length": length}
        return {**span, "unique": len(self.positions(span, lines)) == 1}

    @staticmethod
    def same(span, lines, offset):
        block = lines[offset:offset + span["length"]]
        return len(block) == span["length"] and fingerprint("\n".join(block)) == span["sha256"]

    def positions(self, span, lines):
        """Every line where the block occurs."""
        path = span["path"]
        if path not in self.starts:
            offsets = defaultdict(list)
            for n, value in enumerate(lines):
                offsets[fingerprint(value)].append(n)
            self.starts[path] = offsets
        return [n + 1 for n in self.starts[path].get(span["first"], ()) if self.same(span, lines, n)]

    def near_changed(self, span, offset):
        """Whether the lines around a block that did not change are different now."""
        if "near" not in span:
            return False
        lines = self.read(span["path"]) or []
        start = span["near_from"] - 1 + offset
        return start < 0 or fingerprint("\n".join(lines[start:start + span["near_length"]])) != span["near"]

    def folder(self, name):
        """Short fingerprints of the readable files in one source folder, or None when it is too large or unreadable."""
        try:
            path = source_path(self.root, name) if name != "." else self.root
            entries = sorted(path.iterdir())
        except (ValueError, OSError):
            return None
        files = {}
        for entry in entries:
            try:
                if excluded(self.root, entry) or link_or_junction(entry) or not entry.is_file():
                    continue
                with entry.open("rb") as handle:
                    files[entry.name] = hashlib.sha256(handle.read(MAX_TEXT_BYTES + 1)).hexdigest()[:16]
            except OSError:
                continue
            if len(files) > FOLDER_LIMIT:
                return None
        return files

    def compare(self, span):
        lines = self.read(span["path"])
        if lines is None:
            return {"status": "unavailable"}
        if self.same(span, lines, span["line"] - 1):
            return {"status": "unchanged"}
        positions = self.positions(span, lines)
        # With copies in the file when it was cited, one left over may be another copy while the cited one was edited.
        if len(positions) == 1 and span.get("unique"):
            return {"status": "moved", "current_line": positions[0]}
        return {"status": "ambiguous", "candidates": positions} if positions else {"status": "changed"}


def source_ref(root, note):
    """Describe the source root relative to a note so a committed record is portable."""
    try:
        return {"source_rel": Path(os.path.relpath(root, note.parent)).as_posix()}
    except ValueError:  # another drive on Windows
        return {"source": str(root)}


def record_root(record, note):
    if "source_rel" in record:
        return (note.parent / record["source_rel"]).resolve()
    return Path(record["source"])


def capture_claims(claims, sources, note=None):
    if not isinstance(claims, dict) or not claims:
        raise ValueError("claims must map business statements to nonempty lists of source spans")
    captured = {}
    for claim, spans in claims.items():
        if not claim.strip() or not isinstance(spans, list) or not spans:
            raise ValueError("Each tracked claim needs a name and at least one source span")
        captured[claim] = [sources.capture(item) for item in spans]
    source = source_ref(sources.root, note) if note is not None else {"source": str(sources.root)}
    return {**source, "claims": captured}


def reviewed_claims(record):
    """The claims someone listed on purpose, without those taken from citations in the text."""
    cited = record.get("cited") if isinstance(record.get("cited"), list) else []
    return {name: spans for name, spans in record["claims"].items() if name not in cited}


def cited_span(sources, path, first, last):
    lines = sources.read(path)
    numbers = [number for number in range(first, last + 1)
               if lines is not None and 0 < number <= len(lines) and lines[number - 1].strip()]
    if not numbers:
        return None
    start, end = numbers[0], numbers[-1]
    return sources.capture({"path": path, "line": start, "text": "\n".join(lines[start - 1:end])})


def carried(span, earlier):
    """A citation renumbered to where its lines moved keeps the earlier surroundings, so a change next to it still shows.

    Only the same statement's earlier spans count: a reworded statement was written after reading the code again.
    """
    if span is None:
        return span
    found = {(old["line"], old["near"], old.get("near_from", old["line"]), old.get("near_length", 1))
             for old in earlier
             if (old["path"], old["sha256"], old["length"]) == (span["path"], span["sha256"], span["length"]) and "near" in old}
    if len(found) != 1:
        return span  # several earlier blocks read the same: which one moved here is unknown
    (line, near, start, length), = found
    if line == span["line"]:
        return span
    return {**span, "near": near, "near_from": max(1, start + span["line"] - line), "near_length": length}


def add_cited(record, statements, sources, note, before=None):
    """Track the lines a note cites, next to its reviewed claims.

    A statement that still reads the same keeps its earlier fingerprints. Taking new ones on every save would mark a
    stale statement as current without anyone rereading the source.
    """
    claims = dict(record["claims"]) if record else {}
    covered = [span for spans in claims.values() for span in spans]
    cited = []
    for statement, ranges in statements.items():
        name = statement if statement not in claims else f"{statement} (citation)"
        earlier = before["claims"].get(name, []) if before else []
        spans = []
        for path, first, last in dict.fromkeys(ranges):
            def within(span):
                return span["path"] == path and first <= span["line"] and span["line"] + span["length"] - 1 <= last

            if any(span["path"] == path and span["line"] <= first and last < span["line"] + span["length"]
                   for span in covered):
                continue
            span = next(filter(within, earlier), None) or carried(cited_span(sources, path, first, last), earlier)
            if span is not None:
                spans.append(span)
        if spans:
            claims[name] = spans
            cited.append(name)
    if not claims:
        return None
    return {**source_ref(sources.root, note), "claims": claims, **({"cited": cited} if cited else {})}


def folder_prints(record, sources, before=None):
    """Fingerprint the files beside the cited ones, so that `check` can name a changed or new file no note cites.

    As with statements, a folder keeps its earlier fingerprints until someone saves the note as reviewed.
    """
    earlier = before.get("folders") if before and isinstance(before.get("folders"), dict) else {}
    folders = {}
    for name in sorted({Path(span["path"]).parent.as_posix() for spans in record["claims"].values() for span in spans}):
        files = earlier.get(name) if isinstance(earlier.get(name), dict) else sources.folder(name)
        if files is not None:
            folders[name] = files
    return {**record, "folders": folders} if folders else record


def cleared_warnings(before, after, sources):
    """Stale citations whose sentence was reworded or removed, so that saving the note stops warning about them."""
    kept = after["claims"] if after else {}
    cited = [name for name in before["claims"] if name not in reviewed_claims(before) and name not in kept]
    observations = observe(before, sources) if cited else {}
    return [{"claim": name, "path": span["path"], "line": span["line"], "status": observations[span_key(span)]["status"]}
            for name in cited for span in before["claims"][name]
            if observations[span_key(span)]["status"] not in {"unchanged", "moved"}]


def valid_record(record):
    """A committed record is untrusted input: reject anything that is not the shape `save` writes."""
    if not isinstance(record, dict) or not isinstance(record.get("claims"), dict):
        return False
    if not isinstance(record.get("source_rel", record.get("source")), str):
        return False
    folders = record.get("folders", {})
    if not isinstance(folders, dict) or not all(
            isinstance(name, str) and isinstance(files, dict)
            and all(isinstance(key, str) and isinstance(value, str) for key, value in files.items())
            for name, files in folders.items()):
        return False
    for spans in record["claims"].values():
        if not isinstance(spans, list):
            return False
        for span in spans:
            if not (isinstance(span, dict) and isinstance(span.get("path"), str)
                    and all(type(span.get(key)) is int and span[key] > 0 for key in ("line", "length"))
                    and all(isinstance(span.get(key), str) for key in ("sha256", "first"))
                    and type(span.get("unique", False)) is bool
                    and isinstance(span.get("near", ""), str)
                    and all(type(span.get(key, 1)) is int and span.get(key, 1) > 0 for key in ("near_from", "near_length"))):
                return False
    return True


def span_key(span):
    return span["path"], span["line"], span["length"], span["sha256"]


def observe(record, sources):
    """Compare every span of a note, using the spans around it in the same file to tell a shift from a change."""
    observations = {}
    by_file = defaultdict(list)
    for spans in record["claims"].values():
        for span in spans:
            key = span_key(span)
            if key not in observations:
                observations[key] = sources.compare(span)
                by_file[span["path"]].append(key)
    for keys in by_file.values():
        keys.sort(key=lambda key: key[1])
        settle_repeated_blocks(keys, observations)
        flag_reordered_blocks(keys, observations)
    for observation in observations.values():
        observation.pop("candidates", None)
    return observations


def shift(key, observation):
    if observation["status"] == "unchanged":
        return 0
    return observation["current_line"] - key[1] if observation["status"] == "moved" else None


def settle_repeated_blocks(keys, observations):
    """A block that was not unique is only moved when the nearest settled spans shifted to one of its copies."""
    shifts = [shift(key, observations[key]) for key in keys]
    following = None
    after = [None] * len(keys)
    for index in range(len(keys) - 1, -1, -1):
        after[index] = following
        following = shifts[index] if shifts[index] is not None else following
    before = None
    for index, key in enumerate(keys):
        if observations[key]["status"] == "ambiguous":
            nearest = {value for value in (before, after[index]) if value is not None}
            if len(nearest) == 1:
                line = key[1] + nearest.pop()
                if line in observations[key]["candidates"]:
                    observations[key] = {"status": "moved", "current_line": line}
        elif shifts[index] is not None:
            before = shifts[index]


def flag_reordered_blocks(keys, observations):
    """Identical lines in a different order can behave differently, so they need another read."""
    settled = [(key, key[1] + shift(key, observations[key])) for key in keys
               if shift(key, observations[key]) is not None]
    settled.sort(key=lambda item: (item[0][1], item[1]))
    reordered = set()
    highest = 0
    for key, line in settled:
        if line < highest:
            reordered.add(key)
        highest = max(highest, line)
    lowest = None
    for key, line in reversed(settled):
        if lowest is not None and line > lowest:
            reordered.add(key)
        lowest = line if lowest is None else min(lowest, line)
    for key in reordered:
        if observations[key]["status"] == "moved":
            observations[key]["status"] = "reordered"


def check_note(name, record, sources, result, note):
    if record is None:
        result["note_issues"][name] = "untracked"
        return
    if not valid_record(record):
        raise ValueError(f"Invalid evidence record for {name}")
    if record_root(record, note) != sources.root:
        result["note_issues"][name] = "different_source_root"
        return
    observations = observe(record, sources)
    for claim, spans in record["claims"].items():
        changes = []
        for span in spans:
            observation = observations[span_key(span)]
            if observation["status"] != "unchanged":
                changes.append({"path": span["path"], "line": span["line"], "length": span["length"], **observation})
        if not changes:
            result["unchanged_claims"] += 1
            continue
        # Lines that only shifted still say what the claim says. The citation is off, the claim is not.
        shifted = all(change["status"] == "moved" for change in changes)
        result["moved" if shifted else "review"].append({"note": name, "claim": claim, "evidence": changes})
    # A file with a stale claim is reopened anyway.
    flagged = {change["path"] for item in result["review"] if item["note"] == name for change in item["evidence"]}
    nearby = defaultdict(list)
    for claim, spans in record["claims"].items():
        for span in spans:
            offset = shift(span_key(span), observations[span_key(span)])
            if span["path"] not in flagged and offset is not None and sources.near_changed(span, offset):
                if claim not in nearby[span["path"]]:
                    nearby[span["path"]].append(claim)
    result["changed_elsewhere"].extend({"note": name, "path": path, "claims": claims}
                                       for path, claims in sorted(nearby.items()))
    cited = {span["path"] for spans in record["claims"].values() for span in spans}
    result.setdefault("cited_paths", set()).update(cited)
    for folder, files in sorted(record.get("folders", {}).items()):
        now = sources.folder(folder)
        if now is None:
            continue
        for file in sorted(set(files) | set(now)):
            path = file if folder == "." else f"{folder}/{file}"
            if path not in cited and files.get(file) != now.get(file):
                status = "added" if file not in files else "removed" if file not in now else "changed"
                item = result["uncited_changes"].setdefault(path, {"status": status, "notes": []})
                item["notes"].append(name)
