#!/usr/bin/env python3
"""Moteur « Noé • 100 jours pour survivre » v2 — style arcade pixel / voxel, avec voix.

Usage : python3 noe.py episode.json sortie.mp4

- Rendu en 360x640 puis agrandi x3 sans lissage (1080x1920) : vrai rendu pixel.
- Personnages voxel animés (rebond, clignement, bouche synchronisée sur la voix).
- HUD de jeu (barre de vie, badge du jour, compteur secours, inventaire 5 cases).
- Gros titres pixel, étiquettes, sous-titres par blocs de 2-3 mots.
- Voix françaises Piper (hors ligne), musique chiptune et bruitages 8-bit générés.
La durée de chaque scène s'adapte à la longueur des répliques.
"""
import hashlib, json, math, os, random, subprocess, sys, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, UP = 360, 640, 30, 3
SR = 44100
FONTS = os.path.join(HERE, "fonts")
VOICES = os.path.join(HERE, "voices")
CACHE = os.path.join(HERE, ".cache")
os.makedirs(CACHE, exist_ok=True)

_fc = {}


def F(kind, sz):
    k = (kind, sz)
    if k not in _fc:
        name = {"title": "press-start-2p-latin-400-normal.ttf", "sub": "silkscreen-latin-700-normal.ttf",
                "hud": "silkscreen-latin-400-normal.ttf", "body": "pixelify-sans-latin-700-normal.ttf"}[kind]
        _fc[k] = ImageFont.truetype(os.path.join(FONTS, name), sz)
    return _fc[k]


# palette
OUT = (18, 10, 34)
YEL, CYAN, PINK, RED, GRN, ORA, WHITE = (255, 214, 64), (90, 230, 255), (255, 110, 200), (240, 60, 70), (90, 230, 120), (255, 140, 40), (255, 255, 255)
SKIN, HAIR, SHIRT, JEAN = (255, 200, 160), (92, 54, 30), (226, 96, 58), (54, 70, 120)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, x):
    return a + (b - a) * x


# ============================================================ primitives voxel
def box(d, x, y, w, h, dep, col, out=True):
    """Cube vu de 3/4 : face avant (x,y,w,h), dessus et côté droit."""
    x, y, w, h = int(x), int(y), int(w), int(h)
    dx, dy = int(dep), -int(dep * 0.6)
    top = [(x, y), (x + dx, y + dy), (x + w + dx, y + dy), (x + w, y)]
    side = [(x + w, y), (x + w + dx, y + dy), (x + w + dx, y + h + dy), (x + w, y + h)]
    oc = OUT if out else None
    d.polygon(top, fill=shade(col, 1.18), outline=oc)
    d.polygon(side, fill=shade(col, 0.68), outline=oc)
    d.rectangle([x, y, x + w, y + h], fill=col, outline=oc)


def px(d, x, y, w, h, col):
    d.rectangle([int(x), int(y), int(x + w - 1), int(y + h - 1)], fill=col)


