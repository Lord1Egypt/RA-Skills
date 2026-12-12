"""Build the Maya comparison recipes in native 3ds Max through pymxs.

STAGES[lane][index] holds each original stage label. Start with an empty Max
scene and call begin on Max's main thread. A, B and C may each have one active
op. sample(t) and point() return Max world XYZ (X right, Z up, -Y front).
finish() preserves the last sample and returns JSON-serializable evidence.

For primitives and chamfers, value and values read native object/modifier
properties. For Editable Poly cap edits they measure the evaluated displacement
and scale directly from the cap vertices. Indices in components are Max 1-based.
"""

import json
from contextlib import ExitStack
from math import cos, isfinite, radians, sin
from pathlib import Path

from pymxs import runtime as rt

_RECIPE = json.loads(Path(__file__).with_name("recipe.json").read_text(encoding="utf-8"))["lanes"]
STAGES = {lane: tuple(stage["label"] for stage in bag["stages"]) for lane, bag in _RECIPE.items()}
_ACTIVE = {}
_ALL_COMPONENTS = rt.name("all")
_XYZ = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
_AXIS_BASES = {
    (0, 1, 0): _XYZ,
    (0, 0, 1): ((1, 0, 0), (0, 0, 1), (0, -1, 0)),
    (1, 0, 0): ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
}


def _xyz(point):
    return float(point.x), float(point.y), float(point.z)


def _to_max(vector):
    x, y, z = vector
    return x, -z, y


def _rotate_maya(vector, angles):
    x, y, z = vector
    for axis, angle in enumerate(angles):
        if angle:
            c, s = cos(radians(angle)), sin(radians(angle))
            if axis == 0:
                y, z = c * y - s * z, s * y + c * z
            elif axis == 1:
                x, z = c * x + s * z, -s * x + c * z
            else:
                x, y = c * x - s * y, s * x + c * y
    return x, y, z


def _basis(stage):
    sx, sy, sz = stage["scale"]
    scale = sx, sz, sy
    native_basis = _AXIS_BASES[tuple(stage["axis"])]
    result = []
    for row in native_basis:
        x, y, z = (a * b for a, b in zip(row, scale))
        result.append(_to_max(_rotate_maya((x, z, -y), stage["rotate"])))
    return tuple(result)


def _lerp(start, end, t):
    return start + (end - start) * t


def _world(node, position):
    return _xyz(rt.Point3(*position) * node.objectTransform)


def _mesh_centroid(node):
    # snapshotAsMesh evaluates vertices in Max world space. Applying
    # objectTransform again would double-transform this centroid.
    mesh = rt.snapshotAsMesh(node)
    return _center([_xyz(point) for point in rt.meshop.getVerts(mesh, _ALL_COMPONENTS)])


def _topology(node):
    mesh = rt.snapshotAsMesh(node)
    edges = set()
    for face in rt.meshop.getFaces(mesh, _ALL_COMPONENTS):
        a, b, c = map(int, _xyz(face))
        edges.update((min(u, v), max(u, v)) for u, v in ((a, b), (b, c), (c, a)))
    return {"vertices": int(mesh.numverts), "edges": len(edges), "faces": int(mesh.numfaces)}


def _material(root, bag, kind):
    name = f"{bag['name']}_{kind}"
    for child in root.children:
        material = child.material
        if material is not None and str(material.name) == name:
            return material
    channels = [round(channel * 255) for channel in bag["materials"][kind]]
    material = rt.StandardMaterial(name=name, diffuse=rt.Color(*channels))
    material.specularLevel = 15 if kind == "rubber" else 49
    material.glossiness = 24 if kind == "rubber" else 42
    return material


def _chamfer(name, width, rims=False):
    modifier = rt.ChamferMod(name=name)
    modifier.amount = width
    modifier.segments = 2
    modifier.selectionOption = 5  # All edges, including edges outside a cap selection.
    modifier.useMinAngle = True
    modifier.minAngle = 30.0 if rims else .01
    modifier.tension = .48
    modifier.limitEffect = True
    modifier.smooth = True
    modifier.smoothThreshold = 32.0
    return modifier


