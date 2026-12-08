"""Moteur Noé v3 — voxel articulé, caméra, décors animés, HUD arcade.
Rendu 540x960 puis x2 (1080x1920)."""
import math, os, random, subprocess, sys, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, UP = 540, 960, 30, 2
SR = 44100
sys.path.insert(0, os.path.join(HERE, "..", "noe2"))
import noe as audio  # tts, music, sfx, chunk_words (v2)

FONTD = os.path.join(HERE, "..", "noe2", "fonts")
_fc = {}


def F(kind, sz):
    if (kind, sz) not in _fc:
        name = {"title": "press-start-2p-latin-400-normal.ttf", "sub": "silkscreen-latin-700-normal.ttf",
                "hud": "silkscreen-latin-400-normal.ttf"}[kind]
        _fc[(kind, sz)] = ImageFont.truetype(os.path.join(FONTD, name), sz)
    return _fc[(kind, sz)]


OUT = (20, 12, 36)
TOTAL = 30  # jours avant les secours
YEL, CYAN, PINK, RED, GRN, ORA, WHITE = (255, 214, 64), (90, 230, 255), (255, 110, 200), (240, 60, 70), (90, 230, 120), (255, 140, 40), (255, 255, 255)
SKIN, HAIR, SHIRT, JEAN, SHOE = (255, 202, 160), (96, 56, 30), (226, 96, 58), (56, 74, 128), (238, 238, 244)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def back(x):  # easeOutBack (dépassement)
    x = max(0.0, min(1.0, x)); c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def lerp(a, b, x):
    return a + (b - a) * x


# ============================================================ caméra / canevas
class Cv:
    """Dessin en coordonnées monde, transformées par la caméra (centre ox,oy ; zoom z)."""

    def __init__(self, img, ox, oy, z):
        self.img, self.d, self.ox, self.oy, self.z = img, ImageDraw.Draw(img), ox, oy, z

    def T(self, x, y):
        return ((x - self.ox) * self.z + W / 2, (y - self.oy) * self.z + H / 2)

    def poly(self, pts, fill=None, outline=OUT, width=2):
        q = [self.T(*p) for p in pts]
        self.d.polygon(q, fill=fill)
        if outline and width:
            w = max(1, int(round(width * self.z)))
            self.d.line(q + [q[0]], fill=outline, width=w, joint="curve")

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, width=2):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, outline, width if outline else 0)

    def line(self, pts, fill, width=2):
        self.d.line([self.T(*p) for p in pts], fill=fill, width=max(1, int(round(width * self.z))), joint="curve")

    def ell(self, x0, y0, x1, y1, fill=None, outline=None, width=2):
        a, b = self.T(x0, y0), self.T(x1, y1)
        self.d.ellipse([a[0], a[1], b[0], b[1]], fill=fill, outline=outline, width=max(1, int(round(width * self.z))) if outline else 0)


def rot(x, y, a):
    c, s = math.cos(a), math.sin(a)
    return (x * c - y * s, x * s + y * c)


def cub(cv, P, ang, r, dep, col, out=OUT, lw=2):
    """Pavé voxel. P = pivot monde, ang = rotation (rad), r = (x0,y0,x1,y1) rectangle local de la face avant.
    Renvoie une fonction local->monde pour poser des détails sur la face avant."""
    x0, y0, x1, y1 = r
    loc = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    c = [(P[0] + rx, P[1] + ry) for rx, ry in (rot(px, py, ang) for px, py in loc)]
    D = (dep * 0.62, -dep * 0.5)
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        e = (b[0] - a[0], b[1] - a[1])
        n = (e[1], -e[0])
        ln = math.hypot(*n) or 1
        n = (n[0] / ln, n[1] / ln)
        if n[0] * D[0] + n[1] * D[1] > 0:
            k = 1.0 + 0.2 * (-n[1]) - 0.32 * max(0, n[0]) + 0.1 * max(0, -n[0])
            cv.poly([a, b, (b[0] + D[0], b[1] + D[1]), (a[0] + D[0], a[1] + D[1])], shade(col, k), out, lw)
    cv.poly(c, col, out, lw)
    return lambda lx, ly: (P[0] + rot(lx, ly, ang)[0], P[1] + rot(lx, ly, ang)[1])


def lrect(cv, M, x0, y0, x1, y1, col, out=None):
    cv.poly([M(x0, y0), M(x1, y0), M(x1, y1), M(x0, y1)], col, out, 1 if out else 0)


# ============================================================ images clés
class K:
    """Suite d'images clés : [(t, {params}, durée_transition)]. Interpole avec lissage."""

    def __init__(self, base, keys=()):
        self.base, self.keys = dict(base), sorted(keys, key=lambda k: k[0])

    def at(self, t):
        cur = dict(self.base)
        for kt, vals, dur in self.keys:
            if t < kt:
                break
            a = 1.0 if dur <= 0 else ease((t - kt) / dur)
            nxt = dict(cur); nxt.update(vals)
            for k, v in nxt.items():
                if isinstance(v, (int, float)) and isinstance(cur.get(k), (int, float)):
                    cur[k] = lerp(cur[k], v, a)
                elif a > 0.5 or k not in cur:
                    cur[k] = v
        return cur


# ============================================================ Noé (squelette)
NOE_BASE = dict(x=0, y=0, s=1.25, lean=0, head=0, turn=0, look=0, lookY=0, squash=1.0,
                laS=12, laE=8, raS=12, raE=8, llH=4, llK=0, rlH=4, rlK=0, blink=0,
                mood="normal", hold_r=None, hold_l=None, glasses=False, wet=0, puff=0)

POSES = {
    "idle": dict(laS=12, laE=8, raS=12, raE=8, llH=4, llK=0, rlH=4, rlK=0, lean=0),
    "panic": dict(laS=165, laE=25, raS=165, raE=25),
    "head": dict(laS=150, laE=135, raS=150, raE=135),
    "present": dict(laS=75, laE=-15, raS=75, raE=-15),
    "shrug": dict(laS=35, laE=-95, raS=35, raE=-95),
    "point": dict(raS=110, raE=-5, laS=12, laE=8),
    "phone": dict(raS=172, raE=0, laS=20, laE=10),
    "ear": dict(raS=140, raE=150, laS=14, laE=8),
    "sip": dict(raS=55, raE=125, laS=12, laE=8),
    "hips": dict(laS=40, laE=-110, raS=40, raE=-110),
    "cheer": dict(laS=150, laE=-20, raS=150, raE=-20),
    "facepalm": dict(raS=120, raE=140, laS=12, laE=8, head=8),
    "sit": dict(llH=75, llK=-95, rlH=75, rlK=-95),
    "foot": dict(llH=-60, llK=95, rlH=6, rlK=0, laS=-20, laE=60, raS=30, raE=20),
}


