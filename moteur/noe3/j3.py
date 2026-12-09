"""Jour 3 — La forêt. python3 j3.py sortie.mp4 [--frames t1,t2,...]
Vote du Jour 2 : B (la forêt), 1 vote (Leo.lr sur TikTok)."""
import math, os, random, sys
from PIL import Image, ImageDraw
from engine import *
from j1 import noe_at
from j2 import eyes, night_tint

HERE_ = os.path.dirname(os.path.abspath(__file__))
V3 = os.path.join(HERE_, "vox3") + "/"
LIB = os.path.join(HERE_, "..", "lib") + "/"


# ---------------------------------------------------------------- décor forêt
def forest_bg(c, dark=0.0, river=False, mud=False):
    t = c.t
    top = (int(lerp(60, 14, dark)), int(lerp(120, 30, dark)), int(lerp(90, 40, dark)))
    bot = (int(lerp(30, 8, dark)), int(lerp(70, 22, dark)), int(lerp(50, 26, dark)))
    gradient(c.img, top, bot, 0, H)
    far = c.cvp(0.3)
    for i in range(-3, 14):
        x = i * 90
        far.rect(x, 120, x + 26, 720, (int(lerp(40, 14, dark)), int(lerp(76, 30, dark)), int(lerp(56, 30, dark))))
        far.ell(x - 70, 60 + (i % 3) * 30, x + 96, 230 + (i % 2) * 40, (int(lerp(46, 18, dark)), int(lerp(100, 40, dark)), int(lerp(60, 34, dark))))
    mid = c.cvp(0.6)
    for i in range(-2, 9):
        x = i * 150 + 40
        mid.rect(x, 200, x + 40, 720, (int(lerp(86, 30, dark)), int(lerp(60, 24, dark)), int(lerp(40, 20, dark))), OUT, 2)
        mid.ell(x - 110, 80 + (i % 2) * 50, x + 150, 300 + (i % 3) * 30, (int(lerp(54, 20, dark)), int(lerp(128, 48, dark)), int(lerp(72, 36, dark))), OUT, 2)
        for k in range(3):   # lianes
            mid.line([(x + 20 + k * 12, 260), (x + 14 + k * 12 + math.sin(t * 1.3 + k + i) * 6, 420 + k * 30)], (60, 140, 70), 3)
    g = c.cvp(1.0)
    g.rect(-600, 690, 1600, 1200, (int(lerp(76, 30, dark)), int(lerp(58, 24, dark)), int(lerp(34, 18, dark))))
    for k in range(-6, 20):
        g.rect(k * 60, 700 + (k % 3) * 9, k * 60 + 24, 706 + (k % 3) * 9, (int(lerp(110, 40, dark)), int(lerp(150, 60, dark)), int(lerp(70, 30, dark))))
    if river:
        g.poly([(-600, 760), (1600, 730), (1600, 820), (-600, 850)], (60, 120, 200), OUT, 2)
        for k in range(14):
            xx = (k * 120 + t * 60) % 1400 - 300
            g.rect(xx, 780 + (k % 3) * 12, xx + 40, 783 + (k % 3) * 12, (170, 210, 255))
    if mud:
        g.ell(440, 700, 640, 740, (70, 48, 30), OUT, 2)
    # rayons de lumière
    if dark < 0.5:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for k in range(4):
            x0 = 80 + k * 140 + math.sin(t * 0.4 + k) * 20
            d.polygon([(x0, 0), (x0 + 50, 0), (x0 + 160, H), (x0 + 60, H)], fill=(255, 250, 200, 26))
        c.img.paste(lay, (0, 0), lay)
    return g


def fg_leaves(c, t):
    g = c.cvp(1.25)
    for i, x in enumerate((-60, 520, 610)):
        g.ell(x - 90, 780 + (i % 2) * 40, x + 110, 940, (30, 90, 46), OUT, 2)


def footprint(cv, x, y, s=1.0):
    cv.ell(x - 40 * s, y - 18 * s, x + 40 * s, y + 18 * s, (50, 34, 22), OUT, 2)
    for k in range(4):
        cv.ell(x - 44 * s + k * 26 * s, y - 40 * s, x - 26 * s + k * 26 * s, y - 22 * s, (50, 34, 22), OUT, 2)


