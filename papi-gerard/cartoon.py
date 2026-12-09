"""Papi Gérard en vraie 2D « cartoon » (formes rondes, gros contours), plans très animés.
draw(shot, t, lt, mouth, seg) -> image RGB 1080x1920 ; CUTS[shot] = instants de coupe (s, relatifs au plan)."""
import math, random
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
OUT = (36, 26, 40)
EMO = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
FB = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
ease = lambda x: 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, x)))
lerp = lambda a, b, k: a + (b - a) * k
clamp = lambda x: max(0.0, min(1.0, x))


def back(x):   # easeOutBack 0..1
    x = clamp(x); c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


class Cam:
    def __init__(self, img, cx, cy, z, rot=0.0):
        self.img, self.d, self.cx, self.cy, self.z = img, ImageDraw.Draw(img), cx, cy, z

    def T(self, x, y):
        return ((x - self.cx) * self.z + W / 2, (y - self.cy) * self.z + H / 2)

    def L(self, v):
        return max(1, int(round(v * self.z)))

    def ell(self, cx, cy, rx, ry, fill, ow=6, outline=OUT):
        a, b = self.T(cx - rx, cy - ry), self.T(cx + rx, cy + ry)
        a, b = (min(a[0], b[0]), min(a[1], b[1])), (max(a[0], b[0]), max(a[1], b[1]))
        self.d.ellipse([a, b], fill=fill, outline=outline if ow else None, width=self.L(ow) if ow else 0)

    def rr(self, x0, y0, x1, y1, r, fill, ow=6, outline=OUT):
        a, b = self.T(x0, y0), self.T(x1, y1)
        a, b = (min(a[0], b[0]), min(a[1], b[1])), (max(a[0], b[0]), max(a[1], b[1]))
        self.d.rounded_rectangle([a, b], radius=self.L(r), fill=fill, outline=outline if ow else None, width=self.L(ow) if ow else 0)

    def poly(self, pts, fill, ow=6, outline=OUT):
        q = [self.T(*p) for p in pts]
        self.d.polygon(q, fill=fill)
        if ow:
            self.d.line(q + [q[0]], fill=outline, width=self.L(ow), joint="curve")

    def line(self, pts, col, w):
        self.d.line([self.T(*p) for p in pts], fill=col, width=self.L(w), joint="curve")

    def limb(self, pts, col, w):   # membre « nouille » avec contour
        q = [self.T(*p) for p in pts]
        self.d.line(q, fill=OUT, width=self.L(w + 12), joint="curve")
        for p in q:
            r = self.L(w + 12) / 2; self.d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=OUT)
        self.d.line(q, fill=col, width=self.L(w), joint="curve")
        for p in q:
            r = self.L(w) / 2; self.d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=col)


SKIN, SKIN2 = (250, 196, 160), (232, 168, 132)
MARCEL, STAIN = (244, 236, 205), (196, 150, 90)
PANTS, SLIP = (104, 100, 98), (150, 64, 140)
HAIRW, NOSE, FRAME = (250, 250, 252), (236, 104, 98), (120, 66, 34)


def rotp(px, py, ox, oy, a):
    s, c = math.sin(a), math.cos(a)
    dx, dy = px - ox, py - oy
    return ox + dx * c - dy * s, oy + dx * s + dy * c


