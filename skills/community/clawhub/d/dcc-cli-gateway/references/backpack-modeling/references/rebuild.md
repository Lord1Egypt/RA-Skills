# Rebuild the backpack scenes

Run [scripts/run.py](../scripts/run.py) from this skill's directory. Use
Python 3.10 or newer for the launcher and supply the native batch executable
from your DCC installation. The executable can be on PATH or a full path
passed to `--executable`.

```text
python scripts/run.py maya    --executable mayapy      --output ./backpacks-maya
python scripts/run.py max     --executable 3dsmaxbatch --output ./backpacks-max
python scripts/run.py blender --executable blender     --output ./backpacks-blender
```

Choose an output directory that does not exist, under an existing writable
parent. If the installed skill is read-only, pass an absolute output path in
your workspace or invoke the script by its full path from a writable directory.
For 3ds Max use Windows and `3dsmaxbatch.exe` from your local installation.
Maya uses `mayapy`. Blender uses its own Python in background mode.
Valid DCC installations and applicable licensing are required.

## What each run builds

| Engine | Editable deliverable | Native construction |
| --- | --- | --- |
| Maya | `backpacks.ma` | Aegis, Kestrel and Nomad with 41 meshes and 3,096 polygons. Primitive, face extrusion and bevel history stays connected. |
| 3ds Max | `backpacks.max` | Aegis, Kestrel and Nomad with 41 parts. Native primitives, Editable Poly cap edits and Chamfer modifiers follow the bundled [Max recipe](../scripts/recipe.json). |
| Blender | `backpacks.blend` | Alpine, Transit and Expedition with 75, 78 and 77 parts. Meshes, curves, materials and modifiers stay editable. |

The serial 3ds Max recording on the homepage shows the 230-part Alpine,
Transit and Expedition design. This Max batch command builds the 41-part
Aegis, Kestrel and Nomad design for direct comparison with Maya.

When planning a different asset through DCC-MCP, look up the shared
`mesh-ops` recipe using `recipes__list` and `recipes__get`. Validate the
inputs and resolve each returned step against the active adapter's tools.
For an operation with a scripting fallback, verify the same native result
against the recipe's output contract. See the
[cross-adapter modeling contract](https://github.com/dcc-mcp/dcc-mcp-core/tree/477d57e36fdff727373592bb939b238d80089198/skills/mesh-ops).

Use the [controlled hard-surface comparison](hard-surface.md) to test an
editable repeat count or the seam between two sections before adapting a recipe.

Maya and Max run 24 groups of three stages. Each native stage has 13
readbacks, including the starting state and intermediate edits, for 72
commits and 936 samples. Blender runs eight groups of three features, for 24
commits. The Blender feature recipe assembles each group directly in native
datablocks. These are offline modeling plans. They use no UI input, cursor
simulation, capture service or external scene assets.

The launcher starts a clean batch process for the build and a second process
for readback. Maya and Max use isolated preferences, and Blender starts with
factory settings and automatic script execution disabled. Maya's batch
children receive `MAYA_DISABLE_OPENCL=1` for startup compatibility. Maya and
Max reopen and test a live construction control per backpack, then restore
the test edits in memory. Blender compares evaluated geometry and material
signatures. The launcher compares the final native readback and verifies the
saved file SHA-256 before reporting success.

## Check progress and stop

- `run.json` identifies the engine and run. `events.jsonl` records native
  samples and stage commits.
- `checkpoint.json` lists per-lane completed stage IDs and the in-flight
  group. In-flight IDs are admitted work that may be partially applied.
  A checkpoint is an audit record and has no scene restoration or replay
  function.
- `build.json` and `reopen.json` contain the native verification results.
  `result.json` with `status: "complete"` confirms the two reports and the
  scene hash agree. The launcher exits with code 0 on success. Each phase
  logs the native host exit code in its own host directory, for example
  `build-host/exit.json`. A nonzero host exit fails the run.
- To stop, press Ctrl+C in the launcher or create an empty file named `stop`
  in the output directory. The current native call may finish before the
  worker stops. Retain the checkpoint and logs, then use a new output
  directory for the next run. The launcher exits with code 130 on cancellation
  and code 1 on error. `--timeout SECONDS` bounds both batch phases and defaults
  to 600 seconds.