def pose(name, **kw):
    d = dict(POSES[name]); d.update(kw); return d


def walk(t, speed=1.0, amp=1.0):
    """Marche vue de face : genoux levés en alternance, bras opposés aux jambes, rebond du corps."""
    p = t * 7 * speed
    sp = math.sin(p)
    l_up, r_up = max(0, sp) * amp, max(0, -sp) * amp
    return dict(llift=l_up, rlift=r_up,
                llH=4 + 6 * l_up, llK=-10 * l_up, rlH=4 + 6 * r_up, rlK=-10 * r_up,
                laS=14 + 16 * r_up, laE=8 + 30 * r_up,      # bras gauche avance quand la jambe droite se lève
                raS=14 + 16 * l_up, raE=8 + 30 * l_up,
                bob=(1 - abs(math.cos(p))) * 6, lean=math.sin(p) * 2.5)


def noe(cv, P, t, mouth=0.0):
    """Dessine Noé. P = dict de paramètres (voir NOE_BASE). (x,y) = bassin."""
    s = P["s"]
    x, y = P["x"], P["y"] - P.get("bob", 0) * s
    tr_ = P.get("tremble", 0)
    if tr_:
        x += math.sin(t * 71) * 2.5 * tr_ * s
        y += math.cos(t * 53) * 1.5 * tr_ * s
    talk = mouth > 0.04
    breathe = math.sin(t * 2.4) * 1.2 * s
    if talk:
        breathe += math.sin(t * 14) * 1.5 * s
    lean = math.radians(P["lean"])
    sq = P["squash"]
    mood = P["mood"]
    sgn = lambda side: 1 if side == "l" else -1  # écran gauche / droite

    def leg(side):
        hx = x + (-11 if side == "l" else 11) * s
        h = math.radians(P[side + "lH"]) * sgn(side)
        kn = math.radians(P[side + "lK"]) * sgn(side)
        lift = P.get(side + "lift", 0)
        th = 30 * s * sq * (1 - 0.55 * lift)          # cuisse raccourcie = genou qui vient vers nous
        M = cub(cv, (hx, y), h, (-10 * s - 1.5 * s * lift, 0, 10 * s + 1.5 * s * lift, th), 14 * s, shade(JEAN, 1 + 0.12 * lift))
        kp = M(0, th - 2 * s)
        M2 = cub(cv, kp, h + kn, (-9 * s, 0, 9 * s, 28 * s * sq), 13 * s, JEAN)
        fp = M2(0, 26 * s * sq)
        fa = h + kn
        cub(cv, fp, fa, (-12 * s + (-4 * s if side == "l" else 0), 0, 12 * s + (0 if side == "l" else 4 * s), 9 * s), 14 * s, SHOE)
        P["_foot_" + side] = fp

    def arm(side, front):
        sh = 33 if side == "r" else -33
        S = MT(sh * s, -52 * s * sq + breathe)
        a = math.radians(P[side + "aS"]) * sgn(side) + lean
        e = math.radians(P[side + "aE"]) * sgn(side)
        M = cub(cv, S, a, (-8 * s, -2 * s, 8 * s, 30 * s), 10 * s, SHIRT)
        ep = M(0, 28 * s)
        M2 = cub(cv, ep, a + e, (-7 * s, 0, 7 * s, 24 * s), 9 * s, SKIN)
        hp = M2(0, 26 * s)
        it = P.get("hold_" + side)
        if it:
            prop(cv, it, hp, t, s)
        P["_hand_" + side] = hp
        return hp

    # bassin -> torse
    MT_full = None
    leg("r"); leg("l")
    MT = lambda lx, ly: (x + rot(lx, ly, lean)[0], y + rot(lx, ly, lean)[1])
    if not P.get("rfront"):
        arm("r", False)
    MTo = cub(cv, (x, y + 2 * s), lean, (-32 * s, -62 * s * sq + breathe, 32 * s, 0), 20 * s, SHIRT)
    # bretelles + accroc
    lrect(cv, MTo, -22 * s, -60 * s * sq + breathe, -16 * s, -2 * s, (130, 64, 36))
    lrect(cv, MTo, 16 * s, -60 * s * sq + breathe, 22 * s, -2 * s, (130, 64, 36))
    cv.poly([MTo(32 * s, -30 * s), MTo(22 * s, -24 * s), MTo(32 * s, -16 * s)], shade(SHIRT, 0.55), None, 0)
    lrect(cv, MTo, -32 * s, -6 * s, 32 * s, 0, (90, 60, 40))  # ceinture
    neck = MTo(0, -62 * s * sq + breathe)
    # tête
    ha = lean + math.radians(P["head"])
    ha += math.sin(t * 1.7) * 0.02 + (math.sin(t * 9) * 0.03 if talk else 0)
    HW, HH = 44 * s, 76 * s
    MH = cub(cv, neck, ha, (-HW, -HH, HW, 0), 26 * s, SKIN)
    tr = P["turn"] * 9 * s
    # cheveux
    MHair = cub(cv, MH(0, -HH + 10 * s), ha, (-HW - 2 * s, -14 * s, HW + 2 * s, 8 * s), 27 * s, HAIR)
    for i in range(7):
        fx = -HW + i * (2 * HW / 7)
        lrect(cv, MH, fx, -HH + 16 * s, fx + 2 * HW / 7 - 2 * s, -HH + (24 if i % 2 else 30) * s, HAIR)
    lrect(cv, MH, -HW, -HH + 16 * s, -HW + 7 * s, -HH + 44 * s, HAIR)
    tuft = math.sin(t * 6) * 0.15 + P.get("tuftkick", 0)
    cub(cv, MH(10 * s, -HH - 2 * s), ha + tuft - 0.2, (-5 * s, -18 * s, 5 * s, 0), 6 * s, HAIR)
    # visage
    eyeY = -HH + 40 * s + P["lookY"] * 2 * s
    lk = P["look"] * 4 * s + tr * 0.4
    blink = ((t % 3.4) < 0.11) or P["blink"] > 0.5
    big = mood in ("shock", "panic")
    for side, ex in (("l", -22 * s + tr), ("r", 10 * s + tr)):
        if P["glasses"]:
            continue
        if big:
            lrect(cv, MH, ex - 2 * s, eyeY - 6 * s, ex + 14 * s, eyeY + 14 * s, WHITE, OUT)
            lrect(cv, MH, ex + 3 * s + lk * 0.5, eyeY + 1 * s, ex + 9 * s + lk * 0.5, eyeY + 7 * s, OUT)
        elif mood == "happy" and not blink:
            cv.line([MH(ex, eyeY + 6 * s), MH(ex + 6 * s, eyeY), MH(ex + 12 * s, eyeY + 6 * s)], OUT, 3 * s)
        elif blink:
            lrect(cv, MH, ex, eyeY + 4 * s, ex + 12 * s, eyeY + 7 * s, OUT)
        else:
            lrect(cv, MH, ex + 2 * s + lk, eyeY - 2 * s, ex + 11 * s + lk, eyeY + 11 * s, OUT)
            lrect(cv, MH, ex + 3 * s + lk, eyeY - 1 * s, ex + 6 * s + lk, eyeY + 2 * s, WHITE)
            if mood in ("angry", "sad", "tired"):   # paupière
                lrect(cv, MH, ex + 1 * s, eyeY - 3 * s, ex + 12 * s, eyeY + 2 * s, shade(SKIN, 0.85))
        # sourcils
        by = eyeY - 9 * s + {"shock": -7, "panic": -7, "question": -5, "happy": -3}.get(mood, 0) * s
        tilt = {"angry": 4, "sad": -4, "question": -2 if side == "r" else 2}.get(mood, 0) * s
        if side == "l":
            cv.line([MH(ex, by - tilt), MH(ex + 12 * s, by + tilt)], HAIR, 3.5 * s)
        else:
            cv.line([MH(ex, by + tilt), MH(ex + 12 * s, by - tilt)], HAIR, 3.5 * s)
    if P["glasses"]:
        lrect(cv, MH, -26 * s + tr, eyeY - 4 * s, -4 * s + tr, eyeY + 10 * s, (20, 20, 30), OUT)
        lrect(cv, MH, 4 * s + tr, eyeY - 4 * s, 26 * s + tr, eyeY + 10 * s, (20, 20, 30), OUT)
        lrect(cv, MH, -4 * s + tr, eyeY, 4 * s + tr, eyeY + 2 * s, (20, 20, 30))
        lrect(cv, MH, -22 * s + tr, eyeY - 2 * s, -16 * s + tr, eyeY + 1 * s, (120, 200, 255))
    # joues, pansement
    lrect(cv, MH, -HW + 6 * s + tr, -HH + 56 * s, -HW + 14 * s + tr, -HH + 60 * s, (255, 140, 150))
    lrect(cv, MH, HW - 16 * s + tr, -HH + 56 * s, HW - 8 * s + tr, -HH + 60 * s, (255, 140, 150))
    lrect(cv, MH, HW - 20 * s, -HH + 26 * s, HW - 8 * s, -HH + 31 * s, (245, 226, 190))
    if mood == "angry":
        cv.line([MH(-HW + 6 * s, -HH + 24 * s), MH(-HW + 12 * s, -HH + 20 * s)], RED, 2 * s)
    # bouche
    mx, my = -8 * s + tr, -HH + 60 * s
    MR = (110, 24, 40)
    if P["puff"] > 0.5:
        lrect(cv, MH, mx + 4 * s, my + 2 * s, mx + 12 * s, my + 4 * s, MR)
        lrect(cv, MH, -HW + 2 * s + tr, -HH + 50 * s, -HW + 12 * s + tr, -HH + 64 * s, shade(SKIN, 1.1), OUT)
        lrect(cv, MH, HW - 12 * s + tr, -HH + 50 * s, HW - 2 * s + tr, -HH + 64 * s, shade(SKIN, 1.1), OUT)
    elif talk:
        o = (3 + mouth * 12) * s
        wd = (14 + mouth * 4) * s
        lrect(cv, MH, mx + 8 * s - wd / 2, my - 1 * s, mx + 8 * s + wd / 2, my + o, MR, OUT)
        if o > 7 * s:
            lrect(cv, MH, mx + 8 * s - wd / 2 + 3 * s, my + o - 4 * s, mx + 8 * s + wd / 2 - 3 * s, my + o - 1 * s, (240, 110, 130))
            lrect(cv, MH, mx + 8 * s - wd / 2 + 2 * s, my, mx + 8 * s + wd / 2 - 2 * s, my + 2 * s, WHITE)
    elif big:
        lrect(cv, MH, mx + 2 * s, my - 2 * s, mx + 14 * s, my + 12 * s, MR, OUT)
    elif mood in ("sad", "tired"):
        cv.line([MH(mx, my + 5 * s), MH(mx + 8 * s, my + 1 * s), MH(mx + 16 * s, my + 5 * s)], MR, 3 * s)
    elif mood == "gulp":
        cv.line([MH(mx, my + 2 * s), MH(mx + 4 * s, my), MH(mx + 8 * s, my + 2 * s), MH(mx + 12 * s, my), MH(mx + 16 * s, my + 2 * s)], MR, 2.5 * s)
    elif mood == "angry":
        lrect(cv, MH, mx, my, mx + 16 * s, my + 4 * s, MR); lrect(cv, MH, mx + 2 * s, my, mx + 14 * s, my + 2 * s, WHITE)
    elif mood == "smug":
        cv.line([MH(mx, my + 3 * s), MH(mx + 10 * s, my + 3 * s), MH(mx + 16 * s, my - 2 * s)], MR, 3 * s)
    else:
        cv.line([MH(mx, my), MH(mx + 8 * s, my + 4 * s), MH(mx + 16 * s, my)], MR, 3 * s)
    # larmes de peur
    if P.get("tears"):
        for k, ex in enumerate((-17 * s + tr, 15 * s + tr)):
            for i in range(3):
                ph = (t * 2.2 + i / 3 + k * 0.5) % 1
                p0 = MH(ex, eyeY + 14 * s + ph * 34 * s)
                cv.rect(p0[0] - 2 * s, p0[1], p0[0] + 2 * s, p0[1] + 6 * s, (120, 200, 255))
            cv.line([MH(ex, eyeY + 13 * s), MH(ex, eyeY + 30 * s)], (150, 215, 255), 2.5 * s)
    # sueur / eau
    if mood in ("panic", "gulp") or P["wet"] > 0:
        for i in range(2 if P["wet"] == 0 else 4):
            ph = (t * 1.3 + i * 0.37) % 1
            dx_ = (HW - 4 * s) if i % 2 == 0 else (-HW + 2 * s)
            p0 = MH(dx_, -HH + 20 * s + ph * 50 * s)
            cv.poly([(p0[0], p0[1] - 6 * s), (p0[0] + 4 * s, p0[1] + 2 * s), (p0[0] - 4 * s, p0[1] + 2 * s)], (130, 210, 255), None, 0)
    arm("l", True)
    if P.get("rfront"):
        arm("r", True)
    return MH