def beast(cv, x, y, t, eye=0.0, s=1.0):
    """La bête endormie (silhouette sombre). eye = 0..1 : un œil jaune qui s'ouvre."""
    br = 1 + 0.04 * math.sin(t * 1.6)
    pts = []
    for k in range(24):
        a = math.pi + k / 23 * math.pi
        r = (150 + (14 if k % 2 else 0)) * s
        pts.append((x + math.cos(a) * r * 1.4, y + math.sin(a) * r * br))
    cv.poly(pts + [(x + 210 * s, y), (x - 210 * s, y)], (34, 28, 34), OUT, 3)
    cv.ell(x + 120 * s, y - 120 * s, x + 230 * s, y - 20 * s, (40, 32, 40), OUT, 3)      # tête
    cv.poly([(x + 200 * s, y - 40 * s), (x + 250 * s, y - 70 * s), (x + 214 * s, y - 24 * s)], (240, 236, 220), OUT, 2)  # défense
    ex, ey = x + 170 * s, y - 80 * s
    if eye > 0.05:
        cv.ell(ex - 14 * s, ey - 9 * s * eye, ex + 14 * s, ey + 9 * s * eye, (255, 230, 80), OUT, 2)
        cv.rect(ex - 2 * s, ey - 7 * s * eye, ex + 2 * s, ey + 7 * s * eye, OUT)
    else:
        cv.line([(ex - 14 * s, ey), (ex + 14 * s, ey)], (120, 110, 120), 3)
    if int(t * 0.8) % 2 == 0 and eye < 0.1:   # « Zzz »
        z = (t * 0.8) % 1
        cv.rect(x + 230 * s + z * 30, y - 170 * s - z * 50, x + 246 * s + z * 30, y - 166 * s - z * 50, (220, 220, 240))


def survival_bag(cv, x, y, s=1.0):
    cv.poly([(x - 40 * s, y), (x + 40 * s, y), (x + 34 * s, y - 50 * s), (x - 34 * s, y - 50 * s)], (240, 120, 40), OUT, 3)
    cv.rect(x - 14 * s, y - 30 * s, x + 14 * s, y - 12 * s, (255, 255, 255), OUT, 2)
    cv.rect(x - 3 * s, y - 28 * s, x + 3 * s, y - 14 * s, (230, 40, 50)); cv.rect(x - 11 * s, y - 24 * s, x + 11 * s, y - 18 * s, (230, 40, 50))


def water_jet(cv, x, y, t, k):
    for i in range(10):
        f = (t * 2 + i / 10) % 1
        cv.ell(x - 6 + math.sin(i) * 30 * f, y - 120 * k * math.sin(math.pi * f) - 6, x + 6 + math.sin(i) * 30 * f, y - 120 * k * math.sin(math.pi * f) + 6,
               (110, 180, 255), OUT, 1)


# ---------------------------------------------------------------- scènes
def s_hook(c):
    t, lt = c.t, c.lt
    reveal = c.L(0, 2.3)
    g = forest_bg(c, 0.25, mud=True)
    dig = math.sin(lt * 11)
    P = dict(NOE_BASE, x=400, y=676, **pose("sit"), mood="angry" if lt < reveal else "happy",
             laS=40 + 25 * dig, laE=-40, raS=40 - 25 * dig, raE=-40, lean=14 + 4 * dig, bob=2 * abs(dig),
             wet=0.4, puff=1 if lt < reveal else 0)
    if lt > reveal:
        P.update(pose("cheer")); P.update(llH=75, llK=-95, rlH=75, rlK=-95)
    noe_at(c, P)
    if lt > reveal:
        water_jet(g, 540, 720, t, min(1, (lt - reveal) * 2))
    crab(g, 600, 716, t, 1.0, look=-1, wave=1 if lt > reveal else 0)
    fg_leaves(c, t)


