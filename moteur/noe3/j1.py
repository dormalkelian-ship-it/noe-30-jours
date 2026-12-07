"""Jour 1 — Le crash. python3 j1.py sortie.mp4 [--frames t1,t2,...]"""
import math, random, sys
from PIL import Image, ImageDraw
from engine import *
import os as _os
VOX = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "vox") + "/"

ISL = dict(x=450, y=520, z=1.0)


def noe_at(c, P, mouth=None):
    return noe(c.cv, P, c.t, c.mouth if mouth is None else mouth)


def noe_rot(c, P, ang, piv, mouth=0.0):
    """Noé dessiné sur un calque puis tourné autour de piv (monde)."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cv = Cv(lay, c.cv.ox, c.cv.oy, c.cv.z)
    noe(cv, P, c.t, mouth)
    sp = c.cv.T(*piv)
    lay = lay.rotate(ang, center=sp, resample=Image.NEAREST)
    c.img.paste(lay, (0, 0), lay)


def bubbles(cv, t, x, y, n=8, spread=40, seed=1):
    rng = random.Random(seed)
    for i in range(n):
        ph = (t * (0.5 + rng.random() * 0.6) + rng.random()) % 1
        bx = x + (rng.random() - 0.5) * spread + math.sin(t * 4 + i) * 6
        by = y - ph * 400
        r = 4 + rng.random() * 8
        cv.ell(bx - r, by - r, bx + r, by + r, None, (190, 240, 255), 2)


# ---------------------------------------------------------------- 1. cabine
def cabin(c):
    t, lt = c.t, c.lt
    alarm = lt > c.Le(1, 0.25)
    a0 = c.Le(1, 0.25)
    gradient(c.img, (236, 222, 200), (200, 186, 170), 0, H)
    cv = c.cv
    # hublots
    for i in range(-2, 8):
        x = i * 150 + 40
        cv.rect(x, 250, x + 96, 400, (170, 170, 186), OUT, 3)
        cv.rect(x + 10, 262, x + 86, 388, (120, 170, 255) if not alarm else (90, 110, 200))
        for k in range(2):
            cx_ = x + 10 + ((t * 260 + k * 60 + i * 40) % 140) - 30
            cv.rect(max(x + 10, cx_), 300 + k * 40, min(x + 86, cx_ + 40), 312 + k * 40, WHITE)
    cv.rect(-300, 130, 1200, 220, (214, 206, 196), OUT, 3)   # coffres à bagages
    for i in range(-2, 8):
        cv.rect(i * 150 + 20, 140, i * 150 + 160, 210, (226, 218, 208), OUT, 2)
    cv.rect(-300, 720, 1200, 1300, (120, 60, 90))
    for i in range(-10, 30):
        cv.rect(i * 40, 760, i * 40 + 20, 768, (150, 80, 110))
    # masques à oxygène
    if lt > a0 + 0.5:
        a = lt - a0 - 0.5
        for mx in (330, 560, 120, 780):
            yy = min(330, 210 + a * 700)
            sw = math.sin(t * 6 + mx) * 14 * min(1, a)
            cv.line([(mx, 215), (mx + sw, yy)], WHITE, 2)
            cv.ell(mx + sw - 16, yy, mx + sw + 16, yy + 26, YEL, OUT, 2)
    # siège
    cub(cv, (450, 700), 0, (-78, -250, 78, 0), 34, (52, 90, 170))
    cv.rect(380, 470, 520, 510, (230, 230, 240))
    cub(cv, (450, 640), 0, (-82, -20, 82, 50), 40, (44, 80, 156))
    # Noé assis
    keys = [(0, dict(pose("sip"), **pose("sit"), glasses=True, mood="smug", hold_r="cocktail"), 0.3),
            (a0, dict(mood="shock", glasses=False, hold_r=None, laS=45, laE=-30, raS=45, raE=-30, tremble=1.0), 0.12),
            (c.L(2), dict(mood="panic", tears=1, **pose("panic")), 0.15),
            (c.Le(2) - 0.2, dict(**pose("head"), mood="panic", tears=1), 0.2)]
    P = K(dict(NOE_BASE, x=450, y=625, **pose("sit")), keys).at(lt)
    if alarm:
        P["y"] -= abs(math.sin(t * 22)) * 10
        P["lean"] = math.sin(t * 13) * 6
    noe_at(c, P)
    # accoudoirs
    cub(cv, (360, 600), 0, (-14, -10, 14, 70), 20, (44, 80, 156))
    if alarm:
        lay = Image.new("RGBA", (W, H), (255, 30, 40, 70 if int(t * 4) % 2 else 0))
        c.img.paste(lay, (0, 0), lay)
        # cocktail qui s'envole
        a = lt - a0
        if a < 1.5:
            fx, fy = 520 + a * 260, 470 - a * 420 + a * a * 300
            prop(cv, "cocktail", (fx, fy), t, 1.25)


def cabin_cam(c):
    return K(dict(x=450, y=500, z=1.15), [(c.Le(1, 0.25), dict(z=1.35, y=470), 0.15), (c.L(2), dict(z=1.9, y=455), 0.6)]).at(c.lt)


# ---------------------------------------------------------------- 2. chute
def fall(c):
    t, lt = c.t, c.lt
    boom = c.sc.get("boom", 2.4)
    gradient(c.img, (60, 40, 140), (255, 140, 170), 0, H)
    cv = c.cv
    sk = c.cvp(0.3)
    for i in range(6):
        y = ((i * 260 - lt * 900) % 1600) - 300
        cloud(sk, (i * 170) % 900 - 100, y, 1.3)
    seaY = lerp(1400, 640, ease(lt / boom)) if lt < boom else 640
    cv.rect(-400, seaY, 1300, 2000, (36, 42, 116))
    for row in range(10):
        off = (t * (20 + row * 6)) % 80
        for xx in range(-400, 1300, 80):
            cv.rect(xx + off, seaY + 10 + row * 30, xx + off + 30, seaY + 14 + row * 30, (92, 124, 224))
    if lt < boom:
        px_, py_ = 450 + math.sin(lt * 3) * 30, lerp(300, seaY - 20, ease(lt / boom) ** 2)
        ang = 30 + lt * 25
        for j in range(16):
            ph = (lt * 2.5 + j / 16) % 1
            r = 8 + ph * 24
            cv.rect(px_ - 40 - ph * 120 - r, py_ - 60 - ph * 220 - r, px_ - 40 - ph * 120 + r, py_ - 60 - ph * 220 + r, (100, 90, 110))
        plane_draw(cv, px_, py_, ang, 2.0)
        for j in range(4):
            cv.rect(px_ - 60 + random.random() * 20, py_ - 40 + random.random() * 20, px_ - 50 + random.random() * 20, py_ - 30 + random.random() * 20, random.choice([ORA, YEL]))
    else:
        a = lt - boom
        if a < 0.9:
            burst(cv, 450, 640, 90 + a * 160, ORA, a * 3)
            burst(cv, 450, 640, 50 + a * 100, YEL, -a * 3)
        for j in range(22):
            an = j * 0.29
            cv.rect(450 + math.cos(an) * a * 300 - 4, 640 - math.sin(an) * a * 420 + a * a * 500 - 4,
                    450 + math.cos(an) * a * 300 + 4, 640 - math.sin(an) * a * 420 + a * a * 500 + 4, (120, 210, 255))
        if a > 0.6:   # queue d'avion qui coule + bulles
            sink = min(1, (a - 0.6) / 3)
            cv.poly([(430, 640 - 120 * (1 - sink)), (470, 640 - 130 * (1 - sink)), (480, 645), (420, 645)], (236, 236, 246))
            cv.poly([(470, 640 - 130 * (1 - sink)), (500, 640 - 170 * (1 - sink)), (506, 640 - 150 * (1 - sink)), (478, 640 - 110 * (1 - sink))], RED)
            cv.rect(-400, 640, 1300, 660, (36, 42, 116))
            for j in range(6):
                cv.ell(400 + j * 18, 630 - (j % 3) * 8, 412 + j * 18, 642 - (j % 3) * 8, None, WHITE, 2)


def plane_draw(cv, x, y, ang, s=1.0):
    pts = [(-55, -6), (45, -9), (62, 0), (45, 9), (-55, 6)]
    wing = [(-5, 0), (15, -42), (27, -42), (20, 0)]
    wing2 = [(-5, 0), (15, 34), (27, 34), (20, 0)]
    tail = [(-55, -6), (-68, -28), (-57, -28), (-45, -6)]
    a = math.radians(ang)
    tr = lambda p: (x + rot(p[0] * s, p[1] * s, a)[0], y + rot(p[0] * s, p[1] * s, a)[1])
    cv.poly([tr(p) for p in wing2], (190, 190, 210))
    cv.poly([tr(p) for p in pts], WHITE)
    cv.poly([tr(p) for p in tail], RED)
    cv.poly([tr(p) for p in wing], (225, 225, 240))
    for i in range(4):
        q = tr((25 - i * 15, -2))
        cv.rect(q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 2, (90, 160, 230))


# ---------------------------------------------------------------- 3. sous l'eau -> plage
def swim(c):
    t, lt = c.t, c.lt
    cut = 2.6
    if lt < cut:
        gradient(c.img, (40, 110, 190), (10, 30, 80), 0, H)
        cv = c.cv
        for i in range(5):   # rayons
            x = i * 160 + math.sin(t + i) * 20
            cv.poly([(x, 0), (x + 50, 0), (x - 40, 900), (x - 120, 900)], (70, 140, 210))
        bubbles(cv, t, 450, 900, 14, 300, 3)
        y = lerp(760, 360, ease(lt / cut))
        st = math.sin(lt * 15)
        P = dict(NOE_BASE, x=450, y=y, s=1.5, mood="shock", puff=1, tremble=0.5, laS=150 + st * 30, laE=10, raS=150 - st * 30, raE=10,
                 llH=st * 20, rlH=-st * 20, wet=1)
        noe_at(c, P, 0)
        bubbles(cv, t, 450, y - 120, 5, 30, 9)
        cv.rect(-400, 0, 1300, 80 + (lt / cut) * 120, (120, 190, 255))
    else:
        a = lt - cut
        g = island_bg(c)
        # vague qui dépose Noé
        wave_x = lerp(-200, 1100, ease(a / 0.9))
        if a < 1.2:
            g.poly([(wave_x - 300, 640), (wave_x, 600), (wave_x + 40, 640), (wave_x + 40, 724), (wave_x - 300, 724)], (110, 190, 255))
        LIE = c.sc.get("lie", 1.5)
        if a < LIE:   # couché sur le sable
            P = dict(NOE_BASE, x=450, y=626 + 130, mood="tired", wet=1, **pose("idle"))
            if a > 1.0:   # toux : le corps se soulève
                P["y"] -= abs(math.sin(a * 9)) * 6
            noe_rot(c, P, 88, (450, 690), c.mouth)
        else:
            b = a - LIE
            up = back(b / 0.45)
            rel = c.L(1) - cut - LIE
            P = K(dict(NOE_BASE, x=450, y=626, mood="shock", wet=1, tremble=1.0, tears=1, **pose("panic")),
                  [(0.5, dict(mood="panic", laS=40, laE=-100, raS=40, raE=-100), 0.25),
                   (1.0, dict(look=-1.8, turn=-0.6), 0.3), (1.8, dict(look=1.8, turn=0.6), 0.3),
                   (2.6, dict(look=0, turn=0, mood="shock"), 0.3),
                   (rel, dict(**pose("present"), mood="happy", tremble=0.0, tears=0), 0.35)]).at(b)
            P["squash"] = 1 + 0.12 * math.sin(min(1, b / 0.5) * math.pi * 2) * max(0, 1 - b)
            if b < 0.45:
                P["y"] += 130 * (1 - up)
                noe_rot(c, P, 88 * (1 - up), (450, 690 + 0 * up), c.mouth)
            else:
                if 0.5 < b < 1.1:   # s'ébroue
                    P["lean"] = math.sin(b * 40) * 8
                    P["head"] = math.sin(b * 40 + 1) * 10
                noe_at(c, P)
        foreground(c)


def swim_cam(c):
    if c.lt < 2.6:
        return dict(x=450, y=520, z=1.0)
    return K(dict(x=450, y=560, z=1.35), [(c.L(0) - 0.2, dict(z=1.05, y=520), 1.2)]).at(c.lt)


# ---------------------------------------------------------------- 4. radio
def radio_sc(c):
    t, lt = c.t, c.lt
    g = island_bg(c)
    open_t = 0.3
    # valise qui s'ouvre
    vx, vy = 560, 712
    lid = min(1, max(0, (lt - open_t) / 0.3))
    cub(g, (vx, vy), 0, (-40, -26, 40, 0), 24, (150, 96, 52))
    g.rect(vx - 30, vy - 20, vx - 14, vy - 10, YEL); g.rect(vx + 8, vy - 18, vx + 26, vy - 8, PINK)
    cub(g, (vx - 40, vy - 26), -lid * 1.25, (0, -6, 80, 0), 24, (170, 112, 64))
    a = lt - open_t
    if 0 < a < 1.2:   # affaires qui volent
        for i, col in enumerate(((255, 255, 255), PINK, YEL)):
            fx, fy = vx + (i - 1) * a * 120, vy - 40 - a * 380 + a * a * 420
            g.rect(fx - 10, fy - 8, fx + 10, fy + 8, col, OUT, 2)
    catch = 0.9
    radio_fly = 0 < a < catch
    if radio_fly:
        rx, ry = lerp(vx, 500, a / catch), vy - 40 - math.sin(a / catch * math.pi) * 200
        prop(g, "radio", (rx, ry), t, 1.4)
    L2 = c.L(2)
    keys = [(0, dict(**pose("idle"), mood="question", look=1), 0.2),
            (open_t + catch, dict(**pose("ear"), hold_r="radio", rfront=True, look=0, mood="normal"), 0.25),
            (c.L(1), dict(mood="question", lookY=-2, look=-1), 0.2),
            (L2, dict(**pose("head"), hold_r=None, rfront=False, mood="shock", squash=0.9, tuftkick=0.8), 0.12)]
    P = K(dict(NOE_BASE, x=420, y=626), keys).at(lt)
    if lt > L2:
        P["y"] += 6 + math.sin(t * 30) * 2
    noe_at(c, P)
    if lt > L2 and lt < L2 + 1.5:   # radio lâchée
        b = lt - L2
        prop(g, "radio", (470 + b * 40, 560 + min(140, b * b * 600)), t, 1.4)
    if c.who == "radio":
        for i in range(3):
            ph = (t * 2 + i / 3) % 1
            r = 10 + ph * 40
            hp = P.get("_hand_r", (470, 520))
            g.ell(hp[0] + 20 - r, hp[1] - 60 - r, hp[0] + 20 + r, hp[1] - 60 + r, None, WHITE, 2)
    foreground(c)


def radio_cam(c):
    return K(dict(x=470, y=540, z=1.2), [(c.L(2), dict(z=2.0, y=505, x=440), 0.18)]).at(c.lt)


# ---------------------------------------------------------------- 5. wifi
def wifi_sc(c):
    t, lt = c.t, c.lt
    g = island_bg(c)
    L1 = c.L(1)
    stop = 2.2
    if lt < stop:
        x = lerp(250, 520, lt / stop)
        P = dict(NOE_BASE, x=x, y=626, mood="angry", hold_r="phone", **pose("phone"))
        P.update({k: v for k, v in walk(lt).items() if k not in ("raS", "raE")})
        P["look"] = 1.5
        P["turn"] = 0.6
        P["raS"] = 172 + math.sin(lt * 7) * 4
    else:
        P = K(dict(NOE_BASE, x=520, y=626, mood="angry", hold_r="phone", **pose("phone")),
              [(stop, dict(), 0.1), (L1, dict(**pose("sit"), laS=20, raS=40, raE=40, hold_r="phone", mood="sad", y=676), 0.4)]).at(lt)
        if lt < L1:
            P["raS"] = 172 + math.sin(t * 25) * 8   # secoue le téléphone
    noe_at(c, P)
    foreground(c)


def wifi_cam(c):
    x = 300 + min(1, c.lt / 2.2) * 220 if c.lt < 2.2 else 520
    return K(dict(x=x, y=520, z=1.15), [(c.L(1), dict(x=520, y=560, z=1.45), 0.8)]).at(c.lt)


# ---------------------------------------------------------------- 6. crabe
def crab_sc(c):
    t, lt = c.t, c.lt
    g = island_bg(c)
    pinch = 1.9
    L1, L2 = c.L(1), c.L(2)
    if lt < pinch:
        cx_ = lerp(760, 470, ease(lt / 1.4))
        P = dict(NOE_BASE, x=420, y=676, mood="sad", **pose("sit"), laS=20, raS=40, raE=40, hold_r="phone")
        if lt > 1.4:
            P["look"] = 1; P["lookY"] = 3; P["mood"] = "question"
        noe_at(c, P)
        crab(g, cx_, 716, t, 1.2, walk=1 if lt < 1.4 else 0, look=-1)
    elif lt < L1 - 0.2:
        b = lt - pinch
        hop = abs(math.sin(b * 9)) * 60
        P = dict(NOE_BASE, x=420 + math.sin(b * 4) * 40, y=626 - hop, mood="panic", **pose("foot"))
        P["lean"] = math.sin(b * 4) * 8
        noe_at(c, P)
        fp = P.get("_foot_l", (400, 640))
        crab(g, fp[0] - 6, fp[1] + 34, t, 1.0, snap=1)
    else:
        b = lt - (L1 - 0.2)
        keys = [(0, dict(**pose("idle"), mood="angry", look=1, lookY=3), 0.25),
                (c.L(1) - (L1 - 0.2) + 0.1, dict(**pose("point"), mood="normal"), 0.25),
                (L2 - (L1 - 0.2), dict(**pose("hips"), mood="angry"), 0.3)]
        P = K(dict(NOE_BASE, x=400, y=626), keys).at(b)
        P["lean"] = 6
        noe_at(c, P)
        fall_ = min(1, b / 0.4)
        crab(g, 520, lerp(640, 716, fall_ ** 2), t, 1.2, wave=1 if lt > L2 + 0.5 else 0, look=-1)
    foreground(c)


def crab_cam(c):
    return K(dict(x=500, y=560, z=1.35), [(1.9, dict(z=1.2, y=520, x=450), 0.1), (c.L(1) - 0.2, dict(z=1.35, x=460, y=560), 0.3)]).at(c.lt)


# ---------------------------------------------------------------- 7. c'est toi qui décides
def explain_sc(c):
    t, lt = c.t, c.lt
    g = island_bg(c)
    P = K(dict(NOE_BASE, x=450, y=626, **pose("point"), mood="smug"),
          [(c.L(1), dict(**pose("shrug"), mood="normal"), 0.3), (c.L(1, 1.6), dict(mood="gulp", **pose("idle")), 0.3)]).at(lt)
    noe_at(c, P)
    crab(g, 580, 716, t, 1.1, look=-1)
    foreground(c)


def explain_cam(c):
    return K(dict(x=450, y=540, z=1.1), [(0.3, dict(z=1.6, y=470), 1.2), (c.L(1), dict(z=1.15, y=530), 0.6)]).at(c.lt)


# ---------------------------------------------------------------- 8. le choix
def shelter_pile(cv, x, y, t):
    for i in range(5):
        cub(cv, (x - 50 + i * 4, y - i * 12), 0.08 * (i % 2 * 2 - 1), (0, -10, 100, 0), 12, (130, 86, 50), OUT, 1.5)
    for i in range(4):
        cv.poly([(x - 40 + i * 26, y - 62), (x - 20 + i * 26, y - 92), (x + i * 26, y - 62)], (60, 150, 80))


def forest_edge(cv, x, y, t):
    for i, (ox, sc) in enumerate(((0, 1.3), (90, 1.1), (170, 1.4), (60, 0.9))):
        palm(cv, x + ox, y + 10, t + i, sc)
    for bx in (-20, 80, 180):
        bush(cv, x + bx, y + 20, t, 0.9)
    cv.poly([(x + 40, y + 70), (x + 90, y + 70), (x + 70, y + 10), (x + 60, y + 10)], (200, 170, 110))


def choice_sc(c):
    t, lt = c.t, c.lt
    g = island_bg(c, night=min(0.55, lt * 0.06))
    shelter_pile(g, 200, 700, t)
    forest_edge(g, 640, 640, t)
    L0, L1 = c.L(0), c.L(1)
    keys = [(0, dict(**pose("idle"), mood="question"), 0.2),
            (L0 + 1.2, dict(laS=105, laE=-5, look=-1.5, turn=-0.5, mood="normal"), 0.3),
            (L1, dict(laS=12, laE=8, raS=105, raE=-5, look=1.5, turn=0.5), 0.3),
            (L1 + 2.2, dict(**pose("shrug"), look=0, turn=0, mood="question"), 0.3)]
    P = K(dict(NOE_BASE, x=430, y=626), keys).at(lt)
    noe_at(c, P)
    crab(g, 540, 716, t, 1.1, look=-1)
    foreground(c)


def choice_overlay(c, img, d):
    a = c.lt - (c.L(0) + 1.2)
    if a > 0:
        tag(img, "A : Abri", YEL, 140, 360, a)
    b = c.lt - (c.L(1) + 0.4)
    if b > 0:
        tag(img, "B : Forêt", YEL, 410, 360, b)


def choice_cam(c):
    return K(dict(x=430, y=540, z=1.05), [(c.L(0, 1.2), dict(x=330, z=1.25), 0.8), (c.L(1), dict(x=560, z=1.25), 0.8),
                                           (c.L(1, 2.2), dict(x=430, z=1.05), 0.6)]).at(c.lt)


# ---------------------------------------------------------------- 9. fin
def end_sc(c):
    t, lt = c.t, c.lt
    g = island_bg(c, night=0.6)
    shelter_pile(g, 200, 700, t)
    forest_edge(g, 640, 640, t)
    P = dict(NOE_BASE, x=430, y=626, mood="gulp", **pose("idle"))
    noe_at(c, P)
    crab(g, 600, 716, t, 1.1, wave=1, look=-1)
    foreground(c)
    ov = Image.new("RGBA", (W, H), (10, 4, 24, 140))
    c.img.paste(ov, (0, 0), ov)


def end_overlay(c, img, d):
    lt = c.lt
    title(img, "Cette nuit il fait quoi ?", "A ou B ?", lt, 170)
    a = lt - 0.4
    if a > 0:
        lay = Image.new("RGBA", (440, 60), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); ld.fontmode = "1"
        ld.rounded_rectangle([0, 0, 439, 59], 28, fill=WHITE, outline=ORA, width=4)
        ld.ellipse([12, 12, 47, 47], fill=ORA); ld.rectangle([22, 23, 25, 30], fill=OUT); ld.rectangle([34, 23, 37, 30], fill=OUT)
        ld.text((60, 14), "A OU B EN COMMENTAIRE", font=F("hud", 24), fill=ORA)
        paste_pop(img, lay, W / 2, 330, a)
        tag(img, "A : abri sur la plage", YEL, W / 2, 520, a - 0.3)
        tag(img, "B : explorer la forêt", CYAN, W / 2, 570, a - 0.45)
    n = 5 - int(lt - c.L(1)) if lt >= c.L(1) else 0
    if n > 0:
        d.rectangle([W / 2 - 36, 390, W / 2 + 36, 462], fill=RED, outline=OUT, width=3)
        lab = str(n)
        d.text((W / 2 - d.textlength(lab, font=F("title", 32)) / 2, 410), lab, font=F("title", 32), fill=WHITE)


EP = {
    "jour": 1, "life": 100,
    "accroche": "Il partait à Ibiza… il a fini avec un crabe",
    "scenes": [
        {"anim": cabin, "cam_fn": cabin_cam, "pre": 0.4, "post": 1.2,
         "lines": [{"who": "narr", "file": "/home/claude/noe3/vox/narr_01.wav", "say": "Voici Noé. Vingt ans, zéro expérience de survie… et direction *Ibiza*."},
                   {"who": "noe", "file": "/home/claude/noe3/vox/noe_01.wav", "say": "J'avais réservé Ibiza. Formule *tout compris*.", "gap": 0.8},
                   {"who": "noe", "file": "/home/claude/noe3/vox/panic_01.wav", "say": "Qu'est-ce qui se passe ?! Non, non, non, *NON* !"}],
         "events": [{"do": "title", "l1": "Jour 1", "l2": "Le crash", "line": 1, "dt": 0.2, "dur": 2.0},
                                        {"do": "shake", "amp": 7, "len": 4, "line": 2, "dt": -0.5},
                    {"do": "big", "text": "ALERTE", "col": "red", "size": 32, "y": 560, "line": 2, "dt": -0.4, "dur": 1.6}]},
        {"anim": fall, "min": 4.6, "boom": 4.3,
         "lines": [{"who": "narr", "file": "/home/claude/noe3/vox/narr_02.wav", "say": "Le problème ? Son avion n'est *jamais arrivé*.", "at": 0.2},
                   {"who": "noe", "file": "/home/claude/noe3/vox/panic_02.wav", "say": "AAAAAAAH !", "at": 3.0},
                   {"who": "noe", "file": "/home/claude/noe3/vox/noe_02.wav", "say": "Apparemment, le *crash* aussi était compris.", "at": 6.0}],
         "events": [{"do": "shake", "amp": 18, "len": 1.2, "t": 4.3}, {"do": "life", "to": 60, "t": 4.3},
                    {"do": "title", "l2": "Plouf !", "t": 4.35, "dur": 1.3, "y": 330}]},
        {"anim": swim, "cam_fn": swim_cam, "pre": 0.0,
         "lie": 2.4,
         "lines": [{"who": "noe", "file": "/home/claude/noe3/vox/panic_03.wav", "say": "J'suis… j'suis *vivant* ?", "at": 3.6},
                   {"who": "noe", "file": "/home/claude/noe3/vox/noe_03.wav", "say": "Bon. Point positif : j'ai la *plage* pour moi tout seul.", "gap": 0.6}],
         "events": [{"do": "tag", "text": "Lieu : île déserte", "col": "cyan", "line": 1, "dt": -0.3, "y": 140, "dur": 3}]},
        {"anim": radio_sc, "cam_fn": radio_cam, "pre": 1.4,
         "lines": [{"who": "noe", "file": "/home/claude/noe3/vox/noe_04.wav", "say": "Allô ? Ici Noé ! Je suis *coincé* sur une île !"},
                   {"who": "radio", "file": "/home/claude/noe3/vox/radio_01.wav", "say": "Bien reçu. Les secours arrivent dans… trente jours.", "sub": "Bien reçu. Les secours arrivent dans… *30 jours.*"},
                   {"who": "noe", "file": "/home/claude/noe3/vox/noe_05.wav", "say": "TRENTE JOURS ?!"}],
         "events": [{"do": "sfx", "sfx": "whoosh", "t": 0.3}, {"do": "slot", "item": "radio", "t": 1.2},
                    {"do": "tag", "text": "Radio trouvée", "col": "green", "ok": True, "t": 1.2, "y": 140, "dur": 2.2},
                    {"do": "sfx", "sfx": "sting", "line": 2, "dt": -0.4}, {"do": "shake", "amp": 10, "line": 2},
                    {"do": "title", "l2": "30 jours ?!", "line": 2, "y": 190}]},
        {"anim": wifi_sc, "cam_fn": wifi_cam, "pre": 0.3,
         "lines": [{"who": "noe", "file": "/home/claude/noe3/vox/noe_06.wav", "say": "Trente jours. Seul. Sans *wifi*."},
                   {"who": "noe", "file": "/home/claude/noe3/vox/noe_07.wav", "say": "Même mon ex répondait plus vite.", "gap": 0.2}],
         "events": [{"do": "wifi", "line": 0, "dt": 1.2, "sfx": "hit", "dur": 4},
                    {"do": "tag", "text": "Réseau : 0 barre", "col": "red", "line": 0, "dt": 1.2, "y": 140, "dur": 4},
                    {"do": "sfx", "sfx": "laugh", "line": 1, "dt": 1.6}]},
        {"anim": crab_sc, "cam_fn": crab_cam,
         "lines": [{"who": "pince", "say": "clac clac", "sub": "*clac clac*", "at": 1.5},
                   {"who": "noe", "file": "/home/claude/noe3/vox/noe_08.wav", "say": "Toi, t'es *Pince*. Mon nouveau coloc.", "at": 3.9},
                   {"who": "noe", "file": "/home/claude/noe3/vox/noe_09.wav", "say": "Et tu paies pas de loyer, évidemment."}],
         "events": [{"do": "sfx", "sfx": "clac", "t": 1.9}, {"do": "big", "text": "AÏE !", "t": 1.9, "dur": 1.2, "y": 330, "sfx": "hit"},
                    {"do": "shake", "amp": 8, "t": 1.9}, {"do": "life", "to": 45, "t": 1.9},
                    {"do": "slot", "item": "pince", "line": 1, "dt": 0.6},
                    {"do": "tag", "text": "Nouvel allié : Pince", "col": "yellow", "line": 1, "dt": 0.6, "y": 140, "dur": 3}]},
        {"anim": explain_sc, "cam_fn": explain_cam,
         "lines": [{"who": "narr", "file": "/home/claude/noe3/vox/narr_03.wav", "say": "Pendant trente jours, c'est *vous* qui décidez de ce que fait Noé. Chaque choix peut le sauver… ou le perdre."},
                   {"who": "noe", "file": "/home/claude/noe3/vox/noe_11.wav", "say": "Un bon choix, je survis. Un mauvais… *game over*."}],
         "events": [{"do": "title", "l1": "Ma vie", "l2": "Tes choix", "line": 0, "dt": 1.0, "dur": 3.2}]},
        {"anim": choice_sc, "overlay": choice_overlay, "cam_fn": choice_cam,
         "lines": [{"who": "noe", "file": "/home/claude/noe3/vox/noe_12.wav", "say": "La nuit tombe. Je construis un *abri* ici sur la plage…"},
                   {"who": "noe", "file": "/home/claude/noe3/vox/noe_13.wav", "say": "ou je pars dans la *forêt* chercher de l'eau ?"}],
         "post": 0.6,
         "events": [{"do": "sfx", "sfx": "go", "line": 0, "dt": 1.6}, {"do": "sfx", "sfx": "go", "line": 1, "dt": 0.6}]},
        {"anim": end_sc, "overlay": end_overlay, "cam_fn": lambda c: dict(x=450, y=540, z=1.15), "pre": 0.8, "post": 1.6,
         "lines": [{"who": "noe", "file": "/home/claude/noe3/vox/noe_14.wav", "say": "Choisis bien… ma vie dépend de *toi*."},
                   {"who": "narr", "file": "/home/claude/noe3/vox/narr_04.wav", "say": "Abri sur la plage, ou exploration de la forêt ? *Votez en commentaire.* Le choix le plus voté décidera de la suite.", "gap": 0.3}],
         "events": [{"do": "sfx", "sfx": "gulp", "line": 0, "dt": 2.4}] + [{"do": "sfx", "sfx": "tick", "line": 1, "dt": k * 1.0} for k in range(5)]},
    ]}

def _sc(ep, name):
    return [s_ for s_ in ep["scenes"] if s_["anim"].__name__ == name][0]


def beds(ep):
    V = VOX
    cab, fal, swi = _sc(ep, "cabin"), _sc(ep, "fall"), _sc(ep, "swim")
    a0 = cab["_lines"][1]["_e"] + 0.25
    boom = fal["_start"] + fal["boom"]
    cut = swi["_start"] + 2.6
    end = ep["scenes"][-1]["_end"]
    return [
        dict(file=V + "sfx_cabin.mp3", t0=0.0, t1=a0 + 0.3, vol=0.55, fin=0.5, fout=0.3),
        dict(file=V + "sfx_alarm.mp3", t0=a0, t1=fal["_start"] + 0.6, vol=0.8, fin=0.05, fout=0.5),
        dict(file=V + "sfx_engine.mp3", offset=2.0, t0=fal["_start"], t1=boom + 0.05, vol=0.9, fin=0.3, fout=0.05),
        dict(file=V + "sfx_crash.mp3", t0=boom - 0.05, t1=boom + 2.4, vol=1.1, fin=0.01, fout=1.3),
        dict(file=V + "sfx_underwater.mp3", t0=swi["_start"], t1=swi["_start"] + 3.2, vol=0.9, fin=0.2, fout=0.4),
        dict(file=V + "sfx_wave.mp3", offset=0.6, t0=cut - 0.4, t1=cut + 4.0, vol=0.9, fin=0.2, fout=1.0),
        dict(file=V + "sfx_beach.mp3", t0=cut, t1=end, vol=0.35, fin=1.5, fout=1.5),
    ]


def music_env(ep):
    cab, rad = _sc(ep, "cabin"), _sc(ep, "radio_sc")
    a0 = cab["_lines"][1]["_e"] + 0.25
    return [(0, 0.45), (a0 - 0.1, 0.45), (a0, 0.0), (rad["_start"], 0.0), (rad["_start"] + 2.0, 0.8), (1e4, 0.8)]


# chemins des voix relatifs au dépôt
for _sc in EP["scenes"]:
    for _ln in _sc.get("lines", []):
        if "file" in _ln:
            _ln["file"] = _ln["file"].replace("/home/claude/noe3/vox/", VOX)
EP["beds"] = beds
EP["music_env"] = music_env

if __name__ == "__main__":
    out = sys.argv[1]
    if "--frames" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")]
        total, ims = render(EP, out, only=[int(x * FPS) for x in ts])
        small = [im.resize((270, 480)) for _, im in ims]
        cols = min(10, len(small))
        rows = (len(small) + cols - 1) // cols
        sh = Image.new("RGB", (270 * cols, 480 * rows))
        for i, im in enumerate(small):
            sh.paste(im, ((i % cols) * 270, (i // cols) * 480))
        sh.save(out)
        print("total", round(total, 1))
    else:
        total, _ = render(EP, out)
        print(f"OK {out} ({total:.1f} s)")
