"""Rendu 3D (Blender bpy) des plans de Papi Gérard, style blocs Roblox.
Usage : python3 scene3d.py shots.json outdir
Chaque plan : {"name", "set": salon|porte|noir, "cam": preset, "g": {...pose Gérard...}, "m": {...Monique...} ou null,
               "variants": ["base","talk","blink"]}"""
import bpy, math, json, sys, os
from mathutils import Vector

R = math.radians


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


_mats = {}


def mat(name, rgb, rough=0.5):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[(c / 255) ** 2.2 for c in rgb], 1)
    b.inputs["Roughness"].default_value = rough
    _mats[name] = m
    return m


def _fin(o, m, bevel):
    if bevel:
        bv = o.modifiers.new("bv", "BEVEL"); bv.width = bevel; bv.segments = 3
    o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o


def box(loc, size, m, bevel=0.06, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=[R(a) for a in rot])
    o = bpy.context.object
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(scale=True)
    _fin(o, m, bevel)
    if parent: _par(o, parent)
    return o


def sph(loc, r, m, scale=(1, 1, 1), parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=24, ring_count=12)
    o = bpy.context.object; o.scale = scale
    o.data.materials.append(m); bpy.ops.object.shade_smooth()
    if parent: _par(o, parent)
    return o


def cyl(loc, r, d, m, rot=(0, 0, 0), verts=32, parent=None, bevel=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc, rotation=[R(a) for a in rot])
    o = bpy.context.object
    _fin(o, m, min(r, d) * 0.2 if bevel else 0)
    if parent: _par(o, parent)
    return o


def empty(loc, parent=None):
    bpy.ops.object.empty_add(location=loc)
    e = bpy.context.object
    if parent: _par(e, parent)
    return e


def _par(o, p):
    mw = o.matrix_world.copy()
    o.parent = p
    o.matrix_world = mw


# ------------------------------------------------------------------ palette
def P():
    return dict(
        SKIN=mat("skin", (240, 188, 150)), MARCEL=mat("marcel", (226, 214, 168), 0.75), STAIN=mat("stain", (176, 132, 70), 0.8),
        PANTS=mat("pants", (96, 92, 88), 0.7), SOCK=mat("sock", (250, 250, 250), 0.8), SLIP=mat("slip", (128, 56, 118), 0.8),
        HAIR=mat("hair", (240, 240, 242), 0.6), FRAME=mat("frame", (86, 46, 24), 0.35), LENS=mat("lens", (215, 235, 255), 0.05),
        BLACK=mat("black", (22, 18, 26), 0.3), WHITE=mat("white", (255, 255, 255), 0.3), NOSE=mat("nose", (226, 120, 110), 0.4),
        TAPE=mat("tape", (248, 248, 238), 0.6), MOUTH=mat("mouth", (110, 30, 40), 0.5), TEAR=mat("tear", (140, 200, 255), 0.05),
        BLUSH=mat("blush", (240, 120, 130), 0.6), PHONE=mat("phone", (28, 28, 36), 0.25), SCREEN=mat("screen", (120, 220, 255), 0.1),
        # Monique
        MDRESS=mat("mdress", (120, 70, 150), 0.6), MHAIR=mat("mhair", (200, 200, 210), 0.5), PEARL=mat("pearl", (250, 245, 235), 0.2),
        SUIT=mat("suit", (190, 60, 50), 0.4), MSKIN=mat("mskin", (244, 200, 170), 0.5), LIP=mat("lip", (190, 50, 70), 0.4),
        # décor
        WALL=mat("wall", (238, 214, 170), 0.9), PAPER=mat("paper", (214, 190, 150), 0.9), FLOOR=mat("floor", (150, 92, 58), 0.6),
        RUG=mat("rug", (150, 50, 50), 0.9), SOFA=mat("sofa", (110, 120, 80), 0.8), WOOD=mat("wood", (130, 80, 45), 0.6),
        TV=mat("tv", (40, 40, 44), 0.4), TVS=mat("tvs", (90, 170, 210), 0.2), DOOR=mat("door", (160, 105, 60), 0.6),
        SKY=mat("sky", (170, 215, 255), 0.5), LAMP=mat("lamp", (250, 220, 150), 0.6), GREY=mat("grey", (120, 120, 125), 0.6),
    )