def hook_cam(c):
    r = c.L(0, 2.3)
    return K(dict(x=400, y=470, z=2.3), [(r, dict(x=460, y=560, z=1.2), 0.25)]).at(c.lt)


def s_enter(c):
    t, lt = c.t, c.lt
    g = forest_bg(c, 0.35)
    x = lerp(120, 470, ease(min(1, lt / 3.5)))
    P = dict(NOE_BASE, x=x, y=676, mood="gulp", tremble=0.5, look=math.sin(lt * 2.5) * 1.6, turn=math.sin(lt * 2.5) * 0.4)
    if lt < 3.5:
        P.update(walk(lt, 0.7))
    else:
        P.update(pose("idle"))
    if lt > c.L(1):
        P.update(mood="panic" if (lt - c.L(1)) < 2.5 else "gulp")
    noe_at(c, P)
    crab(g, x - 90, 716, t, 1.0, walk=1 if lt < 3.5 else 0, look=1)
    fg_leaves(c, t)


def s_water(c):
    t, lt = c.t, c.lt
    g = forest_bg(c, 0.1, river=True)
    P = K(dict(NOE_BASE, x=420, y=676, **pose("cheer"), mood="happy"),
          [(1.2, dict(**pose("sip"), mood="happy"), 0.3), (c.L(0, 2.6), dict(**pose("present"), mood="smug"), 0.3)]).at(lt)
    noe_at(c, P)
    crab(g, 560, 716, t, 1.0, look=-1, snap=1 if lt > c.L(0, 2.8) else 0)
    fg_leaves(c, t)


def s_tracks(c):
    t, lt = c.t, c.lt
    g = forest_bg(c, 0.5)
    for k, (fx, fy) in enumerate(((180, 730), (330, 760), (480, 735), (640, 770))):
        if lt > 0.4 + k * 0.35:
            footprint(g, fx, fy, 1.1)
    P = K(dict(NOE_BASE, x=300, y=676, **pose("idle"), mood="question", lookY=2, look=1),
          [(c.L(1), dict(mood="shock", tremble=1.0, **pose("panic")), 0.15)]).at(lt)
    noe_at(c, P)
    crab(g, 200, 716, t, 1.0, look=1)
    night_tint(c.img, 0.25)


def tracks_cam(c):
    return K(dict(x=420, y=600, z=1.0), [(c.L(1), dict(x=480, y=700, z=1.6), 0.6)]).at(c.lt)


def s_beast(c):
    t, lt = c.t, c.lt
    g = forest_bg(c, 0.75)
    beast(g, 560, 730, t, 0.0)
    if lt > c.L(0, 2.2):
        survival_bag(g, 470, 735, 1.0)
    g.rect(150, 250, 230, 730, (70, 50, 34), OUT, 3)                   # arbre de cachette
    g.ell(60, 120, 330, 330, (24, 70, 40), OUT, 3)
    P = dict(NOE_BASE, x=200, y=676, **pose("ear"), mood="panic", tremble=1.0, tears=1 if lt < c.L(0, 1.6) else 0,
             look=1.8, turn=0.5)
    if lt > c.L(0, 2.2):
        P.update(mood="shock", tears=0)
    noe_at(c, P)
    night_tint(c.img, 0.45)


def beast_cam(c):
    return K(dict(x=260, y=560, z=1.7), [(c.L(0, 1.6), dict(x=480, y=640, z=1.1), 0.8), (c.L(0, 2.2), dict(x=470, y=690, z=1.9), 0.3)]).at(c.lt)


