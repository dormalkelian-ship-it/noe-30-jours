"""Jour 2 — L'abri. python3 j2.py sortie.mp4 [--frames t1,t2,...]
Vote du Jour 1 : A (abri sur la plage), 2 votes sur 2 (Le choco pops, SERDAN)."""
import math, os, random, sys
from PIL import Image, ImageDraw
from engine import *
from j1 import noe_at, noe_rot, shelter_pile, forest_edge

HERE_ = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.join(HERE_, "vox2") + "/"
LIB = os.path.join(HERE_, "..", "lib") + "/"


# ---------------------------------------------------------------- éléments de décor
def lean_to(cv, x, y, t, built=1.0, wet=0.0, front=False):
    """Cabane en A (triangle de palmes). built = 0..1. front=True : seulement les bords avant (à dessiner après Noé)."""
    if built <= 0:
        return
    wood = (132, 88, 52)
    H_, Wd = 250, 340
    top = (x, y - H_)
    L, Rr = (x - Wd / 2, y), (x + Wd / 2, y)
    if not front:
        if built > 0.5:   # intérieur sombre
            cv.poly([L, top, Rr], (40, 34, 30), None, 0)
        if built > 0.0:
            cv.line([L, top], wood, 12)
        if built > 0.25:
            cv.line([Rr, top], wood, 12)
        if built > 0.4:
            cv.line([(top[0] - 14, top[1] - 6), (top[0] + 40, top[1] - 26)], wood, 10)
        return
    n = int(max(0, built - 0.5) / 0.5 * 6 + 0.001)
    for side in (-1, 1):
        for i in range(n):
            f0, f1 = i / 6, (i + 1) / 6
            p0 = (lerp(top[0], x + side * Wd / 2, f0), lerp(top[1], y, f0))
            p1 = (lerp(top[0], x + side * Wd / 2, f1), lerp(top[1], y, f1))
            col = (54, 140, 76) if (i + side) % 2 else (44, 124, 66)
            if wet:
                col = shade(col, 0.8)
            off = side * 34
            cv.poly([p0, p1, (p1[0] + off, p1[1] + 6), (p0[0] + off, p0[1] + 6)], col, OUT, 2)
            cv.line([p0, (p1[0] + off * 0.5, p1[1] + 3)], (110, 200, 120), 2)


def rain(img, t, k=1.0):
    d = ImageDraw.Draw(img)
    rng = random.Random(int(t * 30))
    for i in range(int(160 * k)):
        x, y = rng.randrange(-40, W), rng.randrange(0, H)
        d.line([(x, y), (x + 8, y + 26)], fill=(170, 190, 255), width=2)
    lay = Image.new("RGBA", (W, H), (20, 30, 70, int(70 * k)))
    img.paste(lay, (0, 0), lay)


def flash(img, a):
    if 0 <= a < 0.25:
        k = 1 - a / 0.25
        lay = Image.new("RGBA", (W, H), (235, 240, 255, int(200 * k)))
        img.paste(lay, (0, 0), lay)


def eyes(cv, x, y, t, k=1.0):
    bl = (t % 2.3) < 0.12
    for dx in (-18, 18):
        if bl:
            cv.rect(x + dx - 9, y - 1, x + dx + 9, y + 2, (255, 230, 80))
        else:
            cv.ell(x + dx - 9 * k, y - 6 * k, x + dx + 9 * k, y + 6 * k, (255, 230, 80), OUT, 2)
            cv.rect(x + dx - 2, y - 5, x + dx + 2, y + 5, OUT)


def coco_palm(cv, x, y, t):
    palm(cv, x, y, t, 1.25)
    tx = x + 30
    for dx, dy in ((-6, -196), (8, -192), (1, -184)):
        coconut(cv, tx + dx, y + dy, 0.7)


def branch_in_hand(cv, P, snapped=False):
    hp = P.get("_hand_r")
    if not hp:
        return
    x, y = hp
    L = 40 if snapped else 110
    cv.line([(x - 10, y + 6), (x + L, y - 30)], (132, 88, 52), 8)
    cv.line([(x - 10, y + 6), (x + L, y - 30)], OUT, 1)


def night_tint(img, k):
    if k > 0:
        lay = Image.new("RGBA", (W, H), (10, 10, 40, int(110 * k)))
        img.paste(lay, (0, 0), lay)


