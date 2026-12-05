"""Relief des continents pour la Carte d'attaque (et carte détaillée avec légende).
Usage : python3 relief_carte.py cartes/C11.webp 11 terrain   (fond du site)
        python3 relief_carte.py C11.png 11                   (carte avec villes et légende)
Besoins : layers.pkl et featcls.pkl (calques extraits du fichier Tiled) et img/image2.png (tuiles d'eau, forme seulement).
Les types et les positions viennent des calques Tiled ; la forme de l'eau vient de la
transparence des tuiles d'eau (gabarit seulement). Tous les dessins sont faits en code."""
import pickle, math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = 20                     # px par case dans l'image finale
SS = 2                     # suréchantillonnage
P = S * SS
SANS_DONJONS = True        # les donjons ne sont pas dessinés
OUT = sys.argv[1] if len(sys.argv) > 1 else 'C11-carte-v5.png'
CONT = int(sys.argv[2]) if len(sys.argv) > 2 else 11
TERRAIN = len(sys.argv) > 3 and sys.argv[3] == 'terrain'   # fond pour le site : relief seul
if TERRAIN: S = 24; P = S * SS
X0, Y0, N = (CONT % 10) * 100, (CONT // 10) * 100, 100

L = pickle.load(open('layers.pkl', 'rb'))
F = pickle.load(open('featcls.pkl', 'rb'))
g = lambda k: np.array(L[k]).reshape(600, 600)
land, water, cities, nums = g('land'), g('water'), g('cities'), g('numbers')
sub = lambda a: a[Y0:Y0 + N, X0:X0 + N]
wl, ll, cl, nl = sub(water), sub(land), sub(cities), sub(nums)
W = H = N * P
rnd = random.Random(11)
rng = np.random.default_rng(11)

from scipy.ndimage import gaussian_filter
def blur(a, r):
    return gaussian_filter(a.astype(np.float32), r)

def up(a, mode=Image.BILINEAR):
    return np.asarray(Image.fromarray(np.clip(a * 255, 0, 255).astype('uint8')).resize((W, H), mode), dtype=np.float32) / 255

def noise(cells, seed):
    n = np.random.default_rng(seed).random((cells, cells)).astype(np.float32)
    return up(n, Image.BICUBIC)

# ---------------------------------------------------------------- masques
WT = np.asarray(Image.open('img/image2.png').convert('RGBA'))[..., 3]
tc = {}
def tmask(gid):
    if gid not in tc:
        r, c0 = divmod(gid - 1, 20)
        t = WT[r * 64:(r + 1) * 64, c0 * 64:(c0 + 1) * 64]
        tc[gid] = np.asarray(Image.fromarray(t).resize((P, P), Image.BILINEAR), dtype=np.float32) / 255
    return tc[gid]

sea = np.zeros((H, W), np.float32); river = np.zeros((H, W), np.float32)
for yy in range(N):
    for xx in range(N):
        gw = int(wl[yy, xx]); s_ = (slice(yy * P, (yy + 1) * P), slice(xx * P, (xx + 1) * P))
        if ll[yy, xx] == 0: sea[s_] = 1
        if 1 <= gw <= 600: sea[s_] = np.maximum(sea[s_], tmask(gw))
        elif gw >= 601: river[s_] = np.maximum(river[s_], tmask(gw))

cls = np.empty((N, N), object)
for yy in range(N):
    for xx in range(N):
        cls[yy, xx] = F.get(int(cl[yy, xx]))
def clsmask(name):
    return up((cls == name).astype(np.float32), Image.NEAREST)

# ---------------------------------------------------------------- sol
n1, n2, n3 = noise(26, 1), noise(70, 2), noise(160, 3)
grass = np.stack([112 + 26 * n1 + 10 * n2, 142 + 22 * n1 + 12 * n2, 70 + 10 * n1 + 6 * n3], -1)
forest_floor = blur(clsmask('foret'), P * .9)[..., None]
rock = blur(clsmask('montagne'), P * .9)[..., None]
hillz = blur(clsmask('colline'), P * .9)[..., None]
arr = grass
arr = arr * (1 - forest_floor * .55) + np.array([62, 98, 52], np.float32) * forest_floor * .55
arr = arr * (1 - rock * .6) + np.array([138, 132, 118], np.float32) * rock * .6
arr = arr * (1 - hillz * .45) + np.array([172, 160, 104], np.float32) * hillz * .45
rockc = np.clip((blur(clsmask('montagne'), P * .55) - .25) * 2.5, 0, 1)
rtex = np.stack([168 + 56 * n3 - 24 * n2, 166 + 54 * n3 - 24 * n2, 164 + 52 * n3 - 20 * n2], -1)
arr = arr * (1 - rockc[..., None] * .85) + rtex * rockc[..., None] * .85
hgt = blur(clsmask('montagne'), P * .7) * 2.2 + blur(clsmask('colline'), P * .7) * .7 + (n3 * .5 + n2 * .3) * (rockc + .15)
gy, gx = np.gradient(hgt)
shade = np.clip(1 - (gx + gy) * P * (0.12 + 1.4 * np.clip(blur(clsmask('montagne'), P * .8) * 2, 0, 1)), .5, 1.5)[..., None]
arr = arr * shade
del forest_floor, rock, hillz, rockc, rtex, hgt, gx, gy, shade

# ---------------------------------------------------------------- eau
seab = blur(sea, SS * 1.2)
dist = blur(sea, P * 1.5)
near = np.clip((1 - dist) * 2.6, 0, 1)[..., None]
deep = np.stack([26 + 12 * n1, 60 + 16 * n1, 100 + 20 * n1], -1)
watc = deep * (1 - near) + np.array([72, 146, 172], np.float32) * near
k = seab[..., None]
arr = arr * (1 - k) + watc * k
edge = np.clip(1 - np.abs(seab - .5) * 3.2, 0, 1)[..., None]
landside = np.clip((.5 - seab) * 6, 0, 1)[..., None]
arr = arr * (1 - edge * landside * .7) + np.array([218, 204, 150], np.float32) * edge * landside * .7   # sable
foam = np.clip(1 - np.abs(seab - .62) * 9, 0, 1)[..., None]
arr = arr * (1 - foam * .5) + np.array([230, 242, 246], np.float32) * foam * .5
rv = blur(river, SS * .8)
rk = np.clip((rv - .28) * 3.2, 0, 1)[..., None]
rbank = np.clip((blur(river, SS * 2.2) - .12) * 4, 0, 1)[..., None] - rk
arr = arr * (1 - np.clip(rbank, 0, 1) * .35) + np.array([96, 120, 70], np.float32) * np.clip(rbank, 0, 1) * .35
arr = arr * (1 - rk) + np.array([58, 122, 164], np.float32) * rk
img = Image.fromarray(np.clip(arr, 0, 255).astype('uint8')).convert('RGBA')
del arr, watc, deep, grass, near, edge, landside, foam, k
d = ImageDraw.Draw(img, 'RGBA')

# vaguelettes au large
for _ in range(1400):
    x, y = rnd.uniform(0, W), rnd.uniform(0, H)
    xi, yi = int(x), int(y)
    if sea[yi, xi] > .99 and dist[yi, xi] > .97:
        r = P * rnd.uniform(.25, .5)
        d.arc([x - r, y - r * .4, x + r, y + r * .4], 200, 340, fill=(200, 225, 240, 70), width=SS)

# léger quadrillage (toutes les 10 cases)
for i in (range(0, N + 1, 10) if not TERRAIN else []):
    d.line([i * P, 0, i * P, H], fill=(20, 30, 10, 30), width=SS)
    d.line([0, i * P, W, i * P], fill=(20, 30, 10, 30), width=SS)

# ---------------------------------------------------------------- dessins
def shadow(d, cx, cy, rx, ry, a=90):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(18, 26, 14, a))

