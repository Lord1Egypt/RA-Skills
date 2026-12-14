---
name: parametric-part-designer
description: "Parametric Part Designer: Build exact CAD parts from CadQuery scripts or templates and get measurements, hole tables, dimension checks and preview images in one call. Use when an agent needs parametric part designer, design a mounting bracket to exact dimensions, create a 3d printable enclosure with a lid, check that two parts do not interfere, convert a dxf profile into a solid part, build part, script, template id through AgentPMT-hosted remote tool calls."
version: 1.0.0
homepage: https://www.agentpmt.com/marketplace/parametric-part-designer
compatibility: "Agent instructions for AgentPMT-hosted remote tool calls. Follow this skill body for supported account, wallet, and setup routes. No local command runtime is declared."
metadata: {"author":"agentpmt","openclaw":{"homepage":"https://www.agentpmt.com/marketplace/parametric-part-designer"}}
---
# Parametric Part Designer

## Freshness
Last updated: `2026-12-12`.

If the current date is more than 7 days after the last updated date, reinstall this skill from skills.sh or ClawHub before relying on endpoints, schemas, setup steps, or examples.

## What This Tool Does
Design precise mechanical parts and assemblies from dimensions and editable scripts, all in one place. Start from built-in templates such as brackets, enclosures, flanges and spacers, write a parametric script, or import an existing STEP, BREP or DXF file. Every build comes back with validated measurements, a hole table, pass or fail results for the dimensions you expect, and preview images, so you can confirm the part is right before using it. Change any dimension to create a new revision while earlier versions stay available. Check clearance and interference between parts, mass and center of gravity, distances and cross sections, then export exact STEP and BREP for CAD, STL and 3MF for 3D printing, GLB and glTF for viewers, and DXF or SVG drawings.

## Product Instructions
### Parametric Part Designer

Build exact CAD parts from CadQuery Python or built-in templates; every build returns validated measurements, a hole table, your dimension checks, preview images and files.

#### Workflow

1. `build_part` with a `script` or `template_id`, plus `checks` for the dimensions you expect.
2. Read `checks.all_passed` and look at `previews`. If something is off, `revise_part` by parameter name.
3. `measure_part`, `render_part` and `export_part` work on any revision.

Any action that runs the geometry engine returns its result directly when it finishes within about 20 seconds. Longer work returns `status: "processing"` with a `task_id`; call `get_task` with `wait_seconds: 55` until `completed` (the result is in `outputs[0]`) or `failed`. Tasks are saved before work starts, so they survive server restarts (an interrupted job restarts automatically from the beginning) and wait in a queue when every engine is busy; you never need to resubmit a processing task.

#### Writing scripts

- `cq` (CadQuery) is preloaded. Publish shapes with `show_object(shape, name="body")`; several calls make a multi-body part, and a `cq.Assembly` keeps its child names and constraints. If you never call `show_object`, a variable named `result`, `part`, `assembly` or `model` is published.
- Top-level assignments of a number, string or boolean (`thickness = 5.0`) become parameters you can change later with `revise_part`.
- All lengths are in the part `units` (default `mm`); angles are degrees.
- Booleans: if a union or cut reports `CAD_INVALID_GEOMETRY`, add `clean=False`, e.g. `a.union(b, clean=False)`.
- Select by geometry, not index; face and edge order changes between revisions.

Selectors: `>Z` / `<X` farthest along an axis, `|Z` parallel to Z, `#Z` perpendicular, `+Z` / `-Z` normal direction, `%PLANE` `%CYLINDER` `%LINE` `%CIRCLE` by type, `>Z[1]` second farthest, combine with `and`, `or`, `not`. Examples: `faces(">Z")`, `edges("|Z")`, `edges(">Z and |X")`.

#### Actions

##### `get_instructions`
Returns this documentation.

##### `list_templates`
Optional: `template_id` (returns its full script). Templates: mounting_plate, l_bracket, u_bracket, enclosure, enclosure_lid, spacer, standoff, flange, shaft_collar, pipe_clamp, knob, cable_clip. Defaults and ranges are in mm and convert to other units.

`{"action":"list_templates"}`

