"""Art assets for the fixed episode: "रात के 3 बजे अलमारी से कौन बुला रहा था?"

One locked bedroom layout, one Rohan, one ghost, one wardrobe, one red-cloth
wrapped mirror. Everything is drawn with Pillow in flat 2D cartoon style with
thick black outlines, then lit with cinematic moonlight, fog and vignette.
World coordinates are 1080x1920 logical; the room background is drawn at 3x
so close-up camera framing stays sharp.
"""
import math
import random
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from .cartoon import BLACK, Pen
from .settings import TMP_DIR

W, H = 1080, 1920
RENDER_SCALE = 2.0 / 3.0  # internal frames are 720x1280; final mux upscales to 1080x1920
RW, RH = int(W * RENDER_SCALE), int(H * RENDER_SCALE)
K = 3  # supersampling for the world background and static assets

# ---------------------------------------------------------------------------
# Locked world coordinates
# ---------------------------------------------------------------------------
FLOOR_Y = 1452
WARD_X0, WARD_X1 = 590, 990
WARD_TOP, WARD_BASE = 470, 1670
DOOR_HINGE_X = 602
DOOR_TOP = 482
DOOR_W, DOOR_H = 184, 1176
HANDLE_WORLD = (758.0, 1168.0)
SHELF_Y = 1170
BUNDLE_RECT = (615.0, 1034.0, 170.0, 136.0)  # x, y, w, h (base sits on shelf)
MIRROR_W, MIRROR_H = 260.0, 360.0

# Hero palette
SKIN = (198, 142, 100)
SKIN_SHADE = (168, 114, 78)
HAIR = (28, 24, 28)
SHIRT = (72, 104, 146)
SHIRT_SHADE = (56, 82, 120)
PANTS = (36, 42, 70)
PANTS_SHADE = (28, 32, 54)
FOOT = (188, 132, 92)
BLANKET = (122, 42, 48)
BLANKET_DARK = (88, 28, 36)

# Ghost palette
G_SKIN = (184, 200, 212)
G_SKIN_SHADE = (150, 168, 184)
G_HAIR = (18, 16, 24)
G_SAREE = (214, 218, 216)
G_SAREE_SHADE = (168, 180, 192)
G_BLOUSE = (190, 198, 206)
G_BLACK = (10, 8, 14)

ASSET_DIR = TMP_DIR / "wardrobe_assets"
ASSET_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def prog(t: float, t0: float, t1: float) -> float:
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return max(0.0, min(1.0, (t - t0) / (t1 - t0)))


def lerp(a, b, u):
    return a + (b - a) * u


class View:
    """Camera view: logical world rect (x, y, w) with locked 9:16 aspect."""

    def __init__(self, x: float, y: float, w: float):
        self.x, self.y, self.w = float(x), float(y), float(w)
        self.h = self.w * 16.0 / 9.0
        self.s = RW / self.w

    def pt(self, wx: float, wy: float) -> tuple[float, float]:
        return ((wx - self.x) * self.s, (wy - self.y) * self.s)


def _rgba_on_rgb(img: Image.Image) -> Image.Image:
    if img.mode == "RGB":
        return img
    bg = Image.new("RGB", img.size, (0, 0, 0))
    bg.paste(img, (0, 0), img)
    return bg


def _tint(img: Image.Image, tint=(0.84, 0.92, 1.0), alpha=1.0) -> Image.Image:
    r, g, b, a = img.split()
    r = r.point(lambda v: int(v * tint[0]))
    g = g.point(lambda v: int(v * tint[1]))
    b = b.point(lambda v: int(v * tint[2]))
    if alpha < 1.0:
        a = a.point(lambda v: int(v * alpha))
    return Image.merge("RGBA", (r, g, b, a))


def _paste_rgba_alpha(base: Image.Image, layer: Image.Image, x: int, y: int, alpha: float = 1.0) -> None:
    if alpha < 1.0:
        layer = layer.copy()
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
    base.paste(layer, (x, y), layer)


# ---------------------------------------------------------------------------
# Opaque world background (bedroom, locked layout)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def world_bg() -> Image.Image:
    img = Image.new("RGB", (W * K, H * K), (44, 50, 74))
    pen = Pen(img, k=float(K))
    rng = random.Random(11)

    # Wall + subtle wallpaper stripes.
    pen.rect(0, 0, W, FLOOR_Y, (54, 62, 90), outline=False)
    for x in range(45, W, 90):
        pen.rect(x, 0, x + 18, FLOOR_Y - 54, (51, 59, 86), outline=False)
    # Wall corner shadows near floor and ceiling.
    pen.rect(0, 0, W, 70, (40, 46, 70), outline=False)
    pen.rect(0, FLOOR_Y - 54, W, FLOOR_Y, (40, 46, 66), ow=0, outline=False)
    pen.line([(0, FLOOR_Y - 54), (W, FLOOR_Y - 54)], width=6)
    # A faint old crack on the wall above the bed.
    pen.line([(470, 610), (492, 660), (478, 700), (500, 742)], fill=(44, 50, 74), width=4)

    # Floor with wooden planks.
    pen.rect(0, FLOOR_Y, W, H, (55, 43, 43), outline=False)
    pen.line([(0, FLOOR_Y), (W, FLOOR_Y)], width=8)
    for i, y in enumerate(range(FLOOR_Y + 74, H, 74)):
        pen.line([(0, y), (W, y)], fill=(42, 32, 36), width=5)
        off = 90 if i % 2 else 0
        for x in range(off, W, 300):
            pen.line([(x, y), (x, y + 74)], fill=(42, 32, 36), width=4)
    # Cold moonlight patch on the floor from the window.
    pen.poly([(150, FLOOR_Y + 6), (430, FLOOR_Y + 6), (760, 1835), (300, 1870)], (72, 76, 100), outline=False)
    pen.poly([(232, FLOOR_Y + 8), (262, FLOOR_Y + 8), (566, 1846), (512, 1852)], (55, 60, 86), outline=False)
    pen.poly([(320, FLOOR_Y + 8), (350, FLOOR_Y + 8), (700, 1838), (648, 1844)], (55, 60, 86), outline=False)

    # Rug under the bed.
    pen.rrect(40, 1612, 760, 1802, r=18, fill=(74, 46, 52), ow=7)
    pen.rrect(64, 1632, 736, 1782, r=10, fill=(92, 52, 54), ow=4)
    for x in (150, 300, 450, 600):
        pen.poly([(x, 1660), (x + 34, 1707), (x, 1754), (x - 34, 1707)], (118, 72, 66), ow=4)
    pen.rrect(90, 1662, 710, 1752, r=6, fill=(92, 52, 54), ow=4)

    # ---------------- Window (left) ----------------
    pen.rect(132, 288, 420, 696, (92, 62, 44), ow=8)
    pen.rect(150, 306, 402, 678, (18, 24, 56), ow=6)
    # moon + stars
    pen.ellipse(304, 340, 388, 424, (248, 240, 204), ow=6)
    pen.ellipse(330, 360, 352, 380, (226, 214, 168), outline=False)
    pen.ellipse(362, 388, 378, 404, (226, 214, 168), outline=False)
    for _ in range(14):
        sx, sy = rng.randint(160, 392), rng.randint(318, 560)
        if 290 < sx < 395 and 330 < sy < 430:
            continue
        r = rng.choice([2, 2, 3])
        pen.ellipse(sx - r, sy - r, sx + r, sy + r, (238, 234, 214), outline=False)
    # bars
    pen.line([(276, 306), (276, 678)], width=8)
    pen.line([(150, 492), (402, 492)], width=8)
    pen.line([(150, 306), (402, 678)], fill=(30, 38, 72), width=3)
    # sill
    pen.rect(114, 692, 438, 718, (112, 78, 54), ow=7)
    # curtains + rod
    pen.line([(104, 276), (448, 276)], fill=(64, 46, 38), width=10)
    pen.ellipse(90, 264, 114, 288, (160, 120, 62), ow=5)
    pen.ellipse(438, 264, 462, 288, (160, 120, 62), ow=5)
    pen.poly([(108, 284), (188, 284), (172, 520), (168, 706), (108, 706)], (102, 42, 46), ow=7)
    pen.poly([(394, 284), (446, 284), (446, 706), (398, 706), (392, 520)], (102, 42, 46), ow=7)
    for y in (400, 520, 630):
        pen.line([(120, y), (164, y + 14)], fill=(74, 28, 34), width=4)
        pen.line([(402, y), (438, y + 12)], fill=(74, 28, 34), width=4)

    # ---------------- Wall clock at 3:00 (right, above wardrobe) ----------------
    ccx, ccy, cr = 806, 232, 86
    pen.ellipse(ccx - cr - 12, ccy - cr - 12, ccx + cr + 12, ccy + cr + 12, (86, 56, 36), ow=8)
    pen.ellipse(ccx - cr + 6, ccy - cr + 6, ccx + cr - 6, ccy + cr - 6, (236, 228, 206), ow=5)
    for i in range(12):
        ang = math.radians(i * 30)
        r0 = cr - 22 if i % 3 == 0 else cr - 15
        r1 = cr - 8
        pen.line([(ccx + math.sin(ang) * r0, ccy - math.cos(ang) * r0),
                  (ccx + math.sin(ang) * r1, ccy - math.cos(ang) * r1)], width=6 if i % 3 == 0 else 4)
    # minute hand up, hour hand right = 3:00
    pen.line([(ccx, ccy), (ccx, ccy - cr + 26)], width=8)
    pen.line([(ccx, ccy), (ccx + cr - 34, ccy)], width=11)
    pen.ellipse(ccx - 10, ccy - 10, ccx + 10, ccy + 10, (150, 110, 54), ow=4)
    pen.line([(ccx - 36, ccy - 46), (ccx - 18, ccy - 58)], fill=(252, 250, 240), width=5)

    # ---------------- Bed (left) ----------------
    # shadow under bed
    pen.ellipse(56, 1690, 700, 1782, (36, 30, 34), outline=False)
    # headboard
    pen.rrect(34, 1152, 106, 1716, r=12, fill=(82, 54, 38), ow=8)
    pen.rrect(48, 1180, 92, 1680, r=8, fill=(104, 70, 46), ow=5)
    # legs
    pen.rect(104, 1676, 144, 1736, (66, 42, 30), ow=6)
    pen.rect(596, 1676, 636, 1736, (66, 42, 30), ow=6)
    # base + mattress
    pen.rrect(84, 1544, 664, 1694, r=8, fill=(90, 58, 40), ow=8)
    pen.line([(100, 1586), (648, 1586)], fill=(64, 40, 28), width=5)
    pen.rrect(74, 1388, 674, 1548, r=24, fill=(196, 190, 180), ow=8)
    pen.rrect(84, 1402, 664, 1462, r=18, fill=(178, 172, 164), ow=0, outline=False)
    # pillow
    pen.rrect(188, 1336, 398, 1444, r=36, fill=(234, 228, 214), ow=7)
    pen.line([(222, 1372), (270, 1362)], fill=(200, 194, 182), width=4)
    pen.line([(338, 1418), (368, 1408)], fill=(200, 194, 182), width=4)
    # blanket (stays on the bed)
    pen.poly([(344, 1404), (684, 1418), (684, 1566), (664, 1606), (356, 1588), (330, 1548)], (28, 22, 28), ow=0, outline=False)
    pen.poly([(342, 1400), (680, 1414), (680, 1558), (660, 1598), (354, 1580), (328, 1542)], BLANKET, ow=7)
    pen.poly([(342, 1400), (680, 1414), (678, 1448), (334, 1436)], (148, 58, 60), ow=5)
    for x in (410, 500, 590):
        pen.line([(x, 1460), (x - 14, 1574)], fill=BLANKET_DARK, width=5)
    for x in (446, 546, 636):
        pen.line([(x, 1452), (x - 8, 1580)], fill=(160, 64, 64), width=4)
    # bed shadow line on floor
    pen.line([(96, 1736), (640, 1736)], fill=(38, 30, 34), width=7)

    del rng
    return img


