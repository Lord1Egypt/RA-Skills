"""Inspect and save a selected set of handover documents. CLI output is JSON."""

import argparse
from contextlib import contextmanager, ExitStack
from datetime import datetime
import json
import os
import re
from pathlib import Path
import sys
import tempfile
from typing import NamedTuple, Optional

from probe import add_source_scope_flags
from citations import BACK_LABEL, Citations, require_citations
from document_render import dense_lines, draft_sections, plan_example, render_document
from evidence_changes import (PREFIX, SourceBlocks, add_cited, capture_claims, check_note, cleared_warnings,
                              folder_prints, record_root, reviewed_claims, valid_record)
from feature_coverage import collect_features, draft_gaps, undocumented_routes, verify_features
from jsonout import dump_json
from markdown_links import NOTE, file_links, note_path, validate_delivery, verified_links
from reading_gaps import BLOCKING, RULE_FILES, explained, open_rows, reading_gaps, reading_list
from note_state import MARKER, digest, recovery_records, save_record, snapshot


class SaveError(ValueError):
    def __init__(self, **report):
        super().__init__("Document save stopped")
        self.report = report


@contextmanager
def writer_lock(output):
    # An OS lock is released on process exit. Keep its inode stable across writers.
    name = "code-handover-" + digest(os.path.normcase(str(output)).encode()) + ".lock"
    with (Path(tempfile.gettempdir()) / name).open("a+b") as lock:
        lock.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def save(output, source, plan, replace=()):
    docs = plan["documents"]
    if not isinstance(docs, dict) or "index.md" not in docs:
        raise ValueError("Include the merged index.md in documents")
    if set(replace) - docs.keys():
        raise ValueError("--replace must name a planned document")
    with writer_lock(output):
        return save_locked(output, source, docs, set(replace))


def read_draft(folder):
    """Documents from a folder of Markdown notes, with their reviewed lines in an optional claims.json."""
    documents = {}
    for path in sorted(folder.rglob("*.md")):
        name = path.relative_to(folder).as_posix()
        if not NOTE.fullmatch(name):
            raise ValueError(f"Invalid note name: {name}")
        text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
        kind = expected_template(name)
        sections, language = draft_sections(kind, text, name)
        documents[name] = {"template": kind, "language": language, "sections": sections, "draft": text}
    if not documents:
        raise ValueError(f"No Markdown notes in the draft folder: {folder}")
    claims = folder / "claims.json"
    if claims.is_file():
        reviewed = json.loads(claims.read_text(encoding="utf-8-sig"))
        unknown = sorted(reviewed.keys() - documents.keys())
        if unknown:
            raise ValueError(f"claims.json names notes that are not in the draft: {', '.join(unknown)}")
        for name, entries in reviewed.items():
            documents[name]["claims"] = entries
    return documents


def planned_documents(args):
    if getattr(args, "draft", None) is not None:
        return read_draft(args.draft)
    return json.loads(args.plan.read_text(encoding="utf-8-sig"))["documents"] if args.plan else {}


GAP_REASONS = "gaps.json"
REFRESH_LIST = "refresh.json"
SHORTEST_REASON = 10


def gap_reasons(folder):
    """Why rows of `gaps` stay out of the notes, as the author wrote it down."""
    path = folder / GAP_REASONS
    if not path.is_file():
        return {}
    reasons = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(reasons, dict):
        raise ValueError(f"{GAP_REASONS} maps a source path, a folder ending in / or * to a reason")
    short = sorted(key for key, reason in reasons.items()
                   if not isinstance(reason, str) or len(reason.strip()) < SHORTEST_REASON)
    if short:
        raise ValueError(f"{GAP_REASONS}: say in a sentence why these are left out: {', '.join(short)}")
    return reasons


def settle_gaps(output, source, folder):
    """Refuse a complete delivery while rows of `gaps` are neither cited nor explained. Returns the explained count."""
    reasons = gap_reasons(folder)
    try:
        gaps = find_gaps(source, argparse.Namespace(action="save", draft=folder, plan=None, output=output), RULE_FILES)
    except ValueError:
        return 0  # notes without citations have nothing to compare
    left, count = open_rows(gaps, reasons)
    broken = gaps.get("broken_citations", [])
    if left:
        raise SaveError(written=[], open_gaps=left, **({"broken_citations": broken} if broken else {}), error=(
            f"{len(left)} rows are not settled. For settings, unread and rules, read the place: write what it decides and "
            "cite it. For unbacked, read the code the sentence is about, correct it and cite that code, link the note "
            "that does, or delete it. Give the reason a place does not matter in "
            f"{GAP_REASONS} in the draft folder, as "
            '{"src/Price.java": "why the reader does not need it"}. An unbacked row is keyed by its path as listed, '
            "the note's title. A folder ending in / covers what is below it, and "
            "* covers everything when the user asked for part of the project."))
    return count