# ============================================================ objets
def prop(cv, name, p, t, s=1.0):
    x, y = p
    if name == "radio":
        cub(cv, (x, y), 0, (-10 * s, -26 * s, 12 * s, 4 * s), 9 * s, (74, 78, 90))
        cv.line([(x + 8 * s, y - 26 * s), (x + 14 * s, y - 50 * s)], (30, 30, 36), 2.5 * s)
        cv.rect(x - 6 * s, y - 21 * s, x + 8 * s, y - 13 * s, (40, 200, 220) if int(t * 4) % 2 else (20, 90, 100))
        cv.rect(x - 6 * s, y - 8 * s, x - 2 * s, y - 4 * s, RED if int(t * 3) % 2 else (90, 20, 20))
    elif name == "phone":
        cub(cv, (x, y), 0, (-7 * s, -24 * s, 7 * s, 2 * s), 3 * s, (30, 30, 40))
        cv.rect(x - 5 * s, y - 22 * s, x + 5 * s, y - 2 * s, (90, 160, 255) if int(t * 2) % 2 else (60, 120, 220))
    elif name == "cocktail":
        cv.poly([(x - 9 * s, y - 24 * s), (x + 9 * s, y - 24 * s), (x + 3 * s, y - 4 * s), (x - 3 * s, y - 4 * s)], (255, 160, 80), OUT, 1.5)
        cv.line([(x, y - 4 * s), (x, y + 2 * s)], WHITE, 2 * s)
        cv.line([(x + 2 * s, y - 24 * s), (x + 8 * s, y - 40 * s)], (200, 200, 200), 1.5 * s)
        cv.poly([(x + 2 * s, y - 40 * s), (x + 16 * s, y - 44 * s), (x + 12 * s, y - 34 * s)], PINK, OUT, 1)
    elif name == "coconut":
        coconut(cv, x, y + 4 * s, 0.8 * s)
    elif name == "berries":
        berries(cv, x, y + 4 * s, 0.8 * s)


