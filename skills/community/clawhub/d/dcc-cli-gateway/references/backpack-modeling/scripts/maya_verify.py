"""Native topology, construction history and editability checks for Maya."""

import json
import re
import sys
from collections import Counter
from hashlib import sha256
from math import isclose
from pathlib import Path

from maya import cmds
from maya.api import OpenMaya as om

_RECIPE = json.loads(Path(__file__).with_name("recipe.json").read_text(encoding="utf-8"))["lanes"]
_LANES = {"A": ("Aegis", -3.8), "B": ("Kestrel", 0.0), "C": ("Nomad", 3.8)}
_SHELL_EDITS = {
    "Aegis": ("HeelFlare", "WaistInset", "BodyRise", "ShoulderFlare", "CrownTaper", "CrownSeat"),
    "Kestrel": ("HeelUndercut", "LowerDuct", "TallChassis", "UpperChamber", "RollerMount", "CarrySeat"),
    "Nomad": ("BootFlare", "CargoBelly", "CargoWalls", "ShoulderDeck", "CollarTaper", "CrownInset"),
}
_PANEL_EDITS = {
    "Aegis": ("Shield", ("ShieldWings", "ShieldPlate")),
    "Kestrel": ("Keel", ("KeelLip", "KeelFace")),
    "Nomad": ("Cassette", ("CassetteGasket", "CassetteLid")),
}
_ATTACHMENTS = {
    "Aegis": {
        "HeelSkid": 38, "HipPod_L": 38, "HipPod_R": 38, "ShieldRib_L": 38,
        "ShieldRib_R": 38, "ShieldLatch": 38, "LatchTongue": 38, "CarryRing": 192,
        "GrabLoop_R": 192, "SpinePad": 38, "Harness_L": 38, "Harness_R": 38,
    },
    "Kestrel": {
        "KeelShoe": 38, "ExoRail_L": 38, "ExoRail_R": 38, "RailHead_L": 38,
        "RailHead_R": 38, "CrownRoller": 82, "RollerCuff": 82, "CarryRing": 192,
        "KeelLock": 38, "RearIsolator": 38, "Suspension_L": 38, "Suspension_R": 38,
    },
    "Nomad": {
        "CargoSkid": 38, "UtilityCanister_R": 98, "CanisterCollar_R": 82,
        "LoadingHatch": 38, "HatchBand": 38, "CassetteLatch": 38, "CarryRing": 192,
        "RecoveryLoop_L": 192, "RearCrossbar": 38, "LoadStrap_L": 38, "LoadStrap_R": 38,
    },
}
_STAGE_COUNT = 24
_ASSET_TYPES = {
    "AlembicNode", "VRayMesh", "aiStandIn", "assemblyReference", "audio", "file",
    "gpuCache", "mayaUsdProxyShape", "pxrUsdProxyShape", "unknown", "unknownDag", "unknownTransform",
}


def _check(condition, message):
    if not condition:
        raise AssertionError(message)


def _mesh(shape):
    selection = om.MSelectionList()
    selection.add(shape)
    return om.MFnMesh(selection.getDagPath(0))


def _topology(mesh):
    return {"vertices": mesh.numVertices, "edges": mesh.numEdges, "faces": mesh.numPolygons}


