# Parametric Part Designer Schema

This generated reference belongs to the adjacent `SKILL.md`. Use it for exact action names, action slugs, parameter summaries, sample parameters, and generated JSON parameter schemas.

Product slug: `parametric-part-designer`

x402 availability: not enabled for this product.

## `build_part`

Action slug: `build-part`

Price: `5` credits

Build a new part from CadQuery Python or a built-in template. Returns validated measurements, a hole table, check results, preview images and the requested files in one response. Script errors return the failing line and a specific fix.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `checks` | `array` | no | Expected results to verify after building; each returns passed true or false with the measured value. hole_diameter passes when at least one hole has that diameter. |
| `export_formats` | `array` | no | Files to produce. Default step and stl. |
| `name` | `string` | no | Readable part name used in file names. |
| `parameters` | `array` | no | Parameter overrides by name. Names must match top-level assignments in the script or template; unknown names are rejected with the valid names. Set exactly one of value, text or flag. |
| `script` | `string` | no | CadQuery Python; cq is preloaded. Publish with show_object(shape, name='body') or assign the final shape to result. Top-level number, string and boolean assignments become parameters. Several show_object calls or a cq.Assembly make a multi-body part. Give script or template_id. |
| `template_id` | `string` | no | Built-in template to build. Give script or template_id. |
| `units` | `string` | no | Units for all lengths in the script, parameters, checks and results. Default mm. |
| `views` | `array` | no | Preview images to return. Default iso, top and front. |

Sample parameters:

```json
{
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
```

Generated JSON parameter schema:

```json
{
  "checks": {
    "description": "Expected results to verify after building; each returns passed true or false with the measured value. hole_diameter passes when at least one hole has that diameter.",
    "items": {
      "description": "One expected result",
      "properties": {
        "body": {
          "description": "Body name to check. Default: the whole part.",
          "maxLength": 100,
          "required": false,
          "type": "string"
        },
        "expected": {
          "description": "Expected value in the part units; 1 means true for is_valid.",
          "required": true,
          "type": "number"
        },
        "quantity": {
          "description": "What to measure.",
          "enum": [
            "size_x",
            "size_y",
            "size_z",
            "volume",
            "surface_area",
            "solid_count",
            "hole_count",
            "hole_diameter",
            "center_of_mass_x",
            "center_of_mass_y",
            "center_of_mass_z",
            "is_valid"
          ],
          "required": true,
          "type": "string"
        },
        "tolerance": {
          "description": "Allowed difference. Default 0.01 in part units, 0 for counts.",
          "minimum": 0,
          "required": false,
          "type": "number"
        }
      },
      "required": false,
      "type": "object"
    },
    "maxItems": 50,
    "required": false,
    "type": "array"
  },
  "export_formats": {
    "description": "Files to produce. Default step and stl.",
    "items": {
      "description": "Format",
      "enum": [
        "step",
        "stl",
        "3mf",
        "glb",
        "gltf",
        "brep",
        "amf",
        "vrml",
        "vtp",
        "dxf",
        "svg"
      ],
      "required": false,
      "type": "string"
    },
    "maxItems": 11,
    "required": false,
    "type": "array"
  },
  "name": {
    "description": "Readable part name used in file names.",
    "required": false,
    "type": "string"
  },
  "parameters": {
    "description": "Parameter overrides by name. Names must match top-level assignments in the script or template; unknown names are rejected with the valid names. Set exactly one of value, text or flag.",
    "items": {
      "description": "One parameter override",
      "properties": {
        "flag": {
          "description": "Boolean value.",
          "required": false,
          "type": "boolean"
        },
        "name": {
          "description": "Parameter name as assigned in the script, e.g. thickness.",
          "maxLength": 100,
          "required": true,
          "type": "string"
        },
        "text": {
          "description": "String value, e.g. label text.",
          "maxLength": 200,
          "required": false,
          "type": "string"
        },
        "value": {
          "description": "Numeric value: lengths in the part units, angles in degrees.",
          "required": false,
          "type": "number"
        }
      },
      "required": false,
      "type": "object"
    },
    "maxItems": 100,
    "required": false,
    "type": "array"
  },
  "script": {
    "description": "CadQuery Python; cq is preloaded. Publish with show_object(shape, name='body') or assign the final shape to result. Top-level number, string and boolean assignments become parameters. Several show_object calls or a cq.Assembly make a multi-body part. Give script or template_id.",
    "required": false,
    "type": "string"
  },
  "template_id": {
    "description": "Built-in template to build. Give script or template_id.",
    "enum": [
      "mounting_plate",
      "l_bracket",
      "u_bracket",
      "enclosure",
      "enclosure_lid",
      "spacer",
      "standoff",
      "flange",
      "shaft_collar",
      "pipe_clamp",
      "knob",
      "cable_clip"
    ],
    "required": false,
    "type": "string"
  },
  "units": {
    "description": "Units for all lengths in the script, parameters, checks and results. Default mm.",
    "enum": [
      "mm",
      "cm",
      "m",
      "in"
    ],
    "required": false,
    "type": "string"
  },
  "views": {
    "description": "Preview images to return. Default iso, top and front.",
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
  }
}
```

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

