"""Blender (Cycles) version of the engine flythrough. Run with a Python that has `bpy`:
   python scene.py --out frames_bl --start 0 --end 150 --samples 48 --scale 100
Everything is generated procedurally: no imported models or textures."""
import argparse, math, os, sys
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion

ap = argparse.ArgumentParser()
ap.add_argument('--out', default='frames_bl')
ap.add_argument('--start', type=int, default=0)
ap.add_argument('--end', type=int, default=150)
ap.add_argument('--step', type=int, default=1)
ap.add_argument('--samples', type=int, default=48)
ap.add_argument('--scale', type=int, default=100)
ap.add_argument('--threads', type=int, default=0)
args = ap.parse_args()

FPS, DUR = 30, 5
TAU = math.tau

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 0, FPS * DUR - 1

# ---------------- helpers ----------------
def P(x, y, z):                       # three.js-style (y up) -> Blender (z up)
    return Vector((x, -z, y))

root = bpy.data.objects.new('engine_root', None)
scene.collection.objects.link(root)
root.rotation_euler = (math.pi / 2, 0, 0)     # children are authored y-up

def link(obj, parent=True):
    scene.collection.objects.link(obj)
    if parent:
        obj.parent = root
    return obj

def mat(name, color, metal=0.0, rough=0.5, coat=0.0, emit=None, strength=0.0, bump=0.0, noise_scale=40):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = rough
    if coat:
        bsdf.inputs['Coat Weight'].default_value = coat
        bsdf.inputs['Coat Roughness'].default_value = 0.05
    if emit:
        bsdf.inputs['Emission Color'].default_value = (*emit, 1)
        bsdf.inputs['Emission Strength'].default_value = strength
    if bump:
        tex = nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value = noise_scale
        tex.inputs['Detail'].default_value = 8
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump
        nt.links.new(tex.outputs['Fac'], b.inputs['Height'])
        nt.links.new(b.outputs['Normal'], bsdf.inputs['Normal'])
    return m

def glow(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    return m

STEEL = mat('steel', (0.75, 0.78, 0.82), 1, 0.22, bump=0.04, noise_scale=300)
DARK = mat('darksteel', (0.18, 0.2, 0.23), 1, 0.38, bump=0.05, noise_scale=200)
IRON = mat('castiron', (0.07, 0.075, 0.085), 0.85, 0.55, bump=0.25, noise_scale=60)
RED = mat('redpaint', (0.55, 0.02, 0.02), 0.3, 0.25, coat=1.0)
BRASS = mat('brass', (0.9, 0.6, 0.22), 1, 0.28)
PISTON = mat('piston', (0.85, 0.87, 0.9), 1, 0.16)
PORCELAIN = mat('porcelain', (0.9, 0.9, 0.88), 0, 0.2, coat=0.5)
FLOOR = mat('floor', (0.02, 0.022, 0.03), 0.6, 0.12, bump=0.03, noise_scale=20)
CYAN = glow('cyan', (0.1, 0.65, 1.0), 14)
ORANGE_EMIT = glow('orange_glow', (1.0, 0.35, 0.05), 6)
def fire_volume():
    m = bpy.data.materials.new('fire'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord'); g = nt.nodes.new('ShaderNodeTexGradient'); g.gradient_type = 'SPHERICAL'
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.0
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 140.0
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1.0, 0.38, 0.06, 1)
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(tc.outputs['Object'], g.inputs['Vector']); nt.links.new(g.outputs['Fac'], pw.inputs[0])
    nt.links.new(pw.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], e.inputs['Strength'])
    nt.links.new(e.outputs[0], o.inputs['Volume'])
    return m
FIRE = fire_volume()
SPARKM = glow('spark', (0.55, 0.8, 1.0), 400)

def finish(o, bevel=0.0, smooth=True, mat_=None):
    if mat_: o.data.materials.append(mat_)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if bevel:
        md = o.modifiers.new('bevel', 'BEVEL'); md.width = bevel; md.segments = 3
        md.limit_method = 'ANGLE'; md.angle_limit = math.radians(35)
        try: md.harden_normals = True
        except Exception: pass
    return o