# ------------------------------------------------------------------ Papi Gérard
def gerard(C, g):
    """g : x, y, rz (orientation), head_tilt, head_turn, mouth (0/1/2), eyes (open/closed/happy/sad/shock),
    tears, blush, la/ra (angles bras : (avant, côté) en degrés), phone ('l'/'r'/None), pants_open, button_fly"""
    x, y, rz = g.get("x", 0), g.get("y", 0), g.get("rz", 0)
    root = empty((x, y, 0))
    for sx in (-0.5, 0.5):
        box((x + sx, y, 0.95), (0.9, 0.9, 1.1), C["PANTS"], parent=root)
        box((x + sx, y, 0.35), (0.85, 0.85, 0.3), C["SOCK"], 0.04, parent=root)
        box((x + sx, y - 0.15, 0.12), (1.0, 1.2, 0.25), C["SLIP"], 0.08, parent=root)
    box((x, y, 2.35), (2.4, 1.2, 1.7), C["MARCEL"], 0.1, parent=root)
    sph((x, y - 0.45, 2.05), 1.0, C["MARCEL"], (1.15, 0.75, 0.85), parent=root)
    sph((x, y - 0.55, 1.45), 0.75, C["SKIN"], (1.3, 0.75, 0.35), parent=root)
    box((x + 0.35, y - 1.12, 2.25), (0.35, 0.05, 0.25), C["STAIN"], 0.02, rot=(-20, 0, 0), parent=root)
    box((x - 0.45, y - 1.05, 1.9), (0.2, 0.05, 0.15), C["STAIN"], 0.02, rot=(-25, 0, 0), parent=root)
    if g.get("pants_open"):
        box((x, y - 0.62, 1.42), (0.7, 0.06, 0.25), C["SKIN"], 0.02, parent=root)  # pantalon ouvert
    if g.get("button_fly"):
        cyl((x + 0.9, y - 1.6, 2.9), 0.09, 0.03, C["BLACK"], rot=(70, 20, 0), parent=root)
    # bras (pivot épaule)
    for side, key in ((-1, "la"), (1, "ra")):
        fwd, out = g.get(key, (20, 12))
        sh = empty((x + side * 1.45, y - 0.1, 2.95), root)
        box((x + side * 1.45, y - 0.1, 2.25), (0.75, 0.75, 1.5), C["SKIN"], 0.12, parent=sh)
        sph((x + side * 1.45, y - 0.1, 1.45), 0.34, C["SKIN"], parent=sh)
        if g.get("phone") == ("l" if side < 0 else "r"):
            box((x + side * 1.45, y - 0.45, 1.35), (0.45, 0.08, 0.8), C["PHONE"], 0.03, parent=sh)
            box((x + side * 1.45, y - 0.5, 1.35), (0.38, 0.02, 0.68), C["SCREEN"], 0, parent=sh)
        sh.rotation_euler = (R(-fwd), R(side * out), 0)
    # tête (pivot cou)
    nk = empty((x, y, 3.2), root)
    cyl((x, y, 3.85), 0.85, 1.3, C["SKIN"], verts=40, parent=nk)
    for sx in (-1, 1):
        for k in range(3):
            sph((x + sx * 0.86, y + 0.1 - k * 0.15, 3.95 - k * 0.18), 0.19, C["HAIR"], (0.7, 1, 0.6), parent=nk)
    cyl((x, y + 0.05, 4.52), 0.6, 0.04, C["HAIR"], parent=nk)
    eyes = g.get("eyes", "open")
    for sx, dz in ((-0.32, 0.0), (0.32, -0.06)):
        box((x + sx, y - 0.86, 3.98 + dz), (0.5, 0.08, 0.38), C["FRAME"], 0.03, parent=nk)
        box((x + sx, y - 0.9, 3.98 + dz), (0.4, 0.04, 0.28), C["LENS"], 0.02, parent=nk)
        if eyes == "closed":
            box((x + sx, y - 0.93, 3.95 + dz), (0.18, 0.03, 0.03), C["BLACK"], 0, parent=nk)
        elif eyes == "happy":
            box((x + sx, y - 0.93, 3.97 + dz), (0.16, 0.03, 0.03), C["BLACK"], 0, rot=(0, 30, 0), parent=nk)
        elif eyes == "shock":
            sph((x + sx, y - 0.93, 3.98 + dz), 0.11, C["WHITE"], parent=nk)
            sph((x + sx, y - 1.02, 3.98 + dz), 0.05, C["BLACK"], parent=nk)
        else:
            dzz = -0.04 if eyes == "sad" else 0
            sph((x + sx, y - 0.93, 3.96 + dz + dzz), 0.075, C["BLACK"], parent=nk)
            sph((x + sx + 0.025, y - 0.99, 3.99 + dz + dzz), 0.022, C["WHITE"], parent=nk)
    box((x, y - 0.9, 3.97), (0.2, 0.1, 0.16), C["TAPE"], 0.02, parent=nk)
    brow = {"sad": -18, "shock": 0, "angry": 14, "determined": 16, "closed": -6, "happy": -6}.get(eyes, -8)
    bz = 4.3 if eyes == "shock" else 4.25
    for sx in (-0.32, 0.32):
        box((x + sx, y - 0.85, bz), (0.42, 0.1, 0.1), C["HAIR"], 0.03, rot=(0, (brow if sx < 0 else -brow), 0), parent=nk)
    sph((x, y - 0.98, 3.72), 0.2, C["NOSE"], (1, 0.9, 0.9), parent=nk)
    box((x, y - 0.9, 3.55), (0.75, 0.12, 0.16), C["HAIR"], 0.05, parent=nk)
    mo = g.get("mouth", 0)
    if mo:
        box((x, y - 0.86, 3.36 - 0.03 * mo), (0.32, 0.06, 0.1 + 0.1 * mo), C["MOUTH"], 0.03, parent=nk)
    else:
        box((x, y - 0.86, 3.4), (0.3, 0.05, 0.05), C["MOUTH"], 0.02, parent=nk)
    if g.get("blush", 1):
        for sx in (-0.6, 0.6):
            sph((x + sx, y - 0.72, 3.62), 0.12, C["BLUSH"], (1, 0.3, 0.6), parent=nk)
    if g.get("tears"):
        for sx in (-0.38, 0.38):
            sph((x + sx, y - 0.95, 3.68), 0.07, C["TEAR"], (0.8, 0.5, 1.4), parent=nk)
            sph((x + sx, y - 0.93, 3.45), 0.06, C["TEAR"], (0.8, 0.5, 1.2), parent=nk)
    nk.rotation_euler = (R(-g.get("head_tilt", 0)), R(g.get("head_roll", 0)), R(g.get("head_turn", 0)))
    root.rotation_euler = (0, 0, R(rz))
    return root