@lru_cache(maxsize=None)
def world_mid() -> Image.Image:
    """1.5x master of the room for fast camera crops (1620x2880)."""
    return world_bg().resize((W * 3 // 2, H * 3 // 2), Image.LANCZOS)


_RESIZE_CACHE: dict = {}


def _resize_cached(im: Image.Image, w: int, h: int) -> Image.Image:
    w, h = max(1, int(w)), max(1, int(h))
    if im.size == (w, h):
        return im
    key = (id(im), im.size, w, h)
    out = _RESIZE_CACHE.get(key)
    if out is None:
        if len(_RESIZE_CACHE) > 140:
            _RESIZE_CACHE.clear()
        out = im.resize((w, h), Image.LANCZOS)
        _RESIZE_CACHE[key] = out
    return out


# ---------------------------------------------------------------------------
# Wardrobe assets
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def ward_body_sprite() -> Image.Image:
    """Wardrobe frame + interior + closed right door. Local rect = (570,410)-(1010,1720)."""
    lw, lh = 440, 1310
    img = Image.new("RGBA", (lw * K, lh * K), (0, 0, 0, 0))
    pen = Pen(img, k=float(K))
    ox, oy = 570, 410

    def P(x, y):
        return x - ox, y - oy

    # outer carcass
    pen.rect(*P(WARD_X0, WARD_TOP), *P(WARD_X1, WARD_BASE), (100, 64, 42), ow=8)
    # crown
    pen.rrect(*P(568, 418), *P(1012, 478), r=10, fill=(78, 48, 32), ow=8)
    pen.rrect(*P(596, 430), *P(984, 462), r=6, fill=(96, 62, 40), ow=4)
    pen.ellipse(*P(760, 430), *P(800, 462), (138, 102, 50), ow=4)
    # plinth
    pen.rect(*P(580, 1664), *P(1000, 1706), (72, 46, 32), ow=7)
    pen.line([P(604, 1684), P(976, 1684)], fill=(50, 32, 24), width=4)

    # interior cavity (left half visible when the left door opens)
    x0, y0 = P(604, 482)
    x1, y1 = P(976, 1658)
    pen.rect(x0, y0, x1, y1, (14, 14, 24), ow=7)
    # back panel
    pen.rect(*P(618, 496), *P(962, 1644), (26, 27, 42), ow=0, outline=False)
    # inner side walls
    pen.poly([P(604, 482), P(618, 496), P(618, 1644), P(604, 1658)], (34, 34, 52), ow=0, outline=False)
    pen.poly([P(962, 496), P(976, 482), P(976, 1658), P(962, 1644)], (20, 20, 32), ow=0, outline=False)
    # shelves
    for sy in (790, 1170, 1450):
        sx0, sy0 = P(610, sy)
        sx1, sy1 = P(970, sy + 16)
        pen.rect(sx0, sy0, sx1, sy1, (74, 48, 32), ow=6)
        pen.line([P(622, sy + 6), P(956, sy + 6)], fill=(108, 74, 48), width=4)
    # old things folded in the dark (subtle silhouettes)
    pen.rrect(*P(636, 738), *P(772, 788), r=10, fill=(52, 48, 70), ow=4)
    pen.rrect(*P(650, 746), *P(768, 772), r=6, fill=(68, 62, 86), ow=3)
    pen.rrect(*P(640, 1398), *P(760, 1446), r=8, fill=(58, 44, 44), ow=4)
    # hanging rod + cloth in the right half (mostly hidden by right door)
    pen.line([P(624, 640), P(956, 640)], fill=(120, 92, 60), width=8)
    pen.poly([P(880, 650), P(944, 650), P(952, 790), P(892, 772)], (62, 52, 74), ow=5)

    # right door (closed)
    pen.rect(*P(794, 482), *P(976, 1658), (114, 76, 48), ow=7)
    for (a, b) in ((812, 520), (812, 790), (812, 1300)):
        pass
    pen.rrect(*P(812, 506), *P(958, 760), r=6, fill=(102, 66, 42), ow=5)
    pen.rrect(*P(812, 786), *P(958, 1040), r=6, fill=(102, 66, 42), ow=5)
    pen.rrect(*P(812, 1066), *P(958, 1318), r=6, fill=(102, 66, 42), ow=5)
    pen.rrect(*P(812, 1344), *P(958, 1634), r=6, fill=(102, 66, 42), ow=5)
    pen.line([P(824, 520), P(946, 520)], fill=(138, 94, 60), width=4)
    pen.line([P(824, 1348), P(946, 1348)], fill=(138, 94, 60), width=4)
    # right door handle
    pen.rrect(*P(798, 1132), *P(818, 1204), r=8, fill=(150, 116, 54), ow=4)
    pen.rrect(*P(802, 1148), *P(813, 1190), r=5, fill=(232, 188, 84), ow=3)
    # lock plate in the middle
    pen.rrect(*P(774, 1138), *P(788, 1180), r=4, fill=(130, 100, 48), ow=4)
    return img


@lru_cache(maxsize=None)
def door_left_sprite() -> Image.Image:
    """Closed left door with its handle. Local rect = (602,482)-(786,1658)."""
    w, h = DOOR_W, DOOR_H
    img = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
    pen = Pen(img, k=float(K))
    pen.rect(0, 0, w, h, (118, 78, 50), ow=8)
    # raised panels
    for (a, b) in ((18, 22), (282, 24), (562, 26), (838, 28)):
        ph = 218 if b < 400 else 244
        pen.rrect(18, a, w - 18, a + ph, r=6, fill=(104, 68, 44), ow=5)
        pen.line([(30, a + 14), (w - 30, a + 14)], fill=(142, 98, 62), width=4)
    # center groove
    pen.line([(w / 2, 12), (w / 2, h - 12)], fill=(70, 44, 30), width=4)
    # brass backplate + handle near the right edge
    hx = (HANDLE_WORLD[0] - DOOR_HINGE_X)  # 156
    hy = HANDLE_WORLD[1] - DOOR_TOP       # 578
    pen.rrect(hx - 13, hy - 40, hx + 9, hy + 38, r=9, fill=(152, 116, 54), ow=4)
    pen.rrect(hx - 8, hy - 24, hx + 3, hy + 24, r=6, fill=(236, 192, 88), ow=4)
    pen.ellipse(hx - 4, hy - 30, hx + 4, hy - 22, (252, 226, 140), outline=False)
    return img


@lru_cache(maxsize=None)
def bundle_sprite() -> Image.Image:
    """Red cloth wrapped bundle. Local size 170x136."""
    w, h = 170, 136
    img = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
    pen = Pen(img, k=float(K))
    pen.rrect(18, 46, 154, 132, r=26, fill=(184, 44, 40), ow=7)
    pen.poly([(38, 62), (86, 22), (132, 64), (104, 84), (64, 86)], (170, 38, 38), ow=7)
    pen.poly([(70, 46), (104, 14), (120, 44), (96, 62)], (150, 30, 36), ow=6)
    pen.line([(86, 40), (86, 108)], fill=(126, 26, 32), width=5)
    pen.line([(54, 68), (64, 112)], fill=(126, 26, 32), width=5)
    pen.line([(118, 72), (110, 112)], fill=(126, 26, 32), width=5)
    pen.line([(70, 56), (100, 54)], fill=(234, 112, 92), width=5)
    pen.line([(30, 100), (48, 108)], fill=(224, 96, 82), width=4)
    # knot
    pen.ellipse(76, 26, 100, 50, (154, 32, 34), ow=6)
    return img


@lru_cache(maxsize=None)
def red_cloth_sprite() -> Image.Image:
    """Loose red cloth (used to unwrap / wrap the mirror). Local 300x400."""
    w, h = 300, 400
    img = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
    pen = Pen(img, k=float(K))
    pen.poly([(44, 32), (256, 24), (282, 160), (268, 334), (216, 378), (158, 344), (104, 382),
              (46, 352), (20, 190)], (184, 44, 40), ow=8)
    pen.line([(100, 54), (76, 180), (96, 330)], fill=(128, 28, 34), width=6)
    pen.line([(190, 50), (212, 190), (186, 340)], fill=(136, 30, 36), width=6)
    pen.line([(148, 70), (140, 190), (160, 320)], fill=(214, 84, 72), width=5)
    pen.line([(58, 320), (104, 344)], fill=(232, 104, 90), width=5)
    return img


# ---------------------------------------------------------------------------
# Rohan (hero) sprites, local canvas 480x1000, feet anchored at y=982
# ---------------------------------------------------------------------------
SPRITE_SCALE = 2.5


def _rohan_eyes(pen, ex, y, r, eyes, look=0.0, skin_under=True):
    for side in (-1, 1):
        x = ex + side * 34
        if eyes == "closed":
            pen.arc(x - r, y - r * 0.6, x + r, y + r * 0.7, 200, 340, width=6)
            pen.line([(x - r, y + 3), (x + r, y + 3)], width=5)
        else:
            er = r * (1.28 if eyes == "wide" else 1.0)
            pen.ellipse(x - er, y - er, x + er, y + er, (248, 248, 244), ow=5)
            pr = r * (0.34 if eyes == "wide" else 0.46)
            px = x + look * r * 0.42
            pen.ellipse(px - pr, y - pr + 1, px + pr, y + pr + 1, BLACK, outline=False)
            if eyes == "wide":
                pen.ellipse(px - pr * 0.3 - 1, y - pr * 0.5, px - pr * 0.3 + 3, y - pr * 0.5 + 4, (255, 255, 255), outline=False)
        # eyebrow
        by = y - r * 2.15
        if eyes == "wide":
            pen.line([(x - r * 0.9, by - 8), (x + r * 0.9, by - 2)], width=7)
        elif eyes == "closed":
            pen.line([(x - r * 0.9, by), (x + r * 0.9, by)], width=6)
        else:
            pen.line([(x - r * 0.95, by + 1), (x + r * 0.95, by - 3)], width=7)


def _rohan_face_front(pen, cx, top, hw, hh, eyes="open", mouth="flat", look=0.0):
    # head + ears
    for side in (-1, 1):
        ex = cx + side * (hw * 0.5 + 2)
        ey = top + hh * 0.56
        pen.ellipse(ex - hw * 0.11, ey - hw * 0.14, ex + hw * 0.11, ey + hw * 0.14, SKIN, ow=6)
    pen.rrect(cx - hw / 2, top, cx + hw / 2, top + hh, r=hw * 0.42, fill=SKIN, ow=7)
    # hair cap + fringe
    pen.rrect(cx - hw * 0.55, top - hh * 0.11, cx + hw * 0.55, top + hh * 0.42, r=hw * 0.42, fill=HAIR, ow=7)
    pen.poly([(cx - hw * 0.52, top + hh * 0.32), (cx - hw * 0.16, top + hh * 0.22),
              (cx + hw * 0.02, top + hh * 0.40), (cx + hw * 0.22, top + hh * 0.24),
              (cx + hw * 0.52, top + hh * 0.36), (cx + hw * 0.46, top + hh * 0.12),
              (cx - hw * 0.46, top + hh * 0.08)], HAIR, ow=5)
    for side in (-1, 1):
        x = cx + side * hw * 0.485
        pen.rrect(x - hw * 0.055, top + hh * 0.34, x + hw * 0.055, top + hh * 0.62, r=5, fill=HAIR, ow=4)
    # face
    eye_y = top + hh * 0.57
    _rohan_eyes(pen, cx, eye_y, hw * 0.118, eyes, look=look)
    # nose
    pen.line([(cx + 2, eye_y + hh * 0.08), (cx + hw * 0.07, eye_y + hh * 0.21),
              (cx - hw * 0.02, eye_y + hh * 0.23)], width=5)
    # mouth
    my = top + hh * 0.82
    if mouth == "fear":
        pen.ellipse(cx - hw * 0.13, my - hw * 0.10, cx + hw * 0.13, my + hw * 0.15, (50, 22, 26), ow=6)
    elif mouth == "scream":
        pen.ellipse(cx - hw * 0.17, my - hw * 0.14, cx + hw * 0.17, my + hw * 0.24, (46, 18, 22), ow=6)
        pen.ellipse(cx - hw * 0.10, my + hw * 0.10, cx + hw * 0.10, my + hw * 0.20, (120, 40, 44), outline=False)
    elif mouth == "small":
        pen.ellipse(cx - hw * 0.07, my - 5, cx + hw * 0.07, my + 9, (70, 34, 34), ow=5)
    else:
        pen.line([(cx - hw * 0.13, my), (cx + hw * 0.13, my)], width=6)


def _rohan_front_draw(pen, expr="neutral", eyes="open", mouth="flat", arms="down", include_r=True, include_l=True):
    cx = 240.0
    feet = 982.0
    # legs (pajama)
    for side in (-1, 1):
        x0 = cx + side * 82 - 39
        pen.rrect(x0, 672, x0 + 78, 956, r=22, fill=PANTS if side < 0 else (40, 47, 78), ow=7)
        pen.line([(x0 + 16, 720), (x0 + 12, 930)], fill=PANTS_SHADE, width=5)
    # bare feet
    for side in (-1, 1):
        fx = cx + side * 82
        pen.ellipse(fx - 42, 948, fx + 42, 982, FOOT, ow=7)
        pen.line([(fx + side * 12, 962), (fx + side * 24, 962)], fill=(140, 94, 62), width=4)
    # torso
    pen.rrect(cx - 108, 340, cx + 108, 690, r=34, fill=SHIRT, ow=8)
    pen.line([(cx - 70, 420), (cx - 58, 640)], fill=SHIRT_SHADE, width=5)
    pen.line([(cx + 64, 430), (cx + 54, 650)], fill=SHIRT_SHADE, width=5)
    # neck
    pen.rect(cx - 30, 300, cx + 30, 360, SKIN, ow=6)
    pen.ellipse(cx - 28, 330, cx + 28, 386, SHIRT_SHADE, outline=False)
    # sleeves + arms
    for side in (-1, 1):
        include = include_r if side > 0 else include_l
        if not include:
            continue
        sx = cx + side * 98
        pen.poly([(sx - 30, 360), (sx + 30, 360), (sx + 38, 456), (sx - 34, 456)], SHIRT, ow=7)
        if arms == "hold":
            elbow = (cx + side * 152, 498)
            hand = (cx + side * 98, 576)
        elif arms == "scared":
            elbow = (cx + side * 158, 500)
            hand = (cx + side * 176, 430)
        elif arms == "grip":
            elbow = (cx + side * 140, 520)
            hand = (cx + side * 168, 600)
        else:
            elbow = (cx + side * 140, 528)
            hand = (cx + side * 150, 660)
        pen.limb([(sx, 400), elbow], SHIRT, 54, ow=7)
        pen.limb([elbow, hand], SKIN, 46, ow=7)
        pen.ellipse(hand[0] - 30, hand[1] - 30, hand[0] + 30, hand[1] + 30, SKIN, ow=7)
        if arms in ("hold", "grip", "scared"):
            for k in range(3):
                pen.line([(hand[0] - 14 + k * 12, hand[1] - 18), (hand[0] - 10 + k * 11, hand[1] - 2)],
                         fill=SKIN_SHADE, width=4)
    # head
    _rohan_face_front(pen, cx, 112, 150, 194, eyes=eyes, mouth=mouth, look=(0.7 if eyes == "wide" else 0.0))


def _rohan_back_draw(pen, arms="down"):
    cx = 240.0
    for side in (-1, 1):
        x0 = cx + side * 82 - 39
        pen.rrect(x0, 672, x0 + 78, 956, r=22, fill=PANTS if side < 0 else (40, 47, 78), ow=7)
        pen.line([(x0 + 18, 730), (x0 + 14, 920)], fill=PANTS_SHADE, width=5)
        fx = cx + side * 82
        pen.ellipse(fx - 42, 948, fx + 42, 982, FOOT, ow=7)
    pen.rrect(cx - 108, 340, cx + 108, 690, r=34, fill=SHIRT, ow=8)
    pen.line([(cx - 6, 390), (cx - 4, 660)], fill=SHIRT_SHADE, width=5)
    pen.line([(cx - 74, 600), (cx + 66, 596)], fill=SHIRT_SHADE, width=5)
    pen.rect(cx - 30, 300, cx + 30, 360, SKIN, ow=6)
    for side in (-1, 1):
        sx = cx + side * 98
        pen.poly([(sx - 30, 360), (sx + 30, 360), (sx + 38, 456), (sx - 34, 456)], SHIRT, ow=7)
        if arms == "grip":
            elbow = (cx + side * 142, 516)
            hand = (cx + side * 166, 596) if side > 0 else (cx + side * 128, 600)
        else:
            elbow = (cx + side * 140, 528)
            hand = (cx + side * 150, 660)
        pen.limb([(sx, 400), elbow], SHIRT, 54, ow=7)
        pen.limb([elbow, hand], SKIN, 46, ow=7)
        pen.ellipse(hand[0] - 30, hand[1] - 30, hand[0] + 30, hand[1] + 30, SKIN, ow=7)
    # back of head: all hair
    for side in (-1, 1):
        ex = cx + side * 77
        pen.ellipse(ex - 16, 190, ex + 16, 238, SKIN, ow=6)
    pen.rrect(cx - 76, 108, cx + 76, 312, r=64, fill=HAIR, ow=7)
    pen.line([(cx - 40, 140), (cx - 30, 280)], fill=(48, 42, 48), width=5)
    pen.line([(cx + 36, 132), (cx + 30, 236)], fill=(48, 42, 48), width=5)


def _rohan_side_draw(pen, stride="stand", arm_r=False, expr="scared", walk_phase=0.0):
    cx = 236.0
    # far arm (behind torso)
    far_swing = {"walkA": -70, "walkB": 70}.get(stride, 0)
    pen.limb([(212, 392), (198 + far_swing * 0.4, 512), (194 + far_swing, 630)], SHIRT_SHADE, 48, ow=7)
    pen.ellipse(194 + far_swing - 25, 604, 194 + far_swing + 25, 654, SKIN_SHADE, ow=6)
    # legs
    if stride in ("walkA", "walkB"):
        fwd = 1 if stride == "walkA" else -1
        # far leg
        hip_b = (cx - 8, 690)
        knee_b = (cx - 8 - 34 * fwd, 812)
        foot_b = (cx - 10 - 82 * fwd, 950)
        pen.limb([hip_b, knee_b, foot_b], PANTS_SHADE, 64, ow=7)
        pen.ellipse(foot_b[0] - 30, 946, foot_b[0] + 46, 980, FOOT, ow=7)
        # near leg
        hip_f = (cx + 16, 690)
        knee_f = (cx + 16 + 44 * fwd, 806)
        foot_f = (cx + 22 + 96 * fwd, 948)
        pen.limb([hip_f, knee_f, foot_f], PANTS, 68, ow=7)
        pen.ellipse(foot_f[0] - 28, 944, foot_f[0] + 52, 980, FOOT, ow=7)
    else:
        pen.limb([(cx - 12, 690), (cx - 22, 818), (cx - 26, 950)], PANTS_SHADE, 64, ow=7)
        pen.ellipse(cx - 54, 946, cx + 18, 980, FOOT, ow=7)
        pen.limb([(cx + 12, 690), (cx + 22, 818), (cx + 30, 950)], PANTS, 68, ow=7)
        pen.ellipse(cx + 4, 946, cx + 82, 980, FOOT, ow=7)
    # torso
    pen.poly([(146, 352), (318, 346), (330, 520), (322, 688), (150, 690), (136, 520)], SHIRT, ow=8)
    pen.line([(166, 420), (160, 630)], fill=SHIRT_SHADE, width=5)
    pen.poly([(292, 360), (318, 352), (326, 452), (300, 462)], SHIRT_SHADE, ow=5)
    # neck
    pen.rect(232, 300, 294, 356, SKIN, ow=6)
    # head (profile facing right)
    pen.ellipse(190, 204, 222, 246, SKIN, ow=6)  # ear
    pen.line([(200, 220), (209, 232), (200, 238)], width=4)
    pen.rrect(194, 112, 320, 300, r=58, fill=SKIN, ow=7)
    # small nose
    pen.poly([(314, 216), (334, 240), (314, 252)], SKIN, ow=6)
    # hair cap (back/top) with side-swept fringe
    pen.rrect(180, 94, 322, 204, r=54, fill=HAIR, ow=7)
    pen.poly([(184, 196), (200, 146), (240, 116), (286, 118), (316, 148), (320, 196),
              (292, 166), (250, 160), (216, 176)], HAIR, ow=6)
    pen.poly([(184, 188), (174, 250), (204, 266), (214, 210)], HAIR, ow=5)
    # eye
    ey = 210
    if expr == "scared":
        pen.ellipse(272, ey - 19, 310, ey + 19, (248, 248, 244), ow=5)
        pen.ellipse(286, ey - 7, 299, ey + 8, BLACK, outline=False)
        pen.line([(266, ey - 34), (314, ey - 27)], width=7)
    else:
        pen.ellipse(276, ey - 15, 308, ey + 15, (248, 248, 244), ow=5)
        pen.ellipse(289, ey - 6, 300, ey + 7, BLACK, outline=False)
        pen.line([(268, ey - 27), (308, ey - 23)], width=6)
    # mouth
    if expr == "scared":
        pen.ellipse(294, 260, 320, 288, (50, 22, 26), ow=5)
    else:
        pen.line([(294, 266), (316, 266)], width=5)
    # near arm
    if arm_r:
        if stride == "walkA":
            sh, el, ha = (296, 392), (326, 520), (362, 610)
        elif stride == "walkB":
            sh, el, ha = (296, 392), (270, 520), (238, 616)
        else:
            sh, el, ha = (296, 392), (316, 524), (322, 648)
        pen.limb([sh, el], SHIRT, 56, ow=7)
        pen.limb([el, ha], SKIN, 46, ow=7)
        pen.ellipse(ha[0] - 28, ha[1] - 28, ha[0] + 28, ha[1] + 28, SKIN, ow=7)


def _rohan_sitting_draw(pen, expr="scared"):
    cx = 240.0
    # lower legs + feet
    for side in (-1, 1):
        lx = cx + side * 58
        pen.limb([(lx, 806), (lx + side * 4, 948)], PANTS, 66, ow=7)
        pen.ellipse(lx - 44, 942, lx + 46, 982, FOOT, ow=7)
    # thighs
    pen.rrect(cx - 136, 664, cx + 136, 836, r=44, fill=PANTS, ow=8)
    pen.line([(cx, 692), (cx, 838)], fill=PANTS_SHADE, width=6)
    pen.ellipse(cx - 128, 790, cx + 0, 846, (44, 52, 84), outline=False)
    pen.ellipse(cx + 0, 790, cx + 128, 846, (44, 52, 84), outline=False)
    # torso
    pen.rrect(cx - 104, 402, cx + 104, 712, r=34, fill=SHIRT, ow=8)
    pen.line([(cx - 64, 470), (cx - 54, 660)], fill=SHIRT_SHADE, width=5)
    # neck
    pen.rect(cx - 28, 360, cx + 28, 420, SKIN, ow=6)
    pen.ellipse(cx - 26, 388, cx + 26, 440, SHIRT_SHADE, outline=False)
    # arms braced on the bed
    for side in (-1, 1):
        sx = cx + side * 94
        pen.poly([(sx - 28, 420), (sx + 28, 420), (sx + 34, 508), (sx - 30, 508)], SHIRT, ow=7)
        elbow = (cx + side * 152, 560)
        hand = (cx + side * 150, 742)
        pen.limb([(sx, 456), elbow], SHIRT, 52, ow=7)
        pen.limb([elbow, hand], SKIN, 44, ow=7)
        pen.ellipse(hand[0] - 29, hand[1] - 29, hand[0] + 29, hand[1] + 29, SKIN, ow=7)
    # head
    _rohan_face_front(pen, cx, 202, 138, 180, eyes="wide", mouth="fear", look=0.5)


def _lying_draw(pen, eyes="closed", mouth="flat"):
    """Local rect 440x265 = world (200,1265)-(640,1530). Head on pillow (left)."""
    if eyes == "closed":
        # relaxed head lying on the pillow
        pen.ellipse(48, 58, 164, 182, SKIN, ow=7)  # head backing
        pen.rrect(44, 62, 148, 186, r=52, fill=SKIN, ow=7)  # face-ish oval
        # hair on the left/top side
        pen.rrect(24, 44, 96, 176, r=42, fill=HAIR, ow=7)
        pen.line([(62, 96), (72, 150)], fill=(48, 42, 48), width=5)
        # closed eyes
        pen.arc(98, 92, 124, 112, 200, 340, width=5)
        pen.arc(124, 92, 150, 112, 200, 340, width=5)
        pen.line([(112, 118), (140, 118)], width=5)
        # brows, nose, mouth
        pen.line([(94, 84), (112, 82)], width=5)
        pen.line([(124, 82), (142, 84)], width=5)
        pen.line([(132, 104), (138, 118), (130, 120)], width=4)
        pen.line([(112, 140), (134, 140)], width=5)
    else:
        pen.ellipse(44, 58, 160, 182, SKIN, ow=7)
        pen.rrect(44, 58, 150, 186, r=52, fill=SKIN, ow=7)
        pen.rrect(24, 44, 96, 176, r=42, fill=HAIR, ow=7)
        pen.line([(62, 96), (72, 150)], fill=(48, 42, 48), width=5)
        # open eyes looking toward the wardrobe (right)
        for ex in (104, 132):
            pen.ellipse(ex, 90, ex + 26, 114, (248, 248, 244), ow=5)
            pen.ellipse(ex + 14, 96, ex + 24, 108, BLACK, outline=False)
        pen.line([(96, 82), (114, 78)], width=5)
        pen.line([(126, 78), (144, 84)], width=5)
        pen.line([(132, 104), (138, 118), (130, 120)], width=4)
        if mouth == "fear":
            pen.ellipse(110, 128, 142, 152, (50, 22, 26), ow=5)
        else:
            pen.line([(112, 140), (134, 140)], width=5)
    # neck + shoulder + arm resting on the blanket
    pen.rect(148, 92, 196, 140, SKIN, ow=6)
    pen.rrect(178, 92, 330, 162, r=28, fill=SHIRT, ow=7)
    pen.poly([(196, 132), (260, 108), (330, 116), (336, 156), (220, 162)], SHIRT, ow=7)
    pen.limb([(250, 124), (306, 140)], SHIRT, 40, ow=6)
    pen.limb([(306, 140), (362, 122)], SKIN, 34, ow=6)
    pen.ellipse(342, 104, 386, 142, SKIN, ow=6)


@lru_cache(maxsize=None)
def rohan_sprite(pose: str, expr: str = "scared", eyes: str = "wide", mouth: str = "fear",
                 arms: str = "down", extra: str = "") -> Image.Image:
    if pose in ("lying_closed", "lying_open"):
        img = Image.new("RGBA", (int(440 * SPRITE_SCALE), int(265 * SPRITE_SCALE)), (0, 0, 0, 0))
        pen = Pen(img, k=SPRITE_SCALE)
        _lying_draw(pen, eyes=("closed" if pose == "lying_closed" else "open"), mouth=mouth)
        img.save(ASSET_DIR / f"rohan_{pose}_{mouth}.png")
        return img
    img = Image.new("RGBA", (int(480 * SPRITE_SCALE), int(1000 * SPRITE_SCALE)), (0, 0, 0, 0))
    pen = Pen(img, k=SPRITE_SCALE)
    if pose == "front":
        _rohan_front_draw(pen, expr=expr, eyes=eyes, mouth=mouth, arms=arms,
                          include_r=("no_r" not in extra), include_l=("no_l" not in extra))
    elif pose == "back":
        _rohan_back_draw(pen, arms=arms)
    elif pose == "side":
        stride = extra if extra in ("walkA", "walkB") else "stand"
        _rohan_side_draw(pen, stride=stride, arm_r=("no_r" not in extra), expr=expr)
    elif pose == "walkA":
        _rohan_side_draw(pen, stride="walkA", arm_r=True, expr=expr)
    elif pose == "walkB":
        _rohan_side_draw(pen, stride="walkB", arm_r=True, expr=expr)
    elif pose == "sit":
        _rohan_sitting_draw(pen, expr=expr)
    else:
        raise ValueError(f"unknown pose {pose}")
    img.save(ASSET_DIR / f"rohan_{pose}_{eyes}_{mouth}_{arms}_{extra}.png")
    return img


def _style_sprite(im: Image.Image, alpha: float = 1.0, brightness: float = 1.0, tint=None) -> Image.Image:
    if brightness != 1.0 or tint:
        rgb = im.convert("RGB")
        if brightness != 1.0:
            rgb = ImageEnhance.Brightness(rgb).enhance(brightness)
        if tint:
            r, g, b = rgb.split()
            r = r.point(lambda v: int(v * tint[0]))
            g = g.point(lambda v: int(v * tint[1]))
            b = b.point(lambda v: int(v * tint[2]))
            rgb = Image.merge("RGB", (r, g, b))
        im = Image.merge("RGBA", (*rgb.split(), im.getchannel("A")))
    if alpha < 1.0:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    return im


def paste_sprite(frame: Image.Image, sprite: Image.Image, view: View, cx: float, feet_y: float,
                 world_h: float, alpha: float = 1.0, flip: bool = False, anchor_y: float = 0.982,
                 brightness: float = 1.0, tint=None) -> None:
    sh = max(16, int(round(world_h * view.s / 16.0)) * 16)
    sw = max(2, int(round(sh * sprite.width / sprite.height)))
    im = _style_sprite(_resize_cached(sprite, sw, sh), alpha, brightness, tint)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    fx, fy = view.pt(cx, feet_y)
    x = int(round(fx - sw * 0.5))
    y = int(round(fy - sh * anchor_y))
    frame.paste(im, (x, y), im)


def paste_sprite_squash(frame: Image.Image, sprite: Image.Image, view: View, cx: float, feet_y: float,
                        world_h: float, xscale: float = 1.0, alpha: float = 1.0, flip: bool = False,
                        anchor_y: float = 0.982, brightness: float = 1.0, tint=None) -> None:
    """Paste a sprite with horizontal squash (used for the 2D turn-around)."""
    sh = max(16, int(round(world_h * view.s / 16.0)) * 16)
    sw = max(2, int(round(sh * sprite.width / sprite.height * max(0.06, xscale) / 8.0)) * 8)
    im = _style_sprite(_resize_cached(sprite, sw, sh), alpha, brightness, tint)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    fx, fy = view.pt(cx, feet_y)
    x = int(round(fx - sw * 0.5))
    y = int(round(fy - sh * anchor_y))
    frame.paste(im, (x, y), im)


def paste_rect_sprite(frame: Image.Image, sprite: Image.Image, view: View, x: float, y: float,
                      w: float, h: float, alpha: float = 1.0, angle: float = 0.0, brightness: float = 1.0,
                      origin: str = "center") -> tuple[float, float]:
    """Paste an RGBA asset placed by its logical world rect. Returns world center."""
    fw = max(1, int(round(w * view.s)))
    fh = max(1, int(round(h * view.s)))
    im = _resize_cached(sprite, fw, fh)
    if brightness != 1.0:
        rgb = ImageEnhance.Brightness(im.convert("RGB")).enhance(brightness)
        im = Image.merge("RGBA", (*rgb.split(), im.getchannel("A")))
    if angle:
        im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
        fx, fy = view.pt(x + w / 2.0, y + h / 2.0)
    else:
        fx, fy = view.pt(x + w / 2.0, y + h / 2.0)
    if origin == "bottom":
        pass
    px = int(round(fx - im.width / 2.0))
    py = int(round(fy - im.height / 2.0))
    if alpha < 1.0:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    frame.paste(im, (px, py), im)
    return (x + w / 2.0, y + h / 2.0)


def paste_limb(frame: Image.Image, view: View, p0, p1, width_world: float, fill,
               outline=BLACK, ow_world: float = 6.0, round_ends: bool = True) -> None:
    """Antialiased thick limb between two logical world points, drawn at 2x."""
    x0, y0 = view.pt(*p0)
    x1, y1 = view.pt(*p1)
    w = max(2.0, width_world * view.s)
    ow = max(2.0, ow_world * view.s)
    tw = w + 2 * ow
    pad = int(tw * 0.6) + 6
    bx0, by0 = int(min(x0, x1) - pad), int(min(y0, y1) - pad)
    bx1, by1 = int(max(x0, x1) + pad), int(max(y0, y1) + pad)
    lw, lh = max(2, bx1 - bx0), max(2, by1 - by0)
    SS = 2
    layer = Image.new("RGBA", (lw * SS, lh * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    a = ((x0 - bx0) * SS, (y0 - by0) * SS)
    b = ((x1 - bx0) * SS, (y1 - by0) * SS)
    d.line([a, b], fill=outline, width=int(tw * SS))
    if round_ends:
        for (px, py) in (a, b):
            r = tw * SS / 2.0
            d.ellipse((px - r, py - r, px + r, py + r), fill=outline)
    d.line([a, b], fill=fill, width=int(w * SS))
    if round_ends:
        for (px, py) in (a, b):
            r = w * SS / 2.0
            d.ellipse((px - r, py - r, px + r, py + r), fill=fill)
    layer = layer.resize((lw, lh), Image.LANCZOS)
    frame.paste(layer, (bx0, by0), layer)


def paste_hand(frame: Image.Image, view: View, point, r_world: float, fill=SKIN, fingers: bool = True,
               angle: float = 0.0) -> None:
    fx, fy = view.pt(*point)
    r = max(2.0, r_world * view.s)
    SS = 2
    size = int(r * 4) + 6
    layer = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    c = size * SS / 2.0
    rr = r * SS
    d.ellipse((c - rr - 5, c - rr - 5, c + rr + 5, c + rr + 5), fill=BLACK)
    d.ellipse((c - rr, c - rr, c + rr, c + rr), fill=fill)
    if fingers:
        for i in range(4):
            ang = math.radians(angle - 30 + i * 20)
            px = c + math.cos(ang) * rr * 0.8
            py = c + math.sin(ang) * rr * 0.8
            d.line([(c + math.cos(ang) * rr * 0.25, c + math.sin(ang) * rr * 0.25), (px, py)],
                   fill=BLACK, width=int(rr * 0.26))
            d.line([(c + math.cos(ang) * rr * 0.25, c + math.sin(ang) * rr * 0.25), (px, py)],
                   fill=fill, width=int(rr * 0.12))
    layer = layer.resize((size, size), Image.LANCZOS)
    frame.paste(layer, (int(fx - size / 2), int(fy - size / 2)), layer)


def paste_arm(frame: Image.Image, view: View, shoulder, hand, H_world: float = 900.0,
              sleeve_color=SHIRT, skin_color=SKIN, bend: float = 0.0, hand_fingers: bool = True,
              hand_angle: float = 0.0, sleeve_len: float = 0.42) -> None:
    """Rohan's right arm from shoulder to hand (logical world points), sleeve + forearm + hand."""
    sx, sy = shoulder
    hx, hy = hand
    mx, my = (sx + hx) / 2.0, (sy + hy) / 2.0
    dx, dy = hx - sx, hy - sy
    norm = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / norm, dx / norm
    elbow = (mx + nx * bend, my + ny * bend)
    # sleeve (shoulder -> 45% toward elbow)
    s_end = (sx + (elbow[0] - sx) * sleeve_len, sy + (elbow[1] - sy) * sleeve_len)
    arm_w = H_world * 0.058
    fore_w = H_world * 0.048
    paste_limb(frame, view, (sx, sy), s_end, arm_w, sleeve_color, ow_world=H_world * 0.008)
    paste_limb(frame, view, s_end, elbow, fore_w, skin_color, ow_world=H_world * 0.008)
    paste_limb(frame, view, elbow, (hx, hy), fore_w, skin_color, ow_world=H_world * 0.008)
    paste_hand(frame, view, (hx, hy), H_world * 0.040, fill=skin_color, fingers=hand_fingers, angle=hand_angle)


# ---------------------------------------------------------------------------
# The ghost (one consistent woman in white saree, long black hair)
# ---------------------------------------------------------------------------

def _ghost_draw(pen, mood="hollow"):
    cx = 240.0
    # long black hair behind the body
    pen.rrect(134, 62, 346, 700, r=108, fill=G_HAIR, ow=8)
    pen.line([(176, 240), (158, 600)], fill=(40, 36, 48), width=6)
    pen.line([(312, 230), (330, 590)], fill=(40, 36, 48), width=6)
    # lower saree (flared, tattered hem)
    sar = [(124, 672), (356, 672), (404, 906), (372, 966), (336, 922), (300, 978),
           (262, 928), (226, 980), (188, 924), (150, 968), (128, 906), (84, 880)]
    pen.poly(sar, G_SAREE, ow=8)
    pen.poly([(326, 680), (360, 680), (400, 900), (372, 960), (344, 920)], G_SAREE_SHADE, ow=5)
    for x, bx in ((160, 150), (206, 196), (252, 246), (298, 290)):
        pen.line([(x, 704), (bx, 952)], fill=G_SAREE_SHADE, width=5)
    pen.line([(118, 850), (384, 850)], fill=G_SAREE_SHADE, width=6)
    # blouse + pallu over left shoulder crossing the torso
    pen.rrect(cx - 96, 330, cx + 96, 668, r=34, fill=G_BLOUSE, ow=8)
    pen.poly([(322, 340), (344, 352), (332, 520), (300, 660), (250, 690), (268, 566), (296, 436)], G_SAREE, ow=7)
    pen.poly([(296, 430), (318, 444), (282, 640), (262, 668), (252, 654)], G_SAREE_SHADE, ow=4)
    # thin pale arms
    for side in (-1, 1):
        sx = cx + side * 96
        elbow = (cx + side * 138, 520)
        hand = (cx + side * 150, 700)
        pen.poly([(sx - 26, 350), (sx + 26, 350), (sx + 30, 440), (sx - 28, 440)], G_BLOUSE, ow=6)
        pen.limb([(sx, 392), elbow], G_SKIN, 38, ow=6)
        pen.limb([elbow, hand], G_SKIN, 34, ow=6)
        pen.ellipse(hand[0] - 26, hand[1] - 28, hand[0] + 26, hand[1] + 28, G_SKIN, ow=6)
        for k in range(3):
            pen.line([(hand[0] - 12 + k * 11, hand[1] + 8), (hand[0] - 12 + k * 11, hand[1] + 32)],
                     fill=G_SKIN_SHADE, width=4)
    # neck
    pen.rect(cx - 26, 282, cx + 26, 350, G_SKIN, ow=6)
    # head
    pen.rrect(cx - 74, 94, cx + 74, 296, r=62, fill=G_SKIN, ow=8)
    # hair curtains + top
    pen.rrect(cx - 86, 78, cx + 86, 206, r=62, fill=G_HAIR, ow=7)
    pen.poly([(cx - 86, 196), (cx - 44, 138), (cx - 8, 176), (cx - 4, 112), (cx + 16, 112),
              (cx + 20, 176), (cx + 52, 134), (cx + 86, 192), (cx + 78, 84), (cx - 78, 84)], G_HAIR, ow=6)
    pen.poly([(cx - 86, 190), (cx - 58, 214), (cx - 52, 420), (cx - 86, 520), (cx - 96, 360)], G_HAIR, ow=6)
    pen.poly([(cx + 86, 186), (cx + 60, 214), (cx + 56, 420), (cx + 90, 520), (cx + 98, 356)], G_HAIR, ow=6)
    # flat pale forehead + subtle red bindi
    pen.ellipse(cx - 6, 132, cx + 6, 144, (128, 22, 26), outline=False)
    # hollow eyes
    for side in (-1, 1):
        ex = cx + side * 36
        ey = 194
        pen.ellipse(ex - 30, ey - 34, ex + 30, ey + 34, G_BLACK, outline=False)
        pen.ellipse(ex - 12, ey - 12, ex - 2, ey - 2, (236, 242, 242) if mood != "smile" else (255, 90, 70), outline=False)
        pen.ellipse(ex + 2, ey - 10, ex + 10, ey - 2, (236, 242, 242) if mood != "smile" else (255, 90, 70), outline=False)
        # dark drip below the socket
        pen.line([(ex, ey + 30), (ex + 3, ey + 64)], fill=(48, 40, 56), width=6)
        pen.ellipse(ex - 34, ey - 40, ex + 34, ey + 38, None, ow=4)
    # nose
    pen.line([(cx + 2, 214), (cx + 10, 238), (cx - 2, 242)], fill=(96, 110, 124), width=5)
    # mouth
    my = 262
    if mood == "smile":
        pen.poly([(cx - 34, my - 6), (cx - 16, my + 8), (cx + 16, my + 8), (cx + 34, my - 6),
                  (cx + 22, my + 24), (cx - 22, my + 24)], (20, 10, 16), ow=6)
        for tx in (-16, -6, 4, 14):
            pen.line([(cx + tx, my + 2), (cx + tx, my + 12)], fill=(224, 220, 204), width=4)
    else:
        pen.ellipse(cx - 27, my - 18, cx + 27, my + 34, G_BLACK, ow=6)
        for tx in (-18, -8, 2, 12):
            pen.poly([(cx + tx, my - 14), (cx + tx + 8, my - 14), (cx + tx + 4, my - 2)], (218, 220, 208), ow=2)
        pen.ellipse(cx - 14, my + 12, cx + 14, my + 28, (66, 30, 44), outline=False)
    # thin black strands falling over the face
    pen.line([(cx - 70, 186), (cx - 74, 372)], fill=G_HAIR, width=6)
    pen.line([(cx + 72, 184), (cx + 78, 360)], fill=G_HAIR, width=6)


@lru_cache(maxsize=None)
def ghost_sprite(mood: str = "hollow") -> Image.Image:
    img = Image.new("RGBA", (int(480 * SPRITE_SCALE), int(1000 * SPRITE_SCALE)), (0, 0, 0, 0))
    pen = Pen(img, k=SPRITE_SCALE)
    _ghost_draw(pen, mood=mood)
    # slight transparency; pasted with tint in most shots
    alpha = img.getchannel("A").point(lambda v: int(v * 0.94))
    img.putalpha(alpha)
    img.save(ASSET_DIR / f"ghost_{mood}.png")
    return img


# ---------------------------------------------------------------------------
# Mirror (ornate old mirror + reflections)
# ---------------------------------------------------------------------------

def make_mirror(target_h_px: int, mode: str = "dull", *, ghost: float = 0.0, ghost_scale: float = 1.0,
                ghost_dy: float = 0.0, ghost_mood: str = "hollow", hero_ref: float = 1.0,
                hero_expr: str = "scared", trapped: float = 0.0, cracks: float = 0.0,
                hand_out: float = 0.0, ripples: float = 0.0, glow: float = 0.0) -> Image.Image:
    """Build the old mirror image at target pixel height (logical 260x360).

    mode: 'dull' (newly unwrapped), 'reflection' (Rohan reflection + optional ghost),
          'trapped' (Rohan trapped inside the glass), 'back' (wooden back).
    """
    s = max(0.4, target_h_px / MIRROR_H)
    cw, ch = int(round(MIRROR_W * s)), int(round(MIRROR_H * s))
    img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    pen = Pen(img, k=s)

    if mode == "back":
        pen.rrect(0, 0, MIRROR_W, MIRROR_H, r=40, fill=(112, 82, 46), ow=8)
        pen.rrect(16, 16, MIRROR_W - 16, MIRROR_H - 16, r=30, fill=(92, 64, 38), ow=5)
        pen.ellipse(88, 116, 172, 200, (74, 50, 30), ow=6)
        pen.ellipse(112, 140, 148, 176, (112, 82, 46), ow=4)
        pen.line([(130, 200), (130, 318)], fill=(70, 46, 28), width=8)
        pen.line([(90, 318), (170, 318)], fill=(70, 46, 28), width=10)
        pen.line([(24, 300), (236, 300)], fill=(74, 50, 30), width=4)
        return img

    # frame
    pen.rrect(0, 0, MIRROR_W, MIRROR_H, r=40, fill=(122, 90, 48), ow=9)
    pen.rrect(12, 12, MIRROR_W - 12, MIRROR_H - 12, r=32, fill=(88, 62, 34), ow=5)
    # crest ornaments
    pen.ellipse(108, 4, 152, 40, (150, 112, 60), ow=6)
    pen.ellipse(74, 12, 108, 42, (132, 98, 52), ow=5)
    pen.ellipse(152, 12, 186, 42, (132, 98, 52), ow=5)
    # glass rect (logical)
    gx0, gy0, gx1, gy1 = 32, 32, 228, 328
    gw, gh = gx1 - gx0, gy1 - gy0
    content = Image.new("RGBA", (int(round(gw * s)), int(round(gh * s))), (0, 0, 0, 0))
    cpen = Pen(content, k=s)

    # --- reflected room inside the glass (local coords 0..gw, 0..gh) ---
    cpen.rect(0, 0, gw, gh, (46, 60, 84) if mode != "trapped" else (26, 34, 52), outline=False)
    if mode == "trapped":
        cpen.rect(0, 0, gw, 40, (18, 24, 40), outline=False)
        cpen.rect(0, 250, gw, gh, (16, 18, 28), outline=False)
    else:
        # floor
        cpen.rect(0, 232, gw, gh, (52, 40, 44), outline=False)
        cpen.line([(0, 232), (gw, 232)], width=5)
        # window on the right (mirror-flipped room)
        cpen.rect(140, 44, 208, 140, (92, 62, 44), ow=6)
        cpen.rect(150, 54, 198, 130, (18, 24, 56), ow=4)
        cpen.ellipse(166, 66, 190, 90, (248, 240, 204), ow=4)
        cpen.line([(174, 54), (174, 130)], width=4)
        cpen.line([(150, 94), (198, 94)], width=4)
        # open wardrobe behind him (left)
        cpen.rect(28, 92, 84, 236, (92, 60, 40), ow=5)
        cpen.rect(34, 100, 62, 232, (14, 14, 24), ow=4)
        cpen.line([(40, 150), (58, 150)], fill=(70, 48, 34), width=4)
        cpen.line([(40, 190), (58, 190)], fill=(70, 48, 34), width=4)
        # bed low on the right
        cpen.rrect(96, 200, 222, 250, r=12, fill=(120, 86, 62), ow=6)
        cpen.rrect(108, 190, 156, 216, r=10, fill=(220, 214, 202), ow=4)
        cpen.poly([(150, 196), (220, 202), (216, 242), (158, 238)], (104, 40, 46), ow=5)
        if glow > 0:
            cpen.rect(0, 0, gw, gh, (60, 90, 130), outline=False)

    # --- reflected hero ---
    if mode in ("reflection", "trapped") and hero_ref > 0:
        spr = rohan_sprite("front", expr="scared", eyes="wide", mouth="scream" if mode == "trapped" else "fear")
        if mode == "trapped":
            # big trapped face + shoulders filling the glass
            th = int(gh * s * 1.18)
            tw = int(th * spr.width / spr.height)
            im = spr.resize((tw, th), Image.LANCZOS)
            im = _tint(im, (0.72, 0.86, 1.0), 0.95)
            x = (content.width - tw) // 2
            y = int(content.height * 0.96 - th)
            content.paste(im, (x, y), im)
            # hands pressed on the glass from inside
            for hx_rel, flip in ((0.20, False), (0.80, True)):
                hxp = int(content.width * hx_rel)
                hyp = int(content.height * 0.72)
                r = int(content.width * 0.115)
                lay = Image.new("RGBA", (r * 4, r * 4), (0, 0, 0, 0))
                d = ImageDraw.Draw(lay)
                c = r * 2
                d.ellipse((c - r - 5, c - r - 5, c + r + 5, c + r + 5), fill=BLACK)
                d.ellipse((c - r, c - r, c + r, c + r), fill=(196, 214, 232))
                for i in range(4):
                    fx = c - r * 0.62 + i * r * 0.42
                    d.rounded_rectangle((fx - r * 0.15, c - r * 1.65, fx + r * 0.15, c - r * 0.45), radius=r * 0.15,
                                        fill=(196, 214, 232), outline=BLACK, width=5)
                lay = lay.resize((content.width // 4, content.width // 4), Image.LANCZOS)
                _paste_rgba_alpha(content, lay, hxp - lay.width // 2, hyp - lay.height // 2, 0.96)
            # glass ripples / scratches
            for k in range(3):
                cpen_arc = None
            overlay_pen = Pen(content, k=s)
            overlay_pen.arc(28, 150, gw - 28, gh - 40, 200, 340, fill=(190, 220, 240), width=4)
            overlay_pen.line([(20, 84), (44, 110)], fill=(210, 228, 242), width=4)
        else:
            th = int(gh * s * 0.86)
            tw = int(th * spr.width / spr.height)
            im = spr.resize((tw, th), Image.LANCZOS)
            im = _tint(im, (0.82, 0.92, 1.0), 0.96)
            x = (content.width - tw) // 2
            y = int(content.height * 0.99 - th)
            if hero_ref < 1.0:
                im = im.copy()
                im.putalpha(im.getchannel("A").point(lambda v: int(v * hero_ref)))
            content.paste(im, (x, y), im)

    # --- ghost inside the reflection, behind the reflected hero ---
    if ghost > 0.01 and mode in ("reflection", "trapped"):
        gspr = ghost_sprite(ghost_mood)
        gh_px = int(gh * s * 0.95 * ghost_scale)
        gw_px = int(gh_px * gspr.width / gspr.height)
        gim = gspr.resize((gw_px, gh_px), Image.LANCZOS)
        gim = _tint(gim, (0.74, 0.88, 0.98), min(1.0, ghost) * 0.92)
        gx = (content.width - gw_px) // 2
        gy = int(content.height * 0.90 + ghost_dy * s - gh_px)
        _paste_rgba_alpha(content, gim, gx, gy, 1.0)
        if ripples > 0:
            op = Pen(content, k=s)
            for i in range(3):
                rr = int((60 + i * 38 + ripples * 30) * s)
                op.ellipse(content.width / s / 2 - rr / s, 150 - rr / s / 2,
                           content.width / s / 2 + rr / s, 150 + rr / s / 2, None, ow=3)

    # --- glass tint/sheen, cracks ---
    op = Pen(content, k=s)
    if mode == "dull":
        for (cx0, cy0, w, h) in ((20, 40, 80, 44), (60, 96, 110, 34), (18, 170, 70, 50), (112, 214, 88, 40)):
            op.ellipse(cx0, cy0, cx0 + w, cy0 + h, (58, 72, 84), outline=False)
    # diagonal sheen
    op.poly([(20, 0), (52, 0), (0, 110), (0, 74)], (218, 232, 242), ow=0, outline=False)
    op.poly([(70, 0), (84, 0), (8, 150), (0, 150)], (190, 210, 224), ow=0, outline=False)
    if mode == "reflection":
        op.rect(0, 0, gw, gh, None, outline=False)
    if cracks > 0:
        mx, my = gw * 0.52, gh * 0.44
        for ang, ln in ((20, 150), (70, 130), (120, 160), (165, 120), (215, 150), (275, 130), (330, 150)):
            a = math.radians(ang)
            x1 = mx + math.cos(a) * ln * cracks
            y1 = my + math.sin(a) * ln * cracks
            op.line([(mx, my), ((mx + x1) / 2 + 8, (my + y1) / 2 - 6), (x1, y1)], fill=(218, 234, 244), width=4)
        op.ellipse(mx - 10, my - 10, mx + 10, my + 10, (230, 240, 248), ow=3)

    # composite glass into the frame with a rounded mask
    gm = Image.new("L", content.size, 0)
    ImageDraw.Draw(gm).rounded_rectangle((0, 0, content.width - 1, content.height - 1), radius=int(20 * s), fill=255)
    content.putalpha(Image.composite(content.getchannel("A"), Image.new("L", content.size, 0), gm))
    img.alpha_composite(content, (int(round(gx0 * s)), int(round(gy0 * s))))

    # redraw frame edges on top + glass shine
    pen.rrect(0, 0, MIRROR_W, MIRROR_H, r=40, fill=None, ow=9)
    pen.rrect(gx0, gy0, gx1, gy1, r=22, fill=None, ow=6)
    pen.line([(gx0 + 18, gy0 + 86), (gx0 + 62, gy0 + 34)], fill=(232, 240, 248), width=7)
    pen.line([(gx0 + 16, gy0 + 128), (gx0 + 38, gy0 + 100)], fill=(214, 228, 240), width=5)
    # corner studs
    for (sx, sy) in ((22, 22), (MIRROR_W - 22, 22), (22, MIRROR_H - 22), (MIRROR_W - 22, MIRROR_H - 22)):
        pen.ellipse(sx - 6, sy - 6, sx + 6, sy + 6, (198, 158, 84), ow=3)
    if glow > 0:
        # cold rim light around the frame
        pen.rrect(-2, -2, MIRROR_W + 2, MIRROR_H + 2, r=42, fill=None, ow=4)
    return img


def make_mirror_back(target_h_px: int) -> Image.Image:
    return make_mirror(target_h_px, "back")


# ---------------------------------------------------------------------------
# Screen-space cinematic overlays (cached)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def vignette_overlay() -> Image.Image:
    h, w = RH, RW
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w / 2) / (w / 2)
    ny = (yy - h / 2) / (h / 2)
    r = np.sqrt(nx * nx + ny * ny)
    a = np.clip((r - 0.55) / 0.75, 0.0, 1.0) ** 1.5 * 150.0
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., 0] = 6
    rgba[..., 1] = 8
    rgba[..., 2] = 18
    rgba[..., 3] = a.astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


@lru_cache(maxsize=None)
def fog_overlay() -> Image.Image:
    rng = np.random.default_rng(5)
    sw, sh = RW // 20, RH // 20
    small = rng.random((sh, sw)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8), "L").resize((RW, RH), Image.BICUBIC)
    im = im.filter(ImageFilter.GaussianBlur(16))
    arr = np.asarray(im).astype(np.float32) / 255.0
    alpha = np.clip((arr - 0.34) * 1.8, 0.0, 1.0) * 46.0
    rgba = np.zeros((RH, RW, 4), dtype=np.uint8)
    rgba[..., 0] = 186
    rgba[..., 1] = 200
    rgba[..., 2] = 222
    rgba[..., 3] = alpha.astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


@lru_cache(maxsize=None)
def dust_overlay() -> Image.Image:
    rng = random.Random(9)
    w, h = RW, RH * 2
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(80):
        x = rng.randint(0, w)
        y = rng.randint(0, RH)
        r = rng.choice([1, 1, 2, 2, 3])
        a = rng.randint(36, 120)
        color = rng.choice([(224, 232, 246), (200, 214, 236), (255, 226, 180)])
        for yy in (y, y + RH):
            d.ellipse((x - r, yy - r, x + r, yy + r), fill=color + (a,))
    return layer.filter(ImageFilter.GaussianBlur(0.7))


def apply_cinematic_fx(frame: Image.Image, t_global: float, fog_strength: float = 0.55, vignette: float = 1.0,
                       dust: bool = True) -> Image.Image:
    if fog_strength > 0:
        f = fog_overlay()
        if fog_strength != 1.0:
            f = f.copy()
            f.putalpha(f.getchannel("A").point(lambda v: int(v * fog_strength)))
        frame.paste(f, (0, 0), f)
    if dust:
        d = dust_overlay()
        off = int((t_global * 26) % RH)
        crop = d.crop((0, off, RW, off + RH))
        frame.paste(crop, (0, 0), crop)
    if vignette > 0:
        v = vignette_overlay()
        if vignette < 1.0:
            v = v.copy()
            v.putalpha(v.getchannel("A").point(lambda a: int(a * vignette)))
        frame.paste(v, (0, 0), v)
    return frame


def flashlight_cone(frame: Image.Image, cx: float, cy: float, radius: float, strength: float = 0.55) -> Image.Image:
    """Soft cold glow added around a point (screen coords) - used for the mirror reveal."""
    if strength <= 0:
        return frame
    yy, xx = np.mgrid[0:RH, 0:RW].astype(np.float32)
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    mask = np.clip(1.0 - r / radius, 0.0, 1.0) ** 2 * strength
    arr = np.asarray(frame).astype(np.float32)
    arr[..., 0] += mask * 70
    arr[..., 1] += mask * 100
    arr[..., 2] += mask * 140
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def flash_white(frame: Image.Image, amount: float) -> Image.Image:
    amount = max(0.0, min(1.0, amount))
    if amount <= 0:
        return frame
    white = Image.new("RGB", frame.size, (235, 244, 255))
    return Image.blend(frame, white, amount)


def fade_dark(frame: Image.Image, amount: float) -> Image.Image:
    amount = max(0.0, min(1.0, amount))
    if amount <= 0:
        return frame
    black = Image.new("RGB", frame.size, (3, 3, 8))
    return Image.blend(frame, black, amount)