# ---------------------------------------------------------------- scènes
def s_vote(c):
    t = c.t
    g = island_bg(c, night=0.25)
    shelter_pile(g, 250, 700, t)
    P = K(dict(NOE_BASE, x=470, y=626, **pose("idle"), mood="normal"),
          [(c.L(0, 2.0), dict(**pose("cheer"), mood="happy"), 0.3)]).at(c.lt)
    noe_at(c, P)
    crab(g, 600, 716, t, 1.1, wave=1 if c.lt > c.L(0, 2.0) else 0, look=-1)
    foreground(c)


def s_build(c):
    t, lt = c.t, c.lt
    g = island_bg(c, night=0.3)
    shelter_pile(g, 220, 700, t)
    lean_to(g, 650, 716, t, 0.35); lean_to(g, 650, 716, t, 0.35, front=True)
    snap = c.Le(0, 0.2)
    leaf = snap + 0.9
    if lt < c.L(0, 1.0):   # marche avec la branche
        x = lerp(330, 470, lt / max(0.1, c.L(0, 1.0)))
        P = dict(NOE_BASE, x=x, y=626, mood="smug", **pose("idle"))
        P.update(walk(lt))
        P["raS"], P["raE"] = 60, 20
    else:
        P = K(dict(NOE_BASE, x=470, y=626, mood="smug", raS=60, raE=20),
              [(snap, dict(mood="shock", raS=60, raE=20), 0.1), (leaf + 0.15, dict(mood="angry", **pose("hips")), 0.25)]).at(lt)
    noe_at(c, P)
    if lt < leaf:
        branch_in_hand(g, P, snapped=lt > snap)
    if snap < lt < snap + 0.8:   # morceau qui tombe
        a = lt - snap
        g.line([(520 + a * 60, 560 + a * a * 500), (590 + a * 60, 540 + a * a * 500)], (132, 88, 52), 8)
    if lt > leaf - 0.6:   # palme qui tombe sur la tête
        a = min(1, (lt - (leaf - 0.6)) / 0.6)
        ly = lerp(80, 440, ease(a))
        g.poly([(430, ly), (510, ly - 10), (520, ly + 14), (440, ly + 22)], (54, 140, 76), OUT, 2)
    crab(g, 600, 716, t, 1.1, snap=1 if c.who == "noe" and c.line == 1 else 0, look=-1)
    foreground(c)


def build_cam(c):
    return K(dict(x=470, y=540, z=1.25), [(c.Le(0, 0.2), dict(z=1.6, y=500), 0.2), (c.L(1), dict(z=1.3, y=530), 0.5)]).at(c.lt)


def s_storm(c):
    t, lt = c.t, c.lt
    st = c.L(1)                      # début de l'orage (réplique du narrateur)
    storm = lt > st
    g = island_bg(c, night=0.7 if storm else 0.35)
    bt = ease(min(1, lt / 1.2)) if lt < 1.2 else 1.0
    lean_to(g, 450, 716, t, bt, wet=storm)
    if not storm:
        P = K(dict(NOE_BASE, x=640, y=626, **pose("present"), mood="happy"), []).at(lt)
    else:
        P = K(dict(NOE_BASE, x=440, y=676, **pose("sit"), laS=20, raS=20, mood="shock", tremble=0.4),
              [(c.L(2), dict(**pose("cheer"), mood="happy", tremble=0), 0.3)]).at(lt)
        if lt < c.L(2):
            P.update(pose("sit"))
    noe_at(c, P)
    lean_to(g, 450, 716, t, bt, wet=storm, front=True)
    crab(g, 520 if storm else 660, 716, t, 1.0, look=-1)
    if storm:
        foreground(c)
        rain(c.img, t, 1.0)
        for ft in (st + 0.3, st + 2.2, st + 4.5):
            flash(c.img, lt - ft)
    else:
        foreground(c)


def storm_cam(c):
    return K(dict(x=480, y=530, z=1.15), [(c.L(1), dict(x=450, y=560, z=1.3), 0.4)]).at(c.lt)


def s_growl(c):
    t, lt = c.t, c.lt
    g = island_bg(c, night=1.0)
    forest_edge(g, 660, 640, t)
    lean_to(g, 330, 716, t, 1.0, wet=True)
    if lt > 1.2:
        eyes(g, 720, 560, t, 1 + 0.1 * math.sin(t * 6))
    P = K(dict(NOE_BASE, x=330, y=676, **pose("sit"), laS=20, raS=20, mood="tired"),
          [(1.2, dict(mood="shock", look=2, turn=0.6, tremble=1.0), 0.2),
           (c.L(1), dict(mood="panic", **pose("head"), tremble=1.0, tears=1), 0.2)]).at(lt)
    if lt < c.L(1):
        P.update({k: v for k, v in pose("sit").items()})
    noe_at(c, P)
    lean_to(g, 330, 716, t, 1.0, wet=True, front=True)
    crab(g, 250, 716, t, 0.9, look=1)
    foreground(c)
    night_tint(c.img, 0.5)