class _Parameters:
    def __init__(self, target, identifier, channels, point, place=None):
        self.target = target
        self.channels = channels
        self.attribute = channels[0][0]
        self.plug = f"{identifier}.{self.attribute}"
        self.point = point
        self.place = place

    @property
    def values(self):
        return {attribute: float(getattr(self.target, attribute)) for attribute, _, _ in self.channels}

    def sample(self, t):
        for attribute, start, end in self.channels:
            setattr(self.target, attribute, _lerp(start, end, t))
        if self.place is not None:
            self.place()


def _delete_node(node):
    if rt.isValidNode(node):
        rt.delete(node)


def _remove_modifier(node, modifier):
    if modifier in node.modifiers:
        rt.deleteModifier(node, modifier)


def _restore_object(node, base, modifiers):
    if node.baseObject != base or tuple(node.modifiers) != modifiers:
        for modifier in list(node.modifiers):
            rt.deleteModifier(node, modifier)
        node.baseObject = base
        for modifier in reversed(modifiers):
            rt.addModifier(node, modifier)


def _new_part(root, bag, stage, rollback):
    name = f"{bag['name']}_{stage['name']}"
    size = stage["size"]
    kind = stage["primitive"]
    if kind == "cube":
        width, height, depth = size
        node = rt.Box(name=name, width=width, length=depth, height=height)
        channels = (("width", width * .75, width), ("length", depth * .82, depth))
    elif kind == "cylinder":
        radius, height = size
        node = rt.Cylinder(name=name, radius=radius, height=height, sides=16, heightsegs=1, capsegs=1, smooth=True)
        channels = (("height", height * .78, height),)
    else:
        radius, tube = size
        node = rt.Torus(name=name, radius1=radius, radius2=tube, segs=24, sides=8)
        channels = (("radius1", radius * .74, radius),)

    rollback.callback(_delete_node, node)
    node.parent = root
    node.material = _material(root, bag, stage["material"])
    base = node.baseObject
    basis = _basis(stage)
    world_at = list(_to_max(stage["at"]))
    world_at[0] += bag["center_x"]

    def place():
        # Box and Cylinder generators use a bottom pivot in Max.
        pivot = 0.0 if kind == "torus" else float(base.height) * .5
        at = [center - axis * pivot for center, axis in zip(world_at, basis[2])]
        node.transform = rt.matrix3(*(rt.Point3(*row) for row in (*basis, at)))

    history = f"{name}.baseObject ({rt.classOf(base)})"
    if stage["bevel"]:
        rt.addModifier(node, _chamfer(name + "_EdgeRadii", stage["bevel"], rims=kind == "cylinder"))
    def point():
        if stage["name"] in {"Shell", "Shield", "Keel", "Cassette"}:
            return _world(node, (0, -float(base.length) * .5, float(base.height) * .5))
        return _mesh_centroid(node)

    drive = _Parameters(base, name, channels, point, place)
    return node, drive, (name,), history


def _span(points, axis):
    values = [point[axis] for point in points]
    return max(values) - min(values)


def _center(points):
    return tuple(sum(point[i] for point in points) / len(points) for i in range(3))


def _cap(poly, axis, sign):
    flat_faces = []
    for index in range(1, rt.polyop.getNumFaces(poly) + 1):
        if _xyz(rt.polyop.getFaceNormal(poly, index))[axis] * sign > .999:
            coordinate = _xyz(rt.polyop.getFaceCenter(poly, index))[axis] * sign
            flat_faces.append((index, coordinate))
    if not flat_faces:
        raise RuntimeError("The active positive cap could not be found")
    extreme = max(coordinate for _, coordinate in flat_faces)
    return tuple(index for index, coordinate in flat_faces if abs(coordinate - extreme) < 1e-5)


