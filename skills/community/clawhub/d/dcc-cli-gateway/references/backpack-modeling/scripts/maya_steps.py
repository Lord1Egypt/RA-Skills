"""Native Maya 2026 backpack construction for a gesture controller.

STAGES[lane][index] is the display label. Lanes A, B, C run left to right.
Call begin in stage order within each lane on Maya's main thread.
An op exposes components for the controller's selection union. sample(t)
sets absolute, normalized progress and returns point(), the live world-space
tuple. finish() reads the committed state and releases the lane. Send
sample(1.0) before finish() to build to the design dimensions. The primary
live readback is op.plug and op.value. op.values includes every driven plug.
"""

from contextlib import contextmanager
from dataclasses import dataclass
from math import isfinite
from time import perf_counter_ns

from maya import cmds
from maya.api import OpenMaya as om


@dataclass(frozen=True)
class _Part:
    label: str
    name: str
    at: tuple
    size: tuple
    material: str = "shell"
    bevel: float = 0.0
    rotate: tuple = (0, 0, 0)
    primitive: str = "cube"
    axis: tuple = (0, 1, 0)
    scale: tuple = (1, 1, 1)


@dataclass(frozen=True)
class _Extrude:
    label: str
    name: str
    part: str
    rise: float
    scale: tuple
    axis: int = 1
    inset: float = 0.0


@dataclass(frozen=True)
class _Bevel:
    label: str
    name: str
    part: str
    width: float


_AEGIS = (
    _Part("Seed the Aegis shell", "Shell", (0, .22, -.06), (1.65, .34, .77)),
    _Extrude("Flare the impact heel", "HeelFlare", "Shell", .21, (1.12, 1.10)),
    _Extrude("Inset the waist above the heel", "WaistInset", "Shell", .33, (.91, .97), inset=.022),
    _Extrude("Raise the armored body", "BodyRise", "Shell", 1.36, (1.16, 1.09)),
    _Extrude("Flare the shoulders", "ShoulderFlare", "Shell", .61, (1.08, .96)),
    _Extrude("Taper the crown", "CrownTaper", "Shell", .45, (.78, .79)),
    _Extrude("Inset the crown seat", "CrownSeat", "Shell", .14, (.95, .99), inset=.025),
    _Bevel("Radius the shell seams", "ShellEdgeRadii", "Shell", .036),
    _Part("Seed the front shield", "Shield", (0, .79, .43), (.80, .32, .25), "armor"),
    _Extrude("Fan out the shield wings", "ShieldWings", "Shield", .91, (1.80, 1.30)),
    _Extrude("Raise the shield to the shoulder line", "ShieldPlate", "Shield", .96, (1.04, .94)),
    _Bevel("Radius the shield perimeter", "ShieldEdgeRadii", "Shield", .067),
    _Part("Fit the heel skid", "HeelSkid", (0, .20, .13), (1.64, .28, 1.14), "rubber", .080),
    _Part("Mold the left hip pod", "HipPod_L", (-.80, .78, .22), (.46, .56, .78), "trim", .106, (0, -10, -13)),
    _Part("Mold the right hip pod", "HipPod_R", (.80, .78, .22), (.46, .56, .78), "trim", .106, (0, 10, 13)),
    _Part("Set the left shield rib", "ShieldRib_L", (-.55, 2.21, .589), (.22, 1.04, .16), "rubber", .058, (0, 0, -16)),
    _Part("Set the right shield rib", "ShieldRib_R", (.55, 2.21, .589), (.22, 1.04, .16), "rubber", .058, (0, 0, 16)),
    _Part("Fit the shield latch", "ShieldLatch", (0, 2.26, .615), (.67, .38, .20), "rubber", .072),
    _Part("Seat the brass latch tongue", "LatchTongue", (0, 2.28, .732), (.38, .135, .08), "trim", .027),
    _Part("Form the crown carry ring", "CarryRing", (0, 3.49, -.03), (.35, .066), "rubber", primitive="torus", axis=(0, 0, 1), scale=(1.27, .79, 1)),
    _Part("Form the right grab loop", "GrabLoop_R", (.99, 1.76, -.10), (.29, .052), "rubber", rotate=(0, 29, 0), primitive="torus", axis=(1, 0, 0), scale=(1, 1.34, .67)),
    _Part("Pad the rear spine", "SpinePad", (0, 1.64, -.49), (.75, 1.96, .27), "rubber", .096),
    _Part("Set the left rear strap", "Harness_L", (-.48, 1.70, -.56), (.26, 2.24, .21), "armor", .077, (0, 0, -8)),
    _Part("Set the right rear strap", "Harness_R", (.48, 1.70, -.56), (.26, 2.24, .21), "armor", .077, (0, 0, 8)),
)