def save_draft(output, source, folder, replace, reviewed=()):
    draft = folder.resolve()
    if draft.is_relative_to(output):
        raise ValueError("Keep the draft folder outside the output folder")
    documents = read_draft(draft)
    unknown = set(reviewed) - documents.keys()
    # A first delivery has to be read through. Refreshing a saved one only reports the list, as `save` always does.
    covered = 0 if (output / "index.md").is_file() else settle_gaps(output, source, draft)
    if unknown:
        raise ValueError(f"--reviewed must name a note in the draft: {', '.join(sorted(unknown))}")
    for name, doc in documents.items():
        # An untouched generated note may be refreshed; a hand-edited one still needs --replace.
        doc["previous"] = snapshot(note_path(output, name))[0]["revision"]
        doc["track_citations"] = True
        doc["reviewed"] = name in reviewed
    result = save(output, source, {"documents": documents}, replace)
    if reviewed:
        result["reviewed"] = sorted(set(reviewed))
    return {**result, "explained_gaps": covered} if covered else result


def publish_new(staged, target):
    if os.name == "nt":
        os.rename(staged, target)  # Windows rename fails if the destination exists.
    else:
        os.link(staged, target)


def expected_template(name):
    kind_path = name.removeprefix("details/")
    if name == "index.md":
        return "index"
    if kind_path == "architecture.md":
        return "architecture"
    return "flow" if kind_path.startswith("flows/") else "component"


class NotePlan(NamedTuple):
    """What saving one planned note means. ``conflict`` blocks the whole save; ``payload`` is (bytes or None, records)."""

    path: Path
    state: dict
    old_body: str
    body: Optional[str]
    conflict: Optional[dict]
    payload: Optional[tuple]
    problems: tuple = ()
    tracked: int = 0
    cleared: tuple = ()


def earlier_evidence(path, state, prior, source):
    """The record a refreshed note inherits fingerprints from. A hand-edited note has one under its old checksum."""
    if prior is None and state["state"] == "edited":
        kept = [item for item in recovery_records(path).values() if item]
        prior = kept[0] if len(kept) == 1 else None
    return prior if valid_record(prior) and record_root(prior, path) == source else None


def plan_note(output, source, name, doc, replace, sources, citations):
    path = note_path(output, name)
    state, old_body, prior = snapshot(path)
    if "template" in doc:
        expected = expected_template(name)
        if doc["template"] != expected:
            raise ValueError(f"Use the {expected} template for {name}")
    body = render_document(doc, old_body if state["state"] == "generated" else None).replace("\r\n", "\n")
    language = doc.get("language", "ko") if "template" in doc else None
    problems = []
    if body != old_body:
        # The draft may itself be a published note, whose file list says what its short names mean.
        body, problems = citations.readable(body, f"{doc.get('draft', '')}\n\n{old_body}", language)
    if "template" in doc and name != "index.md":
        index = output / "index.md"
        if index not in file_links(body, path, output, source, portable=True):
            back = os.path.relpath(index, path.parent).replace(os.sep, "/")
            body = body.rstrip() + f"\n\n[{BACK_LABEL[language]}]({back})\n"
    if MARKER.match(body) or body.startswith(PREFIX):
        raise ValueError(f"Pass only the Markdown body for {name}")
    if state["state"] == "generated" and prior is not None:
        if record_root(prior, path) != source and name not in replace:
            return NotePlan(path, state, old_body, None, dict(state, reason="different_source_root"), None)
    if "claims" in doc:
        evidence = capture_claims(doc["claims"], sources, path)
    elif prior is not None and state["state"] == "generated":
        if body != old_body or record_root(prior, path) != source:
            if not doc.get("track_citations") or reviewed_claims(prior):
                raise ValueError(f"Supply reviewed claims when updating tracked note: {name}")
            evidence = None
        else:
            evidence = prior
    else:
        evidence = None
    cleared = ()
    if doc.get("track_citations"):
        before = None if doc.get("reviewed") else earlier_evidence(path, state, prior, source)
        kept = {**evidence, "claims": reviewed_claims(evidence)} if evidence else None
        known = [span["path"] for spans in before["claims"].values() for span in spans] if before else []
        evidence = add_cited(kept, citations.statements(body, known), sources, path, before)
        cleared = tuple(cleared_warnings(before, evidence, sources)) if before else ()
    if evidence is not None and evidence is not prior:
        evidence = folder_prints(evidence, sources, before if doc.get("track_citations") else None)
    same_document = state["state"] == "generated" and not state.get("legacy") and body == old_body
    if same_document and evidence == prior:
        return NotePlan(path, state, old_body, body, None, None, tracked=len(evidence["claims"]) if evidence else 0)
    if state["revision"] != doc.get("previous") or (
            state["state"] in {"manual", "edited"} and name not in replace):
        return NotePlan(path, state, old_body, body, state, None)
    data = body.encode()
    records = {}
    if state["state"] == "generated" and not state.get("legacy"):
        records[digest(old_body.encode())] = prior
    records[digest(data)] = evidence
    return NotePlan(path, state, old_body, body, None, (None if same_document else data, records), problems,
                    len(evidence["claims"]) if evidence else 0, cleared)


