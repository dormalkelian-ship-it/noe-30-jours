"""Plans animés 2D (voxel) du Jour 1 de Papi Gérard. draw(shot, t, lt, mouth) -> image 1080x1920."""
import math, os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gerard import gerard, GERARD_BASE
from engine import Cv, cub, lrect, OUT, shade, W, H, rot

ease = lambda x: 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, x)))
lerp = lambda a, b, k: a + (b - a) * k


def salon(c, t):
    c.rect(-3000, -3000, 3000, 3000, (232, 206, 160))                       # mur
    for i in range(-40, 41):
        c.rect(i * 40 - 6, -3000, i * 40 + 6, 120, (220, 190, 140))          # papier peint rayé
    c.rect(-3000, 120, 3000, 3000, (150, 92, 58))                           # parquet
    for k in range(-40, 40):
        c.line([(k * 60, 120), (k * 60 - 70, 700)], shade((150, 92, 58), 0.85), 2)
    c.poly([(-260, 150), (260, 150), (330, 260), (-330, 260)], (150, 50, 50), OUT, 2)   # tapis
    # cadre photo de Monique
    c.rect(150, -260, 230, -160, (120, 70, 150), (110, 70, 40), 6)
    c.ell(175, -240, 205, -210, (244, 200, 170)); c.ell(170, -250, 210, -228, (200, 200, 210))
    # canapé creusé
    cub(c, (0, 110), 0, (-170, -70, 170, 0), 40, (110, 120, 80))
    cub(c, (0, 40), 0, (-170, -110, 170, 0), 30, (100, 110, 72))
    for sx in (-185, 185):
        cub(c, (sx, 110), 0, (-22, -95, 22, 0), 40, (100, 110, 72))
    c.ell(-60, 52, 60, 70, (80, 86, 56))                                       # le creux
    # télé
    cub(c, (-330, 120), 0, (-70, -70, 70, 0), 40, (130, 80, 45))
    cub(c, (-330, 50), 0, (-62, -90, 62, 0), 34, (40, 40, 44))
    flick = 0.85 + 0.15 * math.sin(t * 23)
    c.rect(-382, -30, -278, 30, (int(90 * flick), int(170 * flick), int(210 * flick)))
    # lampe
    c.rect(318, -120, 326, 120, (120, 120, 125))
    c.poly([(290, -170), (354, -170), (370, -110), (274, -110)], (250, 220, 150), OUT, 2)


def porte(c, t, door_k=0.0):
    c.rect(-3000, -3000, 3000, 3000, (232, 206, 160))
    for i in range(-40, 41):
        c.rect(i * 40 - 6, -3000, i * 40 + 6, 120, (220, 190, 140))
    c.rect(-3000, 120, 3000, 3000, (150, 92, 58))
    c.rect(-90, -230, 130, 120, (170, 215, 255))                              # dehors
    c.rect(-90, 60, 130, 120, (110, 170, 90))
    w = lerp(-150, 0, door_k)                                                  # battant qui se referme
    c.poly([(-90, -230), (-90 + 220 - abs(w) * 1.4, -230 + abs(w) * 0.2), (-90 + 220 - abs(w) * 1.4, 120 - abs(w) * 0.2), (-90, 120)],
           (160, 105, 60), OUT, 3)
    c.rect(-100, -245, 140, -230, (120, 76, 40))