_KESTREL = (
    _Part("Seed the Kestrel shell", "Shell", (0, .175, -.04), (1.23, .25, .86)),
    _Extrude("Open the heel undercut", "HeelUndercut", "Shell", .28, (1.19, 1.13)),
    _Extrude("Expand the lower duct", "LowerDuct", "Shell", .76, (1.16, 1.08)),
    _Extrude("Pull the tall chassis", "TallChassis", "Shell", 1.37, (1.045, .99)),
    _Extrude("Square the upper chamber", "UpperChamber", "Shell", .55, (.98, 1.035)),
    _Extrude("Draw in the roller mount", "RollerMount", "Shell", .22, (.88, .96), inset=.018),
    _Extrude("Inset the carry seat", "CarrySeat", "Shell", .10, (1.0, .99), inset=.022),
    _Bevel("Radius the chassis seams", "ShellEdgeRadii", "Shell", .028),
    _Part("Seed the vertical keel", "Keel", (0, 1.76, .479), (.74, 2.36, .19), "armor"),
    _Extrude("Broaden the keel lip", "KeelLip", "Keel", .069, (1.13, 1.01), axis=2),
    _Extrude("Inset and raise the keel face", "KeelFace", "Keel", .14, (.81, .94), axis=2, inset=.021),
    _Bevel("Break the keel perimeter edges", "KeelEdgeRadii", "Keel", .031),
    _Part("Fit the lower front armor shoe", "KeelShoe", (0, .44, .39), (1.26, .34, .49), "rubber", .074),
    _Part("Install the left exoframe rail", "ExoRail_L", (-.845, 1.64, .34), (.26, 2.40, .48), "rubber", .077, (0, 0, 4)),
    _Part("Install the right exoframe rail", "ExoRail_R", (.845, 1.64, .34), (.26, 2.40, .48), "rubber", .077, (0, 0, -4)),
    _Part("Fit the left rail head", "RailHead_L", (-.77, 2.67, .40), (.42, .55, .51), "trim", .093, (0, 0, 4)),
    _Part("Fit the right rail head", "RailHead_R", (.77, 2.67, .40), (.42, .55, .51), "trim", .093, (0, 0, -4)),
    _Part("Form the transverse crown roller", "CrownRoller", (0, 3.22, .443), (.207, 1.67), "rubber", .025, primitive="cylinder", axis=(1, 0, 0)),
    _Part("Fit the crown roller cuff", "RollerCuff", (0, 3.22, .443), (.229, .64), "trim", .016, primitive="cylinder", axis=(1, 0, 0)),
    _Part("Form the narrow carry ring", "CarryRing", (0, 3.55, -.15), (.29, .061), "rubber", primitive="torus", axis=(0, 0, 1), scale=(.91, .79, 1)),
    _Part("Fit the transverse keel lock", "KeelLock", (0, 1.29, .738), (.85, .19, .16), "trim", .053),
    _Part("Fit the rear isolator", "RearIsolator", (0, 1.83, -.59), (.56, 2.18, .20), "rubber", .075),
    _Part("Set the left rear suspension rail", "Suspension_L", (-.43, 1.75, -.58), (.245, 2.48, .26), "armor", .077, (0, 0, 4)),
    _Part("Set the right rear suspension rail", "Suspension_R", (.43, 1.75, -.58), (.245, 2.48, .26), "armor", .077, (0, 0, -4)),
)