def require_index_links(output, source, bodies, old_index):
    index = output / "index.md"
    headings = {}
    links = {path: verified_links(body, path, output, bodies, headings) for path, body in bodies.items()}
    lost = {path for path in file_links(old_index, index, output, source)
            if path != index and path.is_relative_to(output) and path.suffix.lower() == ".md" and path.is_file()}
    missing = (lost | (bodies.keys() - {index})) - links[index]
    if missing:
        raise ValueError("Merged index must retain note links: " + ", ".join(map(str, sorted(missing))))


def publish_notes(output, originals, payloads, ordered, written):
    with ExitStack() as cleanup:
        staged = {}
        for target in ordered:
            data, _ = payloads[target]
            if data is None:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".handover-", delete=False) as temp:
                staged[target] = Path(temp.name)
                cleanup.callback(staged[target].unlink, missing_ok=True)
                temp.write(data)
        for target in originals:
            note_path(output, target.relative_to(output).as_posix())
            if snapshot(target)[0] != originals[target]:
                raise ValueError(f"Changed during preparation: {target}")
        for target in ordered:
            name = target.relative_to(output).as_posix()
            note_path(output, name)
            if snapshot(target)[0] != originals[target]:
                raise ValueError(f"Changed before publication: {name}")
            data, records = payloads[target]
            # Keep the previous revision recognizable if Markdown publishing is interrupted.
            previous = recovery_records(target)
            save_record(target, records)
            try:
                if target not in staged:
                    continue
                if originals[target]["state"] == "missing":
                    # Publish exclusively so a newly created manual file wins the race.
                    publish_new(staged[target], target)
                else:
                    if digest(target.read_bytes()) != originals[target]["revision"]:
                        raise OSError(f"Changed before publication: {name}")
                    os.replace(staged[target], target)
            except OSError:
                save_record(target, previous)
                raise
            written.append(name)
            if len(records) > 1:
                checksum = digest(data)
                save_record(target, {checksum: records[checksum]})


def save_locked(output, source, docs, replace):
    originals, bodies, payloads, conflicts = {}, {}, {}, {}
    sources = SourceBlocks(source)
    citations = Citations(source, output, sources)
    problems, tracked, cleared = {}, {}, {}
    old_index = ""
    for name, doc in docs.items():
        plan = plan_note(output, source, name, doc, replace, sources, citations)
        originals[plan.path] = plan.state
        tracked[name] = plan.tracked
        if plan.cleared:
            cleared[name] = list(plan.cleared)
        if name == "index.md":
            old_index = plan.old_body
        if plan.body is not None:
            bodies[plan.path] = plan.body
        if plan.conflict is not None:
            conflicts[name] = plan.conflict
        elif plan.payload is not None:
            payloads[plan.path] = plan.payload
            if plan.payload[0] is not None:
                problems[name] = plan.problems
    if conflicts:
        raise SaveError(conflicts=conflicts, written=[])
    require_index_links(output, source, bodies, old_index)
    require_citations(problems)

    index = output / "index.md"
    ordered = sorted(payloads, key=lambda path: (path == index, path))
    written = []
    try:
        publish_notes(output, originals, payloads, ordered, written)
    except (ValueError, OSError) as error:
        raise SaveError(error=str(error), written=written, pending=[
            path.relative_to(output).as_posix() for path in ordered if path.relative_to(output).as_posix() not in written
        ]) from error
    return {"written": written, "unchanged": [name for name in docs if name not in written],
            "tracked": tracked, **({"cleared_warnings": cleared} if cleared else {}), "coverage": sources.coverage}


