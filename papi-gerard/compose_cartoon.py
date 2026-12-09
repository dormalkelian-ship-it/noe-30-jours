"""Montage du Jour 1 de Papi Gérard à partir des rendus 3D (plans fixes animés : zooms, bouche, clignements, textes).
Usage : python3 compose.py RENDUS VOX JSONDIR sortie.mp4"""
import sys, os, json, math, subprocess, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import cartoon

RD, VOX, JD, OUTF = sys.argv[1:5]
W, H, FPS, SR = 1080, 1920, 30, 44100
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "moteur", "lib")
FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FBL = glob.glob("/usr/share/fonts/opentype/inter/Inter-Black.otf") or [FB]
PIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "moteur", "noe2", "fonts")
FONT = lambda s: ImageFont.truetype(os.path.join(PIX, "pixelify-sans-latin-700-normal.ttf"), int(s * 1.05))
FONT2 = lambda s: ImageFont.truetype(os.path.join(PIX, "pixelify-sans-latin-700-normal.ttf"), s)


def load_wav(p):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(out, np.float32).copy()


def dur(p):
    return len(load_wav(p)) / SR


# ---------------------------------------------------------------- plan de montage
V = {k: os.path.join(VOX, k + ".wav") for k in ["ger_01", "ger_02", "ger_03", "ger_04", "mon_01", "nar_01", "nar_02", "nar_03", "nar_04"]}
D = {k: dur(p) for k, p in V.items()}
T = 0.0
SEG = []


def seg(shot, length, voice=None, vstart=0.15, talk=None, z0=1.0, z1=1.08, pan=(0, 0), **kw):
    global T
    s = dict(shot=shot, t0=T, t1=T + length, voice=voice, vt=T + vstart, talk=talk, z0=z0, z1=z1, pan=pan, **kw)
    SEG.append(s)
    T += length
    return s


seg("s1_dos", D["ger_01"] + 0.4, "ger_01", talk="ger", z0=1.0, z1=1.12)
seg("s2_bouton", 2.0, z0=1.15, z1=1.0, shake=True)
seg("s3_salon", D["nar_01"] + 0.4, "nar_01", z0=1.0, z1=1.15)
seg("s4_monique", D["mon_01"] + 0.9, "mon_01", vstart=0.3, talk="mon", z0=1.05, z1=1.18, sepia=True)
seg("s5_tel", D["ger_02"] + 0.5, "ger_02", vstart=0.3, talk="ger", z0=1.0, z1=1.1, phone="vu")
seg("s6_larme", D["nar_02"] + 0.4, "nar_02", z0=1.0, z1=1.12, phone="moquerie")
seg("s7_decide", D["ger_03"] + 0.5, "ger_03", vstart=0.25, talk="ger", z0=1.1, z1=1.0)
seg("s8_selfie", D["nar_03"] + 0.3, "nar_03", z0=1.0, z1=1.1, bigcounter=True)
seg("s9_timide", D["ger_04"] + 0.3, "ger_04", talk="ger", z0=1.0, z1=1.1)
seg("s9_timide", 4.8, None, vstart=0.0, z0=1.1, z1=1.2, choice=True)
TOTAL = T
NF = int(TOTAL * FPS)

# ---------------------------------------------------------------- audio
mix = np.zeros(int((TOTAL + 1) * SR), np.float32)
venv = {}
for s in SEG:
    if s["voice"]:
        w = load_wav(V[s["voice"]])
        i = int(s["vt"] * SR)
        mix[i:i + len(w)] += w * 1.0
        # enveloppe pour la bouche
        hop = SR // FPS
        env = np.array([np.sqrt((w[k:k + hop] ** 2).mean() + 1e-9) for k in range(0, len(w), hop)])
        venv[s["voice"]] = (s["vt"], env / (env.max() + 1e-9))


def put(name, t, vol=1.0, fin=0.0, fout=0.0, start=0.0, length=None):
    w = load_wav(name)[int(start * SR):]
    if length: w = w[:int(length * SR)]
    w = w.copy() * vol
    if fin: w[:int(fin * SR)] *= np.linspace(0, 1, int(fin * SR))
    if fout and len(w) > fout * SR: w[-int(fout * SR):] *= np.linspace(1, 0, int(fout * SR))
    i = int(t * SR); n = min(len(w), len(mix) - i)
    mix[i:i + n] += w[:n]