class _CapEdit:
    attribute = "capDisplacement"

    def __init__(self, node, stage):
        self.node = node
        self.stage = stage
        self.axis, self.sign = (2, 1) if stage["axis"] == 1 else (1, -1)
        self.cross = (0, 1) if self.axis == 2 else (0, 2)
        self.initial_inset = .40 if stage["rise"] < 0 else 0.0
        if rt.classOf(node.baseObject) != rt.Editable_Poly or len(node.modifiers):
            rt.convertToPoly(node)
        self.poly = node.baseObject
        self.faces = _cap(self.poly, self.axis, self.sign)
        original = self._points(self._vertices())
        self.origin = _center(original)
        self.spans = tuple(_span(original, dim) for dim in self.cross)
        self.plug = f"{node.name}.polyop.{self.attribute}"
        rt.polyop.setFaceSelection(self.poly, list(self.faces))
        height = stage["rise"] * .22
        if stage["inset"]:
            rt.polyop.bevelFaces(self.poly, list(self.faces), height, -stage["inset"] * self.initial_inset)
        else:
            rt.polyop.extrudeFaces(self.poly, list(self.faces), height)
        self.vertices = self._vertices()

    def _vertices(self):
        return tuple(sorted({int(vertex) for face in self.faces for vertex in rt.polyop.getFaceVerts(self.poly, face)}))

    def _points(self, vertices):
        return [_xyz(point) for point in rt.polyop.getVerts(self.poly, list(vertices))]

    def point(self):
        return _world(self.node, _center(self._points(self.vertices)))

    @property
    def values(self):
        points = self._points(self.vertices)
        actual = _center(points)
        return {
            self.attribute: (actual[self.axis] - self.origin[self.axis]) * self.sign,
            "capScaleX": _span(points, self.cross[0]) / self.spans[0],
            "capScaleY": _span(points, self.cross[1]) / self.spans[1],
        }

    def sample(self, t):
        points = self._points(self.vertices)
        center = _center(points)
        rise = self.stage["rise"]
        offset = self.stage["inset"] * _lerp(self.initial_inset, 1.0, t)
        normal_coordinate = self.origin[self.axis] + self.sign * _lerp(rise * .22, rise, t)
        ratios = []
        for axis, width, final_scale in zip(self.cross, self.spans, self.stage["scale"]):
            scale = _lerp(_lerp(1.0, final_scale, self.initial_inset), final_scale, t)
            target_span = (width - 2.0 * offset) * scale
            ratios.append(target_span / _span(points, axis))
        for vertex, current in zip(self.vertices, points):
            position = list(current)
            position[self.axis] = normal_coordinate
            for axis, ratio in zip(self.cross, ratios):
                position[axis] = self.origin[axis] + (position[axis] - center[axis]) * ratio
            rt.polyop.setVert(self.poly, vertex, rt.Point3(*position))


class Operation:
    def __init__(self, lane, index, root, node, drive, components, history, before, family):
        self.lane = lane
        self.index = index
        self.node = node
        self.shape = str(node.name)
        self.components = components
        self.history = history
        self.family = family
        self.plug = drive.plug
        self._root = root
        self._drive = drive
        self._before = before
        self._progress = 0.0
        self._receipt = None

    @property
    def values(self):
        return self._drive.values

    @property
    def value(self):
        return self.values[self._drive.attribute]

    def point(self):
        return self._drive.point()

    def sample(self, t):
        if _ACTIVE.get(self.lane) is not self:
            raise RuntimeError("This gesture is no longer active")
        t = float(t)
        if not isfinite(t) or not 0 <= t <= 1:
            raise ValueError("Gesture progress must be finite and between 0 and 1")
        self._drive.sample(t)
        self._progress = t
        return self.point()

    def finish(self):
        if self._receipt is None:
            if _ACTIVE.get(self.lane) is not self:
                raise RuntimeError("This gesture is no longer active")
            values = self.values
            receipt = {
                "lane": self.lane, "index": self.index, "label": STAGES[self.lane][self.index],
                "shape": self.shape, "components": self.components, "history": self.history,
                "family": self.family, "topology_units": "evaluated triangles",
                "before": self._before, "after": _topology(self.node), "plug": self.plug,
                "value": values[self._drive.attribute], "values": values,
                "point": self.point(), "progress": self._progress,
            }
            rt.setUserProp(self._root, "nextStage", self.index + 1)
            self._receipt = receipt
            del _ACTIVE[self.lane]
        return self._receipt