_NOMAD = (
    _Part("Seed the Nomad shell", "Shell", (0, .22, -.04), (1.81, .34, .79)),
    _Extrude("Flare the wide boot", "BootFlare", "Shell", .25, (1.12, 1.16)),
    _Extrude("Form the deep cargo belly", "CargoBelly", "Shell", .59, (.99, 1.07)),
    _Extrude("Draw in the upper cargo walls", "CargoWalls", "Shell", 1.17, (.89, .98)),
    _Extrude("Slope the shoulder deck", "ShoulderDeck", "Shell", .57, (.92, .90)),
    _Extrude("Taper the compact collar", "CollarTaper", "Shell", .32, (.72, .90)),
    _Extrude("Inset the short crown", "CrownInset", "Shell", .13, (.97, .99), inset=.024),
    _Bevel("Radius the cargo shell seams", "ShellEdgeRadii", "Shell", .050),
    _Part("Seat the offset cargo cassette", "Cassette", (-.29, 1.08, .51), (1.19, 1.26, .25), "armor", rotate=(0, 0, -9)),
    _Extrude("Form the cassette gasket lip", "CassetteGasket", "Cassette", .074, (1.09, 1.045), axis=2),
    _Extrude("Recess the inset cassette lid", "CassetteLid", "Cassette", -.041, (.84, .79), axis=2, inset=.024),
    _Bevel("Radius the cassette lid corners", "CassetteEdgeRadii", "Cassette", .033),
    _Part("Fit the low cargo skid", "CargoSkid", (0, .17, .125), (1.79, .23, 1.09), "rubber", .067),
    _Part("Form the right utility canister", "UtilityCanister_R", (.79, 1.46, .42), (.275, 1.49), "rubber", .048, primitive="cylinder", rotate=(0, 0, 8)),
    _Extrude("Draw the canister neck", "CanisterNeck", "UtilityCanister_R", .23, (.72, .72), inset=.013),
    _Part("Fit the canister locking collar", "CanisterCollar_R", (.685, 2.18, .42), (.298, .20), "trim", .025, primitive="cylinder", rotate=(0, 0, 8)),
    _Part("Fit the diagonal loading hatch", "LoadingHatch", (-.16, 2.29, .429), (1.34, .67, .23), "armor", .10, (0, 0, 14)),
    _Part("Fit the hatch retaining band", "HatchBand", (-.13, 2.30, .551), (1.17, .111, .10), "trim", .030, (0, 0, 14)),
    _Part("Seat the cassette latch", "CassetteLatch", (-.36, 1.16, .704), (.47, .27, .124), "rubber", .050, (0, 0, -9)),
    _Part("Form the wide cargo handle", "CarryRing", (-.08, 3.44, -.09), (.34, .063), "rubber", primitive="torus", axis=(0, 0, 1), scale=(1.26, .81, 1)),
    _Part("Form the left recovery loop", "RecoveryLoop_L", (-1.0, 1.60, .02), (.26, .050), "trim", rotate=(0, -42, 0), primitive="torus", axis=(1, 0, 0), scale=(1, 1.31, .72)),
    _Part("Fit the rear cargo crossbar", "RearCrossbar", (0, 2.03, -.47), (1.46, .57, .34), "armor", .105),
    _Part("Set the left rear load strap", "LoadStrap_L", (-.51, 1.46, -.56), (.24, 2.10, .22), "rubber", .076, (0, 0, 10)),
    _Part("Set the right rear load strap", "LoadStrap_R", (.51, 1.46, -.56), (.24, 2.10, .22), "rubber", .076, (0, 0, -10)),
)

_RECIPES = (_AEGIS, _KESTREL, _NOMAD)
_LANES = ("A", "B", "C")
STAGES = {lane: tuple(stage.label for stage in recipe) for lane, recipe in zip(_LANES, _RECIPES)}
_DESIGNS = ("Aegis", "Kestrel", "Nomad")
_CENTERS = (-3.8, 0.0, 3.8)
_PALETTES = (
    {"shell": (.39, .105, .026), "armor": (.70, .223, .052), "rubber": (.054, .044, .039), "trim": (.90, .49, .111)},
    {"shell": (.033, .248, .273), "armor": (.107, .458, .50), "rubber": (.043, .063, .080), "trim": (.41, .72, .68)},
    {"shell": (.266, .173, .397), "armor": (.46, .343, .57), "rubber": (.092, .066, .115), "trim": (.69, .70, .23)},
)
_active = {}