def growl_cam(c):
    return K(dict(x=500, y=540, z=1.1), [(1.2, dict(x=640, y=520, z=1.5), 1.5), (c.L(1), dict(x=360, y=500, z=1.8), 0.3)]).at(c.lt)


def s_morning(c):
    t, lt = c.t, c.lt
    g = island_bg(c, night=0.0)
    lean_to(g, 260, 716, t, 1.0); lean_to(g, 260, 716, t, 1.0, front=True)
    P = K(dict(NOE_BASE, x=470, y=626, **pose("idle"), mood="tired"),
          [(c.L(1), dict(mood="sad", laS=20, laE=-60, raS=20, raE=-60), 0.3)]).at(lt)
    P["lean"] = 6
    noe_at(c, P)
    crab(g, 600, 716, t, 1.0, look=-1)
    foreground(c)


def s_choice(c):
    t, lt = c.t, c.lt
    g = island_bg(c, night=0.1)
    coco_palm(g, 170, 650, t)
    forest_edge(g, 660, 640, t)
    if lt > c.L(1, 1.5):
        eyes(g, 740, 580, t, 0.8)
    keys = [(0, dict(**pose("idle"), mood="question"), 0.2),
            (c.L(0, 0.3), dict(laS=110, laE=-5, look=-1.8, turn=-0.6, mood="happy"), 0.3),
            (c.L(1), dict(laS=12, laE=8, raS=110, raE=-5, look=1.8, turn=0.6, mood="question"), 0.3),
            (c.L(1, 2.2), dict(mood="gulp", tremble=0.6), 0.2)]
    P = K(dict(NOE_BASE, x=440, y=626), keys).at(lt)
    noe_at(c, P)
    crab(g, 560, 716, t, 1.0, look=1)
    foreground(c)


def choice_overlay(c, img, d):
    a = c.lt - c.L(0, 0.3)
    if a > 0:
        tag(img, "A : Cocotier", YEL, 150, 360, a)
    b = c.lt - c.L(1, 0.2)
    if b > 0:
        tag(img, "B : Forêt", YEL, 400, 360, b)


def choice_cam(c):
    return K(dict(x=440, y=540, z=1.05), [(c.L(0, 0.3), dict(x=300, z=1.2), 0.8), (c.L(1), dict(x=580, z=1.2), 0.8),
                                           (c.L(1, 2.4), dict(x=440, z=1.05), 0.6)]).at(c.lt)


def s_end(c):
    t = c.t
    g = island_bg(c, night=0.5)
    coco_palm(g, 170, 650, t)
    forest_edge(g, 660, 640, t)
    eyes(g, 740, 580, t, 0.8)
    P = dict(NOE_BASE, x=440, y=626, mood="gulp", **pose("idle"))
    noe_at(c, P)
    crab(g, 560, 716, t, 1.0, wave=1, look=-1)
    foreground(c)
    ov = Image.new("RGBA", (W, H), (10, 4, 24, 140))
    c.img.paste(ov, (0, 0), ov)


def end_overlay(c, img, d):
    lt = c.lt
    title(img, "Il boit comment ?", "A ou B ?", lt, 170)
    a = lt - 0.4
    if a > 0:
        lay = Image.new("RGBA", (440, 60), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); ld.fontmode = "1"
        ld.rounded_rectangle([0, 0, 439, 59], 28, fill=WHITE, outline=ORA, width=4)
        ld.ellipse([12, 12, 47, 47], fill=ORA); ld.rectangle([22, 23, 25, 30], fill=OUT); ld.rectangle([34, 23, 37, 30], fill=OUT)
        ld.text((60, 14), "A OU B EN COMMENTAIRE", font=F("hud", 24), fill=ORA)
        paste_pop(img, lay, W / 2, 330, a)
        tag(img, "A : grimper au cocotier", YEL, W / 2, 520, a - 0.3)
        tag(img, "B : la forêt (et ce truc...)", CYAN, W / 2, 570, a - 0.45)
    if len(c.sc["_lines"]) > 1:
        n = 5 - int(lt - c.L(1)) if lt >= c.L(1) else 0
        if n > 0:
            d.rectangle([W / 2 - 36, 390, W / 2 + 36, 462], fill=RED, outline=OUT, width=3)
            lab = str(n)
            d.text((W / 2 - d.textlength(lab, font=F("title", 32)) / 2, 410), lab, font=F("title", 32), fill=WHITE)


