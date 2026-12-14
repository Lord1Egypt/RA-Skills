# Scan and Mesh Workshop Schema

This generated reference belongs to the adjacent `SKILL.md`. Use it for exact action names, action slugs, parameter summaries, sample parameters, and generated JSON parameter schemas.

Product slug: `scan-and-mesh-workshop`

x402 availability: not enabled for this product.

## `cancel_task`

Action slug: `cancel-task`

Price: `0` credits

Cancel work that is still processing. Free.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `task_id` | `string` | yes | task_id from a processing response. |

Sample parameters:

```json
{
  "task_id": "example task id"
}
```

Generated JSON parameter schema:

```json
{
  "task_id": {
    "description": "task_id from a processing response.",
    "required": true,
    "type": "string"
  }
}
```

## `compare_geometry`

Action slug: `compare-geometry`

Price: `5` credits

Compare a scan or mesh with a reference: deviation statistics, percent within tolerance, signed inside or outside deviation for closed references, Chamfer, Hausdorff and F-score, plus a colored deviation map.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `align_first` | `boolean` | no | Align automatically before comparing. Default false. |
| `f_score_radius` | `number` | no | Distance for the F-score. Default tolerance. |
| `geometry_id` | `string` | yes | Measured geometry, such as a scan. |
| `name` | `string` | no | Readable name used in file names. |
| `reference_geometry_id` | `string` | yes | Reference geometry, such as the design mesh. |
| `tolerance` | `number` | no | Deviation counted as in tolerance, in reference units. Default 0.1 mm. |

Sample parameters:

```json
{
  "align_first": true,
  "f_score_radius": 0,
  "geometry_id": "example geometry id",
  "name": "example name",
  "reference_geometry_id": "example reference geometry id",
  "tolerance": 0
}
```

Generated JSON parameter schema:

```json
{
  "align_first": {
    "description": "Align automatically before comparing. Default false.",
    "required": false,
    "type": "boolean"
  },
  "f_score_radius": {
    "description": "Distance for the F-score. Default tolerance.",
    "minimum": 0,
    "required": false,
    "type": "number"
  },
  "geometry_id": {
    "description": "Measured geometry, such as a scan.",
    "required": true,
    "type": "string"
  },
  "name": {
    "description": "Readable name used in file names.",
    "required": false,
    "type": "string"
  },
  "reference_geometry_id": {
    "description": "Reference geometry, such as the design mesh.",
    "required": true,
    "type": "string"
  },
  "tolerance": {
    "description": "Deviation counted as in tolerance, in reference units. Default 0.1 mm.",
    "minimum": 0,
    "required": false,
    "type": "number"
  }
}
```

## `create_geometry`

Action slug: `create-geometry`

Price: `2` credits

Create a mesh primitive, 3D text or an extruded outline, ready to process, combine with booleans, measure or export.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `center` | `array` | no | Center position. Default the origin. |
| `depth` | `number` | no | Box size along y, or text thickness. |
| `height` | `number` | no | Box, cylinder, cone or extrusion height, arrow length, or text height. |
| `name` | `string` | no | Readable name used in file names. |
| `outline` | `array` | no | Closed outline for extruded_outline as [x, y] points in order. |
| `radius` | `number` | no | Sphere, cylinder, cone, torus or polyhedron radius. |
| `resolution` | `integer` | no | Segments around round shapes. Default 64. |
| `shape` | `string` | yes | Shape to create. |
| `text` | `string` | no | Text for the text shape. |
| `tube_radius` | `number` | no | Torus tube radius. |
| `units` | `string` | no | Units for all sizes. Default mm. |
| `width` | `number` | no | Box size along x. |

Sample parameters:

```json
{
  "center": [
    1
  ],
  "depth": 0,
  "height": 0,
  "name": "example name",
  "outline": [
    [
      1
    ]
  ],
  "radius": 0,
  "resolution": 3,
  "shape": "box"
}
```

Generated JSON parameter schema:

```json
{
  "center": {
    "description": "Center position. Default the origin.",
    "items": {
      "description": "Component",
      "required": false,
      "type": "number"
    },
    "maxItems": 3,
    "minItems": 3,
    "required": false,
    "type": "array"
  },
  "depth": {
    "description": "Box size along y, or text thickness.",
    "minimum": 0,
    "required": false,
    "type": "number"
  },
  "height": {
    "description": "Box, cylinder, cone or extrusion height, arrow length, or text height.",
    "minimum": 0,
    "required": false,
    "type": "number"
  },
  "name": {
    "description": "Readable name used in file names.",
    "required": false,
    "type": "string"
  },
  "outline": {
    "description": "Closed outline for extruded_outline as [x, y] points in order.",
    "items": {
      "description": "Point",
      "items": {
        "description": "Coordinate",
        "required": false,
        "type": "number"
      },
      "maxItems": 2,
      "minItems": 2,
      "required": false,
      "type": "array"
    },
    "maxItems": 10000,
    "required": false,
    "type": "array"
  },
  "radius": {
    "description": "Sphere, cylinder, cone, torus or polyhedron radius.",
    "minimum": 0,
    "required": false,
    "type": "number"
  },
  "resolution": {
    "description": "Segments around round shapes. Default 64.",
    "maximum": 1024,
    "minimum": 3,
    "required": false,
    "type": "integer"
  },
  "shape": {
    "description": "Shape to create.",
    "enum": [
      "box",
      "sphere",
      "cylinder",
      "cone",
      "torus",
      "arrow",
      "tetrahedron",
      "octahedron",
      "icosahedron",
      "text",
      "extruded_outline"
    ],
    "required": true,
    "type": "string"
  },
  "text": {
    "description": "Text for the text shape.",
    "required": false,
    "type": "string"
  },
  "tube_radius": {
    "description": "Torus tube radius.",
    "minimum": 0,
    "required": false,
    "type": "number"
  },
  "units": {
    "description": "Units for all sizes. Default mm.",
    "enum": [
      "mm",
      "cm",
      "m",
      "in"
    ],
    "required": false,
    "type": "string"
  },
  "width": {
    "description": "Box size along x.",
    "minimum": 0,
    "required": false,
    "type": "number"
  }
}
```