def check(output, source, notes, discover=None):
    sources = SourceBlocks(source)
    result = {"review": [], "moved": [], "changed_elsewhere": [], "uncited_changes": {}, "note_issues": {}, "unchanged_claims": 0, "coverage": sources.coverage}
    selected = list(dict.fromkeys(notes or ["index.md"]))
    named = set()
    for name in selected:
        path = note_path(output, name)
        try:
            state, body, record = snapshot(path)
            named.update(CODE_SPAN.findall(body))
            if state["state"] == "edited":
                # Fingerprints describe the source, not the note's wording, so a hand-edited note keeps its checks.
                kept = [item for item in recovery_records(path).values() if item]
                record = kept[0] if len(kept) == 1 else None
            if state["state"] in {"generated", "edited"}:
                check_note(name, record, sources, result, path)
        except ValueError as error:
            result["note_issues"][name] = "invalid_record"
            result.setdefault("record_errors", {})[name] = str(error)
            continue
        if state["state"] != "generated" and result["note_issues"].get(name) != "different_source_root":
            result["note_issues"][name] = state["state"]
        if state["state"] == "missing":
            continue
        if name == "index.md" and not notes and result["note_issues"].get(name) != "different_source_root":
            for link in sorted(file_links(body, path, output, source)):
                if link.is_relative_to(output):
                    child = link.relative_to(output).as_posix()
                    if NOTE.fullmatch(child) and child not in selected:
                        selected.append(child)
    cited = result.pop("cited_paths", set())
    result["uncited_changes"] = [{"path": path, **item} for path, item in sorted(result["uncited_changes"].items())
                                 if path not in cited and not any(cites(CITED_AT.sub(r"\1", text), path) for text in named)]
    result["notes_checked"] = selected
    if discover:
        texts = []
        for name in selected:
            try:
                texts.append(note_path(output, name).read_text(encoding="utf-8-sig"))
            except OSError:
                pass
        result["undocumented_routes"] = undocumented_routes(source, discover, chr(10).join(texts))
    return result


def has_diagram(path):
    """A flow note opens with its steps drawn, so the reader sees the branches before the detail."""
    try:
        return re.search(r"^ {0,3}(?:`{3,}|~{3,})[ \t]*mermaid\b", path.read_text(encoding="utf-8-sig"), re.M) is not None
    except OSError:
        return True


def hard_to_read(path):
    try:
        return dense_lines(path.read_text(encoding="utf-8-sig"))
    except OSError:
        return []


SAVED_GAPS = 5
BLOCKING_ISSUES = {"missing", "different_source_root", "invalid_record"}


CODE_SPAN = re.compile(r"`([^`\n]+)`")
CITED_AT = re.compile(r"^(.+?):(\d+)(?:-(\d+))?$")
EXCERPT = 8


def cites(name, path):
    """Whether a citation's file part, such as `Foo.java` or `api/…/application.yml`, names this source path."""
    head, ellipsis, tail = name.partition("…/")
    if ellipsis:
        return path.startswith(head) and path.endswith("/" + tail)
    return path == name or path.endswith("/" + name)


def renumber(body, moves, cited=()):
    """Point citations of lines that only moved at their new numbers. ``moves`` holds (path, old line, new line).

    A file name that matches more than one of the note's ``cited`` paths is left alone: which file it means is unknown.
    """
    count = 0

    def fix(match):
        nonlocal count
        found = CITED_AT.match(match[1])
        if not found:
            return match[0]
        name, first, last = found[1], int(found[2]), found[3]
        if sum(cites(name, path) for path in cited) > 1:
            return match[0]
        for path, old, new in moves:
            if old == first and cites(name, path):
                count += 1
                end = f"-{int(last) + new - old}" if last else ""
                return f"`{name}:{new}{end}`"
        return match[0]

    return CODE_SPAN.sub(fix, body), count


def excerpt(sources, path, line, length):
    lines = sources.read(path) or []
    return [f"{n}: {lines[n - 1]}" for n in range(line, min(len(lines), line + min(length, EXCERPT) - 1) + 1)]


def refresh(output, source, draft):
    """Copy the saved notes into a draft to edit, with moved citations renumbered and what to reread listed."""
    draft = draft.resolve()
    if draft.is_relative_to(output):
        raise ValueError("Keep the draft folder outside the output folder")
    if draft.exists() and any(draft.iterdir()):
        raise ValueError(f"Use a new or empty draft folder: {draft}")
    result = check(output, source, [])
    sources = SourceBlocks(source)
    copied, renumbered = [], {}
    for name in result["notes_checked"]:
        state, body, record = snapshot(note_path(output, name))
        if state["state"] == "missing":
            continue
        moves = [(e["path"], e["line"], e["current_line"]) for item in result["moved"] if item["note"] == name
                 for e in item["evidence"]]
        cited = {span["path"] for spans in (record or {}).get("claims", {}).values() for span in spans}
        body, count = renumber(body, moves, cited)
        if count:
            renumbered[name] = count
        target = draft / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
        copied.append(name)
    reread = [{"note": item["note"], "statement": item["claim"],
               "evidence": [{**e, "now": excerpt(sources, e["path"], e["line"], e["length"])} for e in item["evidence"]]}
              for item in result["review"]]
    report = {"reread": reread, "nearby": result["changed_elsewhere"], "uncited": result["uncited_changes"],
              "note_issues": result["note_issues"]}
    (draft / REFRESH_LIST).write_text(dump_json(report), encoding="utf-8")
    return {"draft": str(draft), "notes": copied, "renumbered": renumbered, "reread": len(reread),
            "nearby": len(result["changed_elsewhere"]), "uncited": len(result["uncited_changes"]),
            "next": (f"Open {REFRESH_LIST} in the draft. For each `reread` statement, read the code again and correct "
                     "the sentence in its note; skim `nearby`; decide whether a note should cover each `uncited` file. "
                     "Then run save --draft with this folder. Add --reviewed <note> for a note whose flagged lines you "
                     "reread and whose wording stays.")}