# ------------------------------------------------------------------ Monique
def monique(C, m):
    x, y, rz = m.get("x", 0), m.get("y", 0), m.get("rz", 0)
    root = empty((x, y, 0))
    for sx in (-0.4, 0.4):
        box((x + sx, y, 0.6), (0.7, 0.7, 1.2), C["MSKIN"], 0.08, parent=root)
        box((x + sx, y - 0.1, 0.1), (0.75, 1.0, 0.2), C["BLACK"], 0.05, parent=root)
    box((x, y, 1.6), (1.9, 1.1, 1.3), C["MDRESS"], 0.15, parent=root)     # jupe
    box((x, y, 2.75), (1.8, 1.0, 1.3), C["MDRESS"], 0.1, parent=root)
    for k in range(7):
        a = R(-60 + k * 20)
        sph((x + math.sin(a) * 0.45, y - 0.5 - math.cos(a) * 0.05, 3.25 - abs(math.sin(a)) * 0.15), 0.07, C["PEARL"], parent=root)
    for side in (-1, 1):
        sh = empty((x + side * 1.2, y, 3.3), root)
        box((x + side * 1.2, y, 2.65), (0.6, 0.6, 1.3), C["MDRESS"], 0.1, parent=sh)
        sph((x + side * 1.2, y, 1.95), 0.28, C["MSKIN"], parent=sh)
        if side == 1 and m.get("suitcase"):
            box((x + side * 1.5, y, 1.1), (0.5, 1.6, 1.2), C["SUIT"], 0.08, parent=sh)
        sh.rotation_euler = (R(-m.get("arm", 0) if side < 0 else 0), 0, 0)
    nk = empty((x, y, 3.45), root)
    cyl((x, y, 4.05), 0.75, 1.15, C["MSKIN"], verts=40, parent=nk)
    sph((x, y + 0.15, 4.62), 0.78, C["MHAIR"], (1, 1, 0.45), parent=nk)
    sph((x, y + 0.55, 4.85), 0.35, C["MHAIR"], parent=nk)                 # chignon
    for sx in (-0.28, 0.28):
        sph((x + sx, y - 0.74, 4.15), 0.07, C["BLACK"], parent=nk)
        box((x + sx, y - 0.74, 4.3), (0.3, 0.06, 0.06), C["MHAIR"], 0.02, rot=(0, (-14 if sx < 0 else 14), 0), parent=nk)
    sph((x, y - 0.8, 3.95), 0.11, C["MSKIN"], parent=nk)
    box((x, y - 0.75, 3.72), (0.34, 0.05, 0.06 + 0.08 * m.get("mouth", 0)), C["LIP"], 0.02, parent=nk)
    for sx in (-0.45, 0.45):
        sph((x + sx, y - 0.5, 3.9), 0.07, C["PEARL"], parent=nk)   # boucles d'oreilles
    nk.rotation_euler = (R(-m.get("head_tilt", 0)), 0, R(m.get("head_turn", 0)))
    root.rotation_euler = (0, 0, R(rz))


