"""
BBpay wallet promo frame - Blender script (Cycles, one frame).

Run (PowerShell):
  & $b --factory-startup -b --python "$HOME\Desktop\bbpay_scene.py" -- "$HOME\Desktop\bbpay_frame.png"

Tweak the values in the CONFIG block below if you want to change text or look.
"""
import bpy
import math
import os
import random
import sys

# ----------------------------- CONFIG ---------------------------------
TITLE = "BBpay 波币钱包"
SUBTITLE = "C2C 数字资产交易平台"
COIN_TEXT = "bobi.co"
RES_X, RES_Y = 1920, 1080
SAMPLES = 1024           # max samples (adaptive sampling stops early when clean)
USE_GPU = True           # use NVIDIA/AMD/Intel GPU if one is found, else CPU
HAZE = 0.012             # atmospheric haze density (0 = off)
ELEV = 11.5              # camera looks down by this many degrees
# ----------------------------------------------------------------------

random.seed(7)
PX = 8.64 / 1873.0       # world units per pixel of the reference image
E = math.radians(ELEV)
FACE_ROT = (math.radians(90 - ELEV), 0, 0)   # makes objects face the camera

out_path = os.path.join(os.path.expanduser("~"), "Desktop", "bbpay_frame.png")
if "--" in sys.argv:
    rest = sys.argv[sys.argv.index("--") + 1:]
    if rest:
        out_path = rest[0]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ------------------------------ render setup --------------------------
scene.render.engine = "CYCLES"
cy = scene.cycles
cy.device = "CPU"
if USE_GPU:
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
            try:
                prefs.compute_device_type = kind
                prefs.get_devices()
                gpus = [d for d in prefs.devices if d.type != "CPU"]
                if gpus:
                    for d in prefs.devices:
                        d.use = True
                    cy.device = "GPU"
                    print("Rendering on GPU:", kind, [d.name for d in gpus])
                    break
            except Exception:
                continue
    except Exception as ex:
        print("GPU setup skipped:", ex)
cy.samples = SAMPLES
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.004
cy.adaptive_min_samples = 64
cy.use_denoising = True
try:
    cy.denoiser = "OPENIMAGEDENOISE"
    cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    cy.denoising_prefilter = "ACCURATE"
except Exception:
    pass
# realistic light transport
cy.max_bounces = 24
cy.diffuse_bounces = 6
cy.glossy_bounces = 12
cy.transmission_bounces = 16
cy.transparent_max_bounces = 16
cy.volume_bounces = 2
cy.sample_clamp_indirect = 10.0
cy.caustics_reflective = False   # keep fireflies down; glass still refracts
cy.caustics_refractive = False
cy.blur_glossy = 0.5
scene.render.film_transparent = False
scene.cycles.film_exposure = 1.0
scene.render.resolution_x = RES_X
scene.render.resolution_y = RES_Y
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = out_path
try:
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
except Exception:
    pass

# world: deep navy
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.002, 0.006, 0.03, 1)
bg.inputs[1].default_value = 1.0
if HAZE > 0:                      # thin blue haze: soft light falloff + depth
    wn = world.node_tree.nodes
    sc = wn.new("ShaderNodeVolumeScatter")
    sc.inputs["Color"].default_value = (0.25, 0.45, 1.0, 1)
    sc.inputs["Density"].default_value = HAZE
    sc.inputs["Anisotropy"].default_value = 0.4
    world.node_tree.links.new(sc.outputs[0], wn["World Output"].inputs["Volume"])


# ------------------------------ helpers -------------------------------
def set_in(node, names, value):
    for n in names if isinstance(names, (list, tuple)) else [names]:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return True
    return False