## `export_part`

Action slug: `export-part`

Price: `3` credits

Export a part revision with explicit mesh accuracy. Mesh files report triangle count and watertightness. dxf is the cross section at section_offset along the projection axis; svg is a line drawing of the projection view.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `angular_tolerance_deg` | `number` | no | Maximum angle between adjacent mesh facets in degrees. Default 5. |
| `bodies` | `array` | no | Body names to include. Default: all bodies. |
| `filename` | `string` | no | Base file name without folder or extension. |
| `formats` | `array` | yes | Formats to export. |
| `linear_tolerance` | `number` | no | Maximum mesh deviation from the true surface in part units. Default 1 percent of the part size, at most 0.1 mm. |
| `part_id` | `string` | yes | Part identifier returned by build_part or import_part. |
| `projection` | `string` | no | View for svg and section axis for dxf. Default top. |
| `revision` | `integer` | no | Revision number. Default: the latest revision. |
| `section_offset` | `number` | no | dxf section position along the projection axis in part units. Default: the middle. |

Sample parameters:

```json
{
  "angular_tolerance_deg": 0.5,
  "bodies": [
    "example bodie"
  ],
  "filename": "example filename",
  "formats": [
    "step"
  ],
  "linear_tolerance": 0.0001,
  "part_id": "example part id",
  "projection": "iso",
  "revision": 1
}
```

Generated JSON parameter schema:

```json
{
  "angular_tolerance_deg": {
    "description": "Maximum angle between adjacent mesh facets in degrees. Default 5.",
    "maximum": 45,
    "minimum": 0.5,
    "required": false,
    "type": "number"
  },
  "bodies": {
    "description": "Body names to include. Default: all bodies.",
    "items": {
      "description": "Body name",
      "maxLength": 100,
      "required": false,
      "type": "string"
    },
    "maxItems": 100,
    "required": false,
    "type": "array"
  },
  "filename": {
    "description": "Base file name without folder or extension.",
    "required": false,
    "type": "string"
  },
  "formats": {
    "description": "Formats to export.",
    "items": {
      "description": "Format",
      "enum": [
        "step",
        "stl",
        "3mf",
        "glb",
        "gltf",
        "brep",
        "amf",
        "vrml",
        "vtp",
        "dxf",
        "svg"
      ],
      "required": false,
      "type": "string"
    },
    "maxItems": 11,
    "minItems": 1,
    "required": true,
    "type": "array"
  },
  "linear_tolerance": {
    "description": "Maximum mesh deviation from the true surface in part units. Default 1 percent of the part size, at most 0.1 mm.",
    "minimum": 0.0001,
    "required": false,
    "type": "number"
  },
  "part_id": {
    "description": "Part identifier returned by build_part or import_part.",
    "required": true,
    "type": "string"
  },
  "projection": {
    "description": "View for svg and section axis for dxf. Default top.",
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
  "revision": {
    "description": "Revision number. Default: the latest revision.",
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "section_offset": {
    "description": "dxf section position along the projection axis in part units. Default: the middle.",
    "required": false,
    "type": "number"
  }
}
```