def new_obj(name, bm):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return link(bpy.data.objects.new(name, me))

def box(name, w, h, d, loc, m, bevel=0.03):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(w, h, d), verts=bm.verts)
    o = new_obj(name, bm); o.location = loc
    return finish(o, bevel, True, m)

AXROT = {'y': Matrix.Rotation(-math.pi / 2, 4, 'X'), 'x': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'z': Matrix.Identity(4)}
def cyl(name, r1, r2, h, axis, loc, m, seg=48, bevel=0.0, caps=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h)
    bmesh.ops.transform(bm, matrix=AXROT[axis], verts=bm.verts)
    o = new_obj(name, bm); o.location = loc
    return finish(o, bevel, True, m)

def torus(name, R, r, axis, loc, m, maj=48, mnr=10):
    bm = bmesh.new()
    verts = []
    for i in range(maj):
        a = i / maj * TAU
        for j in range(mnr):
            b = j / mnr * TAU
            verts.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
    for i in range(maj):
        for j in range(mnr):
            bm.faces.new([verts[i * mnr + j], verts[((i + 1) % maj) * mnr + j],
                          verts[((i + 1) % maj) * mnr + (j + 1) % mnr], verts[i * mnr + (j + 1) % mnr]])
    bmesh.ops.transform(bm, matrix=AXROT[axis], verts=bm.verts)
    o = new_obj(name, bm); o.location = loc
    return finish(o, 0, True, m)

def sphere(name, r, loc, m, seg=24):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    o = new_obj(name, bm); o.location = loc
    return finish(o, 0, True, m)

# ---------------- engine layout (same maths as the three.js version) ----------------
N, SP, R, L = 4, 2.2, 0.5, 1.75
cx = lambda i: (i - (N - 1) / 2) * SP
crank_off = [0, math.pi, math.pi, 0]
fire_off = [0, 3 * math.pi, math.pi, 2 * math.pi]

box('backplate', 13, 8, 0.4, (0.8, 2.2, -1.25), IRON, 0.05)
box('tray', 11, 0.5, 3, (0, -2.1, 0), IRON, 0.08)
for k in range(9):
    box(f'line{k}', 0.05, 7, 0.03, (-5.2 + k * 1.3, 2.2, -1.02), CYAN, 0.0)
box('head', N * SP + 0.6, 0.8, 2.0, (0, 3.8, -0.2), IRON, 0.07)
box('cover', N * SP + 0.2, 0.3, 1.4, (0, 5.35, -0.2), RED, 0.1)
for k in range(7):           # cooling fins on the head front
    box(f'fin{k}', N * SP + 0.45, 0.05, 0.12, (0, 3.55 + k * 0.1, 0.85), DARK, 0.01)
for k in range(12):          # bolts
    cyl(f'bolt{k}', 0.11, 0.11, 0.1, 'y', (-4.1 + k * 0.75, 4.2, 0.62), STEEL, seg=6, bevel=0.01)
    cyl(f'bolt2_{k}', 0.11, 0.11, 0.1, 'z', (-4.1 + k * 0.75, 3.8, 0.84), STEEL, seg=6, bevel=0.01)

cam_shaft = cyl('camshaft', 0.16, 0.16, N * SP + 0.4, 'x', (0, 4.7, -0.2), BRASS, seg=24)
cam_shaft.rotation_mode = 'XYZ'
for i in range(N):
    for s in (-0.3, 0.3):
        lobe = cyl(f'lobe{i}{s}', 0.3, 0.3, 0.2, 'x', (cx(i) + s, 0, 0), STEEL, seg=3, bevel=0.02)
        lobe.parent = cam_shaft; lobe.location = (cx(i) + s, 0, 0)
        # lobe was authored in root space; keep world position (cam_shaft sits at y=4.7, z=-0.2)
        lobe.location = (cx(i) + s, 0, 0)