def make_mat(name, base=(0, 0, 0, 1), emit=None, emit_strength=0.0,
             rough=0.3, metallic=0.0, transmission=0.0, ior=1.45, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    set_in(b, "Base Color", base)
    set_in(b, "Roughness", rough)
    set_in(b, "Metallic", metallic)
    set_in(b, ["Transmission Weight", "Transmission"], transmission)
    set_in(b, "IOR", ior)
    set_in(b, "Alpha", alpha)
    if emit:
        set_in(b, "Emission Color", emit)
        set_in(b, "Emission Strength", emit_strength)
    return m


def emissive(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = color
    e.inputs[1].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def shade_smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


def add_cyl(name, r, depth, loc, rot=(0, 0, 0), mat=None, verts=96):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=verts,
                                        location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    shade_smooth(o)
    if mat:
        assign(o, mat)
    return o


def add_torus(name, major, minor, loc, rot=(0, 0, 0), scale=(1, 1, 1), mat=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=128, minor_segments=24,
                                     location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    shade_smooth(o)
    if mat:
        assign(o, mat)
    return o


def find_font(candidates):
    base = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    for f in candidates:
        p = os.path.join(base, f)
        if os.path.exists(p):
            try:
                return bpy.data.fonts.load(p)
            except Exception:
                pass
    return None


CJK_FONT = find_font(["msyhbd.ttc", "msyh.ttc", "simhei.ttf", "simsun.ttc"])
LATIN_FONT = find_font(["segoeuib.ttf", "arialbd.ttf", "msyhbd.ttc"])
print("CJK font:", CJK_FONT.filepath if CJK_FONT else "NOT FOUND (Chinese will not show)")


def add_text(name, body, size, loc, font, mat, extrude=0.03, spacing=1.0,
             rot=FACE_ROT, parent=None):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = extrude * 0.25
    cu.bevel_resolution = 2
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.space_character = spacing
    if font:
        cu.font = font
        cu.font_bold = font
    o = bpy.data.objects.new(name, cu)
    scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    if parent:
        o.parent = parent
    o.data.materials.append(mat)
    return o


def add_box(name, size, loc, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    assign(o, mat)
    return o


# ------------------------------ materials -----------------------------
M_COIN = make_mat("Coin", base=(0.01, 0.06, 0.9, 1), emit=(0.02, 0.1, 1.0, 1),
                  emit_strength=0.7, rough=0.12)
_b = M_COIN.node_tree.nodes["Principled BSDF"]
set_in(_b, ["Coat Weight", "Clearcoat"], 1.0)
set_in(_b, ["Coat Roughness", "Clearcoat Roughness"], 0.03)
M_COIN_LIGHT = make_mat("CoinLight", base=(0.2, 0.45, 1.0, 1),
                        emit=(0.1, 0.3, 1.0, 1), emit_strength=0.9, rough=0.2)
# Real glass: clear surface, mirror smooth, IOR 1.5; colour comes from the
# glass thickness (volume absorption), not from fake emission.
M_GLASS = make_mat("Glass", base=(0.95, 0.98, 1.0, 1), rough=0.0,
                   transmission=1.0, ior=1.5)
def add_absorption(mat, color, density):
    nt = mat.node_tree
    ab = nt.nodes.new("ShaderNodeVolumeAbsorption")
    ab.inputs["Color"].default_value = color
    ab.inputs["Density"].default_value = density
    out = [n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial"][0]
    nt.links.new(ab.outputs[0], out.inputs["Volume"])


def add_bump(mat, scale, strength, detail=8.0):
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = detail
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
    bsdf = nt.nodes["Principled BSDF"]
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


add_absorption(M_GLASS, (0.22, 0.52, 1.0, 1), 3.0)

M_GLOW_BLUE = emissive("GlowBlue", (0.04, 0.2, 1.0, 1), 1.2)
M_GLOW_CYAN = emissive("GlowCyan", (0.15, 0.5, 1.0, 1), 4.0)
M_WHITE = emissive("White", (1, 1, 1, 1), 1.6)
M_WHITE_SOFT = emissive("WhiteSoft", (0.95, 0.97, 1.0, 1), 1.0)
M_FLOOR = make_mat("Floor", base=(0.004, 0.012, 0.06, 1), rough=0.06,
                   metallic=0.6)
add_bump(M_FLOOR, 60.0, 0.03)
M_PLATFORM = make_mat("Platform", base=(0.02, 0.05, 0.2, 1), rough=0.05,
                      metallic=0.8)

# ------------------------------ camera --------------------------------
DIST = 12.0
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (0, -DIST * math.cos(E), DIST * math.sin(E))
cam.rotation_euler = (math.radians(90 - ELEV), 0, 0)
scene.camera = cam
cam_data.dof.use_dof = True
cam_data.dof.focus_distance = DIST
cam_data.dof.aperture_fstop = 2.4


def to_world(px, py):
    """Reference-image pixel -> world x, z."""
    return ((px - 936) * PX, (532 - py) * PX)


# ------------------------------ coin ----------------------------------
cx, cz = to_world(930, 400)
coin = bpy.data.objects.new("CoinRoot", None)
scene.collection.objects.link(coin)
coin.location = (cx, 0, cz)
coin.rotation_euler = FACE_ROT

disc = add_cyl("CoinDisc", 1.0, 0.14, (0, 0, 0), mat=M_COIN)
disc.parent = coin
# lighter lower arc (the "horizon" in the reference)
arc = add_cyl("CoinArc", 0.96, 0.02, (0, -0.62, 0.075), mat=M_COIN_LIGHT)
arc.scale = (1, 0.38, 1)
arc.parent = coin
bezel = add_torus("CoinBezel", 1.17, 0.17, (0, 0, 0), rot=(math.radians(90), 0, 0),
                  mat=M_GLASS)
bezel.rotation_euler = (0, 0, 0)
bezel.parent = coin
# torus default axis is Z, which already matches the coin axis
ring_thin = add_torus("CoinRingThin", 1.31, 0.022, (0, 0, 0), mat=M_GLOW_CYAN)
ring_thin.parent = coin

# logo mark (two white facets), coordinates in the coin's face plane
def poly_solid(name, pts_px, mat, thick=0.05):
    verts = [(x * PX, -y * PX, 0.075) for x, y in pts_px]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], [list(range(len(verts)))])
    me.update()
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    o.parent = coin
    me.materials.append(mat)
    sol = o.modifiers.new("solid", "SOLIDIFY")
    sol.thickness = thick
    bev = o.modifiers.new("bevel", "BEVEL")
    bev.width = 0.012
    bev.segments = 2
    return o


poly_solid("LogoA", [(-65, -122), (10, -160), (10, 5), (-65, -25)], M_WHITE_SOFT)
poly_solid("LogoB", [(-50, 55), (12, -8), (82, -40), (88, 40), (18, 92)], M_WHITE_SOFT)

add_text("CoinText", COIN_TEXT, 0.26, (0, -0.70 * 1.0, 0.1), LATIN_FONT, M_WHITE,
         extrude=0.01, rot=(0, 0, 0), parent=coin)

# two big flat glass rings around the coin
for i, (rz, rr) in enumerate([(-0.05, 2.52), (-0.55, 2.50)]):
    add_torus(f"GlassRing{i}", rr, 0.10, (cx, 0, cz + rz), scale=(1, 1, 0.35),
              mat=M_GLASS)
    add_torus(f"GlassRingGlow{i}", rr, 0.012, (cx, 0, cz + rz + 0.02),
              mat=M_GLOW_CYAN)

# ------------------------------ text ----------------------------------
tx, tz = to_world(960, 765)
add_text("Title", TITLE, 0.63, (0, 0.2, tz), CJK_FONT, M_WHITE, extrude=0.05)
sx, sz = to_world(940, 875)
add_text("Subtitle", SUBTITLE, 0.2, (0, 0.2, sz), CJK_FONT, M_WHITE_SOFT,
         extrude=0.01, spacing=1.9)
for sign in (-1, 1):
    add_box("Line", (0.5, 0.01, 0.012), (sign * 2.1, 0.2, sz), M_GLOW_CYAN)

# ------------------------------ platform ------------------------------
pz = to_world(0, 1020)[1]
_plat = [
    add_cyl("PlatformBase", 3.05, 0.16, (0, 0, pz - 0.1), mat=M_PLATFORM, verts=128),
    add_cyl("PlatformTop", 2.7, 0.06, (0, 0, pz), mat=M_GLASS, verts=128),
    add_torus("PlatformGlow", 2.78, 0.03, (0, 0, pz + 0.03), mat=M_GLOW_CYAN),
    add_torus("PlatformGlow2", 2.2, 0.02, (0, 0, pz + 0.035), mat=M_GLOW_BLUE),
    add_cyl("PlatformCore", 2.0, 0.02, (0, 0, pz + 0.035), mat=M_GLOW_BLUE, verts=128),
]
for _o in _plat:                      # flatter look like the reference
    _o.scale.y *= 0.4

floor = add_box("Floor", (60, 60, 0.1), (0, 0, pz - 0.3), M_FLOOR)

# light streaks on the floor
for i in range(14):
    ang = math.radians(random.uniform(-65, 65))
    d = random.uniform(3.2, 7.0)
    add_box(f"Streak{i}", (random.uniform(1.2, 3.2), 0.01, 0.01),
            (math.sin(ang) * d, -math.cos(ang) * d * 0.6, pz - 0.2),
            M_GLOW_BLUE, rot=(0, 0, math.radians(random.uniform(-70, 70))))

# ------------------------------ floating cubes ------------------------
# (pixel x, pixel y, size units, depth y)
CUBES = [
    (395, 40, 0.55, -0.5), (172, 270, 0.6, -1.5), (530, 260, 0.26, 0.5),
    (255, 518, 0.5, -1.0), (140, 730, 0.5, -2.5), (75, 410, 0.25, -3.0),
    (1518, 205, 0.6, -0.3), (1800, 430, 0.65, -2.0), (1635, 455, 0.27, 0.5),
    (1680, 705, 0.62, -1.2), (1520, 605, 0.18, 1.0), (330, 880, 0.3, -2.0),
]
M_WIRE = emissive("Wire", (0.2, 0.5, 1.0, 1), 1.6)
for i, (px, py, s, dy) in enumerate(CUBES):
    x, z = to_world(px, py)
    rot = (random.uniform(0, 3), random.uniform(0, 3), random.uniform(0, 3))
    bpy.ops.mesh.primitive_cube_add(size=s, location=(x, dy, z), rotation=rot)
    c = bpy.context.active_object
    c.name = f"Cube{i}"
    assign(c, M_GLASS)
    b = c.modifiers.new("bev", "BEVEL")
    b.width = s * 0.12
    b.segments = 4
    shade_smooth(c)
    # glowing edges
    bpy.ops.mesh.primitive_cube_add(size=s * 1.001, location=(x, dy, z), rotation=rot)
    w = bpy.context.active_object
    w.name = f"CubeEdge{i}"
    wf = w.modifiers.new("wire", "WIREFRAME")
    wf.thickness = s * 0.022
    assign(w, M_WIRE)

# sparkle particles
for i in range(70):
    x = random.uniform(-4.2, 4.2)
    z = random.uniform(-2.0, 2.6)
    dy = random.uniform(-3, 1.5)
    r = random.uniform(0.01, 0.04)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=12, ring_count=8,
                                         location=(x, dy, z))
    p = bpy.context.active_object
    assign(p, M_GLOW_CYAN)

# ------------------------------ lights --------------------------------
def area(name, loc, energy, color, size, target):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = color
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    c = lo.constraints.new("TRACK_TO")
    c.target = target
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    return lo


def softbox(name, loc, size, strength, color, aim_obj):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = (size[0], size[1], 1)
    c = o.constraints.new("TRACK_TO")
    c.target = aim_obj
    c.track_axis = "TRACK_Z"
    c.up_axis = "UP_Y"
    o.visible_camera = False
    o.visible_shadow = False
    assign(o, emissive(name + "M", color, strength))
    return o


aim = bpy.data.objects.new("Aim", None)
scene.collection.objects.link(aim)
aim.location = (0, 0, 0)
softbox("SoftL", (-8, -3, 2), (1.2, 7), 22.0, (0.8, 0.9, 1.0, 1), aim)
softbox("SoftR", (8, -3, 2), (1.2, 7), 22.0, (0.6, 0.8, 1.0, 1), aim)
softbox("SoftTop", (0, -2, 8), (7, 1.6), 14.0, (0.85, 0.92, 1.0, 1), aim)
softbox("SoftBack", (0, 6, 1), (9, 0.7), 12.0, (0.2, 0.5, 1.0, 1), aim)

# a spot light from above makes a visible beam in the haze
_sp = bpy.data.lights.new("Beam", "SPOT")
_sp.energy = 2500
_sp.color = (0.5, 0.7, 1.0)
_sp.spot_size = math.radians(24)
_sp.spot_blend = 0.6
_sp.shadow_soft_size = 0.2
_so = bpy.data.objects.new("Beam", _sp)
scene.collection.objects.link(_so)
_so.location = (0, -0.5, 7)
_so.rotation_euler = (0, 0, 0)
_c = _so.constraints.new("TRACK_TO")
_c.target = coin
_c.track_axis = "TRACK_NEGATIVE_Z"
_c.up_axis = "UP_Y"

area("Key", (0, -6, 5), 120, (0.6, 0.75, 1.0), 3, aim)
area("RimBack", (0, 5, 3), 250, (0.1, 0.35, 1.0), 6, aim)
area("Under", (0, -3, pz + 0.5), 60, (0.1, 0.4, 1.0), 5, aim)

# ------------------------------ glow (compositor) ---------------------
def add_glow():
    try:
        if hasattr(scene, "compositing_node_group"):          # Blender 5.x
            ng = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
            ng.interface.new_socket("Image", in_out="OUTPUT",
                                    socket_type="NodeSocketColor")
            scene.compositing_node_group = ng
            rl = ng.nodes.new("CompositorNodeRLayers")
            gl = ng.nodes.new("CompositorNodeGlare")
            out = ng.nodes.new("NodeGroupOutput")
        else:                                                   # 4.x and older
            scene.use_nodes = True
            ng = scene.node_tree
            for n in list(ng.nodes):
                ng.nodes.remove(n)
            rl = ng.nodes.new("CompositorNodeRLayers")
            gl = ng.nodes.new("CompositorNodeGlare")
            out = ng.nodes.new("CompositorNodeComposite")
        if "Type" in gl.inputs:                                 # 5.x sockets
            for t in ("Bloom", "Fog Glow"):
                try:
                    gl.inputs["Type"].default_value = t
                    break
                except Exception:
                    continue
            for k, v in (("Threshold", 0.9), ("Strength", 0.55), ("Size", 0.55),
                         ("Smoothness", 0.3), ("Quality", "High")):
                try:
                    gl.inputs[k].default_value = v
                except Exception:
                    pass
        else:                                                   # 4.x properties
            for t in ("BLOOM", "FOG_GLOW"):
                try:
                    gl.glare_type = t
                    break
                except Exception:
                    continue
            for attr, val in (("threshold", 0.9), ("quality", "HIGH"), ("size", 7),
                              ("mix", -0.5)):
                try:
                    setattr(gl, attr, val)
                except Exception:
                    pass
        ng.links.new(rl.outputs[0], gl.inputs[0])
        last = gl
        try:                                    # subtle chromatic aberration
            ld = ng.nodes.new("CompositorNodeLensdist")
            if "Dispersion" in ld.inputs:
                ld.inputs["Dispersion"].default_value = 0.015
            if "Distort" in ld.inputs:
                ld.inputs["Distort"].default_value = 0.0
            ng.links.new(last.outputs[0], ld.inputs[0])
            last = ld
        except Exception as ex:
            print("Lens effect skipped:", ex)
        ng.links.new(last.outputs[0], out.inputs[0])
        print("Glow: enabled")
    except Exception as ex:
        print("Glow skipped:", ex)


add_glow()

# ------------------------------ render --------------------------------
bpy.ops.render.render(write_still=True)
print("DONE ->", out_path)
