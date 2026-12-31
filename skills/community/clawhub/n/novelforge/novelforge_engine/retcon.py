"""Historical retcon: preview, snapshot, isolated rebuild, verify, commit, rollback.

All mutations happen in an isolated work copy under
``.novelforge/retcons/<id>/work``. The real project is only touched by
``commit_retcon`` (after verification) and restored in full by
``rollback_retcon`` (only paths changed by that retcon).
"""

import hashlib
import importlib.util
import json
import os
import re
import shutil
import uuid
from pathlib import Path

from .io import (
    append_jsonl,
    file_lock,
    parse_frontmatter,
    read_json,
    safe_id,
    sha256_file,
    write_bytes_atomic,
    write_json_atomic,
)
from .settlement import SettlementError, apply_settlement
from .state import (
    _find_chapter_body_path as _body_path,
    _settlement_matches_current_inputs,
    invalidate_chapter,
    read_chapter_state,
)

_SCHEMA = 1
_FOLDER_BY_TYPE = {
    "entity": "entities",
    "character": "characters",
    "location": "locations",
    "item": "items",
    "faction": "factions",
    "hook": "hooks",
    "relation": "relations",
    "event": "timeline",
}
_SKIP_PREFIXES = (".novelforge/retcons", ".novelforge/locks")
_SKIP_EXACT = (".novelforge/audit.jsonl",)
_APPLY_PATCH_MODULE = None


class RetconError(ValueError):
    pass


def _apply_patch_module():
    global _APPLY_PATCH_MODULE
    if _APPLY_PATCH_MODULE is None:
        path = Path(__file__).resolve().parents[1] / "scripts" / "apply_patch.py"
        spec = importlib.util.spec_from_file_location("novelforge_apply_patch", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _APPLY_PATCH_MODULE = module
    return _APPLY_PATCH_MODULE


def _novel_dir(root):
    return Path(root).resolve() / ".novelforge"


def _retcon_root(root, retcon_id):
    if not safe_id(retcon_id) or not retcon_id.startswith("retcon-"):
        raise RetconError("invalid retcon id")
    return _novel_dir(root) / "retcons" / retcon_id


def _load_manifest(root, retcon_id):
    path = _retcon_root(root, retcon_id) / "manifest.json"
    if not path.is_file():
        raise RetconError("unknown retcon: {}".format(retcon_id))
    return read_json(path)


def _save_manifest(root, retcon_id, manifest):
    write_json_atomic(_retcon_root(root, retcon_id) / "manifest.json", manifest)


def _skipped(relative):
    return relative in _SKIP_EXACT or any(
        relative == p or relative.startswith(p + "/") for p in _SKIP_PREFIXES
    )


def _iter_files(root):
    root = Path(root).resolve()
    for directory, dirnames, filenames in os.walk(str(root), followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if not _skipped(Path(directory, d).relative_to(root).as_posix()))
        for name in sorted(filenames):
            path = Path(directory) / name
            if path.is_symlink():
                continue
            relative = path.relative_to(root).as_posix()
            if _skipped(relative):
                continue
            yield relative, path


def _file_hashes(root):
    return {relative: sha256_file(path) for relative, path in _iter_files(root)}


def _copy_project(source, target):
    source = Path(source).resolve()
    target = Path(target)
    if target.exists():
        shutil.rmtree(str(target))
    target.mkdir(parents=True)
    for relative, path in _iter_files(source):
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(path), str(destination))


def _project_root(root):
    root = Path(root).resolve()
    if not (root / ".novelforge" / "state" / "project.json").is_file():
        raise RetconError("not a NovelForge project: {}".format(root))
    return root


def _natural_key(value):
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", value)]