N = lambda i: V2 + f"noe_{i:02d}.wav"
R = lambda i: V2 + f"narr_{i:02d}.wav"

EP = {
    "jour": 2, "life": 45, "slots0": ["radio", "pince"],
    "accroche": "Il a construit une cabane… l'île n'a pas aimé",
    "scenes": [
        {"anim": s_vote, "cam_fn": lambda c: dict(x=460, y=530, z=1.15), "pre": 0.6, "post": 0.4,
         "lines": [{"who": "narr", "file": R(1), "say": "Vous avez choisi A. Merci *Le Choco Pops* et *Serdan* ! Noé construit un abri sur la plage."}],
         "events": [{"do": "title", "l1": "Jour 2", "l2": "L'abri", "t": 2.9, "dur": 2.0},
                    {"do": "tag", "text": "Vote : A — 100 %", "col": "green", "ok": True, "line": 0, "dt": 2.9, "y": 300, "dur": 3.0},
                    {"do": "tag", "text": "Merci Le choco pops & SERDAN", "col": "yellow", "line": 0, "dt": 2.9, "y": 346, "dur": 3.4}]},
        {"anim": s_build, "cam_fn": build_cam, "pre": 0.3, "post": 0.5,
         "lines": [{"who": "noe", "file": N(1), "say": "Un abri, c'est facile. Trois bâtons, deux feuilles… et beaucoup de *confiance*.", "gap": 1.6},
                   {"who": "noe", "file": N(2), "say": "Aïe ! Merci Pince. Super coup de main. Enfin… de *pince*."}],
         "events": [{"do": "shake", "amp": 6, "line": 1, "dt": -0.7, "len": 0.4}]},
        {"anim": s_storm, "cam_fn": storm_cam, "pre": 1.3, "post": 0.6,
         "lines": [{"who": "noe", "file": N(3), "say": "Et voilà ! *Villa Noé*. Vue sur mer, tout confort.", "gap": 0.5},
                   {"who": "narr", "file": R(2), "say": "Bonne décision. Cette nuit-là, un *orage* éclate.", "gap": 1.2},
                   {"who": "noe", "file": N(4), "say": "Ha ! Bien joué les gars. Sans vous, j'étais une *soupe*."}],
         "events": [{"do": "slot", "item": "abri", "t": 1.2},
                    {"do": "tag", "text": "Abri construit", "col": "green", "ok": True, "t": 1.2, "y": 140, "dur": 2.5},
                    {"do": "life", "to": 55, "line": 2, "dt": 0.5},
                    {"do": "tag", "text": "Au sec : +10 vie", "col": "green", "line": 2, "dt": 0.5, "y": 140, "dur": 2.5}]},
        {"anim": s_growl, "cam_fn": growl_cam, "pre": 0.2, "post": 0.8,
         "lines": [{"who": "narr", "file": R(3), "say": "Mais l'orage n'est pas le seul danger sur cette île.", "gap": 0.9},
                   {"who": "noe", "file": N(5), "say": "C'était… quoi, *ça* ?"}],
         "events": [{"do": "shake", "amp": 4, "t": 1.2, "len": 1.5}]},
        {"anim": s_morning, "cam_fn": lambda c: dict(x=460, y=530, z=1.2), "pre": 0.3, "post": 0.4,
         "lines": [{"who": "narr", "file": R(4), "say": "Le lendemain matin. Sans *eau*, Noé ne tiendra pas trois jours."},
                   {"who": "noe", "file": N(6), "say": "Bon. J'ai survécu à la nuit. Mais j'ai *super soif*."}],
         "events": [{"do": "life", "to": 40, "line": 1, "dt": 1.5},
                    {"do": "tag", "text": "Soif : danger", "col": "red", "line": 1, "dt": 1.5, "y": 140, "dur": 2.5}]},
        {"anim": s_choice, "overlay": choice_overlay, "cam_fn": choice_cam, "post": 0.6,
         "lines": [{"who": "noe", "file": N(7), "say": "Je grimpe au *cocotier* pour boire l'eau de coco…", "gap": 0.3},
                   {"who": "noe", "file": N(8), "say": "ou je pars dans la *forêt* chercher une rivière ? Mais dans la forêt… il y a ce truc."}]},
        {"anim": s_end, "overlay": end_overlay, "cam_fn": lambda c: dict(x=450, y=540, z=1.15), "pre": 0.6, "post": 1.6,
         "lines": [{"who": "noe", "file": N(9), "say": "Choisissez bien… j'ai déjà la gorge *sèche*."},
                   {"who": "narr", "file": R(5), "say": "Le cocotier, ou la forêt ? *Votez en commentaire.* Le choix le plus voté décidera de la suite.", "gap": 0.3}],
         "events": [{"do": "sfx", "sfx": "tick", "line": 1, "dt": k * 1.0} for k in range(5)]},
    ]}