def noe(d, cx, fy, t, mouth=0.0, mood="normal", pose="idle", look=0.0, wet=False, s=1.0):
    """Noé en voxel. (cx, fy) = milieu des pieds. mouth = ouverture 0..1 (voix)."""
    talk = mouth > 0.05
    b = int(abs(math.sin(t * 10)) * 3) if talk else int((math.sin(t * 3) + 1) * 1.2)
    if pose == "jump":
        b = int(abs(math.sin(t * 8)) * 18)
    fy = fy - b
    k = s
    # jambes + chaussures
    for lx in (-16, 4):
        box(d, cx + lx * k, fy - 26 * k, 12 * k, 22 * k, 6 * k, JEAN)
        box(d, cx + (lx - 1) * k, fy - 6 * k, 14 * k, 6 * k, 6 * k, (235, 235, 240))
    # bras (derrière le corps pour le côté droit)
    by = fy - 26 * k - 40 * k
    wig = math.sin(t * 9) * 3
    def arm(side, up):
        ax = cx - 34 * k if side < 0 else cx + 23 * k
        if up:
            ay = by - 26 * k + wig * side
            box(d, ax, ay, 11 * k, 30 * k, 7 * k, SHIRT)
            box(d, ax, ay - 9 * k, 11 * k, 9 * k, 6 * k, SKIN)
        else:
            ay = by + 3 * k
            box(d, ax, ay, 11 * k, 28 * k, 7 * k, SHIRT)
            box(d, ax, ay + 28 * k, 11 * k, 8 * k, 6 * k, SKIN)
    up_l = pose in ("panic", "cheer")
    up_r = pose in ("panic", "cheer", "point", "radio")
    arm(1, up_r)
    # corps
    box(d, cx - 23 * k, by, 46 * k, 40 * k, 12 * k, SHIRT)
    px(d, cx - 15 * k, by + 1, 4 * k, 38 * k, (120, 60, 35))      # bretelle
    px(d, cx + 11 * k, by + 1, 4 * k, 38 * k, (120, 60, 35))
    d.polygon([(cx + 23 * k, by + 18 * k), (cx + 14 * k, by + 24 * k), (cx + 23 * k, by + 30 * k)], fill=shade(SHIRT, 0.55))  # accroc
    arm(-1, up_l)
    # tête
    hw, hh = 58 * k, 50 * k
    hx, hy = cx - hw / 2, by - hh + 2 * k
    if mood in ("shock", "panic"):
        hy -= 3 * k
    box(d, hx, hy, hw, hh, 16 * k, SKIN)
    # cheveux : calotte + frange + épi
    box(d, hx - 1 * k, hy - 6 * k, hw + 2 * k, 12 * k, 17 * k, HAIR)
    for i in range(6):
        px(d, hx + i * 10 * k, hy + 6 * k, 8 * k, (6 if i % 2 else 9) * k, HAIR)
    px(d, hx - 1 * k, hy + 6 * k, 5 * k, 18 * k, HAIR)
    sw = int(math.sin(t * 5) * 2)
    box(d, cx + (4 + sw) * k, hy - 16 * k, 8 * k, 10 * k, 5 * k, HAIR)
    # yeux
    blink = (t % 3.3) < 0.12
    big = mood in ("shock", "panic")
    ey = hy + 20 * k
    for ex in (cx - 17 * k, cx + 6 * k):
        if blink and not big:
            px(d, ex, ey + 5 * k, 10 * k, 2 * k, OUT)
        elif big:
            px(d, ex - 1 * k, ey - 2 * k, 12 * k, 14 * k, WHITE)
            d.rectangle([int(ex - 1 * k), int(ey - 2 * k), int(ex + 11 * k), int(ey + 12 * k)], outline=OUT)
            px(d, ex + 3 * k + look * 2 * k, ey + 3 * k, 5 * k, 5 * k, OUT)
        else:
            px(d, ex + 2 * k + look * 2 * k, ey, 6 * k, 9 * k, OUT)
            px(d, ex + 3 * k + look * 2 * k, ey + 1 * k, 2 * k, 2 * k, WHITE)
        # sourcils
        lift = {"shock": -5, "panic": -5, "question": -4, "angry": 1}.get(mood, -1) * k
        tilt = 2 * k if mood == "angry" else 0
        if ex < cx:
            d.line([(ex, ey - 4 * k + lift - tilt), (ex + 10 * k, ey - 4 * k + lift + tilt)], fill=HAIR, width=max(1, int(2 * k)))
        else:
            d.line([(ex, ey - 4 * k + lift + tilt), (ex + 10 * k, ey - 4 * k + lift - tilt)], fill=HAIR, width=max(1, int(2 * k)))
    # joues + pansement
    px(d, hx + 5 * k, hy + 32 * k, 6 * k, 3 * k, (255, 140, 150))
    px(d, hx + hw - 11 * k, hy + 32 * k, 6 * k, 3 * k, (255, 140, 150))
    px(d, hx + hw - 16 * k, hy + 12 * k, 9 * k, 4 * k, (245, 225, 190))
    # bouche
    mx, my = cx - 7 * k, hy + 36 * k
    if talk:
        o = int(2 + mouth * 9) * k
        px(d, mx, my, 14 * k, o, (110, 25, 40))
        if o > 5 * k:
            px(d, mx + 3 * k, my + o - 3 * k, 8 * k, 3 * k, (240, 100, 120))
    elif mood == "shock" or mood == "panic":
        px(d, mx + 3 * k, my, 8 * k, 9 * k, (110, 25, 40))
    elif mood == "sad":
        px(d, mx + 2 * k, my + 2 * k, 10 * k, 2 * k, (110, 25, 40)); px(d, mx, my + 4 * k, 2 * k, 2 * k, (110, 25, 40)); px(d, mx + 12 * k, my + 4 * k, 2 * k, 2 * k, (110, 25, 40))
    elif mood == "gulp":
        for i in range(4):
            px(d, mx + i * 4 * k, my + (i % 2) * 2 * k, 3 * k, 2 * k, (110, 25, 40))
    else:
        px(d, mx + 2 * k, my + 3 * k, 10 * k, 2 * k, (110, 25, 40)); px(d, mx, my + 1 * k, 2 * k, 2 * k, (110, 25, 40)); px(d, mx + 12 * k, my + 1 * k, 2 * k, 2 * k, (110, 25, 40))
    if wet:
        for i in range(3):
            ph = (t * 1.6 + i / 3) % 1
            px(d, hx + 10 * k + i * 18 * k, hy + 4 * k + ph * 60 * k, 3 * k, 5 * k, (110, 200, 255))
    return (cx, hy)


def crab(d, x, y, t, snap=False, s=1.0, talk=False):
    k = s
    leg = int(math.sin(t * 22) * 2)
    for side in (-1, 1):
        for i in range(3):
            d.line([(x + side * 12 * k, y - 4 * k + i * 4 * k), (x + side * 24 * k, y + 4 * k + i * 3 * k + leg * side)], fill=(170, 50, 30), width=max(1, int(2 * k)))
    box(d, x - 17 * k, y - 14 * k, 34 * k, 14 * k, 9 * k, (236, 92, 50))
    for side in (-1, 1):
        cx, cy = x + side * 26 * k, y - 24 * k
        op = (5 if (snap and math.sin(t * 28) > 0) else 1) * k
        box(d, cx - 6 * k, cy - op, 12 * k, 5 * k, 4 * k, (236, 92, 50))
        box(d, cx - 6 * k, cy + 5 * k + op, 12 * k, 5 * k, 4 * k, (236, 92, 50))
        d.line([(x + side * 12 * k, y - 10 * k), (cx, cy + 6 * k)], fill=(236, 92, 50), width=max(1, int(3 * k)))
        ex = x + side * 7 * k
        d.line([(ex, y - 14 * k), (ex, y - 24 * k)], fill=(170, 50, 30), width=max(1, int(2 * k)))
        bl = (t % 2.7) < 0.1
        px(d, ex - 3 * k, y - 30 * k, 6 * k, 2 * k if bl else 6 * k, WHITE)
        if not bl:
            px(d, ex - 1 * k, y - 28 * k, 3 * k, 3 * k, OUT)
    if talk:
        px(d, x - 3 * k, y - 6 * k, 6 * k, (2 + int(abs(math.sin(t * 25)) * 3)) * k, (90, 20, 20))


def radio(d, x, y, t):
    box(d, x, y, 18, 26, 6, (70, 74, 84))
    d.line([(x + 14, y - 3), (x + 18, y - 24)], fill=(30, 30, 36), width=2)
    px(d, x + 3, y + 4, 12, 7, (40, 200, 220) if int(t * 4) % 2 else (20, 90, 100))
    px(d, x + 3, y + 15, 3, 3, RED if int(t * 3) % 2 else (90, 20, 20))
    for i in range(3):
        ph = (t * 2 + i / 3) % 1
        r = 6 + ph * 18
        d.arc([x + 18 - r, y - 24 - r, x + 18 + r, y - 24 + r], 290, 350, fill=WHITE, width=1)


def coconut(d, x, y):
    box(d, x - 9, y - 18, 18, 18, 7, (120, 76, 42))
    for ex, ey in ((-4, -13), (1, -15), (5, -11)):
        px(d, x + ex, y + ey, 2, 2, (50, 28, 14))