def monique(c, x, y, t, s=1.2, mouth=0.0, walk=0.0, suitcase=True):
    sk, dress, hair = (244, 200, 170), (120, 70, 150), (205, 205, 215)
    st = math.sin(t * 7) * walk
    for side, ph in ((-1, st), (1, -st)):
        cub(c, (x + side * 10 * s, y), ph * 0.3, (-8 * s, 0, 8 * s, 40 * s), 10 * s, sk)
        cub(c, (x + side * 10 * s + ph * 6, y + 40 * s), 0, (-10 * s, 0, 10 * s, 7 * s), 12 * s, (30, 26, 34))
    cub(c, (x, y + 4 * s), 0, (-30 * s, -34 * s, 30 * s, 0), 20 * s, dress)           # jupe
    cub(c, (x, y - 30 * s), 0, (-26 * s, -40 * s, 26 * s, 0), 18 * s, dress)
    for k in range(7):
        a = -0.9 + k * 0.3
        c.ell(x + math.sin(a) * 16 * s - 3 * s, y - 70 * s + abs(math.sin(a)) * 4 * s, x + math.sin(a) * 16 * s + 3 * s, y - 64 * s + abs(math.sin(a)) * 4 * s, (250, 245, 235), OUT, 1)
    if suitcase:
        cub(c, (x + 40 * s, y + 10 * s), 0, (-14 * s, -34 * s, 14 * s, 0), 24 * s, (190, 60, 50))
        c.rect(x + 34 * s, y - 30 * s, x + 46 * s, y - 24 * s, (60, 30, 30))
    cub(c, (x + 30 * s, y - 66 * s), 0.15, (-7 * s, 0, 7 * s, 36 * s), 9 * s, dress)
    cub(c, (x - 30 * s, y - 66 * s), -0.15, (-7 * s, 0, 7 * s, 36 * s), 9 * s, dress)
    MH = cub(c, (x, y - 70 * s), 0, (-28 * s, -52 * s, 28 * s, 0), 20 * s, sk)
    lrect(c, MH, -30 * s, -58 * s, 30 * s, -40 * s, hair)
    c.ell(x - 14 * s, y - 140 * s, x + 14 * s, y - 112 * s, hair, OUT, 2)          # chignon
    for ex in (-14, 6):
        lrect(c, MH, ex * s, -32 * s, (ex + 8) * s, -24 * s, OUT)
        c.line([(x + ex * s, y - 108 * s - (2 if ex < 0 else 0) * s), (x + (ex + 10) * s, y - 106 * s + (2 if ex < 0 else 0) * s)], (150, 150, 160), 3 * s)
    o = 2 + 9 * mouth
    lrect(c, MH, -8 * s, -14 * s, 8 * s, (-14 + o * 0.6) * s, (190, 50, 70), OUT)


def phone_prop(c, x, y, s=1.0, ang=0.0):
    cub(c, (x, y), ang, (-12 * s, -40 * s, 12 * s, 2 * s), 5 * s, (30, 30, 40))
    c.rect(x - 9 * s, y - 37 * s, x + 9 * s, y - 2 * s, (120, 220, 255))


