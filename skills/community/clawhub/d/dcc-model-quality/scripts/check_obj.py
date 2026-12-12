# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=1.24,<3", "shapely>=2.0,<3"]
# ///
"""Inspect a triangulated OBJ exchange snapshot of one unique UV atlas."""

import argparse
import hashlib
import itertools
import json
import math
import sys
from pathlib import Path

try:
    import numpy as np
    import shapely
    from shapely import STRtree
except ImportError as error:
    print(
        f"Audit dependencies unavailable ({error}). Run with uv run --script.",
        file=sys.stderr,
    )
    raise SystemExit(2) from None


UV_COORDINATE_TOLERANCE = 1e-9


def obj_index(value, count):
    index = int(value)
    if index == 0 or not -count <= index <= count:
        raise ValueError("OBJ index outside the defined array")
    return index - 1 if index > 0 else count + index


def union_find_root(parent, item):
    """Return an item's component root while compressing the parent path."""
    while parent[item] != item:
        parent[item] = parent[parent[item]]
        item = parent[item]
    return item


def read_obj(path):
    vertices, uvs, normals, faces, corners, normal_corners, lines = (
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    )
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for number, raw in enumerate(stream, 1):
            digest.update(raw)
            words = raw.partition(b"#")[0].split()
            if not words:
                continue
            kind, *values = words
            try:
                if kind in (b"v", b"vt", b"vn"):
                    width = 2 if kind == b"vt" else 3
                    point = tuple(float(x) for x in values[:width])
                    if len(point) != width or not all(map(math.isfinite, point)):
                        raise ValueError("incomplete or non-finite coordinate")
                    if kind == b"v":
                        vertices.append(point)
                    elif kind == b"vt":
                        uvs.append(point)
                    else:
                        normals.append(point)
                elif kind == b"f":
                    if len(values) != 3:
                        raise ValueError(
                            "export triangles using the DCC's evaluated triangulation"
                        )
                    items = [item.split(b"/") for item in values]
                    faces.append([obj_index(item[0], len(vertices)) for item in items])
                    corners.append(
                        [
                            obj_index(item[1], len(uvs))
                            if len(item) >= 2 and item[1]
                            else -1
                            for item in items
                        ]
                    )
                    normal_corners.append(
                        [
                            obj_index(item[2], len(normals))
                            if len(item) >= 3 and item[2]
                            else -1
                            for item in items
                        ]
                    )
                    lines.append(number)
            except ValueError as error:
                raise ValueError(f"line {number}: {error}") from error
    if not faces:
        raise ValueError("OBJ contains no faces")
    return (
        digest.hexdigest(),
        np.asarray(vertices),
        np.asarray(uvs).reshape(-1, 2),
        np.asarray(normals).reshape(-1, 3),
        np.asarray(faces),
        np.asarray(corners),
        np.asarray(normal_corners),
        np.asarray(lines),
    )


def shell_ids(faces, corners, uvs):
    """Join faces across edges with matching vertices and UV coordinates.

    UV coordinate equality uses an absolute tolerance of
    ``UV_COORDINATE_TOLERANCE``. Distinct ``vt`` indices that contain equal
    coordinates therefore remain one chart, while matching coordinates at
    different geometric vertices remain separate.
    """
    parent = list(range(len(faces)))
    representatives = {}
    canonical = {}

    for face_index, (face, uv_indices) in enumerate(
        zip(faces.tolist(), corners.tolist())
    ):
        for position, (vertex, uv_index) in enumerate(zip(face, uv_indices)):
            coordinate = tuple(uvs[uv_index])
            vertex_representatives = representatives.setdefault(vertex, [])
            canonical_id = None
            for candidate_id, representative in vertex_representatives:
                if all(
                    abs(value - expected) <= UV_COORDINATE_TOLERANCE
                    for value, expected in zip(coordinate, representative)
                ):
                    canonical_id = candidate_id
                    break
            if canonical_id is None:
                canonical_id = len(vertex_representatives)
                vertex_representatives.append((canonical_id, coordinate))
            canonical[face_index, position] = (vertex, canonical_id)

    owners = {}
    for idx, face in enumerate(faces.tolist()):
        loop = [canonical[idx, position] for position in range(len(face))]
        for start, end in itertools.pairwise(loop + loop[:1]):
            key = (start, end) if start < end else (end, start)
            previous = owners.setdefault(key, idx)
            current_root = union_find_root(parent, idx)
            previous_root = union_find_root(parent, previous)
            parent[current_root] = previous_root
    return np.asarray([union_find_root(parent, index) for index in range(len(faces))])