def _shape(transform):
    return cmds.listRelatives(transform, shapes=True, noIntermediate=True, fullPath=True)[0]


def _mesh(shape):
    selection = om.MSelectionList()
    selection.add(shape)
    return om.MFnMesh(selection.getDagPath(0))


def _topology(shape):
    mesh = _mesh(shape)
    return {"vertices": mesh.numVertices, "edges": mesh.numEdges, "faces": mesh.numPolygons}


def _cap(shape, axis):
    mesh = _mesh(shape)
    faces = om.MItMeshPolygon(mesh.getPath())
    best = None
    while not faces.isDone():
        # Object space keeps the positive cap identifiable on pitched parts.
        normal = faces.getNormal(om.MSpace.kObject)
        if normal[axis] > .999:
            candidate = (faces.center(om.MSpace.kObject)[axis], faces.getArea(), faces.index())
            if best is None or candidate > best:
                best = candidate
        faces.next()
    if best is None:
        raise RuntimeError(f"No positive cap along axis {axis} on {shape}")
    return best[2]


def _shade(shape, lane, material):
    name = f"{_DESIGNS[lane]}_{material}"
    group = name + "SG"
    if not cmds.objExists(group):
        shader = cmds.createNode("blinn", name=name, skipSelect=True)
        group = cmds.sets(name=group, renderable=True, noSurfaceShader=True, empty=True)
        cmds.connectAttr(f"{shader}.outColor", f"{group}.surfaceShader")
        cmds.setAttr(f"{shader}.color", *_PALETTES[lane][material], type="double3")
        cmds.setAttr(f"{shader}.eccentricity", .38 if material == "rubber" else .24)
        cmds.setAttr(f"{shader}.specularRollOff", .15 if material == "rubber" else .49)
        cmds.setAttr(f"{shader}.reflectivity", 0)
    cmds.sets(shape, edit=True, forceElement=group)


def _bevel(components, name, width):
    node, = cmds.polyBevel3(
        components, constructionHistory=True, offset=width, offsetAsFraction=False,
        autoFit=False, segments=2, smoothingAngle=32,
    )
    return cmds.rename(node, name)


def _cylinder_rims(shape, axis):
    edges = om.MItMeshEdge(_mesh(shape).getPath())
    rims = []
    while not edges.isDone():
        if abs(edges.point(0)[axis] - edges.point(1)[axis]) < 1e-5:
            rims.append(f"{shape}.e[{edges.index()}]")
        edges.next()
    return rims


def _part(lane, group, stage):
    name = f"{_DESIGNS[lane]}_{stage.name}"
    generator = name + "_Primitive"
    if stage.primitive == "cube":
        width, height, depth = stage.size
        transform, node = cmds.polyCube(name=name, width=width, height=height, depth=depth, constructionHistory=True)
        drives = (("width", width * .75, width), ("depth", depth * .82, depth))
    elif stage.primitive == "cylinder":
        radius, height = stage.size
        transform, node = cmds.polyCylinder(
            name=name, radius=radius, height=height, axis=stage.axis,
            subdivisionsX=16, subdivisionsCaps=0, constructionHistory=True,
        )
        drives = (("height", height * .78, height),)
    else:
        radius, tube = stage.size
        transform, node = cmds.polyTorus(
            name=name, radius=radius, sectionRadius=tube, axis=stage.axis,
            subdivisionsX=24, subdivisionsY=8, constructionHistory=True,
        )
        drives = (("radius", radius * .74, radius),)

    node = cmds.rename(node, generator)
    # The primitives are born at identity, so local placement is explicit.
    transform, = cmds.parent(transform, group, relative=True)
    transform = f"{group}|{transform.rsplit('|', 1)[-1]}"
    cmds.setAttr(f"{transform}.translate", *stage.at, type="double3")
    cmds.setAttr(f"{transform}.rotate", *stage.rotate, type="double3")
    cmds.setAttr(f"{transform}.scale", *stage.scale, type="double3")
    shape = _shape(transform)
    _shade(shape, lane, stage.material)
    if stage.bevel:
        components = f"{shape}.e[*]"
        if stage.primitive == "cylinder":
            components = _cylinder_rims(shape, stage.axis.index(1))
        _bevel(components, name + "_EdgeRadii", stage.bevel)
    shape = _shape(transform)
    face = _cap(shape, 2) if stage.name in {"Shell", "Shield", "Keel", "Cassette"} else None
    components = (f"{shape}.f[{face}]",) if face is not None else (transform,)
    return shape, components, node, drives, face