def draw(shot, t, lt, mouth, seg):
    img = Image.new("RGB", (W, H))
    P = dict(GERARD_BASE); P.update(y=58, cane=False)
    lt_s = t - seg["t0"]
    talk = mouth
    cam = dict(ox=0, oy=-20, z=1.9)
    bg = "salon"
    if shot == "s1_dos":            # gros plan : il force, rouge, il souffle (on ne voit pas quoi)
        k = math.sin(lt_s * 9)
        P.update(mood="angry", red=1, sweat=1, squash=1.0 + 0.03 * k, bob=2 * abs(k),
                 laS=8 + 10 * k, laE=-30 - 15 * k, raS=8 - 10 * k, raE=-30 + 15 * k, head=4 * k, lean=4)
        cam = dict(ox=0, oy=-60 + 4 * k, z=3.6 + 0.4 * lt)
    elif shot == "s2_bouton":       # révélation : pantalon ouvert, bouton qui saute
        jump = max(0, math.sin(min(lt_s, 0.5) * math.pi / 0.5)) * 18
        P.update(mood="shock", pants_open=1, bob=jump, laS=60, laE=40, raS=60, raE=40, squash=1.0 - 0.06 * (jump > 0))
        cam = dict(ox=0, oy=-10, z=2.1 - 0.2 * lt)
    elif shot == "s3_salon":        # il traverse le salon tristement, tête basse
        x = lerp(260, -10, ease(lt * 1.3))
        walking = lt < 0.75
        ph = lt_s * 5
        sp = math.sin(ph)
        P.update(x=x, mood="sad", lookY=3, head=7, lean=6,
                 llift=max(0, sp) * walking * 0.8, rlift=max(0, -sp) * walking * 0.8,
                 bob=(1 - abs(math.cos(ph))) * 3 * walking, laS=6, laE=-10, raS=6, raE=-10)
        cam = dict(ox=x * 0.4, oy=-40, z=1.35)
    elif shot == "s4_monique":
        bg = "porte"
        cam = dict(ox=-80, oy=-40, z=1.3 + 0.1 * lt)
    elif shot == "s5_tel":
        P.update(mood="sad", hold_r="phone", raS=95 + 4 * math.sin(lt_s * 2), raE=70, lookY=2, look=1, head=5 + 2 * math.sin(lt_s * 1.3))
        if lt > 0.75:
            P.update(head=10, lookY=4)
        cam = dict(ox=10, oy=-70, z=2.6 + 0.3 * lt)
    elif shot == "s6_larme":
        P.update(mood="sad", tears=1, hold_r="phone", raS=95, raE=70, head=6 + 3 * math.sin(lt_s * 6), lookY=3)
        cam = dict(ox=0, oy=-95, z=3.4 + 0.4 * lt)
    elif shot == "s7_decide":       # il remonte ses lunettes, serre le poing, se redresse
        up = ease((lt_s - 0.3) / 0.5)
        fist = ease((lt_s - 2.6) / 0.4)
        P.update(mood="angry", lean=lerp(8, -2, up), head=lerp(8, -4, up),
                 laS=lerp(10, 150, up) if lt_s < 1.6 else lerp(150, 20, ease((lt_s - 1.6) / 0.4)),
                 laE=lerp(-10, -150, up) if lt_s < 1.6 else -20,
                 raS=lerp(10, 160, fist), raE=lerp(-10, 10, fist), bob=6 * fist * abs(math.sin(lt_s * 8)))
        cam = dict(ox=0, oy=lerp(-40, -60, up), z=lerp(1.8, 2.5, lt))
    elif shot == "s8_selfie":       # se filme mal : trop près, caméra qui tremble
        wob = math.sin(lt_s * 3.1) * 8
        P.update(mood="question", hold_r="phone", raS=150, raE=-20, head=-8 + 4 * math.sin(lt_s * 2), lookY=-3, look=math.sin(lt_s * 1.7))
        cam = dict(ox=wob, oy=-120 + math.cos(lt_s * 2.3) * 6, z=5.2 + 0.8 * math.sin(lt_s * 0.7))
    elif shot == "s9_timide":       # timide : se dandine, rougit, joue avec ses doigts
        sway = math.sin(lt_s * 2.2)
        P.update(mood="happy" if talk < 0.05 and (lt_s % 4) > 3 else "normal", shy=1.0, lean=4 * sway, head=8 + 3 * sway,
                 lookY=2, look=-0.5, laS=12 + 6 * math.sin(lt_s * 6), laE=-70, raS=12 - 6 * math.sin(lt_s * 6), raE=-70)
        cam = dict(ox=0, oy=-55, z=lerp(2.4, 2.9, lt))
    c = Cv(img, cam["ox"], cam["oy"], cam["z"])
    if bg == "salon":
        salon(c, t)
    if shot == "s4_monique":
        door_k = ease((lt_s - (seg["t1"] - seg["t0"] - 0.9)) / 0.35)
        porte(c, t, door_k if lt_s > (seg["t1"] - seg["t0"] - 0.9) else 0.0)
        out = ease((lt_s - 3.6) / 1.4)
        if door_k < 0.6:
            monique(c, lerp(-10, 60, out), 120 - 50, t, 1.25, mouth, walk=out * (out < 1))
        P.update(x=-230, mood="shock" if lt_s > 1.0 else "sad", laS=40 + 20 * math.sin(lt_s * 3), laE=30, raS=10, raE=-10, head=-3)
        gerard(c, P, t, 0.0)
        c.z = c.z  # noqa
    else:
        gerard(c, P, t, talk)
    if shot == "s2_bouton":         # le bouton qui vole et ricoche
        bt = lt_s
        bx, by = 20 + bt * 420, 40 - (bt * 520 - bt * bt * 900)
        c.ell(bx - 6, by - 6, bx + 6, by + 6, (40, 30, 30), OUT, 2)
    return img.resize((1080, 1920), Image.NEAREST)