def tree_round(d, cx, cy, u):
    r = u * rnd.uniform(.16, .23)
    shadow(d, cx + r * .4, cy + r * .9, r * 1.05, r * .5)
    d.line([cx, cy, cx, cy + r * .9], fill=(80, 56, 34, 255), width=max(1, int(u * .05)))
    base = rnd.choice([(46, 96, 44), (54, 108, 48), (40, 86, 40), (62, 116, 52)])
    d.ellipse([cx - r, cy - r * 1.1, cx + r, cy + r * .7], fill=base + (255,))
    d.ellipse([cx - r * .7, cy - r * 1.0, cx + r * .25, cy - r * .1], fill=tuple(min(255, v + 34) for v in base) + (255,))
    d.ellipse([cx - r * .45, cy - r * .85, cx - r * .05, cy - r * .45], fill=(170, 210, 120, 120))

def tree_pine(d, cx, cy, u):
    h = u * rnd.uniform(.38, .5); w = h * .42
    shadow(d, cx + w * .4, cy + h * .08, w * .9, w * .35)
    col = rnd.choice([(34, 74, 44), (30, 66, 40), (40, 84, 48)])
    for i, f in enumerate((1, .78, .56)):
        top = cy - h + h * .25 * i
        d.polygon([(cx, top), (cx - w * f, top + h * .5), (cx + w * f, top + h * .5)], fill=col + (255,))
        d.polygon([(cx, top), (cx - w * f, top + h * .5), (cx - w * f * .2, top + h * .5)], fill=tuple(v + 26 for v in col) + (255,))