## `export_geometry`

Action slug: `export-geometry`

Price: `2` credits

Export a geometry to a mesh or point cloud file in the units you choose. glb and gltf are always meters, y-up, as the standard requires.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `binary` | `boolean` | no | Write binary where the format allows. Default true. |
| `filename` | `string` | no | Base file name without folder or extension. |
| `format` | `string` | yes | Output format. stl, obj, off, glb and gltf need a mesh. |
| `geometry_id` | `string` | yes | geometry_id returned by inspect_geometry or an earlier action. |
| `units` | `string` | no | Units for the exported coordinates. Default the geometry units. |

Sample parameters:

```json
{
  "binary": true,
  "filename": "example filename",
  "format": "ply",
  "geometry_id": "example geometry id",
  "units": "mm"
}
```

Generated JSON parameter schema:

```json
{
  "binary": {
    "description": "Write binary where the format allows. Default true.",
    "required": false,
    "type": "boolean"
  },
  "filename": {
    "description": "Base file name without folder or extension.",
    "required": false,
    "type": "string"
  },
  "format": {
    "description": "Output format. stl, obj, off, glb and gltf need a mesh.",
    "enum": [
      "ply",
      "obj",
      "stl",
      "off",
      "glb",
      "gltf",
      "pcd",
      "xyz",
      "xyzn",
      "xyzrgb",
      "pts"
    ],
    "required": true,
    "type": "string"
  },
  "geometry_id": {
    "description": "geometry_id returned by inspect_geometry or an earlier action.",
    "required": true,
    "type": "string"
  },
  "units": {
    "description": "Units for the exported coordinates. Default the geometry units.",
    "enum": [
      "mm",
      "cm",
      "m",
      "in"
    ],
    "required": false,
    "type": "string"
  }
}
```

## `get_task`

Action slug: `get-task`

Price: `0` credits

Check work that returned status processing. Completed tasks return the original action result in outputs[0]. Free.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `task_id` | `string` | yes | task_id from a processing response. |
| `wait_seconds` | `integer` | no | Seconds to wait for completion (0-55); use 55 when polling. Default 0. |

Sample parameters:

```json
{
  "task_id": "example task id",
  "wait_seconds": 0
}
```

Generated JSON parameter schema:

```json
{
  "task_id": {
    "description": "task_id from a processing response.",
    "required": true,
    "type": "string"
  },
  "wait_seconds": {
    "description": "Seconds to wait for completion (0-55); use 55 when polling. Default 0.",
    "maximum": 55,
    "minimum": 0,
    "required": false,
    "type": "integer"
  }
}
```

## `inspect_geometry`

Action slug: `inspect-geometry`

Price: `2` credits

Load a mesh, point cloud or STEP file, or re-check an existing geometry. Returns a geometry_id and a quality report: counts, size, watertightness, self-intersections, holes, pieces, normals, colors, point spacing, suggested next steps and a preview image.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `file_id` | `string` | no | File Manager ID of a ply, obj, stl, off, glb, gltf, pcd, xyz, xyzn, xyzrgb, pts, step or stp file. Give file_id or geometry_id. |
| `geometry_id` | `string` | no | Existing geometry to re-check instead of loading a file. |
| `load_as` | `string` | no | auto loads files with faces as meshes. Default auto. |
| `name` | `string` | no | Readable name used in file names. |
| `preview` | `boolean` | no | Return a preview image of the result. Default true. |
| `step_tolerance` | `number` | no | STEP only: maximum mesh deviation from the exact surface in file units. Default 0.1 percent of the part size. |
| `units` | `string` | no | Units of the file. Required for stl, obj, ply, off, pcd, xyz, xyzn, xyzrgb and pts, which record none. glb and gltf are meters and STEP declares its own; giving units converts to them. |
| `up_axis` | `string` | no | Axis that points up in the file. Default y for glb and gltf, z otherwise. Stored z-up. |

Sample parameters:

```json
{
  "file_id": "example file id",
  "geometry_id": "example geometry id",
  "load_as": "auto",
  "name": "example name",
  "preview": true,
  "step_tolerance": 0.0001,
  "units": "mm",
  "up_axis": "x"
}
```

Generated JSON parameter schema:

```json
{
  "file_id": {
    "description": "File Manager ID of a ply, obj, stl, off, glb, gltf, pcd, xyz, xyzn, xyzrgb, pts, step or stp file. Give file_id or geometry_id.",
    "required": false,
    "type": "string"
  },
  "geometry_id": {
    "description": "Existing geometry to re-check instead of loading a file.",
    "required": false,
    "type": "string"
  },
  "load_as": {
    "description": "auto loads files with faces as meshes. Default auto.",
    "enum": [
      "auto",
      "mesh",
      "point_cloud"
    ],
    "required": false,
    "type": "string"
  },
  "name": {
    "description": "Readable name used in file names.",
    "required": false,
    "type": "string"
  },
  "preview": {
    "description": "Return a preview image of the result. Default true.",
    "required": false,
    "type": "boolean"
  },
  "step_tolerance": {
    "description": "STEP only: maximum mesh deviation from the exact surface in file units. Default 0.1 percent of the part size.",
    "minimum": 0.0001,
    "required": false,
    "type": "number"
  },
  "units": {
    "description": "Units of the file. Required for stl, obj, ply, off, pcd, xyz, xyzn, xyzrgb and pts, which record none. glb and gltf are meters and STEP declares its own; giving units converts to them.",
    "enum": [
      "mm",
      "cm",
      "m",
      "in"
    ],
    "required": false,
    "type": "string"
  },
  "up_axis": {
    "description": "Axis that points up in the file. Default y for glb and gltf, z otherwise. Stored z-up.",
    "enum": [
      "x",
      "y",
      "z"
    ],
    "required": false,
    "type": "string"
  }
}
```

## `list_tasks`

Action slug: `list-tasks`

Price: `0` credits

List your recent tasks with their status and the geometries they produced, newest first. Free.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `limit` | `integer` | no | Maximum results. Default 20. |

Sample parameters:

```json
{
  "limit": 1
}
```

Generated JSON parameter schema:

```json
{
  "limit": {
    "description": "Maximum results. Default 20.",
    "maximum": 100,
    "minimum": 1,
    "required": false,
    "type": "integer"
  }
}
```

## `measure_geometry`

Action slug: `measure-geometry`

Price: `2` credits

Measure a geometry: size and oriented box, area and volume, cross sections, flat faces, wall thickness between parallel faces, distance to another geometry, and convex hull.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `geometry_id` | `string` | yes | geometry_id returned by inspect_geometry or an earlier action. |
| `measurements` | `array` | no | Measurements to take. Default overview. |

Sample parameters:

```json
{
  "geometry_id": "example geometry id",
  "measurements": [
    {
      "count": 1,
      "distance_threshold": 0,
      "kind": "overview",
      "offset": 1,
      "other_geometry_id": "example other geometry id",
      "plane": "X"
    }
  ]
}
```

Generated JSON parameter schema:

```json
{
  "geometry_id": {
    "description": "geometry_id returned by inspect_geometry or an earlier action.",
    "required": true,
    "type": "string"
  },
  "measurements": {
    "description": "Measurements to take. Default overview.",
    "items": {
      "description": "One measurement",
      "properties": {
        "count": {
          "description": "Number of planes for planes. Default 3.",
          "maximum": 20,
          "minimum": 1,
          "required": false,
          "type": "integer"
        },
        "distance_threshold": {
          "description": "Distance from a plane to count as on it. Default from point spacing.",
          "minimum": 0,
          "required": false,
          "type": "number"
        },
        "kind": {
          "description": "overview: size, oriented box, area, volume, watertightness. section: outline length and enclosed areas where a plane cuts a mesh. planes: the largest flat regions. thickness: distance between the two best-supported parallel faces. distance: minimum, mean and maximum distance to other_geometry_id. convex_hull: hull volume and area.",
          "enum": [
            "overview",
            "section",
            "planes",
            "thickness",
            "distance",
            "convex_hull"
          ],
          "required": true,
          "type": "string"
        },
        "offset": {
          "description": "Section position along the axis. Default the middle.",
          "required": false,
          "type": "number"
        },
        "other_geometry_id": {
          "description": "Second geometry for distance.",
          "required": false,
          "type": "string"
        },
        "plane": {
          "description": "Section plane normal axis. Default Z.",
          "enum": [
            "X",
            "Y",
            "Z"
          ],
          "required": false,
          "type": "string"
        }
      },
      "required": false,
      "type": "object"
    },
    "maxItems": 20,
    "required": false,
    "type": "array"
  }
}
```

## `process_mesh`

Action slug: `process-mesh`

Price: `3` credits

Repair and modify a mesh with ordered steps: welding, cleanup, hole filling that follows the surrounding curvature, self-intersection repair, simplification, smoothing, subdivision, watertight booleans, piece filtering, transforms, ambient occlusion and point sampling. Every result is checked for watertightness.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `geometry_id` | `string` | yes | geometry_id returned by inspect_geometry or an earlier action. |
| `name` | `string` | no | Readable name used in file names. |
| `preview` | `boolean` | no | Return a preview image of the result. Default true. |
| `steps` | `array` | yes | Steps to run in order. |

Sample parameters:

```json
{
  "geometry_id": "example geometry id",
  "name": "example name",
  "preview": true,
  "steps": [
    {
      "angle_deg": 1,
      "color": [
        1
      ],
      "count": 1,
      "factor": 0,
      "geometry_ids": [
        "example geometry id"
      ],
      "matrix": [
        1
      ],
      "max": [
        1
      ],
      "max_hole_edges": 3
    }
  ]
}
```

Generated JSON parameter schema:

```json
{
  "geometry_id": {
    "description": "geometry_id returned by inspect_geometry or an earlier action.",
    "required": true,
    "type": "string"
  },
  "name": {
    "description": "Readable name used in file names.",
    "required": false,
    "type": "string"
  },
  "preview": {
    "description": "Return a preview image of the result. Default true.",
    "required": false,
    "type": "boolean"
  },
  "steps": {
    "description": "Steps to run in order.",
    "items": {
      "description": "One processing step",
      "properties": {
        "angle_deg": {
          "description": "Rotation angle in degrees.",
          "required": false,
          "type": "number"
        },
        "color": {
          "description": "RGB from 0 to 1 for paint.",
          "items": {
            "description": "Component",
            "required": false,
            "type": "number"
          },
          "maxItems": 3,
          "minItems": 3,
          "required": false,
          "type": "array"
        },
        "count": {
          "description": "Points for farthest_point_downsample and sample_points, triangles for simplify, neighbors for outlier and normal steps, iterations for smooth and subdivide, rays for bake_ambient_occlusion.",
          "minimum": 1,
          "required": false,
          "type": "integer"
        },
        "factor": {
          "description": "Scale factor about the center.",
          "minimum": 0,
          "required": false,
          "type": "number"
        },
        "geometry_ids": {
          "description": "Other geometries for merge or boolean.",
          "items": {
            "description": "geometry_id",
            "required": false,
            "type": "string"
          },
          "maxItems": 20,
          "required": false,
          "type": "array"
        },
        "matrix": {
          "description": "Transform as 16 numbers, row by row, in the geometry units.",
          "items": {
            "description": "Matrix entry",
            "required": false,
            "type": "number"
          },
          "maxItems": 16,
          "minItems": 16,
          "required": false,
          "type": "array"
        },
        "max": {
          "description": "Upper corner for crop_box.",
          "items": {
            "description": "Component",
            "required": false,
            "type": "number"
          },
          "maxItems": 3,
          "minItems": 3,
          "required": false,
          "type": "array"
        },
        "max_hole_edges": {
          "description": "fill_holes: only fill holes with at most this many border edges. Default all.",
          "minimum": 3,
          "required": false,
          "type": "integer"
        },
        "min": {
          "description": "Lower corner for crop_box.",
          "items": {
            "description": "Component",
            "required": false,
            "type": "number"
          },
          "maxItems": 3,
          "minItems": 3,
          "required": false,
          "type": "array"
        },
        "mode": {
          "description": "fill_holes: smooth or flat. smooth: laplacian or taubin. subdivide: loop or midpoint. boolean: union, difference or intersection. sample_points: uniform or poisson.",
          "enum": [
            "smooth",
            "flat",
            "laplacian",
            "taubin",
            "loop",
            "midpoint",
            "union",
            "difference",
            "intersection",
            "uniform",
            "poisson"
          ],
          "required": false,
          "type": "string"
        },
        "operation": {
          "description": "Operation. Steps run in order; omitted settings are chosen from the data and reported back.",
          "enum": [
            "weld_vertices",
            "remove_duplicates",
            "remove_degenerate",
            "remove_non_manifold_edges",
            "orient_triangles",
            "fill_holes",
            "repair_self_intersections",
            "simplify",
            "cluster_simplify",
            "smooth",
            "subdivide",
            "boolean",
            "keep_largest_component",
            "remove_small_components",
            "crop_box",
            "transform",
            "translate",
            "rotate",
            "scale",
            "compute_normals",
            "bake_ambient_occlusion",
            "sample_points",
            "convex_hull",
            "paint"
          ],
          "required": true,
          "type": "string"
        },
        "ratio": {
          "description": "Fraction kept by random_downsample, or the standard deviation ratio for remove_statistical_outliers.",
          "minimum": 0,
          "required": false,
          "type": "number"
        },
        "size": {
          "description": "Voxel size, radius or tolerance in geometry units, depending on the operation.",
          "minimum": 0,
          "required": false,
          "type": "number"
        },
        "vector": {
          "description": "Offset for translate, axis for rotate, direction for orient_normals and hidden_point_removal.",
          "items": {
            "description": "Component",
            "required": false,
            "type": "number"
          },
          "maxItems": 3,
          "minItems": 3,
          "required": false,
          "type": "array"
        }
      },
      "required": false,
      "type": "object"
    },
    "maxItems": 30,
    "minItems": 1,
    "required": true,
    "type": "array"
  }
}
```

## `process_point_cloud`

Action slug: `process-point-cloud`

Price: `3` credits

Clean and prepare a point cloud with ordered steps: downsampling, outlier removal, normals, cropping, transforms, merging and keeping segment labels. Returns a new geometry and a per-step report.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `geometry_id` | `string` | yes | geometry_id returned by inspect_geometry or an earlier action. |
| `name` | `string` | no | Readable name used in file names. |
| `preview` | `boolean` | no | Return a preview image of the result. Default true. |
| `steps` | `array` | yes | Steps to run in order. |

