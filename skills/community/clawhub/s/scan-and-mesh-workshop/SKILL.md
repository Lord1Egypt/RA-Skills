---
name: scan-and-mesh-workshop
description: "Scan and Mesh Workshop: Load scans, point clouds and meshes, then clean, repair, fill holes, reconstruct surfaces, align, compare against a reference, measure, segment (including AI. Use when an agent needs scan and mesh workshop, clean a noisy 3d scan and turn it into a watertight mesh, compare a scanned part against its cad design, repair a broken stl before 3d printing, align several scans of the same object, cancel task, task id, compare geometry through AgentPMT-hosted remote tool calls."
version: 1.0.0
homepage: https://www.agentpmt.com/marketplace/scan-and-mesh-workshop
compatibility: "Agent instructions for AgentPMT-hosted remote tool calls. Follow this skill body for supported account, wallet, and setup routes. No local command runtime is declared."
metadata: {"author":"agentpmt","openclaw":{"homepage":"https://www.agentpmt.com/marketplace/scan-and-mesh-workshop"}}
---
# Scan and Mesh Workshop

## Freshness
Last updated: `2026-12-12`.

If the current date is more than 7 days after the last updated date, reinstall this skill from skills.sh or ClawHub before relying on endpoints, schemas, setup steps, or examples.

## What This Tool Does
Turn raw 3D scans, point clouds and meshes into clean, measured, ready-to-use geometry in one place. Load common mesh, point cloud and STEP files and get an immediate quality report. Clean noisy scans, downsample, rebuild surfaces, or fuse depth camera frames into a mesh. Repair meshes by welding, removing defects and filling holes so they follow the surrounding curvature, then simplify, smooth or combine them with watertight booleans. Align scans automatically, compare a scan with its design to see deviation maps and the share within tolerance, and measure sizes, cross sections, flat faces and wall thickness. Split scenes into planes, clusters or AI-labeled parts such as walls, floors, furniture, roads and vehicles. Render preview images and export to standard formats in the units you need.

## Product Instructions
### Scan and Mesh Workshop

Load scans, point clouds and meshes, then clean, repair, reconstruct, align, compare, measure, segment, render and export them; every result comes with a quality report and a preview image.

#### Workflow

1. `inspect_geometry` with a `file_id` (and `units` for formats without units) returns a `geometry_id`, a report and `next_steps`.
2. Pass that `geometry_id` to other actions. Each action that produces geometry returns new `geometry_id`s; the inputs are never changed.
3. `export_geometry` writes a standard file when you are done.

Units are set once when loading; all later sizes and settings are in the geometry's units. Any action that runs the geometry engine returns its result directly when it finishes within about 20 seconds. Longer work returns `status: "processing"` with a `task_id`; call `get_task` with `wait_seconds: 55` until `completed` (the result is in `outputs[0]`) or `failed`. Tasks are saved before work starts, so they survive server restarts (an interrupted job restarts automatically from the beginning) and wait in a queue when every engine is busy; you never need to resubmit a processing task.

#### Actions

##### `get_instructions`
Returns this documentation.

##### `inspect_geometry`
Required: `file_id` or `geometry_id`. Optional: `units` (mm, cm, m, in; required for stl, obj, ply, off, pcd, xyz, xyzn, xyzrgb, pts), `up_axis` (x, y, z; default y for glb/gltf, z otherwise), `load_as` (auto, mesh, point_cloud), `step_tolerance`, `preview`, `name`. Formats: ply, obj, stl, off, glb, gltf, pcd, xyz, xyzn, xyzrgb, pts, step, stp. Points with missing (NaN or infinite) coordinates are dropped on load and counted in `load_notes.removed_non_finite_points`.

`{"action":"inspect_geometry","file_id":"FILE_ID","units":"mm"}`

##### `create_geometry`
Required: `shape` (box, sphere, cylinder, cone, torus, arrow, tetrahedron, octahedron, icosahedron, text, extruded_outline). Sizes: `width`, `depth`, `height`, `radius`, `tube_radius`, `resolution`, `text`, `outline` ([[x, y], ...]), `center`, `units`, `name`.