def coconut(cv, x, y, s=1.0):
    cub(cv, (x, y), 0, (-14 * s, -26 * s, 14 * s, 0), 11 * s, (122, 78, 44))
    for ex, ey in ((-6, -18), (1, -21), (7, -16)):
        cv.rect(x + ex * s, y + ey * s, x + (ex + 3) * s, y + (ey + 3) * s, (52, 30, 16))


def berries(cv, x, y, s=1.0):
    for ex, ey in ((-11, -8), (0, -14), (11, -8), (-6, -1), (6, -1), (0, -22)):
        cv.rect(x + (ex - 5) * s, y + (ey - 5) * s, x + (ex + 5) * s, y + (ey + 5) * s, (215, 30, 55), OUT, 1.5)
        cv.rect(x + (ex - 3) * s, y + (ey - 3) * s, x + (ex - 1) * s, y + (ey - 1) * s, (255, 170, 180))
    cv.line([(x, y - 27 * s), (x + 3 * s, y - 36 * s)], (40, 140, 60), 2.5 * s)
    cv.poly([(x + 3 * s, y - 34 * s), (x + 14 * s, y - 38 * s), (x + 6 * s, y - 30 * s)], (60, 170, 80), OUT, 1)


def crab(cv, x, y, t, s=1.0, walk=0.0, snap=0.0, talk=False, wave=0.0, look=0.0):
    """Pince. (x,y) = sol sous le corps. walk = vitesse de marche, snap = claquement 0..1."""
    C = (236, 92, 50)
    ph = t * 18 * (1 if walk else 0.2)
    for side in (-1, 1):
        for i in range(3):
            lift = math.sin(ph + i * 2.1 + (0 if side > 0 else 1)) * 4 * s if walk else 0
            kx, ky = x + side * (22 + i * 5) * s, y - 14 * s - max(0, lift)
            cv.line([(x + side * 12 * s, y - 10 * s + i * 3 * s), (kx, ky), (kx + side * 6 * s, y)], shade(C, 0.7), 3 * s)
    by = y - 8 * s + math.sin(t * 8) * 1.2 * s
    cub(cv, (x, by), 0, (-24 * s, -20 * s, 24 * s, 0), 14 * s, C)
    for side in (-1, 1):
        wv = wave if side == 1 else 0
        ax, ay = x + side * 26 * s, by - 14 * s
        tip = (x + side * 40 * s, by - 36 * s - wv * 22 * s + math.sin(t * 10) * wv * 6 * s)
        cv.line([(ax, ay), tip], C, 5 * s)
        o = (0.35 + 0.55 * abs(math.sin(t * 30))) if snap > 0 else 0.12
        a0 = -math.pi / 2 - side * 0.3
        for k in (-1, 1):
            aa = a0 + k * o
            cub(cv, tip, aa + math.pi / 2, (-4 * s, -16 * s, 4 * s, 0), 6 * s, C, OUT, 1.5)
    for side in (-1, 1):
        ex = x + side * 9 * s
        cv.line([(ex, by - 20 * s), (ex, by - 34 * s)], shade(C, 0.7), 3 * s)
        bl = (t % 2.9) < 0.1
        cv.rect(ex - 5 * s, by - 44 * s, ex + 5 * s, by - (40 if bl else 34) * s, WHITE, OUT, 1.5)
        if not bl:
            cv.rect(ex - 2 * s + look * 2 * s, by - 41 * s, ex + 2 * s + look * 2 * s, by - 37 * s, OUT)
    if talk:
        cv.rect(x - 4 * s, by - 9 * s, x + 4 * s, by - (6 - abs(math.sin(t * 25)) * 4) * s, (90, 20, 20))
    else:
        cv.line([(x - 5 * s, by - 7 * s), (x, by - 5 * s), (x + 5 * s, by - 7 * s)], (90, 20, 20), 2 * s)


def palm(cv, x, y, t, s=1.0):
    sway = math.sin(t * 1.4 + x * 0.01) * 4
    for i in range(8):
        cub(cv, (x + i * 3 * s + sway * i / 8, y - (i + 1) * 20 * s), 0.05 * i, (-7 * s, 0, 7 * s, 20 * s), 6 * s, (132, 88, 52), OUT, 1.5)
    tx, ty = x + 24 * s + sway, y - 164 * s
    for a in (-165, -130, -95, -60, -25, 10):
        r = math.radians(a + math.sin(t * 2 + a) * 5)
        ex, ey = tx + math.cos(r) * 70 * s, ty + math.sin(r) * 26 * s + 26 * s
        mid = ((tx + ex) / 2, ty - 14 * s)
        cv.line([(tx, ty), mid, (ex, ey)], (40, 150, 70), 10 * s)
        cv.line([(tx, ty - 3), (mid[0], mid[1] - 3)], (100, 210, 110), 3 * s)
    for k in (-1, 1):
        cub(cv, (tx + k * 7 * s, ty + 6 * s), 0, (-6 * s, -10 * s, 6 * s, 2 * s), 6 * s, (110, 70, 40), OUT, 1.5)