def _sc(name):
    return [s_ for s_ in EP["scenes"] if s_["anim"].__name__ == name][0]


def beds(ep):
    VX = os.path.join(HERE_, "vox") + "/"
    b, st, gr, mo, ch, en = (_sc(n) for n in ("s_build", "s_storm", "s_growl", "s_morning", "s_choice", "s_end"))
    v = ep["scenes"][0]
    storm_t = st["_lines"][1]["_s"]
    snap = b["_lines"][0]["_e"] + 0.2
    end = ep["scenes"][-1]["_end"]
    return [
        dict(file=VX + "sfx_beach.mp3", t0=0, t1=storm_t, vol=0.3, fin=0.5, fout=1.0),
        dict(file=LIB + "musique/aventure.mp3", t0=0, t1=storm_t - 0.5, vol=0.28, fin=0.5, fout=1.0),
        dict(file=LIB + "sfx/pas-sable.mp3", t0=b["_start"] + 0.3, t1=b["_lines"][0]["_s"] + 1.0, vol=0.5, fin=0.1, fout=0.2),
        dict(file=LIB + "sfx/branche-casse.mp3", t0=snap, t1=snap + 2.5, vol=1.0),
        dict(file=LIB + "sfx/boing-comique.mp3", t0=snap + 1.0, t1=snap + 3.0, vol=0.8),
        dict(file=LIB + "sfx/orage-pluie.mp3", t0=storm_t - 0.3, t1=gr["_start"] + 1.0, vol=0.8, fin=0.3, fout=1.0),
        dict(file=LIB + "sfx/grillons-nuit.mp3", t0=gr["_start"], t1=mo["_start"], vol=0.5, fin=0.8, fout=0.5),
        dict(file=LIB + "musique/tension.mp3", t0=gr["_start"] + 0.5, t1=mo["_start"] + 0.5, vol=0.3, fin=1.0, fout=1.0),
        dict(file=LIB + "sfx/grognement-bete.mp3", t0=gr["_start"] + 1.2, t1=gr["_start"] + 4.0, vol=1.2),
        dict(file=LIB + "sfx/battements-coeur.mp3", t0=gr["_start"] + 1.6, t1=mo["_start"], vol=0.7, fin=0.3, fout=0.5),
        dict(file=LIB + "sfx/mouettes.mp3", t0=mo["_start"], t1=ch["_start"] + 2, vol=0.4, fin=0.8, fout=0.8),
        dict(file=LIB + "musique/triste-piano.mp3", t0=mo["_start"], t1=ch["_start"] + 0.5, vol=0.25, fin=1.0, fout=1.0),
        dict(file=LIB + "sfx/ventre-gargouille.mp3", t0=mo["_lines"][1]["_s"] + 1.4, t1=mo["_lines"][1]["_s"] + 5, vol=1.0),
        dict(file=VX + "sfx_beach.mp3", t0=mo["_start"], t1=end, vol=0.25, fin=1.0, fout=1.5),
        dict(file=LIB + "musique/tension.mp3", offset=20, t0=ch["_start"], t1=end, vol=0.25, fin=1.0, fout=1.5),
        dict(file=LIB + "sfx/grognement-bete.mp3", t0=ch["_lines"][1]["_s"] + 2.6, t1=ch["_lines"][1]["_s"] + 5, vol=0.7),
    ]


EP["beds"] = beds
EP["music_env"] = lambda ep: [(0, 0.0), (1e4, 0.0)]   # pas de chiptune : musiques Pixabay

if __name__ == "__main__":
    out = sys.argv[1]
    if "--frames" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")]
        total, ims = render(EP, out, only=[int(x * FPS) for x in ts])
        small = [im.resize((270, 480)) for _, im in ims]
        cols = min(10, len(small)); rows = (len(small) + cols - 1) // cols
        sh = Image.new("RGB", (270 * cols, 480 * rows))
        for i, im in enumerate(small):
            sh.paste(im, ((i % cols) * 270, (i // cols) * 480))
        sh.save(out); print("total", round(total, 1))
    else:
        total, _ = render(EP, out)
        print(f"OK {out} ({total:.1f} s)")