def berries(d, x, y):
    for i, (ex, ey) in enumerate(((-8, -6), (0, -10), (8, -6), (-4, -1), (4, -1), (0, -15))):
        px(d, x + ex - 3, y + ey - 3, 7, 7, (215, 30, 55)); px(d, x + ex - 2, y + ey - 2, 2, 2, (255, 170, 180))
        d.rectangle([x + ex - 3, y + ey - 3, x + ex + 3, y + ey + 3], outline=OUT)
    px(d, x - 1, y - 22, 2, 5, (40, 140, 60))


def plane(d, x, y, ang, s=1.0):
    pts = [(-55, -6), (45, -9), (62, 0), (45, 9), (-55, 6)]
    wing = [(-5, 0), (15, -42), (27, -42), (20, 0)]
    wing2 = [(-5, 0), (15, 34), (27, 34), (20, 0)]
    tail = [(-55, -6), (-68, -28), (-57, -28), (-45, -6)]
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    tr = lambda p: (x + (p[0] * ca - p[1] * sa) * s, y + (p[0] * sa + p[1] * ca) * s)
    d.polygon([tr(p) for p in wing2], fill=(190, 190, 210), outline=OUT)
    d.polygon([tr(p) for p in pts], fill=WHITE, outline=OUT)
    d.polygon([tr(p) for p in tail], fill=RED, outline=OUT)
    d.polygon([tr(p) for p in wing], fill=(225, 225, 240), outline=OUT)
    for i in range(4):
        cx_, cy_ = tr((25 - i * 15, -2))
        px(d, cx_ - 2, cy_ - 2, 4, 3, (90, 160, 230))


def burst(d, x, y, r, col, rot=0.0, n=10):
    pts = []
    for i in range(n * 2):
        a = i * math.pi / n + rot
        rr = r if i % 2 == 0 else r * 0.5
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    d.polygon(pts, fill=col, outline=OUT)


# ============================================================ décors
def sky(d, t, top=(34, 16, 74), bot=(200, 80, 140), y1=250):
    n = 12
    for i in range(n):
        c = tuple(int(lerp(top[j], bot[j], i / (n - 1))) for j in range(3))
        d.rectangle([0, int(i * y1 / n), W, int((i + 1) * y1 / n) + 1], fill=c)
    rng = random.Random(7)
    for i in range(40):
        sx, sy = rng.randrange(W), rng.randrange(int(y1 * 0.6))
        if math.sin(t * 3 + i) > -0.3:
            px(d, sx, sy, 1 if i % 3 else 2, 1 if i % 3 else 2, (255, 240, 255))


def spotlights(img, t):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    for i, (x0, ph) in enumerate(((40, 0), (320, 2.1), (180, 4.0))):
        a = math.sin(t * 0.7 + ph) * 60
        ld.polygon([(x0 - 6, -10), (x0 + 6, -10), (x0 + a + 60, 380), (x0 + a - 60, 380)], fill=(255, 200, 255, 22))
    img.alpha_composite(lay)


def palm(d, x, y, t, s=1.0):
    sway = math.sin(t * 1.5 + x) * 3
    for i in range(7):
        box(d, x + i * 2.2 * s + sway * i / 7, y - (i + 1) * 15 * s, 9 * s, 15 * s, 4 * s, (130, 86, 50))
    tx, ty = x + 15 * s + sway, y - 108 * s
    for a in (-160, -125, -90, -55, -20, 15):
        r = math.radians(a + math.sin(t * 2 + a) * 4)
        ex, ey = tx + math.cos(r) * 46 * s, ty + math.sin(r) * 18 * s + 16 * s
        d.line([(tx, ty), ((tx + ex) / 2, ty - 8 * s), (ex, ey)], fill=(40, 150, 70), width=int(6 * s))
        d.line([(tx, ty - 2), ((tx + ex) / 2, ty - 10 * s)], fill=(90, 200, 100), width=2)
    box(d, tx - 5, ty - 4, 8, 8, 4, (110, 70, 40))


def island(img, d, t, wreck=True):
    sky(d, t)
    # soleil couchant pixel
    d.ellipse([84, 186, 150, 252], fill=(255, 170, 80))
    for i in range(4):
        d.rectangle([80, 222 + i * 6, 154, 223 + i * 6], fill=(200, 80, 140))
    spotlights(img, t)
    d = ImageDraw.Draw(img)
    # mer
    d.rectangle([0, 248, W, 330], fill=(36, 40, 110))
    for row in range(6):
        yy = 254 + row * 12
        off = int((t * (12 + row * 4)) % 40)
        for x in range(-40, W + 40, 40):
            px(d, x + off, yy, 14, 2, (90, 120, 220))
    for i in range(5):
        px(d, 100 + (i % 2) * 6, 252 + i * 9, 36 - i * 6, 2, (255, 170, 120))
    if wreck:
        d.polygon([(226, 300), (250, 252), (262, 254), (244, 302)], fill=(235, 235, 245), outline=OUT)
        d.polygon([(250, 252), (270, 236), (274, 244), (261, 255)], fill=RED, outline=OUT)
        for i in range(5):
            ph = (t * 0.5 + i / 5) % 1
            r = 4 + ph * 12
            px(d, 256 + ph * 14 - r, 236 - ph * 110 - r, 2 * r, 2 * r, (110, 100, 130))
    # plateau de sable voxel (comme une scène)
    d.polygon([(10, 312), (350, 312), (372, 372), (-12, 372)], fill=(236, 205, 140), outline=OUT)
    for i in range(14):
        px(d, 20 + (i * 53) % 320, 320 + (i * 17) % 44, 3, 2, (210, 175, 110))
    d.rectangle([-12, 372, 372, 392], fill=(150, 110, 70), outline=OUT)
    off = int(t * 30) % 16
    for x in range(-16 + off, W, 16):
        px(d, x, 380, 9, 3, CYAN)
    palm(d, 74, 330, t, 1.0)
    palm(d, 276, 336, t + 2, 0.85)
    # valise
    box(d, 92, 340, 22, 15, 6, (70, 110, 200))
    px(d, 98, 336, 9, 4, (40, 40, 50))
    # premier plan : rochers façon public d'arène
    d.rectangle([0, 392, W, H], fill=(22, 12, 44))
    for row in range(5):
        yy = 410 + row * 34
        for i in range(10):
            xx = i * 40 + (20 if row % 2 else 0) - 10
            r = 17
            d.ellipse([xx - r, yy - r, xx + r, yy + r + 20], fill=(30, 18, 60), outline=(70, 110, 230))
    return d