def _edit(shape, stage, name):
    if isinstance(stage, _Bevel):
        components = (f"{shape}.e[*]",)
        node = _bevel(components, name, stage.width * .29)
        return components, node, (("offset", stage.width * .29, stage.width),), None

    cap = _cap(shape, stage.axis)
    components = (f"{shape}.f[{cap}]",)
    node, = cmds.polyExtrudeFacet(components, constructionHistory=True, keepFacesTogether=True)
    node = cmds.rename(node, name)
    drives = [("localTranslateZ", stage.rise * .22, stage.rise)]
    # A recess must enter a smaller footprint from the very first sample.
    initial_inset = .40 if stage.rise < 0 else 0.0
    for attr, target in zip(("localScaleX", "localScaleY"), stage.scale):
        if target != 1:
            drives.append((attr, 1.0 + (target - 1.0) * initial_inset, target))
    if stage.inset:
        drives.append(("offset", stage.inset * initial_inset, stage.inset))
    return components, node, tuple(drives), cap


class Operation:
    """One active native modeling gesture. All DAG paths are absolute."""

    def __init__(self, lane, index, group, shape, components, history, drives, before, face):
        self.lane = lane
        self.index = index
        self.shape = shape
        self.components = components
        self.history = history
        self.plug = f"{history}.{drives[0][0]}"
        self._group = group
        self._drives = drives
        self._before = before
        self._face = face
        self._progress = 0.0
        self._evidence = None
        self.sample_point = None
        self._sample_values = None

    @property
    def value(self):
        """Read the primary driven plug directly from Maya."""
        return cmds.getAttr(self.plug)

    @property
    def values(self):
        """Read every driven attribute directly from Maya."""
        values = {attr: cmds.getAttr(f"{self.history}.{attr}") for attr, _, _ in self._drives}
        self._sample_values = dict(values)
        return values

    def sample(self, t, *, timing=None):
        """Drive the live plugs at absolute progress t in [0, 1]."""
        if self._evidence is not None or _active.get(self.lane) is not self:
            raise RuntimeError("This gesture is no longer active")
        t = float(t)
        if not isfinite(t) or not 0 <= t <= 1:
            raise ValueError("Gesture progress must be finite and between 0 and 1")
        start_ns = perf_counter_ns()
        self._sample_values = None
        for attr, start, end in self._drives:
            cmds.setAttr(f"{self.history}.{attr}", start + (end - start) * t)
        self._progress = t
        mutated_ns = perf_counter_ns()
        self.sample_point = self.point()
        if timing is not None:
            timing["mutation_ns"] = mutated_ns - start_ns
            timing["point_query_ns"] = perf_counter_ns() - mutated_ns
        return self.sample_point

    def point(self):
        """Return the current component centroid as a world-space XYZ tuple."""
        mesh = _mesh(self.shape)
        if self._face is not None:
            faces = om.MItMeshPolygon(mesh.getPath())
            faces.setIndex(self._face)
            center = faces.center(om.MSpace.kWorld)
            return center.x, center.y, center.z
        vertices = mesh.getPoints(om.MSpace.kWorld)
        return tuple(sum(vertex[axis] for vertex in vertices) / len(vertices) for axis in range(3))

    def finish(self, *, reuse_sample=False):
        """Release the lane and report one consistent state of the committed mesh."""
        if self._evidence is None:
            if _active.get(self.lane) is not self:
                raise RuntimeError("This gesture is no longer active")
            if reuse_sample and (self._sample_values is None or self.sample_point is None):
                raise RuntimeError("The final sample must have live native readback before commit")
            # A caller may have edited the scene after sampling. Read the point,
            # plug values and topology together so the receipt describes the mesh
            # that is actually committed. The compatibility flag still requires
            # a live native readback at the final sample.
            values = self.values
            point = self.point()
            evidence = {
                "lane": self.lane, "index": self.index, "label": STAGES[self.lane][self.index],
                "shape": self.shape, "components": self.components, "history": self.history,
                "before": self._before, "after": _topology(self.shape),
                "plug": self.plug, "value": values[self.plug.rsplit(".", 1)[1]], "values": values,
                "point": point, "progress": self._progress,
            }
            cmds.setAttr(f"{self._group}.nextStage", self.index + 1)
            self._evidence = evidence
            del _active[self.lane]
        return self._evidence