def checked_any(result):
    return bool(result["review"] or result["moved"] or result["unchanged_claims"])


def strict_failures(result):
    """Why `check --strict` fails: stale claims, or a check that could not look at what it was pointed at."""
    reasons = [f"{name}: {issue}" for name, issue in result["note_issues"].items() if issue in BLOCKING_ISSUES]
    if result["review"]:
        reasons.append(f"{len(result['review'])} claim(s) need another read")
    elif not checked_any(result):
        reasons.append("no tracked claims were checked; check --output and --root")
    return reasons


def workflow_data(text):
    """Escape text for a GitHub workflow command message."""
    return text.replace("%", "%25").replace(chr(13), "%0D").replace(chr(10), "%0A")


def workflow_property(text):
    """Escape text for a workflow command property such as file=. Claim names and paths can come from a PR."""
    return workflow_data(text).replace(":", "%3A").replace(",", "%2C")


def repository_path(path):
    """Annotations attach to a file only when the path is relative to the repository (the working directory)."""
    try:
        return path.resolve().relative_to(Path.cwd().resolve())
    except (OSError, ValueError):  # Python 3.9 on Windows cannot resolve a name such as `a::b.md`
        return path


def annotations(result, output, root, strict=False):
    """GitHub workflow commands: one warning per stale claim, on the note that makes it."""
    for name, issue in result["note_issues"].items():
        if issue in BLOCKING_ISSUES:
            detail = result.get("record_errors", {}).get(name, "")
            message = workflow_data(f"Handover note {name} was not checked: {issue}" + (f" ({detail})" if detail else ""))
            print(f"::warning file={workflow_property(repository_path(output / name).as_posix())}::{message}")
    if strict and not checked_any(result):
        print("::error::" + workflow_data("No tracked handover claims were checked; check the docs and root inputs."))
    for item in result["review"]:
        evidence = "; ".join(f"{e['path']}:{e['line']} {e['status']}" for e in item["evidence"])
        path = repository_path(output / item["note"])
        message = workflow_data(f"Stale handover claim '{item['claim']}': {evidence}")
        print(f"::warning file={workflow_property(path.as_posix())}::{message}")
    moved = {}
    for item in result["moved"]:
        moved.setdefault(item["note"], []).extend(item["evidence"])
    for note, evidence in moved.items():
        lines = sorted({(e["path"], e["line"], e["current_line"]) for e in evidence})
        shown = "; ".join(f"{path}:{old} is now line {new}" for path, old, new in lines[:5])
        more = f"; and {len(lines) - 5} more" if len(lines) > 5 else ""
        message = workflow_data(f"Cited lines moved but did not change: {shown}{more}")
        print(f"::notice file={workflow_property(repository_path(output / note).as_posix())}::{message}")
    elsewhere = {}
    for item in result.get("changed_elsewhere", []):
        elsewhere.setdefault(item["note"], []).append(f"{item['path']} ({len(item['claims'])} statement(s))")
    for note, files in elsewhere.items():
        shown = "; ".join(files[:5]) + (f"; and {len(files) - 5} more" if len(files) > 5 else "")
        message = workflow_data(f"Lines next to cited ones changed, skim them: {shown}")
        print(f"::notice file={workflow_property(repository_path(output / note).as_posix())}::{message}")
    beside = [f"{item['path']} ({item['status']})" for item in result.get("uncited_changes", [])]
    if beside:
        shown = "; ".join(beside[:10]) + (f"; and {len(beside) - 10} more" if len(beside) > 10 else "")
        message = workflow_data(f"Files beside cited ones changed and no note cites them: {shown}")
        print(f"::notice file={workflow_property(repository_path(output / 'index.md').as_posix())}::{message}")
    for item in result.get("undocumented_routes", {}).get("listed", []):
        message = workflow_data(f"Registered {item['entry']} is not mentioned in the checked handover notes")
        path = repository_path(root / item["path"]).as_posix()
        print(f"::notice file={workflow_property(path)},line={int(item['line'])}::{message}")


SUMMARY_ROWS = 20


def cell(text, limit=120):
    """One table cell: names and statements can come from a pull request, so they cannot break the table."""
    text = " ".join(str(text).split()).replace("&", "&amp;").replace("<", "&lt;")
    text = re.sub(r"([\\|`*_\[\]!])", r"\\\1", text)
    return text if len(text) <= limit else text[:limit - 1] + "…"