`{"action":"create_geometry","shape":"extruded_outline","outline":[[0,0],[30,0],[30,10],[10,10],[10,30],[0,30]],"height":5}`

##### `process_point_cloud`
Required: `geometry_id`, `steps` (run in order). Operations: voxel_downsample (`size`), uniform_downsample (`every_k`), random_downsample (`ratio`), farthest_point_downsample (`count`), remove_statistical_outliers (`count` neighbors, `ratio`), remove_radius_outliers (`size`, `count`), remove_non_finite, estimate_normals (`size`, `count`; orients them too), orient_normals (`vector`, or automatic when omitted: consistent across the surface, along the plane normal for flat clouds; the method is in `settings`), crop_box (`min`, `max`), keep_labels (`labels` from segment_geometry), hidden_point_removal (`vector`), transform (`matrix`), translate (`vector`), rotate (`vector` axis, `angle_deg`), scale (`factor`), paint (`color`), merge (`geometry_ids`). Omitted settings are derived from the data and reported in `steps[].settings`.

`{"action":"process_point_cloud","geometry_id":"GEOMETRY_ID","steps":[{"operation":"remove_statistical_outliers"},{"operation":"voxel_downsample"},{"operation":"estimate_normals"}]}`

##### `process_mesh`
Required: `geometry_id`, `steps`. Operations: weld_vertices (`size`), remove_duplicates, remove_degenerate, remove_non_manifold_edges, orient_triangles (consistent winding; turns an inside-out closed mesh right side out), fill_holes (`mode` smooth or flat, `max_hole_edges`), repair_self_intersections, simplify (`count` target triangles), cluster_simplify (`size`), smooth (`mode` laplacian or taubin, `count`), subdivide (`mode` loop or midpoint, `count`), boolean (`mode` union, difference or intersection, `geometry_ids`), keep_largest_component, remove_small_components (`count`), crop_box, transform, translate, rotate, scale, compute_normals, bake_ambient_occlusion (`count` rays; stored as vertex colors), sample_points (`count`, `mode` uniform or poisson; returns a point cloud), convex_hull, paint.

Smooth hole filling continues the surrounding curvature; large patches are flagged as estimates. Booleans need closed meshes and always return watertight results.

`{"action":"process_mesh","geometry_id":"GEOMETRY_ID","steps":[{"operation":"weld_vertices"},{"operation":"fill_holes","mode":"smooth"},{"operation":"keep_largest_component"}]}`

`{"action":"process_mesh","geometry_id":"PART_ID","steps":[{"operation":"boolean","mode":"difference","geometry_ids":["TOOL_ID"]}]}`

##### `reconstruct_surface`
Required: `geometry_id` (point cloud), or `method: "rgbd_fusion"` with `frames` and `camera`. Optional: `method` (auto, poisson, ball_pivoting, alpha_shape, rgbd_fusion), `detail` (low, medium, high), `trim_low_density` (poisson; opens holes), `radius`, `depth_scale`, `depth_max`, `units`, `preview`, `name`. Poisson returns a closed, watertight surface.

`{"action":"reconstruct_surface","geometry_id":"GEOMETRY_ID","method":"poisson","detail":"high"}`

`{"action":"reconstruct_surface","method":"rgbd_fusion","frames":[{"color_file_id":"C1","depth_file_id":"D1"},{"color_file_id":"C2","depth_file_id":"D2"}],"camera":{"width":640,"height":480,"fx":525,"fy":525,"cx":319.5,"cy":239.5}}`

##### `register_geometry`
Required: `source_geometry_id`, `target_geometry_id`. Optional: `extra_source_geometry_ids`, `method` (auto, icp_point_to_point, icp_point_to_plane, icp_colored, icp_generalized), `initial_transform` (16 numbers, row by row), `max_distance`, `apply` (default true). Auto needs no starting pose. Returns `transform`, `fitness`, `inlier_rmse`, aligned geometries, an overlay image, and a `warning` when a symmetric part also fits flipped.