@contextmanager
def _stage_transaction():
    """Roll back native stage creation and its initial sample as one undo chunk."""
    undo_enabled = cmds.undoInfo(query=True, state=True)
    nodes_before = set(cmds.ls(uuid=True))
    if not undo_enabled:
        cmds.undoInfo(stateWithoutFlush=True)
    try:
        cmds.undoInfo(openChunk=True, chunkName="Backpack initial sample")
        failed = False
        try:
            yield
        except BaseException:
            failed = True
            raise
        finally:
            cmds.undoInfo(closeChunk=True)
            # Every stage creates a primitive or a history node. An exception
            # before any node was created must preserve the caller's undo item.
            if failed and set(cmds.ls(uuid=True)) != nodes_before:
                cmds.undo()
    finally:
        if not undo_enabled:
            cmds.undoInfo(stateWithoutFlush=False)


def begin(lane, index, *, timing=None):
    """Start the next stage in a lane without changing the active selection."""
    if type(lane) is int and 0 <= lane < len(_LANES):
        lane = _LANES[lane]
    if lane not in _LANES:
        raise IndexError("Lane must be A, B or C")
    if type(index) is not int or not 0 <= index < len(STAGES[lane]):
        raise IndexError(f"Invalid stage index for lane {lane}")

    lane_index = _LANES.index(lane)
    design = _DESIGNS[lane_index]
    group = f"|{design}_Backpack"
    if lane in _active:
        if cmds.objExists(_active[lane].shape):
            raise RuntimeError(f"Lane {lane} already has an active gesture")
        del _active[lane]
    expected = cmds.getAttr(f"{group}.nextStage") if cmds.objExists(group) else 0
    if index != expected:
        raise ValueError(f"Lane {lane} expects stage {expected}, got {index}")

    selection = om.MGlobal.getActiveSelectionList()
    try:
        with _stage_transaction():
            if index == 0:
                cmds.group(empty=True, world=True, name=group[1:])
                cmds.setAttr(f"{group}.translateX", _CENTERS[lane_index])
                cmds.addAttr(group, longName="nextStage", attributeType="long", hidden=True)
            stage = _RECIPES[lane_index][index]
            if isinstance(stage, _Part):
                before = {"vertices": 0, "edges": 0, "faces": 0}
                shape, components, history, drives, face = _part(lane_index, group, stage)
            else:
                transform = f"{group}|{design}_{stage.part}"
                shape = _shape(transform)
                before = _topology(shape)
                components, history, drives, face = _edit(shape, stage, f"{design}_{stage.name}")
                shape = _shape(transform)
            op = Operation(lane, index, group, shape, components, history, drives, before, face)
            _active[lane] = op
            op.sample(0.0, timing=timing)
            return op
    except BaseException:
        _active.pop(lane, None)
        raise
    finally:
        if om.MGlobal.getActiveSelectionList().getSelectionStrings() != selection.getSelectionStrings():
            om.MGlobal.setActiveSelectionList(selection)
