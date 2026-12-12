"""Inspect Blender objects, evaluated geometry, materials and assignments."""

import hashlib

import bpy


EXPECTED_GROUPS = {
    "Alpine": (75, 25607),
    "Transit": (78, 25901),
    "Expedition": (77, 26327),
}
MATERIAL_LABELS = (
    "Anodized metal", "Ballistic nylon", "Deep petrol", "Graphite",
    "Petrol enamel", "Seam", "Signal orange",
)
REQUIRED_MODIFIERS = ("BEVEL", "WEIGHTED_NORMAL")


def add_hash(hasher, value):
    hasher.update(repr(value).encode("utf-8"))


def digest(value):
    return hashlib.sha256(repr(value).encode("utf-8")).hexdigest()


def quantize(vector, scale=10000):
    return tuple(round(value * scale) for value in vector)


def material_properties(material):
    if material.node_tree is None:
        raise ValueError("missing_material_nodes")
    tree = material.node_tree
    shaders = [node for node in tree.nodes if node.type == "BSDF_PRINCIPLED"]
    outputs = [node for node in tree.nodes if node.type == "OUTPUT_MATERIAL"]
    if len(tree.nodes) != 2 or len(shaders) != 1 or len(outputs) != 1:
        raise ValueError("unexpected_material_nodes")
    shader, output = shaders[0], outputs[0]
    links = list(tree.links)
    if (len(links) != 1 or links[0].from_socket != shader.outputs["BSDF"]
            or links[0].to_socket != output.inputs["Surface"]
            or not links[0].is_valid or links[0].is_muted):
        raise ValueError("unexpected_material_links")
    if (quantize(shader.inputs["Base Color"].default_value, 1000000)
            != quantize(material.diffuse_color, 1000000)):
        raise ValueError("inconsistent_material_properties")
    for socket, attribute in (("Metallic", "metallic"), ("Roughness", "roughness")):
        if (round(shader.inputs[socket].default_value * 1000000)
                != round(getattr(material, attribute) * 1000000)):
            raise ValueError("inconsistent_material_properties")
    properties = [
        ("metallic", round(material.metallic * 1000000)),
        ("roughness", round(material.roughness * 1000000)),
    ]
    for socket in shader.inputs:
        if not hasattr(socket, "default_value"):
            continue
        value = socket.default_value
        if isinstance(value, float):
            value = round(value * 1000000)
        elif not isinstance(value, (bool, int, str)):
            value = quantize(value, 1000000)
        properties.append((socket.identifier, value))
    return (quantize(material.diffuse_color, 1000000), tuple(properties))


def native_modifier_stack(obj):
    modifiers = tuple(obj.modifiers)
    if len(modifiers) != len(REQUIRED_MODIFIERS):
        raise ValueError("missing_native_modifier")
    bevel, normals = modifiers
    if (tuple(modifier.type for modifier in modifiers) != REQUIRED_MODIFIERS
            or bevel.name != "Machined edge" or normals.name != "Face normals"
            or bevel.width <= 0 or bevel.segments != 3 or not bevel.harden_normals
            or not bevel.show_viewport or not bevel.show_render
            or not normals.show_viewport or not normals.show_render):
        raise ValueError("unexpected_native_modifier")
    return (
        (bevel.name, bevel.type, round(bevel.width * 1000000), bevel.segments,
         bevel.harden_normals, bevel.affect, bevel.limit_method,
         round(bevel.angle_limit * 1000000), bevel.offset_type,
         bevel.show_viewport, bevel.show_render),
        (normals.name, normals.type, normals.mode, normals.weight,
         round(normals.thresh * 1000000), normals.keep_sharp, normals.use_face_influence,
         normals.show_viewport, normals.show_render),
    )


