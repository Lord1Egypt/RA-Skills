"""Private worker launched in the selected DCC's isolated batch process."""

import os
import sys
import traceback
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from workflow import Cancelled, Journal, LANES, file_hash, guard, read_json, sample_model, scene_path, write_json


BLENDER_FEATURES = ("shell", "armor", "pocket", "fins", "harness", "handle", "locks", "zip")
BLENDER_PARTS = {
    "A": (3, 4, 10, 12, 10, 9, 13, 14),
    "B": (3, 4, 13, 12, 10, 9, 13, 14),
    "C": (3, 4, 10, 12, 10, 9, 15, 14),
}


def maya_build(journal, scene):
    from maya import cmds
    from maya_steps import STAGES, begin
    from maya_verify import _check_scene

    if cmds.file(q=True, sceneName=True) or cmds.ls(geometry=True) or cmds.file(q=True, reference=True):
        raise RuntimeError("Maya batch must start with an empty scene")
    journal.event("empty_scene", meshes=0)
    sample_model(journal, STAGES, begin)
    journal.check_complete()
    geometry = _check_scene()
    journal.guard()
    cmds.file(rename=str(scene))
    cmds.file(save=True, type="mayaAscii")
    return {"geometry": geometry}


def maya_reopen(scene):
    from maya_verify import _reopen

    row = _reopen(scene)
    edits = {lane: lane_report.pop("verified_live_plug") for lane, lane_report in row["lanes"].items()}
    return {"geometry": row["lanes"], "edit_checks": edits}


def max_build(journal, scene, runtime):
    from max_steps import STAGES, begin
    from max_verify import _scene_report

    if list(runtime.objects) or str(runtime.maxFileName):
        raise RuntimeError("3ds Max Batch must start with an empty scene")
    journal.event("empty_scene", meshes=0)
    sample_model(journal, STAGES, begin)
    journal.check_complete()
    geometry, _ = _scene_report(runtime)
    journal.guard()
    if not runtime.saveMaxFile(str(scene), quiet=True):
        raise RuntimeError("3ds Max could not save the native scene")
    return {"geometry": geometry}


def max_reopen(scene, runtime):
    from max_verify import _reopen

    row = _reopen(runtime, scene)
    edits = {lane: lane_report.pop("reopen_live_modifier") for lane, lane_report in row["lanes"].items()}
    return {"geometry": row["lanes"], "edit_checks": edits}


def blender_report(bpy):
    from blender_verify import EXPECTED_GROUPS, inspect_group

    scene = bpy.context.scene
    if len(bpy.data.scenes) != 1 or set(c.name for c in scene.collection.children) != set(EXPECTED_GROUPS):
        raise RuntimeError("Blender scene inventory differs from the three modeled groups")
    depsgraph = bpy.context.evaluated_depsgraph_get()
    groups = {lane: inspect_group(name, scene, depsgraph) for lane, name in zip(LANES, EXPECTED_GROUPS)}
    for row in groups.values():
        if row["issues"]:
            raise RuntimeError(f"Blender group {row['bag']} failed verification: {row['issues']}")
    owned = {obj for collection in scene.collection.children for obj in collection.objects}
    if owned != set(bpy.data.objects):
        raise RuntimeError("Unexpected objects outside the three Blender groups")
    return {"geometry": groups}