def hill(d, cx, cy, u):
    r = u * .55
    for i, (f, col) in enumerate(((1, (128, 134, 74, 140)), (.8, (150, 152, 88, 200)), (.55, (176, 174, 108, 220)))):
        d.ellipse([cx - r * f - r * .1 * i, cy - r * .55 * f - r * .12 * i, cx + r * f - r * .1 * i, cy + r * .3 * f - r * .12 * i], fill=col)
    for _ in range(3):
        tx, ty = cx + rnd.uniform(-.5, .5) * r, cy - rnd.uniform(.0, .25) * r
        d.line([tx, ty, tx - u * .04, ty - u * .07], fill=(98, 120, 60, 200), width=SS)
        d.line([tx, ty, tx + u * .04, ty - u * .07], fill=(98, 120, 60, 200), width=SS)

def mountain(d, cx, cy, u, big=1.0):
    r = u * .55 * big
    top = (cx + rnd.uniform(-.12, .12) * r, cy - r * 1.25)
    shadow(d, cx + r * .3, cy + r * .45, r * 1.05, r * .3, 80)
    d.polygon([(cx - r, cy + r * .45), top, (cx + r, cy + r * .45)], fill=(104, 100, 96, 255))
    mid = (top[0] + r * .05, cy + r * .45)
    d.polygon([(cx - r, cy + r * .45), top, mid], fill=(148, 142, 132, 255))
    d.line([top, (top[0] - r * .25, top[1] + r * .7)], fill=(120, 114, 106, 255), width=SS)
    sn = [top, (top[0] - r * .34, top[1] + r * .5), (top[0] - r * .12, top[1] + r * .42),
          (top[0] + r * .02, top[1] + r * .56), (top[0] + r * .3, top[1] + r * .46)]
    d.polygon(sn, fill=(240, 243, 248, 255))
    d.polygon([top, (top[0] + r * .02, top[1] + r * .56), (top[0] + r * .3, top[1] + r * .46)], fill=(206, 214, 226, 255))

def iso_house(d, cx, cy, s, wall=(222, 206, 170), roof=(180, 74, 52)):
    w, hgt = s, s * .7
    d.polygon([(cx - w, cy), (cx, cy + w * .5), (cx, cy + w * .5 - hgt), (cx - w, cy - hgt)], fill=wall + (255,))
    d.polygon([(cx, cy + w * .5), (cx + w, cy), (cx + w, cy - hgt), (cx, cy + w * .5 - hgt)],
              fill=tuple(int(v * .78) for v in wall) + (255,))
    d.polygon([(cx - w, cy - hgt), (cx, cy + w * .5 - hgt), (cx + w, cy - hgt), (cx, cy - hgt - w * .75)], fill=roof + (255,))
    d.line([(cx, cy + w * .5 - hgt), (cx, cy - hgt - w * .75)], fill=tuple(int(v * .75) for v in roof) + (255,), width=1)

def town(d, cx, cy, u, size, special=False):
    R = u * (.36 + .022 * size)
    shadow(d, cx + u * .03, cy + R * .45, R * 1.02, R * .42, 60)
    d.ellipse([cx - R, cy - R * .55, cx + R, cy + R * .55], fill=(206, 196, 168, 255), outline=(150, 136, 106, 255), width=SS)
    d.ellipse([cx - R * .8, cy - R * .42, cx + R * .8, cy + R * .4], fill=(222, 212, 184, 255))
    n_ = 2 + (size + 1) // 2
    rr = random.Random(int(cx * 7 + cy * 13))
    pts = []
    for i in range(n_):
        a_ = i / n_ * 2 * math.pi + rr.uniform(-.3, .3); dd_ = rr.uniform(.35, .75)
        pts.append((cx + math.cos(a_) * R * dd_ * .85, cy + math.sin(a_) * R * dd_ * .42))
    pts.append((cx, cy))
    roof = (196, 150, 40) if special else (182, 66, 48)
    for px_, py_ in sorted(pts, key=lambda p: p[1]):
        iso_house(d, px_, py_ + u * .04, u * rr.uniform(.11, .14), wall=(236, 228, 210), roof=tuple(max(0, min(255, c_ + rr.randint(-18, 18))) for c_ in roof))
    if special:
        d.ellipse([cx - R * 1.15, cy - R * .8, cx + R * 1.15, cy + R * .7], outline=(250, 214, 96, 255), width=SS * 2)