shaft = cyl('crankshaft', 0.25, 0.25, N * SP + 3.2, 'x', (0.9, 0, 0), STEEL, seg=8, bevel=0.01)
exh = cyl('manifold', 0.28, 0.28, N * SP, 'x', (0, 3.5, -0.9), DARK, seg=32)

fly = cyl('flywheel', 1.5, 1.5, 0.3, 'x', (5.35, 0, 0), DARK, seg=64, bevel=0.02)
for k in range(8):
    a = k / 8 * TAU
    s = box(f'slot{k}', 0.34, 0.5, 0.14, (0, math.cos(a) * 1.1, math.sin(a) * 1.1), ORANGE_EMIT, 0.01)
    s.rotation_euler = (a, 0, 0); s.parent = fly
    s.location = (0, math.cos(a) * 1.1, math.sin(a) * 1.1)
rim = torus('flyrim', 1.5, 0.09, 'x', (0.12, 0, 0), STEEL); rim.parent = fly; rim.location = (0.12, 0, 0)

cyls = []
for i in range(N):
    x = cx(i)
    # cutaway sleeve (open toward the camera)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=64, radius1=0.9, radius2=0.9, depth=2.5)
    bmesh.ops.transform(bm, matrix=AXROT['y'], verts=bm.verts)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > 0.001], context='FACES')
    sl = new_obj(f'sleeve{i}', bm); sl.location = (x, 2.25, 0)
    finish(sl, 0, True, IRON)
    sm = sl.modifiers.new('solid', 'SOLIDIFY'); sm.thickness = 0.12; sm.offset = 0
    torus(f'flange{i}', 0.9, 0.08, 'y', (x, 3.5, 0), DARK)

    piston = cyl(f'piston{i}', 0.8, 0.8, 0.75, 'y', (x, 1.5, 0), PISTON, seg=64, bevel=0.015)
    for ry in (0.22, 0.1, -0.02):
        rg = torus(f'ring{i}{ry}', 0.8, 0.028, 'y', (0, ry + 0.12, 0), DARK, 64, 8)
        rg.parent = piston; rg.location = (0, ry + 0.12, 0)
    pin = cyl(f'wp{i}', 0.15, 0.15, 0.6, 'x', (0, -0.1, 0), BRASS, seg=24)
    pin.parent = piston; pin.location = (0, -0.1, 0)

    rod = cyl(f'rod{i}', 0.12, 0.16, 1.0, 'y', (x, 1, 0), STEEL, seg=24, bevel=0.01)
    rod.rotation_mode = 'QUATERNION'

    throw = bpy.data.objects.new(f'throw{i}', None); link(throw); throw.location = (x, 0, 0)
    for s in (-0.38, 0.38):
        ch = box(f'cheek{i}{s}', 0.14, R + 0.7, 0.62, (s, R / 2 - 0.1, 0), DARK, 0.03); ch.parent = throw; ch.location = (s, R / 2 - 0.1, 0)
        cw = cyl(f'cw{i}{s}', 0.62, 0.62, 0.16, 'x', (s, -0.55, 0), RED, seg=40, bevel=0.02)
        cw.scale = (1, 1, 0.9); cw.parent = throw; cw.location = (s, -0.55, 0)
    cp = cyl(f'crankpin{i}', 0.2, 0.2, 0.8, 'x', (0, R, 0), STEEL, seg=24); cp.parent = throw; cp.location = (0, R, 0)

    valves = []
    for s, vm in ((-0.38, STEEL), (0.38, BRASS)):
        v = cyl(f'valve{i}{s}', 0.22, 0.05, 0.1, 'y', (x + s, 3.45, -0.15), vm, seg=32)
        st = cyl(f'stem{i}{s}', 0.035, 0.035, 1.2, 'y', (0, 0.6, 0), STEEL, seg=12); st.parent = v; st.location = (0, 0.6, 0)
        valves.append(v)
    cyl(f'plug{i}', 0.08, 0.11, 0.9, 'y', (x, 3.8, 0.3), PORCELAIN, seg=24)

    fire = sphere(f'fire{i}', 1.0, (x, 2.85, 0.1), FIRE); fire.scale = (0.001,) * 3
    spark = sphere(f'spark{i}', 1.0, (x, 3.4, 0.05), SPARKM, 12); spark.scale = (0.001,) * 3
    cyls.append(dict(x=x, piston=piston, rod=rod, throw=throw, valves=valves, fire=fire, spark=spark))