def gerard(c, g, t):
    x, y, s = g.get("x", 0), g.get("y", 0), g.get("s", 1.0)
    sq = g.get("squash", 1.0); bob = g.get("bob", 0)
    lean = math.radians(g.get("lean", 0))
    mouth = g.get("mouth", 0.0)
    breathe = math.sin(t * 2.2) * 4
    P = lambda dx, dy: rotp(x + dx * s / sq ** 0.5, y + (dy * sq - bob) * s, x, y, lean)
    # jambes + charentaises
    ph = g.get("walk", None)
    for side in (-1, 1):
        lift = 0
        if ph is not None:
            lift = max(0, math.sin(ph + (0 if side < 0 else math.pi))) * 30
        a, b = P(side * 48, -125), P(side * 48, -lift - 10)
        c.limb([a, b], PANTS, 70 * s)
        fx, fy = P(side * 56, -lift - 6)
        c.ell(fx, fy, 62 * s, 28 * s, SLIP)
        c.ell(fx - 10 * s, fy - 10 * s, 18 * s, 7 * s, (200, 120, 190), 0)
    # bras arrière (gauche écran = bras droit du perso)
    def arm(side, spec):
        sa, ea = spec
        sx_, sy_ = P(side * 128, -372 + breathe * 0.5)
        a1 = math.radians(90 - side * sa) + lean
        ex_, ey_ = sx_ + math.cos(a1) * 120 * s * side * -1 if False else sx_ + side * math.sin(math.radians(sa)) * 120 * s, sy_ + math.cos(math.radians(sa)) * 120 * s
        tot = math.radians(sa + ea)
        hx_, hy_ = ex_ + side * math.sin(tot) * 110 * s, ey_ + math.cos(tot) * 110 * s
        c.limb([(sx_, sy_), (ex_, ey_), (hx_, hy_)], SKIN, 48 * s)
        c.ell(hx_, hy_, 30 * s, 30 * s, SKIN)
        return hx_, hy_
    # corps
    bx, by = P(0, -250 + breathe * 0.3)
    c.ell(*P(0, -360 + breathe * 0.5), 150 * s, 80 * s, MARCEL)                            # épaules
    for side in (-1, 1):
        sx_, sy_ = P(side * 70, -400)
        c.line([(sx_, sy_), P(side * 52, -330)], SKIN, 22 * s)                               # bretelles du marcel (peau)
    c.ell(bx, by, 168 * s, 150 * s * (1 + 0.02 * math.sin(t * 2.2)), MARCEL)               # GROS ventre
    c.ell(*P(0, -128), 132 * s, 40 * s, SKIN)                                              # bourrelet qui dépasse
    c.ell(*P(0, -128), 8 * s, 5 * s, SKIN2, 0)                                             # nombril
    c.ell(*P(50, -270), 26 * s, 18 * s, STAIN, 0); c.ell(*P(-62, -205), 14 * s, 10 * s, STAIN, 0)
    c.rr(*P(-150, -112), *P(150, -88), 10 * s, PANTS)                                       # ceinture
    if g.get("pants_open"):
        c.poly([P(-30, -112), P(30, -112), P(0, -60)], SKIN, 4 * s)
    for k in range(6):                                                                     # poils de torse
        c.line([P(-30 + k * 12, -410), P(-34 + k * 12, -396)], (150, 150, 150), 4 * s)
    hr = arm(-1, g.get("ra", (18, 10)))
    hl = arm(1, g.get("la", (18, 10)))
    if g.get("phone"):
        hx_, hy_ = hl if g["phone"] == "l" else hr
        c.rr(hx_ - 34 * s, hy_ - 70 * s, hx_ + 34 * s, hy_ + 50 * s, 12 * s, (30, 30, 40))
        c.rr(hx_ - 26 * s, hy_ - 60 * s, hx_ + 26 * s, hy_ + 40 * s, 8 * s, (120, 220, 255), 0)
    # tête
    hx, hy = P(0, -540)
    ht = math.radians(g.get("head", 0))
    H_ = lambda dx, dy: rotp(hx + dx * s, hy + dy * s, hx, hy + 120 * s, ht)
    c.ell(*H_(0, 0), 128 * s, 138 * s, SKIN)
    if g.get("red"):
        c.ell(*H_(0, -70), 100 * s, 50 * s, (244, 130, 120), 0)
    c.ell(*H_(-50, -100), 34 * s, 16 * s, (255, 236, 220), 0)                             # reflet du crâne
    c.line([H_(-90, -96), H_(-20, -128), H_(60, -120), H_(104, -90)], HAIRW, 10 * s)      # mèche rabattue
    for side in (-1, 1):                                                                   # touffes
        for k in range(3):
            c.ell(*H_(side * (128 + (k % 2) * 10), -40 + k * 34), 26 * s, 22 * s, HAIRW, 5 * s)
    # yeux + lunettes de travers
    eyes = g.get("eyes", "open")
    lk, lky = g.get("look", 0) * 9, g.get("lookY", 0) * 7
    blink = eyes == "closed" or ((t % 3.4) < 0.12 and eyes not in ("shock",))
    for side, dy in ((-1, 0), (1, 10)):
        ex, ey = H_(side * 56, -28 + dy)
        c.ell(ex, ey, 34 * s, 38 * s if eyes != "shock" else 46 * s, (255, 255, 255), 5 * s)
        if blink:
            c.line([(ex - 26 * s, ey + 4 * s), (ex + 26 * s, ey + 4 * s)], OUT, 7 * s)
        elif eyes == "happy":
            c.line([(ex - 22 * s, ey + 8 * s), (ex, ey - 10 * s), (ex + 22 * s, ey + 8 * s)], OUT, 8 * s)
        else:
            pr = 15 * s if eyes != "shock" else 9 * s
            c.ell(ex + lk * s, ey + lky * s + (6 * s if eyes == "sad" else 0), pr, pr, OUT, 0)
            c.ell(ex + lk * s - 5 * s, ey + lky * s - 6 * s, 5 * s, 5 * s, (255, 255, 255), 0)
        c.rr(ex - 52 * s, ey - 46 * s, ex + 52 * s, ey + 46 * s, 22 * s, None, 10 * s, FRAME)
        # sourcils
        tilt = {"sad": -16, "angry": 18, "shock": 0, "determined": 22}.get(eyes, -6) * side
        by = ey - (70 if eyes == "shock" else 60) * s
        c.line([(ex - 40 * s, by + tilt * s * 0.6), (ex + 40 * s, by - tilt * s * 0.6)], HAIRW, 20 * s)
    tx, ty = H_(0, -22)
    c.rr(tx - 16 * s, ty - 14 * s, tx + 16 * s, ty + 14 * s, 4 * s, (250, 250, 238), 4 * s)  # scotch
    if g.get("glint"):
        gx, gy = H_(-56, -50)
        k = g["glint"]
        c.poly([(gx, gy - 60 * s * k), (gx + 12 * s, gy), (gx, gy + 60 * s * k), (gx - 12 * s, gy)], (255, 255, 255), 0)
        c.poly([(gx - 60 * s * k, gy), (gx, gy - 12 * s), (gx + 60 * s * k, gy), (gx, gy + 12 * s)], (255, 255, 255), 0)
    # joues, nez, moustache, bouche
    if g.get("blush", 1):
        for side in (-1, 1):
            c.ell(*H_(side * 92, 40), 26 * s, 15 * s, (246, 140, 150), 0)
    mo = mouth
    mx, my = H_(0, 92)
    c.ell(mx, my + 6 * s, 34 * s, (6 + 36 * mo) * s, (130, 34, 50), 5 * s)
    if mo > 0.3:
        c.ell(mx, my + (6 + 24 * mo) * s, 20 * s, 10 * s * mo, (236, 110, 130), 0)
    for k, dx in enumerate((-66, -30, 0, 30, 66)):                                         # moustache
        c.ell(*H_(dx, 66 + abs(dx) * 0.12 + math.sin(t * 13) * 2 * (mo > 0)), 30 * s, 22 * s, HAIRW, 5 * s)
    c.ell(*H_(0, 30), 46 * s, 40 * s, NOSE)
    c.ell(*H_(-14, 16), 12 * s, 9 * s, (255, 190, 180), 0)
    if g.get("tears"):
        for side in (-1, 1):
            ex, ey = H_(side * 56, 10)
            for k in range(5):
                f = (t * 2.5 + k / 5) % 1
                dx = side * (40 + f * 160) * s
                c.ell(ex + dx, ey + (f * 120 - f * f * 40) * s, 12 * s, 16 * s, (120, 196, 255), 3 * s)
    if g.get("sweat"):
        for k in range(2):
            f = (t * 1.6 + k * 0.5) % 1
            sx_, sy_ = H_(116 - k * 230, -70 + f * 90)
            c.ell(sx_, sy_, 13 * s, 18 * s, (150, 210, 255), 3 * s)