def castle(d, cx, cy, u, size, special=False):
    r = u * (.32 + .03 * size)
    shadow(d, cx + r * .2, cy + r * .45, r * 1.2, r * .45, 120)
    wall, dark = (206, 194, 160), (160, 148, 118)
    # enceinte (losange iso)
    A, B, C, D = (cx - r, cy), (cx, cy + r * .5), (cx + r, cy), (cx, cy - r * .5)
    h = r * .32
    d.polygon([A, B, (B[0], B[1] - h), (A[0], A[1] - h)], fill=wall + (255,))
    d.polygon([B, C, (C[0], C[1] - h), (B[0], B[1] - h)], fill=dark + (255,))
    d.polygon([(A[0], A[1] - h), (B[0], B[1] - h), (C[0], C[1] - h), (D[0], D[1] - h)], fill=(186, 176, 146, 255))
    # donjon central
    kr = r * .38; kh = r * .75
    d.polygon([(cx - kr, cy - h), (cx, cy - h + kr * .5), (cx, cy - h + kr * .5 - kh), (cx - kr, cy - h - kh)], fill=wall + (255,))
    d.polygon([(cx, cy - h + kr * .5), (cx + kr, cy - h), (cx + kr, cy - h - kh), (cx, cy - h + kr * .5 - kh)], fill=dark + (255,))
    d.polygon([(cx - kr, cy - h - kh), (cx, cy - h + kr * .5 - kh), (cx + kr, cy - h - kh), (cx, cy - h - kr * .5 - kh)], fill=(52, 70, 150, 255))
    # tours d'angle
    for tx, ty in (A, B, C, D):
        tr, th = r * .16, r * .6
        d.rectangle([tx - tr, ty - th, tx + tr, ty], fill=wall + (255,))
        d.rectangle([tx, ty - th, tx + tr, ty], fill=dark + (255,))
        d.ellipse([tx - tr, ty - tr * .5, tx + tr, ty + tr * .5], fill=dark + (255,))
        d.polygon([(tx - tr * 1.2, ty - th), (tx, ty - th - tr * 1.8), (tx + tr * 1.2, ty - th)], fill=(70, 80, 130, 255))
    # drapeau
    fx, fy = cx, cy - h - kh - kr * .5
    d.line([fx, fy, fx, fy - r * .55], fill=(40, 40, 40, 255), width=SS)
    d.polygon([(fx, fy - r * .55), (fx + r * .38, fy - r * .45), (fx, fy - r * .33)], fill=(205, 40, 40, 255))
    if special:
        d.ellipse([cx - r * 1.35, cy - r * 1.65, cx + r * 1.35, cy + r * .8], outline=(250, 214, 96, 255), width=SS * 2)

LVLC = lambda l: (205, 140, 80) if l <= 4 else (205, 210, 220) if l <= 7 else (250, 210, 80)
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
fcache = {}
def font(px):
    px = max(6, int(px))
    if px not in fcache: fcache[px] = ImageFont.truetype(FB, px)
    return fcache[px]

def badge(d, cx, cy, u, lvl):
    if not lvl: return
    x, y, r = cx + u * .24, cy + u * .2, u * .17
    d.polygon([(x - r, y - r), (x + r, y - r), (x + r, y + r * .3), (x, y + r * 1.15), (x - r, y + r * .3)],
              fill=(22, 20, 26, 240), outline=LVLC(lvl) + (255,))
    d.text((x, y - r * .05), str(lvl), fill=LVLC(lvl), font=font(r * 1.35), anchor='mm')

def cave(d, cx, cy, r):
    d.chord([cx - r, cy - r * 1.1, cx + r, cy + r * .9], 180, 360, fill=(26, 20, 18, 255))
    d.rectangle([cx - r, cy - r * .1, cx + r, cy + r * .02], fill=(26, 20, 18, 255))

