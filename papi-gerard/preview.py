import sys, os, math
from PIL import Image, ImageDraw
from gerard import gerard, GERARD_BASE
from engine import Cv, cub, OUT, shade, W, H, F

def kitchen(c):
    d = c.d
    cv = c
    cv.rect(-2000, -2000, 2000, 2000, (250, 226, 180))            # mur
    for i in range(-12, 13):                                         # carrelage
        for j in range(0, 4):
            col = (255, 250, 240) if (i + j) % 2 else (120, 170, 200)
            cv.rect(i * 40 - 20, 40 + j * 40 - 200, i * 40 + 20, 80 + j * 40 - 200, col, (200, 190, 170), 1)
    cv.rect(-2000, 120, 2000, 2000, (176, 110, 70))                   # parquet
    for k in range(-30, 30):
        cv.line([(k * 50, 120), (k * 50 - 60, 600)], shade((176, 110, 70), 0.85), 2)
    # fenêtre
    cv.rect(110, -330, 250, -190, (150, 210, 255), (240, 240, 240), 6)
    cv.line([(180, -330), (180, -190)], (240, 240, 240), 5); cv.line([(110, -260), (250, -260)], (240, 240, 240), 5)
    # horloge
    cv.ell(-230, -330, -170, -270, (255, 255, 255), OUT, 3)
    cv.line([(-200, -300), (-200, -322)], OUT, 3); cv.line([(-200, -300), (-186, -296)], OUT, 3)
    # buffet + radio
    cub(cv, (-260, 120), 0, (-60, -120, 60, 0), 40, (140, 90, 55))
    cub(cv, (-260, 0), 0, (-30, -36, 30, 0), 20, (200, 60, 50))
    # table
    cub(cv, (210, 60), 0, (-90, -14, 90, 0), 60, (170, 110, 60))
    for lx in (-80, 70):
        cub(cv, (210 + lx, 60), 0, (0, 0, 10, 70), 10, (140, 90, 50))

def shot(params, mouth=0.0, t=0.4, z=1.9, oy=-10, ox=60):
    img = Image.new("RGB", (W, H))
    c = Cv(img, ox, oy, z)
    kitchen(c)
    P = dict(GERARD_BASE); P.update(y=58); P.update(params)
    gerard(c, P, t, mouth)
    return img

poses = [
    ("timide", dict(mood="sad", shy=1.0, lookY=3, look=-1, laS=4, laE=-25, raS=4, raE=-25, head=8)),
    ("TikTok ??", dict(mood="shock", hold_l="phone", laS=120, laE=60, cane=True)),
    ("Ça parle", dict(mood="normal", hold_r="mug", raS=60, raE=60)),
]
frames = []
for name, p in poses:
    im = shot(p, mouth=0.5 if name == "Ça parle" else 0.0, t=1.3 if name == "Ça parle" else 0.4)
    frames.append(im.resize((270, 480), Image.NEAREST))
sheet = Image.new("RGB", (270 * 3, 480), (0, 0, 0))
for i, f in enumerate(frames):
    sheet.paste(f, (i * 270, 0))
sheet.save("/tmp/gerard_poses.png")
# photo de profil : gros plan visage
img = shot(dict(mood="question", shy=1.0, hold_l="phone", laS=120, laE=60), z=3.0, oy=-70, ox=10)
pp = img.crop((0, 210, 540, 750)).resize((1080, 1080), Image.NEAREST)
pp.save("/tmp/gerard_pp.png")
print("ok")