def monique(c, m, t):
    x, y, s = m.get("x", 0), m.get("y", 0), m.get("s", 1.0)
    walk = m.get("walk")
    for side in (-1, 1):
        lift = max(0, math.sin((walk or 0) + (0 if side < 0 else math.pi))) * 26 if walk is not None else 0
        c.limb([(x + side * 30 * s, y - 120 * s), (x + side * 30 * s, y - lift - 12 * s)], (244, 206, 180), 26 * s)
        c.ell(x + side * 34 * s, y - lift - 8 * s, 30 * s, 14 * s, (30, 26, 34))
    c.poly([(x - 80 * s, y - 380 * s), (x + 80 * s, y - 380 * s), (x + 130 * s, y - 110 * s), (x - 130 * s, y - 110 * s)], (124, 70, 156))
    c.ell(x, y - 380 * s, 86 * s, 40 * s, (124, 70, 156))
    for side in (-1, 1):
        c.limb([(x + side * 86 * s, y - 370 * s), (x + side * 110 * s, y - 250 * s)], (124, 70, 156), 30 * s)
        c.ell(x + side * 112 * s, y - 236 * s, 20 * s, 20 * s, (244, 206, 180))
    if m.get("suitcase"):
        c.rr(x + 100 * s, y - 230 * s, x + 220 * s, y - 40 * s, 14 * s, (200, 56, 48))
        c.rr(x + 135 * s, y - 262 * s, x + 185 * s, y - 230 * s, 8 * s, None, 8 * s)
    for k in range(9):
        a = -1.1 + k * 0.275
        c.ell(x + math.sin(a) * 60 * s, y - 412 * s + abs(math.sin(a)) * 12 * s, 9 * s, 9 * s, (252, 248, 238), 3 * s)
    hx, hy = x, y - 500 * s
    c.ell(hx, hy - 120 * s, 62 * s, 54 * s, (206, 206, 216))                                   # chignon
    c.ell(hx, hy, 92 * s, 104 * s, (244, 206, 180))
    c.ell(hx, hy - 70 * s, 98 * s, 48 * s, (206, 206, 216))
    for side in (-1, 1):
        ex, ey = hx + side * 36 * s, hy - 8 * s
        c.ell(ex, ey, 18 * s, 9 * s, (255, 255, 255), 4 * s)
        c.ell(ex + 4 * s * side * -1, ey, 7 * s, 7 * s, OUT, 0)
        c.line([(ex - 26 * s, ey - 26 * s - side * 8 * s), (ex + 26 * s, ey - 26 * s + side * 8 * s)], (150, 150, 160), 10 * s)
    c.ell(hx, hy + 22 * s, 14 * s, 12 * s, (232, 176, 150), 4 * s)
    mo = m.get("mouth", 0)
    c.ell(hx, hy + 60 * s, 26 * s, (6 + 20 * mo) * s, (196, 40, 70), 4 * s)
    for side in (-1, 1):
        c.ell(hx + side * 94 * s, hy + 10 * s, 9 * s, 9 * s, (252, 248, 238), 3 * s)