def edge_incidence(faces):
    """Return face owners and each owner's canonical-edge direction."""
    owners = {}
    forward = {}
    for face_index, face in enumerate(faces.tolist()):
        loop = face + face[:1]
        for start, end in itertools.pairwise(loop):
            edge = (start, end) if start < end else (end, start)
            owners.setdefault(edge, []).append(face_index)
            forward.setdefault(edge, []).append(start < end)
    return owners, forward


def nonmanifold_vertex_ids(faces, owners):
    """Return indexed bow-tie vertices and vertices touching non-manifold edges."""
    vertex_faces = {}
    vertex_edges = {}
    for face_index, face in enumerate(faces.tolist()):
        for vertex in face:
            vertex_faces.setdefault(vertex, set()).add(face_index)
        loop = face + face[:1]
        for start, end in itertools.pairwise(loop):
            edge = (start, end) if start < end else (end, start)
            vertex_edges.setdefault(start, set()).add(edge)
            vertex_edges.setdefault(end, set()).add(edge)

    nonmanifold = set()
    for vertex, incident_faces in vertex_faces.items():
        incident_edges = vertex_edges.get(vertex, ())
        if any(len(owners[edge]) > 2 for edge in incident_edges):
            nonmanifold.add(vertex)
            continue

        parent = {face: face for face in incident_faces}

        for edge in incident_edges:
            edge_faces = owners[edge]
            if len(edge_faces) == 2:
                left, right = edge_faces
                left_root = union_find_root(parent, left)
                right_root = union_find_root(parent, right)
                parent[left_root] = right_root
        if len({union_find_root(parent, face) for face in incident_faces}) != 1:
            nonmanifold.add(vertex)
    return nonmanifold


def face_components(faces, owners):
    """Partition faces through edges shared by exactly two indexed faces."""
    parent = list(range(len(faces)))

    for edge_faces in owners.values():
        if len(edge_faces) == 2:
            left, right = edge_faces
            left_root = union_find_root(parent, left)
            right_root = union_find_root(parent, right)
            parent[left_root] = right_root
    components = {}
    for face in range(len(faces)):
        components.setdefault(union_find_root(parent, face), []).append(face)
    return list(components.values())


def component_volume(points):
    """Return translation-invariant signed volume and relative zero tolerance."""
    reference = points[0, 0]
    relative = points - reference
    volume = float(
        np.einsum(
            "ij,ij->i",
            relative[:, 0],
            np.cross(relative[:, 1], relative[:, 2]),
        ).sum()
        / 6.0
    )
    extents = np.ptp(points.reshape(-1, 3), axis=0)
    tolerance = max(float(np.prod(extents)) * 1e-12, np.finfo(float).tiny)
    return volume, tolerance


def normal_evidence(normals, faces, normal_corners, owners):
    """Report exchange corner normals without claiming native hard/soft edges."""
    missing = int(np.count_nonzero(normal_corners < 0))
    evidence = {
        "status": "unavailable",
        "reason": "complete corner normals were not present in the OBJ",
        "complete_corner_normals": bool(len(normals)) and missing == 0,
        "missing_corners": missing,
        "zero_length_normals": 0,
        "split_edges": None,
        "smooth_manifold_edges": None,
        "native_hard_soft_edges": "unavailable",
    }
    if not len(normals) or missing:
        return evidence

    lengths = np.linalg.norm(normals, axis=1)
    zero_length = int(np.count_nonzero(lengths <= 0))
    if zero_length:
        evidence.update(
            status="unavailable",
            reason="exchange normals include zero-length vectors",
            zero_length_normals=zero_length,
        )
        return evidence
    unit_normals = normals / lengths[:, None]
    face_normals = []
    for face, normal_ids in zip(faces.tolist(), normal_corners.tolist()):
        face_normals.append(dict(zip(face, unit_normals[normal_ids])))

    split = 0
    for edge, edge_faces in owners.items():
        if len(edge_faces) != 2:
            continue
        first, second = edge_faces
        endpoint_normals_match = all(
            np.allclose(
                face_normals[first][vertex],
                face_normals[second][vertex],
                atol=1e-5,
                rtol=0,
            )
            for vertex in edge
        )
        split += int(not endpoint_normals_match)
    manifold_edges = sum(len(edge_faces) == 2 for edge_faces in owners.values())
    evidence.update(
        status="complete",
        reason="OBJ corner normals are complete; native hard/soft edge state still requires a host receipt",
        split_edges=split,
        smooth_manifold_edges=manifold_edges - split,
    )
    return evidence