# floor (glossy, so the engine reflects in it)
fl = bpy.data.objects.new('floor', bpy.data.meshes.new('floor'))
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=60); bm.to_mesh(fl.data); bm.free()
fl.data.materials.append(FLOOR); link(fl); fl.location = (0, -2.4, 0)
fl.rotation_euler = (math.pi / 2 * 0 - math.pi / 2 * 0, 0, 0)
fl.rotation_euler = (-math.pi / 2, 0, 0)     # grid lies in XY by default; rotate flat into XZ (root maps it to ground)

# ---------------- world & lights ----------------
world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.012, 0.016, 0.03, 1); bg.inputs['Strength'].default_value = 1.0

def area(name, loc, target, size, color, power):
    d = bpy.data.lights.new(name, 'AREA'); d.size = size; d.color = color; d.energy = power
    o = bpy.data.objects.new(name, d); scene.collection.objects.link(o); o.location = loc
    c = o.constraints.new('TRACK_TO'); c.target = target; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    return o

tgt = bpy.data.objects.new('lookat', None); scene.collection.objects.link(tgt)
mid = bpy.data.objects.new('mid', None); scene.collection.objects.link(mid); mid.location = P(0, 2, 0)
key = area('key', P(4, 9, 11), mid, 6, (1.0, 0.88, 0.75), 2600)
rimA = area('rimA', P(-10, 3, 5), mid, 4, (0.25, 0.65, 1.0), 3200)
rimB = area('rimB', P(10, 2, 5), mid, 4, (1.0, 0.4, 0.12), 2600)
top = area('top', P(0, 14, 2), mid, 8, (0.9, 0.95, 1.0), 1500)
inner = bpy.data.lights.new('inner', 'POINT'); inner.energy = 900; inner.shadow_soft_size = 0.4; inner.color = (1, 0.85, 0.7)
io = bpy.data.objects.new('inner', inner); scene.collection.objects.link(io); io.location = P(0, 2.2, 1.2)

# ---------------- camera ----------------
cam_d = bpy.data.cameras.new('cam'); cam_d.sensor_fit = 'HORIZONTAL'; cam_d.lens = 21
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 8.0; cam_d.dof.focus_object = tgt
cam = bpy.data.objects.new('cam', cam_d); scene.collection.objects.link(cam); scene.camera = cam
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'

def catmull(pts, u):
    n = len(pts) - 1; x = min(max(u, 0), 1) * n; i = min(int(x), n - 1); f = x - i
    p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n)]
    return 0.5 * ((2 * p1) + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3)

V = lambda *a: Vector(a)
CAM_PTS = [V(-3.6, 3.0, 2.3), V(-2.4, 2.4, 2.6), V(-1.0, 1.3, 2.4), V(0.2, -0.2, 2.6), V(1.4, 0.9, 2.3),
           V(2.9, 2.4, 2.4), V(3.5, 3.2, 3.4), V(3.0, 3.8, 6.5), V(1.5, 3.4, 10.5)]
LOOK_PTS = [V(-3.3, 2.3, 0), V(-2.0, 2.0, 0), V(-0.6, 1.2, 0), V(0.8, 0.8, 0.1), V(2.4, 1.8, 0),
            V(3.4, 2.4, 0), V(2.0, 2.6, 0), V(0.8, 2.4, 0), V(0.6, 2.4, 0)]
sm = lambda x: min(max(x, 0), 1) ** 2 * (3 - 2 * min(max(x, 0), 1))
cl = lambda x: min(max(x, 0), 1)
bump = lambda p, a, b: math.sin(math.pi * (p - a) / (b - a)) ** 2 if a < p < b else 0.0

# ---------------- animate: keyframe every frame (gives Cycles real motion blur) ----------------
def key(o, prop, f, idx=-1):
    o.keyframe_insert(prop, index=idx, frame=f)