def summary_markdown(result):
    """A short report for the pull request's checks page: counts first, then what to reread."""
    issues = {name: issue for name, issue in result["note_issues"].items() if issue in BLOCKING_ISSUES}
    lines = ["## Handover drift", "", "| | Count |", "|---|---:|",
             f"| Statements to reread | {len(result['review'])} |",
             f"| Cited lines that only moved | {len(result['moved'])} |",
             f"| Statements next to changed lines | {len(result.get('changed_elsewhere', []))} |",
             f"| Changed files beside cited ones that no note cites | {len(result.get('uncited_changes', []))} |",
             f"| Notes that could not be checked | {len(issues)} |", ""]
    if result["review"]:
        lines += ["### Statements to reread", "", "| Note | Statement | Cited lines |", "|---|---|---|"]
        for item in result["review"][:SUMMARY_ROWS]:
            where = ", ".join(f"{e['path']}:{e['line']} ({e['status']})" for e in item["evidence"])
            lines.append(f"| {cell(item['note'])} | {cell(item['claim'])} | {cell(where, 200)} |")
        lines.append("")
    if result.get("changed_elsewhere"):
        lines += ["### Statements next to changed lines", "", "| Note | File | Statements |", "|---|---|---:|"]
        lines += [f"| {cell(item['note'])} | {cell(item['path'])} | {len(item['claims'])} |"
                  for item in result["changed_elsewhere"][:SUMMARY_ROWS]]
        lines.append("")
    if result.get("uncited_changes"):
        lines += ["### Files no note cites", "", "| File | Change |", "|---|---|"]
        lines += [f"| {cell(item['path'])} | {item['status']} |" for item in result["uncited_changes"][:SUMMARY_ROWS]]
        lines.append("")
    if issues:
        lines += ["### Not checked", ""] + [f"- {cell(name)}: {issue}" for name, issue in issues.items()] + [""]
    if result["review"] or result.get("changed_elsewhere") or result["moved"]:
        lines += ["To fix them, run `handover.py --output <docs> refresh --root <source> --draft <new folder>`, "
                  "or ask the code-handover skill to update the handover.", ""]
    return "\n".join(lines)


def destination_paths(source, parent=None, *, now=None):
    """Resolve a dated handover directory without writing it."""
    if not source.name:
        raise ValueError("Use an explicit --output when the source root has no directory name")
    project = source.name
    group_name = f"{project}_code-handover"
    container = (source / parent).resolve() if parent is not None else source / "docs"
    group = container if os.path.normcase(container.name) == os.path.normcase(group_name) else container / group_name

    started = (now or datetime.now()).astimezone()
    timestamp = started.strftime("%Y%m%d%H%M%S")
    run = group / f"{project}_{timestamp}"
    if os.path.lexists(run):
        raise ValueError(f"Handover directory already exists. Reuse it for the same run or resolve a new timestamp: {run}")
    return {"output": str(run), "run_dir": str(run), "started_at": started.isoformat(timespec="seconds")}


def note_texts(args):
    """Everything the reader would see: the plan's notes over the notes already in the output folder."""
    if args.action == "gaps" and args.draft is not None:
        # An unfinished draft is worth checking too, so its headings do not matter yet.
        folder = args.draft.resolve()
        plan = {path.relative_to(folder).as_posix(): path.read_text(encoding="utf-8-sig")
                for path in sorted(folder.rglob("*.md"))}
        texts = list(plan.values())
    else:
        plan = planned_documents(args)
        texts = [render_document(doc) for doc in plan.values()]
    if args.output is not None:
        output = args.output.absolute()
        note_path(output, "index.md")
        output = output.resolve()
        names = [path.relative_to(output).as_posix() for path in sorted(output.rglob("*.md"))]
        texts += [note_path(output, name).read_text(encoding="utf-8-sig")
                  for name in names if NOTE.fullmatch(name) and name not in plan]
    if not texts:
        raise ValueError("No notes to compare. Pass --draft <folder>, --plan <draft.json> or an --output folder that holds notes")
    return texts


def find_gaps(source, args, limit):
    """What the notes leave unread, so it can be read before they are delivered."""
    sources = SourceBlocks(source)
    output = args.output.resolve() if args.output is not None else source / ".code-handover"
    citations = Citations(source, output, sources)
    if args.action == "gaps" and args.draft is None and args.plan is None and args.output is None:
        return {**reading_list(citations, sources, limit),
                "next": "Read these while collecting evidence. Run `gaps` again with --draft once there are notes."}
    result = reading_gaps(note_texts(args), citations, sources, limit)
    if getattr(args, "draft", None) is not None and args.action == "gaps":
        reasons = gap_reasons(args.draft)
        for kind in BLOCKING:
            kept = [row for row in result[kind] if not explained(row["path"], reasons)]
            if f"{kind}_total" in result:
                result[f"{kind}_total"] -= len(result[kind]) - len(kept)
            result[kind] = kept
    result["next"] = ("Open each row that sits on a flow in the notes, then add what it decides or name it under coverage. "
                      "These are candidates: a row can be irrelevant. The first `save --draft` waits until each row of unread, "
                      "rules, settings and unbacked is cited or has a reason in gaps.json in the draft folder.")
    return result