## `get_part`

Action slug: `get-part`

Price: `0` credits

Get a part with its revision history, script, parameter values, latest measurements and files. Free.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `part_id` | `string` | yes | Part identifier returned by build_part or import_part. |
| `revision` | `integer` | no | Revision number. Default: the latest revision. |

Sample parameters:

```json
{
  "part_id": "example part id",
  "revision": 1
}
```

Generated JSON parameter schema:

```json
{
  "part_id": {
    "description": "Part identifier returned by build_part or import_part.",
    "required": true,
    "type": "string"
  },
  "revision": {
    "description": "Revision number. Default: the latest revision.",
    "minimum": 1,
    "required": false,
    "type": "integer"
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

## `import_part`

Action slug: `import-part`

Price: `5` credits

Import a STEP, BREP or DXF file as a new part to measure, render, export or modify with a script. STEP assemblies keep body names and colors; DXF files become flat profiles.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `checks` | `array` | no | Expected results to verify after building; each returns passed true or false with the measured value. hole_diameter passes when at least one hole has that diameter. |
| `export_formats` | `array` | no | Files to produce. Default step and stl. |
| `file_id` | `string` | yes | File Manager ID of a .step, .stp, .brep or .dxf file. |
| `name` | `string` | no | Readable part name used in file names. |
| `units` | `string` | no | Units of the file. STEP declares its own; needed for BREP and DXF. Default mm. |
| `views` | `array` | no | Preview images to return. Default iso, top and front. |

Sample parameters:

```json
{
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
  "file_id": "example file id",
  "name": "example name",
  "units": "mm",
  "views": [
    "iso"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "checks": {
    "description": "Expected results to verify after building; each returns passed true or false with the measured value. hole_diameter passes when at least one hole has that diameter.",
    "items": {
      "description": "One expected result",
      "properties": {
        "body": {
          "description": "Body name to check. Default: the whole part.",
          "maxLength": 100,
          "required": false,
          "type": "string"
        },
        "expected": {
          "description": "Expected value in the part units; 1 means true for is_valid.",
          "required": true,
          "type": "number"
        },
        "quantity": {
          "description": "What to measure.",
          "enum": [
            "size_x",
            "size_y",
            "size_z",
            "volume",
            "surface_area",
            "solid_count",
            "hole_count",
            "hole_diameter",
            "center_of_mass_x",
            "center_of_mass_y",
            "center_of_mass_z",
            "is_valid"
          ],
          "required": true,
          "type": "string"
        },
        "tolerance": {
          "description": "Allowed difference. Default 0.01 in part units, 0 for counts.",
          "minimum": 0,
          "required": false,
          "type": "number"
        }
      },
      "required": false,
      "type": "object"
    },
    "maxItems": 50,
    "required": false,
    "type": "array"
  },
  "export_formats": {
    "description": "Files to produce. Default step and stl.",
    "items": {
      "description": "Format",
      "enum": [
        "step",
        "stl",
        "3mf",
        "glb",
        "gltf",
        "brep",
        "amf",
        "vrml",
        "vtp",
        "dxf",
        "svg"
      ],
      "required": false,
      "type": "string"
    },
    "maxItems": 11,
    "required": false,
    "type": "array"
  },
  "file_id": {
    "description": "File Manager ID of a .step, .stp, .brep or .dxf file.",
    "required": true,
    "type": "string"
  },
  "name": {
    "description": "Readable part name used in file names.",
    "required": false,
    "type": "string"
  },
  "units": {
    "description": "Units of the file. STEP declares its own; needed for BREP and DXF. Default mm.",
    "enum": [
      "mm",
      "cm",
      "m",
      "in"
    ],
    "required": false,
    "type": "string"
  },
  "views": {
    "description": "Preview images to return. Default iso, top and front.",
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
  }
}
```

## `list_parts`

Action slug: `list-parts`

Price: `0` credits

List your parts, newest first. Free.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `cursor` | `string` | no | next_cursor from the previous response. |
| `limit` | `integer` | no | Maximum results. Default 20. |

Sample parameters:

```json
{
  "cursor": "example cursor",
  "limit": 1
}
```

Generated JSON parameter schema:

```json
{
  "cursor": {
    "description": "next_cursor from the previous response.",
    "required": false,
    "type": "string"
  },
  "limit": {
    "description": "Maximum results. Default 20.",
    "maximum": 100,
    "minimum": 1,
    "required": false,
    "type": "integer"
  }
}
```

## `list_templates`

Action slug: `list-templates`

Price: `0` credits

List the built-in part templates with every parameter, its default, unit and allowed range. Free.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `template_id` | `string` | no | Return only this template, including its full script. |

Sample parameters:

```json
{
  "template_id": "mounting_plate"
}
```

Generated JSON parameter schema:

```json
{
  "template_id": {
    "description": "Return only this template, including its full script.",
    "enum": [
      "mounting_plate",
      "l_bracket",
      "u_bracket",
      "enclosure",
      "enclosure_lid",
      "spacer",
      "standoff",
      "flange",
      "shaft_collar",
      "pipe_clamp",
      "knob",
      "cable_clip"
    ],
    "required": false,
    "type": "string"
  }
}
```

## `measure_part`

Action slug: `measure-part`

Price: `2` credits

Measure a part precisely: size and mass properties, hole table, clearance or interference between bodies, distances between features, and cross sections.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `measurements` | `array` | no | Measurements to take. Default overview. |
| `part_id` | `string` | yes | Part identifier returned by build_part or import_part. |
| `revision` | `integer` | no | Revision number. Default: the latest revision. |

Sample parameters:

```json
{
  "measurements": [
    {
      "body_a": "example body a",
      "body_b": "example body b",
      "density": 0,
      "kind": "overview",
      "offset": 1,
      "plane": "X",
      "selector_a": "example selector a",
      "selector_b": "example selector b"
    }
  ],
  "part_id": "example part id",
  "revision": 1
}
```

Generated JSON parameter schema:

```json
{
  "measurements": {
    "description": "Measurements to take. Default overview.",
    "items": {
      "description": "One measurement",
      "properties": {
        "body_a": {
          "description": "First body name (also limits holes and mass_properties to that body).",
          "maxLength": 100,
          "required": false,
          "type": "string"
        },
        "body_b": {
          "description": "Second body name for clearance.",
          "maxLength": 100,
          "required": false,
          "type": "string"
        },
        "density": {
          "description": "Density in g/cm3 for mass_properties. Default 1.",
          "minimum": 0,
          "required": false,
          "type": "number"
        },
        "kind": {
          "description": "overview: size, volume, area, center of mass, validity per body. mass_properties: mass and inertia from density. holes: diameter, depth, axis, position, through and counterbores. clearance: interfering, touching or clear with overlap volume and minimum gap for body_a and body_b, or every pair when both are omitted. distance: minimum distance between selector_a and selector_b. section: area, perimeter and an outline SVG where a plane cuts the part.",
          "enum": [
            "overview",
            "mass_properties",
            "holes",
            "clearance",
            "distance",
            "section"
          ],
          "required": true,
          "type": "string"
        },
        "offset": {
          "description": "Section position along the axis in part units. Default: the part's middle.",
          "required": false,
          "type": "number"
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
        },
        "selector_a": {
          "description": "CadQuery selector for the first feature, e.g. >Z for the top face.",
          "maxLength": 200,
          "required": false,
          "type": "string"
        },
        "selector_b": {
          "description": "CadQuery selector for the second feature, e.g. <Z.",
          "maxLength": 200,
          "required": false,
          "type": "string"
        },
        "target": {
          "description": "What the selectors pick. Default faces.",
          "enum": [
            "faces",
            "edges",
            "vertices",
            "solids"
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
  },
  "part_id": {
    "description": "Part identifier returned by build_part or import_part.",
    "required": true,
    "type": "string"
  },
  "revision": {
    "description": "Revision number. Default: the latest revision.",
    "minimum": 1,
    "required": false,
    "type": "integer"
  }
}
```

## `render_part`

Action slug: `render-part`

Price: `2` credits

Render PNG images of a part: shaded views, line drawings with hidden edges, a section view or a custom camera direction.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `direction` | `array` | no | Custom view direction from the part toward the camera, e.g. [1, -1, 1]. |
| `height_px` | `integer` | no | Image height. Default 768. |
| `highlight_bodies` | `array` | no | Body names drawn in an accent color. |
| `part_id` | `string` | yes | Part identifier returned by build_part or import_part. |
| `revision` | `integer` | no | Revision number. Default: the latest revision. |
| `section_offset` | `number` | no | Section position along section_plane in part units. Default: the middle. |
| `section_plane` | `string` | no | Cut the part along this axis before rendering. |
| `show_hidden_edges` | `boolean` | no | Draw hidden edges dashed in the lines style. Default false. |
| `style` | `string` | no | shaded or lines (engineering line drawing). Default shaded. |
| `views` | `array` | no | Views to render. Default iso. |
| `width_px` | `integer` | no | Image width. Default 1024. |

Sample parameters:

```json
{
  "direction": [
    1
  ],
  "height_px": 256,
  "highlight_bodies": [
    "example highlight bodie"
  ],
  "part_id": "example part id",
  "revision": 1,
  "section_offset": 1,
  "section_plane": "X",
  "show_hidden_edges": true
}
```

Generated JSON parameter schema:

```json
{
  "direction": {
    "description": "Custom view direction from the part toward the camera, e.g. [1, -1, 1].",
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
  "height_px": {
    "description": "Image height. Default 768.",
    "maximum": 2048,
    "minimum": 256,
    "required": false,
    "type": "integer"
  },
  "highlight_bodies": {
    "description": "Body names drawn in an accent color.",
    "items": {
      "description": "Body name",
      "maxLength": 100,
      "required": false,
      "type": "string"
    },
    "maxItems": 50,
    "required": false,
    "type": "array"
  },
  "part_id": {
    "description": "Part identifier returned by build_part or import_part.",
    "required": true,
    "type": "string"
  },
  "revision": {
    "description": "Revision number. Default: the latest revision.",
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "section_offset": {
    "description": "Section position along section_plane in part units. Default: the middle.",
    "required": false,
    "type": "number"
  },
  "section_plane": {
    "description": "Cut the part along this axis before rendering.",
    "enum": [
      "X",
      "Y",
      "Z"
    ],
    "required": false,
    "type": "string"
  },
  "show_hidden_edges": {
    "description": "Draw hidden edges dashed in the lines style. Default false.",
    "required": false,
    "type": "boolean"
  },
  "style": {
    "description": "shaded or lines (engineering line drawing). Default shaded.",
    "enum": [
      "shaded",
      "lines"
    ],
    "required": false,
    "type": "string"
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

## `revise_part`

Action slug: `revise-part`

Price: `5` credits

Create a new revision by changing parameters, replacing the script, or both. Earlier revisions stay unchanged. Returns measurements, checks, previews and the changes from the base revision.

Parameters:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `base_revision` | `integer` | no | Revision to start from. Default: the latest. |
| `checks` | `array` | no | Expected results to verify after building; each returns passed true or false with the measured value. hole_diameter passes when at least one hole has that diameter. |
| `export_formats` | `array` | no | Files to produce. Default step and stl. |
| `parameters` | `array` | no | Parameter overrides by name. Names must match top-level assignments in the script or template; unknown names are rejected with the valid names. Set exactly one of value, text or flag. |
| `part_id` | `string` | yes | Part identifier returned by build_part or import_part. |
| `script` | `string` | no | Full replacement script. For imported parts the variable imported holds the imported shape (flat DXF profiles are ready to extrude, e.g. result = imported.extrude(5)). Omit to keep the base script. |
| `views` | `array` | no | Preview images to return. Default iso, top and front. |

Sample parameters:

```json
{
  "base_revision": 1,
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
  "parameters": [
    {
      "flag": true,
      "name": "example name",
      "text": "example text",
      "value": 1
    }
  ],
  "part_id": "example part id",
  "script": "example script",
  "views": [
    "iso"
  ]
}
```

Generated JSON parameter schema:

```json
{
  "base_revision": {
    "description": "Revision to start from. Default: the latest.",
    "minimum": 1,
    "required": false,
    "type": "integer"
  },
  "checks": {
    "description": "Expected results to verify after building; each returns passed true or false with the measured value. hole_diameter passes when at least one hole has that diameter.",
    "items": {
      "description": "One expected result",
      "properties": {
        "body": {
          "description": "Body name to check. Default: the whole part.",
          "maxLength": 100,
          "required": false,
          "type": "string"
        },
        "expected": {
          "description": "Expected value in the part units; 1 means true for is_valid.",
          "required": true,
          "type": "number"
        },
        "quantity": {
          "description": "What to measure.",
          "enum": [
            "size_x",
            "size_y",
            "size_z",
            "volume",
            "surface_area",
            "solid_count",
            "hole_count",
            "hole_diameter",
            "center_of_mass_x",
            "center_of_mass_y",
            "center_of_mass_z",
            "is_valid"
          ],
          "required": true,
          "type": "string"
        },
        "tolerance": {
          "description": "Allowed difference. Default 0.01 in part units, 0 for counts.",
          "minimum": 0,
          "required": false,
          "type": "number"
        }
      },
      "required": false,
      "type": "object"
    },
    "maxItems": 50,
    "required": false,
    "type": "array"
  },
  "export_formats": {
    "description": "Files to produce. Default step and stl.",
    "items": {
      "description": "Format",
      "enum": [
        "step",
        "stl",
        "3mf",
        "glb",
        "gltf",
        "brep",
        "amf",
        "vrml",
        "vtp",
        "dxf",
        "svg"
      ],
      "required": false,
      "type": "string"
    },
    "maxItems": 11,
    "required": false,
    "type": "array"
  },
  "parameters": {
    "description": "Parameter overrides by name. Names must match top-level assignments in the script or template; unknown names are rejected with the valid names. Set exactly one of value, text or flag.",
    "items": {
      "description": "One parameter override",
      "properties": {
        "flag": {
          "description": "Boolean value.",
          "required": false,
          "type": "boolean"
        },
        "name": {
          "description": "Parameter name as assigned in the script, e.g. thickness.",
          "maxLength": 100,
          "required": true,
          "type": "string"
        },
        "text": {
          "description": "String value, e.g. label text.",
          "maxLength": 200,
          "required": false,
          "type": "string"
        },
        "value": {
          "description": "Numeric value: lengths in the part units, angles in degrees.",
          "required": false,
          "type": "number"
        }
      },
      "required": false,
      "type": "object"
    },
    "maxItems": 100,
    "required": false,
    "type": "array"
  },
  "part_id": {
    "description": "Part identifier returned by build_part or import_part.",
    "required": true,
    "type": "string"
  },
  "script": {
    "description": "Full replacement script. For imported parts the variable imported holds the imported shape (flat DXF profiles are ready to extrude, e.g. result = imported.extrude(5)). Omit to keep the base script.",
    "required": false,
    "type": "string"
  },
  "views": {
    "description": "Preview images to return. Default iso, top and front.",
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
  }
}
```