Sample parameters:

```json
{
  "geometry_id": "example geometry id",
  "name": "example name",
  "preview": true,
  "steps": [
    {
      "angle_deg": 1,
      "color": [
        1
      ],
      "count": 1,
      "every_k": 2,
      "factor": 0,
      "geometry_ids": [
        "example geometry id"
      ],
      "labels": [
        "example label"
      ],
      "matrix": [
        1
      ]
    }
  ]
}
```

Generated JSON parameter schema:

```json
{
  "geometry_id": {
    "description": "geometry_id returned by inspect_geometry or an earlier action.",
    "required": true,
    "type": "string"
  },
  "name": {
    "description": "Readable name used in file names.",
    "required": false,
    "type": "string"
  },
  "preview": {
    "description": "Return a preview image of the result. Default true.",
    "required": false,
    "type": "boolean"
  },
  "steps": {
    "description": "Steps to run in order.",
    "items": {
      "description": "One processing step",
      "properties": {
        "angle_deg": {
          "description": "Rotation angle in degrees.",
          "required": false,
          "type": "number"
        },
        "color": {
          "description": "RGB from 0 to 1 for paint.",
          "items": {
            "description": "Component",
            "required": false,
            "type": "number"
          },
          "maxItems": 3,
          "minItems": 3,
          "required": false,
          "type": "array"
        },
        "count": {
          "description": "Points for farthest_point_downsample and sample_points, triangles for simplify, neighbors for outlier and normal steps, iterations for smooth and subdivide, rays for bake_ambient_occlusion.",
          "minimum": 1,
          "required": false,
          "type": "integer"
        },
        "every_k": {
          "description": "Keep every k-th point for uniform_downsample.",
          "minimum": 2,
          "required": false,
          "type": "integer"
        },
        "factor": {
          "description": "Scale factor about the center.",
          "minimum": 0,
          "required": false,
          "type": "number"
        },
        "geometry_ids": {
          "description": "Other geometries for merge or boolean.",
          "items": {
            "description": "geometry_id",
            "required": false,
            "type": "string"
          },
          "maxItems": 20,
          "required": false,
          "type": "array"
        },
        "labels": {
          "description": "Labels to keep for keep_labels, from segment_geometry.",
          "items": {
            "description": "Label",
            "maxLength": 100,
            "required": false,
            "type": "string"
          },
          "maxItems": 100,
          "required": false,
          "type": "array"
        },
        "matrix": {
          "description": "Transform as 16 numbers, row by row, in the geometry units.",
          "items": {
            "description": "Matrix entry",
            "required": false,
            "type": "number"
          },
          "maxItems": 16,
          "minItems": 16,
          "required": false,
          "type": "array"
        },
        "max": {
          "description": "Upper corner for crop_box.",
          "items": {
            "description": "Component",
            "required": false,
            "type": "number"
          },
          "maxItems": 3,
          "minItems": 3,
          "required": false,
          "type": "array"
        },
        "min": {
          "description": "Lower corner for crop_box.",
          "items": {
            "description": "Component",
            "required": false,
            "type": "number"
          },
          "maxItems": 3,
          "minItems": 3,
          "required": false,
          "type": "array"
        },
        "operation": {
          "description": "Operation. Steps run in order; omitted settings are chosen from the data and reported back.",
          "enum": [
            "voxel_downsample",
            "uniform_downsample",
            "random_downsample",
            "farthest_point_downsample",
            "remove_statistical_outliers",
            "remove_radius_outliers",
            "remove_non_finite",
            "estimate_normals",
            "orient_normals",
            "crop_box",
            "keep_labels",
            "hidden_point_removal",
            "transform",
            "translate",
            "rotate",
            "scale",
            "paint",
            "merge"
          ],
          "required": true,
          "type": "string"
        },
        "ratio": {
          "description": "Fraction kept by random_downsample, or the standard deviation ratio for remove_statistical_outliers.",
          "minimum": 0,
          "required": false,
          "type": "number"
        },
        "size": {
          "description": "Voxel size, radius or tolerance in geometry units, depending on the operation.",
          "minimum": 0,
          "required": false,
          "type": "number"
        },
        "vector": {
          "description": "Offset for translate, axis for rotate, direction for orient_normals and hidden_point_removal.",
          "items": {
            "description": "Component",
            "required": false,
            "type": "number"
          },
          "maxItems": 3,
          "minItems": 3,
          "required": false,
          "type": "array"
        }
      },
      "required": false,
      "type": "object"
    },
    "maxItems": 30,
    "minItems": 1,
    "required": true,
    "type": "array"
  }
}
```

## `reconstruct_surface`

Action slug: `reconstruct-surface`

Price: `8` credits

