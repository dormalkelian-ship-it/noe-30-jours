"""Papi Gérard, 78 ans : personnage voxel (style blocs) réutilisant le moteur de Noé."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "moteur", "noe3"))
from engine import cub, lrect, rot, shade, OUT, WHITE, RED

SKIN = (246, 196, 162)
WHITEHAIR = (236, 236, 240)
CARDI = (150, 96, 58)        # gilet marron
SHIRTG = (226, 222, 205)     # chemise crème
PANTS = (92, 88, 84)         # pantalon gris
SHOEG = (60, 40, 30)
BERET = (40, 44, 70)         # béret bleu nuit
FRAME = (90, 50, 30)         # monture écaille
LENS = (200, 235, 255)
MR = (120, 40, 50)

GERARD_BASE = dict(x=0, y=0, s=1.25, lean=5, head=0, turn=0, look=0, lookY=0, squash=1.0,
                   laS=12, laE=8, raS=12, raE=8, llH=4, llK=0, rlH=4, rlK=0, blink=0,
                   mood="normal", hold_r=None, hold_l=None, cane=True, beret=True)


def gprop(cv, name, p, t, s):
    x, y = p
    if name == "phone":
        cub(cv, (x, y), 0, (-9 * s, -30 * s, 9 * s, 2 * s), 4 * s, (30, 30, 40))
        cv.rect(x - 7 * s, y - 28 * s, x + 7 * s, y - 2 * s, (90, 230, 255))
        cv.rect(x - 4 * s, y - 20 * s, x + 4 * s, y - 12 * s, (255, 80, 120))
    elif name == "baguette":
        cub(cv, (x, y), -0.5, (-4 * s, -40 * s, 4 * s, 30 * s), 6 * s, (226, 168, 92))
    elif name == "mug":
        cub(cv, (x, y), 0, (-8 * s, -16 * s, 8 * s, 2 * s), 8 * s, (240, 240, 240))


def gerard(cv, P, t, mouth=0.0):
    s = P["s"]
    x, y = P["x"], P["y"] - P.get("bob", 0) * s
    talk = mouth > 0.04
    breathe = math.sin(t * 1.8) * 1.0 * s + (math.sin(t * 13) * 1.3 * s if talk else 0)
    lean = math.radians(P["lean"])
    sq = P["squash"]
    mood = P["mood"]
    sgn = lambda side: 1 if side == "l" else -1

    def leg(side):
        hx = x + (-11 if side == "l" else 11) * s
        h = math.radians(P[side + "lH"]) * sgn(side)
        kn = math.radians(P[side + "lK"]) * sgn(side)
        lift = P.get(side + "lift", 0)
        th = 28 * s * sq * (1 - 0.55 * lift)
        M = cub(cv, (hx, y), h, (-10 * s, 0, 10 * s, th), 14 * s, PANTS)
        kp = M(0, th - 2 * s)
        M2 = cub(cv, kp, h + kn, (-9 * s, 0, 9 * s, 26 * s * sq), 13 * s, PANTS)
        fp = M2(0, 24 * s * sq)
        cub(cv, fp, h + kn, (-12 * s + (-4 * s if side == "l" else 0), 0, 12 * s + (0 if side == "l" else 4 * s), 9 * s), 14 * s, SHOEG)

    MT = lambda lx, ly: (x + rot(lx, ly, lean)[0], y + rot(lx, ly, lean)[1])

    def arm(side):
        sh = 33 if side == "r" else -33
        S = MT(sh * s, -50 * s * sq + breathe)
        a = math.radians(P[side + "aS"]) * sgn(side) + lean
        e = math.radians(P[side + "aE"]) * sgn(side)
        M = cub(cv, S, a, (-8 * s, -2 * s, 8 * s, 28 * s), 10 * s, CARDI)
        ep = M(0, 26 * s)
        M2 = cub(cv, ep, a + e, (-7 * s, 0, 7 * s, 22 * s), 9 * s, CARDI)
        lrect(cv, M2, -7 * s, 16 * s, 7 * s, 22 * s, shade(CARDI, 0.8))
        hp = M2(0, 24 * s)
        cub(cv, hp, a + e, (-6 * s, 0, 6 * s, 9 * s), 8 * s, SKIN)
        hp = M2(0, 28 * s)
        it = P.get("hold_" + side)
        if it:
            gprop(cv, it, hp, t, s)
        P["_hand_" + side] = hp

    # canne (derrière, main droite écran)
    if P.get("cane") and not P.get("hold_r"):
        cx = x + 50 * s
        cv.rect(cx - 3 * s, y - 20 * s, cx + 3 * s, y + 56 * s, (110, 70, 40), OUT, 2)
        cv.rect(cx - 3 * s, y - 26 * s, cx + 16 * s, y - 20 * s, (110, 70, 40), OUT, 2)
    leg("r"); leg("l")
    arm("r")
    MTo = cub(cv, (x, y + 2 * s), lean, (-32 * s, -60 * s * sq + breathe, 32 * s, 0), 20 * s, CARDI)
    # chemise + boutons du gilet
    lrect(cv, MTo, -8 * s, -60 * s * sq + breathe, 8 * s, -4 * s, SHIRTG)
    for k in range(4):
        by_ = -50 * s + k * 12 * s + breathe
        lrect(cv, MTo, 10 * s, by_, 15 * s, by_ + 5 * s, (60, 36, 20))
    lrect(cv, MTo, -32 * s, -6 * s, 32 * s, 0, shade(CARDI, 0.75))
    neck = MTo(0, -60 * s * sq + breathe)

    # tête (cube, façon blocs)
    ha = lean * 0.5 + math.radians(P["head"]) + math.sin(t * 1.5) * 0.02 + (math.sin(t * 8) * 0.03 if talk else 0)
    HW, HH = 42 * s, 70 * s
    MH = cub(cv, neck, ha, (-HW, -HH, HW, 0), 26 * s, SKIN)
    tr = P["turn"] * 9 * s
    # cheveux blancs sur les côtés (crâne dégarni sous le béret)
    lrect(cv, MH, -HW, -HH + 22 * s, -HW + 8 * s, -HH + 46 * s, WHITEHAIR)
    lrect(cv, MH, HW - 8 * s, -HH + 22 * s, HW, -HH + 46 * s, WHITEHAIR)
    # rides du front
    for k in range(2):
        cv.line([MH(-14 * s + tr, -HH + 22 * s + k * 5 * s), MH(14 * s + tr, -HH + 22 * s + k * 5 * s)], shade(SKIN, 0.82), 1.5 * s)
    # béret
    if P.get("beret", True):
        MB = cub(cv, MH(0, -HH + 6 * s), ha - 0.08, (-HW - 6 * s, -12 * s, HW + 4 * s, 6 * s), 30 * s, BERET)
        cub(cv, MB(4 * s, -12 * s), ha, (-3 * s, -7 * s, 3 * s, 0), 4 * s, BERET)
    # yeux derrière grosses lunettes
    eyeY = -HH + 36 * s + P["lookY"] * 2 * s
    lk = P["look"] * 3 * s + tr * 0.4
    blink = ((t % 3.8) < 0.12) or P["blink"] > 0.5
    big = mood in ("shock", "panic")
    for ex in (-26 * s + tr, 4 * s + tr):
        lrect(cv, MH, ex, eyeY - 7 * s, ex + 22 * s, eyeY + 13 * s, LENS, FRAME)
        cv.line([MH(ex, eyeY - 7 * s), MH(ex + 22 * s, eyeY - 7 * s), MH(ex + 22 * s, eyeY + 13 * s),
                 MH(ex, eyeY + 13 * s), MH(ex, eyeY - 7 * s)], FRAME, 3.5 * s)
        cx_ = ex + 6 * s
        if big:
            lrect(cv, MH, cx_ - 2 * s, eyeY - 4 * s, cx_ + 12 * s, eyeY + 10 * s, WHITE, OUT)
            lrect(cv, MH, cx_ + 3 * s + lk * 0.4, eyeY, cx_ + 8 * s + lk * 0.4, eyeY + 5 * s, OUT)
        elif mood == "happy" and not blink:
            cv.line([MH(cx_, eyeY + 5 * s), MH(cx_ + 5 * s, eyeY), MH(cx_ + 10 * s, eyeY + 5 * s)], OUT, 2.5 * s)
        elif blink:
            lrect(cv, MH, cx_, eyeY + 3 * s, cx_ + 10 * s, eyeY + 5 * s, OUT)
        else:
            lrect(cv, MH, cx_ + 2 * s + lk, eyeY - 1 * s, cx_ + 9 * s + lk, eyeY + 8 * s, OUT)
            lrect(cv, MH, cx_ + 3 * s + lk, eyeY, cx_ + 5 * s + lk, eyeY + 2 * s, WHITE)
        # gros sourcils blancs
        by = eyeY - 13 * s + {"shock": -5, "panic": -5, "question": -3, "happy": -2}.get(mood, 0) * s
        tilt = {"angry": 3, "sad": -3}.get(mood, 0) * s * (1 if ex < 0 else -1)
        cv.line([MH(ex + 1 * s, by - tilt), MH(ex + 21 * s, by + tilt)], WHITEHAIR, 5 * s)
    lrect(cv, MH, -4 * s + tr, eyeY, 4 * s + tr, eyeY + 3 * s, FRAME)
    # gros nez
    cub(cv, MH(0 + tr, eyeY + 16 * s), ha, (-6 * s, -4 * s, 6 * s, 6 * s), 8 * s, shade(SKIN, 0.95))
    lrect(cv, MH, -HW + 6 * s + tr, -HH + 54 * s, -HW + 14 * s + tr, -HH + 58 * s, (240, 140, 140))
    lrect(cv, MH, HW - 14 * s + tr, -HH + 54 * s, HW - 6 * s + tr, -HH + 58 * s, (240, 140, 140))
    # bouche (sous la moustache)
    mx, my = -8 * s + tr, -HH + 60 * s
    if talk:
        o = (2 + mouth * 10) * s
        lrect(cv, MH, mx - 1 * s, my, mx + 17 * s, my + o, MR, OUT)
    elif big:
        lrect(cv, MH, mx + 2 * s, my - 1 * s, mx + 14 * s, my + 9 * s, MR, OUT)
    elif mood in ("sad", "tired"):
        cv.line([MH(mx, my + 5 * s), MH(mx + 8 * s, my + 2 * s), MH(mx + 16 * s, my + 5 * s)], MR, 2.5 * s)
    else:
        cv.line([MH(mx, my + 1 * s), MH(mx + 8 * s, my + 4 * s), MH(mx + 16 * s, my + 1 * s)], MR, 2.5 * s)
    # moustache blanche (bouge quand il parle)
    mw = math.sin(t * 13) * 1.5 * s if talk else 0
    lrect(cv, MH, -20 * s + tr, -HH + 50 * s + mw, 20 * s + tr, -HH + 59 * s + mw, WHITEHAIR, OUT)
    lrect(cv, MH, -22 * s + tr, -HH + 55 * s + mw, -16 * s + tr, -HH + 61 * s + mw, WHITEHAIR, OUT)
    lrect(cv, MH, 16 * s + tr, -HH + 55 * s + mw, 22 * s + tr, -HH + 61 * s + mw, WHITEHAIR, OUT)
    arm("l")
    return MH
