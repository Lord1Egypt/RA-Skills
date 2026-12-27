#!/usr/bin/env python3
"""Check a 3D-print file before printing: size in millimeters, triangle count and mesh health of an STL or 3MF.

Reports the bounding box, the logo's width (its longest side), the triangle count, the volume, open or non-manifold
edges, inconsistently wound triangles and degenerate triangles, and (for a 3MF) how many parts it holds. A 3MF in
microns, centimeters, inches, feet or meters is converted to millimeters. With --expect-width it confirms the file is
the width chosen in Proofscene's Logo to STL tool (50, 80, 100, 150 or 200 mm).

Python 3.9+ standard library only. Reads local files only.
"""
import argparse
import array
import json
import math
import os
import re
import struct
import sys
import xml.parsers.expat
import zipfile
import zlib

VERSION = "1.0.10"
PRINT_WIDTHS = (50, 80, 100, 150, 200)

# Limits sized for logo prints (a detailed logo is well under 500,000 triangles); a larger file is refused, not guessed.
# Memory: the file is read as a stream and no triangle is kept. The edge check keeps one dictionary entry per distinct
# corner and one 8-byte code per edge, so a mesh at these limits stays under 200 MB (on Windows, Python 3.13, a
# 1,000,000-triangle binary STL peaks at 126 MB resident and a 1,000,000-triangle 3MF at 151 MB; tests/test_stl_memory.py
# checks the budget on Windows, Linux and macOS).
MAX_FILE_BYTES = 128 * 1024 * 1024      # the input file
MAX_MEMBER_BYTES = 96 * 1024 * 1024     # the 3MF model part once unzipped
MAX_ZIP_RATIO = 100                     # unzipped / zipped size, applied to model parts over 1 MiB
RATIO_MIN_BYTES = 1024 * 1024
MAX_ZIP_ENTRIES = 1000                  # files in a 3MF package, read from its directory before anything else
MAX_ZIP_DIRECTORY = 1024 * 1024         # bytes of the package's central directory
MAX_XML_TOKEN = 1024 * 1024             # bytes of one tag or text run in the model part
MAX_TRIANGLES = 1_000_000               # in the file, and again after a 3MF's parts are placed
MAX_VERTICES = 1_000_000
MAX_INSTANCES = 10_000                  # placed objects and components in a 3MF
MAX_COMPONENT_DEPTH = 16
MAX_COORDINATE_MM = 1e9                 # 1,000 km: a coordinate past it is a broken file, not a print
EDGE_CHECK_CORNERS = 1_000_000          # distinct corners the edge check holds; past it the check is skipped

UNIT_MM = {"micron": 0.001, "millimeter": 1.0, "centimeter": 10.0, "inch": 25.4, "foot": 304.8, "meter": 1000.0}

EPILOG = """exit codes:
  0  read and, with --expect-width, the width matches
  1  unexpected error
  2  not a readable STL or 3MF file, a file over the limits below, or a number that is not finite
  3  the width does not match --expect-width
  4  with --strict: the mesh has open or non-manifold edges, flipped or degenerate triangles or no volume, or a health
     check was skipped

limits (a larger file is refused with exit 2):
  file %d MB, unzipped 3MF model %d MB (and at most %dx its zipped size), %d files in a 3MF, %d triangles,
  %d vertices, %d placed objects or components in a 3MF; the open-edge check covers meshes whose triangles meet at
  up to %d distinct corners (any closed mesh within the triangle limit qualifies)

examples:
  python3 stl_info.py logo.stl
  python3 stl_info.py logo.3mf --expect-width 100
""" % (MAX_FILE_BYTES >> 20, MAX_MEMBER_BYTES >> 20, MAX_ZIP_RATIO, MAX_ZIP_ENTRIES, MAX_TRIANGLES, MAX_VERTICES,
       MAX_INSTANCES, EDGE_CHECK_CORNERS)


class MeshError(ValueError):
    pass


