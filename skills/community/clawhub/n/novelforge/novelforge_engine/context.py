"""Deterministic Context Ticket construction from explicit dependency IDs."""

import json
import re
from pathlib import Path

from .blueprint import find_blueprint_file, read_blueprint_document
from .engine import load_engine, resolve_engine_root, select_cards
from .io import read_frontmatter, read_json, safe_id, sha256_file, write_json_atomic
from .state import (
    _find_chapter_body_path,
    _settlement_matches_current_inputs,
    invalidate_chapter,
    read_chapter_state,
    transition_chapter,
)


class ContextError(ValueError):
    pass


_KIND_FOLDERS = {
    "entities": ("characters", "locations", "items", "factions", "entities", "wiki/characters", "wiki/locations", "wiki/items", "wiki/factions", "wiki/entities", ".novelforge/state/entities"),
    "characters": ("characters", "wiki/characters"),
    "locations": ("locations", "wiki/locations"),
    "items": ("items", "wiki/items"),
    "factions": ("factions", "wiki/factions"),
    "hooks": ("hooks", "wiki/hooks", ".novelforge/state/hooks"),
    "relations": ("relations", "wiki/relations", ".novelforge/state/relations"),
    "events": ("timeline", "wiki/timeline", ".novelforge/state/timeline"),
}


def _safe_id(value):
    return safe_id(value)


def _find_dependency_path(root, kind, identifier):
    root = Path(root).resolve()
    folders = _KIND_FOLDERS.get(kind, ())
    for folder_rel in folders:
        folder = root / folder_rel
        for ext in (".md", ".json"):
            candidate = folder / (identifier + ext)
            if candidate.is_file():
                return candidate
    return None


def _read_dependency(path):
    path = Path(path)
    if path.suffix == ".md":
        meta, _body = read_frontmatter(path)
        return meta
    return read_json(path)


def _arc_matches(toward, arc_direction):
    """Whether a pressure event points along the planned arc direction."""
    if not isinstance(toward, str) or not toward.strip():
        return False
    if not isinstance(arc_direction, str) or not arc_direction.strip():
        return True
    left = toward.strip().lower()
    right = arc_direction.strip().lower()
    if left in right or right in left:
        return True
    tokens = lambda text: set(re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]+", text))
    return bool(tokens(left) & tokens(right))


def _arc_review(meta):
    """Compare a character's planned arc against recorded pressure/actual state."""
    personality = meta.get("personality") if isinstance(meta.get("personality"), dict) else {}
    arc_plan = meta.get("arc_plan") if isinstance(meta.get("arc_plan"), dict) else {}
    arc_actual = meta.get("arc_actual") if isinstance(meta.get("arc_actual"), dict) else {}
    arc_direction = personality.get("arc_direction") if isinstance(personality.get("arc_direction"), str) else ""
    resistance = personality.get("resistance", 0.7)
    if not isinstance(resistance, (int, float)) or isinstance(resistance, bool):
        resistance = 0.7

    def plan_field(key):
        value = arc_plan.get(key)
        if isinstance(value, str):
            return value
        fallback = meta.get(key)
        return fallback if isinstance(fallback, str) else ""

    plan = {
        "goal": plan_field("goal"),
        "turning_point": plan_field("turning_point"),
        "cost": plan_field("cost"),
        "ending": plan_field("ending"),
        "arc_direction": arc_direction,
        "chapters": [chapter for chapter in arc_plan.get("chapters", []) if isinstance(chapter, str)] if isinstance(arc_plan.get("chapters"), list) else [],
    }
    raw_log = personality.get("pressure_log")
    log = [entry for entry in raw_log if isinstance(entry, dict)] if isinstance(raw_log, list) else []
    matching = [entry for entry in log if _arc_matches(entry.get("toward"), arc_direction)]
    pressure_total = 0.0
    for entry in matching:
        weight = entry.get("weight", 0)
        if isinstance(weight, (int, float)) and not isinstance(weight, bool):
            pressure_total += float(weight)
    pressure_total = round(pressure_total, 6)
    resistance_reached = pressure_total >= float(resistance)
    actual_chapters = sorted({entry.get("chapter") for entry in log if isinstance(entry.get("chapter"), str)})

    def actual_field(key):
        value = arc_actual.get(key)
        return value if isinstance(value, str) else ""

    actual = {
        "goal": actual_field("goal"),
        "turning_point": actual_field("turning_point"),
        "cost": actual_field("cost"),
        "ending": actual_field("ending"),
        "pressure_total": pressure_total,
        "resistance": resistance,
        "resistance_reached": resistance_reached,
        "chapters": actual_chapters,
    }
    deviation = []
    for field in ("goal", "turning_point", "cost", "ending"):
        if actual[field] and plan[field] and actual[field] != plan[field]:
            deviation.append({"field": field, "planned": plan[field], "actual": actual[field], "reason": "actual differs from plan"})
        elif actual[field] and not plan[field]:
            deviation.append({"field": field, "planned": "", "actual": actual[field], "reason": "unplanned actual"})
    if resistance_reached and not actual["turning_point"]:
        deviation.append(
            {
                "field": "turning_point",
                "planned": plan["turning_point"],
                "actual": "",
                "reason": "resistance reached without recorded turning point",
                "pressure_total": pressure_total,
                "resistance": resistance,
            }
        )
    overdue = []
    if actual_chapters:
        latest = max(actual_chapters)
        overdue = [chapter for chapter in plan["chapters"] if chapter not in actual_chapters and chapter < latest]
        for chapter in overdue:
            deviation.append({"field": "chapters", "planned": chapter, "actual": None, "reason": "planned beat overdue"})
    if plan["chapters"]:
        unplanned = [chapter for chapter in actual_chapters if chapter not in plan["chapters"]]
        for chapter in unplanned:
            deviation.append({"field": "chapters", "planned": None, "actual": chapter, "reason": "beat outside planned chapters"})
    return {"plan": plan, "actual": actual, "deviation": deviation, "has_deviation": bool(deviation)}