def cat(c, x, y, s, t, walking=True):
    ph = t * 9 if walking else 0
    for k in range(4):
        lx = x + (-50 + k * 32) * s
        c.limb([(lx, y - 40 * s), (lx + math.sin(ph + k * 1.6) * 10 * s, y)], (240, 150, 60), 14 * s)
    c.ell(x, y - 60 * s, 80 * s, 42 * s, (244, 160, 70))
    c.line([(x + 76 * s, y - 70 * s), (x + 120 * s, y - 130 * s + math.sin(t * 5) * 10 * s)], (244, 160, 70), 16 * s)
    hx = x - 86 * s
    c.ell(hx, y - 96 * s, 44 * s, 38 * s, (244, 160, 70))
    for side in (-1, 1):
        c.poly([(hx + side * 34 * s, y - 120 * s), (hx + side * 20 * s, y - 150 * s), (hx + side * 6 * s, y - 126 * s)], (244, 160, 70), 4 * s)
    c.line([(hx - 20 * s, y - 100 * s), (hx - 6 * s, y - 100 * s)], OUT, 5 * s)
    c.line([(hx + 6 * s, y - 100 * s), (hx + 20 * s, y - 100 * s)], OUT, 5 * s)


# ---------------------------------------------------------------- décors
def salon(c, t):
    c.d.rectangle([0, 0, W, H], fill=(236, 206, 154))
    for i in range(-30, 30):
        a, b = c.T(i * 90, -2000), c.T(i * 90 + 40, 200)
        c.d.rectangle([a, b], fill=(226, 192, 140))
    a = c.T(-3000, 0); c.d.rectangle([a[0], a[1], W * 4, H * 4], fill=(150, 96, 62))
    for k in range(-30, 30):
        c.line([(k * 140, 0), (k * 140 - 200, 1400)], (132, 82, 52), 6)
    c.ell(0, 80, 520, 70, (170, 56, 56), 0)
    c.rr(250, -760, 430, -540, 12, (126, 72, 156), 12, (120, 70, 40))                      # photo de Monique
    c.ell(340, -660, 40, 46, (244, 206, 180), 0); c.ell(340, -712, 46, 24, (206, 206, 216), 0)
    c.rr(-470, -420, 470, -20, 80, (116, 128, 84))                                         # canapé
    c.rr(-420, -250, 420, -40, 50, (104, 116, 74))
    c.ell(0, -200, 140, 36, (84, 94, 60), 0)                                                # le creux
    c.rr(-880, -330, -560, 0, 16, (130, 80, 45))                                            # meuble télé
    c.rr(-860, -600, -580, -330, 30, (46, 46, 52))
    fl = 0.8 + 0.2 * math.sin(t * 21)
    c.rr(-830, -570, -610, -360, 20, (int(100 * fl), int(180 * fl), int(220 * fl)), 0)
    c.rr(560, -700, 600, 0, 10, (120, 120, 125), 0)                                         # lampe
    c.poly([(500, -820), (660, -820), (700, -690), (460, -690)], (252, 224, 150))


def door(c, t, close_k=0.0):
    c.d.rectangle([0, 0, W, H], fill=(236, 206, 154))
    for i in range(-30, 30):
        a, b = c.T(i * 90, -2000), c.T(i * 90 + 40, 200)
        c.d.rectangle([a, b], fill=(226, 192, 140))
    a = c.T(-3000, 0); c.d.rectangle([a[0], a[1], W * 4, H * 4], fill=(150, 96, 62))
    c.rr(-60, -820, 360, 0, 0, (176, 220, 255))
    c.rr(-60, -160, 360, 0, 0, (120, 180, 96), 0)
    wdt = lerp(-300, 0, close_k)
    c.poly([(-60, -820), (-60 + 420 + wdt, -820 - wdt * 0.15), (-60 + 420 + wdt, 0 + wdt * 0.15), (-60, 0)], (170, 108, 60))
    c.ell(-60 + 380 + wdt, -400, 14, 14, (240, 200, 80))
    c.rr(-80, -850, 380, -820, 6, (120, 74, 40))


