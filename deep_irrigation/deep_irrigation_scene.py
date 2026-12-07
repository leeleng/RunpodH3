"""Test frame: deep-irrigation cross-section for a tree, built/rendered with Blender bpy.
Run: python3 deep_irrigation_scene.py [out.png] [samples]
Scale: 1 m = 2 Blender units. Camera looks along +Y at the cut face (XZ plane).
"""
import bpy, math, random, sys
from mathutils import Vector

OUT = sys.argv[1] if len(sys.argv) > 1 else "deep_irrigation.png"
SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 24
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
FACE = -0.4            # y of the cut face
FY = FACE - 0.03       # y for things drawn on the face

_m = {}
def mat(name, col, rough=0.8, alpha=1.0, emit=0.0):
    if name in _m: return _m[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    if emit:
        b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit
    _m[name] = m; return m

def fin(o, m, smooth=True):
    o.data.materials.append(m)
    if smooth and o.type == 'MESH':
        for p in o.data.polygons: p.use_smooth = True
    return o
def box(loc, size, m):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object
    o.scale = (size[0]/2, size[1]/2, size[2]/2); bpy.ops.object.transform_apply(scale=True); return fin(o, m, False)
def sph(loc, r, m, sc=(1,1,1), seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg//2, radius=r, location=loc)
    o = bpy.context.object; o.scale = sc; return fin(o, m)
def cyl(loc, r, h, m, rot=(0,0,0), v=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=loc, rotation=rot); return fin(bpy.context.object, m)
def cone(loc, r1, r2, h, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot); return fin(bpy.context.object, m)
def text(s, loc, size, m, align='LEFT'):
    c = bpy.data.curves.new("t", 'FONT'); c.body = s; c.size = size; c.align_x = align; c.extrude = 0.01
    o = bpy.data.objects.new("t", c); scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (math.pi/2, 0, 0); o.data.materials.append(m); return o

def curve(pts, m, res=6):
    """pts: list of (x,z,radius) on the cut face; tapered via point radius."""
    cd = bpy.data.curves.new("c", 'CURVE'); cd.dimensions = '3D'
    cd.bevel_depth = 1.0; cd.bevel_resolution = res; cd.use_fill_caps = True
    sp = cd.splines.new('POLY'); sp.points.add(len(pts)-1)
    for p, (x, z, r) in zip(sp.points, pts):
        p.co = (x, FY - r*0.3, z, 1); p.radius = r
    o = bpy.data.objects.new("c", cd); scene.collection.objects.link(o); o.data.materials.append(m); return o

# ---------- materials ----------
TOP  = mat("topsoil", (0.16, 0.08, 0.04)); SUB = mat("subsoil", (0.52, 0.33, 0.16)); DEEP = mat("deep", (0.36, 0.21, 0.10))
PEB  = mat("pebble", (0.30, 0.18, 0.09)); PEBL = mat("pebble_l", (0.75, 0.55, 0.32))
ROOT = mat("root", (0.30, 0.16, 0.07), 0.9); BARK = mat("bark", (0.36, 0.22, 0.12), 0.9)
LEAF = [mat("l1", (0.14, 0.45, 0.10), .6), mat("l2", (0.22, 0.55, 0.12), .6), mat("l3", (0.10, 0.36, 0.09), .6)]
GRASS = [mat("g1", (0.25, 0.55, 0.12)), mat("g2", (0.35, 0.65, 0.15))]
MULCH = mat("mulch", (0.35, 0.20, 0.10), 1)
BLUE = mat("water", (0.15, 0.55, 1.0), 0.1, 0.8, emit=0.6)
MOIST = mat("moist", (0.10, 0.45, 0.85), 1, 0.16)
GLASS = mat("glass", (0.8, 0.9, 1.0), 0.05, 0.22)
RIM = mat("rim", (0.78, 0.8, 0.82), 0.3)
METAL = mat("can", (0.62, 0.65, 0.68), 0.3)
SKIN = mat("skin", (0.95, 0.72, 0.58), 0.6)
INK = mat("ink", (0.07, 0.07, 0.09), 0.9); WHITE = mat("white", (0.97, 0.97, 0.97), 0.8, emit=1.0)

# ---------- soil layers (cut-away block) ----------
W = 21.0; Dp = 0.8
def layer(z0, z1, m): box((0, 0, (z0+z1)/2), (W, Dp, z0-z1), m)
layer(0, -0.9, TOP); layer(-0.9, -2.0, SUB); layer(-2.0, -8.0, DEEP)
for _ in range(260):
    z = random.uniform(-6.4, -0.05); x = random.uniform(-10.3, 10.3)
    m = PEBL if (-0.9 > z > -2.0 and random.random() < .5) else PEB
    sph((x, FACE-0.005, z), random.uniform(.03, .08), m, (1, .15, .7), seg=8)

# ---------- ground details ----------
for _ in range(420):
    x = random.uniform(-10.3, 10.3)
    if -2.8 < x < 3.8 and random.random() < .85: continue
    h = random.uniform(.25, .6)
    cone((x, random.uniform(-.35, .3), h/2), .05, 0, h, random.choice(GRASS), rot=(random.uniform(-.2,.2), random.uniform(-.35,.35), 0))
for _ in range(70):   # mulch ring
    sph((random.uniform(-2.8, 3.6), random.uniform(-.38, .1), random.uniform(.0, .2)), random.uniform(.12,.25), MULCH, (1.3,.6,.4), seg=8)

# ---------- tree ----------
TX = 0.6
curve([(TX, 0.0, .62), (TX, .5, .42), (TX-0.05, 1.5, .34), (TX, 2.7, .30)], BARK, res=8)
def branch(x, z, ang, ln, r, lvl):
    pts = [(x, z, r)]; n = 6
    for i in range(n):
        ang += random.uniform(-.12, .12)
        x += math.sin(ang)*ln/n; z += math.cos(ang)*ln/n
        pts.append((x, z, r*(1-.7*(i+1)/n)))
    curve(pts, BARK, res=6)
    if lvl < 2:
        for k in (2, 4):
            branch(pts[k][0], pts[k][1], ang + random.choice([-1, 1])*random.uniform(.5, .9), ln*.55, pts[k][2]*.8, lvl+1)
for a, l in [(-.95, 2.2), (.95, 2.2), (-.45, 2.0), (.5, 2.1), (0.05, 1.6)]:
    branch(TX, 2.1, a, l, .26, 0)
for cx, cz, r in [(-.4,4.2,1.5),(1.8,4.0,1.5),(.7,5.0,1.5),(-1.6,3.5,1.1),(3.0,3.5,1.1),(.7,3.3,1.2),(-1.0,4.9,1.0),(2.4,4.8,1.0),(0.7,4.2,1.7)]:
    sph((cx, random.uniform(-.2, .3), cz), r, random.choice(LEAF), (1.15, .6, .85), seg=24)
    for _ in range(6):
        a = random.uniform(0, 6.28); d = random.uniform(.5, 1)*r
        sph((cx+math.cos(a)*d*1.1, random.uniform(-.6, .3), cz+math.sin(a)*d*.8), r*.42, random.choice(LEAF), (1,.7,.85), seg=12)

# ---------- roots ----------
def root(x, z, ang, ln, r, lvl, bias, kids):
    pts = [(x, z, r)]; n = 9; step = ln/n
    for i in range(n):
        ang += random.uniform(-.28, .28); ang *= (1 - bias)
        x += math.sin(ang)*step; z -= math.cos(ang)*step
        if z < -6.1: break
        pts.append((x, z, max(r*(1-.8*(i+1)/n), .012)))
    if len(pts) < 2: return
    curve(pts, ROOT, res=4)
    if lvl < 3:
        for _ in range(kids):
            k = random.randint(2, len(pts)-1); s = random.choice([-1, 1])
            root(pts[k][0], pts[k][1], ang + s*random.uniform(.55, 1.2), ln*random.uniform(.4,.6), pts[k][2]*.7, lvl+1, bias*.7, kids)
for s in (-1, 1):
    for i in range(4):   # laterals
        root(TX + s*.1*i, -.05 - .1*i, s*random.uniform(1.15, 1.45), random.uniform(3.2, 4.2), .20 - .02*i, 0, .03, 2)
for a in (-.55, -.25, 0.0, .25, .55):   # deep roots
    root(TX + a*.3, -.2, a*.6 + random.uniform(-.1, .1), random.uniform(4.6, 5.4), .22, 0, .18, 2)
for _ in range(40):   # fine fibrous hairs in topsoil
    x = random.uniform(-9, 9)
    cyl((x, FY, -random.uniform(.1,.5)), .008, random.uniform(.2,.5), ROOT, rot=(0,0,random.uniform(-.5,.5)), v=6)

# ---------- moisture zone ----------
for i, k in enumerate([1.0, .86, .72, .58, .44]):
    sph((4.3 + (1-k)*1.2, FACE-0.012-i*.002, -3.3), 1.0, MOIST, (5.2*k, .02, 3.0*k), seg=48)

# ---------- irrigation pipe ----------
PX, PY = 5.6, FACE-0.12
cyl((PX, PY, -0.9), .36, 3.6, GLASS)                       # glass tube (z -2.7 .. 0.9)
cyl((PX, PY, -1.05), .30, 3.3, BLUE)                       # water column (z -2.7 .. 0.6)
bpy.ops.mesh.primitive_torus_add(major_radius=.36, minor_radius=.04, major_segments=48, minor_segments=12, location=(PX, PY, 0.9))
fin(bpy.context.object, RIM)
for _ in range(60):
    sph((PX+random.uniform(-.2,.2), PY-.05, random.uniform(-2.5, .4)), random.uniform(.015,.04), mat("bub",(.8,.95,1),.1,.8,emit=1), seg=8)
# perforation holes
for z in (-0.6, -1.2, -1.8, -2.4):
    for s in (-1, 1):
        cyl((PX+s*.36, PY, z), .05, .03, mat("hole", (.05,.2,.4)), rot=(0, math.pi/2, 0), v=12)

# ---------- arrows ----------
def arrow(a, b, w=.07, m=BLUE):
    a, b = Vector(a), Vector(b); d = b - a; L = d.length
    q = d.to_track_quat('Z', 'Y')
    mid = a + d*(1 - .18/L*1.0) * 0 + d*.42
    c = cyl(a + d*.4, w, L*.8, m, v=12); c.rotation_euler = q.to_euler()
    h = cone(b - d.normalized()*.19, w*3.2, 0, .38, m); h.rotation_euler = q.to_euler()
AY = PY - .1
for z, dx in [(-.8, 1), (-.8, -1), (-1.4, 1), (-1.4, -1), (-2.0, 1), (-2.0, -1)]:
    arrow((PX+dx*.45, AY, z), (PX+dx*1.6, AY, z-.12 if z < -1.5 else z), w=.06)
for ang in (-.9, -.5, 0, .5, .9):
    arrow((PX+math.sin(ang)*.15, AY, -2.75), (PX+math.sin(ang)*1.9, AY, -2.75-math.cos(ang)*1.7), w=.06)

# ---------- watering can + stream ----------
CX, CZ = PX + 1.6, 1.78
can = bpy.data.objects.new("can", None); scene.collection.objects.link(can)
can.location = (CX, FACE - .6, CZ); can.rotation_euler = (0, math.radians(-30), 0)
def P(o): o.parent = can; return o
P(cyl((0, 0, 0), .5, .8, METAL))
P(cyl((0, 0, .41), .52, .04, RIM)); P(cyl((0, 0, -.41), .52, .04, RIM))
d = Vector((-1.05, 0, .8)); q = d.to_track_quat('Z', 'Y')
sp = P(cyl((-.45 + d.x/2, 0, -.2 + d.z/2), .09, d.length, METAL, v=16)); sp.rotation_euler = q.to_euler()
rose = P(cone((-.45 + d.x, 0, -.2 + d.z), .2, .09, .22, METAL)); rose.rotation_euler = q.to_euler()
bpy.ops.mesh.primitive_torus_add(major_radius=.42, minor_radius=.045, major_segments=40, minor_segments=12,
                                 location=(.62, 0, .0), rotation=(math.pi/2, 0, 0))
P(fin(bpy.context.object, METAL))
P(sph((.85, -.02, .1), .17, SKIN, (1.2, 1, 1)))                       # hand
fa = P(cyl((1.7, 0, .53), .14, 1.9, SKIN, rot=(0, math.radians(64), 0)))   # forearm
tipx, tipz = PX, 1.55
cyl((tipx, FACE-.62, (tipz+.62)/2), .05, tipz-.62, BLUE)          # stream into the pipe
for z in (1.3, 1.05, .8): sph((tipx+random.uniform(-.05,.05), FACE-.62, z), .07, BLUE, seg=10)
for dx in (-.3, .3): sph((PX+dx, FACE-.62, .98), .06, BLUE, seg=10)   # splash

# ---------- dimension marks + dashed 1 m line ----------
DX = 7.6
arrow((DX, FACE-.05, -.5), (DX, FACE-.05, 0.0), w=.035, m=WHITE); arrow((DX, FACE-.05, -.5), (DX, FACE-.05, -1.0), w=.035, m=WHITE)
text("50 cm", (DX + .25, FACE-.05, -.65), .36, WHITE)
x = -10.2
while x < 10.2:
    box((x+.15, FACE-.02, -2.0), (.3, .02, .035), WHITE); x += .5
text("1 METER", (-9.8, FACE-.04, -2.45), .36, WHITE); text("(3.3 FEET)", (-9.8, FACE-.04, -2.88), .36, WHITE)

# ---------- labels ----------
text("Topsoil", (-9.8, FACE-.04, -.6), .38, WHITE); text("Subsoil", (-9.8, FACE-.04, -1.6), .38, WHITE)
text("Deep soil", (-9.8, FACE-.04, -5.7), .38, WHITE)
text("Encourages deep", (-9.8, FACE-.04, -4.05), .36, WHITE); text("root growth", (-9.8, FACE-.04, -4.5), .36, WHITE)
text("Healthy and strong", (TX, FACE-.04, -6.3), .38, WHITE, 'CENTER')
for i, line in enumerate(["DEEP ROOT PENETRATION", "AND GROWTH", "(CROSS-SECTION)"]):
    text(line, (-9.8, FACE, 5.55 - i*.62), .5, INK)
# ---------- world / light / camera ----------
world = bpy.data.worlds.new("sky"); scene.world = world; world.use_nodes = True
nt = world.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground")
tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); ramp = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(tc.outputs["Window"], sep.inputs[0]); nt.links.new(sep.outputs["Y"], ramp.inputs[0])
ramp.color_ramp.elements[0].position = .45; ramp.color_ramp.elements[0].color = (.92, .96, 1, 1)
ramp.color_ramp.elements[1].position = 1.0; ramp.color_ramp.elements[1].color = (.45, .7, .98, 1)
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1.15
nt.links.new(bg.outputs[0], out.inputs[0])
sun = bpy.data.lights.new("sun", 'SUN'); sun.energy = 2.0; sun.angle = math.radians(5); sun.color = (1, .95, .85)
so = bpy.data.objects.new("sun", sun); scene.collection.objects.link(so)
so.rotation_euler = (math.radians(62), math.radians(5), math.radians(-25))
cam = bpy.data.cameras.new("cam"); cam.type = 'ORTHO'; cam.ortho_scale = 20
co = bpy.data.objects.new("cam", cam); scene.collection.objects.link(co)
co.location = (0, -25, -0.2); co.rotation_euler = (math.pi/2, 0, 0); scene.camera = co

scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True; scene.cycles.max_bounces = 4; scene.cycles.transparent_max_bounces = 8
scene.render.resolution_x, scene.render.resolution_y = 1400, 900
scene.render.filepath = OUT; scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'Standard'; scene.view_settings.exposure = -0.25
bpy.ops.render.render(write_still=True); print("rendered", OUT)