def _load_dependencies(root, dependencies):
    root = Path(root).resolve()
    loaded = {}
    hashes = {}
    for kind, ids in dependencies.items():
        if kind not in _KIND_FOLDERS or not isinstance(ids, list):
            raise ContextError("dependencies must use known list fields")
        loaded[kind] = []
        for identifier in ids:
            if not _safe_id(identifier):
                raise ContextError("unsafe dependency id")
            path = _find_dependency_path(root, kind, identifier)
            if path is None:
                raise ContextError("missing dependency: {}".format(identifier))
            value = _read_dependency(path)
            if not isinstance(value, dict):
                raise ContextError("dependency must be an object: {}".format(identifier))
            if value.get("status") == "STALE":
                raise ContextError("stale dependency: {}".format(identifier))
            owner = value.get("_source_chapter")
            if owner is not None:
                if not _safe_id(owner):
                    raise ContextError("dependency provenance is invalid: {}".format(identifier))
                source_hash = value.get("_source_body_hash")
                body_path = _find_chapter_body_path(root, owner)
                settlement_path = root / ".novelforge" / "settlements" / (owner + ".json")
                if (
                    not isinstance(source_hash, str)
                    or len(source_hash) != 64
                    or body_path is None
                    or sha256_file(body_path) != source_hash
                    or not settlement_path.is_file()
                ):
                    raise ContextError("dependency provenance is stale: {}".format(identifier))
                owner_settlement = read_json(settlement_path)
                if (
                    not isinstance(owner_settlement, dict)
                    or owner_settlement.get("status") != "APPLIED"
                    or owner_settlement.get("applied") is not True
                    or owner_settlement.get("source_hash") != source_hash
                ):
                    raise ContextError("dependency settlement is stale: {}".format(identifier))
                if not _settlement_matches_current_inputs(root, owner, owner_settlement, source_hash):
                    raise ContextError("dependency settlement artifact is stale: {}".format(identifier))
            if kind in ("characters", "entities") and value.get("type") == "character":
                value = dict(value)
                value["_arc_review"] = _arc_review(value)
            loaded[kind].append(value)
            hashes["{}:{}".format(kind, identifier)] = sha256_file(path)
    return loaded, hashes


