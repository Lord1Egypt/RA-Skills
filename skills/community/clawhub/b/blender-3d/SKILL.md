---
name: blender-3d
description: Create 3D models, scenes, and animations in Blender via Python (bpy) in headless mode; procedural generation, rendering, and batch asset creation.
---

# Blender Skill for OpenClaw

## Overview

This skill enables 3D modeling, scene creation, and rendering using Blender's Python API (bpy) in headless/background mode. Ideal for procedural modeling, asset generation, animation, and batch rendering.

## When to Use

- User asks for 3D models, scenes, or animations
- Procedural generation (terrain, cities, patterns)
- Batch rendering of assets
- Import/export 3D formats (OBJ, FBX, GLTF, etc.)
- Geometry nodes or modifier-based workflows

## Prerequisites

- Blender installed (check `blender --version`)
- Python 3.10+ with `bpy` module (Blender bundles its own Python)

## Quick Start

```bash
# Find Blender
Get-Command blender -EA 0 | Select-Object Source
# Or check common paths
Test-Path "C:\Program Files\Blender Foundation\Blender*\blender.exe"
```

## Core Patterns

### 1. Headless Script Execution

Blender scripts run via `blender --background --python script.py`:

```python
# hello_blender.py
import bpy

# Clear default scene
bpy.ops.wm.read_homefile(use_empty=True)

# Create a cube
bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 0))

# Save
bpy.ops.wm.save_as_mainfile(filepath=r"C:\path\to\output.blend")
```

Run: `blender --background --python hello_blender.py`

### 2. Basic Mesh Creation

```python
import bpy
import math

# primitives
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(3, 0, 0))
bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=2, location=(6, 0, 0))
bpy.ops.mesh.primitive_cone_add(radius1=1, radius2=0, depth=2, location=(9, 0, 0))

# transform
obj = bpy.context.active_object
obj.rotation_euler = (math.radians(45), 0, math.radians(30))
obj.scale = (1, 1, 2)
```

### 3. Modifiers

```python
# Add modifier
mod = obj.modifiers.new(name="Subdivision", type='SUBSURF')
mod.levels = 2
mod.render_levels = 2

# Bevel
bev = obj.modifiers.new(name="Bevel", type='BEVEL')
bev.width = 0.05
bev.segments = 3
```

### 4. Materials

```python
# Create material
mat = bpy.data.materials.new(name="RedMaterial")
mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (1, 0, 0, 1)  # RGBA
bsdf.inputs["Roughness"].default_value = 0.5
bsdf.inputs["Metallic"].default_value = 0.0

# Assign to object
obj.data.materials.append(mat)
```

### 5. Lighting and Camera

```python
# Sun light
bpy.ops.object.light_add(type='SUN', location=(0, 0, 10))
light = bpy.context.active_object
light.data.energy = 2.0

# Point light
bpy.ops.object.light_add(type='POINT', location=(5, 5, 5))
light.data.energy = 100
light.data.shadow_soft_size = 0.25

# Camera
bpy.ops.object.camera_add(location=(10, -10, 5), rotation=(math.radians(60), 0, math.radians(45)))
bpy.context.scene.camera = bpy.context.active_object
```

### 6. Rendering

```python
# Configure render settings
scene = bpy.context.scene
scene.render.engine = 'CYCLES'  # or 'BLENDER_EEVEE'
scene.cycles.samples = 128
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.filepath = r"C:\output\render.png"

# Render
bpy.ops.render.render(write_still=True)
```

### 7. Import/Export

```python
# OBJ
bpy.ops.wm.obj_import(filepath=r"C:\models\input.obj")
bpy.ops.wm.obj_export(filepath=r"C:\output\exported.obj")

# FBX
bpy.ops.import_scene.fbx(filepath=r"C:\models\input.fbx")
bpy.ops.export_scene.fbx(filepath=r"C:\output\exported.fbx")

# GLTF/GLB
bpy.ops.import_scene.gltf(filepath=r"C:\models\input.glb")
bpy.ops.export_scene.gltf(filepath=r"C:\output\exported.glb")

# STL
bpy.ops.wm.stl_import(filepath=r"C:\models\input.stl")
bpy.ops.wm.stl_export(filepath=r"C:\output\exported.stl")
```

### 8. Animation Keyframes

```python
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 60

obj = bpy.context.active_object

# Location keyframes
obj.location = (0, 0, 0)
obj.keyframe_insert(data_path="location", frame=1)

obj.location = (5, 0, 0)
obj.keyframe_insert(data_path="location", frame=30)

obj.location = (10, 0, 0)
obj.keyframe_insert(data_path="location", frame=60)
```

### 9. Geometry Nodes (Blender 4.0+)

```python
# Create node group
node_tree = bpy.data.node_groups.new(name="ProceduralPattern", type='GeometryNodeTree')

# Add nodes
nodes = node_tree.nodes
links = node_tree.links

# Input/Output
group_input = nodes.new('NodeGroupInput')
group_output = nodes.new('NodeGroupOutput')

# Grid primitive
grid = nodes.new('GeometryNodeMeshGrid')
grid.inputs['Vertices X'].default_value = 10
grid.inputs['Vertices Y'].default_value = 10

# Connect
links.new(grid.outputs['Mesh'], group_output.inputs['Geometry'])

# Apply to object
mod = obj.modifiers.new(name="GeoNodes", type='NODES')
mod.node_group = node_tree
```

### 10. Procedural Terrain Example

```python
import bpy
import math
from mathutils import noise

# Create plane
bpy.ops.mesh.primitive_plane_add(size=100, location=(0, 0, 0))
terrain = bpy.context.active_object

# Subdivide for detail
mod = terrain.modifiers.new(name="Subsurf", type='SUBSURF')
mod.levels = 6
mod.render_levels = 6

# Displace with noise
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.object.mode_set(mode='OBJECT')

# Use displacement modifier with texture
tex = bpy.data.textures.new(name="PerlinNoise", type='CLOUDS')
tex.noise_scale = 2.0

disp = terrain.modifiers.new(name="Displace", type='DISPLACE')
disp.texture = tex
disp.strength = 5.0
disp.mid_level = 0.5
```

## Best Practices

1. **Always use `--background` flag** for headless rendering
2. **Clear scene first** with `bpy.ops.wm.read_homefile(use_empty=True)`
3. **Use absolute paths** for file operations
4. **Check bpy version** for API compatibility (Blender 3.x vs 4.x)
5. **Render with Cycles** for quality, **EEVEE** for speed
6. **Save incrementally** to avoid data loss on crashes

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `bpy` not found | Use Blender's bundled Python: `/path/to/blender/python/bin/python3` |
| Import errors | Check Blender version; some APIs changed in 4.0 |
| Render black | Add light source; check camera position |
| Memory crash | Reduce render samples; simplify geometry |

## Example: Generate and Render

See `{baseDir}/scripts/generate_scene.py` for a complete example.

```bash
blender --background --python "{baseDir}/scripts/generate_scene.py"
```