# ============================================================ texte et HUD
def text_layer(txt, font, fill, stroke=1, shadow=None):
    tmp = Image.new("RGBA", (10, 10))
    td = ImageDraw.Draw(tmp)
    bb = td.textbbox((0, 0), txt, font=font, stroke_width=stroke)
    w, h = bb[2] - bb[0] + 6, bb[3] - bb[1] + 8
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.fontmode = "1"
    if shadow:
        for k in (3, 2):
            ld.text((3 - bb[0], 3 - bb[1] + k), txt, font=font, fill=shadow, stroke_width=stroke, stroke_fill=shadow)
    ld.text((3 - bb[0], 3 - bb[1]), txt, font=font, fill=fill, stroke_width=stroke, stroke_fill=OUT)
    return lay


def paste_pop(img, lay, cx, cy, age, wob=0.0):
    sc = 1.0
    if age < 0.18:
        sc = 1.0 + (0.18 - age) / 0.18 * 0.8
    if sc != 1.0:
        lay = lay.resize((max(1, int(lay.width * sc)), max(1, int(lay.height * sc))), Image.NEAREST)
    if wob:
        lay = lay.rotate(wob, expand=True, resample=Image.NEAREST)
    img.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


def fit_lines(txt, font, maxw):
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


def title(img, l1, l2, age, y=104):
    if age < 0:
        return
    yy = y
    if l1:
        for ln in fit_lines(l1.upper(), F("title", 16), 330):
            paste_pop(img, text_layer(ln, F("title", 16), YEL, 1, shadow=(120, 60, 10)), W / 2, yy, age)
            yy += 22
    if l2:
        sz = 32 if len(l2) <= 10 else (24 if len(l2) <= 13 else 16)
        for ln in fit_lines(l2.upper(), F("title", sz), 340):
            paste_pop(img, text_layer(ln, F("title", sz), CYAN, 1, shadow=(30, 40, 140)), W / 2, yy + 6, age - 0.08, wob=math.sin(age * 5) * 1.5 if age < 1 else 0)
            yy += sz + 10


def tag(img, txt, col, x, y, age, ok=False):
    if age < 0:
        return
    f = F("hud", 16)
    tmp = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    tw = int(tmp.textlength(txt.upper(), font=f)) + (14 if ok else 0)
    lay = Image.new("RGBA", (tw + 14, 24), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay); ld.fontmode = "1"
    ld.rectangle([0, 0, tw + 13, 23], fill=(20, 14, 34), outline=col, width=2)
    ld.text((7, 3), txt.upper(), font=f, fill=col)
    if ok:
        ld.line([(tw - 4, 12), (tw, 16), (tw + 7, 7)], fill=col, width=2)
    paste_pop(img, lay, x, y, age)


def subtitle(d, words, y=446):
    """words : liste de (mot, couleur)."""
    f = F("sub", 24)
    txt = " ".join(w for w, _ in words)
    tw = d.textlength(txt, font=f)
    x = (W - tw) / 2
    d.rectangle([x - 6, y - 5, x + tw + 6, y + 25], fill=(10, 6, 18))
    for w, c in words:
        d.text((x, y), w, font=f, fill=c)
        x += d.textlength(w + " ", font=f)


ICONS = {}


def icon(d, name, x, y):
    if name == "radio":
        px(d, x + 3, y + 3, 8, 8, (90, 94, 104)); px(d, x + 5, y + 5, 4, 2, CYAN); d.line([(x + 10, y + 3), (x + 12, y)], fill=WHITE)
    elif name == "pince":
        px(d, x + 3, y + 6, 9, 5, (236, 92, 50)); px(d, x + 1, y + 3, 3, 3, (236, 92, 50)); px(d, x + 11, y + 3, 3, 3, (236, 92, 50))
    elif name == "coco":
        px(d, x + 4, y + 3, 7, 8, (120, 76, 42))
    elif name == "feu":
        px(d, x + 5, y + 3, 5, 8, ORA); px(d, x + 6, y + 6, 3, 5, YEL)
    elif name == "eau":
        px(d, x + 5, y + 3, 5, 8, (90, 170, 255))
    else:
        px(d, x + 5, y + 4, 5, 6, (110, 110, 130))


def hud(img, d, ep, st):
    d.fontmode = "1"
    d.rectangle([0, 0, W, 66], fill=(14, 8, 28))
    d.line([(0, 66), (W, 66)], fill=(70, 40, 130))
    # Noé + vie
    d.text((8, 8), "NOÉ", font=F("hud", 16), fill=WHITE)
    life = st["life"]
    for i in range(12):
        c = GRN if (i + 0.5) / 12 <= life / 100 else (60, 30, 50)
        if life < 35 and (i + 0.5) / 12 <= life / 100:
            c = RED
        px(d, 8 + i * 11, 28, 9, 6, c)
    # badge du jour
    bx = W / 2
    d.rectangle([bx - 22, 6, bx + 22, 34], fill=(30, 20, 10), outline=YEL, width=2)
    lab = f"J{ep['jour']}"
    d.text((bx - d.textlength(lab, font=F("title", 16)) / 2, 12), lab, font=F("title", 16), fill=YEL)
    # secours
    rs = f"SECOURS {100 - ep['jour'] + 1}J"
    d.text((W - 8 - d.textlength(rs, font=F("hud", 16)), 8), rs, font=F("hud", 16), fill=RED)
    fill = ep["jour"] / 100
    for i in range(12):
        c = YEL if (i + 0.5) / 12 <= max(fill, 0.04) else (60, 30, 50)
        px(d, W - 8 - (12 - i) * 11 + 2, 28, 9, 6, c)
    # inventaire 5 cases
    slots = st["slots"]
    x0 = W / 2 - (5 * 22) / 2 - 12
    for i in range(5):
        x = x0 + i * 22
        if i < len(slots):
            nm, age = slots[i]
            glow = YEL if age < 0.6 and int(age * 10) % 2 == 0 else CYAN
            d.rectangle([x, 42, x + 17, 60], fill=(24, 30, 60), outline=glow, width=2)
            icon(d, nm, x + 2, 45)
        else:
            d.rectangle([x, 42, x + 17, 60], fill=(26, 20, 44), outline=(70, 60, 110))
            px(d, x + 6, 50, 6, 5, (90, 80, 130)); d.rectangle([x + 7, 46, x + 10, 50], outline=(90, 80, 130))
    d.text((x0 + 5 * 22 + 4, 44), f"{len(slots)}/5", font=F("hud", 16), fill=CYAN)


