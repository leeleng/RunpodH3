"""Stylized 3D gardening illustration, built and rendered with Blender's Python API (bpy).
Run:  python3 garden_scene.py [out.png] [samples]
"""
import bpy, math, random, sys
from mathutils import Vector

OUT = sys.argv[1] if len(sys.argv) > 1 else "garden.png"
SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 64
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- helpers ----------
_mats = {}
def mat(name, color, rough=0.6, emit=0.0):
    key = (name)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = emit
    _mats[key] = m
    return m

def finish(o, m, smooth=True, bevel=0.0):
    o.data.materials.append(m)
    if smooth and o.type == 'MESH':
        for p in o.data.polygons: p.use_smooth = True
    if bevel:
        bv = o.modifiers.new("bev", 'BEVEL'); bv.width = bevel; bv.segments = 3
    return o

def sphere(loc, r, m, scale=(1,1,1), seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg//2, radius=r, location=loc)
    o = bpy.context.object; o.scale = scale; return finish(o, m)

def cyl(loc, r, h, m, rot=(0,0,0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    return finish(bpy.context.object, m)

def cone(loc, r1, r2, h, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot)
    return finish(bpy.context.object, m)

def box(loc, size, m, rot=(0,0,0), bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.scale = (size[0]/2, size[1]/2, size[2]/2)
    bpy.ops.object.transform_apply(scale=True)
    return finish(o, m, smooth=False, bevel=bevel)

def torus(loc, R, r, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot,
                                     major_segments=48, minor_segments=16)
    return finish(bpy.context.object, m)

# ---------- materials ----------
GRASS = mat("grass", (0.20, 0.50, 0.12), 0.9)
SOIL  = mat("soil", (0.14, 0.07, 0.035), 1.0)
WOOD  = mat("wood", (0.55, 0.34, 0.17), 0.7)
WOOD2 = mat("wood_light", (0.80, 0.62, 0.38), 0.7)
LEAF  = mat("leaf", (0.12, 0.55, 0.14), 0.5)
LEAF2 = mat("leaf2", (0.30, 0.68, 0.12), 0.5)
LEAF3 = mat("leaf_purple", (0.45, 0.12, 0.30), 0.5)
STEM  = mat("stem", (0.15, 0.40, 0.10), 0.6)
TOMATO= mat("tomato", (0.85, 0.05, 0.03), 0.25)
CARROT= mat("carrot", (0.95, 0.35, 0.03), 0.4)
TERRA = mat("terracotta", (0.75, 0.30, 0.15), 0.8)
METAL = mat("watering_can", (0.20, 0.55, 0.70), 0.35)
YEL   = mat("sunflower_petal", (1.0, 0.72, 0.03), 0.5)
BROWN = mat("sunflower_disc", (0.17, 0.08, 0.02), 0.9)
PINK  = mat("pink", (0.95, 0.35, 0.55), 0.5)
WHITE = mat("white", (0.95, 0.93, 0.88), 0.5)
PURP  = mat("purple", (0.55, 0.25, 0.85), 0.5)
RED   = mat("red_petal", (0.9, 0.12, 0.15), 0.5)

# ---------- ground ----------
bpy.ops.mesh.primitive_plane_add(size=60, location=(0,0,0))
g = bpy.context.object; finish(g, GRASS, smooth=False)
# grass tufts (cones) scattered for texture
for _ in range(900):
    x, y = random.uniform(-9, 9), random.uniform(-3, 9)
    if abs(x) < 3.6 and -1.5 < y < 1.6: continue
    h = random.uniform(0.12, 0.3)
    cone((x, y, h/2), 0.03, 0.0, h, random.choice([LEAF, LEAF2]),
         rot=(random.uniform(-.3,.3), random.uniform(-.3,.3), 0))

# ---------- raised bed ----------
BW, BD, BH = 6.0, 2.4, 0.55
T = 0.12
for sy in (-1, 1):
    box((0, sy*(BD/2), BH/2), (BW+T, T, BH), WOOD)
for sx in (-1, 1):
    box((sx*(BW/2), 0, BH/2), (T, BD, BH), WOOD)
for sx in (-1, 1):
    for sy in (-1, 1):
        box((sx*BW/2, sy*BD/2, BH/2+0.04), (0.22, 0.22, BH+0.1), WOOD2)
box((0, 0, BH-0.12), (BW-0.1, BD-0.1, 0.3), SOIL, bevel=0.0)
# soil lumps
for _ in range(160):
    sphere((random.uniform(-BW/2+.1, BW/2-.1), random.uniform(-BD/2+.1, BD/2-.1), BH+0.04),
           random.uniform(.03, .07), SOIL, scale=(1,1,.6), seg=8)

TOP = BH + 0.03

# ---------- plants ----------
def lettuce(x, y, m):
    for i in range(7):
        a = i * 2*math.pi/7 + random.uniform(-.2,.2)
        r = 0.13
        sphere((x+math.cos(a)*r, y+math.sin(a)*r, TOP+0.17), 0.17, m, scale=(1, .55, .8), seg=16).rotation_euler = (0, 0, a)
    sphere((x, y, TOP+0.18), 0.17, m, scale=(1,1,.85), seg=16)

def tomato_plant(x, y):
    h = 1.9
    cyl((x, y, TOP+h/2), 0.025, h, WOOD2, verts=12)             # stake
    cyl((x, y, TOP+h/2), 0.02, h*0.95, STEM, verts=12)
    for i in range(14):
        z = TOP + 0.25 + i*0.11
        a = random.uniform(0, 2*math.pi); r = random.uniform(.1, .28)
        sphere((x+math.cos(a)*r, y+math.sin(a)*r, z), random.uniform(.13,.2), random.choice([LEAF, LEAF2]),
               scale=(1,1,.55), seg=14)
    for _ in range(6):
        z = TOP + random.uniform(.4, 1.3); a = random.uniform(0, 2*math.pi); r = .22
        sphere((x+math.cos(a)*r, y+math.sin(a)*r, z), random.uniform(.09,.12), TOMATO, seg=20)

def carrot(x, y):
    cone((x, y, TOP-0.02), 0.07, 0.0, 0.25, CARROT, rot=(math.pi, 0, 0)).location.z = TOP - 0.02
    for i in range(5):
        a = i*2*math.pi/5
        cyl((x+math.cos(a)*0.04, y+math.sin(a)*0.04, TOP+0.15), 0.012, 0.3, LEAF2,
            rot=(math.sin(a)*.4, -math.cos(a)*.4, 0), verts=8)
        sphere((x+math.cos(a)*0.09, y+math.sin(a)*0.09, TOP+0.3), 0.045, LEAF2, scale=(1,1,1.4), seg=8)

# row 1 tomatoes (back), row 2 lettuce, row 3 carrots (front)
for i in range(4): tomato_plant(-2.2 + i*1.45 + random.uniform(-.1,.1), 0.7)
for i in range(7): lettuce(-2.5 + i*0.83, -0.05, random.choice([LEAF, LEAF2, LEAF3]) if i%3==2 else LEAF2)
for i in range(11): carrot(-2.5 + i*0.5, -0.8)

# ---------- sunflowers ----------
def sunflower(x, y, h, lean=0.0):
    cyl((x, y, h/2), 0.045, h, STEM, rot=(lean, 0, 0), verts=12)
    top = Vector((x, y - math.sin(lean)*h/2*1.0, h))
    cyl((x+0.0, y, h*0.5), 0.0, 0, STEM)  # no-op keeps object count simple
    bpy.context.object.hide_render = True
    cx, cy, cz = x, y - 0.12, h + 0.02
    n = 24
    for ring, (r, s) in enumerate([(0.42, 1.0), (0.36, 0.9)]):
        for i in range(n):
            a = i*2*math.pi/n + ring*math.pi/n
            sphere((cx+math.cos(a)*r, cy, cz+math.sin(a)*r), 0.19, YEL, scale=(.45, .18, 1.0*s), seg=12).rotation_euler = (0, -a + math.pi/2, 0)
    # disc faces camera (-y): flatten sphere along y
    sphere((cx, cy-0.02, cz), 0.33, BROWN, scale=(1, .35, 1), seg=32)
    for i in range(2):
        sphere((x + (.2 if i else -.2), y, h*0.55 + i*.3), .22, LEAF, scale=(1,.15,.6), seg=12)

sunflower(-4.6, 2.6, 3.4)
sunflower(-3.5, 3.0, 3.9)
sunflower(4.4, 2.8, 3.6)
sunflower(3.4, 3.2, 4.1)

# ---------- terracotta pots with flowers ----------
def pot(x, y, kinds):
    cone((x, y, 0.28), 0.34, 0.26, 0.56, TERRA)  # tapered: radius1 bottom, radius2 top (flipped below)
    bpy.context.object.rotation_euler = (math.pi, 0, 0)
    cyl((x, y, 0.58), 0.38, 0.12, TERRA)
    cyl((x, y, 0.60), 0.31, 0.06, SOIL)
    for i in range(7):
        a = random.uniform(0, 2*math.pi); r = random.uniform(0.0, 0.22)
        fx, fy, fz = x+math.cos(a)*r, y+math.sin(a)*r, 0.6 + random.uniform(.45, .85)
        cyl((fx, fy, (0.6+fz)/2), 0.012, fz-0.6, STEM, verts=8)
        petal = random.choice(kinds)
        for k in range(8):
            b = k*math.pi/4
            sphere((fx+math.cos(b)*0.07, fy+math.sin(b)*0.07, fz), 0.07, petal, scale=(1,1,.35), seg=10)
        sphere((fx, fy, fz+0.01), 0.045, mat("ctr", (1,.8,.1), .5))
        sphere((fx+.1, fy, 0.6+(fz-0.6)*.4), .08, LEAF, scale=(1,.4,.3), seg=8)

pot(3.9, -1.9, [PINK, WHITE])
pot(-3.9, -1.9, [PURP, RED])
pot(-4.9, -0.9, [YEL, WHITE])

# ---------- watering can ----------
def watering_can(x, y):
    z = 0.4
    cyl((x, y, z), 0.38, 0.8, METAL)
    cyl((x, y, z+0.41), 0.39, 0.03, mat("metal_dark", (0.12,0.35,0.45), 0.35))
    cyl((x, y, 0.01), 0.39, 0.03, mat("metal_dark", (0.12,0.35,0.45), 0.35))
    # spout (pointing +x, up)
    ang = math.radians(50)
    cyl((x+0.8, y, z+0.1+0.2), 0.055, 1.1, METAL, rot=(0, ang, 0))
    cone((x+1.33, y, z+0.6), 0.16, 0.10, 0.2, METAL, rot=(0, ang, 0))
    # handle
    torus((x-0.38, y, z+0.1), 0.34, 0.035, METAL, rot=(math.pi/2, 0, 0))
    torus((x, y, z+0.42), 0.26, 0.028, METAL, rot=(0, math.pi/2 + 0.2, 0))
watering_can(1.0, -2.6)
for i in range(30):   # water droplets
    t = random.random()
    sphere((2.35+t*.5+random.uniform(-.03,.03), -2.6+random.uniform(-.04,.04), 1.15-t*t*1.1),
           0.022, mat("water", (0.6,0.85,1.0), 0.05, emit=0.4), seg=8)

# ---------- wooden fence ----------
for i in range(-9, 10):
    h = 1.9 + random.uniform(-0.05, 0.05)
    x = i*0.62
    box((x, 5.2, h/2), (0.46, 0.08, h), WOOD2, bevel=0.015)
    cone((x, 5.2, h+0.1), 0.325, 0.0, 0.0, WOOD2) if False else None
box((0, 5.12, 0.6), (11.5, 0.07, 0.14), WOOD)
box((0, 5.12, 1.4), (11.5, 0.07, 0.14), WOOD)

# ---------- bees / butterfly-ish accents ----------
def bee(x, y, z):
    sphere((x, y, z), 0.07, mat("bee_y", (1,.8,.05), .5), scale=(1.2,.8,.8), seg=12)
    sphere((x+.06, y, z), .04, mat("bee_b", (.05,.05,.05), .5), seg=8)
    for s in (-1, 1):
        sphere((x, y+s*.05, z+.06), .05, mat("wing", (.9,.95,1), .1), scale=(1,.4,.12), seg=8)
bee(-3.3, 1.6, 2.6); bee(2.0, 0.0, 1.9); bee(4.0, 1.5, 2.8)

# ---------- world / lighting ----------
world = bpy.data.worlds.new("sky"); scene.world = world; world.use_nodes = True
nt = world.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground")
tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
ramp = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(tc.outputs["Window"], sep.inputs[0])
nt.links.new(sep.outputs["Y"], ramp.inputs[0])
ramp.color_ramp.elements[0].position = 0.55; ramp.color_ramp.elements[0].color = (0.95, 0.88, 0.7, 1)
ramp.color_ramp.elements[1].position = 0.95; ramp.color_ramp.elements[1].color = (0.12, 0.42, 0.95, 1)
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1.1
nt.links.new(bg.outputs[0], out.inputs[0])

sun = bpy.data.lights.new("sun", 'SUN'); sun.energy = 3.2; sun.angle = math.radians(3)
sun.color = (1.0, 0.93, 0.8)
so = bpy.data.objects.new("sun", sun); scene.collection.objects.link(so)
so.rotation_euler = (math.radians(50), math.radians(8), math.radians(-35))

# ---------- camera ----------
cam = bpy.data.cameras.new("cam"); cam.lens = 34
cam.dof.use_dof = True; cam.dof.aperture_fstop = 5.6
co = bpy.data.objects.new("cam", cam); scene.collection.objects.link(co)
co.location = (0.5, -10.5, 4.0)
look = Vector((0.2, 0.8, 1.35)); d = look - co.location
co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
cam.dof.focus_distance = d.length
scene.camera = co

# ---------- render ----------
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
scene.render.filepath = OUT
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.view_settings.exposure = -0.2
bpy.ops.render.render(write_still=True)
print("rendered", OUT)