def part_fingerprints(obj, depsgraph):
    if obj.type == "MESH":
        stack = native_modifier_stack(obj)
    elif obj.type == "CURVE":
        if obj.modifiers:
            raise ValueError("unexpected_curve_modifier")
        stack = ()
    else:
        raise ValueError("unexpected_part_type")
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    if mesh is None:
        raise ValueError("missing_evaluated_mesh")
    try:
        if not mesh.vertices or not mesh.polygons:
            raise ValueError("empty_evaluated_mesh")
        base_slots = [slot.name for slot in obj.data.materials if slot is not None]
        materials = list(mesh.materials)
        if (not materials or any(material is None for material in materials)
                or len(base_slots) != len(obj.data.materials)):
            raise ValueError("unassigned_material_slot")
        local = hashlib.sha256()
        world = hashlib.sha256()
        legacy = hashlib.sha256()
        assignments = hashlib.sha256()
        for vertex in mesh.vertices:
            local_point = quantize(vertex.co)
            world_point = quantize(evaluated.matrix_world @ vertex.co)
            add_hash(local, local_point)
            add_hash(world, world_point)
            add_hash(legacy, world_point)
        # Include edge-only topology and face shading in the new geometry hash.
        topology = hashlib.sha256()
        for edge in mesh.edges:
            add_hash(topology, (tuple(edge.vertices), edge.use_edge_sharp))
        for face in mesh.polygons:
            vertices = tuple(face.vertices)
            if not 0 <= face.material_index < len(materials):
                raise ValueError("invalid_face_material_index")
            add_hash(topology, (vertices, face.use_smooth))
            add_hash(assignments, materials[face.material_index].name)
            add_hash(legacy, (face.material_index, vertices))
        add_hash(legacy, sorted(base_slots))
        topology_hash = topology.hexdigest()
        world_hash = digest((world.hexdigest(), topology_hash))
        return {
            "faces": len(mesh.polygons),
            "vertices": len(mesh.vertices),
            "local": digest((local.hexdigest(), topology_hash)),
            "world": world_hash,
            "legacy": legacy.hexdigest(),
            "materials": materials,
            "assignments": digest((world_hash, tuple(m.name for m in materials),
                                   assignments.hexdigest())),
            "native_stack": stack,
        }
    finally:
        evaluated.to_mesh_clear()


def inspect_group(name, scene, depsgraph):
    collection = bpy.data.collections.get(name)
    if collection is None or scene.collection.children.get(name) != collection:
        return {"bag": name, "issues": ["missing_scene_collection"]}
    issues = set()
    parts = [obj for obj in collection.objects if obj.type in {"MESH", "CURVE"}]
    frame = collection.objects.get(name + " frame")
    if frame is None or frame.type != "EMPTY" or frame.parent is not None:
        issues.add("missing_root_frame")
    if len(collection.objects) != len(parts) + 1 or collection.children:
        issues.add("unexpected_collection_contents")
    if any(obj.parent != frame for obj in parts):
        issues.add("incorrect_frame_parent")
    if any(tuple(obj.users_collection) != (collection,) for obj in collection.objects):
        issues.add("nonexclusive_collection_membership")
    rows = []
    material_slots = {}
    for obj in parts:
        if depsgraph.view_layer.objects.get(obj.name) != obj:
            issues.add("part_outside_view_layer")
            continue
        try:
            # Every mesh in this recipe is beveled. Curves use native bevel
            # depth and remain valid without mesh modifiers.
            row = part_fingerprints(obj, depsgraph)
            material_slots.update((m.name, m) for m in row["materials"])
            rows.append(row)
        except ValueError as exc:
            issues.add(exc.args[0])
    expected_parts, expected_faces = EXPECTED_GROUPS[name]
    faces = sum(row["faces"] for row in rows)
    if len(parts) != expected_parts:
        issues.add("unexpected_part_count")
    if faces != expected_faces:
        issues.add("unexpected_evaluated_face_count")
    expected_materials = [f"{name} | {label}" for label in MATERIAL_LABELS]
    if sorted(material_slots) != expected_materials:
        issues.add("unexpected_material_names")
    material_records = []
    for material_name in expected_materials:
        if material_name not in material_slots:
            continue
        try:
            properties = material_properties(material_slots[material_name])
            material_records.append((material_name, properties))
        except ValueError as exc:
            issues.add(exc.args[0])
    return {
        "bag": name,
        "parts": len(parts),
        "faces": faces,
        "vertices": sum(row["vertices"] for row in rows),
        "materials": [name for name, _ in material_records],
        "local_geometry_sha256": digest(sorted(row["local"] for row in rows)),
        "world_geometry_sha256": digest(sorted(row["world"] for row in rows)),
        "materials_sha256": digest((material_records, sorted(r["assignments"] for r in rows))),
        # Same coordinate rounding, polygon tuples, slot names and multiset
        # aggregation as the original check_geometry.py.
        "legacy_sha256": hashlib.sha256(
            "".join(sorted(row["legacy"] for row in rows)).encode("utf-8")
        ).hexdigest(),
        "issues": sorted(issues),
        "native_stack_sha256": digest(sorted(row["native_stack"] for row in rows)),
    }