def accroche(img, txt, t):
    if t > 2.6:
        return
    a = min(1.0, t / 0.15)
    lines = fit_lines(txt.upper(), F("title", 16), 320)
    y = 150
    for i, ln in enumerate(lines):
        col = WHITE if i == 0 else YEL
        paste_pop(img, text_layer(ln, F("title", 16), col, 1, shadow=(90, 20, 60)), W / 2, y, t - i * 0.12)
        y += 26


# ============================================================ audio
def tts(text, who):
    voice = {"noe": "fr_FR-tom-medium", "radio": "fr_FR-upmc-medium", "narr": "fr_FR-siwis-medium"}[who]
    ls = {"noe": 0.8, "radio": 0.88, "narr": 0.85}[who]
    key = hashlib.md5(f"v2|{voice}|{ls}|{who}|{text}".encode()).hexdigest()[:16]
    out = os.path.join(CACHE, key + ".wav")
    if not os.path.exists(out):
        raw = os.path.join(CACHE, key + "_raw.wav")
        subprocess.run([sys.executable, "-m", "piper", "-m", os.path.join(VOICES, voice + ".onnx"), "--length-scale", str(ls),
                        "--sentence-silence", "0.05", "-f", raw], input=text.encode(), check=True, capture_output=True)
        if who == "noe":   # un peu plus aigu, côté cartoon, sans changer la vitesse
            af = "asetrate=22050*1.1,aresample=44100,atempo=1.04,acompressor=threshold=0.1:ratio=3,volume=1.6"
        elif who == "radio":
            af = "aresample=44100,atempo=1.12,highpass=f=500,lowpass=f=2800,acompressor=threshold=0.08:ratio=6,volume=2.2"
        else:
            af = "aresample=44100,acompressor=threshold=0.1:ratio=3,volume=1.5"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", af, "-ac", "1", "-ar", str(SR), out], check=True)
        os.remove(raw)
    with wave.open(out) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
    # couper les silences de début et de fin
    nz = np.where(np.abs(a) > 0.02)[0]
    if len(nz):
        a = a[max(0, nz[0] - 400): nz[-1] + 1500]
    return a


def sq(f, tl):
    return np.sign(np.sin(2 * np.pi * f * tl))


def music(total, seed=3):
    n = int(total * SR)
    out = np.zeros(n)
    bpm = 128
    beat = 60 / bpm
    mtof = lambda m: 440 * 2 ** ((m - 69) / 12)
    prog = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]  # Am F C G
    rng = random.Random(seed)
    def put(i0, w):
        if i0 >= n: return
        m = min(len(w), n - i0); out[i0:i0 + m] += w[:m]
    b = 0
    while b * beat < total:
        t0 = b * beat
        ch = prog[(b // 4) % 4]
        # basse triangle en croches
        for h in (0, 0.5):
            tl = np.arange(int(beat * 0.45 * SR)) / SR
            f = mtof(ch[0] - 12 + (12 if h else 0))
            tri = 2 * np.abs(2 * ((tl * f) % 1) - 1) - 1
            put(int((t0 + h * beat) * SR), 0.13 * tri * np.exp(-tl * 3))
        # arpège carré en doubles croches
        for q in range(4):
            tl = np.arange(int(beat * 0.22 * SR)) / SR
            nt = ch[(q + b) % 3] + 12
            put(int((t0 + q * beat / 4) * SR), 0.028 * sq(mtof(nt), tl) * np.exp(-tl * 10))
        # mélodie de temps en temps
        if b % 8 in (0, 3, 5):
            tl = np.arange(int(beat * 0.8 * SR)) / SR
            nt = rng.choice(ch) + 24
            put(int(t0 * SR), 0.03 * sq(mtof(nt), tl) * (0.5 + 0.5 * sq(6, tl) * 0.2) * np.exp(-tl * 2.5))
        # batterie
        tl = np.arange(int(0.18 * SR)) / SR
        if b % 2 == 0:
            put(int(t0 * SR), 0.35 * np.sin(2 * np.pi * np.cumsum(120 * np.exp(-tl * 25) + 45) / SR) * np.exp(-tl * 14))
        else:
            put(int(t0 * SR), 0.12 * np.random.RandomState(b).randn(len(tl)) * np.exp(-tl * 22))
        tl = np.arange(int(0.04 * SR)) / SR
        put(int((t0 + beat / 2) * SR), 0.04 * np.random.RandomState(b + 999).randn(len(tl)) * np.exp(-tl * 80))
        b += 1
    return out


def sfx(kind, rs):
    def T(d):
        return np.arange(int(d * SR)) / SR
    if kind == "boom":
        tl = T(1.3)
        noise = rs.randn(len(tl))
        noise = np.repeat(noise[::6], 6)[:len(tl)]  # bruit « 8-bit » sous-échantillonné
        return (0.6 * noise * np.exp(-tl * 3) + 0.5 * np.sin(2 * np.pi * 50 * tl) * np.exp(-tl * 3))
    if kind == "splash":
        tl = T(0.8); n = rs.randn(len(tl)); n = np.repeat(n[::3], 3)[:len(tl)]
        return 0.35 * n * np.exp(-tl * 5)
    if kind == "whoosh":
        tl = T(0.9); return 0.2 * rs.randn(len(tl)) * np.sin(np.pi * tl / tl[-1])
    if kind == "fall":
        tl = T(1.6); f = 900 * np.exp(-tl * 1.2) + 150
        return 0.12 * sq(1, tl) * 0 + 0.12 * np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (1 - tl / tl[-1])
    if kind == "coin":
        tl = T(0.35); f = np.where(tl < 0.07, 988, 1319)
        return 0.16 * np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-tl * 6)
    if kind == "power":
        tl = T(0.45); f = 300 + 1400 * tl / tl[-1]
        return 0.12 * np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (1 - tl / tl[-1])
    if kind == "hit":
        tl = T(0.3); n = rs.randn(len(tl)); n = np.repeat(n[::4], 4)[:len(tl)]
        return 0.4 * n * np.exp(-tl * 18) + 0.3 * np.sign(np.sin(2 * np.pi * np.cumsum(220 - 400 * tl) / SR)) * np.exp(-tl * 12)
    if kind == "blip":
        tl = T(0.07); return 0.1 * sq(1400, tl) * np.exp(-tl * 30)
    if kind == "tick":
        tl = T(0.1); return 0.14 * sq(880, tl) * np.exp(-tl * 30)
    if kind == "go":
        tl = T(0.5); return 0.14 * sq(1760, tl) * np.exp(-tl * 5)
    if kind == "static":
        tl = T(1.2); return 0.08 * rs.randn(len(tl)) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 9 * tl)))
    if kind == "sting":   # « dun dun DUUUN »
        tl = T(1.8); out = np.zeros(len(tl))
        for i, (m, st) in enumerate(((45, 0), (44, 0.25), (40, 0.5))):
            a = int(st * SR); seg = tl[: len(tl) - a]
            out[a:] += 0.12 * sq(440 * 2 ** ((m + 12 - 69) / 12), seg) * np.exp(-seg * (6 if i < 2 else 1.5))
        return out
    if kind == "squeak":
        tl = T(0.25); f = 1800 + 600 * np.sin(2 * np.pi * 14 * tl)
        return 0.12 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tl * 6)
    if kind == "clac":
        tl = T(0.08); return 0.4 * rs.randn(len(tl)) * np.exp(-tl * 70)
    if kind == "gulp":
        tl = T(0.5); f = 320 - 220 * tl / tl[-1]
        return 0.25 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tl * 5)
    if kind == "laugh":   # petit rire de foule 8-bit
        tl = T(1.0); return 0.05 * rs.randn(len(tl)) * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * tl)) * np.sin(np.pi * tl)
    return np.zeros(1)