# ------------------------------------------------------------------ décors
def salon(C):
    box((0, 3, -0.05), (24, 16, 0.1), C["FLOOR"], 0)
    box((0, 4.5, 4.5), (24, 0.2, 9), C["PAPER"], 0)
    for i in range(-11, 12):
        box((i * 1.0, 4.38, 4.5), (0.08, 0.02, 9), C["WALL"], 0)   # papier peint rayé
    box((0, -12.6, 4.5), (24, 0.2, 9), C["PAPER"], 0)
    box((-1.5, -12.45, 2.6), (2.2, 0.1, 2.6), C["SKY"], 0.0)   # fenêtre (vue de dos)
    box((0, 0.5, 0.01), (7, 5, 0.02), C["RUG"], 0)
    # canapé creusé derrière Gérard
    box((0, 3.4, 0.9), (5, 1.6, 1.0), C["SOFA"], 0.15)
    box((0, 4.0, 1.9), (5, 0.5, 1.8), C["SOFA"], 0.15)
    for sx in (-2.6, 2.6):
        box((sx, 3.4, 1.4), (0.5, 1.6, 1.6), C["SOFA"], 0.15)
    box((0, 3.3, 1.4), (1.4, 1.2, 0.08), C["GREY"], 0.04)          # creux
    # télé + meuble
    box((-4.8, 1.8, 0.9), (2.2, 1.2, 1.8), C["WOOD"], 0.05)
    box((-4.8, 1.8, 2.6), (2.0, 1.4, 1.6), C["TV"], 0.12)
    box((-4.8, 1.08, 2.6), (1.6, 0.05, 1.2), C["TVS"], 0.02)
    # table basse + mots croisés
    box((2.6, -0.4, 0.55), (2.0, 1.2, 0.12), C["WOOD"], 0.03)
    for dx in (-0.85, 0.85):
        box((2.6 + dx, -0.4, 0.27), (0.12, 0.12, 0.55), C["WOOD"], 0.02)
    box((2.4, -0.4, 0.63), (0.7, 0.5, 0.03), C["WHITE"], 0.0, rot=(0, 0, 15))
    # lampe
    cyl((4.8, 3.2, 1.6), 0.06, 3.2, C["GREY"])
    cyl((4.8, 3.2, 3.3), 0.5, 0.6, C["LAMP"])
    # cadre photo (Monique)
    box((2.6, 4.35, 4.2), (1.0, 0.06, 1.2), C["WOOD"], 0.03)
    box((2.6, 4.3, 4.2), (0.8, 0.04, 1.0), C["MDRESS"], 0.0)