def s_choice(c):
    t, lt = c.t, c.lt
    g = forest_bg(c, 0.75)
    opened = c.L(1, 3.2) if len(c.sc["_lines"]) > 1 else 99
    beast(g, 560, 730, t, min(1, max(0, (lt - opened) * 3)))
    survival_bag(g, 470, 735, 1.0)
    g.rect(150, 250, 230, 730, (70, 50, 34), OUT, 3)
    g.ell(60, 120, 330, 330, (24, 70, 40), OUT, 3)
    keys = [(0, dict(**pose("shrug"), mood="question"), 0.2),
            (c.L(0, 1.4), dict(raS=110, raE=-5, look=2, turn=0.6, mood="gulp"), 0.3),
            (c.L(0, 3.6), dict(laS=110, laE=-5, raS=12, raE=8, look=-2, turn=-0.6, mood="panic", tremble=0.6), 0.3),
            (c.L(1, 0.2), dict(**pose("idle"), look=0, turn=0, mood="gulp", tremble=0.8), 0.3)]
    if lt > opened:
        keys.append((opened, dict(mood="panic", tremble=1.2, tears=1), 0.1))
    P = K(dict(NOE_BASE, x=230, y=676), keys).at(lt)
    noe_at(c, P)
    night_tint(c.img, 0.4)


def choice_cam(c):
    op = c.L(1, 3.2) if len(c.sc["_lines"]) > 1 else 99
    return K(dict(x=400, y=600, z=1.05), [(c.L(1), dict(x=400, y=600, z=1.15), 1.0), (op, dict(x=600, y=640, z=2.4), 0.25)]).at(c.lt)


def choice_overlay(c, img, d):
    lt = c.lt
    a = lt - c.L(0, 1.4)
    if a > 0:
        tag(img, "SAC", YEL, 150, 360, a)
    b = lt - c.L(0, 3.6)
    if b > 0:
        tag(img, "FUITE", CYAN, 400, 360, b)
    if len(c.sc["_lines"]) > 1:
        e = lt - c.L(1, 0.5)
        if e > 0:
            title(img, "SAC ou FUITE ?", "Commente un mot", e, 170)


N = lambda i: V3 + f"noe_{i:02d}.wav"
R = lambda i: V3 + f"narr_{i:02d}.wav"

EP = {
    "jour": 3, "life": 40, "slots0": ["radio", "pince", "abri"],
    "accroche": "Vous l'avez envoyé dans la forêt…",
    "scenes": [
        {"anim": s_hook, "cam_fn": hook_cam, "pre": 0.2, "post": 0.4,
         "lines": [{"who": "noe", "file": N(1), "say": "Allez… plus profond… plus profond… Oui ! *Ça sort !* Ça sort !"}],
         "events": [{"do": "shake", "amp": 4, "t": 0.2, "len": 2.0}]},
        {"anim": s_enter, "cam_fn": lambda c: dict(x=360, y=560, z=1.1), "pre": 0.2, "post": 0.4,
         "lines": [{"who": "narr", "file": R(1), "say": "Vous l'avez envoyé dans la *forêt*. Merci *Leo.lr* ! Noé avait soif… très soif.", "gap": 0.6},
                   {"who": "noe", "file": N(2), "say": "La forêt… super. J'ai vu ce film. Le gars, il *meurt au début*."}],
         "events": [{"do": "title", "l1": "Jour 3", "l2": "La forêt", "t": 0.3, "dur": 2.4},
                    {"do": "tag", "text": "Vous avez voté FORÊT", "col": "green", "ok": True, "line": 0, "dt": 2.6, "y": 300, "dur": 3.0},
                    {"do": "tag", "text": "Merci Leo.lr", "col": "yellow", "line": 0, "dt": 2.6, "y": 346, "dur": 3.2}]},
        {"anim": s_water, "cam_fn": lambda c: dict(x=440, y=560, z=1.2), "pre": 0.3, "post": 0.4,
         "lines": [{"who": "noe", "file": N(3), "say": "De l'eau ! De la *vraie* eau ! Je t'aime, rivière. Pince, le prends pas mal."}],
         "events": [{"do": "life", "to": 60, "line": 0, "dt": 1.2},
                    {"do": "tag", "text": "Eau : +20 vie", "col": "green", "line": 0, "dt": 1.2, "y": 140, "dur": 2.5}]},
        {"anim": s_tracks, "cam_fn": tracks_cam, "pre": 0.2, "post": 0.5,
         "lines": [{"who": "narr", "file": R(2), "say": "Noé a trouvé de l'eau. Mais il n'est *pas seul*.", "gap": 0.6},
                   {"who": "noe", "file": N(4), "say": "C'est quoi ces traces… c'est plus gros que *ma tête*."}],
         "events": [{"do": "shake", "amp": 5, "line": 1, "dt": 0.2, "len": 0.6}]},
        {"anim": s_beast, "cam_fn": beast_cam, "pre": 0.3, "post": 0.4,
         "lines": [{"who": "noe", "file": N(5), "say": "Maman… Elle dort. La bête dort. Et elle dort sur… *un sac* ?!"}]},
        {"anim": s_choice, "overlay": choice_overlay, "cam_fn": choice_cam, "pre": 0.2, "post": 1.4,
         "lines": [{"who": "noe", "file": N(6), "say": "Un sac de l'avion… Y a peut-être une *trousse de secours*… de la bouffe… ou je meurs. Vous décidez, hein. Pas de pression.", "gap": 0.4},
                   {"who": "narr", "file": R(3), "say": "La bête dort sur un sac tombé de l'avion. Noé peut le voler… ou fuir. Écris *SAC* ou *FUITE*. Sa vie dépend de toi."}]},
    ]}