def speedlines(img, t, col=(255, 255, 255), n=46, cx=W / 2, cy=H * 0.38):
    d = ImageDraw.Draw(img)
    rng = random.Random(int(t * 12))
    for i in range(n):
        a = rng.random() * 2 * math.pi
        r0 = 300 + rng.random() * 200
        d.polygon([(cx + math.cos(a) * r0, cy + math.sin(a) * r0),
                   (cx + math.cos(a + 0.02) * 1800, cy + math.sin(a + 0.02) * 1800),
                   (cx + math.cos(a - 0.02) * 1800, cy + math.sin(a - 0.02) * 1800)], fill=col)


def emoji(img, ch, x, y, size, k=1.0, angle=0):
    if k <= 0.02: return
    f = ImageFont.truetype(EMO, 109)
    lay = Image.new("RGBA", (140, 140)); ImageDraw.Draw(lay).text((6, 6), ch, font=f, embedded_color=True)
    sz = max(2, int(size * k))
    lay = lay.resize((sz, sz), Image.LANCZOS).rotate(angle, expand=True, resample=Image.BICUBIC)
    img.paste(lay, (int(x - lay.size[0] / 2), int(y - lay.size[1] / 2)), lay)


def bigword(img, txt, y, size, col, k=1.0, angle=0):
    if k <= 0.05: return
    f = ImageFont.truetype(FB, size)
    d0 = ImageDraw.Draw(img)
    tw = int(d0.textlength(txt, font=f)) + 60
    lay = Image.new("RGBA", (tw, size + 80)); d = ImageDraw.Draw(lay)
    d.text((tw / 2, (size + 80) / 2), txt, font=f, fill=col, anchor="mm", stroke_width=14, stroke_fill=OUT)
    lay = lay.resize((max(2, int(tw * k)), max(2, int((size + 80) * k))), Image.LANCZOS).rotate(angle, expand=True, resample=Image.BICUBIC)
    img.paste(lay, (int(W / 2 - lay.size[0] / 2), int(y - lay.size[1] / 2)), lay)


def phone_screen(img, kind, lt):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, H], fill=(20, 18, 26))
    d.rounded_rectangle([90, 120, W - 90, H - 120], 90, fill=(32, 32, 40))
    x0, y0, x1, y1 = 120, 160, W - 120, H - 160
    f = lambda s_: ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", s_)
    if kind == "vu":
        d.rounded_rectangle([x0, y0, x1, y1], 70, fill=(246, 246, 250))
        d.text((W / 2, y0 + 110), "Léa & Lucas", font=f(56), fill=(30, 30, 40), anchor="mm")
        msgs = ["Joyeux anniversaire ma Léa", "Vous venez manger dimanche ?", "C'est Papi… vous allez bien ?"]
        for k, m in enumerate(msgs):
            tk = 0.15 + k * 0.7
            if lt < tk: break
            p = back((lt - tk) / 0.25)
            y = y0 + 300 + k * 330
            w_ = (x1 - 60 - (x0 + 80)) * p
            d.rounded_rectangle([x1 - 40 - w_, y, x1 - 40, y + 180], 60, fill=(56, 132, 255))
            if p > 0.8:
                ff = f(44)
                while d.textlength(m, font=ff) > (x1 - x0 - 200): ff = f(ff.size - 2)
                d.text((x1 - 70, y + 90), m, font=ff, fill="white", anchor="rm")
            if lt > tk + 0.45:
                d.text((x1 - 50, y + 230), "Vu ✓✓", font=f(40), fill=(140, 140, 150), anchor="rm")
    else:
        d.rounded_rectangle([x0, y0, x1, y1], 70, fill=(10, 10, 14))
        c = Cam(img, 0, -300, 0.9)
        salon(c, 0) if False else None
        g = dict(x=0, y=0, s=1.0, eyes="sad", mouth=0.2, blush=0)
        sub = Image.new("RGB", (W, H), (60, 60, 70)); cs = Cam(sub, 0, -330, 1.05); gerard(cs, g, lt)
        sub = sub.crop((140, 240, W - 140, H - 420)).resize((x1 - x0 - 40, y1 - y0 - 420))
        mask = Image.new("L", sub.size, 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, sub.size[0], sub.size[1]], 50, fill=255)
        img.paste(sub, (x0 + 20, y0 + 120), mask)
        d.text((W / 2, y0 + 70), "@lucas_17", font=f(44), fill=(220, 220, 230), anchor="mm")
        bigword(img, "MON PAPI ?", y0 + 260, 90, (255, 255, 255))
        bigword(img, "IL SERT À RIEN", y1 - 380, 76, (255, 220, 70))
        views = int(min(2.1, 0.02 + lt ** 1.5 * 3) * 1e6)
        d.text((x0 + 50, y1 - 200), f"{views/1e6:.1f} M de vues".replace(".", ","), font=f(60), fill="white", stroke_width=6, stroke_fill=OUT)
        d.text((x0 + 50, y1 - 110), "38 k commentaires   412 k j'aime", font=f(44), fill=(230, 230, 240))
        rng = random.Random(3)
        for k in range(10):
            ph = (lt * 0.6 + rng.random()) % 1
            emoji(img, "😂", x0 + 80 + rng.random() * (x1 - x0 - 160), y1 - ph * (y1 - y0), 120, 1.0, rng.randrange(-30, 30))