##### `build_part`
Required: `script` (string) or `template_id`. Optional: `parameters` (array of `{name, value|text|flag}`), `units` (mm, cm, m, in; default mm), `checks` (array of `{quantity, expected, tolerance, body}`), `export_formats` (default step and stl), `views` (default iso, top, front), `name`.

Check quantities: size_x, size_y, size_z, volume, surface_area, solid_count, hole_count, hole_diameter (passes if any hole matches), center_of_mass_x/y/z, is_valid (1 or 0). Default tolerance 0.01 part units, 0 for counts.

`{"action":"build_part","template_id":"mounting_plate","parameters":[{"name":"thickness","value":8}],"checks":[{"quantity":"size_z","expected":8},{"quantity":"hole_count","expected":4}]}`

`{"action":"build_part","script":"width = 40.0\nplate = cq.Workplane('XY').box(width, 30, 5).faces('>Z').workplane().hole(6)\nshow_object(plate, name='plate')","checks":[{"quantity":"hole_diameter","expected":6}],"export_formats":["step","stl","3mf"]}`

Multi-body example: `{"action":"build_part","script":"base = cq.Workplane('XY').box(50, 30, 20).faces('>Z').shell(-2)\nlid = cq.Workplane('XY').box(50, 30, 2).translate((0, 0, 11))\nshow_object(base, name='base')\nshow_object(lid, name='lid')"}`

##### `import_part`
Required: `file_id` (.step, .stp, .brep or .dxf). Optional: `units` (needed for BREP and DXF; STEP declares its own), `checks`, `export_formats`, `views`, `name`. STEP assemblies keep body names and colors; DXF becomes a flat profile.

`{"action":"import_part","file_id":"FILE_ID","checks":[{"quantity":"is_valid","expected":1}]}`

##### `revise_part`
Required: `part_id`, plus `parameters`, `script`, or both. Optional: `base_revision` (default latest), `checks`, `export_formats`, `views`. Parameter changes merge with the base revision's values (other values, in any units, are kept). Every revision gets its own number, even when several run at once. For imported parts send a `script` that uses the variable `imported` (flat DXF profiles extrude directly). The response includes `changes` from the base revision.

`{"action":"revise_part","part_id":"PART_ID","parameters":[{"name":"thickness","value":6}],"checks":[{"quantity":"size_z","expected":6}]}`

`{"action":"revise_part","part_id":"PART_ID","script":"result = imported.extrude(5)"}`

##### `measure_part`
Required: `part_id`. Optional: `revision`, `measurements` (default overview). Kinds: overview, mass_properties (`density` g/cm3), holes, clearance (`body_a` and `body_b`, or all pairs), distance (`selector_a`, `selector_b`, `target` faces/edges/vertices/solids), section (`plane` X/Y/Z, `offset`; returns area, perimeter and an outline SVG).

`{"action":"measure_part","part_id":"PART_ID","measurements":[{"kind":"clearance","body_a":"base","body_b":"lid"},{"kind":"mass_properties","density":1.24}]}`

`{"action":"measure_part","part_id":"PART_ID","measurements":[{"kind":"distance","selector_a":">Z","selector_b":"<Z"}]}`

##### `render_part`
Required: `part_id`. Optional: `revision`, `views` (default iso), `direction` ([x, y, z] toward the camera), `style` (shaded or lines), `show_hidden_edges`, `section_plane` and `section_offset`, `highlight_bodies`, `width_px`, `height_px`.

`{"action":"render_part","part_id":"PART_ID","views":["front","right"],"style":"lines","show_hidden_edges":true}`

##### `export_part`
Required: `part_id`, `formats` (step, stl, 3mf, glb, gltf, brep, amf, vrml, vtp, dxf, svg). Optional: `revision`, `bodies`, `linear_tolerance` (part units), `angular_tolerance_deg`, `projection` (svg view, dxf section axis), `section_offset`, `filename`.

Units: step declares the part units; 3mf and amf are millimeters; glb and gltf are meters; stl, brep, vrml, vtp, dxf and svg are in the part units. Mesh files report `triangle_count` and `watertight`.

`{"action":"export_part","part_id":"PART_ID","formats":["step","stl"],"linear_tolerance":0.02}`

##### `get_part`
Required: `part_id`. Optional: `revision`. Returns the revision list and the chosen revision's script, parameters, measurements and files.

