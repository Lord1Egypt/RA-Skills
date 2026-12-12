"""Controlled Blender assay of count editability and a continuous sleeve seam."""
import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

import bmesh
import bpy

SIDES = 48
STEP = 0.195
CASES = {"baseline": (False, False), "array": (True, False),
         "weld": (False, True), "combined": (True, True)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def mesh_object(name, vertices, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def sleeve(weld):
    vertices, faces = [], []
    for half, (low, high) in enumerate([(-1.05, 0.0), (0.0, 1.05)]):
        base = len(vertices)
        for radius, z in [(0.52, low), (0.52, high), (0.44, high), (0.44, low)]:
            for i in range(SIDES):
                angle = math.tau * i / SIDES
                vertices.append((radius * math.cos(angle), radius * math.sin(angle), z))
        for layer in range(4):
            if (half, layer) in ((0, 1), (1, 3)):
                continue  # Two open cross-sections meet at the central seam.
            a = base + layer * SIDES
            b = base + ((layer + 1) % 4) * SIDES
            for i in range(SIDES):
                j = (i + 1) % SIDES
                faces.append((a + i, a + j, b + j, b + i))
    obj = mesh_object("Sleeve", vertices, faces)
    if weld:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        seam = [v for v in bm.verts if abs(v.co.z) < 1e-6]
        bmesh.ops.remove_doubles(bm, verts=seam, dist=1e-6)
        bm.to_mesh(obj.data)
        bm.free()
    obj.data.update()
    for f in obj.data.polygons:
        f.use_smooth = abs(f.normal.z) < .5
    return obj


def make_ribs(parametric):
    bpy.ops.mesh.primitive_torus_add(major_segments=SIDES, minor_segments=8,
                                    major_radius=.522, minor_radius=.052,
                                    location=(0, 0, -.74))
    first = bpy.context.object
    first.name = "Rib_01"
    for poly in first.data.polygons:
        poly.use_smooth = True
    if parametric:
        array = first.modifiers.new("Rib count", "ARRAY")
        array.use_relative_offset = False
        array.use_constant_offset = True
        array.constant_offset_displace = (0, 0, STEP)
        array.count = 6
    else:
        for i in range(1, 6):
            other = first.copy()
            other.name = f"Rib_{i + 1:02d}"
            bpy.context.collection.objects.link(other)
            other.location.z += i * STEP


def set_view():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    shade = scene.display.shading
    shade.light = "STUDIO"
    shade.color_type = "SINGLE"
    shade.single_color = (.5, .56, .58)
    shade.show_cavity = True
    shade.cavity_type = "WORLD"
    shade.background_type = "WORLD"
    scene.world = bpy.data.worlds.new("Background")
    scene.world.color = (.065, .075, .085)
    bpy.ops.object.camera_add(location=(3.3, -5.7, 2.5))
    camera = bpy.context.object
    camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.8
    scene.camera = camera
    scene.render.resolution_x = 360
    scene.render.resolution_y = 390
    scene.render.resolution_percentage = 100


def build(output):
    output.mkdir(exist_ok=False)
    for case, (parametric, weld) in CASES.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sleeve(weld)
        make_ribs(parametric)
        set_view()
        path = output / (case + ".blend")
        if path.exists():
            raise FileExistsError(path)
        bpy.ops.wm.save_as_mainfile(filepath=str(path))


def shell_metrics():
    bm = bmesh.new()
    bm.from_mesh(bpy.data.objects["Sleeve"].data)
    bm.normal_update()
    remaining = set(bm.verts)
    islands = 0
    while remaining:
        todo = [remaining.pop()]
        islands += 1
        while todo:
            v = todo.pop()
            for e in v.link_edges:
                other = e.other_vert(v)
                if other in remaining:
                    remaining.remove(other)
                    todo.append(other)
    seam = [e for e in bm.edges if all(abs(v.co.z) < 1e-6 for v in e.verts)]
    angle = max((math.degrees(e.calc_face_angle()) for e in seam if e.is_manifold),
                default=None)
    data = dict(components=islands, boundary_edges=sum(e.is_boundary for e in bm.edges),
                manifold_seam_edges=sum(e.is_manifold for e in seam),
                max_seam_normal_degrees=angle,
                flipped_shared_edges=sum(e.is_manifold and not e.is_contiguous for e in bm.edges))
    bm.free()
    return data


def triangles(prefix):
    deps = bpy.context.evaluated_depsgraph_get()
    result = Counter()
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.name.startswith(prefix):
            continue
        ev = obj.evaluated_get(deps)
        mesh = ev.to_mesh()
        try:
            mesh.calc_loop_triangles()
            pts = [tuple(round(float(c), 5) for c in ev.matrix_world @ v.co) for v in mesh.vertices]
            for tri in mesh.loop_triangles:
                result[tuple(sorted(pts[i] for i in tri.vertices))] += 1
        finally:
            ev.to_mesh_clear()
    return result


def render(output, name):
    bpy.context.scene.render.filepath = str(output / (name + ".png"))
    bpy.ops.render.render(write_still=True)


def verify(output, render_images):
    result = {}
    reference = None
    for case, (parametric, weld) in CASES.items():
        bpy.ops.wm.open_mainfile(filepath=str(output / (case + ".blend")))
        body = shell_metrics()
        require(body["components"] == (1 if weld else 2), f"{case}: wrong sleeve component count")
        require(body["boundary_edges"] == (0 if weld else 4 * SIDES), f"{case}: wrong boundary count")
        require(body["flipped_shared_edges"] == 0, f"{case}: adjacent face winding disagrees")
        if weld:
            require(body["manifold_seam_edges"] == 2 * SIDES, f"{case}: incomplete seam")
            require(body["max_seam_normal_degrees"] < .1, f"{case}: seam normals disagree")
        ribs = triangles("Rib")
        geometry = (triangles("Sleeve"), ribs)
        if reference is None:
            reference = geometry
        require(geometry == reference, f"{case}: initial evaluated triangles differ")
        single = SIDES * 8 * 2
        require(sum(ribs.values()) == single * 6, f"{case}: initial six ribs are incomplete")
        if render_images and case in ("baseline", "combined"):
            render(output, case + "-six")
        knob = bpy.data.objects["Rib_01"].modifiers.get("Rib count")
        require(bool(knob) == parametric, f"{case}: unexpected editable count control")
        after = None
        if parametric:
            knob.count = 9
            bpy.context.view_layer.update()
            edited = triangles("Rib")
            require(sum(edited.values()) == single * 9 and not (ribs - edited),
                    f"{case}: nine-rib edit failed to retain the original six")
            require(triangles("Sleeve") == reference[0], f"{case}: count edit changed the sleeve")
            after = 9
            if render_images and case == "combined":
                render(output, "combined-nine")
        result[case] = dict(shell=body, count_control=parametric, initial_ribs=6,
                            ribs_after_count_edit=after, six_rib_triangles=sum(ribs.values()),
                            same_initial_surface=True)
    (output / "verified.json").write_text(json.dumps(dict(blender=bpy.app.version_string,
            cases=result), indent=2), encoding="utf-8")


if __name__ == "__main__":
    require(bpy.app.background, "Run this comparison in a fresh Blender background process")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("build", "verify"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--render", action="store_true", help="Render comparison images during verification")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.phase == "build":
        build(args.output.resolve())
    else:
        verify(args.output.resolve(strict=True), args.render)