def sepia_grain(img, t):
    g = img.convert("L")
    im = Image.merge("RGB", [g.point(lambda v: min(255, int(v * 1.08 + 10))), g.point(lambda v: int(v * 0.88 + 4)), g.point(lambda v: int(v * 0.64))])
    d = ImageDraw.Draw(im); rng = random.Random(int(t * 24))
    for _ in range(140):
        x, y = rng.randrange(W), rng.randrange(H)
        d.point((x, y), fill=(60, 40, 20))
    for _ in range(2):
        x = rng.randrange(W); d.line([(x, 0), (x + rng.randrange(-20, 20), H)], fill=(120, 96, 70), width=2)
    return im


# ---------------------------------------------------------------- plans
CUTS = {"s1_dos": [2.1, 4.1], "s3_salon": [3.0, 5.4], "s4_monique": [2.0], "s5_tel": [2.6, 4.0], "s6_larme": [2.6],
        "s8_selfie": [3.5, 6.5], "s9_timide": [3.0]}


def draw(shot, t, lt, mouth, seg):
    img = Image.new("RGB", (W, H), (0, 0, 0))
    L = t - seg["t0"]; D = seg["t1"] - seg["t0"]
    sub = 0
    for k, ct in enumerate(CUTS.get(shot, [])):
        if L >= ct: sub = k + 1
    since = L - ([0] + CUTS.get(shot, []))[sub]
    punch = 1 + 0.12 * (1 - clamp(since / 0.18))          # petit « punch » à chaque coupe
    shake = (0, 0)
    g = dict(x=0, y=0, s=1.0, mouth=mouth)
    if shot == "s1_dos":
        k = math.sin(L * 10)
        g.update(eyes="closed" if sub != 1 else "angry", red=1, sweat=1, squash=1 + 0.04 * k, bob=8 * abs(k), lean=3 * k,
                 la=(20 + 12 * k, 70), ra=(20 - 12 * k, 70), head=4 * k)
        cz = [(0, -560, 2.4), (60, -520, 1.9), (-40, -560, 3.0)][sub]
        shake = (math.sin(L * 50) * 10, math.cos(L * 43) * 8)
        c = Cam(img, cz[0], cz[1], cz[2] * punch * (1 + 0.05 * since)); c.cx += shake[0] / c.z; c.cy += shake[1] / c.z
        salon(c, t); gerard(c, g, t)
        emoji(img, "😤", 880, 520, 170, back(since / 0.3), -12) if sub == 1 else None
        emoji(img, "💦", 200, 560, 150, back(since / 0.3), 10) if sub == 2 else None
        return img
    if shot == "s2_bouton":
        jump = math.sin(clamp(L / 0.5) * math.pi) * 70
        g.update(eyes="shock", pants_open=1, bob=jump, la=(120, 30), ra=(120, 30), squash=1 - 0.08 * (L < 0.15), mouth=0.9)
        frz = 0.55 <= L < 1.3
        z = 0.95 if not frz else lerp(0.95, 1.5, ease((L - 0.55) / 0.3))
        c = Cam(img, 0, -380 if not frz else -150, z)
        salon(c, t); gerard(c, g, t)
        bt = min(L, 0.55)
        bx, by = 10 + bt * 900, -100 - (bt * 1600 - bt * bt * 2200)
        c.ell(bx, by, 22, 22, (50, 40, 40), 6); c.ell(bx - 6, by - 4, 4, 4, (200, 200, 200), 0); c.ell(bx + 6, by + 4, 4, 4, (200, 200, 200), 0)
        if L < 0.12:
            img.paste(Image.new("RGB", (W, H), (255, 255, 255)), (0, 0))
        if frz:
            emoji(img, "💀", 820, 1250, 260, back((L - 0.6) / 0.3), 14)
        return img
    if shot == "s3_salon":
        if sub == 0:
            x = lerp(520, 40, ease(L / 3.0))
            g.update(x=x, walk=L * 6, eyes="sad", head=8, lean=4, la=(8, 6), ra=(8, 6), lookY=1, bob=abs(math.sin(L * 6)) * 10)
            c = Cam(img, x * 0.5, -420, 0.82 * punch)
            salon(c, t); gerard(c, g, t)
        elif sub == 1:   # gros plan sur le canapé creusé + télé
            c = Cam(img, -330, -330, 1.25 * punch * (1 + 0.04 * since))
            salon(c, t)
            bigword(img, "40 ANS DE CANAPÉ", 1250, 80, (255, 214, 64), back(since / 0.3), -4)
            emoji(img, "📺", 300, 700, 200, back(since / 0.3), 8)
        else:            # il se laisse tomber, soupir
            fall = ease(since / 0.4)
            g.update(eyes="sad", squash=1 - 0.12 * fall * (since < 0.6), head=10, la=(10, 6), ra=(10, 6), lookY=2, blush=0)
            c = Cam(img, 0, -470, lerp(1.3, 1.6, clamp(since / (D - 5.4))) * punch)
            salon(c, t); gerard(c, g, t)
            pass
        return img
    if shot == "s4_monique":
        if sub == 0:
            c = Cam(img, 0, -520, 2.0 * punch * (1 + 0.06 * since))
            door(c, t); monique(c, dict(x=0, y=0, s=1.0, mouth=mouth, suitcase=True), t)
        else:
            close_start = D - 0.9
            ck = ease((L - close_start) / 0.25) if L > close_start else 0
            out = ease((L - 2.6) / 1.4)
            c = Cam(img, -60, -420, 0.86 * punch)
            if L > close_start:
                sh = (1 - clamp((L - close_start - 0.25) / 0.5)) * 30 * (L > close_start + 0.2)
                c.cx += math.sin(L * 60) * sh / c.z
            door(c, t, ck)
            if ck < 0.5:
                monique(c, dict(x=lerp(150, 420, out), y=0, s=0.92, mouth=mouth, suitcase=True, walk=L * 7 if 0 < out < 1 else None), t)
            g.update(x=-420, s=0.92, eyes="shock" if L > 2.6 else "sad", la=(lerp(10, 100, ease((L - 2.8) / 0.4)), 0), ra=(10, 6), mouth=0.5 if L > 2.8 else 0)
            gerard(c, g, t)
        im = sepia_grain(img, t)
        if L > D - 0.65:
            bigword(im, "BAM !", 700, 220, (255, 80, 60), back((L - D + 0.65) / 0.2), -10)
        return im
    if shot == "s5_tel":
        if sub == 0:
            phone_screen(img, "vu", L)
        elif sub == 1:
            g.update(eyes="sad", phone="l", la=(150, -60), head=6, lookY=2, look=1)
            c = Cam(img, 40, -540, 2.2 * punch * (1 + 0.05 * since)); salon(c, t); gerard(c, g, t)
            emoji(img, "🥲", 880, 400, 180, back(since / 0.3), 10)
        else:
            g.update(eyes="sad", phone="l", la=(150, -60), head=4, look=-1.5, lookY=1)
            c = Cam(img, -100, -420, 1.15 * punch); salon(c, t); gerard(c, g, t)
            cat(c, lerp(-300, -950, ease(since / (D - 4.0))), 0, 1.0, t)
            bigword(img, "MÊME LE CHAT…", 1250, 86, (255, 255, 255), back((since - 0.2) / 0.3), -4)
        return img
    if shot == "s6_larme":
        if sub == 0:
            phone_screen(img, "moquerie", L)
        else:
            g.update(eyes="sad", tears=1, head=6 + 3 * math.sin(L * 7), mouth=max(mouth, 0.35 + 0.15 * math.sin(L * 9)), la=(160, -80), ra=(160, -80))
            c = Cam(img, 0, -560, lerp(1.9, 2.6, ease(since / (D - 2.6))) * punch); salon(c, t); gerard(c, g, t)
            rng = random.Random(7)
            for k in range(8):
                f = (L * 0.5 + rng.random()) % 1
                emoji(img, "😭", rng.random() * W, -100 + f * (H + 200), 110, 1, rng.randrange(-30, 30))
        return img
    if shot == "s7_decide":
        up = ease((L - 0.4) / 0.5)
        fist = ease((L - 2.4) / 0.3)
        img.paste(Image.new("RGB", (W, H), (40, 20, 60)), (0, 0))
        speedlines(img, t, (255, 140, 60) if L > 2.4 else (120, 90, 200))
        g.update(eyes="determined", blush=0, lean=lerp(6, -3, up), head=lerp(8, -4, up),
                 la=(lerp(10, 170, up) if L < 1.5 else lerp(170, 30, ease((L - 1.5) / 0.3)), lerp(10, 120, up) if L < 1.5 else 20),
                 ra=(lerp(10, 165, fist), lerp(10, -10, fist)), glint=back((L - 0.9) / 0.25) * (0.9 < L < 1.6),
                 bob=14 * fist * abs(math.sin(L * 9)))
        z = lerp(1.3, 2.0, ease(L / D)) * (1 + 0.1 * (1 - clamp((L - 2.4) / 0.15)) * (L > 2.4))
        c = Cam(img, 0, -470, z)
        if L > 2.4:
            c.cx += math.sin(L * 70) * 12 * (1 - clamp((L - 2.4) / 0.6)) / z
        gerard(c, g, t)
        emoji(img, "🔥", 160, 1300, 200, back((L - 2.5) / 0.3), -10)
        emoji(img, "🔥", 920, 1300, 200, back((L - 2.6) / 0.3), 10)
        return img
    if shot == "s8_selfie":
        wob = math.sin(L * 3.3) * 30
        nose = 1 + 0.25 * (sub == 1)
        g.update(eyes="open" if sub != 2 else "happy", head=-6 + 6 * math.sin(L * 2), look=math.sin(L * 1.6), lookY=-1, s=nose)
        cz = [(0, -560, 3.0), (0, -470, 4.2), (0, -600, 2.4)][sub]
        c = Cam(img, cz[0] + wob / cz[2], cz[1] + math.cos(L * 2.6) * 20 / cz[2], cz[2] * punch)
        salon(c, t); gerard(c, g, t)
        d = ImageDraw.Draw(img)
        if sub != 2 or True:
            d.rectangle([30, 30, W - 30, H - 30], outline=(255, 255, 255), width=6)
            d.ellipse([70, 230, 110, 270], fill=(255, 40, 60) if int(L * 2) % 2 == 0 else (120, 20, 30))
            d.text((130, 250), f"REC 00:0{int(L)}", font=ImageFont.truetype(FB, 44), fill="white", anchor="lm", stroke_width=5, stroke_fill=OUT)
        if sub == 1:
            bigword(img, "TROP PRÈS PAPI", 1700, 70, (255, 214, 64), back(since / 0.3), -3)
        return img
    if shot == "s9_timide":
        sway = math.sin(L * 2.4)
        g.update(eyes="happy" if (L % 3.5) > 2.6 else "open", lean=5 * sway, head=8 + 4 * sway, lookY=1, look=-0.8,
                 la=(10 + 8 * math.sin(L * 7), -60), ra=(10 - 8 * math.sin(L * 7), -60), blush=1)
        if seg.get("choice"):
            return choice_split(img, L, t, g)
        c = Cam(img, 0, -500, lerp(1.6, 2.1, clamp(L / D)) * punch)
        salon(c, t); gerard(c, g, t)
        for k in range(5):
            a = L * 1.5 + k * 1.25
            emoji(img, "✨", W / 2 + math.cos(a) * 420, 760 + math.sin(a) * 260, 90, 1)
        if sub == 1:
            emoji(img, "🥺", 870, 1180, 180, back(since / 0.3), 8)
        return img
    c = Cam(img, 0, -400, 1.0); salon(c, t); gerard(c, g, t)
    return img