# ============================================================ décors
def gradient(img, top, bot, y0=0, y1=H, band=6):
    d = ImageDraw.Draw(img)
    n = max(1, int((y1 - y0) / band))
    for i in range(n):
        c = tuple(int(lerp(top[j], bot[j], i / max(1, n - 1))) for j in range(3))
        d.rectangle([0, y0 + i * band, W, y0 + (i + 1) * band], fill=c)


def stars(cv, t, n=60, ymax=380, seed=7):
    rng = random.Random(seed)
    for i in range(n):
        sx, sy = rng.randrange(-200, 1100), rng.randrange(-300, ymax)
        if math.sin(t * 3 + i) > -0.2:
            sz = 2 if i % 4 else 3
            cv.rect(sx, sy, sx + sz, sy + sz, (255, 240, 255))


def cloud(cv, x, y, s=1.0, col=(255, 225, 245)):
    for ox, oy, w, h in ((0, 0, 90, 22), (16, -16, 50, 18), (-20, 8, 130, 14)):
        cv.rect(x + ox * s, y + oy * s, x + (ox + w) * s, y + (oy + h) * s, col)


def spot(img, t, cv):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    for x0, ph in ((60, 0), (480, 2.1), (270, 4.0)):
        a = math.sin(t * 0.6 + ph) * 90
        ld.polygon([(x0 - 8, -10), (x0 + 8, -10), (x0 + a + 90, 620), (x0 + a - 90, 620)], fill=(255, 200, 255, 20))
    img.paste(Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB"))


def island_bg(c, wreck=True, night=0.0):
    """Décor de l'île avec parallaxe. c = contexte (c.img, c.cvp(f))."""
    t = c.t
    top = (int(lerp(40, 14, night)), int(lerp(20, 8, night)), int(lerp(90, 40, night)))
    bot = (int(lerp(214, 70, night)), int(lerp(92, 30, night)), int(lerp(150, 90, night)))
    gradient(c.img, top, bot, 0, H)
    sk = c.cvp(0.15)
    stars(sk, t)
    if night < 0.5:
        sk.ell(560, 300, 680, 420, (255, 172, 84))
        for i in range(5):
            sk.rect(550, 360 + i * 10, 690, 362 + i * 10, bot)
    else:   # lune
        sk.ell(600, 120, 670, 190, (236, 236, 250))
        sk.ell(622, 112, 690, 180, top)
    for i in range(4):
        cloud(sk, ((i * 260 + t * 8) % 1200) - 300, 120 + i * 60, 1.0 - i * 0.12)
    sea = c.cvp(0.5)
    sea.rect(-600, 430, 1600, 640, (36, 42, 116))
    for row in range(8):
        yy = 438 + row * 24
        off = (t * (14 + row * 6)) % 70
        for xx in range(-600, 1600, 70):
            sea.rect(xx + off, yy, xx + off + 26, yy + 3, (92, 124, 224))
    for i in range(6):
        sea.rect(580 + (i % 2) * 10, 436 + i * 14, 660 - i * 8, 439 + i * 14, (255, 176, 124))
    # colline couverte de forêt à l'horizon
    sea.poly([(640, 436), (760, 330), (880, 300), (1000, 340), (1160, 436)], (40, 110, 70))
    for i in range(10):
        tx = 680 + i * 46
        ty = 436 - min(130, 60 + 120 * math.sin(math.pi * (i + 0.5) / 10))
        sea.ell(tx - 26, ty - 18, tx + 26, ty + 26, (54, 140, 84) if i % 2 else (46, 124, 74))
    if wreck:
        wx = 230
        sea.poly([(wx, 520), (wx + 36, 440), (wx + 54, 444), (wx + 26, 524)], (236, 236, 246))
        sea.poly([(wx + 36, 440), (wx + 66, 414), (wx + 72, 428), (wx + 52, 446)], RED)
        for i in range(7):
            ph = (t * 0.4 + i / 7) % 1
            r = 8 + ph * 22
            sea.rect(wx + 50 + ph * 30 - r, 410 - ph * 260 - r, wx + 50 + ph * 30 + r, 410 - ph * 260 + r, (112, 100, 136))
    g = c.cv
    g.poly([(-400, 612), (1300, 612), (1300, 2000), (-400, 2000)], (238, 206, 142))
    rng = random.Random(3)
    for i in range(40):
        sx, sy = rng.randrange(-150, 1050), rng.randrange(622, 718)
        g.rect(sx, sy, sx + 5, sy + 3, (214, 178, 112))
    # écume au bord de l'eau
    for i in range(-6, 18):
        fx = i * 70 + math.sin(t * 1.5 + i) * 10
        g.rect(fx, 610 + math.sin(t * 2 + i) * 3, fx + 46, 616 + math.sin(t * 2 + i) * 3, (240, 246, 255))
    g.rect(-300, 616, 1200, 626, (214, 186, 128))
    # buissons et jungle en lisière
    for bx, by, bs in ((-120, 640, 1.4), (40, 628, 1.0), (840, 628, 1.1), (980, 640, 1.4)):
        bush(g, bx, by, t, bs)
    palm(g, 180, 640, t, 1.1)
    palm(g, 760, 650, t + 2, 0.9)
    return g


def bush(cv, x, y, t, s=1.0):
    sw = math.sin(t * 1.3 + x) * 2
    for ox, oy, r, col in ((0, 0, 60, (34, 110, 60)), (-50, 20, 46, (30, 96, 54)), (54, 16, 50, (40, 124, 68)), (10, -40, 40, (54, 146, 80))):
        cv.ell(x + (ox - r) * s + sw, y + (oy - r) * s, x + (ox + r) * s + sw, y + (oy + r * 0.8) * s, col, OUT, 2)


def foreground(c):
    """Premier plan naturel : sable, coquillages, rochers et feuillage."""
    t = c.t
    fg = c.cv
    rng = random.Random(5)
    for i in range(30):
        sx, sy = rng.randrange(-300, 1200), rng.randrange(760, 1300)
        fg.rect(sx, sy, sx + 6, sy + 4, (200, 164, 104))
    for sx, sy, col in ((300, 800, (255, 220, 230)), (640, 860, (250, 240, 220)), (160, 900, (255, 200, 170))):
        fg.poly([(sx, sy), (sx + 10, sy - 12), (sx + 20, sy)], col)
    cub(fg, (190, 930), 0, (-70, -50, 70, 0), 40, (120, 116, 130))
    cub(fg, (740, 900), 0, (-60, -40, 50, 0), 34, (108, 104, 120))
    for lx, ang in ((120, 0.55), (150, 0.25), (180, 0.85), (770, -0.5), (800, -0.2), (830, -0.8)):
        a = ang + math.sin(t * 1.2 + lx) * 0.06
        base = (lx, 1080)
        tip = (lx + math.sin(a) * 200, 1080 - math.cos(a) * 200)
        mid = ((base[0] + tip[0]) / 2 + 40 * math.cos(a), (base[1] + tip[1]) / 2)
        fg.poly([base, mid, tip, ((base[0] + tip[0]) / 2 - 30 * math.cos(a), (base[1] + tip[1]) / 2)], (34, 120, 62))
        fg.line([base, tip], (70, 160, 90), 3)


def _old_foreground(c):
    fg = c.cvp(1.25)
    fg.rect(-600, 752, 1600, 2000, (22, 12, 44))
    for row in range(6):
        yy = 790 + row * 52
        for i in range(-6, 22):
            xx = i * 62 + (31 if row % 2 else 0)
            fg.ell(xx - 27, yy - 27, xx + 27, yy + 60, (32, 20, 62), (72, 112, 232), 2)


def burst(cv, x, y, r, col, rot_=0.0, n=10):
    pts = []
    for i in range(n * 2):
        a = i * math.pi / n + rot_
        rr = r if i % 2 == 0 else r * 0.5
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    cv.poly(pts, col)


# ============================================================ interface
def text_layer(txt, font, fill, stroke=2, shadow=None, sh=4):
    tmp = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    bb = tmp.textbbox((0, 0), txt, font=font, stroke_width=stroke)
    w, h = bb[2] - bb[0] + 10, bb[3] - bb[1] + 14
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay); ld.fontmode = "1"
    if shadow:
        for k in range(sh, 0, -1):
            ld.text((5 - bb[0], 5 - bb[1] + k), txt, font=font, fill=shadow, stroke_width=stroke, stroke_fill=shadow)
    ld.text((5 - bb[0], 5 - bb[1]), txt, font=font, fill=fill, stroke_width=stroke, stroke_fill=OUT)
    return lay


