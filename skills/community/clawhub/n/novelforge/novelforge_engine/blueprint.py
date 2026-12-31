"""Blueprint schema validation and the first chapter gate."""

from pathlib import Path

from .io import read_frontmatter, read_json, safe_id, write_frontmatter_atomic, write_json_atomic
from .state import read_chapter_state, transition_chapter


class BlueprintError(ValueError):
    pass


_DEPENDENCY_KEYS = ("entities", "hooks", "relations", "events", "characters", "locations", "items", "factions")


def find_blueprint_file(root, chapter):
    root = Path(root).resolve()
    candidates = (
        root / "blueprints" / (chapter + ".md"),
        root / "blueprints" / (chapter + ".json"),
        root / "wiki" / "blueprints" / (chapter + ".md"),
        root / "wiki" / "blueprints" / (chapter + ".json"),
    )
    for path in candidates:
        if path.is_file():
            return path
    return None


def read_blueprint_document(path):
    path = Path(path)
    if path.suffix == ".md":
        meta, _body = read_frontmatter(path)
        return meta
    return read_json(path)


def validate_blueprint_document(blueprint, chapter):
    if not safe_id(chapter) or not isinstance(blueprint, dict):
        raise BlueprintError("blueprint must be an object with a path-safe chapter id")
    if blueprint.get("id") != chapter or not isinstance(blueprint.get("phase"), str) or not blueprint["phase"].strip():
        raise BlueprintError("blueprint requires matching id and phase")
    dependencies = blueprint.get("dependencies")
    if not isinstance(dependencies, dict) or set(dependencies) - set(_DEPENDENCY_KEYS):
        raise BlueprintError("blueprint dependencies contain unknown fields")
    for key in dependencies:
        if not isinstance(dependencies.get(key, []), list) or any(not safe_id(item) for item in dependencies.get(key, [])):
            raise BlueprintError("blueprint dependency lists must contain strings")
    if "scene_types" in blueprint and (
        not isinstance(blueprint["scene_types"], list)
        or any(not isinstance(item, str) or not item for item in blueprint["scene_types"])
    ):
        raise BlueprintError("blueprint scene_types must be non-empty strings")
    if "state" in blueprint and not isinstance(blueprint["state"], dict):
        raise BlueprintError("blueprint state must be an object")
    if "scenes" in blueprint:
        scenes = blueprint["scenes"]
        if not isinstance(scenes, list):
            raise BlueprintError("blueprint scenes must be a list")
        for scene in scenes:
            required = ("id", "location", "characters", "goal", "pressure", "information_change", "exit_state")
            if (
                not isinstance(scene, dict)
                or not safe_id(scene.get("id"))
                or not isinstance(scene.get("location"), str)
                or not isinstance(scene.get("characters"), list)
                or any(not isinstance(value, str) for value in scene["characters"])
                or any(not isinstance(scene.get(key), str) for key in required[3:])
            ):
                raise BlueprintError("blueprint scene is invalid")
    if "settlement" in blueprint:
        settlement = blueprint["settlement"]
        if (
            not isinstance(settlement, dict)
            or not isinstance(settlement.get("changes", []), list)
            or not isinstance(settlement.get("next_question", ""), str)
        ):
            raise BlueprintError("blueprint settlement is invalid")
    return blueprint


def validate_blueprint(root, chapter):
    root = Path(root).resolve()
    if not safe_id(chapter):
        raise BlueprintError("chapter id must be path-safe")
    path = find_blueprint_file(root, chapter)
    if path is None:
        raise BlueprintError("missing blueprint: {}".format(chapter))
    blueprint = validate_blueprint_document(read_blueprint_document(path), chapter)
    state = read_chapter_state(root, chapter)
    if state["status"] == "PLANNED":
        transition_chapter(root, chapter, "BLUEPRINT_VALID", {"blueprint": str(path.name)})
    elif state["status"] != "BLUEPRINT_VALID":
        raise BlueprintError("blueprint cannot be validated from {}".format(state["status"]))
    return blueprint


def write_blueprint_document(path, blueprint):
    """Persist a blueprint atomically, preserving markdown body text."""
    path = Path(path)
    if path.suffix == ".md":
        _meta, body = read_frontmatter(path) if path.is_file() else ({}, "")
        write_frontmatter_atomic(path, blueprint, body)
    else:
        write_json_atomic(path, blueprint)


def diff_blueprints(old, new):
    """Return a JSON-serializable, deterministic difference between blueprints."""
    old = old if isinstance(old, dict) else {}
    new = new if isinstance(new, dict) else {}
    changed_fields = {}
    dependency_added = {}
    dependency_removed = {}
    for key in sorted(set(old) | set(new)):
        if key == "dependencies":
            continue
        if old.get(key) != new.get(key):
            changed_fields[key] = {"before": old.get(key), "after": new.get(key)}
    old_deps = old.get("dependencies") if isinstance(old.get("dependencies"), dict) else {}
    new_deps = new.get("dependencies") if isinstance(new.get("dependencies"), dict) else {}
    for kind in sorted(set(old_deps) | set(new_deps)):
        old_ids = old_deps.get(kind) if isinstance(old_deps.get(kind), list) else []
        new_ids = new_deps.get(kind) if isinstance(new_deps.get(kind), list) else []
        added = [item for item in new_ids if item not in old_ids]
        removed = [item for item in old_ids if item not in new_ids]
        if added:
            dependency_added[kind] = added
        if removed:
            dependency_removed[kind] = removed
    if old_deps != new_deps and not dependency_added and not dependency_removed:
        # Structural difference (for example reordering) still counts as a change.
        changed_fields["dependencies"] = {"before": old_deps, "after": new_deps}
    scene_changes = {"added": [], "removed": [], "changed": []}
    old_scenes = old.get("scenes") if isinstance(old.get("scenes"), list) else []
    new_scenes = new.get("scenes") if isinstance(new.get("scenes"), list) else []
    old_by_id = {scene.get("id"): scene for scene in old_scenes if isinstance(scene, dict) and scene.get("id")}
    new_by_id = {scene.get("id"): scene for scene in new_scenes if isinstance(scene, dict) and scene.get("id")}
    scene_changes["added"] = sorted(scene_id for scene_id in new_by_id if scene_id not in old_by_id)
    scene_changes["removed"] = sorted(scene_id for scene_id in old_by_id if scene_id not in new_by_id)
    scene_changes["changed"] = sorted(
        scene_id for scene_id in new_by_id if scene_id in old_by_id and old_by_id[scene_id] != new_by_id[scene_id]
    )
    has_scene_changes = any(scene_changes[key] for key in scene_changes)
    empty = not changed_fields and not dependency_added and not dependency_removed and not has_scene_changes
    return {
        "changed_fields": changed_fields,
        "dependencies": {"added": dependency_added, "removed": dependency_removed},
        "scenes": scene_changes if has_scene_changes else {"added": [], "removed": [], "changed": []},
        "changed": not empty,
    }