def begin(lane, index):
    """Start the next ordered stage in lane A, B or C."""
    if lane not in STAGES or type(index) is not int or not 0 <= index < len(STAGES[lane]):
        raise IndexError("Expected lane A, B or C and a valid stage index")
    if lane in _ACTIVE:
        if rt.isValidNode(_ACTIVE[lane].node):
            raise RuntimeError(f"Lane {lane} already has an active gesture")
        del _ACTIVE[lane]
    bag = _RECIPE[lane]
    design = bag["name"]
    root_name = f"{design}_Backpack"
    root = rt.getNodeByName(root_name, exact=True)
    expected = int(rt.getUserProp(root, "nextStage")) if root is not None else 0
    if index != expected:
        raise ValueError(f"Lane {lane} expects stage {expected}, got {index}")
    with ExitStack() as temporary, ExitStack() as rollback:
        rollback.callback(_ACTIVE.pop, lane, None)
        if root is None:
            root = rt.Point(name=root_name, pos=rt.Point3(bag["center_x"], 0, 0), size=.1,
                            box=False, cross=False, centerMarker=False, axisTripod=False)
            rollback.callback(_delete_node, root)
            rt.setUserProp(root, "nextStage", 0)

        stage = bag["stages"][index]
        kind = stage["kind"]
        if kind == "part":
            before = {"vertices": 0, "edges": 0, "faces": 0}
            node, drive, components, history = _new_part(root, bag, stage, rollback)
            family = "primitive:" + stage["primitive"]
        else:
            node = rt.getNodeByName(f"{design}_{stage['part']}", exact=True)
            if node is None or node.parent != root:
                raise RuntimeError(f"Missing owned part for lane {lane} stage {index}")
            before = _topology(node)
            name = f"{design}_{stage['name']}"
            if kind == "bevel":
                width = stage["width"]
                modifier = _chamfer(name, width * .29)
                rollback.callback(_remove_modifier, node, modifier)
                rt.addModifier(node, modifier)
                drive = _Parameters(modifier, name, (("amount", width * .29, width),), lambda: _mesh_centroid(node))
                components = (f"{node.name}.edges[*]",)
                history, family = name, "modifier:chamfer"
            else:
                # Conversion and the first cap sample must leave the owned
                # primitive, modifier stack and caller's undo state intact.
                working = rt.copy(node)
                temporary.callback(_delete_node, working)
                drive = _CapEdit(working, stage)
                drive.plug = f"{node.name}.polyop.{drive.attribute}"
                components = tuple(f"{node.name}.face[{face}]" for face in drive.faces)
                family = "editable_poly:bevel" if stage["inset"] else "editable_poly:extrude"
                history = str(rt.classOf(drive.poly))
        op = Operation(lane, index, root, node, drive, components, history, before, family)
        _ACTIVE[lane] = op
        op.sample(0.0)
        if kind == "extrude":
            # Preserve the original native references to restore a failed
            # transfer. The source is untouched until the first sample succeeds.
            base, modifiers = node.baseObject, tuple(node.modifiers)
            rollback.callback(_restore_object, node, base, modifiers)
            rt.instanceReplace(node, working)
            drive.node = node
        rollback.pop_all()
        return op
