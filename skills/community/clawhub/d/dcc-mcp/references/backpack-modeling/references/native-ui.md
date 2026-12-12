# Native modeling through a bounded CUA plan

For a hand-built showcase, start with an empty, saved test document. Use the host's modeling tools, pointer, shortcuts and numeric fields. Group the next known operations into a finite CUA plan. A useful boundary is one profile outline, one extrusion layer or one edit to a group of repeated parts.

Bind the window and confirm its document, selection, mode, keymap and input focus before the first batch. Keep the visible agent indicator and input guards active. Use `key_sequence` for consecutive keys in one stable context. Use the observed control or app readback to decide where a new context begins. Reuse the action's post-observation when it satisfies the next step. Keep the plan and checkpoint results in a local journal. If the target, selection or mode changes, stop at that boundary and reconcile actual application state before resuming.

For example, confirm a selected planar cap in Blender Mesh Edit mode and the Global transform orientation in the viewport header. Enter a zero-distance extrusion followed by a global Z translation as one sequence. Check the new cap height, vertex count and faces. Use the actual target height relative to the existing cap. Keep dimensional values, view and physical axes in the common design. On Maya's Y-up scene the corresponding axis can differ.

For cross-host appearance, compare independently reopened geometry in the same units and three fixed views. Check the world-space assembly center and an off-axis landmark after applying a variant pose. Together they expose a rotation around the wrong pivot or a reversed heading. Check silhouette, local details, material swatches and per-variant dimensions. Keep original-speed OBS evidence of the construction and label each run with the input route.

## Index observed controls for future tasks

Create one JSON note for each reusable, observed operation. Record the app version and mode. Include platform, keymap, locale or workspace layout when the operation depends on them. Describe the stock control and the effect you read back. Mark a discovery click as attempted when the observed effect differs from the planned effect. Keep screenshots, absolute paths, window handles and raw task journals in local evidence. Notes are lookup data.

```json
{
  "schemaVersion": 2,
  "profileId": "blender",
  "id": "mesh-extrude-global-z",
  "fences": {"app.version": "5.1.1", "keymap": "Blender"},
  "selectors": {"mode": "EDIT_MESH", "orientation": "GLOBAL"},
  "control": "Extrude Region, then Move along global Z",
  "steps": ["E", "Enter", "G", "Z", "signed distance", "Enter"],
  "verification": {"status": "verified", "readback": "A four-vertex face became an eight-vertex six-face block. All four cap vertices reached the expected Z."}
}
```

Compile a directory of reviewed notes in one pass. Each profile gets a schema v2 index. Use a new output directory for each revision. Attempted, failed and unconfirmed operations stay in the source notes.

```sh
python scripts/index_workflows.py --source reviewed-notes --output index-v1
dcc-cua profile context --id blender --knowledge-root index-v1/blender --identity app.version=5.1.1 --identity keymap=Blender --selector mode=EDIT_MESH --selector orientation=GLOBAL
```

A matching context supplies a plan candidate. Recheck the actual document, selection and focused control before issuing input. A cache miss calls for a fresh observation. For a new application family, install its matching semantic profile package before querying the local knowledge root.

The reader limits a context response to 2 MiB, including matched documents and provenance. Keep notes compact. For a large library, compile a separate knowledge root per task family and query the relevant root.

### Run the Task JSONL modeling and recovery example

From a DCC-CUA source checkout with Blender installed, build the runtime with
`cargo build --release --locked -p dcc-cua-cli`. Run the example using a new
output directory and the executable from Cargo's release target directory.

```sh
python plugins/dcc-cua-computer-use/skills/dcc-backpack-modeling/scripts/task_jsonl_modeling.py --repo . --binary /path/to/dcc-cua --blender /path/to/blender --output ./task-jsonl-results
```

The script uses the checkout's native Blender fixtures and writes
`modeling.json` and `resume.json`. Each fixture launches its own Blender
document. The first verifies modeling and bone edits. The second interrupts
the coordinator after a verified prefix and checks that a fresh Task JSONL
connection applies only missing edits. Inspect `checkpoint.final` in
`resume.json` for the four verified edits.
