"""Native topology, materials and editability checks for 3ds Max."""

import json
import sys
from collections import Counter
from hashlib import sha256
from itertools import combinations
from math import isclose, sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECIPE = json.loads((HERE / "recipe.json").read_text(encoding="utf-8"))["lanes"]


def _need(condition, message):
    if not condition:
        raise AssertionError(message)


def _point(point):
    return float(point.x), float(point.y), float(point.z)


def _digest(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _same_geometry(first, second):
    """Match the part multiset despite native float32 translation roundoff."""
    if len(first) != len(second):
        return False
    candidates = []
    for points, faces in first:
        candidates.append([
            index for index, (other_points, other_faces) in enumerate(second)
            if faces == other_faces and len(points) == len(other_points)
            and all(abs(a - b) <= 1e-5 for point, other in zip(points, other_points)
                    for a, b in zip(point, other))
        ])
    matched = {}

    def assign(part, visited):
        for candidate in candidates[part]:
            if candidate in visited:
                continue
            visited.add(candidate)
            if candidate not in matched or assign(matched[candidate], visited):
                matched[candidate] = part
                return True
        return False

    return all(assign(part, set()) for part in range(len(first)))


def _bounds(r, node):
    return tuple(_point(point) for point in r.nodeGetBoundingBox(node, r.matrix3(1)))


def _vertices(r, mesh):
    return [_point(r.getVert(mesh, index)) for index in range(1, mesh.numverts + 1)]


def _triangle_area(a, b, c):
    first = tuple(b[axis] - a[axis] for axis in range(3))
    second = tuple(c[axis] - a[axis] for axis in range(3))
    normal = (
        first[1] * second[2] - first[2] * second[1],
        first[2] * second[0] - first[0] * second[2],
        first[0] * second[1] - first[1] * second[0],
    )
    return .5 * sqrt(sum(component * component for component in normal))


def _expected_parts(bag):
    """Derive the final native base type and live Chamfer stack from the recipe.

    A cap edit converts its part to Editable Poly and bakes any earlier modifiers.
    Later bevel stages remain live on the converted part.
    """
    design = bag["name"]
    primitives = {"cube": "Box", "cylinder": "Cylinder", "torus": "Torus"}
    expected = {}
    for stage in bag["stages"]:
        if stage["kind"] == "part":
            name = stage["name"]
            stack = []
            if stage["bevel"]:
                stack.append((f"{design}_{name}_EdgeRadii", round(float(stage["bevel"]), 6)))
            expected[name] = (primitives[stage["primitive"]], stack)
        elif stage["kind"] == "extrude":
            expected[stage["part"]] = ("Editable_Poly", [])
        else:
            base, stack = expected[stage["part"]]
            stack.append((f"{design}_{stage['name']}", round(float(stage["width"]), 6)))
            expected[stage["part"]] = (base, stack)
    return {name: (base, tuple(stack)) for name, (base, stack) in expected.items()}


def _presentation_handles(r):
    camera = r.getNodeByName("Backpack presentation", exact=True)
    aim = r.getNodeByName("Camera aim", exact=True)
    if camera is None and aim is None:
        return set()
    _need(camera is not None and str(camera.name) == "Backpack presentation" and r.classOf(camera) == r.TargetCamera,
          "Backpack presentation must be the native TargetCamera")
    _need(aim is not None and str(aim.name) == "Camera aim" and r.classOf(aim) == r.TargetObject and camera.target == aim,
          "Camera aim must be the native target of Backpack presentation")
    return {r.getHandleByAnim(node) for node in (camera, aim)}


def _scene_report(r):
    _need(r.xrefs.getXRefFileCount() == 0 and r.objXRefMgr.recordCount == 0, "Scene contains XRefs")
    presentation = _presentation_handles(r)
    objects = [node for node in r.geometry if r.getHandleByAnim(node) not in presentation]
    helpers = [node for node in r.helpers if r.getHandleByAnim(node) not in presentation]
    _need(len(objects) == 41 and len(helpers) == 3, f"Expected 41 parts and three helpers, got {len(objects)}/{len(helpers)}")
    modeled = {r.getHandleByAnim(node) for node in (*objects, *helpers)}
    _need({r.getHandleByAnim(node) for node in r.objects} == modeled | presentation, "Scene has additional nodes outside the three backpacks and presentation pair")
    base_handles = {r.getHandleByAnim(node.baseObject) for node in objects}
    _need(len(base_handles) == len(objects), "Found instanced base geometry")
    reports, normalized = {}, {}
    for lane, bag in RECIPE.items():
        design = bag["name"]
        root = r.getNodeByName(f"{design}_Backpack", exact=True)
        _need(root is not None and r.classOf(root) == r.Point and root.parent is None, f"Invalid root for {lane}")
        _need(_point(root.pos) == (bag["center_x"], 0.0, 0.0) or isclose(float(root.pos.x), bag["center_x"], abs_tol=1e-6), f"Wrong lane center for {lane}")
        _need(abs(root.pos.y) < 1e-6 and abs(root.pos.z) < 1e-6, f"Wrong vertical or depth offset on {lane}")
        _need(int(r.getUserProp(root, "nextStage")) == 24, f"Incomplete stage sequence for {lane}")
        parts = {f"{design}_{stage['name']}": stage for stage in bag["stages"] if stage["kind"] == "part"}
        expected_parts = _expected_parts(bag)
        children = sorted(root.children, key=lambda node: str(node.name))
        _need(set(parts) == {str(node.name) for node in children}, f"Wrong part set for {lane}")
        extents, signatures, geometry, normalized_parts = [], [], [], []
        material_counts, bases, modifiers = Counter(), Counter(), Counter()
        faces_total = 0
        for node in children:
            name = str(node.name)
            stage = parts[name]
            expected_material = f"{design}_{stage['material']}"
            material = node.material
            _need(material is not None and str(material.name) == expected_material, f"Wrong material on {name}")
            expected_rgb = tuple(round(channel * 255) for channel in bag["materials"][stage["material"]])
            rgb = tuple(round(getattr(material.diffuse, component)) for component in "rgb")
            _need(rgb == expected_rgb, f"Wrong diffuse color on {name}: {rgb}")
            material_counts[expected_material] += 1
            base = str(r.classOf(node.baseObject))
            expected_base, expected_stack = expected_parts[stage["name"]]
            _need(base == expected_base, f"Expected native type {expected_base} on {name}, got {base}")
            bases[base] += 1
            stack = tuple((str(mod.name), str(r.classOf(mod)), round(float(mod.amount), 6)) for mod in node.modifiers)
            actual_stack = tuple((modifier, round(amount, 6)) for modifier, _, amount in stack)
            _need(actual_stack == expected_stack, f"Expected modifier stack {expected_stack} on {name}, got {actual_stack}")
            _need(all(kind.casefold() in {"chamfer", "chamfermod"} and amount > 0 for _, kind, amount in stack), f"Unexpected modifier stack on {name}")
            modifiers.update(kind for _, kind, _ in stack)
            mesh = r.snapshotAsMesh(node)
            vertices = _vertices(r, mesh)
            faces = [tuple(int(i) for i in _point(r.getFace(mesh, f))) for f in range(1, mesh.numfaces + 1)]
            incidence = Counter()
            for a, b, c in faces:
                _need(len({a, b, c}) == 3, f"Degenerate face indices on {name}")
                _need(_triangle_area(vertices[a - 1], vertices[b - 1], vertices[c - 1]) > 1e-8,
                      f"Zero-area evaluated face on {name}")
                incidence.update(tuple(sorted(edge)) for edge in ((a, b), (b, c), (c, a)))
            _need(all(count == 2 for count in incidence.values()), f"Open or nonmanifold evaluated mesh on {name}")
            faces_total += len(faces)
            bounds = _bounds(r, node)
            extents.append(bounds)
            signatures.append((name, base, stack, rgb, [[round(x, 5) for x in point] for point in vertices], faces, bounds))
            coordinates = [(round(x - bag["center_x"], 5), round(y, 5), round(z, 5))
                           for x, y, z in vertices]
            geometry.append(_digest((coordinates, faces)))
            normalized_parts.append(([(x - bag["center_x"], y, z) for x, y, z in vertices], faces))
            if stage["name"] in {"Shield", "Keel", "Cassette"}:
                _need(bounds[0][1] < -.55, f"Main front panel faces the wrong direction on {name}")
        low = tuple(min(box[0][i] for box in extents) for i in range(3))
        high = tuple(max(box[1][i] for box in extents) for i in range(3))
        width, depth, height = (b - a for a, b in zip(low, high))
        _need(1.98 < width < 2.53 and 3.57 < height < 4.0 and 1.15 < depth < 1.76, f"Unexpected dimensions on {design}: {(width, depth, height)}")
        _need(.015 < low[2] < .10 and low[1] < -.65 and high[1] > .5, f"Unexpected floor or depth axes on {design}")
        reports[lane] = {
            "design": design, "parts": len(children), "triangles": faces_total,
            "width_depth_height": [round(value, 4) for value in (width, depth, height)],
            "bounds_min_max": [low, high], "materials": dict(material_counts),
            "base_types": dict(bases), "modifiers": dict(modifiers), "signature": _digest(signatures),
            "geometry_signature": _digest(sorted(geometry)),
        }
        normalized[lane] = normalized_parts
    for first, second in combinations(normalized.values(), 2):
        _need(not _same_geometry(first, second), "Repeated geometry signature")
    return reports, bool(presentation)


def _reopen(r, scene):
    _need("max_steps" not in sys.modules and not list(r.objects), "Reopen did not start independently")
    original = sha256(scene.read_bytes()).hexdigest()
    _need(r.loadMaxFile(str(scene), quiet=True), "Max could not reopen the scene")
    reports, presentation = _scene_report(r)
    for lane, bag in RECIPE.items():
        shell = r.getNodeByName(f"{bag['name']}_Shell", exact=True)
        modifier, = shell.modifiers
        value = float(modifier.amount)
        points = _vertices(r, r.snapshotAsMesh(shell))
        try:
            modifier.amount = value * .73
            _need(abs(float(modifier.amount) - value) > 1e-5, f"Chamfer plug did not mutate for {lane}")
            _need(_vertices(r, r.snapshotAsMesh(shell)) != points, f"Saved chamfer no longer drives shell geometry for {lane}")
        finally:
            modifier.amount = value
        _need(_vertices(r, r.snapshotAsMesh(shell)) == points, f"Chamfer undo did not restore {lane}")
        reports[lane]["reopen_live_modifier"] = str(modifier.name)
    _need(original == sha256(scene.read_bytes()).hexdigest(), "Independent verifier wrote to the scene")
    return {"lanes": reports, "presentation_camera": presentation, "scene_sha256": original}