def paste_pop(img, lay, cx, cy, age, wob=0.0):
    sc = 1.0 + (0.2 - age) / 0.2 * 0.7 if age < 0.2 else 1.0
    if sc != 1.0:
        lay = lay.resize((max(1, int(lay.width * sc)), max(1, int(lay.height * sc))), Image.NEAREST)
    if wob:
        lay = lay.rotate(wob, expand=True, resample=Image.NEAREST)
    img.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)


def fit(txt, font, maxw):
    words, lines, cur = txt.split(), [], []
    tmp = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    for w in words:
        if tmp.textlength(" ".join(cur + [w]), font=font) <= maxw:
            cur.append(w)
        else:
            if cur: lines.append(" ".join(cur))
            cur = [w]
    if cur: lines.append(" ".join(cur))
    return lines


def title(img, l1, l2, age, y=170):
    yy = y
    if l1:
        for ln in fit(l1.upper(), F("title", 24), 500):
            paste_pop(img, text_layer(ln, F("title", 24), YEL, 2, (130, 64, 10)), W / 2, yy, age)
            yy += 34
    if l2:
        sz = 48 if len(l2) <= 9 else (32 if len(l2) <= 14 else 24)
        for ln in fit(l2.upper(), F("title", sz), 510):
            paste_pop(img, text_layer(ln, F("title", sz), CYAN, 2, (30, 40, 150), 6), W / 2, yy + 10, age - 0.08,
                      wob=math.sin(age * 5) * 2 if age < 1 else 0)
            yy += sz + 16


def tag(img, txt, col, x, y, age, ok=False):
    f = F("hud", 24)
    tmp = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    tw = int(tmp.textlength(txt.upper(), font=f)) + (22 if ok else 0)
    lay = Image.new("RGBA", (tw + 22, 38), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay); ld.fontmode = "1"
    ld.rectangle([0, 0, tw + 21, 37], fill=(20, 14, 34), outline=col, width=3)
    ld.text((11, 5), txt.upper(), font=f, fill=col)
    if ok:
        ld.line([(tw - 6, 19), (tw, 26), (tw + 10, 11)], fill=col, width=3)
    paste_pop(img, lay, x, y, age)


def subtitle(d, words, y=690):
    f = F("sub", 32)
    txt = " ".join(w for w, _ in words)
    tw = d.textlength(txt, font=f)
    x = (W - tw) / 2
    d.rectangle([x - 10, y - 8, x + tw + 10, y + 36], fill=(10, 6, 18))
    for w, c in words:
        d.text((x, y), w, font=f, fill=c)
        x += d.textlength(w + " ", font=f)


def icon(d, name, x, y):
    if name == "radio":
        d.rectangle([x + 5, y + 6, x + 19, y + 20], fill=(90, 94, 104)); d.rectangle([x + 8, y + 9, x + 16, y + 12], fill=CYAN); d.line([(x + 17, y + 6), (x + 20, y + 1)], fill=WHITE, width=2)
    elif name == "pince":
        d.rectangle([x + 6, y + 11, x + 19, y + 19], fill=(236, 92, 50)); d.rectangle([x + 3, y + 5, x + 8, y + 10], fill=(236, 92, 50)); d.rectangle([x + 17, y + 5, x + 22, y + 10], fill=(236, 92, 50))
    elif name == "coco":
        d.rectangle([x + 7, y + 6, x + 18, y + 19], fill=(120, 76, 42))
    elif name == "abri":
        d.polygon([(x + 3, y + 20), (x + 13, y + 5), (x + 23, y + 20)], fill=(70, 150, 80)); d.line([(x + 13, y + 5), (x + 13, y + 20)], fill=(130, 86, 50), width=2)
    elif name == "feu":
        d.rectangle([x + 8, y + 5, x + 17, y + 19], fill=ORA); d.rectangle([x + 10, y + 10, x + 15, y + 19], fill=YEL)
    else:
        d.rectangle([x + 8, y + 7, x + 17, y + 17], fill=(110, 110, 130))


