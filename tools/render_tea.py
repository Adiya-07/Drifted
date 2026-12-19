"""Build Niche's original tea and teaspoon artwork in Blender.

Run: blender -b -t 8 --python tools/render_tea.py -- --output frontend/assets
No downloaded assets or generative images are used.
"""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

args = argparse.ArgumentParser()
args.add_argument("--output", default="frontend/assets")
args.add_argument("--samples", type=int, default=128)
args.add_argument("--size", type=int, default=600)
args.add_argument("--preview", action="store_true")
args.add_argument("--spoon-only", action="store_true")
args.add_argument("--sugar-stages", action="store_true")
opts = args.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
out = Path(opts.output).resolve()
out.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = opts.samples
scene.cycles.use_denoising = False  # works on CPU builds without OpenImageDenoise
scene.cycles.max_bounces = 10
scene.cycles.transmission_bounces = 8
scene.cycles.transparent_max_bounces = 8
scene.cycles.sample_clamp_indirect = 3.0
scene.cycles.adaptive_threshold = .035
scene.render.resolution_x = opts.size
scene.render.resolution_y = opts.size
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.film_transparent = False
scene.world.color = (0.07, 0.07, 0.07)
scene.view_settings.view_transform = "AgX"


def material(name, color, roughness=.3, metallic=0, transmission=0, ior=1.45):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Transmission Weight"].default_value = transmission
    bs.inputs["IOR"].default_value = ior
    return m


def lathe(name, profile, mat, sides=128):
    vs, faces = [], []
    n = len(profile)
    for i in range(sides):
        a = 2*math.pi*i/sides
        for r, z in profile:
            vs.append((r*math.cos(a),r*math.sin(a),z))
    for i in range(sides):
        j = (i+1)%sides
        for k in range(n):
            p = (k+1)%n
            faces.append((i*n+k,j*n+k,j*n+p,i*n+p))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vs, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for poly in mesh.polygons:
        poly.use_smooth = True
    return obj


def point(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z", "Y").to_euler()


def area(name, loc, energy, color, sx, sy, target=(0,0,1.3)):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.color = energy, color
    data.shape = "RECTANGLE"
    data.size, data.size_y = sx, sy
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = loc
    point(obj, target)
    return obj


glass = material("Clear glass", (0.98,0.99,1), .065, transmission=1)
tea = material("Amber tea", (.92,.64,.27), .115, transmission=.96, ior=1.33)
sugar = material("Sugar crystals",(1,.96,.90),.27,transmission=.03,ior=1.52)
steel = material("Brushed steel",(.74,.76,.79),.21,metallic=1)
# A traditional tapered tumbler with a thick clear heel, rolled lip and continuous walls.
glass_obj = lathe("Tapered tea glass", [
    (.001,.035),(.52,.035),(.57,.047),(.61,.075),(.63,.13),
    (.82,2.34),(.83,2.40),(.82,2.435),(.79,2.445),(.76,2.43),
    (.765,2.39),(.75,2.34),(.555,.27),(.54,.23),(.48,.215),(.001,.215)
], glass)
liquid = lathe("Tea",[
    (.001,.221),(.477,.221),(.535,.274),(.707,1.93),(.71,1.97),
    (.69,1.98),(.66,1.965),(.001,1.965)
],tea)
# Small, faceted grains. Join into a few batches for efficient rendering.
rng = random.Random(710)
grains=[]
for i in range(460):
    ang=rng.uniform(0,2*math.pi)
    r=.50*math.sqrt(rng.random())
    z=.269 + rng.random()*(.29-.08*(r/.5))
    size=rng.uniform(.045,.080)
    bpy.ops.mesh.primitive_cube_add(size=1,location=(r*math.cos(ang),r*math.sin(ang),z))
    g=bpy.context.object
    g.name="Crystal %03d"%i
    g.scale=(size,size*rng.uniform(.7,1.1),size*rng.uniform(.7,1.2))
    g.rotation_euler=(rng.random()*3,rng.random()*3,rng.random()*3)
    g.data.materials.append(sugar)
    grains.append(g)

# Dissolve from the top down so the remaining bed visibly shrinks.
grains.sort(key=lambda grain: grain.location.z)

# Soft studio shadows and controlled highlights.
floor_mat=material("Charcoal stage",(.003,.004,.005),.82)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,.022))
floor=bpy.context.object
floor.data.materials.append(floor_mat)
area("Warm key",(-3.5,-4.8,5.5),620,(1,.83,.66),3.4,5)
area("Cool rim",(3.5,1.6,4.0),850,(.69,.83,1),1.6,5)
area("Vertical softbox",(-3,1.4,3.2),550,(1,.92,.81),1.2,4.8)
area("Front fill",(1,-5,3.8),180,(1,1,1),3.5,3)
area("Overhead",(0,0,6),320,(1,.94,.83),3,3)
bpy.ops.object.camera_add(location=(0,-8.8,4.1))
cam=bpy.context.object
cam.data.type="ORTHO"
cam.data.ortho_scale=4.6
point(cam,(0,0,1.50))
scene.camera=cam

