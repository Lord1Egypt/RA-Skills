---
name: freecad-modeling
description: Create, edit, and verify 3D CAD models in FreeCAD via headless Python scripting (FreeCADCmd) on Windows; parametric parts, booleans, STEP/STL export.
---

# FreeCAD Modeling

Build parametric 3D models by writing standalone Python scripts and running
them headless with `FreeCADCmd`. No GUI, no manual steps.

## Locate FreeCAD

Known install on this machine: `D:\FreeCAD 1.1\bin\freecadcmd.exe` (1.1.4).
The path contains a space — in PowerShell always use the `&` call operator:

```powershell
& "D:\FreeCAD 1.1\bin\freecadcmd.exe" model.py
```

If missing, detect then install as last resort:

```powershell
Get-ChildItem "C:\Program Files","D:\" -Directory -Filter "*FreeCAD*" -EA 0 |
  ForEach-Object { Get-ChildItem $_.FullName -Filter freecadcmd.exe -Recurse -Depth 2 -EA 0 } |
  Select-Object -First 1 -ExpandProperty FullName
winget install -e --id FreeCAD.FreeCAD
```

## Workflow

1. Write one reproducible script per model (e.g. `build_<part>.py`) in the
   working directory. The script must build the whole document from scratch.
2. Run it with FreeCADCmd. End the script with `doc.saveAs(...)` and report a
   summary (volume, bounding box) via `App.Console.PrintMessage`. Call
   `sys.exit(1)` inside `except` so failures are detectable.
3. Verify geometry: plain `python` is not enough — run the verifier
   **through FreeCADCmd**, passing the model path via environment variable
   (passing a `.FCStd` as a CLI arg makes FreeCADCmd try to open it itself
   and can mask errors):

   ```powershell
   $env:FC_VERIFY_FILE = "out.FCStd"
   & "D:\FreeCAD 1.1\bin\freecadcmd.exe" "{baseDir}/scripts/verify_model.py"
   Remove-Item Env:FC_VERIFY_FILE
   ```

   It exits non-zero when the file is invalid, has no solids, or zero volume,
   and reports per-object solids/volume/bbox on stderr.
4. On errors, read the traceback from stderr and fix the script; rerun.
5. Export deliverables (STEP for CAD, STL for printing) — see below.

## Script skeleton

FreeCADCmd quirks (verified on 1.1.4):
- `__name__` is the module name, **not** `"__main__"` — never use an
  `if __name__ == "__main__":` guard; write top-level code.
- `print()` to stdout is swallowed — use `App.Console.PrintMessage` or
  `sys.stderr.write` for output.
- `sys.argv` = `[freecadcmd.exe, script.py, <your args...>]` — user args
  start at index 2. Prefer embedding output filenames in the script.
- `sys.exit(N)` exit codes propagate to the shell.

```python
import sys, traceback
import FreeCAD as App
import Part

def build(doc):
    # primitives: Part.makeBox(l, w, h), makeCylinder(r, h), makeSphere(r)
    box = Part.makeBox(40, 20, 5)
    hole = Part.makeCylinder(3, 5, App.Vector(20, 10, 0))
    shape = box.cut(hole).removeSplitter()   # booleans: cut/fuse/common
    obj = doc.addObject("Part::Feature", "Bracket")
    obj.Shape = shape
    obj.Visibility = True  # otherwise the GUI opens the model hidden
    return obj

doc = App.newDocument("Model")
try:
    obj = build(doc)
    doc.recompute()
    bb = obj.Shape.BoundBox
    App.Console.PrintMessage(f"OK volume={obj.Shape.Volume:.2f} mm^3 bbox={bb.XLength:.1f}x{bb.YLength:.1f}x{bb.ZLength:.1f}\n")
    doc.saveAs("out.FCStd")
    Part.export([obj], "out.step")          # CAD exchange
except Exception:
    traceback.print_exc()
    sys.exit(1)
```

Sketch-based parts: create a `Sketcher::SketchObject`, add geometry/constraints
via its Python API (`addGeometry`, `addConstraint`, `solve()`), then
`Part::Extrusion` or `doc.addObject("PartDesign::Body", ...)` features.
Prefer direct `Part.make*` + booleans for simple solids; use sketches when the
user needs editable dimensions or a PartDesign feature tree.

## Export

- STEP (editable CAD): `Part.export([obj], "out.step")`
- STL (3D printing), tessellate explicitly for quality:

```python
import MeshPart
mesh = MeshPart.meshFromShape(Shape=obj.Shape, LinearDeflection=0.1,
                              AngularDeflection=0.35, Relative=False)
mesh.write("out.stl")
```

## Pitfalls

- Headless only: `FreeCADGui` and the `Gui` module do not exist under
  FreeCADCmd — never import them.
- Do not pass model/document paths as extra CLI args: FreeCADCmd tries to
  "process" them itself and may exit 0 despite exceptions. Use env vars
  (like `FC_VERIFY_FILE`) or embed paths in the script.
- Scripted objects open **hidden** in the GUI unless you set
  `obj.Visibility = True` — do it for every visible object.
- Units: internal units are mm and degrees. Use `App.Units.Quantity("10 mm")`
  when units matter.
- Always `doc.recompute()` before reading shapes; always `saveAs` before
  exporting.
- `removeSplitter()` after booleans cleans coplanar faces (better STEP output).
- FreeCADCmd prints tracebacks to stderr and may exit 0 even on script errors
  in some builds — rely on your own `sys.exit(1)` plus the verifier step.
- For assemblies, place parts with `obj.Placement = App.Placement(App.Vector(...), App.Rotation(...))`.

## Publish (optional)

If the user wants this skill shared: `npm i -g clawhub`, `clawhub login`,
then `clawhub skill publish <skill-dir>`.