def dungeon(d, cx, cy, u, kind, lvl):
    big = 1.2 + (lvl >= 7) * .15
    if kind == 'eau':
        for i, rr in enumerate((.42, .32, .22, .12)):
            r = u * rr * big
            d.arc([cx - r, cy - r * .6, cx + r, cy + r * .6], 20 + i * 50, 320 + i * 50,
                  fill=(150 + 25 * i, 210 + 10 * i, 240, 255), width=max(2, int(u * .06)))
        d.ellipse([cx - u * .06, cy - u * .04, cx + u * .06, cy + u * .04], fill=(20, 40, 70, 255))
    elif kind == 'montagne':
        r = u * .42 * big
        shadow(d, cx + r * .2, cy + r * .5, r, r * .3, 100)
        d.polygon([(cx - r, cy + r * .5), (cx - r * .35, cy - r * .6), (cx, cy - r * .9), (cx + r * .45, cy - r * .5), (cx + r, cy + r * .5)], fill=(112, 108, 112, 255))
        d.polygon([(cx - r, cy + r * .5), (cx - r * .35, cy - r * .6), (cx, cy - r * .9), (cx - r * .1, cy + r * .5)], fill=(150, 146, 148, 255))
        cave(d, cx, cy + r * .5, r * .32)
    elif kind == 'colline':
        r = u * .44 * big
        shadow(d, cx + r * .2, cy + r * .45, r, r * .3, 100)
        d.chord([cx - r, cy - r * .7, cx + r, cy + r * .9], 180, 360, fill=(170, 138, 78, 255))
        d.chord([cx - r * .85, cy - r * .6, cx + r * .1, cy + r * .5], 190, 320, fill=(200, 170, 106, 255))
        for i in (-.5, .45):
            d.ellipse([cx + i * r - r * .1, cy - r * .2, cx + i * r + r * .1, cy - r * .05], fill=(120, 110, 100, 255))
        cave(d, cx, cy + r * .1, r * .3)
    else:  # forêt
        r = u * .44 * big
        shadow(d, cx + r * .2, cy + r * .45, r, r * .3, 100)
        d.chord([cx - r, cy - r * .6, cx + r, cy + r * .9], 180, 360, fill=(70, 96, 50, 255))
        for ox in (-.55, 0, .55):
            rr = r * .32
            d.ellipse([cx + ox * r - rr, cy - r * .55 - rr, cx + ox * r + rr, cy - r * .55 + rr * .7], fill=(40, 100, 44, 255))
            d.ellipse([cx + ox * r - rr * .6, cy - r * .55 - rr * .8, cx + ox * r, cy - r * .55], fill=(80, 140, 64, 255))
        cave(d, cx, cy + r * .1, r * .3)
    badge(d, cx, cy, u, lvl)

BOSS = ['Triton', 'Cyclope', 'Colisée', 'Dragon vert', 'Dragon rouge', 'Bête noire', 'Gorgone', 'Guerrier']
BOSSC = [(40, 110, 170), (150, 90, 50), (190, 150, 80), (50, 140, 70), (180, 40, 40), (60, 50, 50), (110, 150, 90), (170, 60, 40)]
def symbol(d, cx, cy, r, kind, col):
    w = max(2, int(r * .16))
    if kind == 0:   # trident
        d.line([cx, cy - r * .7, cx, cy + r * .7], fill=col, width=w)
        d.arc([cx - r * .45, cy - r * .95, cx + r * .45, cy - r * .1], 0, 180, fill=col, width=w)
        for ox in (-.45, 0, .45):
            d.polygon([(cx + ox * r, cy - r * .85), (cx + ox * r - r * .1, cy - r * .55), (cx + ox * r + r * .1, cy - r * .55)], fill=col)
    elif kind == 1:  # œil unique
        d.ellipse([cx - r * .6, cy - r * .35, cx + r * .6, cy + r * .35], fill=(250, 245, 230, 255), outline=col, width=w)
        d.ellipse([cx - r * .2, cy - r * .2, cx + r * .2, cy + r * .2], fill=col)
    elif kind == 2:  # arcades
        for i in range(3):
            x = cx - r * .5 + i * r * .5
            d.arc([x - r * .2, cy - r * .4, x + r * .2, cy], 180, 360, fill=col, width=w)
            d.line([x - r * .2, cy - r * .2, x - r * .2, cy + r * .45], fill=col, width=w)
            d.line([x + r * .2, cy - r * .2, x + r * .2, cy + r * .45], fill=col, width=w)
        d.line([cx - r * .75, cy + r * .45, cx + r * .75, cy + r * .45], fill=col, width=w)
    elif kind in (3, 4):  # ailes
        for sgn in (-1, 1):
            d.polygon([(cx, cy), (cx + sgn * r * .8, cy - r * .6), (cx + sgn * r * .65, cy - r * .1),
                       (cx + sgn * r * .8, cy + r * .2), (cx + sgn * r * .3, cy + r * .2)], fill=col)
        d.ellipse([cx - r * .15, cy - r * .5, cx + r * .15, cy + r * .5], fill=col)
    elif kind == 5:  # patte
        d.ellipse([cx - r * .35, cy - r * .05, cx + r * .35, cy + r * .5], fill=col)
        for ox, oy in ((-.45, -.25), (-.15, -.5), (.15, -.5), (.45, -.25)):
            d.ellipse([cx + ox * r - r * .14, cy + oy * r - r * .14, cx + ox * r + r * .14, cy + oy * r + r * .14], fill=col)
    elif kind == 6:  # serpent
        pts = [(cx - r * .6 + i * r * .12, cy + math.sin(i * .9) * r * .35) for i in range(11)]
        d.line(pts, fill=col, width=w + 2, joint='curve')
        d.ellipse([pts[-1][0] - r * .14, pts[-1][1] - r * .14, pts[-1][0] + r * .14, pts[-1][1] + r * .14], fill=col)
    else:  # épée
        d.line([cx, cy - r * .75, cx, cy + r * .4], fill=col, width=w)
        d.line([cx - r * .35, cy + r * .25, cx + r * .35, cy + r * .25], fill=col, width=w)
        d.line([cx, cy + r * .4, cx, cy + r * .7], fill=col, width=w + 1)