def overlap(polygons, lines, resolution):
    tree = STRtree(polygons)
    count, samples = 0, []
    largest_px2 = 0.0
    for start in range(0, len(polygons), 256):
        a, b = tree.query(polygons[start : start + 256], predicate="intersects")
        a = a + start
        distinct = a < b
        a, b = a[distinct], b[distinct]
        inside = shapely.relate_pattern(polygons[a], polygons[b], "T********")
        a, b = a[inside], b[inside]
        count += len(a)
        if len(a):
            areas = shapely.area(shapely.intersection(polygons[a], polygons[b]))
            largest_px2 = max(largest_px2, float(areas.max()) * resolution**2)
        for left, right in zip(a[: 8 - len(samples)], b[: 8 - len(samples)]):
            samples.append([int(lines[left]), int(lines[right])])
    return count, samples, largest_px2


def percentile95(values, weights):
    if not len(values):
        return None
    order = np.argsort(values)
    cumulative = np.cumsum(weights[order])
    return float(values[order[np.searchsorted(cumulative, cumulative[-1] * 0.95)]])


def inspect(path, resolution, padding, allow_mirrored_uvs=False):
    sha, vertices, uvs, normals, faces, corners, normal_corners, lines = read_obj(path)
    owners, forward = edge_incidence(faces)
    nonmanifold_edges = sum(len(edge_faces) > 2 for edge_faces in owners.values())
    boundary_edges = sum(len(edge_faces) == 1 for edge_faces in owners.values())
    inconsistent_winding = sum(
        len(edge_faces) == 2 and forward[edge][0] == forward[edge][1]
        for edge, edge_faces in owners.items()
    )
    nonmanifold_vertex_set = nonmanifold_vertex_ids(faces, owners)
    nonmanifold_vertices = len(nonmanifold_vertex_set)
    components = face_components(faces, owners)
    component_by_face = np.empty(len(faces), dtype=np.int64)
    component_stats = [
        {
            "boundary_edges": 0,
            "nonmanifold_edges": 0,
            "nonmanifold_vertices": set(),
            "inconsistent_winding_edges": 0,
            "degenerate_faces": 0,
            "closed_manifold": False,
        }
        for _ in components
    ]
    for component_index, component in enumerate(components):
        component_by_face[np.asarray(component)] = component_index
    missing = np.any(corners < 0, axis=1)
    points = vertices[faces]
    a = points[:, 1] - points[:, 0]
    b = points[:, 2] - points[:, 0]
    double_area = np.linalg.norm(np.cross(a, b), axis=1)
    degenerate_3d_faces = int(np.count_nonzero(double_area <= 0))
    for face_index, component_index in enumerate(component_by_face):
        component_stats[component_index]["degenerate_faces"] += int(
            double_area[face_index] <= 0
        )
    for edge, edge_faces in owners.items():
        edge_components = {int(component_by_face[face]) for face in edge_faces}
        if len(edge_faces) == 1:
            component_stats[edge_components.pop()]["boundary_edges"] += 1
        elif len(edge_faces) == 2:
            first, second = edge_faces
            if component_by_face[first] == component_by_face[second] and (
                forward[edge][0] == forward[edge][1]
            ):
                component_stats[component_by_face[first]][
                    "inconsistent_winding_edges"
                ] += 1
        else:
            for component_index in edge_components:
                component_stats[component_index]["nonmanifold_edges"] += 1
    for face_index, face in enumerate(faces.tolist()):
        component_index = component_by_face[face_index]
        for vertex in face:
            if vertex in nonmanifold_vertex_set:
                component_stats[component_index]["nonmanifold_vertices"].add(vertex)

    shell_volumes = []
    for component_index, component in enumerate(components):
        stats = component_stats[component_index]
        stats["closed_manifold"] = not (
            stats["boundary_edges"]
            or stats["nonmanifold_edges"]
            or stats["nonmanifold_vertices"]
            or stats["degenerate_faces"]
        )
        if not stats["closed_manifold"]:
            stats["face_normal_orientation"] = "unavailable_open_or_nonmanifold"
        elif stats["inconsistent_winding_edges"]:
            stats["face_normal_orientation"] = "inconsistent_winding"
        else:
            volume, tolerance = component_volume(points[np.asarray(component)])
            shell_volumes.append(volume)
            if volume < -tolerance:
                stats["face_normal_orientation"] = "inward"
            elif abs(volume) <= tolerance:
                stats["face_normal_orientation"] = "zero_volume"
            else:
                stats["face_normal_orientation"] = "outward"
        stats["nonmanifold_vertices"] = len(stats["nonmanifold_vertices"])

    closed_components = sum(stats["closed_manifold"] for stats in component_stats)
    open_components = sum(stats["boundary_edges"] > 0 for stats in component_stats)
    nonmanifold_components = sum(
        bool(stats["nonmanifold_edges"] or stats["nonmanifold_vertices"])
        for stats in component_stats
    )
    closed_manifold = bool(components) and closed_components == len(components)
    closed_orientation = [
        stats["face_normal_orientation"]
        for stats in component_stats
        if stats["closed_manifold"]
    ]
    if "inconsistent_winding" in closed_orientation:
        normal_orientation = "inconsistent_winding"
    elif "inward" in closed_orientation:
        normal_orientation = "inward"
    elif "zero_volume" in closed_orientation:
        normal_orientation = "zero_volume"
    elif "outward" in closed_orientation:
        normal_orientation = "outward"
    elif nonmanifold_components:
        normal_orientation = "unavailable_nonmanifold_components"
    else:
        normal_orientation = "unavailable_open_components"
    orientation_failures = sum(
        status in {"inward", "zero_volume"} for status in closed_orientation
    )
    valid = ~missing & (double_area > 0)
    tri = uvs[corners[valid]]
    delta = tri[:, 1:] - tri[:, :1]
    signed_area = delta[:, 0, 0] * delta[:, 1, 1] - delta[:, 0, 1] * delta[:, 1, 0]
    mapped = signed_area != 0
    indices = np.flatnonzero(valid)[mapped]
    tri = tri[mapped]
    delta = delta[mapped]
    edge_length = np.linalg.norm(a[indices], axis=1)
    first = delta[:, 0] / edge_length[:, None]
    proj = np.einsum("ij,ij->i", a[indices], b[indices]) / edge_length
    second = (delta[:, 1] - first * proj[:, None]) / (
        double_area[indices] / edge_length
    )[:, None]
    singular = np.linalg.svd(np.stack([first, second], axis=2), compute_uv=False)
    if not np.all(np.isfinite(singular)) or np.any(singular[:, 1] <= 0):
        raise ValueError("surface-to-UV derivative exceeds numeric range")
    polygons = shapely.polygons(tri)
    overlaps, samples, largest_overlap = overlap(polygons, lines[indices], resolution)
    islands = shell_ids(faces[indices], corners[indices], uvs)
    # Tiles are assigned by the triangle interior, allowing exact border contact.
    tile_origins = np.floor(tri.mean(axis=1))
    local = tri - tile_origins[:, None, :]
    crossed = np.any((local < 0) | (local > 1), axis=(1, 2))
    outside = (
        (tile_origins[:, 0] < 0)
        | (tile_origins[:, 0] >= 10)
        | (tile_origins[:, 1] < 0)
        | (tile_origins[:, 1] >= 100)
    )
    margins = (
        np.minimum(local.min(axis=(1, 2)), 1 - local.max(axis=(1, 2))) * resolution
    )
    bad_margin = margins < padding
    shortest_gaps = []
    narrow_gaps = 0
    for tile in np.unique(tile_origins[~crossed & ~outside], axis=0):
        on_tile = np.all(tile_origins == tile, axis=1) & ~crossed & ~outside
        groups = {}
        for index in np.flatnonzero(on_tile):
            groups.setdefault(islands[index], []).append(index)
        shells = np.asarray(
            [shapely.union_all(polygons[group]) for group in groups.values()]
        )
        tree = STRtree(shells)
        _, nearest = tree.query_nearest(shells, exclusive=True, return_distance=True)
        if len(nearest):
            shortest_gaps.append(float(nearest.min()) * resolution)
        left, right = tree.query(
            shells, predicate="dwithin", distance=padding / resolution
        )
        unique = left < right
        gap = shapely.distance(shells[left[unique]], shells[right[unique]]) * resolution
        if len(gap):
            shortest_gaps.append(float(gap.min()))
        narrow_gaps += int(np.count_nonzero(gap < padding))
    normal_report = normal_evidence(normals, faces, normal_corners, owners)
    mirrored_uv_faces = int((signed_area < 0).sum())
    problems = {
        "missing_uv_faces": int(missing.sum()),
        "degenerate_3d_faces": degenerate_3d_faces,
        "nonmanifold_edges": nonmanifold_edges,
        "nonmanifold_vertices": nonmanifold_vertices,
        "inconsistent_winding_edges": inconsistent_winding,
        "inward_or_zero_volume_shells": orientation_failures,
        "zero_area_uv_faces": int((~mapped).sum()),
        "reversed_uv_faces": mirrored_uv_faces,
        "uv_mirrored_faces": mirrored_uv_faces,
        "cross_tile_faces": int(crossed.sum()),
        "invalid_udim_faces": int(outside.sum()),
        "tile_margin_faces": int(bad_margin.sum()),
        "short_chart_gaps": narrow_gaps,
        "uv_overlap_pairs": overlaps,
    }
    geometry_keys = (
        "degenerate_3d_faces",
        "nonmanifold_edges",
        "nonmanifold_vertices",
        "inconsistent_winding_edges",
        "inward_or_zero_volume_shells",
    )
    uv_keys = [
        "missing_uv_faces",
        "zero_area_uv_faces",
        "cross_tile_faces",
        "invalid_udim_faces",
        "tile_margin_faces",
        "short_chart_gaps",
        "uv_overlap_pairs",
    ]
    if not allow_mirrored_uvs:
        uv_keys.append("uv_mirrored_faces")
    geometry_passed = not any(problems[key] for key in geometry_keys)
    uv_passed = not any(problems[key] for key in uv_keys)
    return {
        "scope": (
            "indexed exchange topology, corner normals, and one unique UDIM atlas; "
            "native shading, lighting and triangle intersections require host evidence"
        ),
        "face_winding_contract": {
            "exchange_format": "OBJ",
            "host_conversion": "required before outward orientation acceptance",
            "native_host_point_order": (
                "consistency-only without a host winding and handedness receipt"
            ),
        },
        "sha256": sha,
        "resolution": resolution,
        "padding_pixels": padding,
        "triangles": len(faces),
        "charts": len(set(islands)),
        "boundary_edges": boundary_edges,
        "edges_over_two_faces": nonmanifold_edges,
        "topology": {
            "closed_manifold": closed_manifold,
            "connected_components": len(components),
            "closed_manifold_components": closed_components,
            "open_components": open_components,
            "nonmanifold_components": nonmanifold_components,
            "nonmanifold_edges": nonmanifold_edges,
            "nonmanifold_vertices": nonmanifold_vertices,
            "inconsistent_winding_edges": inconsistent_winding,
        },
        "face_normal_orientation": {
            "status": normal_orientation,
            "shell_signed_volumes": shell_volumes or None,
            "method": "triangle winding and scale-relative signed volume independently per closed indexed component",
        },
        "exchange_corner_normals": normal_report,
        "uv_mirror_policy": "allowed" if allow_mirrored_uvs else "rejected",
        "tangent_space_normal_map": {
            "status": "unavailable",
            "reason": "an OBJ does not carry tangent basis, texture channel convention, or shader bindings",
        },
        "material_shader": {
            "status": "unavailable",
            "reason": "require native shader graph and texture-binding evidence",
        },
        "controlled_lighting": {
            "status": "unavailable",
            "reason": "require a native render receipt with fixed environment, lights, camera, color management, and output",
        },
        "triangle_intersections": {
            "status": "unavailable",
            "reason": "use the native host intersection analysis and retain its receipt",
        },
        "stretch_area_weighted_p95": percentile95(
            singular[:, 0] / singular[:, 1], double_area[indices]
        ),
        "minimum_tile_margin_px": float(margins.min()) if len(margins) else None,
        "minimum_chart_gap_px": min(shortest_gaps, default=None),
        "overlap_obj_lines": samples,
        "largest_pair_overlap_px2": largest_overlap,
        "findings": problems,
        "geometry_passed": geometry_passed,
        "unique_atlas_passed": uv_passed,
        "passed": geometry_passed and uv_passed,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("obj", type=Path)
    parser.add_argument("--resolution", required=True, type=int)
    parser.add_argument("--padding-pixels", required=True, type=float)
    parser.add_argument(
        "--allow-mirrored-uvs",
        action="store_true",
        help="Accept reversed UV orientation only when the material contract documents intentional mirroring",
    )
    args = parser.parse_args()
    if (
        args.resolution < 1
        or not math.isfinite(args.padding_pixels)
        or args.padding_pixels < 0
    ):
        parser.error("use a positive resolution and a finite nonnegative padding")
    try:
        report = inspect(
            args.obj,
            args.resolution,
            args.padding_pixels,
            args.allow_mirrored_uvs,
        )
        print(json.dumps(report, indent=2, allow_nan=False))
    except (
        ValueError,
        OSError,
        np.linalg.LinAlgError,
        shapely.errors.GEOSException,
    ) as error:
        parser.exit(2, f"audit failed: {error}\n")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