for f in range(FPS * DUR):
    t = f / FPS
    theta = 5.0 * t + 2.4 * t * t
    rev = cl((t - 3.6) / 1.2)
    for i, c in enumerate(cyls):
        th = theta + crank_off[i]
        py = R * math.cos(th) + math.sqrt(L * L - R * R * math.sin(th) ** 2)
        c['piston'].location.y = py; key(c['piston'], 'location', f)
        c['throw'].rotation_euler = (th, 0, 0); key(c['throw'], 'rotation_euler', f)
        a = Vector((c['x'], R * math.cos(th), R * math.sin(th))); b = Vector((c['x'], py - 0.1, 0))
        c['rod'].location = (a + b) / 2; c['rod'].scale = (1, (b - a).length, 1)
        c['rod'].rotation_quaternion = Vector((0, 1, 0)).rotation_difference((b - a).normalized())
        key(c['rod'], 'location', f); key(c['rod'], 'scale', f); key(c['rod'], 'rotation_quaternion', f)
        ph = (theta + fire_off[i]) % (4 * math.pi)
        e, n_ = bump(ph, 0.85 * math.pi, 1.95 * math.pi), bump(ph, 1.9 * math.pi, 3.0 * math.pi)
        c['valves'][0].location.y = 3.45 - n_ * 0.18; key(c['valves'][0], 'location', f)
        c['valves'][1].location.y = 3.45 - e * 0.18; key(c['valves'][1], 'location', f)
        burn = (1 - ph / (0.9 * math.pi)) ** 1.6 if ph < 0.9 * math.pi else 0.0
        k = min(1.6, burn * (1 + 0.2 * rev) + (0.8 if ph < 0.15 else 0))
        s = 0.001 + k * 0.55
        c['fire'].scale = (s, s, s); key(c['fire'], 'scale', f)
        sp = (1 - ph / 0.12) if ph < 0.12 else 0.0
        s2 = 0.001 + sp * 0.07
        c['spark'].scale = (s2, s2, s2); key(c['spark'], 'scale', f)
    shaft.rotation_euler = (theta, 0, 0); key(shaft, 'rotation_euler', f)
    fly.rotation_euler = (theta, 0, 0); key(fly, 'rotation_euler', f)
    cam_shaft.rotation_euler = (theta / 2, 0, 0); key(cam_shaft, 'rotation_euler', f)

    u = sm(t / DUR) * 0.55 + cl(t / DUR) * 0.45
    cp_ = catmull(CAM_PTS, u).copy(); lp = catmull(LOOK_PTS, u)
    cp_.x += math.sin(t * 5.1) * 0.012; cp_.y += math.cos(t * 4.3) * 0.012
    cam.location = P(*cp_); key(cam, 'location', f)
    tgt.location = P(*lp); key(tgt, 'location', f)
    cam_d.lens = 21 + 6 * sm(cl((t - 3.2) / 1.8)); key(cam_d, 'lens', f)
    rimB.data.energy = 2600 + 1800 * rev; key(rimB.data, 'energy', f)

# ---------------- render settings ----------------
r = scene.render
r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = 1280, 720; r.resolution_percentage = args.scale
r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '16'
r.use_motion_blur = True; r.motion_blur_shutter = 0.3
cy = scene.cycles
cy.device = 'CPU'; cy.samples = args.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03
cy.use_denoising = True
try: cy.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 5; cy.transmission_bounces = 2
cy.sample_clamp_indirect = 8; cy.caustics_reflective = False; cy.caustics_refractive = False
if args.threads: r.threads_mode = 'FIXED'; r.threads = args.threads
try:
    scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Punchy'
except Exception: pass
scene.view_settings.exposure = 0.3

os.makedirs(args.out, exist_ok=True)
for f in range(args.start, args.end, args.step):
    scene.frame_set(f)
    scene.render.filepath = os.path.join(args.out, f'f{f:04d}.png')
    bpy.ops.render.render(write_still=True)
    print('rendered', f, flush=True)