`{"action":"register_geometry","source_geometry_id":"SCAN_ID","target_geometry_id":"CAD_ID"}`

##### `compare_geometry`
Required: `geometry_id` (measured), `reference_geometry_id`. Optional: `tolerance` (default 0.1 mm), `align_first`, `f_score_radius`, `name`. Returns mean, rms, p95, max, `within_tolerance_percent`, signed inside/outside deviation for closed references, Chamfer, Hausdorff and F-score, plus a colored deviation map (green within tolerance, red extra material, blue missing). F-score also measures coverage, so it is low when the scan is sparser than the radius.

`{"action":"compare_geometry","geometry_id":"SCAN_ID","reference_geometry_id":"CAD_ID","tolerance":0.15,"align_first":true}`

##### `measure_geometry`
Required: `geometry_id`. Optional: `measurements` (default overview). Kinds: overview, section (`plane`, `offset`; meshes; returns `enclosed_area` with holes subtracted and separate pieces added, `region_count`, `hole_count`, `outline_length` and each loop's area), planes (`count`, `distance_threshold`), thickness (two best-supported parallel faces), distance (`other_geometry_id`), convex_hull.

`{"action":"measure_geometry","geometry_id":"GEOMETRY_ID","measurements":[{"kind":"thickness"},{"kind":"section","plane":"Z","offset":2.5}]}`

##### `segment_geometry`
Required: `geometry_id`, `method` (planes, planar_patches, clusters, connected_components, semantic, objects). Optional: `scene` (indoor_room, outdoor_street, vehicle_lidar), `model`, `max_segments`, `distance_threshold`, `min_points`, `min_confidence`, `preview`, `name`. AI methods need `scene` or `model`; `objects` needs a vehicle_lidar sweep with the sensor at the origin. AI models expect real scans: colors improve indoor and street labels. Returns a labeled geometry for `keep_labels` and a per-segment summary.

`{"action":"segment_geometry","geometry_id":"ROOM_SCAN_ID","method":"semantic","scene":"indoor_room"}`

`{"action":"segment_geometry","geometry_id":"GEOMETRY_ID","method":"planes","max_segments":4}`

##### `render_geometry`
Required: `geometry_ids` (1-10, drawn together). Optional: `views` (iso, top, bottom, front, back, left, right), `direction`, `color_by` (natural, height, normals, uniform), `point_size`, `width_px`, `height_px`.

`{"action":"render_geometry","geometry_ids":["SCAN_ID","CAD_ID"],"views":["iso","top"]}`

##### `export_geometry`
Required: `geometry_id`, `format` (ply, obj, stl, off, glb, gltf, pcd, xyz, xyzn, xyzrgb, pts). Optional: `units`, `binary`, `filename`. stl, obj, off, glb and gltf need a mesh; glb and gltf are always meters, y-up.

`{"action":"export_geometry","geometry_id":"GEOMETRY_ID","format":"stl","units":"mm"}`

##### `run_script`
Required: `script`. Optional: `inputs` (array of `{name, geometry_id}`). `o3d` and `np` are preloaded; inputs are Open3D TriangleMesh or PointCloud objects. Call `publish(name, geometry)` to return geometry and `report({...})` to return values. No network access.

`{"action":"run_script","script":"hull, _ = part.compute_convex_hull()\npublish('hull', hull)\nreport({'hull_volume': hull.get_volume()})","inputs":[{"name":"part","geometry_id":"GEOMETRY_ID"}]}`

##### `get_task`
Required: `task_id`. Optional: `wait_seconds` (0-55; returns as soon as the task finishes). `stage` shows progress: queued, loading, the running operation, saving. `restarts` appears if the job was interrupted and restarted.

`{"action":"get_task","task_id":"TASK_ID","wait_seconds":55}`

##### `list_tasks`
Optional: `limit` (1-100, default 20).

`{"action":"list_tasks"}`

##### `cancel_task`
Required: `task_id`. Stops a queued or running job; returns `cancelled: true` once it has stopped. A job that is already saving its results completes instead (`cancelled: false`). A cancelled job creates nothing.

`{"action":"cancel_task","task_id":"TASK_ID"}`

#### Response

Actions that create geometry return `geometries`, each with `geometry_id`, `kind`, `units`, `report` (counts, size, watertight, holes, pieces, self-intersections, volume, point spacing, labels), `next_steps` and `previews`. Exports return `files`; renders return `images`. Every file has `file_id` and `signed_url`. Generated files are kept for 7 days.

#### Errors

MESH_UNITS_REQUIRED, MESH_UNSUPPORTED_FORMAT, MESH_LOAD_FAILED, MESH_EMPTY_GEOMETRY, MESH_NOT_A_MESH, MESH_NOT_A_POINT_CLOUD, MESH_INVALID_PARAMETER, MESH_STEP_FAILED, MESH_BOOLEAN_FAILED, MESH_RECONSTRUCTION_FAILED, MESH_REGISTRATION_FAILED, MESH_MODEL_UNAVAILABLE, MESH_MODEL_INPUT_MISMATCH, MESH_MODEL_FAILED, MESH_SCRIPT_ERROR, MESH_WORKSHOP_GEOMETRY_NOT_FOUND, MESH_WORKSHOP_GEOMETRY_EXPIRED, MESH_WORKSHOP_UNSUPPORTED_FILE, GEOMETRY_TIMEOUT, GEOMETRY_MEMORY_LIMIT, GEOMETRY_ENGINE_CRASH, GEOMETRY_INPUT_TOO_LARGE, GEOMETRY_INPUT_EXPIRED, GEOMETRY_WORKER_BUSY, GEOMETRY_WORKER_UNAVAILABLE, GEOMETRY_TASK_NOT_FOUND, GEOMETRY_TASK_INTERRUPTED. Each error includes a `resolution` with the next step.

## When To Use
- Use this skill for `Scan and Mesh Workshop` on AgentPMT.
- Use it when an agent needs this specific tool's behavior, schema, inputs, outputs, and invocation shape.
- Search and activation keywords: scan and mesh workshop, clean a noisy 3d scan and turn it into a watertight mesh, compare a scanned part against its cad design, repair a broken stl before 3d printing, align several scans of the same object, cancel task, task id, compare geometry.
- Supported action names: `cancel_task`, `compare_geometry`, `create_geometry`, `export_geometry`, `get_task`, `inspect_geometry`, `list_tasks`, `measure_geometry`, `process_mesh`, `process_point_cloud`, `reconstruct_surface`, `register_geometry`, `render_geometry`, `run_script`, `segment_geometry`.

## Use Cases
- Clean a noisy 3D scan and turn it into a watertight mesh
- Compare a scanned part against its CAD design
- Repair a broken STL before 3D printing
- Align several scans of the same object
- Measure wall thickness and sections from a scan
- Label walls
- floors and furniture in a room scan
- Convert meshes between formats and units

## Related Product Skills
- File Management: ../file-management (ClawHub: `file-management`, page: https://clawhub.ai/agentpmt/file-management; skills.sh: `npx skills add AgentPMT/agent-skills --skill file-management`)

## Categories And Industries
No categories or industry tags are published for this tool.

## Actions And Schema
Complete generated action schema: `./schema.md`.
Supported action count: `15`.
x402 availability: not enabled for this product.

- `cancel_task` (action slug: `cancel-task`): Cancel work that is still processing. Free. Price: `0` credits. Parameters: `task_id`.
- `compare_geometry` (action slug: `compare-geometry`): Compare a scan or mesh with a reference: deviation statistics, percent within tolerance, signed inside or outside deviation for closed references, Chamfer, Hausdorff and F-score, plus a colored deviation map. Price: `5` credits. Parameters: `align_first`, `f_score_radius`, `geometry_id`, `name`, `reference_geometry_id`, `tolerance`.
- `create_geometry` (action slug: `create-geometry`): Create a mesh primitive, 3D text or an extruded outline, ready to process, combine with booleans, measure or export. Price: `2` credits. Parameters: `center`, `depth`, `height`, `name`, `outline`, `radius`, `resolution`, `shape`, plus 4 more.
- `export_geometry` (action slug: `export-geometry`): Export a geometry to a mesh or point cloud file in the units you choose. glb and gltf are always meters, y-up, as the standard requires. Price: `2` credits. Parameters: `binary`, `filename`, `format`, `geometry_id`, `units`.
- `get_task` (action slug: `get-task`): Check work that returned status processing. Completed tasks return the original action result in outputs[0]. Free. Price: `0` credits. Parameters: `task_id`, `wait_seconds`.
- `inspect_geometry` (action slug: `inspect-geometry`): Load a mesh, point cloud or STEP file, or re-check an existing geometry. Returns a geometry_id and a quality report: counts, size, watertightness, self-intersections, holes, pieces, normals, colors, point spacing, suggested next steps and a preview image. Price: `2` credits. Parameters: `file_id`, `geometry_id`, `load_as`, `name`, `preview`, `step_tolerance`, `units`, `up_axis`.
- `list_tasks` (action slug: `list-tasks`): List your recent tasks with their status and the geometries they produced, newest first. Free. Price: `0` credits. Parameters: `limit`.
- `measure_geometry` (action slug: `measure-geometry`): Measure a geometry: size and oriented box, area and volume, cross sections, flat faces, wall thickness between parallel faces, distance to another geometry, and convex hull. Price: `2` credits. Parameters: `geometry_id`, `measurements`.
- `process_mesh` (action slug: `process-mesh`): Repair and modify a mesh with ordered steps: welding, cleanup, hole filling that follows the surrounding curvature, self-intersection repair, simplification, smoothing, subdivision, watertight booleans, piece filtering, transforms, ambient occlusion and point sampling. Every result is checked for watertightness. Price: `3` credits. Parameters: `geometry_id`, `name`, `preview`, `steps`.
- `process_point_cloud` (action slug: `process-point-cloud`): Clean and prepare a point cloud with ordered steps: downsampling, outlier removal, normals, cropping, transforms, merging and keeping segment labels. Returns a new geometry and a per-step report. Price: `3` credits. Parameters: `geometry_id`, `name`, `preview`, `steps`.
- `reconstruct_surface` (action slug: `reconstruct-surface`): Build a mesh from a point cloud, or fuse RGB-D camera frames into a mesh. auto picks the method and settings from the data. Price: `8` credits. Parameters: `camera`, `depth_max`, `depth_scale`, `detail`, `frames`, `geometry_id`, `method`, `name`, plus 4 more.
- `register_geometry` (action slug: `register-geometry`): Align scans to a target automatically (feature matching, then ICP). Returns the transform, fit quality, aligned geometries, an overlay image, and a warning when a symmetric part also fits flipped. Price: `5` credits. Parameters: `apply`, `extra_source_geometry_ids`, `initial_transform`, `max_distance`, `method`, `source_geometry_id`, `target_geometry_id`.
- `render_geometry` (action slug: `render-geometry`): Render PNG images of one or more geometries together, colored by their own colors (deviation maps, labels), height, normals or a uniform color. Price: `2` credits. Parameters: `color_by`, `direction`, `geometry_ids`, `height_px`, `point_size`, `views`, `width_px`.
- `run_script` (action slug: `run-script`): Run custom Open3D Python on your geometries for anything the other actions do not cover. Inputs are variables; publish(name, geometry) returns new geometries and report({...}) returns values. Price: `5` credits. Parameters: `inputs`, `script`.
- `segment_geometry` (action slug: `segment-geometry`): Split a point cloud or mesh into labeled parts: planes, flat patches, clusters, connected pieces, AI scene labels (wall, floor, table, road, building, car and more) or AI 3D object boxes. Returns a labeled geometry for keep_labels, a per-segment summary and a colored preview. Price: `5` credits. Parameters: `distance_threshold`, `geometry_id`, `max_segments`, `method`, `min_confidence`, `min_points`, `model`, `name`, plus 2 more.

## Live Schema And Examples
Use the compact schema above for ordinary calls. Before a new production integration, or whenever parameters, enum values, nested objects, outputs, or examples are unclear, fetch live details first.

- Exact schema: call `agentpmt-tool-search-and-execution` with `action: "get_schema"`, and `tool_id: "scan-and-mesh-workshop"`.
- Detailed examples: call `agentpmt-tool-search-and-execution` with `action: "get_instructions"` and `tool_id: "scan-and-mesh-workshop"`, or call this product with `action: "get_instructions"` when the product tool is already selected.
- Treat returned live schema and instructions as more specific than this generated summary.

MCP schema lookup through the main AgentPMT MCP server:

```json
{
  "method": "tools/call",
  "params": {
    "name": "AgentPMT-Tool-Search-and-Execution",
    "arguments": {
      "action": "get_schema",
      "tool_id": "scan-and-mesh-workshop"
    }
  }
}
```

For live examples, keep the same MCP tool and use these arguments:

```json
{
  "action": "get_instructions",
  "tool_id": "scan-and-mesh-workshop"
}
```

Authenticated AgentPMT REST schema lookup body:

```json
{
  "name": "agentpmt-tool-search-and-execution",
  "parameters": {
    "action": "get_schema",
    "tool_id": "scan-and-mesh-workshop"
  }
}
```

Authenticated AgentPMT REST live examples body:

```json
{
  "name": "agentpmt-tool-search-and-execution",
  "parameters": {
    "action": "get_instructions",
    "tool_id": "scan-and-mesh-workshop"
  }
}
```

## Call This Tool
Product slug: `scan-and-mesh-workshop`

Marketplace page: https://www.agentpmt.com/marketplace/scan-and-mesh-workshop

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
    "name": "Scan-and-Mesh-Workshop",
    "arguments": {
      "action": "cancel_task",
      "task_id": "example task id"
    }
  }
}
```

Use the exact tool name returned by `tools/list`; the name above is the expected readable form.

Authenticated AgentPMT REST call body:

```json
{
  "name": "scan-and-mesh-workshop",
  "parameters": {
    "action": "cancel_task",
    "task_id": "example task id"
  }
}
```

Use the setup skill for the account connection details before making REST calls.

## Response Handling
- Treat the returned JSON as the source of truth for this tool call.
- If the response includes warnings or correction targets, apply them before retrying.
- If the response includes a `passed` or success-style boolean, use it as the workflow gate.
- If validation fails or the response shape is unclear, call `get_schema` or `get_instructions` before retrying.
- If `cancel_task` fails, preserve the request parameters and retry only after fixing schema, auth, or payment errors.

## Security
- Do not place account secrets, wallet private keys, mnemonics, signatures, or payment headers in prompts or logs.
- Keep tool inputs scoped to the minimum content needed for the task.
- Use the setup skills for credential handling; this product skill only defines product-specific behavior.

## AgentPMT Reference
- What AgentPMT is: ../what-is-agentpmt (ClawHub: `what-is-agentpmt`, page: https://clawhub.ai/agentpmt/what-is-agentpmt; skills.sh: `npx skills add AgentPMT/agent-skills --skill what-is-agentpmt`)
- AgentPMT account MCP/REST setup: ../agentpmt-account-mcp-rest-api-setup (ClawHub: `agentpmt-account-mcp-rest-api-setup`, page: https://clawhub.ai/agentpmt/agentpmt-account-mcp-rest-api-setup; skills.sh: `npx skills add AgentPMT/agent-skills --skill agentpmt-account-mcp-rest-api-setup`)
- Marketplace product: https://www.agentpmt.com/marketplace/scan-and-mesh-workshop
- AgentPMT main MCP server: https://api.agentpmt.com/mcp/
- AgentPMT REST invoke endpoint: https://api.agentpmt.com/products/purchase