Build a mesh from a point cloud, or fuse RGB-D camera frames into a mesh. auto picks the method and settings from the data.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `camera` | `object` | no | rgbd_fusion: pinhole intrinsics in pixels. |
| `depth_max` | `number` | no | rgbd_fusion: ignore depth beyond this many meters. Default 3. |
| `depth_scale` | `number` | no | rgbd_fusion: depth units per meter. Default 1000. |
| `detail` | `string` | no | Surface detail for poisson and rgbd_fusion. Default medium. |
| `frames` | `array` | no | rgbd_fusion: color and depth image pairs in capture order. |
| `geometry_id` | `string` | no | Point cloud to reconstruct. Not used with rgbd_fusion. |
| `method` | `string` | no | Default auto. poisson gives a closed watertight surface, ball_pivoting keeps the original points, alpha_shape suits sparse data, rgbd_fusion integrates camera frames. |
| `name` | `string` | no | Readable name used in file names. |
| `preview` | `boolean` | no | Return a preview image of the result. Default true. |
| `radius` | `number` | no | ball_pivoting radius or alpha_shape alpha in geometry units. Default from point spacing. |
| `trim_low_density` | `number` | no | poisson: remove this fraction of the least supported surface, which opens holes. Default 0. |
| `units` | `string` | no | rgbd_fusion: units for the fused mesh. Default m. |

Sample parameters:

```json
{
  "camera": {
    "cx": 1,
    "cy": 1,
    "fx": 1,
    "fy": 1,
    "height": 1,
    "width": 1
  },
  "depth_max": 0,
  "depth_scale": 0,
  "detail": "low",
  "frames": [
    {
      "color_file_id": "example color file id",
      "depth_file_id": "example depth file id",
      "pose": [
        1
      ]
    }
  ],
  "geometry_id": "example geometry id",
  "method": "auto",
  "name": "example name"
}
```

Generated JSON parameter schema:

```json
{
  "camera": {
    "description": "rgbd_fusion: pinhole intrinsics in pixels.",
    "properties": {
      "cx": {
        "description": "Principal point x.",
        "required": true,
        "type": "number"
      },
      "cy": {
        "description": "Principal point y.",
        "required": true,
        "type": "number"
      },
      "fx": {
        "description": "Focal length x.",
        "required": true,
        "type": "number"
      },
      "fy": {
        "description": "Focal length y.",
        "required": true,
        "type": "number"
      },
      "height": {
        "description": "Image height.",
        "minimum": 1,
        "required": true,
        "type": "integer"
      },
      "width": {
        "description": "Image width.",
        "minimum": 1,
        "required": true,
        "type": "integer"
      }
    },
    "required": false,
    "type": "object"
  },
  "depth_max": {
    "description": "rgbd_fusion: ignore depth beyond this many meters. Default 3.",
    "minimum": 0,
    "required": false,
    "type": "number"
  },
  "depth_scale": {
    "description": "rgbd_fusion: depth units per meter. Default 1000.",
    "minimum": 0,
    "required": false,
    "type": "number"
  },
  "detail": {
    "description": "Surface detail for poisson and rgbd_fusion. Default medium.",
    "enum": [
      "low",
      "medium",
      "high"
    ],
    "required": false,
    "type": "string"
  },
  "frames": {
    "description": "rgbd_fusion: color and depth image pairs in capture order.",
    "items": {
      "description": "One RGB-D frame",
      "properties": {
        "color_file_id": {
          "description": "Color image File Manager ID.",
          "required": true,
          "type": "string"
        },
        "depth_file_id": {
          "description": "16-bit depth image File Manager ID.",
          "required": true,
          "type": "string"
        },
        "pose": {
          "description": "Camera-to-world transform as 16 numbers, row by row. Omit to estimate from the images.",
          "items": {
            "description": "Matrix entry",
            "required": false,
            "type": "number"
          },
          "maxItems": 16,
          "minItems": 16,
          "required": false,
          "type": "array"
        }
      },
      "required": false,
      "type": "object"
    },
    "maxItems": 500,
    "required": false,
    "type": "array"
  },
  "geometry_id": {
    "description": "Point cloud to reconstruct. Not used with rgbd_fusion.",
    "required": false,
    "type": "string"
  },
  "method": {
    "description": "Default auto. poisson gives a closed watertight surface, ball_pivoting keeps the original points, alpha_shape suits sparse data, rgbd_fusion integrates camera frames.",
    "enum": [
      "auto",
      "poisson",
      "ball_pivoting",
      "alpha_shape",
      "rgbd_fusion"
    ],
    "required": false,
    "type": "string"
  },
  "name": {
    "description": "Readable name used in file names.",
    "required": false,
    "type": "string"
  },
  "preview": {
    "description": "Return a preview image of the result. Default true.",
    "required": false,
    "type": "boolean"
  },
  "radius": {
    "description": "ball_pivoting radius or alpha_shape alpha in geometry units. Default from point spacing.",
    "minimum": 0,
    "required": false,
    "type": "number"
  },
  "trim_low_density": {
    "description": "poisson: remove this fraction of the least supported surface, which opens holes. Default 0.",
    "maximum": 0.5,
    "minimum": 0,
    "required": false,
    "type": "number"
  },
  "units": {
    "description": "rgbd_fusion: units for the fused mesh. Default m.",
    "enum": [
      "mm",
      "cm",
      "m",
      "in"
    ],
    "required": false,
    "type": "string"
  }
}
```

## `register_geometry`

Action slug: `register-geometry`

Price: `5` credits