def hud(d, jour, life, slots):
    d.rectangle([0, 0, W, 100], fill=(14, 8, 28))
    d.line([(0, 100), (W, 100)], fill=(80, 46, 150), width=2)
    d.text((12, 10), "NOÉ", font=F("hud", 24), fill=WHITE)
    for i in range(12):
        on = (i + 0.5) / 12 <= life / 100
        c = (RED if life < 35 else GRN) if on else (60, 30, 50)
        d.rectangle([12 + i * 16, 42, 12 + i * 16 + 12, 51], fill=c)
    bx = W / 2
    d.rectangle([bx - 34, 8, bx + 34, 50], fill=(30, 20, 10), outline=YEL, width=3)
    lab = f"J{jour}"
    d.text((bx - d.textlength(lab, font=F("title", 24)) / 2, 17), lab, font=F("title", 24), fill=YEL)
    rs = f"SECOURS {TOTAL - jour + 1}J"
    d.text((W - 12 - d.textlength(rs, font=F("hud", 24)), 10), rs, font=F("hud", 24), fill=RED)
    for i in range(12):
        c = YEL if (i + 0.5) / 12 <= max(jour / TOTAL, 0.04) else (60, 30, 50)
        d.rectangle([W - 12 - (12 - i) * 16 + 4, 42, W - 12 - (12 - i) * 16 + 16, 51], fill=c)
    x0 = W / 2 - (5 * 33) / 2 - 18
    for i in range(5):
        x = x0 + i * 33
        if i < len(slots):
            nm, age = slots[i]
            glow = YEL if age < 0.6 and int(age * 10) % 2 == 0 else CYAN
            d.rectangle([x, 62, x + 26, 89], fill=(24, 30, 60), outline=glow, width=3)
            icon(d, nm, x + 1, 63)
        else:
            d.rectangle([x, 62, x + 26, 89], fill=(26, 20, 44), outline=(70, 60, 110), width=2)
            d.rectangle([x + 9, 75, x + 17, 82], fill=(90, 80, 130)); d.rectangle([x + 10, 69, x + 15, 75], outline=(90, 80, 130), width=2)
    d.text((x0 + 5 * 33 + 6, 64), f"{len(slots)}/5", font=F("hud", 24), fill=CYAN)


# ============================================================ rendu
class Ctx:
    pass


def build(ep):
    t = 0.0
    clips, subs = [], []
    for sc in ep["scenes"]:
        sc["_start"] = t
        cur = t + sc.get("pre", 0.2)
        sc["_lines"] = []
        for ln in sc.get("lines", []):
            if ln.get("at") is not None:
                cur = t + ln["at"]
            who = ln.get("who", "noe")
            if who in ("noe", "radio", "narr"):
                a = load_voice(ln, who)
                dur = len(a) / SR
                clips.append((cur, a, who))
            else:
                dur = max(1.0, 0.07 * len(ln["say"]))
            ln["_s"], ln["_e"], ln["_who"] = cur, cur + dur, who
            sc["_lines"].append(ln)
            chunks = audio.chunk_words(ln.get("sub", ln["say"]))
            if who == "narr":   # sous-titres du narrateur en bleu clair
                chunks = [[(w, (150, 225, 255) if c == WHITE else c) for w, c in ch] for ch in chunks]
            tot = sum(len(" ".join(w for w, _ in c)) + 2 for c in chunks)
            cs = cur
            for c in chunks:
                cd = dur * (len(" ".join(w for w, _ in c)) + 2) / tot
                subs.append((cs, cs + cd, c)); cs += cd
            cur += dur + ln.get("gap", 0.12)
        sc["_end"] = max(cur + sc.get("post", 0.25), t + sc.get("min", 0))
        t = sc["_end"]
    return t, clips, subs


def load_voice(ln, who):
    """Voix : fichier fourni (ln['file']) sinon synthèse locale provisoire."""
    if ln.get("file") and os.path.exists(ln["file"]):
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", ln["file"], "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True)
        a = np.frombuffer(r.stdout, np.int16).astype(np.float64) / 32768
        nz = np.where(np.abs(a) > 0.02)[0]
        return a[max(0, nz[0] - 400): nz[-1] + 1500] if len(nz) else a
    return audio.tts(ln["say"].replace("*", ""), who)


def ev_time(sc, ev):
    if "line" in ev:
        return sc["_lines"][ev["line"]]["_s"] + ev.get("dt", 0)
    return sc["_start"] + ev.get("t", 0)


def render(ep, dst, only=None):
    total, clips, subs = build(ep)
    n = int(total * SR) + SR
    voice, noe_v, crab_v = np.zeros(n), np.zeros(n), np.zeros(n)
    for st, a, who in clips:
        i0 = int(st * SR)
        voice[i0:i0 + len(a)] += a
        if who == "noe":
            noe_v[i0:i0 + len(a)] += a
    spf = SR // FPS
    nfr = int(total * FPS) + 2
    env = np.array([np.sqrt(np.mean(noe_v[i * spf:(i + 1) * spf] ** 2)) for i in range(nfr)])
    ref = np.percentile(env[env > 0.01], 90) if np.any(env > 0.01) else 1
    env = np.clip(env / ref, 0, 1)
    env = np.convolve(env, [0.25, 0.5, 0.25], mode="same")
    rs = np.random.RandomState(11)
    fx = np.zeros(n)

    def addfx(kind, at, vol=1.0):
        w = audio.sfx(kind, rs) * vol
        i0 = int(at * SR)
        if 0 <= i0 < n:
            m = min(len(w), n - i0); fx[i0:i0 + m] += w[:m]
    for sc in ep["scenes"]:
        addfx("blip", sc["_start"], 0.7)
        for ev in sc.get("events", []):
            ev["_t"] = ev_time(sc, ev)
            if ev.get("sfx"):
                addfx(ev["sfx"], ev["_t"], ev.get("vol", 1.0))
            elif ev["do"] == "title":
                addfx("power", ev["_t"])
            elif ev["do"] == "slot":
                addfx("coin", ev["_t"])
            elif ev["do"] == "tag":
                addfx("blip", ev["_t"])
        for ln in sc["_lines"]:
            if ln["_who"] == "pince":
                k = ln["_s"]
                while k < ln["_e"]:
                    addfx("squeak", k, 0.9); k += 0.33
            if ln["_who"] == "radio":
                addfx("static", ln["_s"] - 0.3, 0.8)
    mus = audio.music(total)
    m = np.zeros(n); m[:len(mus)] = mus
    # enveloppe de la musique (coupée pendant le crash, etc.)
    if ep.get("music_env"):
        pts = ep["music_env"](ep)
        tt = np.arange(n) / SR
        m *= np.interp(tt, [p_[0] for p_ in pts], [p_[1] for p_ in pts])
    # bruitages réalistes et ambiances (fichiers)
    for bd in (ep.get("beds") or (lambda e: []))(ep):
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", bd["file"], "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True)
        src = np.frombuffer(r.stdout, np.int16).astype(np.float64) / 32768
        src = src[int(bd.get("offset", 0) * SR):]
        L = int((bd["t1"] - bd["t0"]) * SR)
        if L <= 0 or not len(src):
            continue
        if len(src) < L:
            src = np.tile(src, L // len(src) + 1)
        seg = src[:L].copy()
        fi, fo = int(bd.get("fin", 0.05) * SR), int(bd.get("fout", 0.3) * SR)
        if fi: seg[:fi] *= np.linspace(0, 1, min(fi, L))[:len(seg[:fi])]
        if fo: seg[-fo:] *= np.linspace(1, 0, min(fo, L))[-len(seg[-fo:]):]
        i0 = int(bd["t0"] * SR)
        mm = min(L, n - i0)
        if mm > 0:
            fx[i0:i0 + mm] += seg[:mm] * bd.get("vol", 1.0)
    venv = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.6 * np.clip(venv / 0.03, 0, 1)
    mix = np.tanh((m * duck * 0.9 + voice * 0.95 + fx * 0.8) * 1.1) * 0.85
    mix = mix[:int(total * SR)]
    tmp = tempfile.mkdtemp()
    wav = os.path.join(tmp, "a.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())

    # superpositions fixes
    scan = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scan)
    for yy in range(0, H, 3):
        sd.line([(0, yy), (W, yy)], fill=(0, 0, 0, 22))
    vig = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vig)
    for i in range(30):
        vd.rectangle([i * 3, i * 3, W - i * 3, H - i * 3], outline=int(90 * (1 - i / 30)), width=3)

    frames = range(nfr - 2) if only is None else only
    if only is None:
        tmpout = dst + ".tmp.mp4"
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * UP}x{H * UP}", "-r", str(FPS),
                              "-i", "-", "-i", wav, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                              "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", tmpout], stdin=subprocess.PIPE)
    scenes = ep["scenes"]
    si = 0
    out_imgs = []
    for fi in frames:
        t = fi / FPS
        si = 0
        while si < len(scenes) - 1 and t >= scenes[si]["_end"]:
            si += 1
        img = frame(ep, scenes[si], t, env[min(fi, nfr - 1)], subs)
        img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, vig)
        img = Image.alpha_composite(img.convert("RGBA"), scan).convert("RGB")
        big = img.resize((W * UP, H * UP), Image.NEAREST)
        if only is None:
            p.stdin.write(big.tobytes())
        else:
            out_imgs.append((t, big))
    if only is None:
        p.stdin.close(); p.wait()
        os.replace(tmpout, dst)
    return total, out_imgs


