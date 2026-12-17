#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

A hopeless little red twin-bell alarm clock has thrown everything at waking
an impossibly sleepy orange cat, and is losing. Drawn entirely with Pillow
on a 2048x2048 supersampled RGBA canvas, downscaled to 1024.

Deterministic: seeded random only; no time, no network.
"""

import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

S = 2048
OUT = 1024

# ---------------------------------------------------------------- palette ---
WALL_TOP = (20, 50, 72)
WALL_MID = (58, 98, 108)
WALL_LOW = (233, 176, 130)
PEACH = (246, 201, 156)
FLOOR_A = (138, 84, 52)
FLOOR_B = (102, 58, 35)
FLOOR_DARK = (66, 36, 22)
INKA = (54, 34, 22)
RUG_D = (150, 74, 58)
RUG_M = (196, 112, 92)
RUG_C = (230, 203, 168)
CAT_D = (176, 86, 34)
CAT_B = (228, 130, 54)
CAT_L = (246, 166, 88)
CAT_HL = (250, 196, 126)
CREAM = (248, 230, 202)
PINK = (232, 138, 132)
DEEP_PINK = (204, 96, 102)
RED_D = (126, 24, 30)
RED = (192, 38, 42)
RED_L = (232, 82, 68)
BRASS = (214, 160, 66)
BRASS_L = (246, 210, 130)
FACE = (246, 236, 214)
WHITE = (255, 250, 240)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def vgrad(w, h, stops):
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= t <= p1:
                k = (t - p0) / max(1e-6, p1 - p0)
                d.line([(0, y), (w, y)], fill=lerp(c0, c1, k) + (255,))
                break
    return img


def blank(w=S, h=S):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def blur_onto(base, lay, radius=18, opacity=255):
    lay = lay.filter(ImageFilter.GaussianBlur(radius))
    if opacity < 255:
        a = lay.getchannel("A").point(lambda v: v * opacity // 255)
        lay.putalpha(a)
    base.alpha_composite(lay)


def soft_ellipse(base, box, color, radius=40, opacity=255):
    lay = blank()
    d = ImageDraw.Draw(lay)
    d.ellipse(box, fill=color + (255,))
    blur_onto(base, lay, radius, opacity)


def glow_ellipse(base, box, color, radius=60, opacity=90):
    lay = blank()
    d = ImageDraw.Draw(lay)
    d.ellipse(box, fill=color + (255,))
    blur_onto(base, lay, radius, opacity)


def rrect(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def motion_arcs(d, cx, cy, radii, a0, a1, color, width=6):
    for r in radii:
        d.arc([cx - r, cy - r, cx + r, cy + r], a0, a1, fill=color, width=width)


def grain(img, seed, strength=10):
    rnd = random.Random(seed)
    w = 256
    n = Image.new("L", (w, w))
    px = n.load()
    for y in range(w):
        for x in range(w):
            px[x, y] = max(0, min(255, 128 + int(rnd.gauss(0, 34))))
    n = n.resize((img.width, img.height), Image.BILINEAR)
    a = n.point(lambda v: min(strength, abs(v - 128) * strength // 96))
    overlay = Image.merge("RGBA", (n, n, n, a))
    img.alpha_composite(overlay)


def speckle(img, seed, count, color, alpha_lo=30, alpha_hi=120, size=2, radius=1):
    rnd = random.Random(seed)
    lay = blank(img.width, img.height)
    d = ImageDraw.Draw(lay)
    for _ in range(count):
        x = rnd.randint(0, img.width - 1)
        y = rnd.randint(0, img.height - 1)
        s = rnd.randint(1, size)
        d.ellipse([x, y, x + s, y + s], fill=color + (rnd.randint(alpha_lo, alpha_hi),))
    blur_onto(img, lay, radius)


def vignette(img, strength=70):
    w = 256
    m = Image.new("L", (w, w))
    px = m.load()
    for y in range(w):
        for x in range(w):
            dx = (x / (w - 1) - 0.5) * 2.0
            dy = (y / (w - 1) - 0.5) * 2.0
            rr = min(1.0, math.sqrt(dx * dx + dy * dy) / 1.28)
            px[x, y] = int(strength * rr * rr)
    m = m.resize((img.width, img.height), Image.BILINEAR)
    dark = Image.new("RGBA", (img.width, img.height), (12, 8, 6, 0))
    dark.putalpha(m)
    img.alpha_composite(dark)


# -------------------------------------------------------------- background ---
def draw_window(base):
    lay = blank()
    d = ImageDraw.Draw(lay)

    cx, top, rx = 1610, 205, 288
    sill = 800
    frame = (cx - rx, top, cx + rx, sill)

    glow_ellipse(lay, (cx - 470, top - 200, cx + 470, sill + 260), (255, 202, 138), 120, 70)

    # sunrise inside the arch
    inner = blank()
    vgrad_h = sill - top
    sky = vgrad(rx * 2, inner.height, [(0.0, (255, 226, 168)), (0.55, (255, 190, 122)), (1.0, (250, 160, 108))])
    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    md.pieslice([frame[0], top, frame[2], top + rx * 2], 180, 360, fill=255)
    md.rectangle([frame[0], top + rx, frame[2], sill], fill=255)
    inner.alpha_composite(sky, (frame[0], top))
    lay.paste(inner, (0, 0), mask)

    # sun disc + haze
    sun = (cx + 40, 610)
    glow_ellipse(lay, (sun[0] - 230, sun[1] - 230, sun[0] + 230, sun[1] + 230), (255, 234, 180), 90, 120)
    d.ellipse([sun[0] - 118, sun[1] - 118, sun[0] + 118, sun[1] + 118], fill=(255, 241, 196, 235))
    d.ellipse([sun[0] - 150, sun[1] - 150, sun[0] + 150, sun[1] + 150], outline=(255, 246, 214, 120), width=10)

    # distant cloud bands
    for (bx, by, bw, bh) in [(1400, 560, 250, 34), (1720, 700, 240, 30), (1470, 730, 190, 24)]:
        d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=bh // 2, fill=(255, 236, 208, 130))

    # frame
    d.pieslice([frame[0] - 34, top - 34, frame[2] + 34, top + rx * 2 + 34], 180, 360, outline=(226, 208, 178, 255), width=32)
    d.line([(frame[0] - 34, top + rx + 34), (frame[0] - 34, sill)], fill=(226, 208, 178, 255), width=32)
    d.line([(frame[2] + 34, top + rx + 34), (frame[2] + 34, sill)], fill=(226, 208, 178, 255), width=32)
    d.rectangle([frame[0] - 60, sill - 6, frame[2] + 60, sill + 44], fill=(232, 214, 184, 255))
    d.rectangle([frame[0] - 70, sill + 40, frame[2] + 70, sill + 62], fill=(198, 176, 146, 255))

    # mullions
    d.line([(cx, top + 20), (cx, sill)], fill=(228, 210, 180, 240), width=20)
    d.line([(frame[0], top + rx + 60), (frame[2], top + rx + 60)], fill=(228, 210, 180, 240), width=20)
    d.line([(frame[0], top + rx + 210), (frame[2], top + rx + 210)], fill=(222, 203, 173, 210), width=14)

    blur_onto(base, lay, 10, 250)


def draw_rays(base):
    lay = blank()
    d = ImageDraw.Draw(lay)
    ox, oy = 1610, 470
    for i, (ang, wdt, al) in enumerate([(150, 150, 34), (162, 110, 26), (138, 90, 22), (174, 170, 22)]):
        a = math.radians(ang)
        p1 = (ox + math.cos(a) * 1600, oy + math.sin(a) * 1600)
        spread = math.radians(wdt / 6.0)
        p2 = (ox + math.cos(a + spread) * 1500, oy + math.sin(a + spread) * 1500)
        d.polygon([(ox, oy), p1, p2], fill=(255, 219, 164, al))
    blur_onto(base, lay, 46, 240)


def draw_far_left(base):
    lay = blank()
    d = ImageDraw.Draw(lay)
    # picture frames, far and soft
    for (x, y, w, h) in [(210, 250, 240, 190), (545, 170, 180, 140)]:
        d.rectangle([x, y, x + w, y + h], fill=(34, 62, 76, 220), outline=(150, 150, 138, 180), width=12)
        d.rectangle([x + 26, y + 26, x + w - 26, y + h - 26], fill=(62, 96, 104, 220))
    # hanging bunting
    pts = [(20, 170), (180, 210), (350, 230), (520, 222), (700, 190), (860, 150)]
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=(70, 88, 88, 200), width=8)
    flags = [(70, 196, (196, 88, 80)), (222, 216, (230, 196, 130)), (382, 226, (110, 140, 138)),
             (540, 216, (202, 120, 96)), (720, 176, (224, 180, 120))]
    for (x, y, c) in flags:
        d.polygon([(x - 52, y), (x + 52, y), (x, y + 86)], fill=c + (210,))
    blur_onto(base, lay, 16, 210)


def draw_floor_and_rug(base):
    floor_top = 1550
    floor = blank()
    d = ImageDraw.Draw(floor)
    d.rectangle([0, floor_top, S, S], fill=FLOOR_A + (255,))
    vg = vgrad(S, S - floor_top, [(0.0, (156, 100, 62)), (1.0, (96, 54, 34))])
    floor.paste(vg, (0, floor_top))
    d = ImageDraw.Draw(floor)
    # planks
    for i, y in enumerate(range(floor_top + 60, S, 118)):
        d.line([(0, y), (S, y)], fill=(78, 44, 28, 150), width=5)
        off = (i * 233) % 420
        for x in range(-off, S, 420):
            d.line([(x, y), (x, y + 118)], fill=(78, 44, 28, 110), width=4)
    # baseboard shadow line
    d.rectangle([0, floor_top - 26, S, floor_top + 8], fill=(36, 26, 20, 170))
    d.line([(0, floor_top - 24), (S, floor_top - 24)], fill=(238, 196, 150, 90), width=6)
    base.alpha_composite(floor)

    # contact falloff under everything
    soft_ellipse(base, (-160, 1620, 1180, 2010), (40, 22, 14), 90, 90)

    # rug
    rug = blank()
    d = ImageDraw.Draw(rug)
    cx, cy, rx, ry = 1215, 1735, 795, 425
    rings = [
        (1.00, RUG_D), (0.93, RUG_C), (0.87, (168, 92, 74)), (0.80, RUG_C),
        (0.73, (186, 112, 88)), (0.66, (224, 196, 162)), (0.59, RUG_M),
        (0.52, (238, 208, 172)), (0.45, (176, 98, 78)), (0.38, RUG_C),
        (0.30, (206, 140, 112)),
    ]
    for k, c in rings:
        d.ellipse([cx - rx * k, cy - ry * k, cx + rx * k, cy + ry * k], fill=c + (255,))

    # braided stitch arcs on cream bands
    rnd = random.Random(7)
    for k in (0.965, 0.905, 0.835, 0.765, 0.695, 0.625, 0.485, 0.415):
        for a in range(0, 360, 7):
            aa = math.radians(a)
            x1 = cx + math.cos(aa) * rx * k
            y1 = cy + math.sin(aa) * ry * k
            x2 = cx + math.cos(aa + 0.05) * rx * k
            y2 = cy + math.sin(aa + 0.05) * ry * k
            d.line([(x1, y1), (x2, y2)], fill=(150, 116, 88, 90), width=4)
    # rug fringe
    for a in range(0, 360, 5):
        aa = math.radians(a)
        x1 = cx + math.cos(aa) * rx
        y1 = cy + math.sin(aa) * ry
        x2 = cx + math.cos(aa) * (rx + 26)
        y2 = cy + math.sin(aa) * (ry + 26)
        d.line([(x1, y1), (x2, y2)], fill=(188, 156, 120, 160), width=5)

    # degrade rim of the rug
    rim = Image.new("L", (S, S), 0)
    rd = ImageDraw.Draw(rim)
    rd.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255)
    rim = rim.filter(ImageFilter.GaussianBlur(28))
    rug.putalpha(ImageChops.multiply(rug.getchannel("A"), rim))
    base.alpha_composite(rug)


# --------------------------------------------------------------------- cat ---
def stroke(d, pts, color, width, closed=False):
    d.line(pts, fill=color, width=width, joint="curve")
    r = width // 2
    for (x, y) in pts:
        d.ellipse([x - r, y - r, x + r, y + r], fill=color)


def fur(d, box, base_c, hi=None, lo=None, outline=None):
    """Ellipse blob with a soft light side and darker underside."""
    if hi:
        d.ellipse(box, fill=hi + (255,))
        inset = (box[0] + 26, box[1] + 30, box[2] - 22, box[3] - 34)
        d.ellipse(inset, fill=base_c + (255,))
    else:
        d.ellipse(box, fill=base_c + (255,))
    if lo:
        w = box[2] - box[0]
        h = box[3] - box[1]
        d.ellipse([box[0] + w * 0.16, box[3] - h * 0.58, box[2] - w * 0.10, box[3] - h * 0.02],
                  fill=lo + (255,))
    if outline:
        d.ellipse(box, outline=outline + (170,), width=6)


def draw_tail(base):
    lay = blank()
    d = ImageDraw.Draw(lay)
    cx, cy, rx, ry = 1562, 1515, 358, 232
    outer, inner, dark = [], [], []
    n = 90
    for i in range(n + 1):
        t = i / n
        a = math.radians(8 + t * 214)
        wob = 1.0 + 0.06 * math.sin(t * 9.0)
        x = cx + math.cos(a) * rx * wob
        y = cy + math.sin(a) * ry * wob
        outer.append((x, y))
    stroke(d, outer, CAT_D + (255,), 92)
    stroke(d, outer, CAT_B + (255,), 74)
    stroke(d, [(x - 10, y - 14) for x, y in outer], CAT_L + (255,), 34)
    # tail rings
    for t in (0.12, 0.3, 0.48, 0.66, 0.84):
        i = int(t * n)
        x, y = outer[i]
        x2, y2 = outer[min(n, i + 4)]
        d.line([(x, y), (x2, y2)], fill=(176, 88, 38, 235), width=64)
    # tip
    tip = outer[-1]
    d.ellipse([tip[0] - 54, tip[1] - 54, tip[0] + 54, tip[1] + 54], fill=CAT_D + (255,))
    blur_onto(base, lay, 3, 255)


def draw_cat(base):
    shadow = blank()
    sd = ImageDraw.Draw(shadow)
    sd.ellipse([930, 1500, 1980, 1930], fill=(44, 22, 12, 255))
    blur_onto(base, shadow, 80, 120)

    draw_tail(base)

    body = blank()
    d = ImageDraw.Draw(body)
    # torso, curled on its side, belly up a touch
    fur(d, (1180, 1225, 1955, 1730), CAT_B, CAT_L, CAT_D, INKA)
    # cream belly
    d.ellipse([1405, 1390, 1800, 1705], fill=CREAM + (255,))
    d.ellipse([1460, 1445, 1735, 1680], fill=(252, 238, 216, 255))
    # body stripes
    for i, x in enumerate(range(1290, 1900, 108)):
        y0 = 1255 + (i % 3) * 14
        pts = [(x, y0), (x + 26, y0 + 95), (x + 6, y0 + 185)]
        stroke(d, pts, (186, 96, 42, 210), 22)
    # haunch
    d.ellipse([1690, 1380, 1955, 1715], fill=CAT_B + (255,))
    d.ellipse([1720, 1420, 1915, 1685], fill=CAT_L + (90,))
    blur_onto(base, body, 16, 255)

    # hind paw with toe beans, near lower right of body
    paw = blank()
    d = ImageDraw.Draw(paw)
    d.ellipse([1638, 1570, 1852, 1732], fill=CREAM + (255,))
    d.ellipse([1652, 1582, 1840, 1716], fill=(252, 238, 216, 255))
    d.ellipse([1692, 1612, 1782, 1690], fill=PINK + (255,))
    for (bx, by) in [(1668, 1612), (1712, 1596), (1772, 1600), (1812, 1622)]:
        d.ellipse([bx - 22, by - 20, bx + 22, by + 20], fill=DEEP_PINK + (255,))
    base.alpha_composite(paw.filter(ImageFilter.GaussianBlur(2)))

    head = blank()
    d = ImageDraw.Draw(head)
    hb = (1012, 1048, 1592, 1628)
    fur(d, hb, CAT_B, CAT_L, CAT_D, INKA)
    # muzzle
    d.ellipse([1205, 1330, 1425, 1498], fill=CREAM + (255,))
    d.ellipse([1230, 1352, 1400, 1478], fill=(252, 240, 220, 255))
    # head stripes
    for (x0, y0, x1, y1) in [(1180, 1075, 1206, 1170), (1275, 1055, 1288, 1160),
                             (1370, 1056, 1362, 1162), (1462, 1080, 1438, 1180)]:
        stroke(d, [(x0, y0), (x1, y1)], (186, 96, 42, 200), 20)
    base.alpha_composite(head.filter(ImageFilter.GaussianBlur(2)))

    # rim light along head/body right edge (sunrise)
    rim = blank()
    d = ImageDraw.Draw(rim)
    d.arc([1050, 1095, 1560, 1596], 292, 60, fill=(255, 216, 150, 210), width=14)
    d.arc([1240, 1260, 1940, 1720], 292, 30, fill=(255, 210, 140, 150), width=12)
    blur_onto(base, rim, 7, 200)

    face = blank()
    d = ImageDraw.Draw(face)
    # two clean blissful closed eyes
    d.arc([1148, 1248, 1266, 1356], 200, 340, fill=(88, 48, 28, 255), width=12)
    d.arc([1354, 1248, 1472, 1356], 200, 340, fill=(88, 48, 28, 255), width=12)
    # soft pink nose with a short philtrum
    d.polygon([(1288, 1366), (1340, 1366), (1314, 1392)], fill=DEEP_PINK + (255,))
    d.line([(1314, 1392), (1314, 1410)], fill=(110, 62, 38, 255), width=6)
    # content little smile
    d.arc([1268, 1388, 1316, 1432], 10, 170, fill=(110, 62, 38, 255), width=8)
    d.arc([1312, 1388, 1360, 1432], 10, 170, fill=(110, 62, 38, 255), width=8)
    # whiskers
    for s in (-1, 1):
        bx = 1314 + s * 30
        for k, (dy, ln) in enumerate([(-22, 250), (2, 280), (26, 240)]):
            d.line([(bx, 1398), (bx + s * ln, 1398 + dy)], fill=(250, 238, 220, 230), width=5)
    blur_onto(base, face, 2, 255)

    # upright ear (far side)
    ear = blank()
    d = ImageDraw.Draw(ear)
    d.polygon([(1408, 1112), (1502, 916), (1600, 1128)], fill=CAT_B + (255,))
    d.polygon([(1448, 1108), (1502, 972), (1566, 1120)], fill=(236, 160, 138, 255))
    d.line([(1408, 1112), (1502, 916)], fill=INKA + (150,), width=6)
    d.line([(1502, 916), (1600, 1128)], fill=INKA + (150,), width=6)
    base.alpha_composite(ear.filter(ImageFilter.GaussianBlur(2)))

    # near ear folded flat: a soft rounded flap over the top-left of the head
    fold = blank()
    d = ImageDraw.Draw(fold)
    d.ellipse([1016, 1032, 1208, 1190], fill=CAT_D + (255,))
    d.ellipse([1038, 1050, 1186, 1168], fill=CAT_B + (255,))
    d.arc([1016, 1032, 1208, 1190], 150, 340, fill=(150, 74, 34, 230), width=10)
    base.alpha_composite(fold.filter(ImageFilter.GaussianBlur(2)))

    # other paw flopped out in front on the rug
    paw2 = blank()
    d = ImageDraw.Draw(paw2)
    d.ellipse([938, 1502, 1198, 1686], fill=CAT_B + (255,))
    d.ellipse([958, 1518, 1176, 1668], fill=CAT_L + (255,))
    d.ellipse([984, 1602, 1156, 1670], fill=CREAM + (255,))
    for k in range(3):
        d.line([(1032 + k * 40, 1560), (1044 + k * 40, 1650)], fill=(206, 126, 72, 190), width=6)
    base.alpha_composite(paw2.filter(ImageFilter.GaussianBlur(2)))


def draw_bubbles(base):
    lay = blank()
    for (x, y, r, a) in [(1216, 1236, 30, 64), (1120, 1118, 46, 62),
                         (1018, 962, 66, 58), (890, 776, 92, 48)]:
        d = ImageDraw.Draw(lay)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(226, 244, 255, a))
        d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 255, 255, min(200, a * 2)), width=4)
        d.ellipse([x - r * 0.55, y - r * 0.6, x - r * 0.05, y - r * 0.18],
                  fill=(255, 255, 255, min(150, a * 2)))
    blur_onto(base, lay, 3, 255)


# ------------------------------------------------------------------ clock ---
def draw_sweat(d, cx, cy, s, color):
    d.ellipse([cx - s * 0.62, cy - s * 0.3, cx + s * 0.62, cy + s * 0.82], fill=color)
    d.polygon([(cx, cy - s * 1.5), (cx - s * 0.52, cy + s * 0.1), (cx + s * 0.52, cy + s * 0.1)], fill=color)


def clock_sprite():
    W, H = 1400, 1400
    spr = blank(W, H)
    d = ImageDraw.Draw(spr)
    bcx, bcy, br = 560, 700, 206

    # little legs with feet, one straining off the ground
    d.line([(492, 872), (438, 1044)], fill=INKA + (255,), width=26)
    d.line([(624, 872), (676, 1000)], fill=INKA + (255,), width=26)
    d.ellipse([396, 1024, 500, 1078], fill=INKA + (255,))
    d.ellipse([640, 980, 756, 1034], fill=INKA + (255,))

    # handle loop between the bells (drawn first, behind them)
    d.rounded_rectangle([bcx - 30, bcy - 430, bcx + 30, bcy - 322], radius=30, fill=BRASS + (255,))
    d.rounded_rectangle([bcx - 15, bcy - 415, bcx + 15, bcy - 337], radius=15, fill=(0, 0, 0, 0))

    # twin bells seated on top of the body, joined to it by short brass stems
    bell_y = bcy - 300
    for s in (-1, 1):
        bx = bcx + s * 116
        # stem dropping from the bell down onto the clock shell
        d.line([(bx + s * 4, bell_y + 40), (bx + s * 26, bcy - br + 58)],
               fill=BRASS + (255,), width=20)
        d.line([(bx + s * 4, bell_y + 40), (bx + s * 26, bcy - br + 58)],
               fill=BRASS_L + (255,), width=8)
        # bell dome
        d.ellipse([bx - 94, bell_y - 96, bx + 94, bell_y + 70], fill=BRASS + (255,))
        d.ellipse([bx - 72, bell_y - 78, bx + 72, bell_y + 46], fill=BRASS_L + (255,))
        d.arc([bx - 72, bell_y - 78, bx + 72, bell_y + 46], 200, 330,
              fill=(255, 248, 214, 220), width=12)
        # lip / rim flush on the shell
        d.ellipse([bx - 94, bell_y + 44, bx + 94, bell_y + 84], fill=(150, 104, 44, 255))
        d.ellipse([bx - 84, bell_y + 48, bx + 84, bell_y + 78], fill=(200, 150, 66, 255))

    # hammer between the bells, blurred vibe (multiple ghosted positions)
    for (hx, hy, al) in [(bcx - 24, bell_y - 70, 80), (bcx + 2, bell_y - 86, 140),
                         (bcx + 26, bell_y - 68, 70)]:
        d.line([(bcx, bcy - br + 28), (hx, hy)], fill=(90, 64, 40, al), width=14)
        d.ellipse([hx - 22, hy - 20, hx + 26, hy + 24], fill=BRASS_L + (al,))

    # body
    d.ellipse([bcx - br, bcy - br, bcx + br, bcy + br], fill=RED_D + (255,))
    d.ellipse([bcx - br + 8, bcy - br + 6, bcx + br - 8, bcy + br - 12], fill=RED + (255,))
    d.arc([bcx - br + 10, bcy - br + 8, bcx + br - 10, bcy + br - 14], 292, 78, fill=RED_L + (255,), width=22)
    d.arc([bcx - br + 4, bcy - br + 2, bcx + br - 4, bcy + br - 6], 205, 262, fill=(132, 26, 30, 200), width=16)

    # wind-up key on its back (left), spinning
    d.line([(bcx - br - 4, bcy + 10), (bcx - br - 74, bcy + 26)], fill=(120, 78, 40, 255), width=20)
    kx, ky = bcx - br - 100, bcy + 32
    d.ellipse([kx - 12, ky - 44, kx + 12, ky + 44], outline=BRASS + (255,), width=18)
    d.ellipse([kx - 52, ky - 12, kx + 12, ky + 12], outline=BRASS + (255,), width=18)

    # face
    fr = 158
    d.ellipse([bcx - fr, bcy - fr, bcx + fr, bcy + fr], fill=FACE + (255,))
    d.ellipse([bcx - fr, bcy - fr, bcx + fr, bcy + fr], outline=(196, 132, 92, 255), width=10)
    for i in range(12):
        a = math.radians(i * 30)
        r0, r1 = fr - 26, fr - 8
        d.line([(bcx + math.cos(a) * r0, bcy + math.sin(a) * r0),
                (bcx + math.cos(a) * r1, bcy + math.sin(a) * r1)],
               fill=(96, 68, 48, 255), width=7)

    # frantic face: squeezed >_< eyes + wide open shouting mouth
    for s in (-1, 1):
        ex = bcx + s * 64
        ax = ex - s * 46          # outer corner
        nx = ex + s * 8           # inner pinch
        d.line([(ax, bcy - 76), (nx, bcy - 50), (ax, bcy - 24)],
               fill=(70, 40, 28, 255), width=14, joint="curve")
        # strain creases above the squeeze
        d.line([(ex + s * 26, bcy - 98), (ex + s * 48, bcy - 108)],
               fill=(70, 40, 28, 170), width=5)
    # shouting mouth, hands pointing straight down into it
    d.ellipse([bcx - 46, bcy - 12, bcx + 46, bcy + 76], fill=(72, 34, 26, 255))
    d.ellipse([bcx - 33, bcy + 20, bcx + 33, bcy + 66], fill=(206, 96, 104, 255))
    d.ellipse([bcx - 14, bcy + 46, bcx + 14, bcy + 72], fill=(150, 52, 60, 255))

    # hands both near six
    d.line([(bcx, bcy), (bcx - 40, bcy + 96)], fill=(60, 40, 30, 255), width=16)
    d.line([(bcx, bcy), (bcx + 30, bcy + 132)], fill=(60, 40, 30, 255), width=10)
    d.ellipse([bcx - 16, bcy - 16, bcx + 16, bcy + 16], fill=(160, 60, 50, 255))

    # left arm raising a tiny handbell
    d.line([(bcx - 190, bcy + 40), (bcx - 292, bcy - 40), (bcx - 316, bcy - 152)],
           fill=INKA + (255,), width=24)
    hbx, hby = bcx - 320, bcy - 206
    d.polygon([(hbx - 58, hby + 44), (hbx + 58, hby + 44), (hbx, hby - 40)], fill=BRASS + (255,))
    d.ellipse([hbx - 14, hby + 36, hbx + 14, hby + 66], fill=(150, 108, 50, 255))
    d.line([(hbx, hby - 40), (hbx, hby - 82)], fill=(120, 88, 44, 255), width=10)
    motion_arcs(d, hbx, hby - 18, [96, 118, 140], 195, 275, (255, 240, 196, 150), 7)

    # right arm waving a megaphone cone at the cat
    d.line([(bcx + 190, bcy + 20), (bcx + 300, bcy + 60), (bcx + 366, bcy - 40)],
           fill=INKA + (255,), width=24)
    d.ellipse([bcx + 342, bcy - 66, bcx + 398, bcy - 14], fill=INKA + (255,))
    cone = [(bcx + 356, bcy - 40), (bcx + 356, bcy + 24), (bcx + 512, bcy + 78), (bcx + 512, bcy - 104)]
    d.polygon(cone, fill=(230, 168, 70, 255))
    d.polygon([(bcx + 372, bcy - 34), (bcx + 372, bcy + 18), (bcx + 498, bcy + 58), (bcx + 498, bcy - 84)],
              fill=(248, 206, 120, 255))
    d.ellipse([bcx + 496, bcy - 108, bcx + 528, bcy + 82], fill=(170, 112, 48, 255))
    # sound arcs toward the cat
    for i, rr in enumerate([54, 88, 122, 158]):
        d.arc([bcx + 520 - rr, bcy - 14 - rr, bcx + 520 + rr, bcy - 14 + rr], -58, 58,
              fill=(255, 244, 206, 190 - i * 26), width=9)

    # bells ringing: arcs + vibration lines around the seated bells
    motion_arcs(d, bcx - 116, bell_y - 20, [122, 158, 194], 250, 342, (255, 236, 186, 150), 8)
    motion_arcs(d, bcx + 116, bell_y - 20, [122, 158, 194], 198, 290, (255, 236, 186, 150), 8)
    for s in (-1, 1):
        for k in range(3):
            x = bcx + s * (238 + k * 18)
            d.line([(x, bell_y - 116 + k * 30), (x + s * 26, bell_y - 146 + k * 30)],
                   fill=(255, 236, 190, 150), width=6)

    # sweat drops
    for (sx, sy, ss) in [(bcx + 236, bcy - 250, 26), (bcx + 300, bcy - 178, 18),
                         (bcx - 250, bcy - 250, 20), (bcx + 210, bcy - 320, 14)]:
        draw_sweat(d, sx, sy, ss, (196, 226, 246, 210))

    return spr


def draw_clock(base):
    spr = clock_sprite()
    spr = spr.rotate(-16, center=(560, 700), resample=Image.BICUBIC)
    spr = spr.resize((int(1400 * 0.88), int(1400 * 0.88)), Image.LANCZOS)
    bx = 444 - int(560 * 0.88)
    by = 1498 - int(700 * 0.88)
    soft_ellipse(base, (250, 1740, 760, 1900), (40, 20, 12), 60, 130)
    base.alpha_composite(spr, (bx, by))


# ------------------------------------------------------------------ props ---
def draw_props(base):
    lay = blank()
    d = ImageDraw.Draw(lay)

    # fallen toy drum: round red shell with ellipse head + brass hoops
    dx, dy = 806, 1798
    rw, ry, bh = 112, 36, 138
    # side shell (cylinder)
    d.rectangle([dx - rw, dy, dx + rw, dy + bh], fill=(168, 50, 48, 255))
    d.ellipse([dx - rw, dy + bh - ry, dx + rw, dy + bh + ry], fill=(120, 34, 36, 255))
    d.rectangle([dx - rw, dy + 66, dx + rw, dy + bh], fill=(150, 44, 44, 255))
    # brass hoops top and bottom
    d.rectangle([dx - rw, dy + 22, dx + rw, dy + 44], fill=(238, 196, 120, 255))
    d.rectangle([dx - rw, dy + bh - 46, dx + rw, dy + bh - 24], fill=(238, 196, 120, 255))
    # zig-zag lacing on the shell
    zig = [(dx - rw + 4 + i * (rw * 2 - 8) / 8, dy + (48 if i % 2 else 84)) for i in range(9)]
    stroke(d, zig, (246, 214, 150, 200), 7)
    # drum head (ellipse top)
    d.ellipse([dx - rw, dy - ry, dx + rw, dy + ry], fill=(226, 190, 126, 255))
    d.ellipse([dx - rw + 12, dy - ry + 8, dx + rw - 12, dy + ry - 8], fill=(246, 222, 176, 255))
    d.ellipse([dx - rw, dy - ry, dx + rw, dy + ry], outline=(150, 104, 44, 255), width=8)
    # drumstick resting beside it
    d.line([(dx + rw + 54, dy + 118), (dx + rw + 178, dy + 24)], fill=(216, 168, 96, 255), width=14)
    d.ellipse([dx + rw + 170, dy + 6, dx + rw + 200, dy + 36], fill=(236, 196, 120, 255))

    # tipped coffee cup + plate + spill
    cx, cy = 388, 1878
    d.ellipse([cx - 118, cy + 22, cx + 132, cy + 74], fill=(226, 208, 184, 255))
    d.ellipse([cx - 96, cy + 30, cx + 110, cy + 66], fill=(206, 186, 162, 255))
    d.ellipse([cx - 148, cy + 34, cx - 34, cy + 70], fill=(96, 58, 36, 210))
    d.polygon([(cx - 16, cy - 58), (cx + 96, cy - 26), (cx + 84, cy + 34), (cx - 12, cy + 6)], fill=(248, 242, 226, 255))
    d.ellipse([cx + 68, cy - 40, cx + 128, cy + 20], fill=(248, 242, 226, 255))
    d.ellipse([cx + 38, cy - 34, cx + 104, cy + 6], fill=(96, 58, 36, 255))
    d.arc([cx + 72, cy - 6, cx + 130, cy + 46], 270, 90, fill=(248, 242, 226, 255), width=12)

    blur_onto(base, lay, 2, 240)


# ------------------------------------------------------------------- main ---
def main():
    rnd = random.Random(1217)
    img = vgrad(S, S, [(0.0, WALL_TOP), (0.34, WALL_MID), (0.62, WALL_LOW), (0.78, PEACH)])

    # faint far-wall texture
    speckle(img, 11, 900, (255, 232, 200), 12, 40, 3, 2)

    draw_window(img)
    draw_rays(img)
    draw_far_left(img)
    draw_floor_and_rug(img)

    # warm sunrise bloom on the right, cool on the left
    glow_ellipse(img, (1260, 40, 2100, 900), (255, 214, 160), 200, 46)
    glow_ellipse(img, (-260, 500, 520, 1400), (34, 62, 84), 220, 56)

    draw_cat(img)
    draw_clock(img)
    draw_props(img)
    draw_bubbles(img)

    speckle(img, 23, 70, (255, 244, 210), 40, 120, 5, 2)
    grain(img, 1217, 9)
    vignette(img, 66)

    out = img.convert("RGB").resize((OUT, OUT), Image.LANCZOS)
    os.makedirs("/output", exist_ok=True)
    from io import BytesIO
    buf = BytesIO()
    out.save(buf, "PNG", optimize=True)
    if buf.tell() > 1024 * 1024:
        q = out.quantize(colors=256, method=Image.Quantize.MEDIANCUT,
                         dither=Image.Dither.FLOYDSTEINBERG)
        buf = BytesIO()
        q.save(buf, "PNG", optimize=True)
    with open("/output/entry.png", "wb") as f:
        f.write(buf.getvalue())


if __name__ == "__main__":
    main()