def choice_split(img, L, t, g):
    left = Image.new("RGB", (W // 2, H)); right = Image.new("RGB", (W // 2, H))
    full = Image.new("RGB", (W, H))
    g1 = dict(g); g1.update(eyes="shock", mouth=0.3, squash=1 + 0.05 * math.sin(L * 12))
    c = Cam(full, 0, -260, 2.3); salon(c, t); gerard(c, g1, t)            # le VENTRE
    left = full.crop((W // 4, 0, W // 4 + W // 2, H))
    full2 = Image.new("RGB", (W, H))
    g2 = dict(g); g2.update(eyes="open", look=math.sin(L * 3), mouth=0)
    c2 = Cam(full2, 0, -575, 3.6); salon(c2, t); gerard(c2, g2, t)         # les LUNETTES
    right = full2.crop((W // 4, 0, W // 4 + W // 2, H))
    sl = ease(L / 0.35)
    img.paste(left, (int(-W // 2 * (1 - sl)), 0)); img.paste(right, (int(W // 2 + W // 2 * (1 - sl)), 0))
    d = ImageDraw.Draw(img)
    d.polygon([(W / 2 - 14, 0), (W / 2 + 14, 0), (W / 2 + 14, H), (W / 2 - 14, H)], fill=(255, 255, 255))
    f = ImageFont.truetype(FB, 100)
    k = back((L - 0.3) / 0.3)
    if k > 0.05:
        d.ellipse([W / 2 - 110 * k, 820 - 110 * k, W / 2 + 110 * k, 820 + 110 * k], fill=(255, 64, 110), outline=OUT, width=10)
        if k > 0.6: d.text((W / 2, 820), "VS", font=f, fill="white", anchor="mm", stroke_width=10, stroke_fill=OUT)
    for txt, x, col, d0 in (("VENTRE", W / 4, (255, 214, 64), 0.5), ("LUNETTES", 3 * W / 4, (90, 230, 255), 0.7)):
        kk = back((L - d0) / 0.3)
        if kk > 0.05:
            ff = ImageFont.truetype(FB, int(92 * kk))
            d.text((x, 1220), txt, font=ff, fill=col, anchor="mm", stroke_width=12, stroke_fill=OUT)
    return img