def _sc(name):
    return [s_ for s_ in EP["scenes"] if s_["anim"].__name__ == name][0]


def beds(ep):
    hk, en, wa, tr, be, ch = (_sc(n) for n in ("s_hook", "s_enter", "s_water", "s_tracks", "s_beast", "s_choice"))
    end = ep["scenes"][-1]["_end"]
    rev = hk["_lines"][0]["_s"] + 2.3
    return [
        dict(file=LIB + "sfx/jungle-oiseaux.mp3", t0=0, t1=tr["_start"] + 1, vol=0.35, fin=0.5, fout=1.0),
        dict(file=LIB + "musique/comique.mp3", t0=0, t1=en["_start"] + 0.5, vol=0.22, fin=0.2, fout=0.6),
        dict(file=LIB + "sfx/eclaboussure.mp3", t0=rev, t1=rev + 2, vol=0.9),
        dict(file=LIB + "musique/tension.mp3", t0=en["_start"], t1=wa["_start"] + 0.3, vol=0.22, fin=1.0, fout=0.8),
        dict(file=LIB + "sfx/boire-gorgee.mp3", t0=wa["_start"] + 1.4, t1=wa["_start"] + 3.4, vol=0.9),
        dict(file=LIB + "musique/aventure.mp3", t0=wa["_start"], t1=tr["_start"] + 0.5, vol=0.24, fin=0.5, fout=0.8),
        dict(file=LIB + "sfx/grognement-bete.mp3", t0=tr["_lines"][1]["_s"] + 0.1, t1=tr["_lines"][1]["_s"] + 3, vol=0.9),
        dict(file=LIB + "musique/tension.mp3", offset=15, t0=tr["_start"], t1=end, vol=0.3, fin=1.0, fout=1.5),
        dict(file=LIB + "sfx/battements-coeur.mp3", t0=be["_start"], t1=end, vol=0.6, fin=0.5, fout=1.0),
        dict(file=LIB + "sfx/grillons-nuit.mp3", t0=be["_start"], t1=end, vol=0.35, fin=1.0, fout=1.0),
        dict(file=LIB + "sfx/grognement-bete.mp3", t0=ch["_lines"][1]["_s"] + 3.2, t1=ch["_lines"][1]["_s"] + 6, vol=1.1),
    ]


EP["beds"] = beds
EP["music_env"] = lambda ep: [(0, 0.0), (1e4, 0.0)]

if __name__ == "__main__":
    out = sys.argv[1]
    if "--frames" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")]
        total, ims = render(EP, out, only=[int(x * FPS) for x in ts])
        small = [im.resize((270, 480)) for _, im in ims]
        cols = min(8, len(small)); rows = (len(small) + cols - 1) // cols
        sh = Image.new("RGB", (270 * cols, 480 * rows))
        for i, im in enumerate(small):
            sh.paste(im, ((i % cols) * 270, (i // cols) * 480))
        sh.save(out); print("total", round(total, 1))
    else:
        render(EP, out)