def _ordered_chapters(root):
    root = Path(root)
    state_dir = root / ".novelforge" / "state" / "chapters"
    if not state_dir.is_dir():
        return []
    present = {path.stem for path in state_dir.glob("*.json")}
    ordered = []
    book_path = root / ".novelforge" / "state" / "book.json"
    if book_path.is_file():
        try:
            book = read_json(book_path)
            if isinstance(book, dict) and isinstance(book.get("chapters"), list):
                for chapter in book["chapters"]:
                    if chapter in present and chapter not in ordered:
                        ordered.append(chapter)
        except (OSError, ValueError):
            pass
    remaining = sorted((ch for ch in present if ch not in ordered), key=_natural_key)
    return ordered + remaining


def _affected_chapters(root, chapter):
    chapters = _ordered_chapters(root)
    if chapter not in chapters:
        raise RetconError("unknown chapter: {}".format(chapter))
    return chapters[chapters.index(chapter):]


def _retcon_lock(root):
    return _novel_dir(root) / "locks" / "retcon.lock"


def _chapter_baseline(root, chapter):
    root = Path(root).resolve()
    body = _body_path(root, chapter)
    state = root / ".novelforge" / "state" / "chapters" / (chapter + ".json")
    settlement = root / ".novelforge" / "settlements" / (chapter + ".json")
    return {
        "body": sha256_file(body) if body is not None else None,
        "state": sha256_file(state) if state.is_file() else None,
        "settlement": sha256_file(settlement) if settlement.is_file() else None,
    }