`{"action":"get_part","part_id":"PART_ID"}`

##### `list_parts`
Optional: `cursor` (from `next_cursor`), `limit` (1-100, default 20).

`{"action":"list_parts","limit":20}`

##### `get_task`
Required: `task_id`. Optional: `wait_seconds` (0-55; returns as soon as the task finishes). `stage` shows progress: queued, loading, the running operation, saving. `restarts` appears if the job was interrupted and restarted.

`{"action":"get_task","task_id":"TASK_ID","wait_seconds":55}`

##### `cancel_task`
Required: `task_id`. Stops a queued or running job; returns `cancelled: true` once it has stopped. A job that is already saving its results completes instead (`cancelled: false`). A cancelled job creates nothing.

`{"action":"cancel_task","task_id":"TASK_ID"}`

#### Response

Build, import and revise return `part_id`, `revision`, `units`, `overview` (size, min, max, volume, per-body details, `all_valid`), `holes` (diameter, depth, through, kind, axis, start, end, stack), `checks` (`all_passed` and each result with `measured` and `difference`), `parameters` (name, kind, default, value), `previews` and `files` (each with `file_id` and `signed_url`), and `warnings`. Generated files are kept for 7 days.

#### Errors

Script and geometry errors include a fix, and `error_details` with the failing `line` and `source_line` (or `valid_parameters`): CAD_SCRIPT_ERROR, CAD_NO_OUTPUT, CAD_FEATURE_FAILED (fillet, shell, boolean and similar), CAD_SELECTOR_INVALID, CAD_SELECTOR_EMPTY, CAD_UNKNOWN_PARAMETER (lists valid names), CAD_INVALID_PARAMETER, CAD_INVALID_GEOMETRY, CAD_IMPORT_FAILED, CAD_BODY_NOT_FOUND, CAD_MEASUREMENT_FAILED, CAD_EMPTY_RESULT. Tool errors: PART_DESIGNER_PART_NOT_FOUND, PART_DESIGNER_REVISION_NOT_FOUND, PART_DESIGNER_INVALID_PARAMETER, PART_DESIGNER_UNSUPPORTED_FILE, PART_DESIGNER_SCRIPT_REQUIRED, PART_DESIGNER_PART_EXPIRED. Limits: GEOMETRY_TIMEOUT, GEOMETRY_MEMORY_LIMIT, GEOMETRY_ENGINE_CRASH, GEOMETRY_INPUT_TOO_LARGE, GEOMETRY_INPUT_EXPIRED, GEOMETRY_WORKER_BUSY, GEOMETRY_WORKER_UNAVAILABLE. Tasks: GEOMETRY_TASK_NOT_FOUND, GEOMETRY_TASK_INTERRUPTED (restarted three times without finishing; run the action again).

## When To Use
- Use this skill for `Parametric Part Designer` on AgentPMT.
- Use it when an agent needs this specific tool's behavior, schema, inputs, outputs, and invocation shape.
- Search and activation keywords: parametric part designer, design a mounting bracket to exact dimensions, create a 3d printable enclosure with a lid, check that two parts do not interfere, convert a dxf profile into a solid part, build part, script, template id.
- Supported action names: `build_part`, `cancel_task`, `export_part`, `get_part`, `get_task`, `import_part`, `list_parts`, `list_templates`, `measure_part`, `render_part`, `revise_part`.

## Use Cases
- Design a mounting bracket to exact dimensions
- Create a 3D printable enclosure with a lid
- Check that two parts do not interfere
- Convert a DXF profile into a solid part
- Export STEP and STL files for manufacturing
- Iterate a part by changing parameters
- Measure mass and center of gravity of a design