def porte(C):
    box((0, 3, -0.05), (24, 16, 0.1), C["FLOOR"], 0)
    box((0, 3.5, 4.5), (24, 0.2, 9), C["PAPER"], 0)
    box((0.6, 3.45, 2.3), (2.6, 0.3, 4.6), C["SKY"], 0.0)           # ouverture de la porte
    box((-0.8, 3.0, 2.3), (0.2, 1.2, 4.4), C["DOOR"], 0.04, rot=(0, 0, 60))  # battant ouvert
    box((0.6, 3.3, 4.7), (3.0, 0.3, 0.25), C["WOOD"], 0.03)


def noir(C):
    box((0, 3, -0.05), (24, 16, 0.1), C["FLOOR"], 0)
    box((0, 4.5, 4.5), (24, 0.2, 9), C["PAPER"], 0)


SETS = dict(salon=salon, porte=porte, noir=noir)

CAMS = {   # position, rotation (deg), focale
    "wide": ((0.6, -11.5, 4.0), (84, 0, 3), 30),
    "mid": ((0.4, -7.5, 3.6), (84, 0, 3), 40),
    "face": ((0.2, -6.6, 3.3), (86, 0, 2), 42),
    "xface": ((0.1, -5.0, 3.75), (89, 0, 1), 50),
    "back": ((0.4, 2.45, 3.0), (80, 0, 180), 22),
    "low": ((1.2, -6.0, 1.6), (98, 0, 8), 32),
    "door": ((-1.6, -8.5, 3.4), (84, 0, -6), 36),
    "selfie": ((0.3, -3.4, 2.9), (101, 0, 4), 26),
}


def lights_cam(cam, warm=True):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (1.0, 0.92, 0.8, 1); bg.inputs[1].default_value = 0.4
    bpy.ops.object.light_add(type="SUN", location=(4, -6, 9), rotation=(R(52), 0, R(28)))
    bpy.context.object.data.energy = 2.2; bpy.context.object.data.angle = R(10)
    bpy.ops.object.light_add(type="AREA", location=(-3, -6, 6), rotation=(R(55), 0, R(-25)))
    bpy.context.object.data.energy = 300; bpy.context.object.data.size = 6
    loc, rot, lens = CAMS[cam]
    bpy.ops.object.camera_add(location=loc, rotation=[R(a) for a in rot])
    sc.camera = bpy.context.object; bpy.context.object.data.lens = lens
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = 50
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = int(os.environ.get("SAMPLES", 14)); sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.view_settings.view_transform = "Standard"


def render_shot(shot, outdir):
    for v in shot.get("variants", ["base"]):
        reset(); _mats.clear()
        C = P()
        SETS[shot.get("set", "salon")](C)
        g = dict(shot.get("g") or {})
        if g is not None and shot.get("g") is not None:
            if v == "talk": g["mouth"] = 2
            if v == "talk1": g["mouth"] = 1
            if v == "blink": g["eyes"] = "closed"
            gerard(C, g)
        if shot.get("m"):
            m = dict(shot["m"])
            if v == "mtalk": m["mouth"] = 1
            monique(C, m)
        lights_cam(shot.get("cam", "mid"))
        bpy.context.scene.render.filepath = os.path.join(outdir, f"{shot['name']}_{v}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    shots = json.load(open(sys.argv[-2]))
    out = sys.argv[-1]
    os.makedirs(out, exist_ok=True)
    only = os.environ.get("ONLY")
    for s in shots:
        if only and s["name"] not in only.split(","):
            continue
        render_shot(s, out)
        print("rendu", s["name"], flush=True)