def boss(d, cx, cy, u, kind, lvl, grey=False):
    r = u * .5
    shadow(d, cx + r * .15, cy + r * .9, r * .9, r * .3, 110)
    base = (120, 120, 124) if grey else BOSSC[kind]
    d.ellipse([cx - r - SS, cy - r - SS, cx + r + SS, cy + r + SS], fill=(30, 24, 18, 255))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=base + (255,), outline=(150, 150, 150, 255) if grey else (240, 200, 100, 255), width=SS)
    d.ellipse([cx - r * .75, cy - r * .85, cx + r * .2, cy - r * .2], fill=(255, 255, 255, 50))
    symbol(d, cx, cy, r * .78, kind, (235, 235, 235, 255) if grey else (255, 244, 220, 255))
    badge(d, cx, cy, u, lvl)

VERTU = [(80, 200, 90), (220, 60, 50), (235, 200, 60), (60, 110, 230), (170, 80, 220), (70, 210, 220), (240, 140, 40), (90, 90, 90)]
def shrine(d, cx, cy, u, col):
    shadow(d, cx, cy + u * .3, u * .28, u * .1, 110)
    d.polygon([(cx - u * .2, cy + u * .3), (cx + u * .2, cy + u * .3), (cx + u * .12, cy + u * .08), (cx - u * .12, cy + u * .08)], fill=(200, 196, 186, 255))
    for rr, a in ((.42, 45), (.32, 90), (.22, 255)):
        r = u * rr
        d.ellipse([cx - r, cy - u * .12 - r, cx + r, cy - u * .12 + r], fill=col + (a,))
    d.ellipse([cx - u * .1, cy - u * .26, cx - u * .01, cy - u * .17], fill=(255, 255, 255, 210))

def ruins(d, cx, cy, u):
    shadow(d, cx, cy + u * .18, u * .36, u * .12, 90)
    for ox, h in ((-.24, .3), (-.06, .18), (.12, .26), (.28, .12)):
        x = cx + ox * u
        d.polygon([(x - u * .07, cy + u * .15), (x + u * .07, cy + u * .15), (x + u * .07, cy + u * .15 - h * u * .8),
                   (x, cy + u * .15 - h * u), (x - u * .07, cy + u * .15 - h * u * .7)], fill=(150, 140, 126, 255), outline=(90, 80, 70, 255))

def objet(d, cx, cy, u, v):
    if v == 1001:
        d.ellipse([cx - u * .3, cy - u * .18, cx + u * .3, cy + u * .18], outline=(240, 200, 90, 255), width=max(2, int(u * .08)))
        d.ellipse([cx - u * .2, cy - u * .11, cx + u * .2, cy + u * .11], fill=(120, 200, 255, 120))
    elif v == 1002:
        shadow(d, cx, cy + u * .2, u * .25, u * .08)
        d.polygon([(cx - u * .18, cy + u * .2), (cx - u * .12, cy - u * .3), (cx + u * .1, cy - u * .34), (cx + u * .18, cy + u * .2)], fill=(140, 140, 146, 255), outline=(70, 70, 76, 255))
    else:
        shadow(d, cx, cy + u * .25, u * .22, u * .08)
        for ox, h in ((-.1, .4), (.08, .55), (.2, .3)):
            x = cx + ox * u
            d.polygon([(x - u * .08, cy + u * .22), (x, cy + u * .22 - h * u), (x + u * .08, cy + u * .22)], fill=(90, 180, 255, 255), outline=(30, 80, 160, 255))