def _engine_snapshot(root, blueprint):
    project = read_json(Path(root) / ".novelforge" / "state" / "project.json")
    engine_id = project.get("engine")
    if not safe_id(engine_id):
        raise ContextError("project engine is required")
    engine_root = resolve_engine_root(root, engine_id)
    engine = load_engine(engine_root)
    state = dict(blueprint.get("state", {}))
    state.update({"phase": blueprint.get("phase"), "scene_types": blueprint.get("scene_types", [])})
    cards = select_cards(engine_root, state)
    manifest_path = engine_root / "manifest.json"
    if manifest_path.is_file():
        manifest = read_json(manifest_path)
        source_hashes = dict(manifest.get("files", {}))
    else:
        source_hashes = {"engine.json": sha256_file(engine_root / "engine.json")}
        for relative in engine.get("card_files", []):
            source_hashes[relative] = sha256_file(engine_root / relative)
    return {
        "id": engine["id"],
        "version": engine["version"],
        "active_cards": [card["id"] for card in cards],
        "source_hashes": source_hashes,
    }


def build_context(root, chapter):
    root = Path(root).resolve()
    if not safe_id(chapter):
        raise ContextError("chapter id must be path-safe")
    blueprint_path = find_blueprint_file(root, chapter)
    if blueprint_path is None:
        raise ContextError("missing blueprint: {}".format(chapter))
    blueprint = read_blueprint_document(blueprint_path)
    if blueprint.get("id") != chapter:
        raise ContextError("blueprint id does not match chapter")
    dependencies = blueprint.get("dependencies")
    if not isinstance(dependencies, dict):
        raise ContextError("blueprint dependencies are required")
    state = read_chapter_state(root, chapter)
    output = root / ".novelforge" / "context" / (chapter + ".json")
    if state["status"] == "CONTEXT_LOCKED" and output.is_file():
        existing = read_json(output)
        if existing.get("blueprint_hash") != sha256_file(blueprint_path):
            existing["status"] = "STALE"
            write_json_atomic(output, existing)
            invalidate_chapter(root, chapter, "blueprint hash changed")
            raise ContextError("locked context is stale; validate the blueprint again")
    if state["status"] == "PLANNED":
        raise ContextError("blueprint must pass validation before context build")
    if state["status"] not in ("BLUEPRINT_VALID", "CONTEXT_LOCKED"):
        raise ContextError("context cannot be built from {}".format(state["status"]))
    try:
        loaded, hashes = _load_dependencies(root, dependencies)
        engine_snapshot = _engine_snapshot(root, blueprint)
    except (ContextError, OSError, ValueError, KeyError, TypeError) as exc:
        if state["status"] == "CONTEXT_LOCKED" and output.is_file():
            invalidate_chapter(root, chapter, "context input became stale: {}".format(exc))
        if isinstance(exc, ContextError):
            raise
        raise ContextError("context input is invalid: {}".format(exc))
    if state["status"] == "CONTEXT_LOCKED" and output.is_file():
        existing = read_json(output)
        if existing.get("dependency_hashes", {}) != hashes:
            existing["status"] = "STALE"
            write_json_atomic(output, existing)
            invalidate_chapter(root, chapter, "dependency hash changed")
            raise ContextError("locked context is stale; dependency changed")
        if existing.get("engine_snapshot") != engine_snapshot:
            existing["status"] = "STALE"
            write_json_atomic(output, existing)
            invalidate_chapter(root, chapter, "engine snapshot changed")
            raise ContextError("locked context is stale; engine changed")
    character_arcs = {}
    for entries in loaded.values():
        for entry in entries:
            if isinstance(entry, dict) and entry.get("type") == "character" and isinstance(entry.get("_arc_review"), dict):
                character_arcs[entry.get("id")] = entry["_arc_review"]
    ticket = {
        "schema": 1,
        "chapter": chapter,
        "blueprint_hash": sha256_file(blueprint_path),
        "dependencies": dependencies,
        "payload": loaded,
        "character_arcs": character_arcs,
        "dependency_hashes": hashes,
        "engine_snapshot": engine_snapshot,
        "status": "LOCKED",
    }
    write_json_atomic(output, ticket)
    if state["status"] == "BLUEPRINT_VALID":
        transition_chapter(root, chapter, "CONTEXT_LOCKED", {"context_hash": sha256_file(output)})
    return ticket