## Related Product Skills
- File Management: ../file-management (ClawHub: `file-management`, page: https://clawhub.ai/agentpmt/file-management; skills.sh: `npx skills add AgentPMT/agent-skills --skill file-management`)

## Categories And Industries
No categories or industry tags are published for this tool.

## Actions And Schema
Complete generated action schema: `./schema.md`.
Supported action count: `11`.
x402 availability: not enabled for this product.

- `build_part` (action slug: `build-part`): Build a new part from CadQuery Python or a built-in template. Returns validated measurements, a hole table, check results, preview images and the requested files in one response. Script errors return the failing line and a specific fix. Price: `5` credits. Parameters: `checks`, `export_formats`, `name`, `parameters`, `script`, `template_id`, `units`, `views`.
- `cancel_task` (action slug: `cancel-task`): Cancel work that is still processing. Free. Price: `0` credits. Parameters: `task_id`.
- `export_part` (action slug: `export-part`): Export a part revision with explicit mesh accuracy. Mesh files report triangle count and watertightness. dxf is the cross section at section_offset along the projection axis; svg is a line drawing of the projection view. Price: `3` credits. Parameters: `angular_tolerance_deg`, `bodies`, `filename`, `formats`, `linear_tolerance`, `part_id`, `projection`, `revision`, plus 1 more.
- `get_part` (action slug: `get-part`): Get a part with its revision history, script, parameter values, latest measurements and files. Free. Price: `0` credits. Parameters: `part_id`, `revision`.
- `get_task` (action slug: `get-task`): Check work that returned status processing. Completed tasks return the original action result in outputs[0]. Free. Price: `0` credits. Parameters: `task_id`, `wait_seconds`.
- `import_part` (action slug: `import-part`): Import a STEP, BREP or DXF file as a new part to measure, render, export or modify with a script. STEP assemblies keep body names and colors; DXF files become flat profiles. Price: `5` credits. Parameters: `checks`, `export_formats`, `file_id`, `name`, `units`, `views`.
- `list_parts` (action slug: `list-parts`): List your parts, newest first. Free. Price: `0` credits. Parameters: `cursor`, `limit`.
- `list_templates` (action slug: `list-templates`): List the built-in part templates with every parameter, its default, unit and allowed range. Free. Price: `0` credits. Parameters: `template_id`.
- `measure_part` (action slug: `measure-part`): Measure a part precisely: size and mass properties, hole table, clearance or interference between bodies, distances between features, and cross sections. Price: `2` credits. Parameters: `measurements`, `part_id`, `revision`.
- `render_part` (action slug: `render-part`): Render PNG images of a part: shaded views, line drawings with hidden edges, a section view or a custom camera direction. Price: `2` credits. Parameters: `direction`, `height_px`, `highlight_bodies`, `part_id`, `revision`, `section_offset`, `section_plane`, `show_hidden_edges`, plus 3 more.
- `revise_part` (action slug: `revise-part`): Create a new revision by changing parameters, replacing the script, or both. Earlier revisions stay unchanged. Returns measurements, checks, previews and the changes from the base revision. Price: `5` credits. Parameters: `base_revision`, `checks`, `export_formats`, `parameters`, `part_id`, `script`, `views`.

## Live Schema And Examples
Use the compact schema above for ordinary calls. Before a new production integration, or whenever parameters, enum values, nested objects, outputs, or examples are unclear, fetch live details first.

- Exact schema: call `agentpmt-tool-search-and-execution` with `action: "get_schema"`, and `tool_id: "parametric-part-designer"`.
- Detailed examples: call `agentpmt-tool-search-and-execution` with `action: "get_instructions"` and `tool_id: "parametric-part-designer"`, or call this product with `action: "get_instructions"` when the product tool is already selected.
- Treat returned live schema and instructions as more specific than this generated summary.

MCP schema lookup through the main AgentPMT MCP server:

```json
{
  "method": "tools/call",
  "params": {
    "name": "AgentPMT-Tool-Search-and-Execution",
    "arguments": {
      "action": "get_schema",
      "tool_id": "parametric-part-designer"
    }
  }
}
```

For live examples, keep the same MCP tool and use these arguments:

```json
{
  "action": "get_instructions",
  "tool_id": "parametric-part-designer"
}
```

Authenticated AgentPMT REST schema lookup body:

```json
{
  "name": "agentpmt-tool-search-and-execution",
  "parameters": {
    "action": "get_schema",
    "tool_id": "parametric-part-designer"
  }
}
```

Authenticated AgentPMT REST live examples body:

```json
{
  "name": "agentpmt-tool-search-and-execution",
  "parameters": {
    "action": "get_instructions",
    "tool_id": "parametric-part-designer"
  }
}
```

## Call This Tool
Product slug: `parametric-part-designer`

Marketplace page: https://www.agentpmt.com/marketplace/parametric-part-designer

- AgentPMT account route: first use `../agentpmt-account-mcp-rest-api-setup` to connect the main MCP server or REST API for an Agent Group where this tool is enabled.
- x402 route: not enabled for this product.
- AgentPMT overview: use `../what-is-agentpmt` for marketplace, Agent Group, workflow, MCP, REST, and payment concepts.

If those setup skills are not installed beside this product skill, use the downloads below.

Core AgentPMT setup skills:
- What AgentPMT is: ../what-is-agentpmt
  - ClawHub page: https://clawhub.ai/agentpmt/what-is-agentpmt
  - OpenClaw install: `openclaw skills install what-is-agentpmt`
  - skills.sh install: `npx skills add AgentPMT/agent-skills --skill what-is-agentpmt`
- AgentPMT account MCP/REST setup: ../agentpmt-account-mcp-rest-api-setup
  - ClawHub page: https://clawhub.ai/agentpmt/agentpmt-account-mcp-rest-api-setup
  - OpenClaw install: `openclaw skills install agentpmt-account-mcp-rest-api-setup`
  - skills.sh install: `npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup`

skills.sh install script:

```bash
npx skills add AgentPMT/agent-skills --skill what-is-agentpmt
npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup
```

MCP call shape after the main AgentPMT MCP server is connected:

```json
{
  "method": "tools/call",
  "params": {
    "name": "Parametric-Part-Designer",
    "arguments": {
      "action": "build_part",
      "checks": [
        {
          "body": "example body",
          "expected": 1,
          "quantity": "size_x",
          "tolerance": 0
        }
      ],
      "export_formats": [
        "step"
      ],
      "name": "example name",
      "parameters": [
        {
          "flag": true,
          "name": "example name",
          "text": "example text",
          "value": 1
        }
      ],
      "script": "example script",
      "template_id": "mounting_plate",
      "units": "mm",
      "views": [
        "iso"
      ]
    }
  }
}
```

Use the exact tool name returned by `tools/list`; the name above is the expected readable form.

Authenticated AgentPMT REST call body:

```json
{
  "name": "parametric-part-designer",
  "parameters": {
    "action": "build_part",
    "checks": [
      {
        "body": "example body",
        "expected": 1,
        "quantity": "size_x",
        "tolerance": 0
      }
    ],
    "export_formats": [
      "step"
    ],
    "name": "example name",
    "parameters": [
      {
        "flag": true,
        "name": "example name",
        "text": "example text",
        "value": 1
      }
    ],
    "script": "example script",
    "template_id": "mounting_plate",
    "units": "mm",
    "views": [
      "iso"
    ]
  }
}
```

Use the setup skill for the account connection details before making REST calls.

## Response Handling
- Treat the returned JSON as the source of truth for this tool call.
- If the response includes warnings or correction targets, apply them before retrying.
- If the response includes a `passed` or success-style boolean, use it as the workflow gate.
- If validation fails or the response shape is unclear, call `get_schema` or `get_instructions` before retrying.
- If `build_part` fails, preserve the request parameters and retry only after fixing schema, auth, or payment errors.

## Security
- Do not place account secrets, wallet private keys, mnemonics, signatures, or payment headers in prompts or logs.
- Keep tool inputs scoped to the minimum content needed for the task.
- Use the setup skills for credential handling; this product skill only defines product-specific behavior.

## AgentPMT Reference
- What AgentPMT is: ../what-is-agentpmt (ClawHub: `what-is-agentpmt`, page: https://clawhub.ai/agentpmt/what-is-agentpmt; skills.sh: `npx skills add AgentPMT/agent-skills --skill what-is-agentpmt`)
- AgentPMT account MCP/REST setup: ../agentpmt-account-mcp-rest-api-setup (ClawHub: `agentpmt-account-mcp-rest-api-setup`, page: https://clawhub.ai/agentpmt/agentpmt-account-mcp-rest-api-setup; skills.sh: `npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup`)
- Marketplace product: https://www.agentpmt.com/marketplace/parametric-part-designer
- AgentPMT main MCP server: https://api.agentpmt.com/mcp/
- AgentPMT REST invoke endpoint: https://api.agentpmt.com/products/purchase