def _token(root, chapter, patch_text, new_text):
    payload = {
        "chapter": chapter,
        "patch_text": patch_text,
        "new_text": new_text,
        "affected": _affected_chapters(root, chapter),
        "baseline": {ch: _chapter_baseline(root, ch) for ch in _affected_chapters(root, chapter)},
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _completed_linear(root, chapter, patch_text, new_text):
    """Preview runs without mutating the project."""
    root = _project_root(root)
    if not safe_id(chapter):
        raise RetconError("retcon requires a chapter id")
    if patch_text and new_text:
        raise RetconError("provide either a patch or new text, not both")
    if not patch_text and not new_text:
        raise RetconError("retcon requires a patch or new text")
    affected = _affected_chapters(root, chapter)
    state = read_chapter_state(root, chapter)
    if state.get("status") not in ("SETTLED", "DELIVERABLE"):
        raise RetconError(
            "missing historical baseline for {}: chapter is {}".format(chapter, state.get("status"))
        )
    ledger = root / ".novelforge" / "settlements" / (chapter + ".json")
    if not ledger.is_file():
        raise RetconError("missing historical baseline for {}: settlement ledger absent".format(chapter))
    old_facts = []
    stale_chapters = []
    for ch in affected:
        path = root / ".novelforge" / "settlements" / (ch + ".json")
        if not path.is_file():
            continue
        payload = read_json(path)
        if payload.get("status") != "APPLIED":
            stale_chapters.append(ch)
        for fact in payload.get("facts", []) if isinstance(payload.get("facts"), list) else []:
            if isinstance(fact, dict):
                old_facts.append({"chapter": ch, "id": fact.get("id"), "type": fact.get("type")})
    return {
        "status": "PREVIEW",
        "chapter": chapter,
        "affected_chapters": affected,
        "old_facts": old_facts,
        "requires_rebuild": [ch for ch in affected],
        "already_stale": stale_chapters,
        "confirm": _token(root, chapter, patch_text, new_text),
        "note": "confirm to begin; original project stays untouched until commit",
    }


def preview_retcon(root, chapter, patch_text=None, new_text=None):
    """Return the affected scope and confirmation token without writing anything."""
    return _completed_linear(root, chapter, patch_text, new_text)


def begin_retcon(root, chapter, patch_text=None, new_text=None, confirm=None, expected_sha256=None):
    """Snapshot the project and apply the change inside an isolated work copy."""
    root = _project_root(root)
    with file_lock(_retcon_lock(root)):
        preview = preview_retcon(root, chapter, patch_text=patch_text, new_text=new_text)
        if not isinstance(confirm, str) or confirm != preview["confirm"]:
            raise RetconError("confirmation token mismatch; run preview again and confirm the affected scope")
        retcon_id = "retcon-" + uuid.uuid4().hex[:12]
        base = _novel_dir(root) / "retcons" / retcon_id
        snapshot = base / "snapshot"
        work = base / "work"
        try:
            _copy_project(root, snapshot)
            _copy_project(snapshot, work)

            body = _body_path(work, chapter)
            if new_text is not None:
                if body is None:
                    raise RetconError("target chapter body not found: {}".format(chapter))
                write_bytes_atomic(body, new_text.encode("utf-8"))
            else:
                if body is None:
                    raise RetconError("target chapter body not found: {}".format(chapter))
                if not _apply_patch_module().apply_patch(str(body), patch_text, expected_sha256):
                    raise RetconError("patch failed on isolated copy; original project untouched")

            for ch in preview["affected_chapters"]:
                for stale_proposal in (
                    work / "reviews" / (ch + "-text.md"),
                    work / "reviews" / (ch + "-engine.md"),
                    work / "settlements" / (ch + ".md"),
                    work / "settlements" / (ch + ".json"),
                ):
                    if stale_proposal.is_file():
                        stale_proposal.unlink()
                invalidate_chapter(work, ch, "historical retcon from {}".format(chapter), reset_patch_rounds=True)

            manifest = {
                "schema": _SCHEMA,
                "id": retcon_id,
                "chapter": chapter,
                "affected_chapters": preview["affected_chapters"],
                "baseline": _file_hashes(snapshot),
                "status": "STARTED",
                "completed": [],
                "next_chapter": preview["affected_chapters"][0],
                "touched": [],
            }
            _save_manifest(root, retcon_id, manifest)
        except Exception:
            shutil.rmtree(str(base), ignore_errors=True)
            raise
        append_jsonl(
            _novel_dir(root) / "audit.jsonl",
            {"action": "retcon.begin", "id": retcon_id, "chapter": chapter, "affected": preview["affected_chapters"]},
        )
        return {
            "status": "STARTED",
            "id": retcon_id,
            "work_root": str(work),
            "snapshot": str(snapshot),
            "affected_chapters": preview["affected_chapters"],
            "next_chapter": preview["affected_chapters"][0],
        }


def _work_root(root, retcon_id, manifest):
    return _retcon_root(root, retcon_id) / "work"


def resume_retcon(root, retcon_id, settlement=None):
    """Advance rebuild in chapter order without re-settling completed chapters."""
    root = _project_root(root)
    with file_lock(_retcon_lock(root)):
        return _resume_retcon_unlocked(root, retcon_id, settlement=settlement)


def _resume_retcon_unlocked(root, retcon_id, settlement=None):
    manifest = _load_manifest(root, retcon_id)
    if manifest.get("status") in ("ROLLED_BACK",):
        raise RetconError("retcon was rolled back")
    if manifest.get("status") in ("COMMITTING", "COMMITTED"):
        raise RetconError("retcon is already {}".format(manifest.get("status").lower()))
    work = _work_root(root, retcon_id, manifest)
    completed = list(manifest.get("completed", []))
    pending_settlement = settlement
    if isinstance(pending_settlement, dict) and not safe_id(pending_settlement.get("chapter")):
        raise RetconError("settlement requires a chapter id")
    for chapter in manifest["affected_chapters"]:
        if chapter in completed:
            continue
        state = read_chapter_state(work, chapter)
        if state.get("status") in ("SETTLED", "DELIVERABLE"):
            completed.append(chapter)
            continue
        if isinstance(pending_settlement, dict) and pending_settlement.get("chapter") == chapter:
            try:
                apply_settlement(work, pending_settlement)
            except SettlementError as exc:
                raise RetconError("rebuild failed for {}: {}".format(chapter, exc))
            pending_settlement = None
            completed.append(chapter)
            continue
        manifest["completed"] = completed
        manifest["next_chapter"] = chapter
        manifest["status"] = "IN_PROGRESS"
        _save_manifest(root, retcon_id, manifest)
        return {
            "status": "IN_PROGRESS",
            "id": retcon_id,
            "work_root": str(work),
            "completed": completed,
            "next_chapter": chapter,
            "pending_settlement": pending_settlement is not None,
        }
    manifest["completed"] = completed
    manifest["next_chapter"] = None
    manifest["status"] = "REBUILT"
    _save_manifest(root, retcon_id, manifest)
    return {"status": "REBUILT", "id": retcon_id, "completed": completed, "next_chapter": None}


def _wiki_path(root, fact):
    folder = _FOLDER_BY_TYPE.get(fact.get("type"))
    fact_id = fact.get("id")
    if not folder or not safe_id(fact_id):
        return None
    for candidate in (root / folder / (fact_id + ".md"), root / "wiki" / folder / (fact_id + ".md")):
        if candidate.is_file():
            return candidate
    return None


def verify_retcon(root, retcon_id):
    """Verify rebuilt chapters, fact consistency and that old facts did not linger."""
    root = _project_root(root)
    with file_lock(_retcon_lock(root)):
        return _verify_retcon_unlocked(root, retcon_id)


def _verify_retcon_unlocked(root, retcon_id):
    manifest = _load_manifest(root, retcon_id)
    if manifest.get("status") in ("ROLLED_BACK",):
        raise RetconError("retcon was rolled back")
    if manifest.get("status") in ("COMMITTING", "COMMITTED"):
        raise RetconError("retcon is already {}".format(manifest.get("status").lower()))
    work = _work_root(root, retcon_id, manifest)
    snapshot = _retcon_root(root, retcon_id) / "snapshot"
    problems = []
    for chapter in manifest["affected_chapters"]:
        state = read_chapter_state(work, chapter)
        if state.get("status") not in ("SETTLED", "DELIVERABLE"):
            problems.append("{}: not re-settled ({})".format(chapter, state.get("status")))
            continue
        ledger_path = work / ".novelforge" / "settlements" / (chapter + ".json")
        if not ledger_path.is_file():
            problems.append("{}: settlement ledger missing".format(chapter))
            continue
        ledger = read_json(ledger_path)
        body = _body_path(work, chapter)
        body_hash = sha256_file(body) if body is not None else None
        if not _settlement_matches_current_inputs(work, chapter, ledger, body_hash):
            problems.append("{}: settlement does not match current inputs".format(chapter))
        old_path = snapshot / ".novelforge" / "settlements" / (chapter + ".json")
        if not old_path.is_file():
            continue
        old = read_json(old_path)
        old_hash = old.get("source_hash")
        current_facts = {
            fact.get("id"): fact
            for fact in ledger.get("facts", [])
            if isinstance(fact, dict)
        }
        for old_fact in old.get("facts", []) if isinstance(old.get("facts"), list) else []:
            if not isinstance(old_fact, dict) or not safe_id(old_fact.get("id")):
                continue
            if current_facts.get(old_fact.get("id")) == old_fact:
                continue
            page = _wiki_path(work, old_fact)
            if page is None:
                continue
            try:
                meta, _body = parse_frontmatter(page.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                meta = {}
            if meta.get("_source_chapter") == chapter and (
                old_hash is None or meta.get("_source_body_hash") == old_hash
            ):
                problems.append(
                    "{}: old fact {} still remains".format(chapter, old_fact.get("id"))
                )
    if problems:
        manifest["status"] = "IN_PROGRESS"
        manifest["problems"] = problems
        _save_manifest(root, retcon_id, manifest)
        raise RetconError("retcon verification failed: " + "; ".join(problems))
    manifest["status"] = "VERIFIED"
    manifest.pop("problems", None)
    _save_manifest(root, retcon_id, manifest)
    return {"status": "VERIFIED", "id": retcon_id, "affected_chapters": manifest["affected_chapters"]}


def _diff_paths(snapshot_hashes, work_hashes):
    changed = []
    for relative in sorted(set(snapshot_hashes) | set(work_hashes)):
        if snapshot_hashes.get(relative) != work_hashes.get(relative):
            changed.append(relative)
    return changed


def commit_retcon(root, retcon_id):
    """Atomically switch verified changes into the real project."""
    root = _project_root(root)
    with file_lock(_retcon_lock(root)):
        return _commit_retcon_unlocked(root, retcon_id)


def _commit_retcon_unlocked(root, retcon_id):
    manifest = _load_manifest(root, retcon_id)
    if manifest.get("status") != "VERIFIED":
        raise RetconError("retcon must be verified before commit")
    base = _retcon_root(root, retcon_id)
    snapshot = base / "snapshot"
    work = base / "work"
    snapshot_hashes = manifest.get("baseline") or _file_hashes(snapshot)
    work_hashes = _file_hashes(work)
    diff = _diff_paths(snapshot_hashes, work_hashes)
    if not diff:
        raise RetconError("retcon produced no changes")
    # Guard: the real project must still match the snapshot for every changed path.
    for relative in diff:
        real = root / relative
        if snapshot_hashes.get(relative) is None:
            if real.exists():
                raise RetconError("project changed since snapshot: {}".format(relative))
        elif not real.is_file() or sha256_file(real) != snapshot_hashes[relative]:
            raise RetconError("project changed since snapshot: {}".format(relative))
    touched = []
    for relative in diff:
        touched.append(
            {
                "path": relative,
                "existed": snapshot_hashes.get(relative) is not None,
                "sha256_before": snapshot_hashes.get(relative),
                "sha256_after": work_hashes.get(relative),
            }
        )
    # Persist intent (COMMITTING + planned paths and expected hashes) before
    # touching the real project so a partial commit can still be rolled back.
    manifest["status"] = "COMMITTING"
    manifest["touched"] = touched
    _save_manifest(root, retcon_id, manifest)
    for relative in diff:
        source = work / relative
        destination = root / relative
        if work_hashes.get(relative) is None:
            if destination.is_file():
                destination.unlink()
        else:
            write_bytes_atomic(destination, source.read_bytes())
    manifest["status"] = "COMMITTED"
    _save_manifest(root, retcon_id, manifest)
    append_jsonl(
        _novel_dir(root) / "audit.jsonl",
        {"action": "retcon.commit", "id": retcon_id, "paths": [entry["path"] for entry in touched]},
    )
    return {
        "status": "COMMITTED",
        "id": retcon_id,
        "touched": [entry["path"] for entry in touched],
    }


def rollback_retcon(root, retcon_id):
    """Restore only the paths changed by this retcon from its snapshot."""
    root = _project_root(root)
    with file_lock(_retcon_lock(root)):
        return _rollback_retcon_unlocked(root, retcon_id)


def _rollback_retcon_unlocked(root, retcon_id):
    manifest = _load_manifest(root, retcon_id)
    status = manifest.get("status")
    if status == "ROLLED_BACK":
        return {"status": "ROLLED_BACK", "id": retcon_id, "restored": [], "idempotent": True}
    snapshot = _retcon_root(root, retcon_id) / "snapshot"
    restored = []
    if status in ("COMMITTED", "COMMITTING"):
        plan = []
        for entry in manifest.get("touched", []):
            relative = entry.get("path")
            if not isinstance(relative, str) or _skipped(relative) or ".." in Path(relative).parts:
                raise RetconError("invalid touched path in manifest")
            destination = root / relative
            if "sha256_after" in entry:
                current = sha256_file(destination) if destination.is_file() else None
                allowed = (entry.get("sha256_before"), entry.get("sha256_after"))
                if current not in allowed:
                    raise RetconError("project changed since commit: {}".format(relative))
            plan.append((entry, relative, destination))
        for entry, relative, destination in plan:
            if entry.get("existed"):
                source = snapshot / relative
                if not source.is_file():
                    raise RetconError("snapshot is missing {}".format(relative))
                write_bytes_atomic(destination, source.read_bytes())
            elif destination.is_file():
                destination.unlink()
            restored.append(relative)
    manifest["status"] = "ROLLED_BACK"
    _save_manifest(root, retcon_id, manifest)
    append_jsonl(
        _novel_dir(root) / "audit.jsonl",
        {"action": "retcon.rollback", "id": retcon_id, "restored": restored},
    )
    return {"status": "ROLLED_BACK", "id": retcon_id, "restored": restored, "idempotent": False}


def retcon_status(root, retcon_id):
    root = _project_root(root)
    manifest = _load_manifest(root, retcon_id)
    manifest = dict(manifest)
    manifest["work_root"] = str(_work_root(root, retcon_id, manifest))
    return manifest


# --- CLI integration -------------------------------------------------------


def _resolve_text(value):
    if value is None:
        return None
    candidate = Path(value)
    try:
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8")
    except OSError:
        pass
    return value


def _cmd_preview(args):
    return preview_retcon(
        args.root,
        args.chapter,
        patch_text=_resolve_text(args.patch),
        new_text=_resolve_text(args.text),
    )


def _cmd_start(args):
    return begin_retcon(
        args.root,
        args.chapter,
        patch_text=_resolve_text(args.patch),
        new_text=_resolve_text(args.text),
        confirm=args.confirm,
        expected_sha256=args.expected_sha256,
    )


def _cmd_resume(args):
    settlement = None
    if args.settlement:
        path = Path(args.settlement)
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".md":
            settlement, _body = parse_frontmatter(text)
        else:
            settlement = json.loads(text)
    return resume_retcon(args.root, args.id, settlement=settlement)


def _cmd_verify(args):
    return verify_retcon(args.root, args.id)


def _cmd_commit(args):
    return commit_retcon(args.root, args.id)


def _cmd_rollback(args):
    return rollback_retcon(args.root, args.id)


def _cmd_status(args):
    return retcon_status(args.root, args.id)


def register_retcon(subparsers):
    """Register the ``retcon`` command tree; every subcommand sets ``args.func``."""
    parser = subparsers.add_parser("retcon", help="historical retcon on isolated copy")
    retcon_sub = parser.add_subparsers(dest="retcon_command")

    preview = retcon_sub.add_parser("preview")
    preview.add_argument("root")
    preview.add_argument("chapter")
    preview.add_argument("--patch", default=None, help="patch text or patch file")
    preview.add_argument("--text", default=None, help="replacement body text or file")
    preview.set_defaults(func=_cmd_preview)

    start = retcon_sub.add_parser("start")
    start.add_argument("root")
    start.add_argument("chapter")
    start.add_argument("--patch", default=None)
    start.add_argument("--text", default=None)
    start.add_argument("--confirm", required=True)
    start.add_argument("--expected-sha256", default=None)
    start.set_defaults(func=_cmd_start)

    resume = retcon_sub.add_parser("resume")
    resume.add_argument("root")
    resume.add_argument("id")
    resume.add_argument("--settlement", default=None, help="settlement JSON/MD artifact for next chapter")
    resume.set_defaults(func=_cmd_resume)

    for name, handler in (("verify", _cmd_verify), ("commit", _cmd_commit)):
        sub = retcon_sub.add_parser(name)
        sub.add_argument("root")
        sub.add_argument("id")
        sub.set_defaults(func=handler)

    for name, handler in (("rollback", _cmd_rollback), ("status", _cmd_status)):
        sub = retcon_sub.add_parser(name)
        sub.add_argument("root")
        sub.add_argument("id")
        sub.set_defaults(func=handler)
    return parser