Align scans to a target automatically (feature matching, then ICP). Returns the transform, fit quality, aligned geometries, an overlay image, and a warning when a symmetric part also fits flipped.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `apply` | `boolean` | no | Also return the aligned sources as new geometries. Default true. |
| `extra_source_geometry_ids` | `array` | no | More scans, each aligned to the target the same way. |
| `initial_transform` | `array` | no | Transform as 16 numbers, row by row, in the geometry units. |
| `max_distance` | `number` | no | Largest point pair distance to trust, in target units. Default from point spacing. |
| `method` | `string` | no | Default auto: global feature matching, then point-to-plane ICP. ICP options refine from initial_transform. |
| `source_geometry_id` | `string` | yes | Geometry to move. |
| `target_geometry_id` | `string` | yes | Geometry to align to. |

Sample parameters:

```json
{
  "apply": true,
  "extra_source_geometry_ids": [
    "example extra source geometry id"
  ],
  "initial_transform": [
    1
  ],
  "max_distance": 0,
  "method": "auto",
  "source_geometry_id": "example source geometry id",
  "target_geometry_id": "example target geometry id"
}
```

Generated JSON parameter schema:

```json
{
  "apply": {
    "description": "Also return the aligned sources as new geometries. Default true.",
    "required": false,
    "type": "boolean"
  },
  "extra_source_geometry_ids": {
    "description": "More scans, each aligned to the target the same way.",
    "items": {
      "description": "geometry_id",
      "required": false,
      "type": "string"
    },
    "maxItems": 50,
    "required": false,
    "type": "array"
  },
  "initial_transform": {
    "description": "Transform as 16 numbers, row by row, in the geometry units.",
    "items": {
      "description": "Matrix entry",
      "required": false,
      "type": "number"
    },
    "maxItems": 16,
    "minItems": 16,
    "required": false,
    "type": "array"
  },
  "max_distance": {
    "description": "Largest point pair distance to trust, in target units. Default from point spacing.",
    "minimum": 0,
    "required": false,
    "type": "number"
  },
  "method": {
    "description": "Default auto: global feature matching, then point-to-plane ICP. ICP options refine from initial_transform.",
    "enum": [
      "auto",
      "icp_point_to_point",
      "icp_point_to_plane",
      "icp_colored",
      "icp_generalized"
    ],
    "required": false,
    "type": "string"
  },
  "source_geometry_id": {
    "description": "Geometry to move.",
    "required": true,
    "type": "string"
  },
  "target_geometry_id": {
    "description": "Geometry to align to.",
    "required": true,
    "type": "string"
  }
}
```

## `render_geometry`

Action slug: `render-geometry`

Price: `2` credits

Render PNG images of one or more geometries together, colored by their own colors (deviation maps, labels), height, normals or a uniform color.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `color_by` | `string` | no | Default natural: stored colors such as deviation maps and labels. |
| `direction` | `array` | no | Custom view direction from the geometry toward the camera. |
| `geometry_ids` | `array` | yes | Geometries to draw in one scene. |
| `height_px` | `integer` | no | Image height. Default 768. |
| `point_size` | `number` | no | Point size in pixels for point clouds. Default 2. |
| `views` | `array` | no | Views to render. Default iso. |
| `width_px` | `integer` | no | Image width. Default 1024. |

Sample parameters:

```json
{
  "color_by": "natural",
  "direction": [
    1
  ],
  "geometry_ids": [
    "example geometry id"
  ],
  "height_px": 256,
  "point_size": 1,
  "views": [
    "iso"
  ],
  "width_px": 256
}
```

Generated JSON parameter schema:

```json
{
  "color_by": {
    "description": "Default natural: stored colors such as deviation maps and labels.",
    "enum": [
      "natural",
      "height",
      "normals",
      "uniform"
    ],
    "required": false,
    "type": "string"
  },
  "direction": {
    "description": "Custom view direction from the geometry toward the camera.",
    "items": {
      "description": "Component",
      "required": false,
      "type": "number"
    },
    "maxItems": 3,
    "minItems": 3,
    "required": false,
    "type": "array"
  },
  "geometry_ids": {
    "description": "Geometries to draw in one scene.",
    "items": {
      "description": "geometry_id",
      "required": false,
      "type": "string"
    },
    "maxItems": 10,
    "minItems": 1,
    "required": true,
    "type": "array"
  },
  "height_px": {
    "description": "Image height. Default 768.",
    "maximum": 2048,
    "minimum": 256,
    "required": false,
    "type": "integer"
  },
  "point_size": {
    "description": "Point size in pixels for point clouds. Default 2.",
    "maximum": 10,
    "minimum": 1,
    "required": false,
    "type": "number"
  },
  "views": {
    "description": "Views to render. Default iso.",
    "items": {
      "description": "View",
      "enum": [
        "iso",
        "top",
        "bottom",
        "front",
        "back",
        "left",
        "right"
      ],
      "required": false,
      "type": "string"
    },
    "maxItems": 7,
    "required": false,
    "type": "array"
  },
  "width_px": {
    "description": "Image width. Default 1024.",
    "maximum": 2048,
    "minimum": 256,
    "required": false,
    "type": "integer"
  }
}
```

## `run_script`

Action slug: `run-script`

Price: `5` credits