# ============================================================ timeline
def chunk_words(text):
    """Découpe en blocs de 2-3 mots. *mots entre étoiles* = surlignés en orange."""
    words, hl = [], False
    toks = []
    for w in text.split():   # ponctuation française isolée (« : », « ?! ») collée au mot d'avant
        if toks and w.replace("*", "") in (":", "?", "!", "?!", "…", ";", "»"):
            toks[-1] += " " + w
        else:
            toks.append(w)
    for w in toks:
        on = hl or w.startswith("*")
        if w.startswith("*"): hl = True
        if w.rstrip(".,!?…:;»").endswith("*"): hl = False
        words.append((w.replace("*", "").upper(), ORA if on else WHITE))
    out, cur = [], []
    for w, c in words:
        cur.append((w, c))
        joined = " ".join(x for x, _ in cur)
        if len(cur) >= 3 or len(joined) >= 11 or w.endswith((",", ".", "?", "!", "…", ":")):
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def build(ep):
    """Calcule les temps de chaque scène et réplique, synthétise les voix."""
    t = 0.0
    voice_clips = []   # (start, array, who)
    subs = []          # (start, end, words)
    for sc in ep["scenes"]:
        sc["_start"] = t
        cur = t + sc.get("pre", 0.2)
        sc["_lines"] = []
        for ln in sc.get("lines", []):
            if ln.get("at") is not None:
                cur = t + ln["at"]
            who = ln.get("who", "noe")
            if who in ("noe", "radio", "narr"):
                a = tts(ln["say"].replace("*", ""), who)
                dur = len(a) / SR
                voice_clips.append((cur, a, who))
            else:   # pince : couinements
                dur = max(1.0, 0.07 * len(ln["say"]))
            ln["_s"], ln["_e"], ln["_who"] = cur, cur + dur, who
            sc["_lines"].append(ln)
            show = ln.get("sub", ln["say"])
            chunks = chunk_words(show)
            tot = sum(len(" ".join(w for w, _ in c)) + 2 for c in chunks)
            cs = cur
            for c in chunks:
                cd = dur * (len(" ".join(w for w, _ in c)) + 2) / tot
                subs.append((cs, cs + cd, c))
                cs += cd
            cur += dur + ln.get("gap", 0.12)
        end = max(cur + sc.get("post", 0.2), t + sc.get("min", 0))
        sc["_end"] = end
        t = end
    return t, voice_clips, subs


def render(ep, dst):
    total, clips, subs = build(ep)
    n = int(total * SR) + SR
    voice = np.zeros(n)
    noe_v = np.zeros(n)
    for st, a, who in clips:
        i0 = int(st * SR)
        voice[i0:i0 + len(a)] += a
        if who == "noe":
            noe_v[i0:i0 + len(a)] += a
    # enveloppe de la voix de Noé par image (synchro labiale)
    spf = SR // FPS
    env = np.array([np.sqrt(np.mean(noe_v[i * spf:(i + 1) * spf] ** 2)) for i in range(int(total * FPS) + 2)])
    env = np.clip(env / (np.percentile(env[env > 0.01], 90) if np.any(env > 0.01) else 1), 0, 1)
    # bruitages
    rs = np.random.RandomState(11)
    fx = np.zeros(n)
    def addfx(kind, at, vol=1.0):
        w = sfx(kind, rs) * vol
        i0 = int(at * SR)
        if i0 < n:
            m = min(len(w), n - i0); fx[i0:i0 + m] += w[:m]
    for sc in ep["scenes"]:
        addfx("blip", sc["_start"], 0.8)
        for ev in sc.get("events", []):
            ev["_t"] = ev_time(sc, ev)
            if ev.get("sfx"):
                addfx(ev["sfx"], ev["_t"])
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
    mus = music(total)
    m = np.zeros(n); m[:len(mus)] = mus
    # ducking de la musique sous la voix
    venv = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.6 * np.clip(venv / 0.03, 0, 1)
    mix = m * duck * 0.9 + voice * 0.95 + fx * 0.8
    mix = np.tanh(mix * 1.1) * 0.85
    mix = mix[:int(total * SR)]
    tmp = tempfile.mkdtemp()
    wav = os.path.join(tmp, "a.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())

    tmpout = dst + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * UP}x{H * UP}", "-r", str(FPS),
                          "-i", "-", "-i", wav, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", tmpout], stdin=subprocess.PIPE)
    scan = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scan)
    for y in range(0, H, 2):
        sd.line([(0, y), (W, y)], fill=(0, 0, 0, 26))
    nf = int(total * FPS)
    si = 0
    scenes = ep["scenes"]
    for fi in range(nf):
        t = fi / FPS
        while si < len(scenes) - 1 and t >= scenes[si]["_end"]:
            si += 1
        sc = scenes[si]
        img = frame(ep, sc, t, env[fi], subs)
        img.alpha_composite(scan)
        p.stdin.write(img.convert("RGB").resize((W * UP, H * UP), Image.NEAREST).tobytes())
    p.stdin.close(); p.wait()
    os.replace(tmpout, dst)
    return total