def gap_counts(gaps):
    """The rows were worked through before saving, so a save repeats only how many are left."""
    kinds = ("unread", "rules", "settings", "unbacked", "numbers", "broken_citations", "unmatched_citations")
    counts = {kind: gaps.get(f"{kind}_total", len(gaps[kind])) for kind in kinds if gaps.get(kind)}
    return {**counts, "next": "Run `gaps` to list them."} if counts else {}


def saved_gaps(source, args):
    """The same list after a save, so it is seen even by an author who skipped the command."""
    try:
        reasons = gap_reasons(args.draft) if getattr(args, "draft", None) is not None else {}
        args.draft = args.plan = None
        gaps = find_gaps(source, args, SAVED_GAPS)
        # Rows the draft's gaps.json explains were settled before the save, so they are not left over.
        for kind in BLOCKING:
            kept = [row for row in gaps[kind] if not explained(row["path"], reasons)]
            if f"{kind}_total" in gaps:
                gaps[f"{kind}_total"] -= len(gaps[kind]) - len(kept)
            gaps[kind] = kept
        return gaps
    except (OSError, ValueError):
        return None  # notes without citations, or an unreadable file; the save itself succeeded


def feature_coverage(source, args):
    result = review_features(source, args)
    if args.kind and "features" in result:
        kept = [feature for feature in result["features"] if feature["kind"] in args.kind]
        result["summary"]["omitted_by_kind_filter"] = len(result["features"]) - len(kept)
        result["features"] = kept
    return result