class Mesh:
    """The measurements of a mesh, taken one triangle at a time so no triangle is kept: the bounding box, the signed
    volume, degenerate triangles and, for the edge check, a number for each distinct corner (coordinates rounded to
    0.00001 mm, packed as bytes) and one packed 8-byte code per edge in an array."""

    def __init__(self):
        self.count = 0
        self.lo = [math.inf] * 3
        self.hi = [-math.inf] * 3
        self.volume6 = 0.0
        self.degenerate = 0
        self.corners = {}
        self.codes = array.array("q")
        self.skipped = None

    def _corner(self, x, y, z):
        if self.corners is None:
            return None
        key = _PACK3(round(x, 5) + 0.0, round(y, 5) + 0.0, round(z, 5) + 0.0)  # + 0.0 makes -0.0 the same corner as 0.0
        n = self.corners.get(key)
        if n is None:
            n = len(self.corners)
            if n >= EDGE_CHECK_CORNERS:
                self.skipped = "edge check skipped: the triangles meet at more than %d distinct corners" % EDGE_CHECK_CORNERS
                self.corners, self.codes = None, None
                return None
            self.corners[key] = n
        return n

    def add(self, ax, ay, az, bx, by, bz, cx, cy, cz):
        big = MAX_COORDINATE_MM
        if not (-big <= ax <= big and -big <= ay <= big and -big <= az <= big and -big <= bx <= big and
                -big <= by <= big and -big <= bz <= big and -big <= cx <= big and -big <= cy <= big and -big <= cz <= big):
            if not all(isfinite(v) for v in (ax, ay, az, bx, by, bz, cx, cy, cz)):
                raise MeshError("the file holds a coordinate that is not a finite number")
            raise MeshError("the file holds a coordinate larger than %g mm (%g km), not a print" % (big, big / 1e6))
        self.count += 1
        lo, hi = self.lo, self.hi
        lo[0], lo[1], lo[2] = min(lo[0], ax, bx, cx), min(lo[1], ay, by, cy), min(lo[2], az, bz, cz)
        hi[0], hi[1], hi[2] = max(hi[0], ax, bx, cx), max(hi[1], ay, by, cy), max(hi[2], az, bz, cz)
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        px, py, pz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        if px * px + py * py + pz * pz < 1e-18:
            self.degenerate += 1
        self.volume6 += ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx)
        if self.corners is None:
            return
        ka = self._corner(ax, ay, az)
        kb = self._corner(bx, by, bz) if ka is not None else None
        kc = self._corner(cx, cy, cz) if kb is not None else None
        if kc is None:
            return
        codes = self.codes
        for p, q in ((ka, kb), (kb, kc), (kc, ka)):  # an edge's two corners packed in one number, low corner first
            if p < q:
                codes.append((p << _CORNER_BITS | q) << 1)
            elif p > q:
                codes.append((q << _CORNER_BITS | p) << 1 | 1)

    def edges(self):
        """(open, non-manifold, orientation conflicts): the edge codes are dealt into packed slices by their low corner,
        and each slice is sorted on its own, so equal edges sit side by side and no large list is ever built."""
        corners, codes = len(self.corners), self.codes
        self.corners = self.codes = None  # the corner numbers are all that is needed now
        slices = max(1, len(codes) // 100000)
        step = (corners + slices - 1) // slices or 1
        shift = _CORNER_BITS + 1
        dealt = [array.array("q") for _ in range(slices)]
        for code in codes:
            dealt[min((code >> shift) // step, slices - 1)].append(code)
        del codes
        tally = [0, 0, 0]

        def close(count, forward):
            if count == 1:
                tally[0] += 1
            elif count > 2:
                tally[1] += 1
            elif count == 2 and forward != 1:  # both triangles run the edge the same way: one of them is flipped
                tally[2] += 1

        for s in range(slices):
            run, count, forward = -1, 0, 0
            for code in sorted(dealt[s]):
                edge = code >> 1
                if edge != run:
                    close(count, forward)
                    run, count, forward = edge, 0, 0
                count += 1
                forward += not code & 1
            close(count, forward)
            dealt[s] = None
        return tuple(tally)


_PACK3 = struct.Struct("<3d").pack
_CORNER_BITS = 21  # corner numbers stay below 2**21 (EDGE_CHECK_CORNERS is 1,000,000)
isfinite = math.isfinite


def _check_size(path):
    size = os.path.getsize(path)
    if size > MAX_FILE_BYTES:
        raise MeshError("the file is larger than %d bytes" % MAX_FILE_BYTES)
    return size


_VERTEX_RE = re.compile(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)")


def read_stl(path):
    """("binary" or "ascii", Mesh), read as a stream."""
    size = _check_size(path)
    with open(path, "rb") as fh:
        head = fh.read(84)
        if len(head) < 84 and not head.lstrip().lower().startswith(b"solid"):
            raise MeshError("the file is too short to be an STL")
        count = struct.unpack("<I", head[80:84])[0] if len(head) >= 84 else -1
        if count >= 0 and 84 + count * 50 == size:
            if count > MAX_TRIANGLES:
                raise MeshError("more than %d triangles" % MAX_TRIANGLES)
            mesh = Mesh()
            left = count
            while left:
                n = min(left, 4096)
                chunk = fh.read(50 * n)
                if len(chunk) < 50 * n:
                    raise MeshError("the binary STL ends early")
                for v in _STL_RECORD.iter_unpack(chunk):
                    mesh.add(v[3], v[4], v[5], v[6], v[7], v[8], v[9], v[10], v[11])
                left -= n
            return "binary", mesh
    with open(path, "rb") as fh:
        if not fh.read(MAX_XML_TOKEN).lstrip().lower().startswith(b"solid"):
            raise MeshError("not an STL file (neither binary nor ASCII)")
        fh.seek(0)
        mesh, corner, carry = Mesh(), [], b""
        while True:
            chunk = fh.read(1 << 20)
            text = carry + chunk
            done = 0
            for m in _VERTEX_RE.finditer(text):
                if chunk and m.end() >= len(text):
                    break  # the last number may go on in the next piece
                try:
                    corner.extend((float(m.group(1)), float(m.group(2)), float(m.group(3))))
                except ValueError:
                    raise MeshError("the ASCII STL has a vertex that is not a number")
                done = m.end()
                if len(corner) == 9:
                    if mesh.count >= MAX_TRIANGLES:
                        raise MeshError("more than %d triangles" % MAX_TRIANGLES)
                    mesh.add(*corner)
                    corner = []
            if not chunk:
                break
            carry = text[done:]
            at = carry.rfind(b"vertex")
            carry = carry[at:] if at >= 0 else carry[-8:]
            if len(carry) > MAX_XML_TOKEN:
                raise MeshError("the ASCII STL has a line longer than %d bytes" % MAX_XML_TOKEN)
    if not mesh.count or corner:
        raise MeshError("the ASCII STL has no complete triangles")
    return "ascii", mesh


_STL_RECORD = struct.Struct("<12fH")
NS3MF = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
MAX_ELEMENTS = MAX_VERTICES + MAX_TRIANGLES + 2 * MAX_INSTANCES + 10_000  # every XML element in the model part


def _parse_model(stream):
    """Read a 3MF model part in one streaming pass, fed a piece at a time (no tree and no whole part in memory): the
    unit, the objects (vertices and triangle corners in packed arrays, components) and the build items. Refuses a DTD
    or entity declaration in any encoding, caps the number of XML elements and the length of any one tag, so a huge
    or hostile model part cannot exhaust memory."""
    core = NS3MF[1:-1]
    state = {"unit": "millimeter", "depth": 0, "elements": 0, "obj": None, "build": False, "vs": None, "ts": None}
    objects, items = {}, []
    totals = {"vertices": 0, "triangles": 0}

    def refuse(*_):
        raise MeshError("the 3MF model has a DTD or entities")

    def num(attrs, key):
        try:
            v = float(attrs[key])
        except (KeyError, ValueError):
            raise MeshError("a 3MF vertex has a coordinate that is not a number")
        if not math.isfinite(v):
            raise MeshError("a 3MF vertex has a coordinate that is not a finite number")
        return v

    def count(kind):
        # objects, components and build items each stay within the placement limit while the part is read, so
        # resources nothing places cannot pile up before the placement limits apply
        totals[kind] = totals.get(kind, 0) + 1
        if totals[kind] > MAX_INSTANCES:
            raise MeshError("the 3MF model has more than %d %s" % (MAX_INSTANCES, kind))

    def start(name, attrs):
        state["elements"] += 1
        if state["elements"] > MAX_ELEMENTS:
            raise MeshError("the 3MF model has more than %d elements" % MAX_ELEMENTS)
        state["depth"] += 1
        if state["depth"] == 1:
            state["unit"] = attrs.get("unit", "millimeter")
        if not name.startswith(core + "}"):
            return
        local = name[len(core) + 1:]
        if local == "object":
            count("objects")
            state["obj"] = {"id": attrs.get("id"), "components": []}
            state["vs"], state["ts"] = array.array("d"), array.array("i")
        elif local == "vertex" and state["obj"] is not None:
            totals["vertices"] += 1
            if totals["vertices"] > MAX_VERTICES:
                raise MeshError("more than %d vertices" % MAX_VERTICES)
            state["vs"].extend((num(attrs, "x"), num(attrs, "y"), num(attrs, "z")))
        elif local == "triangle" and state["obj"] is not None:
            totals["triangles"] += 1
            if totals["triangles"] > MAX_TRIANGLES:
                raise MeshError("more than %d triangles" % MAX_TRIANGLES)
            try:
                corners = (int(attrs["v1"]), int(attrs["v2"]), int(attrs["v3"]))
            except (KeyError, ValueError):
                raise MeshError("a 3MF triangle has a vertex index that is not a whole number")
            if min(corners) < 0 or max(corners) > MAX_VERTICES:
                raise MeshError("a 3MF triangle points at a vertex the object does not hold")
            state["ts"].extend(corners)
        elif local == "component" and state["obj"] is not None:
            count("components")
            state["obj"]["components"].append((attrs.get("objectid"), _matrix(attrs.get("transform"))))
        elif local == "build":
            state["build"] = True
        elif local == "item" and state["build"]:
            count("build items")
            items.append((attrs.get("objectid"), _matrix(attrs.get("transform"))))

    def end(name):
        state["depth"] -= 1
        if name == core + "}object" and state["obj"] is not None:
            vs, ts, entry = state["vs"], state["ts"], state["obj"]
            if ts and max(ts) >= len(vs) // 3:
                raise MeshError("a 3MF triangle points at a vertex the object does not hold")
            entry["vs"], entry["ts"] = vs, ts
            objects[entry.pop("id")] = entry
            state["obj"] = state["vs"] = state["ts"] = None
        elif name == core + "}build":
            state["build"] = False

    parser = xml.parsers.expat.ParserCreate(namespace_separator="}")
    parser.StartDoctypeDeclHandler = refuse
    parser.EntityDeclHandler = refuse
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    since_tag = 0
    try:
        for piece in stream:  # pieces of at most 1 MiB, so a run inside one piece never passes the cap on its own
            first = piece.find(b">")
            if first >= 0 and since_tag + first > MAX_XML_TOKEN:
                since_tag += first
            else:
                since_tag = len(piece) - piece.rfind(b">") - 1 if first >= 0 else since_tag + len(piece)
            if since_tag > MAX_XML_TOKEN:
                raise MeshError("the 3MF model has a tag or text longer than %d bytes" % MAX_XML_TOKEN)
            parser.Parse(piece, False)
        parser.Parse(b"", True)
    except xml.parsers.expat.ExpatError as e:
        raise MeshError("the 3MF model does not parse: %s" % e)
    return state["unit"], objects, items


def _matrix(text):
    if not text:
        return None
    try:
        m = [float(x) for x in text.split()]
    except ValueError:
        raise MeshError("a 3MF transform has a value that is not a number")
    if len(m) != 12:
        raise MeshError("a 3MF transform must hold 12 numbers")
    if not all(math.isfinite(x) for x in m):
        raise MeshError("a 3MF transform holds a value that is not a finite number")
    return m


def _apply(m, p):
    if not m:
        return p
    x, y, z = p
    return (x * m[0] + y * m[3] + z * m[6] + m[9], x * m[1] + y * m[4] + z * m[7] + m[10], x * m[2] + y * m[5] + z * m[8] + m[11])


def _compose(a, b):
    """The transform that applies a, then b (3MF 3x4 row-vector matrices)."""
    if not a:
        return b
    if not b:
        return a
    out = []
    for r in range(4):
        row = a[r * 3:r * 3 + 3]
        for c in range(3):
            v = row[0] * b[c] + row[1] * b[3 + c] + row[2] * b[6 + c]
            if r == 3:
                v += b[9 + c]
            out.append(v)
    return out


def _zip_directory_ok(path):
    """Read the package's end record before opening it: at most MAX_ZIP_ENTRIES files and a central directory of at
    most MAX_ZIP_DIRECTORY bytes (a ZIP64 end record included), so a package with a huge directory is refused before
    any of it is loaded."""
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        fh.seek(max(0, size - (22 + 65535)))
        tail = fh.read()
        at = tail.rfind(b"PK\x05\x06")  # the record Python's zipfile reads too: the last one, bytes after it allowed
        if at < 0 or at + 22 > len(tail):
            raise MeshError("not a 3MF file (not a ZIP package)")
        entries, directory = struct.unpack("<H", tail[at + 10:at + 12])[0], struct.unpack("<I", tail[at + 12:at + 16])[0]
        if entries == 0xFFFF or directory == 0xFFFFFFFF:
            loc = tail[at - 20:at] if at >= 20 else b""
            if loc[:4] != b"PK\x06\x07":
                raise MeshError("not a 3MF file (a damaged ZIP64 end record)")
            fh.seek(struct.unpack("<Q", loc[8:16])[0])
            rec = fh.read(56)
            if len(rec) < 56 or rec[:4] != b"PK\x06\x06":
                raise MeshError("not a 3MF file (a damaged ZIP64 end record)")
            entries, directory = struct.unpack("<QQ", rec[32:48])
    if entries > MAX_ZIP_ENTRIES:
        raise MeshError("the 3MF package holds more than %d files" % MAX_ZIP_ENTRIES)
    if directory > MAX_ZIP_DIRECTORY:
        raise MeshError("the 3MF package's file list is larger than %d bytes" % MAX_ZIP_DIRECTORY)


def _model_stream(z, name):
    """The model part a piece at a time, refused when it unzips past MAX_MEMBER_BYTES or past MAX_ZIP_RATIO times its
    zipped size (checked on the header's sizes first, then on the bytes actually read)."""
    info = z.getinfo(name)
    if info.file_size > MAX_MEMBER_BYTES:
        raise MeshError("the 3MF model part is larger than %d bytes unzipped" % MAX_MEMBER_BYTES)
    if info.file_size > RATIO_MIN_BYTES and info.file_size > MAX_ZIP_RATIO * max(info.compress_size, 1):
        raise MeshError("the 3MF model part has a compression ratio above %d:1" % MAX_ZIP_RATIO)
    read = 0
    with z.open(info) as fh:
        while True:
            piece = fh.read(1 << 20)
            if not piece:
                return
            read += len(piece)
            if read > MAX_MEMBER_BYTES:
                raise MeshError("the 3MF model part is larger than %d bytes unzipped" % MAX_MEMBER_BYTES)
            if read > RATIO_MIN_BYTES and read > MAX_ZIP_RATIO * max(info.compress_size, 1):
                raise MeshError("the 3MF model part has a compression ratio above %d:1" % MAX_ZIP_RATIO)
            yield piece


def read_3mf(path):
    """(unit, parts, Mesh): the build items placed (components and transforms applied, converted to millimeters),
    measured one triangle at a time."""
    _check_size(path)
    _zip_directory_ok(path)
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        raise MeshError("not a 3MF file (not a ZIP package)")
    with z:
        if len(z.infolist()) > MAX_ZIP_ENTRIES:
            raise MeshError("the 3MF package holds more than %d files" % MAX_ZIP_ENTRIES)
        names = [n for n in z.namelist() if n.lower().endswith(".model")]
        if not names:
            raise MeshError("the 3MF has no 3D model part")
        main = "3D/3dmodel.model" if "3D/3dmodel.model" in names else names[0]
        unit, objects, items = _parse_model(_model_stream(z, main))
    if unit not in UNIT_MM:
        raise MeshError("the 3MF unit %r is not one of %s" % (unit, ", ".join(sorted(UNIT_MM, key=UNIT_MM.get))))
    scale = UNIT_MM[unit]

    # first the plan: every placement in order, with the cycle, depth, instance and triangle limits checked before any
    # triangle is measured
    placements, active = [], []
    totals = {"instances": 0, "triangles": 0}

    def place(oid, m):
        obj = objects.get(oid)
        if obj is None:
            raise MeshError("the 3MF refers to object %s, which it does not hold" % oid)
        if oid in active:
            raise MeshError("the 3MF has a component cycle (object %s contains itself)" % oid)
        if len(active) >= MAX_COMPONENT_DEPTH:
            raise MeshError("the 3MF nests components more than %d deep" % MAX_COMPONENT_DEPTH)
        totals["instances"] += 1
        if totals["instances"] > MAX_INSTANCES:
            raise MeshError("more than %d instances (placed objects and components)" % MAX_INSTANCES)
        if obj["ts"]:
            totals["triangles"] += len(obj["ts"]) // 3
            if totals["triangles"] > MAX_TRIANGLES:
                raise MeshError("more than %d triangles once the parts are placed" % MAX_TRIANGLES)
            placements.append((obj, m))
        active.append(oid)
        for cid, cm in obj["components"]:
            place(cid, _compose(cm, m))
        active.pop()

    if items:
        for oid, m in items:
            place(oid, m)
    else:
        for oid in objects:
            place(oid, None)
    if not placements:
        raise MeshError("the 3MF holds no triangles")

    mesh = Mesh()
    add = mesh.add
    for obj, m in placements:
        vs, ts = obj["vs"], obj["ts"]
        if not m and scale == 1.0:
            for t in range(0, len(ts), 3):
                a, b, c = 3 * ts[t], 3 * ts[t + 1], 3 * ts[t + 2]
                add(vs[a], vs[a + 1], vs[a + 2], vs[b], vs[b + 1], vs[b + 2], vs[c], vs[c + 1], vs[c + 2])
            continue
        for t in range(0, len(ts), 3):
            pts = []
            for k in ts[t:t + 3]:
                p = _apply(m, (vs[3 * k], vs[3 * k + 1], vs[3 * k + 2]))
                if scale != 1.0:
                    p = (p[0] * scale, p[1] * scale, p[2] * scale)
                pts.extend(p)
            add(*pts)
    return unit, len(placements), mesh


def mesh_report(mesh):
    lo, hi = mesh.lo, mesh.hi
    size = [round(hi[i] - lo[i], 3) for i in range(3)]
    volume = abs(mesh.volume6) / 6
    if not math.isfinite(volume):
        raise MeshError("the coordinates are too large to measure")
    zero_volume = volume <= 1e-9 * max(size) ** 3
    report = {"triangles": mesh.count, "min_mm": [round(x, 3) for x in lo], "max_mm": [round(x, 3) for x in hi],
              "size_mm": {"x": size[0], "y": size[1], "z": size[2]}, "width_mm": max(size), "depth_mm": min(size),
              "volume_mm3": round(volume, 3), "zero_volume": zero_volume, "degenerate_triangles": mesh.degenerate,
              "checks_skipped": []}
    if mesh.skipped:
        report["checks_skipped"].append(mesh.skipped)
    else:
        report["open_edges"], report["non_manifold_edges"], report["orientation_conflicts"] = mesh.edges()
        report["watertight"] = (report["open_edges"] == 0 and report["non_manifold_edges"] == 0 and
                                report["orientation_conflicts"] == 0 and not zero_volume)
    return report


def _finite(text):
    try:
        v = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError("%r is not a number" % text)
    if not math.isfinite(v):
        raise argparse.ArgumentTypeError("%r is not a finite number" % text)
    return v


def _positive(text):
    v = _finite(text)
    if v <= 0:
        raise argparse.ArgumentTypeError("must be above 0")
    return v


def _non_negative(text):
    v = _finite(text)
    if v < 0:
        raise argparse.ArgumentTypeError("must be 0 or more")
    return v


def main(argv=None):
    p = argparse.ArgumentParser(prog="stl_info.py", description="Size in mm, triangle count and mesh health of an STL or "
                                "3MF file.", epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", help="the .stl or .3mf file")
    p.add_argument("--expect-width", type=_positive, help="the width chosen when exporting, in mm (50, 80, 100, 150 or 200)")
    p.add_argument("--tolerance", type=_non_negative, default=0.5, help="allowed width difference in mm (default 0.5)")
    p.add_argument("--strict", action="store_true", help="exit 4 when the mesh has open or non-manifold edges, flipped or "
                   "degenerate triangles or no volume, or when any health check was skipped")
    p.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    args = p.parse_args(argv)

    path = args.file
    if not os.path.isfile(path):
        sys.stderr.write("stl_info.py: %s: file not found\n" % path)
        return 2
    try:
        if path.lower().endswith(".3mf"):
            unit, parts, mesh = read_3mf(path)
            fmt = "3mf"
        else:
            fmt, mesh = read_stl(path)
            unit, parts = "millimeter (STL files carry no unit; Proofscene exports millimeters)", 1
        report = mesh_report(mesh)
    except (MeshError, OSError, KeyError, ValueError, IndexError, struct.error, zipfile.BadZipFile, zlib.error,
            EOFError, NotImplementedError, RuntimeError, MemoryError) as e:
        sys.stderr.write("stl_info.py: %s: %s\n" % (path, e))
        return 2

    out = {"file": path.replace(os.sep, "/"), "format": fmt, "unit": unit, "parts": parts}
    out.update(report)
    notes = []
    w = report["width_mm"]
    if w < 5:
        notes.append("Under 5 mm wide: the file may be in meters or inches; scale it in the slicer before printing.")
    if report["degenerate_triangles"]:
        notes.append("%d degenerate triangles (zero area); slicers usually skip them." % report["degenerate_triangles"])
    if report.get("open_edges") or report.get("non_manifold_edges"):
        notes.append("The mesh has open or non-manifold edges. Re-export it from the logo itself rather than repairing it.")
    if report.get("orientation_conflicts"):
        notes.append("%d edges join triangles that face opposite ways; re-export the model rather than repairing it."
                     % report["orientation_conflicts"])
    if report["zero_volume"]:
        notes.append("The mesh encloses no volume (a flat sheet or two opposite copies of the same surface), so it cannot "
                     "be printed as a solid.")
    for s in report["checks_skipped"]:
        notes.append("Not checked: %s." % s)
    if w and w < 100:
        notes.append("Fine lines or small text print best at 100 mm and up (a 1%% detail is %.1f mm at this width)." % (w / 100))
    exit_code = 0
    if args.expect_width is not None:
        match = abs(w - args.expect_width) <= args.tolerance
        out["expected_width_mm"] = args.expect_width
        out["width_matches"] = match
        if args.expect_width not in PRINT_WIDTHS:
            notes.append("Proofscene's Logo to STL tool exports 50, 80, 100, 150 or 200 mm wide.")
        if not match:
            notes.append("The width is %.2f mm, not %.2f mm: scale the model in the slicer, or export it again at the "
                         "width you want." % (w, args.expect_width))
            exit_code = 3
    if args.strict and exit_code == 0 and (report.get("open_edges") or report.get("non_manifold_edges") or
                                           report.get("orientation_conflicts") or report["degenerate_triangles"] or
                                           report["zero_volume"] or report["checks_skipped"]):
        exit_code = 4
    out["notes"] = notes
    try:
        text = json.dumps(out, indent=2, allow_nan=False)
    except ValueError:
        sys.stderr.write("stl_info.py: %s: a measurement is not a finite number\n" % path)
        return 2
    sys.stdout.write(text + "\n")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
