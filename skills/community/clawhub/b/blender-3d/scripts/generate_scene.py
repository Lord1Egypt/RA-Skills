"""Complete Blender scene generation example.

Creates a procedural scene with:
- Terrain with noise displacement
- Several geometric objects
- Lighting and camera setup
- Renders to PNG

Run: blender --background --python generate_scene.py
"""
import bpy
import math
import os

# Configuration
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

RENDER_FILE = os.path.join(OUTPUT_DIR, "scene_render.png")
BLEND_FILE = os.path.join(OUTPUT_DIR, "scene.blend")

# Clear scene
bpy.ops.wm.read_homefile(use_empty=True)

print("Creating terrain...")
# Terrain
bpy.ops.mesh.primitive_plane_add(size=100, location=(0, 0, 0))
terrain = bpy.context.active_object
terrain.name = "Terrain"

# Subdivide
mod = terrain.modifiers.new(name="Subsurf", type='SUBSURF')
mod.levels = 5
mod.render_levels = 6

# Displacement texture
tex = bpy.data.textures.new(name="TerrainNoise", type='CLOUDS')
tex.noise_scale = 3.0
tex.noise_depth = 3

disp = terrain.modifiers.new(name="Displace", type='DISPLACE')
disp.texture = tex
disp.strength = 8.0
disp.mid_level = 0.4

print("Creating objects...")
# Central sphere
bpy.ops.mesh.primitive_uv_sphere_add(radius=3, location=(0, 0, 10), segments=32, ring_count=16)
sphere = bpy.context.active_object
sphere.name = "CentralSphere"

# Material for sphere
mat = bpy.data.materials.new(name="SphereMaterial")
mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.2, 0.5, 0.9, 1.0)
bsdf.inputs["Metallic"].default_value = 0.8
bsdf.inputs["Roughness"].default_value = 0.2

sphere.data.materials.append(mat)

# Surrounding cubes
for i in range(6):
    angle = (i / 6) * 2 * math.pi
    x = 15 * math.cos(angle)
    y = 15 * math.sin(angle)
    
    bpy.ops.mesh.primitive_cube_add(size=2, location=(x, y, 5))
    cube = bpy.context.active_object
    cube.name = f"Cube_{i}"
    cube.rotation_euler = (0, 0, angle)
    
    # Bevel modifier
    bev = cube.modifiers.new(name="Bevel", type='BEVEL')
    bev.width = 0.1
    bev.segments = 3

print("Setting up lighting...")
# Sun light
bpy.ops.object.light_add(type='SUN', location=(0, 0, 20))
sun = bpy.context.active_object
sun.name = "SunLight"
sun.data.energy = 3.0
sun.rotation_euler = (math.radians(45), math.radians(15), math.radians(30))

# Point lights
for i, pos in enumerate([(20, 0, 10), (-20, 0, 10), (0, 20, 10), (0, -20, 10)]):
    bpy.ops.object.light_add(type='POINT', location=pos)
    light = bpy.context.active_object
    light.name = f"PointLight_{i}"
    light.data.energy = 50
    light.data.color = (1.0, 0.9, 0.8)
    light.data.shadow_soft_size = 0.5

print("Setting up camera...")
# Camera
bpy.ops.object.camera_add(
    location=(30, -30, 20),
    rotation=(math.radians(65), 0, math.radians(45))
)
camera = bpy.context.active_object
camera.name = "MainCamera"
bpy.context.scene.camera = camera

print("Configuring render settings...")
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.filepath = RENDER_FILE

print("Rendering...")
bpy.ops.render.render(write_still=True)

print("Saving blend file...")
bpy.ops.wm.save_as_mainfile(filepath=BLEND_FILE)

print("=" * 60)
print("Scene generation complete!")
print(f"Render: {RENDER_FILE}")
print(f"Blend file: {BLEND_FILE}")
print("=" * 60)