Run custom Open3D Python on your geometries for anything the other actions do not cover. Inputs are variables; publish(name, geometry) returns new geometries and report({...}) returns values.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `inputs` | `array` | no | Geometries loaded as Open3D objects under these variable names. |
| `script` | `string` | yes | Python with o3d (open3d) and np (numpy) preloaded; scipy and manifold3d importable. No network access. |

Sample parameters:

```json
{
  "inputs": [
    {
      "geometry_id": "example geometry id",
      "name": "example name"
    }
  ],
  "script": "example script"
}
```

Generated JSON parameter schema:

```json
{
  "inputs": {
    "description": "Geometries loaded as Open3D objects under these variable names.",
    "items": {
      "description": "One input",
      "properties": {
        "geometry_id": {
          "description": "geometry_id to load.",
          "required": true,
          "type": "string"
        },
        "name": {
          "description": "Python variable name.",
          "maxLength": 64,
          "required": true,
          "type": "string"
        }
      },
      "required": false,
      "type": "object"
    },
    "maxItems": 20,
    "required": false,
    "type": "array"
  },
  "script": {
    "description": "Python with o3d (open3d) and np (numpy) preloaded; scipy and manifold3d importable. No network access.",
    "required": true,
    "type": "string"
  }
}
```

## `segment_geometry`

Action slug: `segment-geometry`

Price: `5` credits

Split a point cloud or mesh into labeled parts: planes, flat patches, clusters, connected pieces, AI scene labels (wall, floor, table, road, building, car and more) or AI 3D object boxes. Returns a labeled geometry for keep_labels, a per-segment summary and a colored preview.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `distance_threshold` | `number` | no | planes: distance to count as on a plane. clusters: neighbor distance. Default from point spacing. |
| `geometry_id` | `string` | yes | geometry_id returned by inspect_geometry or an earlier action. |
| `max_segments` | `integer` | no | Maximum planes, patches, clusters or pieces. Default 10. |
| `method` | `string` | yes | planes, planar_patches, clusters, connected_components, semantic (AI labels per point) or objects (AI 3D boxes). |
| `min_confidence` | `number` | no | objects: lowest box confidence to return. Default 0.5. |
| `min_points` | `integer` | no | Smallest segment to keep. Default 50. |
| `model` | `string` | no | Override the model chosen from scene. |
| `name` | `string` | no | Readable name used in file names. |
| `preview` | `boolean` | no | Return a preview image of the result. Default true. |
| `scene` | `string` | no | How the scan was captured; picks the AI model. indoor_room: rooms and buildings. outdoor_street: street-level mobile or terrestrial scans. vehicle_lidar: one sweep from a car-mounted spinning LiDAR with the sensor at the origin (needed for objects). |

Sample parameters:

```json
{
  "distance_threshold": 0,
  "geometry_id": "example geometry id",
  "max_segments": 1,
  "method": "planes",
  "min_confidence": 0,
  "min_points": 1,
  "model": "randlanet_s3dis",
  "name": "example name"
}
```

Generated JSON parameter schema:

```json
{
  "distance_threshold": {
    "description": "planes: distance to count as on a plane. clusters: neighbor distance. Default from point spacing.",
    "minimum": 0,
    "required": false,
    "type": "number"
  },
  "geometry_id": {
    "description": "geometry_id returned by inspect_geometry or an earlier action.",
    "required": true,
    "type": "string"
  },
  "max_segments": {
    "description": "Maximum planes, patches, clusters or pieces. Default 10.",
    "maximum": 200,
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "method": {
    "description": "planes, planar_patches, clusters, connected_components, semantic (AI labels per point) or objects (AI 3D boxes).",
    "enum": [
      "planes",
      "planar_patches",
      "clusters",
      "connected_components",
      "semantic",
      "objects"
    ],
    "required": true,
    "type": "string"
  },
  "min_confidence": {
    "description": "objects: lowest box confidence to return. Default 0.5.",
    "maximum": 1,
    "minimum": 0,
    "required": false,
    "type": "number"
  },
  "min_points": {
    "description": "Smallest segment to keep. Default 50.",
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "model": {
    "description": "Override the model chosen from scene.",
    "enum": [
      "randlanet_s3dis",
      "kpconv_s3dis",
      "pointtransformer_s3dis",
      "sparseconvunet_scannet",
      "randlanet_semantickitti",
      "kpconv_semantickitti",
      "randlanet_toronto3d",
      "kpconv_toronto3d",
      "randlanet_semantic3d",
      "randlanet_parislille3d",
      "kpconv_parislille3d",
      "pointpillars_kitti",
      "pointpillars_waymo",
      "pointrcnn_kitti"
    ],
    "required": false,
    "type": "string"
  },
  "name": {
    "description": "Readable name used in file names.",
    "required": false,
    "type": "string"
  },
  "preview": {
    "description": "Return a preview image of the result. Default true.",
    "required": false,
    "type": "boolean"
  },
  "scene": {
    "description": "How the scan was captured; picks the AI model. indoor_room: rooms and buildings. outdoor_street: street-level mobile or terrestrial scans. vehicle_lidar: one sweep from a car-mounted spinning LiDAR with the sensor at the origin (needed for objects).",
    "enum": [
      "indoor_room",
      "outdoor_street",
      "vehicle_lidar"
    ],
    "required": false,
    "type": "string"
  }
}
```
