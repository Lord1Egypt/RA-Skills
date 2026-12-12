"""Verify a FreeCAD .FCStd model. Run via FreeCADCmd, not plain Python:

    freecadcmd.exe verify_model.py model.FCStd

Exits 0 when the document opens, contains at least one solid, and every
solid object has positive volume. Reports via App.Console/stderr because
FreeCADCmd swallows plain print() to stdout.
"""
import os
import sys

try:
    import FreeCAD as App
except ImportError:  # pragma: no cover
    print("ERROR: run this script with FreeCADCmd, not plain python.", file=sys.stderr)
    sys.exit(2)

def main(argv):
    # Prefer env var: FreeCADCmd may also try to "process" extra file args.
    # Under FreeCADCmd, argv[0] is the executable and argv[1] is this script,
    # so user arguments start at argv[2]. Pick the last .FCStd-looking arg.
    env_path = os.environ.get("FC_VERIFY_FILE")
    candidates = ([env_path] if env_path else
                  [a for a in argv[2:] if a.lower().endswith(".fcstd")])
    if not candidates or not os.path.exists(candidates[-1]):
        sys.stderr.write("FAIL: usage: freecadcmd verify_model.py <file.FCStd>\n")
        return 1
    path = os.path.abspath(candidates[-1])
    try:
        doc = App.openDocument(path)
    except Exception as exc:
        sys.stderr.write("FAIL: cannot open document: %s\n" % exc)
        return 1

    solid_objects = 0
    total_volume = 0.0
    failures = []
    for obj in doc.Objects:
        shape = getattr(obj, "Shape", None)
        if shape is None:
            continue
        try:
            bb = shape.BoundBox
            n_solids = len(shape.Solids)
            vol = shape.Volume
        except Exception as exc:
            failures.append("%s: shape read error: %s" % (obj.Name, exc))
            continue
        sys.stderr.write("%s (%s): solids=%d volume=%.2f mm^3 bbox=%.1fx%.1fx%.1f\n"
                         % (obj.Name, obj.Label, n_solids, vol, bb.XLength, bb.YLength, bb.ZLength))
        if n_solids == 0:
            failures.append("%s: no solids" % obj.Name)
        elif vol <= 0:
            failures.append("%s: non-positive volume (%.2f)" % (obj.Name, vol))
        else:
            solid_objects += 1
            total_volume += vol

    if solid_objects == 0:
        failures.append("document contains no solid objects")

    if failures:
        for line in failures:
            sys.stderr.write("FAIL: %s\n" % line)
        return 1

    sys.stderr.write("PASS: %d solid object(s), total volume %.2f mm^3\n"
                     % (solid_objects, total_volume))
    return 0

# FreeCADCmd runs scripts with __name__ set to the module name, not
# "__main__" — never guard the entry point; call it at top level.
_rc = main(sys.argv)
if _rc:
    sys.exit(_rc)