def frame(ep, sc, t, mouth, subs):
    lt = t - sc["_start"]
    c = Ctx()
    c.t, c.lt, c.dur, c.sc, c.ep = t, lt, sc["_end"] - sc["_start"], sc, ep
    c.L = lambda i, dt=0.0: sc["_lines"][i]["_s"] - sc["_start"] + dt
    c.Le = lambda i, dt=0.0: sc["_lines"][i]["_e"] - sc["_start"] + dt
    cur = None
    for ln in sc["_lines"]:
        if ln["_s"] <= t < ln["_e"] + 0.08:
            cur = ln
    c.who = cur["_who"] if cur else None
    c.line = sc["_lines"].index(cur) if cur else -1
    c.mouth = mouth if c.who == "noe" else 0.0
    c.ev = lambda kind: [(t - e["_t"], e) for e in sc.get("events", []) if e["do"] == kind and e["_t"] <= t]
    cam = sc.get("cam_fn", lambda c: dict(x=450, y=520, z=1.0))(c)
    shake = 0.0
    for a, e in c.ev("shake"):
        shake = max(shake, e.get("amp", 10) * max(0, 1 - a / e.get("len", 0.6)))
    if lt < 0.18:
        cam["z"] *= 1 + 0.1 * (1 - lt / 0.18)
    cx = cam["x"] + math.sin(t * 61) * shake
    cy = cam["y"] + math.cos(t * 47) * shake
    img = Image.new("RGB", (W, H), (0, 0, 0))
    c.img = img
    c.cv = Cv(img, cx, cy, cam["z"])
    c.cvp = lambda f: Cv(img, cx * f + 450 * (1 - f), cy * f + 520 * (1 - f), cam["z"] ** f if f < 1 else cam["z"] * f)
    sc["anim"](c)
    img = c.img
    d = ImageDraw.Draw(img); d.fontmode = "1"
    for ev in sc.get("events", []):
        a = t - ev["_t"]
        if a < 0 or a > ev.get("dur", 99):
            continue
        k = ev["do"]
        if k == "title":
            title(img, ev.get("l1"), ev.get("l2"), a, ev.get("y", 170))
        elif k == "tag":
            tag(img, ev["text"], {"red": RED, "green": GRN, "yellow": YEL, "cyan": CYAN}[ev.get("col", "yellow")], ev.get("x", W / 2), ev.get("y", 140), a, ev.get("ok", False))
        elif k == "big":
            paste_pop(img, text_layer(ev["text"], F("title", ev.get("size", 48)), {"red": RED, "yellow": YEL, "cyan": CYAN, "white": WHITE}[ev.get("col", "red")], 2, (60, 0, 30), 6),
                      ev.get("x", W / 2), ev.get("y", 360), a, wob=math.sin(a * 30) * 5 * max(0, 1 - a * 2))
        elif k == "wifi":
            wx, wy = 440, 190
            r = min(1.0, a * 6)
            d.rectangle([wx - 40 * r, wy - 40 * r, wx + 40 * r, wy + 40 * r], fill=(20, 14, 34), outline=RED, width=3)
            for rr in (26, 16, 6):
                rr *= r
                d.arc([wx - rr, wy - rr + 10, wx + rr, wy + rr + 10], 225, 315, fill=CYAN, width=5)
            d.line([(wx - 30 * r, wy - 30 * r), (wx + 30 * r, wy + 30 * r)], fill=RED, width=6)
    if sc.get("overlay"):
        sc["overlay"](c, img, d)
    for s0, s1, words in subs:
        if s0 <= t < s1:
            subtitle(d, words, sc.get("sub_y", 690))
    life, slots = ep.get("life", 100), [(n, 99.0) for n in ep.get("slots0", [])]
    for s2 in ep["scenes"]:
        for e in s2.get("events", []):
            if e.get("_t", 1e9) <= t:
                if e["do"] == "life": life = e["to"]
                if e["do"] == "slot": slots.append((e["item"], t - e["_t"]))
    hud(d, ep["jour"], life, slots)
    if ep.get("accroche") and t < 2.8:
        y = 250
        for i, ln in enumerate(fit(ep["accroche"].upper(), F("title", 24), 490)):
            paste_pop(img, text_layer(ln, F("title", 24), WHITE if i == 0 else YEL, 2, (90, 20, 60)), W / 2, y, t - i * 0.12)
            y += 38
    if lt < 0.1:
        arr = np.array(img)
        for _ in range(7):
            y0 = random.randrange(0, H - 16); hg = random.randrange(4, 16)
            arr[y0:y0 + hg] = np.roll(arr[y0:y0 + hg], random.randrange(-20, 20), axis=1)
        img = Image.fromarray(arr)
    return img
