"""Dynamic outline replanning: preview diff/impact, confirm, selective invalidation.

Changing a blueprint is never silent. ``preview`` lists the planned differences
and every affected plan/context without touching the project. ``confirm``
applies the change only for unsettled chapters and invalidates just those
chapters' plans and contexts. Changes touching settled chapters are routed to
the rewrite path instead of being applied here.
"""

import json
from pathlib import Path

from .blueprint import (
    BlueprintError,
    diff_blueprints,
    find_blueprint_file,
    read_blueprint_document,
    validate_blueprint_document,
    write_blueprint_document,
)
from .io import append_jsonl, safe_id, sha256_file, sha256_text
from .state import invalidate_chapter, read_chapter_state


class ReplanError(ValueError):
    pass


_SETTLED_STATES = ("SETTLED", "DELIVERABLE")


def _normalize_chapters(data):
    if not isinstance(data, dict):
        raise ReplanError("data must be an object")
    if "chapters" in data:
        raw = data.get("chapters")
        if not isinstance(raw, dict) or not raw:
            raise ReplanError("chapters must be a non-empty object of chapter -> blueprint")
        pairs = list(raw.items())
    else:
        if "chapter" not in data or "blueprint" not in data:
            raise ReplanError("data requires chapter and blueprint (or chapters)")
        pairs = [(data.get("chapter"), data.get("blueprint"))]
    chapters = {}
    for chapter, blueprint in pairs:
        if not safe_id(chapter):
            raise ReplanError("chapter id must be path-safe")
        if not isinstance(blueprint, dict):
            raise ReplanError("blueprint must be an object: {}".format(chapter))
        try:
            validate_blueprint_document(blueprint, chapter)
        except BlueprintError as exc:
            raise ReplanError(str(exc))
        chapters[chapter] = blueprint
    return chapters


def _fingerprint(root, chapters):
    parts = []
    for chapter in sorted(chapters):
        path = find_blueprint_file(root, chapter)
        state = read_chapter_state(root, chapter).get("status")
        parts.append(
            "{}|{}|{}|{}".format(chapter, state, sha256_file(path), sha256_text(json.dumps(chapters[chapter], ensure_ascii=False, sort_keys=True)))
        )
    return sha256_text("\n".join(parts))


def _build_plan(root, chapters):
    root = Path(root).resolve()
    details = {}
    affected_blueprints = []
    affected_contexts = []
    rewrite = []
    for chapter in sorted(chapters):
        path = find_blueprint_file(root, chapter)
        if path is None:
            raise ReplanError("missing blueprint: {}".format(chapter))
        current = read_blueprint_document(path)
        if not isinstance(current, dict):
            raise ReplanError("blueprint must be an object: {}".format(chapter))
        proposed = chapters[chapter]
        diff = diff_blueprints(current, proposed)
        state = read_chapter_state(root, chapter)
        status = state.get("status", "PLANNED")
        needs_rewrite = diff["changed"] and status in _SETTLED_STATES
        context_path = root / ".novelforge" / "context" / (chapter + ".json")
        context_affected = diff["changed"] and not needs_rewrite and (
            context_path.is_file() or status not in ("PLANNED",)
        )
        if diff["changed"] and not needs_rewrite:
            affected_blueprints.append(chapter)
            if context_affected:
                affected_contexts.append(chapter)
        if needs_rewrite:
            rewrite.append(chapter)
        details[chapter] = {
            "blueprint": str(path.relative_to(root)),
            "state": status,
            "diff": diff,
            "affected": bool(diff["changed"] and not needs_rewrite),
            "context_affected": bool(context_affected),
            "requires_rewrite": needs_rewrite,
        }
    changed = bool(affected_blueprints or rewrite)
    if rewrite:
        status = "REQUIRES_REWRITE"
    elif changed:
        status = "OK"
    else:
        status = "NO_CHANGES"
    return {
        "status": status,
        "chapters": details,
        "requires_rewrite": bool(rewrite),
        "impact": {
            "blueprints": affected_blueprints,
            "contexts": affected_contexts,
            "rewrite": rewrite,
        },
        "preview_hash": _fingerprint(root, chapters) if changed else None,
    }


def preview(root, data):
    """List blueprint differences and impacted plans/contexts without writing."""
    root = Path(root).resolve()
    chapters = _normalize_chapters(data)
    plan = _build_plan(root, chapters)
    result = {
        "action": "preview",
        "status": plan["status"],
        "chapter": next(iter(chapters)) if len(chapters) == 1 else None,
        "chapters": plan["chapters"],
        "diff": plan["chapters"][next(iter(chapters))]["diff"] if len(chapters) == 1 else None,
        "impact": plan["impact"],
        "requires_rewrite": plan["requires_rewrite"],
        "preview_hash": plan["preview_hash"],
    }
    if plan["requires_rewrite"]:
        result["message"] = "outline change touches settled chapters; route through rewrite"
    return result


def confirm(root, data, preview_hash=None):
    """Apply a reviewed outline change and selectively invalidate affected plans/contexts."""
    root = Path(root).resolve()
    chapters = _normalize_chapters(data)
    expected_hash = preview_hash if preview_hash is not None else (data.get("preview_hash") if isinstance(data, dict) else None)
    plan = _build_plan(root, chapters)
    result_base = {
        "action": "confirm",
        "chapter": next(iter(chapters)) if len(chapters) == 1 else None,
        "chapters": plan["chapters"],
        "diff": plan["chapters"][next(iter(chapters))]["diff"] if len(chapters) == 1 else None,
        "impact": plan["impact"],
    }
    if expected_hash and expected_hash != plan["preview_hash"]:
        return dict(result_base, status="PREVIEW_MISMATCH", preview_hash=plan["preview_hash"],
                    message="preview is stale; re-run preview before confirming")
    if plan["status"] == "NO_CHANGES":
        return dict(result_base, status="NO_CHANGES", preview_hash=None)
    if plan["requires_rewrite"]:
        return dict(result_base, status="REQUIRES_REWRITE", preview_hash=plan["preview_hash"],
                    requires_rewrite=True,
                    message="outline change touches settled chapters; route through rewrite")

    invalidated = []
    for chapter in plan["impact"]["blueprints"]:
        path = find_blueprint_file(root, chapter)
        write_blueprint_document(path, chapters[chapter])
        state = read_chapter_state(root, chapter)
        if state.get("status") != "PLANNED":
            invalidate_chapter(root, chapter, "outline replanned", reset_patch_rounds=True)
            invalidated.append(chapter)
        elif isinstance(state.get("metadata"), dict) and state["metadata"].get("patch_rounds"):
            invalidate_chapter(root, chapter, "outline replanned", reset_patch_rounds=True)
    append_jsonl(
        root / ".novelforge" / "audit.jsonl",
        {
            "action": "outline.replan",
            "chapters": plan["impact"]["blueprints"],
            "contexts": plan["impact"]["contexts"],
            "preview_hash": plan["preview_hash"],
        },
    )
    return dict(
        result_base,
        status="APPLIED",
        preview_hash=plan["preview_hash"],
        invalidated={"chapters": invalidated, "blueprints": plan["impact"]["blueprints"], "contexts": plan["impact"]["contexts"]},
    )


def run(root, action, data):
    """Public replan entry point. ``action`` is ``preview`` or ``confirm``."""
    if action == "preview":
        return preview(root, data)
    if action == "confirm":
        return confirm(root, data)
    raise ReplanError("unknown replan action: {}".format(action))
