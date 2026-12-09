"""Test : Papi Gérard en 3D style Roblox (Blender bpy, rendu sans écran)."""
import bpy, math, sys

OUT = sys.argv[-1] if sys.argv[-1].endswith(".png") else "/tmp/gerard3d.png"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mat(name, rgb, rough=0.45, spec=0.3):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[c / 255 for c in rgb], 1)
    b.inputs["Roughness"].default_value = rough
    return m


def box(name, loc, size, m, bevel=0.06, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=[math.radians(a) for a in rot])
    o = bpy.context.object
    o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new("bv", "BEVEL"); bv.width = bevel; bv.segments = 4
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o


def cyl(name, loc, r, d, m, rot=(0, 0, 0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc,
                                        rotation=[math.radians(a) for a in rot])
    o = bpy.context.object; o.name = name; o.data.materials.append(m)
    bv = o.modifiers.new("bv", "BEVEL"); bv.width = min(r, d) * 0.2; bv.segments = 3
    bpy.ops.object.shade_smooth()
    return o


def sph(name, loc, r, m, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale; o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o


SKIN = mat("skin", (240, 190, 150))
MARCEL = mat("marcel", (232, 222, 180), 0.7)
STAIN = mat("stain", (190, 150, 85), 0.8)
PANTS = mat("pants", (90, 88, 86), 0.7)
SOCK = mat("sock", (250, 250, 250), 0.8)
SLIP = mat("slip", (120, 55, 110), 0.8)
HAIR = mat("hair", (235, 235, 238), 0.6)
FRAME = mat("frame", (80, 45, 25), 0.3)
LENS = mat("lens", (200, 230, 255), 0.05)
BLACK = mat("black", (25, 20, 30), 0.3)
WHITE = mat("white", (255, 255, 255), 0.3)
NOSE = mat("nose", (230, 130, 120), 0.4)
TAPE = mat("tape", (245, 245, 235), 0.6)
MOUTH = mat("mouth", (120, 40, 50), 0.5)
WOOD = mat("wood", (160, 100, 55), 0.6)
WALL = mat("wall", (250, 222, 175), 0.9)
TILE_A = mat("tileA", (250, 248, 240), 0.3)
TILE_B = mat("tileB", (110, 165, 200), 0.3)
FLOOR = mat("floor", (170, 105, 65), 0.6)
RADIO = mat("radio", (200, 60, 50), 0.4)
PHONE = mat("phone", (30, 30, 40), 0.2)
SCREEN = mat("screen", (90, 220, 255), 0.1)

# ---------- Papi Gérard (avatar blocs, gros, timide) ----------
# jambes courtes
for sx in (-0.5, 0.5):
    box("leg", (sx, 0, 0.95), (0.9, 0.9, 1.1), PANTS)
    box("sock", (sx, 0, 0.35), (0.85, 0.85, 0.3), SOCK, 0.04)
    box("slipper", (sx, -0.15, 0.12), (1.0, 1.2, 0.25), SLIP, 0.08)
# torse large + gros ventre
box("torso", (0, 0, 2.35), (2.4, 1.2, 1.7), MARCEL, 0.1)
sph("belly", (0, -0.45, 2.05), 1.0, MARCEL, (1.15, 0.75, 0.85))
sph("belly_skin", (0, -0.55, 1.45), 0.75, SKIN, (1.3, 0.75, 0.35))
box("stain", (0.35, -1.12, 2.25), (0.35, 0.05, 0.25), STAIN, 0.02, rot=(-20, 0, 0))
box("stain2", (-0.45, -1.05, 1.9), (0.2, 0.05, 0.15), STAIN, 0.02, rot=(-25, 0, 0))
# bras nus (marcel), timide : mains jointes devant le ventre
for sx, rz in ((-1, 1), (1, -1)):
    box("arm", (sx * 1.45, -0.25, 2.3), (0.75, 0.75, 1.5), SKIN, 0.12, rot=(25, 0, rz * 18))
    sph("hand", (sx * 0.55, -1.05, 1.75), 0.32, SKIN)
# tête (bloc arrondi type Roblox)
head = cyl("head", (0, 0, 3.85), 0.85, 1.3, SKIN, verts=40)
head.rotation_euler = (0, 0, 0)
head.rotation_euler[0] = math.radians(-8)   # tête baissée, timide
# touffes blanches + mèche
for sx in (-1, 1):
    for k in range(3):
        sph("tuft", (sx * 0.85, 0.1 - k * 0.15, 3.95 - k * 0.18), 0.18, HAIR, (0.7, 1, 0.6))
cyl("comb", (0, 0.05, 4.52), 0.6, 0.04, HAIR, rot=(0, 0, 0))
# lunettes de travers + scotch
for sx, dz in ((-0.32, 0.0), (0.32, -0.06)):
    box("frame", (sx, -0.86, 3.98 + dz), (0.5, 0.08, 0.38), FRAME, 0.03)
    box("lens", (sx, -0.9, 3.98 + dz), (0.4, 0.04, 0.28), LENS, 0.02)
    sph("eye", (sx, -0.93, 3.96 + dz), 0.07, BLACK)
box("tape", (0, -0.9, 3.97), (0.2, 0.1, 0.16), TAPE, 0.02)
# sourcils blancs
for sx in (-0.32, 0.32):
    box("brow", (sx, -0.85, 4.25), (0.42, 0.1, 0.1), HAIR, 0.03, rot=(0, 0, 8 if sx < 0 else -8))
# gros nez rouge
sph("nose", (0, -0.98, 3.72), 0.2, NOSE, (1, 0.9, 0.9))
# moustache + bouche
box("mous", (0, -0.9, 3.55), (0.75, 0.12, 0.16), HAIR, 0.05)
box("mouth", (0, -0.86, 3.4), (0.3, 0.05, 0.06), MOUTH, 0.02)
# joues roses (timide)
for sx in (-0.6, 0.6):
    sph("blush", (sx, -0.72, 3.62), 0.12, NOSE, (1, 0.3, 0.6))

# ---------- cuisine ----------
box("floor", (0, 2, -0.05), (20, 14, 0.1), FLOOR, 0)
box("wall", (0, 4.0, 4), (20, 0.2, 9), WALL, 0)
for i in range(-9, 10):
    for j in range(4):
        box("tile", (i * 0.7, 3.88, 2.2 + j * 0.7), (0.68, 0.04, 0.68), TILE_A if (i + j) % 2 else TILE_B, 0.01)
box("buffet", (-3.6, 3.2, 1.2), (2.2, 1.2, 2.4), WOOD, 0.05)
box("radio", (-3.6, 3.1, 2.75), (1.0, 0.6, 0.7), RADIO, 0.08)
box("table", (3.4, 1.8, 1.6), (2.6, 1.8, 0.15), WOOD, 0.03)
for dx in (-1.1, 1.1):
    for dy in (-0.7, 0.7):
        box("tleg", (3.4 + dx, 1.8 + dy, 0.8), (0.15, 0.15, 1.6), WOOD, 0.02)
box("phone", (3.0, 1.4, 1.72), (0.35, 0.65, 0.06), PHONE, 0.03, rot=(0, 0, 20))
box("screen", (3.0, 1.4, 1.76), (0.29, 0.55, 0.01), SCREEN, 0.0, rot=(0, 0, 20))

# ---------- lumière / caméra / rendu ----------
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.95, 0.85, 0.7, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.4
bpy.ops.object.light_add(type="SUN", location=(4, -6, 9), rotation=(math.radians(50), 0, math.radians(30)))
bpy.context.object.data.energy = 2.6
bpy.context.object.data.angle = math.radians(8)
bpy.ops.object.light_add(type="AREA", location=(-4, -5, 5))
bpy.context.object.data.energy = 150; bpy.context.object.data.size = 5
bpy.ops.object.camera_add(location=(1.2, -8.2, 3.9), rotation=(math.radians(84), 0, math.radians(9)))
sc.camera = bpy.context.object
bpy.context.object.data.lens = 38
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = 50
import os
ENGINE = os.environ.get("ENGINE", "CYCLES")
sc.render.engine = ENGINE
sc.cycles.device = "CPU"
sc.cycles.samples = 32
sc.cycles.use_denoising = True
sc.view_settings.view_transform = "Standard"

sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("OK", OUT)