def ev_time(sc, ev):
    if "line" in ev:
        return sc["_lines"][ev["line"]]["_s"] + ev.get("dt", 0)
    return sc["_start"] + ev.get("t", 0)


def state_at(ep, t):
    life, slots = ep.get("life", 100), []
    for sc in ep["scenes"]:
        for ev in sc.get("events", []):
            et = ev.get("_t", ev_time(sc, ev))
            if et <= t:
                if ev["do"] == "life":
                    life = ev["to"]
                if ev["do"] == "slot":
                    slots.append((ev["item"], t - et))
    return {"life": life, "slots": slots}


def frame(ep, sc, t, mouth, subs):
    lt = t - sc["_start"]
    dur = sc["_end"] - sc["_start"]
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    zoom, shake, dy, dx = sc.get("zoom", 1.0), 0.0, 0.0, 0.0
    # réplique en cours
    cur = None
    for ln in sc["_lines"]:
        if ln["_s"] <= t < ln["_e"] + 0.1:
            cur = ln
    who = cur["_who"] if cur else None
    mood = (cur or {}).get("mood", sc.get("mood", "normal"))
    pose = (cur or {}).get("pose", sc.get("pose", "idle"))
    m = mouth if who == "noe" else 0.0
    evs = sc.get("events", [])
    def ev_age(kind, **kw):
        best = None
        for ev in evs:
            if ev["do"] == kind and all(ev.get(k) == v for k, v in kw.items()) and ev["_t"] <= t:
                best = (t - ev["_t"], ev)
        return best

    k = sc["type"]
    if k == "crash":
        sky(d, t, (60, 40, 140), (255, 140, 170), 640)
        spotlights(img, t); d = ImageDraw.Draw(img); d.fontmode = "1"
        for i in range(4):
            cxl = (i * 120 - lt * 140) % (W + 160) - 80
            for (ox, oy, w_, h_) in ((0, 0, 50, 12), (10, -8, 30, 10), (-12, 4, 70, 8)):
                px(d, cxl + ox, 150 + i * 70 + oy, w_, h_, (255, 230, 250))
        d.rectangle([0, 470, W, H], fill=(36, 40, 110))
        for row in range(8):
            off = int((t * (14 + row * 5)) % 40)
            for x in range(-40, W + 40, 40):
                px(d, x + off, 478 + row * 18, 14, 2, (90, 120, 220))
        boom_t = sc.get("boom", dur * 0.7)
        fall = max(0, lt - boom_t * 0.45)
        x = lerp(-80, W * 0.6, ease(lt / boom_t))
        y = 240 + fall ** 2 * 60
        ang = fall * 28 + math.sin(lt * 25) * 3
        if lt > boom_t * 0.4:
            for j in range(10):
                ph = (lt * 2 + j / 10) % 1
                r = 3 + ph * 10
                px(d, x - 60 - ph * 70 - r, y - 4 - ph * 10 - r, 2 * r, 2 * r, (90, 80, 100))
            for j in range(3):
                px(d, x - 50 + random.random() * 10, y - 3 + random.random() * 6, 5, 5, random.choice([ORA, YEL]))
        if lt < boom_t:
            plane(d, x, min(y, 470), ang, 1.5)
            shake = 2 if lt > boom_t * 0.4 else 0
        else:
            a = lt - boom_t
            burst(d, W * 0.6, 470, 50 + a * 60, ORA, rot=a * 3)
            burst(d, W * 0.6, 470, 30 + a * 40, YEL, rot=-a * 3)
            for j in range(14):
                ang2 = j * 0.45
                px(d, W * 0.6 + math.cos(ang2) * a * 140, 470 - math.sin(ang2) * a * 160 + a * a * 120, 4, 4, (110, 200, 255))
            shake = 10 * max(0, 1 - a * 1.5)
    else:
        d = island(img, d, t, wreck=True)
        d.fontmode = "1"
        cx, fy = 180, 352
        if sc.get("enter") == "water" and lt < 1.4:
            # sort de l'eau en panique
            r = ease(lt / 1.2)
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            noe(ld, cx, lerp(460, fy, r), t, 0, "shock", "panic", wet=True)
            img.alpha_composite(lay)
            d = ImageDraw.Draw(img); d.fontmode = "1"
            for j in range(8):
                ph = (lt * 1.6 + j / 8) % 1
                px(d, cx - 40 + ph * 80 * (1 if j % 2 else -1) + 40, 300 - math.sin(ph * math.pi) * 90, 4, 4, (110, 200, 255))
        else:
            props = sc.get("props", [])
            pinch = ev_age("pinch")
            pinching = pinch is not None and pinch[0] < 1.0
            if pinching:
                b = int(abs(math.sin(pinch[0] * 10)) * 26)
                noe(d, cx, fy - b, t, 0, "panic", "panic")
                burst(d, cx + 22, fy - 20, 16, WHITE, rot=lt)
                shake = 6
            else:
                noe(d, cx, fy, t, m, mood, pose, look=sc.get("look", 0.0) if who != "pince" else 0.9, wet=sc.get("wet", False))
            if "radio" in props:
                radio(d, cx + 30, fy - 104 if pose == "radio" else fy - 26, t)
            if "crab" in props:
                ce = ev_age("crab_in")
                if ce is None:
                    pass
                else:
                    a = ce[0]
                    xx = lerp(W + 30, cx + 52, ease(a / 0.9)) if not sc.get("crab_x") else sc["crab_x"]
                    crab(d, xx, fy - 2, t, snap=pinching, talk=(who == "pince"))
            if "coco" in props or "choice" in props:
                coconut(d, cx - 70, fy - 6)
                berries(d, cx + 70, fy - 2)
                if "choice" in props:
                    ca = ev_age("labels")
                    if ca:
                        paste_pop(img, text_layer("A", F("title", 24), YEL, 1, shadow=(120, 60, 10)), cx - 66, fy - 52, ca[0])
                        paste_pop(img, text_layer("B", F("title", 24), YEL, 1, shadow=(120, 60, 10)), cx + 72, fy - 52, ca[0] - 0.1)
        if k == "end":
            ov = Image.new("RGBA", (W, H), (10, 4, 24, 150)); img.alpha_composite(ov)
            d = ImageDraw.Draw(img); d.fontmode = "1"
    # événements visuels communs
    for ev in evs:
        a = t - ev["_t"]
        if a < 0:
            continue
        until = ev.get("dur", 99)
        if a > until:
            continue
        if ev["do"] == "zoom":
            zz = ev["to"]
            zoom = lerp(zoom, zz, ease(a / ev.get("in", 0.35)))
            dy = lerp(0, ev.get("dy", 0), ease(a / ev.get("in", 0.35)))
        if ev["do"] == "shake":
            shake = max(shake, ev.get("amp", 8) * max(0, 1 - a / ev.get("len", 0.6)))
    # caméra
    if lt < 0.2:
        zoom *= 1 + 0.12 * (1 - lt / 0.2)
    if k != "crash":
        zoom *= 1.55
        dy += H / 2 - 282 * 1.0
    if shake:
        dx += math.sin(t * 61) * shake; dy += math.cos(t * 47) * shake
    if zoom != 1.0 or dx or dy:
        cw, ch = W / zoom, H / zoom
        x0, y0 = (W - cw) / 2 - dx, (H - ch) / 2 - dy
        sk = abs(shake)
        x0 = max(-sk, min(W - cw + sk, x0)); y0 = max(-sk, min(H - ch + sk, y0))
        img = img.transform((W, H), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.NEAREST)
    d = ImageDraw.Draw(img); d.fontmode = "1"
    # textes par-dessus la caméra
    for ev in evs:
        a = t - ev["_t"]
        if a < 0 or a > ev.get("dur", 99):
            continue
        if ev["do"] == "title":
            title(img, ev.get("l1"), ev.get("l2"), a, ev.get("y", 104))
        elif ev["do"] == "tag":
            tag(img, ev["text"], {"red": RED, "green": GRN, "yellow": YEL, "cyan": CYAN}[ev.get("col", "yellow")], ev.get("x", W / 2), ev.get("y", 150), a, ev.get("ok", False))
        elif ev["do"] == "wifi":
            wx, wy = 300, 150
            r = min(1.0, a * 6)
            d.rectangle([wx - 26 * r, wy - 26 * r, wx + 26 * r, wy + 26 * r], fill=(20, 14, 34), outline=RED, width=2)
            for rr in (16, 10, 4):
                rr *= r
                d.arc([wx - rr, wy - rr + 6, wx + rr, wy + rr + 6], 225, 315, fill=CYAN, width=3)
            d.line([(wx - 20 * r, wy - 20 * r), (wx + 20 * r, wy + 20 * r)], fill=RED, width=4)
        elif ev["do"] == "aie":
            paste_pop(img, text_layer("AÏE !", F("title", 24), RED, 1, shadow=(90, 0, 20)), W / 2, 230, a, wob=math.sin(a * 30) * 4)
    if sc["type"] == "end":
        endcard(img, d, lt, ep)
    # sous-titres
    for s0, s1, words in subs:
        if s0 <= t < s1:
            subtitle(d, words, sc.get("sub_y", 446))
    hud(img, d, ep, state_at(ep, t))
    if t < 2.6 and ep.get("accroche"):
        accroche(img, ep["accroche"], t)
    # glitch au cut
    if lt < 0.1:
        arr = np.array(img)
        for _ in range(6):
            y0 = random.randrange(0, H - 12); hgt = random.randrange(3, 12)
            arr[y0:y0 + hgt] = np.roll(arr[y0:y0 + hgt], random.randrange(-14, 14), axis=1)
        img = Image.fromarray(arr)
    return img