def blender_build(journal, scene, bpy):
    from blender_geometry import build_part, styles

    if "FINISHED" not in bpy.ops.wm.read_factory_settings(use_empty=True) or bpy.data.objects:
        raise RuntimeError("Blender could not initialize an empty batch scene")
    journal.event("empty_scene", meshes=0)
    for index, feature in enumerate(BLENDER_FEATURES):
        journal.begin_group(index)
        for actor, lane in enumerate(LANES):
            journal.guard()
            name = styles[actor][0]
            collection = bpy.data.collections.get(name)
            before = {obj for obj in collection.objects if obj.type in {"MESH", "CURVE"}} if collection else set()
            build_part(actor, feature)
            collection = bpy.data.collections[name]
            after = {obj for obj in collection.objects if obj.type in {"MESH", "CURVE"}}
            added = after - before
            if not before <= after or len(added) != BLENDER_PARTS[lane][index]:
                raise RuntimeError(f"Blender feature {lane}-{index} added {len(added)} unexpected parts")
            journal.commit(lane, index, dict(feature=feature, parts=sorted(obj.name for obj in added)))
    journal.check_complete()
    geometry = blender_report(bpy)
    journal.guard()
    if "FINISHED" not in bpy.ops.wm.save_as_mainfile(filepath=str(scene)):
        raise RuntimeError("Blender could not save the native scene")
    return geometry


def blender_reopen(scene, bpy):
    if "FINISHED" not in bpy.ops.wm.open_mainfile(filepath=str(scene), load_ui=False):
        raise RuntimeError("Blender could not reopen the native scene")
    return blender_report(bpy)


def collect(output, run, action, build, reopen):
    scene = scene_path(output, run["engine"])
    guard(output)
    if action == "reopen":
        before = read_json(output / "build.json")["scene_sha256"]
        if before != file_hash(scene):
            raise RuntimeError("Scene bytes changed before independent reopen")
        native = reopen(scene)
        guard(output)
        if before != file_hash(scene):
            raise RuntimeError("Independent reopen modified the file")
        return dict(native, scene_sha256=before)
    if scene.exists():
        raise RuntimeError("Batch build will only save to a new file")
    with (output / "events.jsonl").open("x", encoding="utf-8") as stream:
        journal = Journal(output, run, stream)
        native = build(journal, scene)
        journal.check_complete()
        if not scene.is_file() or not scene.stat().st_size:
            raise RuntimeError("Native scene was not written")
        digest = file_hash(scene)
        journal.event("saved", scene=scene.name, scene_sha256=digest)
        journal.checkpoint("saved")
    return dict(native, scene_sha256=digest)


def native_job(output, run, action):
    engine = run["engine"]
    if engine == "maya":
        from maya import cmds, standalone

        standalone.initialize(name="python")
        try:
            if not cmds.about(batch=True):
                raise RuntimeError("Run Maya through mayapy")
            data = collect(output, run, action, maya_build, maya_reopen)
            return dict(data, host_version=cmds.about(version=True))
        finally:
            standalone.uninitialize()
    if engine == "max":
        from pymxs import runtime

        if not runtime.maxOps.isInNonInteractiveMode():
            raise RuntimeError("Run 3ds Max through 3dsmaxbatch")
        data = collect(output, run, action, lambda j, s: max_build(j, s, runtime),
                       lambda s: max_reopen(s, runtime))
        return dict(data, host_version=list(runtime.maxVersion()))
    if engine == "blender":
        import bpy

        if not bpy.app.background:
            raise RuntimeError("Run Blender in background mode")
        data = collect(output, run, action, lambda j, s: blender_build(j, s, bpy),
                       lambda s: blender_reopen(s, bpy))
        return dict(data, host_version=bpy.app.version_string)
    raise ValueError(f"Unknown engine {engine!r}")


def main():
    output = Path(os.environ["DCC_BACKPACK_OUTPUT"]).resolve(strict=True)
    action = os.environ["DCC_BACKPACK_ACTION"]
    run = read_json(output / "run.json")
    if (run["run_id"] != os.environ["DCC_BACKPACK_RUN_ID"] or action not in {"build", "reopen"}
            or (output / f"{action}.json").exists()):
        raise RuntimeError("Worker is not bound to a fresh authorized batch phase")
    try:
        result = dict(native_job(output, run, action), status="complete")
    except (Cancelled, KeyboardInterrupt):
        result = {"status": "cancelled"}
    except Exception:
        result = {"status": "error", "error": traceback.format_exc()}
    write_json(output / f"{action}.json", dict(run, action=action, **result))


if __name__ == "__main__":
    main()