# Spoon layer: continuous curved bowl and a rounded steel handle.
# Geometry is built so the tip is at the bottom of the coordinate frame.
spoon_parts=[]
def ellipsoid(name,loc,scale):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,location=loc)
    ob=bpy.context.object
    ob.name=name
    ob.scale=scale
    ob.data.materials.append(steel)
    for p in ob.data.polygons:p.use_smooth=True
    spoon_parts.append(ob)
    return ob

# Bowl made from a smooth elliptical concave mesh facing the viewer.
verts=[]; faces=[]
rings=14; sides=64
for j in range(rings+1):
    r=max(j/rings,.0001)
    for i in range(sides):
        a=2*math.pi*i/sides
        x=.205*r*math.cos(a)
        z=.34+.32*r*math.sin(a)
        y=.085*(1-r*r)
        verts.append((x,y,z))
for j in range(rings):
    for i in range(sides):
        q=(i+1)%sides
        faces.append((j*sides+i,j*sides+q,(j+1)*sides+q,(j+1)*sides+i))
me=bpy.data.meshes.new("Spoon bowl")
me.from_pydata(verts,[],faces);me.update()
bowl=bpy.data.objects.new("Spoon bowl",me);scene.collection.objects.link(bowl)
bowl.data.materials.append(steel)
for p in me.polygons:p.use_smooth=True
mod=bowl.modifiers.new("Steel thickness","SOLIDIFY");mod.thickness=.018
mod2=bowl.modifiers.new("Soft edge","BEVEL");mod2.width=.008;mod2.segments=3
spoon_parts.append(bowl)
bpy.ops.mesh.primitive_cube_add(size=2,location=(0,.015,1.99))
handle=bpy.context.object
handle.name="Rounded steel handle"
handle.scale=(.072,.029,1.36)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
handle.data.materials.append(steel)
bevel=handle.modifiers.new("Rounded profile","BEVEL")
bevel.width=.028
bevel.segments=6
handle.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
spoon_parts.append(handle)
neck=ellipsoid("Spoon neck",(0,.025,.72),(.081,.038,.21))
# Render glass states using identical lighting/camera so transitions are stable.
for s in spoon_parts:s.hide_render=True
cases=[("tea-full-sugar",460),("tea-partial",345),("tea-half",230),("tea-dissolved",0)]
if opts.preview: cases=cases[:1]
if opts.spoon_only: cases=[]
if opts.sugar_stages: cases=cases[1:3]
for name, count in cases:
    for i,g in enumerate(grains):g.hide_render=i>=count
    scene.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True)
if not opts.preview and not opts.sugar_stages:
    # A separate alpha layer lets the browser position the spoon continuously.
    for g in [glass_obj,liquid,floor,*grains]:g.hide_render=True
    for s in spoon_parts:s.hide_render=False
    scene.render.film_transparent=True
    scene.render.filepath=str(out/"spoon-layer.png")
    bpy.ops.render.render(write_still=True)