def endcard(img, d, lt, ep):
    title(img, ep.get("end_l1", "À TOI DE JOUER"), ep.get("end_l2", "A OU B ?"), lt, 120)
    # bulle « commentaire »
    y = 210
    a = max(0.0, lt - 0.4)
    if a > 0:
        lay = Image.new("RGBA", (290, 40), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); ld.fontmode = "1"
        ld.rounded_rectangle([0, 0, 289, 39], 18, fill=WHITE, outline=ORA, width=3)
        ld.ellipse([8, 8, 31, 31], fill=ORA); ld.rectangle([14, 15, 16, 19], fill=OUT); ld.rectangle([23, 15, 25, 19], fill=OUT)
        txt = ep.get("cta", "A OU B EN COMMENTAIRE")
        ld.text((40, 10), txt, font=F("hud", 16), fill=ORA)
        paste_pop(img, lay, W / 2, y, a)
    n = 5 - int(lt * 1.0)
    if n > 0 and lt > 0.2:
        d.rectangle([W / 2 - 24, 250, W / 2 + 24, 298], fill=RED, outline=OUT, width=2)
        lab = str(n)
        d.text((W / 2 - d.textlength(lab, font=F("title", 24)) / 2, 262), lab, font=F("title", 24), fill=WHITE)


if __name__ == "__main__":
    ep = json.load(open(sys.argv[1], encoding="utf-8"))
    total = render(ep, sys.argv[2])
    print(f"OK {sys.argv[2]} ({total:.1f} s)")