def _digest(value):
    return sha256(json.dumps(value, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def _coordinates(mesh, x_offset=0):
    return [
        tuple(round((point[axis] - (x_offset if axis == 0 else 0)) * 100000) for axis in range(3))
        for point in mesh.getPoints(om.MSpace.kWorld)
    ]


def _group(name):
    return f"|{name}_Backpack"


def _shapes(group):
    if not cmds.objExists(group):
        return []
    return sorted(cmds.listRelatives(group, allDescendents=True, type="mesh", noIntermediate=True, fullPath=True) or [])


def _fingerprint(group):
    return _digest([(shape, _topology(_mesh(shape)), _coordinates(_mesh(shape))) for shape in _shapes(group)])


def _material(mesh, design, material, expected_color):
    shaders, assignments = mesh.getConnectedShaders(0)
    _check(len(shaders) == 1 and all(index == 0 for index in assignments),
           f"Expected a single native shader on {mesh.name()}")
    group = om.MFnDependencyNode(shaders[0]).name()
    nodes = cmds.listConnections(f"{group}.surfaceShader", source=True, destination=False) or []
    _check(len(nodes) == 1 and cmds.nodeType(nodes[0]) == "blinn",
           f"Unexpected surface shader in {group}")
    shader = nodes[0]
    _check(shader == f"{design}_{material}" and group == shader + "SG",
           f"Unexpected material assignment on {mesh.name()}: {shader}")
    color, = cmds.getAttr(f"{shader}.color")
    settings = [cmds.getAttr(f"{shader}.{attribute}") for attribute in
                ("eccentricity", "specularRollOff", "reflectivity")]
    expected_settings = (.38, .15, 0) if material == "rubber" else (.24, .49, 0)
    _check(all(isclose(actual, expected, abs_tol=1e-6)
               for actual, expected in zip((*color, *settings), (*expected_color, *expected_settings))),
           f"Unexpected material color or settings on {mesh.name()}: {shader}")
    return shader, tuple(round(value, 6) for value in (*color, *settings))


def _trace(shape):
    source = f"{shape}.inMesh"
    trace = []
    while True:
        links = cmds.listConnections(source, source=True, destination=False) or []
        _check(len(links) == 1, f"Expected one native input at {source}, found {links}")
        node = links[0]
        kind = cmds.nodeType(node)
        _check(all(prior != node for prior, _ in trace), f"Cyclic history at {node}")
        trace.append((node, kind))
        if kind in {"polyCube", "polyCylinder", "polyTorus"}:
            return list(reversed(trace))
        _check(kind in {"polyExtrudeFace", "polyBevel3"}, f"Unexpected mesh producer {node} ({kind})")
        source = f"{node}.inputPolymesh"


def _expected_history(design, part, face_count):
    prefix = f"{design}_"
    panel, panel_edits = _PANEL_EDITS[design]
    if part in {"Shell", panel}:
        edits = _SHELL_EDITS[design] if part == "Shell" else panel_edits
        return [
            (f"{prefix}{part}_Primitive", "polyCube"),
            *((prefix + name, "polyExtrudeFace") for name in edits),
            (f"{prefix}{part}EdgeRadii", "polyBevel3"),
        ]
    if face_count == 192:
        return [(f"{prefix}{part}_Primitive", "polyTorus")]
    if face_count in {82, 98}:
        history = [(f"{prefix}{part}_Primitive", "polyCylinder"), (f"{prefix}{part}_EdgeRadii", "polyBevel3")]
        if part == "UtilityCanister_R":
            history.append(("Nomad_CanisterNeck", "polyExtrudeFace"))
        return history
    return [(f"{prefix}{part}_Primitive", "polyCube"), (f"{prefix}{part}_EdgeRadii", "polyBevel3")]


def _check_closed(shape, mesh, genus):
    _check(not mesh.isInstanced(), f"Instanced mesh {shape}")
    _check(mesh.numVertices - mesh.numEdges + mesh.numPolygons == 2 - 2 * genus, f"Wrong Euler characteristic on {shape}")
    edge = om.MItMeshEdge(mesh.getPath())
    while not edge.isDone():
        _check(len(edge.getConnectedFaces()) == 2 and edge.length() > 1e-6, f"Invalid edge {edge.index()} on {shape}")
        edge.next()
    face = om.MItMeshPolygon(mesh.getPath())
    while not face.isDone():
        _check(face.getArea() > 1e-8, f"Zero-area polygon {face.index()} on {shape}")
        face.next()
    defects = cmds.polyInfo(shape, nonManifoldEdges=True, nonManifoldVertices=True, laminaFaces=True)
    _check(not defects, f"Mesh defects on {shape}: {defects}")


def _check_scene():
    _check(not cmds.file(query=True, reference=True), "Scene has file references")
    reference_nodes = set(cmds.ls(type="reference") or ()) - {"sharedReferenceNode"}
    _check(not reference_nodes, f"Unexpected reference nodes: {reference_nodes}")
    scene_kinds = {cmds.nodeType(node) for node in cmds.ls(dependencyNodes=True)}
    _check(not (_ASSET_TYPES & scene_kinds), f"Non-native asset nodes: {_ASSET_TYPES & scene_kinds}")

    seen_shapes = set()
    reports = {}
    for lane, (design, x) in _LANES.items():
        group = _group(design)
        _check(cmds.getAttr(f"{group}.translate")[0] == (x, 0.0, 0.0), f"Wrong lane center for {design}")
        _check(cmds.getAttr(f"{group}.nextStage") == _STAGE_COUNT, f"Incomplete stage sequence in {design}")
        panel, _ = _PANEL_EDITS[design]
        part_faces = {"Shell": 182, panel: 86, **_ATTACHMENTS[design]}
        expected_materials = {stage["name"]: stage["material"] for stage in _RECIPE[lane]["stages"]
                              if stage["kind"] == "part"}
        shapes = _shapes(group)
        _check(len(shapes) == len(part_faces), f"Unexpected visible mesh count in {design}: {len(shapes)}")
        signatures, materials, totals = [], [], Counter()
        geometry = []
        found_parts = set()
        for shape in shapes:
            transform = shape.rsplit("|", 2)[1]
            _check(transform.startswith(f"{design}_"), f"Unexpected transform {transform}")
            part = transform[len(design) + 1:]
            _check(part in part_faces and part not in found_parts, f"Unexpected or duplicated part {part} in {design}")
            found_parts.add(part)
            expected_faces = part_faces[part]
            mesh = _mesh(shape)
            topology = _topology(mesh)
            _check(topology["faces"] == expected_faces, f"Wrong face count on {shape}: {topology['faces']}")
            _check_closed(shape, mesh, int(expected_faces == 192))
            history = _trace(shape)
            _check(history == _expected_history(design, part, expected_faces), f"Unexpected history chain on {shape}: {history}")
            for node, kind in history:
                if kind == "polyExtrudeFace":
                    selection = cmds.getAttr(f"{node}.inputComponents") or []
                    _check(len(selection) == 1 and re.fullmatch(r"f\[\d+\]", selection[0]), f"Implicit or invalid face target on {node}: {selection}")
            counts, connectivity = mesh.getVertices()
            coordinates = _coordinates(mesh, x)
            signatures.append((part, list(counts), list(connectivity), coordinates, history))
            geometry.append(_digest((list(counts), list(connectivity), coordinates)))
            material = expected_materials[part]
            materials.append((part, _material(mesh, design, material, _RECIPE[lane]["materials"][material])))
            totals.update(kind for _, kind in history)
            seen_shapes.add(shape)
        bounds = cmds.exactWorldBoundingBox(group)
        height, width = bounds[4] - bounds[1], bounds[3] - bounds[0]
        _check(3.64 <= height <= 3.95 and 1.98 <= width <= 2.38, f"Unexpected size on {design}: H{height} W{width}")
        _check(bounds[5] > .65 and bounds[2] < -.55, f"Backpack front/back depth missing on {design}")
        reports[lane] = {
            "design": design, "meshes": len(seen_shapes.intersection(shapes)), "faces": sum(part_faces.values()),
            "height": round(height, 4), "width": round(width, 4), "signature": _digest(signatures),
            "history_types": dict(totals),
            "material_signature": _digest(materials),
            "geometry_signature": _digest(sorted(geometry)),
        }

    scene_shapes = {shape for shape in cmds.ls(type="mesh", long=True) if not cmds.getAttr(f"{shape}.intermediateObject")}
    _check(scene_shapes == seen_shapes, f"Extra or missing mesh shapes: {scene_shapes ^ seen_shapes}")
    _check(len({report["geometry_signature"] for report in reports.values()}) == len(_LANES), "Repeated geometry signature")
    return reports


def _reopen(scene):
    _check("maya_steps" not in sys.modules, "Reopen must inspect independently of the model module")
    payload = scene.read_bytes()
    _check(payload.startswith(b"//Maya ASCII"), "Expected a native Maya ASCII scene")
    _check(not re.search(rb"(?m)^\s*file\s", payload), "Scene contains a file import/reference directive")
    cmds.file(str(scene), open=True, force=True, loadReferenceDepth="none", executeScriptNodes=False)
    reports = _check_scene()
    for lane, (design, _) in _LANES.items():
        group = _group(design)
        shell, = [shape for shape in _shapes(group) if shape.rsplit("|", 2)[1] == f"{design}_Shell"]
        plug = f"{design}_{_SHELL_EDITS[design][-1]}.localTranslateZ"
        previous = _coordinates(_mesh(shell))
        neighbors = {other: _fingerprint(_group(name)) for other, (name, _) in _LANES.items() if other != lane}
        original = cmds.getAttr(plug)
        trial = original + .037
        try:
            cmds.setAttr(plug, trial)
            _check(isclose(cmds.getAttr(plug), trial, abs_tol=1e-8), f"Reopened history plug rejected a live edit: {plug}")
            _check(_coordinates(_mesh(shell)) != previous, f"Reopened history did not propagate: {plug}")
            _check(all(_fingerprint(_group(_LANES[other][0])) == sig for other, sig in neighbors.items()), f"Reopened edit leaked lanes: {plug}")
        finally:
            cmds.setAttr(plug, original)
        _check(_coordinates(_mesh(shell)) == previous, f"Failed to restore the reopened edit: {plug}")
        reports[lane]["verified_live_plug"] = plug
    _check(scene.read_bytes() == payload, "Independent verification modified the saved scene")
    return {"lanes": reports, "scene_sha256": sha256(payload).hexdigest(), "file_directives": 0}
