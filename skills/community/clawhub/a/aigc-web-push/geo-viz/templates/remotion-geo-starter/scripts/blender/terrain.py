"""Cinematic terrain flyover in Blender (headless, Cycles CPU).

Run through scripts/blender-render.mjs, or directly:
  blender -b -P scripts/blender/terrain.py -- --data public/geo/blender --out out/blender/f_#### \
      --res 1920x1080 --frames 0-359 --total 360

Inputs come from `node scripts/fetch-data.mjs flyover blender`: height.png (16-bit, min..max elevation),
color.jpg (Sentinel-2 mosaic, same extent), scene.json (size in metres, camera path in local metres).
"""
import argparse
import json
import math
import os
import sys

import bpy


def args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--data", required=True)
    p.add_argument("--out", required=True, help="output path pattern, #### = frame number")
    p.add_argument("--res", default="1920x1080")
    p.add_argument("--frames", default="0-359", help="inclusive range to render, e.g. 0-359 or 120-120")
    p.add_argument("--total", type=int, default=360, help="frames in the whole shot (sets the camera timing)")
    p.add_argument("--pitch", type=float, default=77, help="MapLibre-style pitch: 0 = straight down, 90 = horizon")
    return p.parse_args(argv)


A = args()
data = os.path.abspath(A.data)
S = json.load(open(os.path.join(data, "scene.json")))
W, H = (int(v) for v in A.res.split("x"))
F0, F1 = (int(v) for v in A.frames.split("-"))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- terrain: subdivided grid displaced by the 16-bit heightmap ----------
sx, sy = S["sizeM"]
ex = S["exaggeration"]
lo, hi = S["minElevation"], S["maxElevation"]
bpy.ops.mesh.primitive_grid_add(x_subdivisions=S["subdivisions"], y_subdivisions=S["subdivisions"], size=1, calc_uvs=True)
terrain = bpy.context.active_object
terrain.scale = (sx, sy, 1)
terrain.location = (0, 0, lo * ex)
bpy.ops.object.transform_apply(scale=True)

height = bpy.data.images.load(os.path.join(data, "height.png"))
height.colorspace_settings.name = "Non-Color"
tex = bpy.data.textures.new("height", type="IMAGE")
tex.image = height
tex.extension = "EXTEND"
disp = terrain.modifiers.new("displace", type="DISPLACE")
disp.texture = tex
disp.texture_coords = "UV"
disp.mid_level = 0
disp.strength = (hi - lo) * ex
bpy.ops.object.shade_smooth()

mat = bpy.data.materials.new("ground")
mat.use_nodes = True
nodes, links = mat.node_tree.nodes, mat.node_tree.links
bsdf = nodes["Principled BSDF"]
bsdf.inputs["Roughness"].default_value = 0.92
img = nodes.new("ShaderNodeTexImage")
img.image = bpy.data.images.load(os.path.join(data, "color.jpg"))
img.interpolation = "Cubic"
links.new(img.outputs["Color"], bsdf.inputs["Base Color"])
terrain.data.materials.append(mat)

# ---------- sky + sun (same direction, so shadows match the sky) ----------
sun_el = math.radians(S["sun"]["elevation"])
sun_az = math.radians(S["sun"]["azimuth"])
world = bpy.data.worlds.new("sky")
scene.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
sky = wn.new("ShaderNodeTexSky")
sky.sky_type = "NISHITA"
sky.sun_elevation = sun_el
sky.sun_rotation = sun_az
sky.altitude = 3000
sky.dust_density = 2.0
sky.sun_disc = False
bg = wn["Background"]
bg.inputs["Strength"].default_value = 0.28
wl.new(sky.outputs["Color"], bg.inputs["Color"])

sun_data = bpy.data.lights.new("sun", type="SUN")
sun_data.energy = 3.2
sun_data.angle = math.radians(1.5)
sun = bpy.data.objects.new("sun", sun_data)
scene.collection.objects.link(sun)
# Blender's sun points down -Z; tilt it to the elevation, then turn it to the azimuth (clockwise from north = +Y).
sun.rotation_euler = (math.pi / 2 - sun_el, 0, -sun_az + math.pi)

# ---------- camera on the path, aiming lookAhead further along and below the horizon by (90 - pitch) ----------
cam_data = bpy.data.cameras.new("cam")
cam_data.lens = 28
cam_data.clip_start = 5
cam_data.clip_end = 200000
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
aim = bpy.data.objects.new("aim", None)
scene.collection.objects.link(aim)
track = cam.constraints.new("TRACK_TO")
track.target = aim
track.track_axis = "TRACK_NEGATIVE_Z"
track.up_axis = "UP_Y"

path = S["camera"]
look = S["lookAheadSamples"]
usable = len(path) - 1 - 2 * look
down = math.tan(math.radians(90 - A.pitch))


def sample(f):
    k = (f - math.floor(f))
    i = min(int(math.floor(f)), len(path) - 2)
    a, b = path[i], path[i + 1]
    return [a[j] + (b[j] - a[j]) * k for j in range(3)]


for frame in range(A.total):
    t = 0.5 - 0.5 * math.cos(math.pi * frame / max(1, A.total - 1))  # same ease as the Remotion shots
    f = usable * t
    c = sample(f)
    g = sample(f + look)
    dist = math.hypot(g[0] - c[0], g[1] - c[1])
    cam.location = (c[0], c[1], c[2])
    aim.location = (g[0], g[1], c[2] - dist * down)
    cam.keyframe_insert("location", frame=frame)
    aim.keyframe_insert("location", frame=frame)

# ---------- render: Cycles CPU, denoised; distance haze from the mist pass in the compositor ----------
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = S["samples"]
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = W, H
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = os.path.abspath(A.out)
scene.frame_start, scene.frame_end = F0, F1
# Existing frames are skipped, so an interrupted render can resume; placeholders also let two
# Blender processes share one range.
scene.render.use_overwrite = False
scene.render.use_placeholder = True
scene.view_settings.look = "AgX - Medium High Contrast"
# Snow in the Sentinel-2 mosaic is near white; pull exposure down so ridges keep their modelling.
scene.view_settings.exposure = -0.6

scene.view_layers[0].use_pass_mist = True
world.mist_settings.start = 4000
world.mist_settings.depth = 60000
world.mist_settings.falloff = "QUADRATIC"
scene.use_nodes = True
cn, cl = scene.node_tree.nodes, scene.node_tree.links
rl = cn["Render Layers"]
comp = cn["Composite"]
mix = cn.new("CompositorNodeMixRGB")
mix.inputs[2].default_value = (0.78, 0.84, 0.9, 1)
cl.new(rl.outputs["Mist"], mix.inputs["Fac"])
cl.new(rl.outputs["Image"], mix.inputs[1])
cl.new(mix.outputs["Image"], comp.inputs["Image"])
# The haze should never fully hide the far ridges.
mul = cn.new("CompositorNodeMath")
mul.operation = "MULTIPLY"
mul.inputs[1].default_value = 0.75
cl.new(rl.outputs["Mist"], mul.inputs[0])
cl.new(mul.outputs["Value"], mix.inputs["Fac"])

bpy.ops.render.render(animation=True)