# ---------------------------------------------------------------- placement
sprites = []   # (y, x, fonction)
counts = {}
def add(key, y, x, fn):
    sprites.append((y, x, fn)); counts[key] = counts.get(key, 0) + 1

for yy in range(N):
    for xx in range(N):
        cx, cy = (xx + .5) * P, (yy + .5) * P
        v = int(cl[yy, xx]); t = cls[yy, xx]
        if t == 'foret':
            for _ in range(4):
                tx, ty = cx + rnd.uniform(-.38, .38) * P, cy + rnd.uniform(-.3, .38) * P
                fn = tree_pine if rnd.random() < .35 else tree_round
                sprites.append((ty, tx, (lambda fn, tx, ty: lambda: fn(d, tx, ty, P))(fn, tx, ty)))
        elif t == 'colline':
            sprites.append((cy + P * .2, cx, (lambda cx, cy: lambda: hill(d, cx, cy + P * .2, P))(cx, cy)))
        elif t == 'montagne':
            for _k in range(2):
                big = rnd.uniform(1.0, 1.5); ox, oy = rnd.uniform(-.3, .3) * P, rnd.uniform(-.2, .3) * P
                sprites.append((cy + oy + P * .2, cx + ox, (lambda cx, cy, b: lambda: mountain(d, cx, cy, P, b))(cx + ox, cy + oy + P * .15, big)))
        if TERRAIN: continue
        if 1411 <= v <= 1418:
            size = 7 - (v - 1411) if v < 1418 else 7
            add('Ville spéciale' if v == 1418 else 'Ville', cy + P * .3, cx, (lambda cx, cy, s_, sp: lambda: town(d, cx, cy, P, s_, sp))(cx, cy, size, v == 1418))
        elif 1419 <= v <= 1426:
            size = 7 - (v - 1419) if v < 1426 else 7
            add('Château spécial' if v == 1426 else 'Château', cy + P * .3, cx, (lambda cx, cy, s_, sp: lambda: castle(d, cx, cy + P * .1, P, s_, sp))(cx, cy, size, v == 1426))
        elif 1661 <= v <= 1686:
            add('Ruines', cy + P * .3, cx, (lambda cx, cy: lambda: ruins(d, cx, cy, P))(cx, cy))
        elif 1557 <= v <= 1574:
            add('Sanctuaire', cy + P * .3, cx, (lambda cx, cy, c_: lambda: shrine(d, cx, cy, P, c_))(cx, cy, VERTU[(v - 1557) % 10 % 8]))
        elif v in (1001, 1002, 1003):
            add({1001: 'Anneau doré', 1002: 'Pierre grise', 1003: 'Cristal bleu'}[v], cy + P * .3, cx, (lambda cx, cy, v: lambda: objet(d, cx, cy, P, v))(cx, cy, v))
        nv = int(nl[yy, xx])
        if nv >= 1427:
            row, col = divmod(nv - 1427, 10)
            Y = cy + P * .45
            if 8 <= row <= 11 and not SANS_DONJONS:
                kind = {8: 'eau', 9: 'foret', 10: 'montagne', 11: 'colline'}[row]
                add({'eau': "Donjon d'eau", 'foret': 'Donjon de forêt', 'montagne': 'Donjon de montagne', 'colline': 'Donjon de colline'}[kind], Y, cx,
                    (lambda cx, cy, k_, l: lambda: dungeon(d, cx, cy, P, k_, l))(cx, cy, kind, col + 1))
            elif 8 <= row <= 11:
                pass
            elif row <= 7:
                add('Boss ' + BOSS[row], Y, cx, (lambda cx, cy, k_, l: lambda: boss(d, cx, cy, P, k_, l))(cx, cy, row, col + 1))
            elif row == 12 and col <= 7:
                add('Boss gris ' + BOSS[col], Y, cx, (lambda cx, cy, k_: lambda: boss(d, cx, cy, P, k_, 0, True))(cx, cy, col))
            elif row in (13, 14):
                add('Sanctuaire', Y, cx, (lambda cx, cy, c_: lambda: shrine(d, cx, cy, P, c_))(cx, cy, VERTU[col]))

for _, _, fn in sorted(sprites, key=lambda s: (s[0], s[1])):
    fn()

img = img.convert('RGB').resize((N * S, N * S), Image.LANCZOS)
if TERRAIN:
    img.save(OUT, quality=80, method=6); print('terrain', OUT); sys.exit()