def synth(kind, t, vol=0.5):
    n = int(0.5 * SR); tt = np.arange(n) / SR
    if kind == "ping":
        w = np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 18) + 0.5 * np.sin(2 * np.pi * 2700 * tt) * np.exp(-tt * 25)
    elif kind == "thud":
        w = (np.random.randn(n) * np.exp(-tt * 30) + np.sin(2 * np.pi * 70 * tt) * np.exp(-tt * 12) * 2) * 0.6
    elif kind == "ding":
        w = np.sin(2 * np.pi * 1320 * tt) * np.exp(-tt * 10) + 0.4 * np.sin(2 * np.pi * 1980 * tt) * np.exp(-tt * 12)
    elif kind == "whoosh":
        w = np.random.randn(n) * np.sin(np.pi * tt / 0.5) * 0.3
    i = int(t * SR); mix[i:i + n] += (w * vol).astype(np.float32)


M = os.path.join(LIB, "musique"); S = os.path.join(LIB, "sfx")
t_b = SEG[1]["t0"]; t_salon = SEG[2]["t0"]; t_mon = SEG[3]["t0"]; t_dec = SEG[6]["t0"]
put(os.path.join(M, "comique.mp3"), 0, 0.10, 0.3, 0.6, length=t_b + 2.0)
synth("ping", t_b + 0.05, 0.6); put(os.path.join(S, "boing-comique.mp3"), t_b + 0.1, 0.5)
put(os.path.join(M, "triste-piano.mp3"), t_salon, 0.16, 1.0, 1.5, length=t_dec - t_salon + 0.5)
synth("thud", SEG[3]["t1"] - 0.5, 0.9)
for k in range(3):
    synth("ding", SEG[4]["t0"] + 0.8 + k * 1.2, 0.25)
synth("whoosh", t_dec - 0.2, 0.6)
synth("whoosh", SEG[-1]["t0"] + 0.4, 0.5); synth("ding", SEG[-1]["t0"] + 0.55, 0.4)
put(os.path.join(M, "aventure.mp3"), t_dec, 0.14, 0.8, 1.5, length=TOTAL - t_dec + 0.5)
for s_ in SEG:
    for ct in cartoon.CUTS.get(s_["shot"], []):
        synth("whoosh", s_["t0"] + ct - 0.12, 0.35)
    synth("whoosh", max(0, s_["t0"] - 0.12), 0.3)
mix = np.clip(mix, -1, 1)
mix.tofile("/tmp/pg_mix.f32")

# ---------------------------------------------------------------- sous-titres (mots horodatés)
WORDS = []
for s in SEG:
    if not s["voice"]: continue
    src = {"ger": "ger1", "mon": "mon", "nar": "nar2"}[s["voice"][:3]]
    wj = json.load(open(os.path.join(JD, src + ".json")))
    # retrouver le décalage de la réplique dans la prise d'origine
    off = s.get("_off")
    WORDS.append((s, src))
CUTS = {}
for line in open(os.path.join(JD, "cuts.txt")):
    nm, a, b = line.split(); CUTS[nm] = (float(a), float(b))
SUBS = []   # (t0, t1, texte, who)
for s in SEG:
    if not s["voice"]: continue
    v = s["voice"]; src = {"ger": "ger1", "mon": "mon", "nar": "nar2"}[v[:3]]
    a, b = CUTS.get(v, (0, 99))
    wj = [w for w in json.load(open(os.path.join(JD, src + ".json"))) if a - 0.05 <= w[0] < b]
    chunk = []
    for w in wj:
        chunk.append(w)
        txt = " ".join(x[2].strip() for x in chunk)
        if len(chunk) >= 3 or txt.endswith((".", "?", "!", ",")) or len(txt) > 16:
            SUBS.append((s["vt"] + chunk[0][0] - a, s["vt"] + w[1] - a + 0.1, txt, v[:3])); chunk = []
    if chunk:
        SUBS.append((s["vt"] + chunk[0][0] - a, s["vt"] + chunk[-1][1] - a + 0.1, " ".join(x[2].strip() for x in chunk), v[:3]))

# ---------------------------------------------------------------- images
CACHE = {}


def img(name):
    if name not in CACHE:
        p = os.path.join(RD, name + ".png")
        CACHE[name] = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS) if os.path.exists(p) else None
    return CACHE[name]


def outlined(d, xy, txt, font, fill, stroke=10, anchor="mm", sc=(15, 10, 20)):
    d.text(xy, txt, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sc)


def pop(t, t0, dur_=0.25):
    x = max(0.0, min(1.0, (t - t0) / dur_))
    c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2 if x < 1 else 1.0