def review_features(source, args):
    result, sources = collect_features(source, args)
    if args.review is None:
        if args.output is None and args.plan is None and args.draft is None:
            return result
        features = [item for item in result.pop("features") if not args.kind or item["kind"] in args.kind]
        result["draft_gaps"] = draft_gaps(features, "\n".join(note_texts(args)))
        return result
    output = args.output.absolute()
    note_path(output, "index.md")
    output = output.resolve()
    plan = planned_documents(args)
    bodies = {}

    def read_note(name):
        path = note_path(output, name)
        if name not in bodies:
            doc = plan.get(name)
            if doc is None:
                bodies[name] = path.read_text(encoding="utf-8-sig")
            else:
                previous_body = path.read_text(encoding="utf-8-sig") if path.is_file() else None
                bodies[name] = render_document(doc, previous_body)
        return bodies[name]

    index = output / "index.md"
    linked = file_links(read_note("index.md"), index, output, source, portable=True) | {index}

    def get_note(name):
        path = note_path(output, name)
        if path not in linked:
            raise ValueError(f"Note is not linked from index.md: {name}")
        return read_note(name)

    records = json.loads(args.review.read_text(encoding="utf-8-sig"))
    result["feature_review"] = verify_features(result["features"], records, sources, get_note)
    return result


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    actions = parser.add_subparsers(dest="action", required=True)
    locate = actions.add_parser("destination", help="Suggest a dated handover directory")
    locate.add_argument("--root", required=True, type=Path)
    locate.add_argument("--parent", type=Path, help="Parent directory or existing project handover folder; "
                                                          "a relative one is below --root")
    # Older callers used --snapshot to request what is now the default.
    locate.add_argument("--snapshot", action="store_true", help=argparse.SUPPRESS)
    actions.add_parser("example", help="Print the save plan format: every template, its sections and the evidence fields")
    inspect = actions.add_parser("inspect")
    actions.add_parser("validate", help="Check links, headings, return navigation and images in a delivery")
    inspect.add_argument("notes", nargs="+")
    write = actions.add_parser("save")
    write.add_argument("--root", required=True, type=Path)
    drafted = write.add_mutually_exclusive_group()
    drafted.add_argument("--draft", type=Path, help="Folder of Markdown notes, with optional claims.json")
    drafted.add_argument("--plan", type=Path, help="UTF-8 JSON file (default: stdin)")
    write.add_argument("--replace", action="append", default=[])
    write.add_argument("--reviewed", action="append", default=[], metavar="NOTE",
                       help="With --draft: every cited line of this note was read again, so track them as they are now")
    refresh_cmd = actions.add_parser("refresh", help="Copy the notes into a draft to fix what `check` flags")
    refresh_cmd.add_argument("--root", required=True, type=Path)
    refresh_cmd.add_argument("--draft", required=True, type=Path, help="New or empty folder outside --output")
    check_cmd = actions.add_parser("check", help="Find tracked claims requiring review")
    check_cmd.add_argument("--root", required=True, type=Path)
    check_cmd.add_argument("--discover", nargs="+", metavar="PATH",
                           help="Also list registered routes and forms under these source paths that no checked "
                                "note mentions (candidates, never a failure)")
    check_cmd.add_argument("--strict", action="store_true",
                           help="Exit 1 when a tracked claim needs another read (for CI). "
                                "Lines that only moved do not fail")
    check_cmd.add_argument("--format", choices=["json", "github"], default="json",
                           help="github also prints workflow annotations before the JSON")
    check_cmd.add_argument("--summary", type=Path, metavar="FILE",
                           help="Append a Markdown report to this file, such as $GITHUB_STEP_SUMMARY")
    check_cmd.add_argument("notes", nargs="*", help="Defaults to the index and its linked notes")
    gaps_cmd = actions.add_parser("gaps", help="Find deciding code and operations that the notes leave unread")
    gaps_cmd.add_argument("--root", required=True, type=Path)
    gap_notes = gaps_cmd.add_mutually_exclusive_group()
    gap_notes.add_argument("--draft", type=Path, help="Draft folder to check before saving")
    gap_notes.add_argument("--plan", type=Path, help="The same for a JSON draft")
    gaps_cmd.add_argument("--limit", type=int, default=RULE_FILES, help="Rows per list")
    features_cmd = actions.add_parser("features", help="Find registrations and check them against handover text")
    features_cmd.add_argument("--root", required=True, type=Path)
    features_cmd.add_argument("paths", nargs="+")
    features_cmd.add_argument("--review", type=Path, help="Source-reviewed JSON keyed by feature id")
    compared = features_cmd.add_mutually_exclusive_group()
    compared.add_argument("--draft", type=Path, help="Draft folder to check before saving. "
                                                     "Without --review, lists what the draft leaves out")
    compared.add_argument("--plan", type=Path, help="The same for a JSON draft")
    features_cmd.add_argument("--kind", action="append", choices=["route", "form", "navigation", "action", "redirect"],
                              help="List only these kinds (repeatable). The review still covers every feature; "
                                   "summary.omitted_by_kind_filter counts the rest")
    add_source_scope_flags(features_cmd)
    args = parser.parse_args()
    if args.action == "destination":
        if args.output is not None:
            parser.error("destination uses --parent. Use --output for an exact document path.")
    elif args.action == "features":
        if args.review is not None and args.output is None:
            parser.error("features --review requires --output")
    elif args.action in {"example", "gaps"}:
        pass
    elif args.output is None:
        parser.error("--output is required for inspect, save, validate, check and refresh")
    if args.action == "save" and args.reviewed and args.draft is None:
        parser.error("--reviewed requires --draft")
    try:
        if hasattr(args, "root") and not args.root.is_dir():
            raise ValueError("Expected an existing source root")
        if args.action == "destination":
            result = destination_paths(args.root.resolve(), args.parent)
        elif args.action == "features":
            result = feature_coverage(args.root.resolve(), args)
        elif args.action == "gaps":
            result = find_gaps(args.root.resolve(), args, args.limit)
        elif args.action == "example":
            result = plan_example()
        else:
            output = args.output.absolute()
            note_path(output, "index.md")
            output = output.resolve()
            if args.action == "inspect":
                result = {name: snapshot(note_path(output, name))[0] for name in args.notes}
            elif args.action == "validate":
                result = validate_delivery(output)
                result["hard_to_read"] = {name: found for name in result["notes_checked"]
                                          if (found := hard_to_read(note_path(output, name)))}
                result["missing_diagrams"] = [name for name in result["notes_checked"]
                                              if name.startswith("details/flows/") and not has_diagram(note_path(output, name))]
            elif args.action == "refresh":
                result = refresh(output, args.root.resolve(), args.draft)
            elif args.action == "check":
                result = check(output, args.root.resolve(), args.notes, args.discover)
                if args.format == "github":
                    annotations(result, args.output, args.root, args.strict)
                if args.strict:
                    result["strict_failures"] = strict_failures(result)
                if args.summary is not None:
                    with args.summary.open("a", encoding="utf-8") as summary:
                        summary.write(summary_markdown(result) + "\n")
            elif args.draft is not None:
                result = save_draft(output, args.root.resolve(), args.draft, args.replace, args.reviewed)
            else:
                data = args.plan.read_bytes() if args.plan else sys.stdin.buffer.read()
                result = save(output, args.root.resolve(), json.loads(data.decode("utf-8-sig")), args.replace)
            if args.action == "save" and any(name != "index.md" for name in result["written"]):
                gaps = saved_gaps(args.root.resolve(), args)
                if gaps is not None:
                    result["gaps"] = gap_counts(gaps)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        result = error.report if isinstance(error, SaveError) else {"error": str(error)}
        status = 1
    else:
        status = int(bool(result.get("delivery_issues")) or not result.get("feature_review", {}).get("complete", True)
                     or bool(result.get("strict_failures")))
    print(dump_json(result))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