# ---------------------------------------------------------------- cadre et légende
M, LEG = 46, 360
out = Image.new('RGB', (N * S + 2 * M + LEG, N * S + 2 * M), (28, 25, 22))
out.paste(img, (M, M))
o = ImageDraw.Draw(out, 'RGBA')
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12)
fb = ImageFont.truetype(FB, 22)
for i in range(0, N + 1, 10):
    o.text((M + i * S, M - 10), str(X0 + i), fill=(225, 212, 186), font=f, anchor='mb')
    o.text((M - 8, M + i * S), str(Y0 + i), fill=(225, 212, 186), font=f, anchor='rm')
o.rectangle([M - 3, M - 3, M + N * S + 2, M + N * S + 2], outline=(150, 120, 70), width=2)
o.rectangle([M - 7, M - 7, M + N * S + 6, M + N * S + 6], outline=(200, 168, 104), width=1)

lx, ly = M + N * S + 34, M
o.text((lx, ly), 'Continent 11', fill=(244, 222, 168), font=fb); ly += 34
o.text((lx, ly), 'x 100-199 · y 100-199', fill=(200, 190, 170), font=f); ly += 34

def icon(fn, *a):
    u = 40 * SS
    t = Image.new('RGBA', (u, u), (0, 0, 0, 0))
    dd = ImageDraw.Draw(t, 'RGBA')
    fn(dd, u / 2, u / 2, u, *a)
    return t.resize((40, 40), Image.LANCZOS)

def ic_trees(dd, cx, cy, u):
    tree_pine(dd, cx - u * .18, cy + u * .1, u); tree_round(dd, cx + u * .15, cy + u * .15, u)

tot = lambda pre: sum(v for k_, v in counts.items() if k_.startswith(pre))
rows = [
    ('Ville', icon(town, 6), counts.get('Ville', 0)),
    ('Ville spéciale', icon(town, 7, True), counts.get('Ville spéciale', 0)),
    ('Château', icon(castle, 5), counts.get('Château', 0)),
    ('Château spécial', icon(castle, 6, True), counts.get('Château spécial', 0)),
    ('Boss', icon(boss, 0, 0), tot('Boss ') - tot('Boss gris')),
    ('Boss gris', icon(boss, 0, 0, True), tot('Boss gris')),
    ('Sanctuaire', icon(shrine, VERTU[4]), counts.get('Sanctuaire', 0)),
    ('Ruines', icon(ruins), counts.get('Ruines', 0)),
    ('Anneau doré', icon(objet, 1001), counts.get('Anneau doré', 0)),
    ('Pierre grise', icon(objet, 1002), counts.get('Pierre grise', 0)),
    ('Cristal bleu', icon(objet, 1003), counts.get('Cristal bleu', 0)),
    ('Forêt', icon(ic_trees), None),
    ('Colline', icon(lambda dd, cx, cy, u: hill(dd, cx, cy + u * .15, u)), None),
    ('Montagne', icon(lambda dd, cx, cy, u: mountain(dd, cx, cy + u * .2, u * .8)), None),
]
for name, ic, cnt in rows:
    out.paste(ic, (lx, ly), ic)
    o.text((lx + 50, ly + 20), name, fill=(232, 224, 206), font=f, anchor='lm')
    if cnt is not None:
        o.text((lx + LEG - 70, ly + 20), str(cnt), fill=(244, 222, 168), font=f, anchor='rm')
    ly += 44
ly += 8
# badge de niveau
for i, l in enumerate((3, 6, 9)):
    t = Image.new('RGBA', (80, 80), (0, 0, 0, 0)); badge(ImageDraw.Draw(t, 'RGBA'), 40 - 80 * .24, 40 - 80 * .2, 80, l)
    t = t.resize((40, 40), Image.LANCZOS); out.paste(t, (lx + i * 34, ly), t)
o.text((lx + 110, ly + 20), 'niveau 1-4 / 5-7 / 8-10', fill=(200, 190, 170), font=fs, anchor='lm'); ly += 50
o.text((lx, ly), 'Boss par type', fill=(244, 222, 168), font=f); ly += 22
for i, nm in enumerate(BOSS):
    a, b = counts.get('Boss ' + nm, 0), counts.get('Boss gris ' + nm, 0)
    if a or b:
        ic = icon(boss, i, 0)
        ic = ic.resize((26, 26), Image.LANCZOS); out.paste(ic, (lx, ly), ic)
        o.text((lx + 34, ly + 13), f'{nm} : {a}' + (f'  (+{b} gris)' if b else ''), fill=(210, 200, 180), font=fs, anchor='lm')
        ly += 30

out.save(OUT, optimize=True)
print(counts)