def text_block(base, lines, cy, t, t0, size=92, fill=(255, 255, 255), box=None):
    s_ = pop(t, t0)
    if s_ <= 0.05: return
    lay = Image.new("RGBA", (W, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    y = 80
    for ln, col in lines:
        f = FONT(size)
        while d.textlength(ln, font=f) > W - 120: size -= 4; f = FONT(size)
        if box:
            tw = d.textlength(ln, font=f)
            d.rounded_rectangle((W / 2 - tw / 2 - 30, y - size * 0.7, W / 2 + tw / 2 + 30, y + size * 0.7), 24, fill=box)
        outlined(d, (W / 2, y), ln, f, col, 9)
        y += int(size * 1.25)
    lay = lay.crop((0, 0, W, y + 40))
    lw, lh = lay.size
    lay = lay.resize((max(1, int(lw * s_)), max(1, int(lh * s_))), Image.LANCZOS)
    base.alpha_composite(lay, (int(W / 2 - lay.size[0] / 2), int(cy - lay.size[1] / 2)))


def counter(base, t, big=False):
    d = ImageDraw.Draw(base)
    n = 0   # VRAI compteur : 0 abonné au lancement du compte
    if not big:
        d.rectangle((30, 60, 1050, 250), fill=(20, 16, 34, 215), outline=(255, 255, 255), width=5)
        outlined(d, (60, 100), "PAPI GÉRARD  78 ANS", FONT2(42), (255, 214, 64), 4, "lm")
        outlined(d, (1020, 100), "JOUR 1/30", FONT2(42), (255, 255, 255), 4, "rm")
        stats = [("ABONNÉS", n / 10000, f"{n}/10 000", (255, 64, 110)), ("CONFIANCE", 0.08, "8 %", (90, 200, 255)), ("STYLE", 0.03, "3 %", (120, 230, 120))]
        for k, (lab, v, txt, col) in enumerate(stats):
            yy = 150 + k * 34
            outlined(d, (60, yy), lab, FONT2(28), (230, 230, 240), 3, "lm")
            d.rectangle((290, yy - 11, 860, yy + 11), fill=(60, 56, 80))
            d.rectangle((290, yy - 11, 290 + max(14, int(570 * v)), yy + 11), fill=col)
            outlined(d, (1020, yy), txt, FONT2(28), (255, 255, 255), 3, "rm")
    else:
        p = pop(t, BIG_T0)
        if p <= 0.05: return
        lay = Image.new("RGBA", (W, 420), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        dl.rounded_rectangle((60, 20, W - 60, 400), 50, fill=(20, 16, 30, 220), outline=(255, 64, 110), width=8)
        outlined(dl, (W / 2, 110), "OBJECTIF", FONT(70), (255, 214, 64), 8)
        outlined(dl, (W / 2, 220), f"{n} / 10 000", FONT(110), (255, 255, 255), 10)
        dl.rounded_rectangle((130, 300, W - 130, 350), 25, fill=(255, 255, 255, 80))
        dl.rounded_rectangle((130, 300, 130 + 40, 350), 25, fill=(255, 64, 110))
        lay = lay.resize((int(W * p), int(420 * p)), Image.LANCZOS)
        base.alpha_composite(lay, (int(W / 2 - lay.size[0] / 2), int(1180 - lay.size[1] / 2)))


def phone(base, t, kind, t0):
    p = pop(t, t0, 0.35)
    if p <= 0.05: return
    pw, ph = 520, 900
    lay = Image.new("RGBA", (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle((0, 0, pw, ph), 60, fill=(25, 25, 32, 255))
    d.rounded_rectangle((22, 22, pw - 22, ph - 22), 44, fill=(245, 245, 250, 255) if kind == "vu" else (12, 12, 16, 255))
    if kind == "vu":
        outlined(d, (pw / 2, 90), "Léa & Lucas", FONT2(38), (30, 30, 40), 0)
        msgs = ["Joyeux anniversaire ma Léa", "Vous venez dimanche ?", "Coucou c'est Papi"]
        for k, m in enumerate(msgs):
            tk = t0 + 0.5 + k * 1.2
            if t < tk: break
            y = 190 + k * 210
            d.rounded_rectangle((70, y, pw - 50, y + 120), 34, fill=(60, 140, 255))
            f = FONT2(30)
            while d.textlength(m, font=f) > pw - 160: f = FONT2(f.size - 2)
            d.text((95, y + 40), m, font=f, fill="white")
            outlined(d, (pw - 60, y + 150), "Vu", FONT2(30), (130, 130, 140), 0, "rm")
    else:
        d.rectangle((22, 120, pw - 22, ph - 200), fill=(60, 60, 70))
        # mini Papi caricaturé (le TikTok moqueur)
        d.ellipse((pw / 2 - 110, 260, pw / 2 + 110, 480), fill=(240, 188, 150))
        d.ellipse((pw / 2 - 40, 360, pw / 2 + 40, 420), fill=(226, 120, 110))
        d.rectangle((pw / 2 - 160, 480, pw / 2 + 160, 640), fill=(226, 214, 168))
        outlined(d, (pw / 2, 190), "Mon papi ?", FONT(46), (255, 255, 255), 6)
        outlined(d, (pw / 2, 680), "Il sert à rien", FONT(46), (255, 255, 255), 6)
        outlined(d, (pw / 2, 740), "MDR MDR MDR", FONT2(36), (255, 214, 64), 5)
        outlined(d, (60, ph - 120), "▶ 2,1 M de vues", FONT2(40), (255, 255, 255), 5, "lm")
        outlined(d, (60, ph - 60), "@lucas_17", FONT2(32), (200, 200, 210), 4, "lm")
    lay = lay.resize((int(pw * p * 0.66), int(ph * p * 0.66)), Image.LANCZOS).rotate(-6, expand=True, resample=Image.BICUBIC)
    base.alpha_composite(lay, (W - lay.size[0] - 20, 1060))


def sepia(im):
    g = np.asarray(im.convert("L")).astype(np.float32) / 255
    a = np.stack([g * 255 * 1.07, g * 255 * 0.86, g * 255 * 0.62], -1)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


BIG_T0 = SEG[7]["t0"] + 1.2
proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                         "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "/tmp/pg_mix.f32",
                         "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
                         "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5", "-shortest", "-movflags", "+faststart", OUTF],
                        stdin=subprocess.PIPE)
for fi in range(NF):
    t = fi / FPS
    s = next(x for x in SEG if x["t0"] <= t < x["t1"] + 1e-6) if t < TOTAL else SEG[-1]
    lt = (t - s["t0"]) / (s["t1"] - s["t0"])
    mo = 0.0
    if s["talk"] and s["voice"] in venv:
        vt0, env = venv[s["voice"]]
        k = int((t - vt0) * FPS)
        if 0 <= k < len(env):
            mo = float(min(1.0, env[k] * 1.3)) if env[k] > 0.12 else 0.0
    im = cartoon.draw(s["shot"], t, lt, mo, s)
    im = im.resize((W // 8, H // 8), Image.BOX).quantize(colors=40, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB").resize((W, H), Image.NEAREST)
    if s.get("sepia"): im = sepia(im)
    z = 1.0
    sx, sy = 0, 0
    if s.get("shake") and t - s["t0"] < 0.6:
        a = (1 - (t - s["t0"]) / 0.6) * 28
        sx, sy = math.sin(t * 90) * a, math.cos(t * 77) * a
    cw, ch = W / z, H / z
    cx, cy = W / 2 + sx, H / 2 + sy
    fr = im.crop((int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2))).resize((W, H), Image.BILINEAR).convert("RGBA")
    # vignette légère
    d = ImageDraw.Draw(fr)
    # textes
    if SEG[1]["t0"] + 0.1 <= t < SEG[2]["t0"] + 1.6:
        text_block(fr, [("IL A 78 ANS", (255, 255, 255)), ("ET PLUS PERSONNE", (255, 214, 64)), ("NE L'AIME", (255, 64, 110))], 300, t, SEG[1]["t0"] + 0.1, 100)
    if t >= SEG[2]["t0"] + 1.6 and not s.get("bigcounter"):
        counter(fr, t)
    if s.get("bigcounter") and t >= BIG_T0:
        counter(fr, t, big=True)
    if s.get("sepia"):
        text_block(fr, [("IL Y A 3 MOIS", (255, 240, 210))], 330, t, s["t0"] + 0.2, 70, box=(0, 0, 0, 150))

    if s.get("choice"):
        text_block(fr, [("PAR QUOI IL COMMENCE ?", (255, 255, 255))], 330, t, s["t0"] + 0.1, 62, box=(0, 0, 0, 150))
        text_block(fr, [("Commente un mot !", (255, 255, 255)), ("Abonne-toi pour faire", (255, 214, 64)), ("monter son compteur", (255, 214, 64))], 1600, t, s["t0"] + 1.6, 58, box=(0, 0, 0, 140))
    # sous-titres
    for (a, b, txt, who) in SUBS:
        if a <= t < b:
            col = {"ger": (255, 255, 255), "nar": (150, 220, 255), "mon": (240, 190, 255)}[who]
            f = FONT(74)
            while d.textlength(txt.upper(), font=f) > W - 100: f = FONT(f.size - 4)
            outlined(d, (W / 2, 1480), txt.upper(), f, col, 10)
            break
    proc.stdin.write(fr.convert("RGB").tobytes())
proc.stdin.close(); proc.wait()
print("OK", OUTF, round(TOTAL, 1), "s")
