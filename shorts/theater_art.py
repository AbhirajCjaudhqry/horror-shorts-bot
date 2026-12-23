"""Flat 2D art for "बसंत टॉकीज़" (Part 1).

New world: one village cinema hall ("Basant Talkies"), its corridor counter,
Ravi's home kitchen, plus the cast: Ravi, Tina, Maa, the little girl in the
red frock and the audience. Everything is drawn with Pillow (flat fills, thick
black outlines). World coordinates are 1080 wide; the hall is 2120 tall.
"""
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageFilter

from .cartoon import BLACK, Pen
from .settings import FONT_DIR
from .theater_fx import add_light, texture

W, H = 1080, 1920
RENDER_SCALE = 2.0 / 3.0
RW, RH = int(W * RENDER_SCALE), int(H * RENDER_SCALE)
HALL_H = 2120
K = 1.5

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
SKIN = (196, 138, 96)
SKIN_D = (164, 110, 74)
HAIR = (26, 22, 26)
BLUE = (70, 104, 148)
BLUE_D = (52, 80, 118)
PANTS = (36, 42, 70)
YELLOW = (232, 180, 62)
RED_FROCK = (178, 38, 40)
RED_D = (126, 28, 34)
GREEN = (62, 112, 84)
GREEN_D = (44, 82, 62)
WHITE = (238, 236, 228)
STEEL = (186, 194, 200)
STEEL_D = (140, 150, 158)
TEAL_BG = (16, 30, 35)
TEAL_D = (9, 17, 21)
FLOOR = (8, 14, 18)
SEAT_RED = (112, 32, 38)
SEAT_HI = (136, 44, 48)

# ---------------------------------------------------------------------------
# Hall layout (locked world coordinates)
# ---------------------------------------------------------------------------
SCREEN = (96, 200, 984, 648)  # x0, y0, x1, y1
ROWS = [740, 850, 960, 1070, 1180, 1290, 1400]
COLS = [335, 497, 659, 821, 983]
RAVI = (497, 1400)   # seat col, row top
TINA = (659, 1400)
ROW_BASE = 1562
GIRL_STEP = (152, 1340)
GIRL_SEAT = (335, 1400)

SHIRTS = [(70, 104, 148), (150, 70, 60), (86, 120, 92), (170, 140, 70), (120, 90, 140),
          (60, 120, 130), (190, 100, 60), (200, 190, 170), (90, 90, 110), (160, 60, 90)]
SKINS = [(196, 138, 96), (176, 120, 82), (150, 98, 66), (214, 160, 118)]
HAIRS = [(26, 22, 26), (40, 30, 28), (110, 106, 110), (176, 172, 170), (58, 40, 32)]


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
    def __init__(self, x: float, y: float, w: float):
        self.x, self.y, self.w = float(x), float(y), float(w)
        self.h = self.w * 16.0 / 9.0
        self.s = RW / self.w

    def pt(self, wx: float, wy: float) -> tuple[float, float]:
        return ((wx - self.x) * self.s, (wy - self.y) * self.s)


def font(size: float, k: float = 1.0, bold: bool = True) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / "Mukta-Bold.ttf"), int(size * k))


# ---------------------------------------------------------------------------
# Audience layout
# ---------------------------------------------------------------------------
def _audience() -> list[dict]:
    rng = random.Random(7)
    out = []
    for r, yt in enumerate(ROWS[:-1]):
        for cx in COLS:
            if rng.random() < 0.12:
                continue
            out.append({"row": r, "cx": cx, "yt": yt, "seed": rng.randrange(100000)})
    out.append({"row": 6, "cx": COLS[4], "yt": ROWS[6], "seed": rng.randrange(100000)})
    return out


AUD = _audience()


def _person_cols(seed: int):
    rng = random.Random(seed)
    return rng.choice(SKINS), rng.choice(HAIRS), rng.choice(SHIRTS), rng.random()


def _shade(col, f: float, add: int = 0):
    return tuple(max(0, min(255, int(v * f) + add)) for v in col)


def _seat(pen: Pen, cx: float, yt: float):
    # base shadow + armrest caps
    pen.rrect(cx - 84, yt + 46, cx + 84, yt + 82, r=12, fill=(32, 24, 26), ow=5)
    pen.rrect(cx - 74, yt - 2, cx + 74, yt + 138, r=26, fill=SEAT_RED, ow=6)
    pen.rrect(cx - 60, yt + 8, cx + 60, yt + 92, r=19, fill=SEAT_HI, outline=False)
    # top rim light + side shade (velvet feel)
    pen.arc(cx - 54, yt + 8, cx + 54, yt + 88, 195, 345, fill=(196, 92, 84), width=5)
    pen.rrect(cx - 70, yt + 98, cx + 70, yt + 134, r=14, fill=(82, 22, 28), outline=False)
    # tufted buttons
    for bx in (-28, 28):
        for by in (42, 88):
            pen.ellipse(cx + bx - 5, yt + by - 5, cx + bx + 5, yt + by + 5, (98, 26, 32), outline=False)
            pen.ellipse(cx + bx - 4, yt + by - 4, cx + bx - 1, yt + by - 1, (176, 76, 70), outline=False)
    pen.line([(cx, yt + 100), (cx, yt + 130)], fill=(50, 14, 20), width=5)
    # worn/torn seat cover on some seats
    if (int(cx) + int(yt)) % 3 == 0:
        pen.line([(cx - 42, yt + 114), (cx - 10, yt + 104), (cx + 24, yt + 116)], fill=(142, 112, 92), width=4)
    elif (int(cx) * 3 + int(yt)) % 5 == 0:
        pen.rrect(cx + 22, yt + 104, cx + 50, yt + 122, r=5, fill=(128, 104, 86), ow=3)


def _person_back(pen: Pen, cx: float, yt: float, seed: int):
    skin, hair, shirt, r = _person_cols(seed)
    rng = random.Random(seed + 91)
    hw = 30 + r * 8
    # torso with shoulder light + cloth folds
    pen.rrect(cx - 60, yt - 20, cx + 60, yt + 74, r=26, fill=shirt, ow=6)
    pen.rrect(cx - 44, yt - 15, cx + 44, yt - 3, r=7, fill=_shade(shirt, 1.22, 18), outline=False)
    pen.line([(cx - 34, yt + 8), (cx - 26, yt + 46)], fill=_shade(shirt, 0.70), width=4)
    pen.line([(cx + 34, yt + 8), (cx + 28, yt + 40)], fill=_shade(shirt, 0.70), width=4)
    # dupatta / shawl on some shoulders
    if r > 0.80:
        pen.poly([(cx - 58, yt - 16), (cx + 58, yt - 16), (cx + 40, yt + 22), (cx, yt + 36), (cx - 40, yt + 22)],
                 rng.choice([(196, 72, 84), (222, 190, 96), (86, 140, 150)]), ow=5)
    elif 0.68 < r <= 0.80:  # collar
        pen.poly([(cx - 34, yt - 18), (cx, yt + 6), (cx + 34, yt - 18)], _shade(shirt, 0.68), ow=4)
    # ears + ear ring on some
    for s in (-1, 1):
        ex = cx + s * (hw + 4)
        pen.ellipse(ex - 9, yt - 40 - hw * 0.3, ex + 9, yt - 40 + hw * 0.3, skin, ow=4)
        pen.ellipse(ex - 4, yt - 40 - hw * 0.12, ex + 3, yt - 40 + hw * 0.1, SKIN_D, outline=False)
        if r > 0.80 and s == 1:
            pen.ellipse(ex - 6, yt - 40 + hw * 0.3, ex + 6, yt - 40 + hw * 0.3 + 14, (232, 190, 90), ow=3)
    # neck
    pen.rect(cx - 15, yt - 52, cx + 15, yt - 28, SKIN_D, ow=5)
    # head (back of hair) with shine
    pen.ellipse(cx - hw, yt - 42 - hw * 1.25, cx + hw, yt - 42 + hw * 0.55, hair, ow=6)
    pen.arc(cx - hw + 9, yt - 42 - hw * 1.25 + 7, cx + hw - 9, yt - 42 + hw * 0.4, 198, 332,
            fill=_shade(hair, 1.0, 62), width=5)
    if r > 0.72:  # bun / top knot
        pen.ellipse(cx - 16, yt - 52 - hw * 1.55, cx + 16, yt - 52 - hw * 0.9, hair, ow=5)
        pen.line([(cx - 22, yt - 46 - hw * 1.2), (cx + 22, yt - 48 - hw * 1.2)], fill=(214, 36, 40), width=5)
    elif r < 0.14:  # cap
        pen.rrect(cx - hw - 4, yt - 44 - hw * 1.35, cx + hw + 4, yt - 44 - hw * 0.55, r=12, fill=(206, 196, 176), ow=5)
        pen.line([(cx - hw, yt - 44 - hw * 1.05), (cx + hw, yt - 44 - hw * 1.05)], fill=(150, 140, 124), width=4)
    elif r < 0.22:  # turban
        pen.ellipse(cx - hw - 4, yt - 52 - hw * 1.34, cx + hw + 4, yt - 44 - hw * 0.58, (186, 118, 66), ow=5)
        pen.line([(cx - hw + 6, yt - 50 - hw * 1.02), (cx + hw - 6, yt - 52 - hw * 1.10)], fill=(132, 76, 40), width=5)
        pen.ellipse(cx - 6, yt - 46 - hw * 1.3, cx + 8, yt - 38 - hw * 1.3, (214, 60, 52), ow=3)
    pen.line([(cx - 14, yt - 52 - hw * 0.6), (cx - 10, yt - 40 - hw * 0.2)], fill=_shade(hair, 1.0, 40), width=4)


@lru_cache(maxsize=None)
def hall_bg() -> Image.Image:
    img = Image.new("RGB", (int(W * K), int(HALL_H * K)), TEAL_BG)
    pen = Pen(img, k=K)
    # ---- ceiling with dim tube lights ----
    pen.rect(0, 0, W, 120, TEAL_D, outline=False)
    pen.rect(0, 108, W, 124, (34, 52, 58), outline=False)
    for x in range(40, W - 60, 220):
        pen.rrect(x, 66, x + 104, 82, r=8, fill=(150, 148, 110), ow=4)
    # ---- back wall + panelling ----
    pen.rect(40, 124, W - 40, 700, (21, 38, 44), ow=5)
    for x in range(100, W - 70, 94):
        pen.rrect(x, 132, x + 50, 166, r=6, fill=(15, 28, 34), ow=3)
    # ---- side walls with ribs + sconces ----
    pen.rect(0, 124, 44, HALL_H, (11, 20, 25), outline=False)
    pen.rect(W - 44, 124, W, HALL_H, (11, 20, 25), outline=False)
    for y in range(210, HALL_H, 170):
        pen.rect(8, y, 40, y + 110, (17, 29, 35), outline=False)
        pen.rect(W - 40, y, W - 8, y + 110, (17, 29, 35), outline=False)
    SCONCE_Y = (350, 760, 1170, 1580, 1900)
    for y in SCONCE_Y:
        for sx in (22, W - 22):
            pen.rrect(sx - 14, y - 20, sx + 14, y + 26, r=8, fill=(62, 46, 34), ow=5)
            pen.ellipse(sx - 13, y - 34, sx + 13, y - 6, (250, 206, 120), ow=4)
            pen.ellipse(sx - 6, y - 28, sx + 6, y - 14, (255, 240, 196), outline=False)
    # ---- screen: wooden frame, bevel, inner shadow ----
    pen.rect(58, 164, 1022, 684, (62, 40, 26), ow=8)
    pen.rect(72, 178, 1008, 670, (98, 66, 38), ow=6)
    pen.rect(84, 190, 996, 658, (32, 24, 20), ow=5)
    pen.line([(88, 196), (992, 196)], fill=(14, 10, 10), width=6)
    for ox, oy in ((74, 180), (1006, 180), (74, 668), (1006, 668)):
        pen.ellipse(ox - 13, oy - 13, ox + 13, oy + 13, (156, 110, 58), ow=5)
        pen.ellipse(ox - 5, oy - 5, ox + 5, oy + 5, (90, 58, 30), outline=False)
    # ---- curtain valance (scallops with highlights + tassels) ----
    val = [(72, 176), (1008, 176), (1008, 250)]
    xs = [1008, 950, 890, 830, 770, 710, 650, 590, 530, 470, 410, 350, 290, 230, 170, 110, 72]
    for i, x in enumerate(xs[1:], start=1):
        val.append((x, 224 if i % 2 else 252))
    pen.poly(val, (96, 26, 32), ow=6)
    for i in range(len(xs) - 1):
        xa, xb = xs[i], xs[i + 1]
        xm = (xa + xb) / 2
        pen.arc(xm - 30, 190, xm + 30, 262, 200, 340, fill=(148, 44, 46), width=5)
        if i % 2 == 0:
            pen.line([(xa, 246), (xa, 262)], fill=(210, 164, 74), width=6)
            pen.ellipse(xa - 7, 260, xa + 7, 274, (222, 176, 84), ow=3)
    # ---- side drapes with folds and gold tie-backs ----
    for s in (-1, 1):
        if s < 0:
            pts = [(46, 210), (150, 210), (132, 700), (88, 724), (46, 700)]
        else:
            pts = [(1034, 210), (930, 210), (948, 700), (992, 724), (1034, 700)]
        pen.poly(pts, (112, 30, 36), ow=6)
        for k in range(3):
            xo = 60 + k * 28
            x1 = xo - 6
            x2 = xo + 4
            if s < 0:
                pen.line([(xo, 216), (xo - 4, 470), (x1 + 26, 706)], fill=(74, 18, 24), width=5)
                pen.line([(xo + 12, 216), (xo + 10, 470)], fill=(150, 48, 48), width=4)
            else:
                pen.line([(W - xo, 216), (W - xo + 4, 470), (W - (x1 + 26), 706)], fill=(74, 18, 24), width=5)
                pen.line([(W - xo - 12, 216), (W - xo - 10, 470)], fill=(150, 48, 48), width=4)
        tx = 92 if s < 0 else 988
        pen.rrect(tx - 44, 466, tx + 44, 486, r=8, fill=(206, 160, 72), ow=4)
    # ---- stage strip with boards, carpet, speakers ----
    pen.rect(0, 684, W, 762, (28, 22, 22), ow=6)
    pen.rect(0, 690, W, 704, (56, 40, 32), outline=False)
    for x in range(56, W, 92):
        pen.line([(x, 706), (x, 760)], fill=(46, 34, 30), width=4)
    pen.rect(120, 726, 960, 752, (84, 26, 32), ow=4)
    for sx in (170, 910):
        pen.rrect(sx - 46, 700, sx + 46, 790, r=8, fill=(38, 32, 32), ow=5)
        pen.ellipse(sx - 28, 714, sx + 28, 770, (62, 56, 56), ow=4)
        pen.ellipse(sx - 11, 730, sx + 11, 752, (28, 24, 24), ow=3)
    # ---- aisle, carpet runner, steps, handrail ----
    pen.rect(0, 762, 262, HALL_H, (24, 38, 43), outline=False)
    pen.rect(96, 762, 196, HALL_H, (72, 26, 32), outline=False)
    pen.line([(104, 762), (104, HALL_H)], fill=(108, 42, 48), width=5)
    pen.line([(188, 762), (188, HALL_H)], fill=(108, 42, 48), width=5)
    pen.line([(146, 762), (146, HALL_H)], fill=(60, 20, 26), width=4)
    for y in range(884, 2010, 96):
        pen.rect(0, y, 262, y + 15, (46, 66, 68), ow=4)
        pen.rect(0, y + 15, 262, y + 30, (12, 20, 24), outline=False)
        pen.line([(40, y + 7), (90, y + 7)], fill=(72, 96, 96), width=4)
    pen.rect(262, 762, 274, HALL_H, (8, 12, 16), outline=False)
    pen.line([(30, 800), (30, 1990)], fill=(126, 96, 58), width=6)
    # cobweb in the top-left corner of the aisle
    for a in range(5):
        pen.line([(0, 770), (70 + a * 30, 900 + a * 44)], fill=(110, 124, 124), width=2)
    pen.arc(0, 770, 190, 990, 20, 78, fill=(110, 124, 124), width=2)
    # ---- rows: far to near, people then seat backs ----
    for r, yt in enumerate(ROWS):
        for a in AUD:
            if a["row"] == r:
                _person_back(pen, a["cx"], yt, a["seed"])
        for cx in COLS:
            _seat(pen, cx, yt)
    # ---- front floor ----
    pen.rect(0, 2008, W, HALL_H, FLOOR, outline=False)
    pen.line([(274, 2008), (W, 2008)], fill=(26, 40, 46), width=6)
    # ---- baked lights + texture ----
    add_light(img, 540 * K, 430 * K, 820 * K, 500 * K, (255, 224, 160), 0.07)
    for y in SCONCE_Y:
        for sx in (22, W - 22):
            add_light(img, sx * K, (y - 14) * K, 84 * K, 96 * K, (252, 196, 110), 0.42)
    img = texture(img, 5.0, seed=11)
    return img


@lru_cache(maxsize=None)
def hall_mid() -> Image.Image:
    """1620x3180 master for camera crops."""
    return hall_bg()


# ---------------------------------------------------------------------------
# Exterior: Basant Talkies (1080x1920)
# ---------------------------------------------------------------------------
EXT_POS = {"door": (540, 1512), "board": (540, 540), "bulb": (540, 620)}


@lru_cache(maxsize=None)
def ext_bg() -> Image.Image:
    k = 1.0
    img = Image.new("RGB", (W, H), (20, 24, 52))
    pen = Pen(img, k=k)
    d = ImageDraw.Draw(img)
    # dusk sky bands
    top, hor = (22, 26, 58), (120, 72, 92)
    for i in range(46):
        y0 = i * 24
        u = i / 45.0
        col = tuple(int(lerp(top[j], hor[j], u ** 1.4)) for j in range(3))
        d.rectangle((0, y0, W, y0 + 24), fill=col)
    # stars
    rng = random.Random(3)
    for _ in range(26):
        sx, sy = rng.randint(20, 1060), rng.randint(20, 480)
        if 160 < sx < 930 and 400 < sy < 560:
            continue
        r = rng.choice([2, 2, 3])
        pen.ellipse(sx - r, sy - r, sx + r, sy + r, (236, 232, 214), outline=False)
    # moon
    pen.ellipse(860, 90, 940, 170, (244, 236, 206), ow=5)
    pen.ellipse(888, 108, 912, 132, (220, 210, 176), outline=False)
    # distant tree line
    for tx, th in ((60, 170), (170, 120), (980, 190), (1060, 140)):
        pen.ellipse(tx - 120, 640 - th, tx + 120, 730, (18, 34, 34), outline=False)
    # ground / road
    pen.rect(0, 1520, W, H, (86, 66, 52), outline=False)
    pen.rect(0, 1520, W, 1552, (64, 50, 42), outline=False)
    pen.poly([(340, 1920), (520, 1552), (560, 1552), (460, 1920)], (104, 82, 62), outline=False)
    # building
    pen.rect(130, 400, 950, 1524, (214, 196, 150), ow=9)
    pen.rect(130, 400, 950, 470, (176, 152, 106), ow=8)
    pen.poly([(110, 412), (540, 320), (970, 412)], (70, 40, 36), ow=9)
    # peeling plaster patches
    for (px, py, pw, ph) in ((170, 900, 70, 110), (820, 760, 80, 70), (180, 1370, 60, 90), (880, 1300, 50, 60)):
        pen.rrect(px, py, px + pw, py + ph, r=14, fill=(168, 140, 100), outline=False)
    # marquee board
    pen.rect(210, 492, 870, 662, (96, 30, 30), ow=9)
    pen.rect(232, 512, 848, 642, (150, 34, 30), ow=5)
    for i, (tx, ty) in enumerate(((204, 480), (876, 480), (204, 674), (876, 674))):
        pen.ellipse(tx - 11, ty - 11, tx + 11, ty + 11, (246, 186, 74), ow=5)
    # board text
    d.text((540, 536), "आज: कंचना 2", font=font(84), fill=(252, 228, 150), anchor="mm",
           stroke_width=5, stroke_fill=(70, 18, 18))
    # sign above
    pen.rrect(330, 350, 750, 430, r=16, fill=(74, 46, 34), ow=8)
    d.text((540, 389), "बसंत टॉकीज़", font=font(58), fill=(244, 216, 140), anchor="mm",
           stroke_width=4, stroke_fill=(30, 16, 12))
    # door + warm light
    pen.rect(430, 1180, 650, 1524, (58, 38, 30), ow=9)
    pen.rect(448, 1200, 632, 1524, (238, 178, 80), ow=5)
    pen.poly([(448, 1200), (632, 1200), (632, 1330), (448, 1330)], (250, 206, 120), outline=False)
    pen.rect(540, 1200, 548, 1524, (58, 38, 30), outline=False)
    pen.poly([(448, 1360), (540, 1330), (540, 1524), (448, 1524)], (210, 146, 60), outline=False)
    # ticket window
    pen.rect(716, 1190, 892, 1336, (50, 34, 26), ow=8)
    pen.rect(732, 1206, 876, 1304, (26, 40, 52), ow=5)
    pen.rect(742, 1216, 866, 1294, (98, 140, 164), outline=False)
    pen.line([(804, 1206), (804, 1304)], fill=(50, 34, 26), width=6)
    pen.line([(732, 1256), (876, 1256)], fill=(50, 34, 26), width=5)
    d.text((804, 1358), "खिड़की नं. 1", font=font(26), fill=(90, 66, 44), anchor="mm")
    # posters left
    for i, (px, py, pc) in enumerate(((176, 1200, (120, 40, 44)), (318, 1220, (44, 70, 110)))):
        pen.rect(px, py, px + 116, py + 210, pc, ow=6)
        pen.ellipse(px + 30, py + 26, px + 86, py + 88, (214, 170, 128), ow=4)
        pen.poly([(px + 16, py + 196), (px + 58, py + 110), (px + 100, py + 196)], pc, outline=False)
        pen.poly([(px + 108, py + 22), (px + 124, py + 40), (px + 100, py + 46)], (200, 190, 140), outline=False)
    # cables + horn speaker
    pen.line([(0, 300), (260, 356), (540, 330), (900, 360), (1080, 310)], fill=(10, 10, 16), width=5)
    pen.rect(860, 620, 930, 704, (70, 66, 70), ow=7)
    pen.poly([(860, 636), (812, 610), (812, 716), (860, 690)], (86, 82, 86), ow=7)
    pen.line([(860, 636), (812, 610)], fill=(130, 126, 130), width=5)
    pen.line([(862, 624), (862, 560), (900, 620)], fill=(10, 10, 16), width=4)
    # bulbs over the door
    pen.line([(300, 730), (420, 800), (660, 800), (780, 730)], fill=(12, 12, 18), width=4)
    for bx, by in ((420, 800), (500, 822), (580, 822), (660, 800)):
        pen.ellipse(bx - 9, by - 9, bx + 9, by + 9, (250, 196, 84), ow=4)
    # hanging bulb in front
    pen.line([(118, 160), (118, 860)], fill=(16, 14, 20), width=4)
    pen.ellipse(96, 858, 140, 902, (250, 200, 92), ow=6)
    pen.ellipse(108, 870, 128, 890, (255, 240, 190), outline=False)
    # ---- extra detail pass on the facade ----
    # chipped plaster + water stains under the marquee
    for dx, dl, dw in ((236, 96, 8), (274, 60, 6), (500, 74, 7), (622, 110, 8), (800, 84, 6), (862, 130, 9)):
        pen.poly([(dx, 664), (dx + dw, 664), (dx + dw * 0.6, 664 + dl), (dx + dw * 0.2, 664 + dl * 0.6)],
                 (150, 124, 92), outline=False)
    # wall cracks
    for pts in ([(196, 700), (214, 748), (200, 796), (220, 846)],
                [(880, 960), (858, 1010), (874, 1060), (852, 1118)],
                [(300, 1010), (322, 1052), (308, 1100)]):
        pen.line(pts, fill=(132, 110, 84), width=5)
    # framed grilled windows both sides
    for wx in (170, 762):
        pen.rect(wx, 736, wx + 148, 872, (70, 46, 34), ow=8)
        pen.rect(wx + 14, 750, wx + 134, 858, (22, 32, 46), ow=5)
        pen.poly([(wx + 20, 756), (wx + 74, 756), (wx + 20, 812)], (56, 76, 100), outline=False)
        for gx in range(wx + 36, wx + 130, 24):
            pen.line([(gx, 750), (gx, 858)], fill=(16, 18, 24), width=5)
        pen.line([(wx + 14, 804), (wx + 134, 804)], fill=(16, 18, 24), width=5)
        pen.rect(wx - 10, 872, wx + 158, 892, (150, 126, 92), ow=6)
    # chipped parapet bricks
    for bx in (214, 296, 686, 780):
        pen.rect(bx, 402, bx + 36, 420, (168, 86, 66), ow=4)
        pen.line([(bx + 14, 406), (bx + 14, 416)], fill=(120, 60, 48), width=3)
    # downpipe on the right corner
    pen.rect(914, 470, 938, 1524, (64, 60, 60), ow=6)
    for py in range(560, 1520, 190):
        pen.rect(908, py, 944, py + 16, (92, 86, 82), ow=4)
    pen.poly([(914, 1490), (938, 1490), (956, 1534), (896, 1534)], (58, 54, 54), ow=5)
    # marigold garland over the door frame
    for i in range(25):
        u = i / 24.0
        gx = 418 + 244 * u
        gy = 1156 + 44 * math.sin(u * math.pi)
        col = (232, 146, 44) if i % 2 else (250, 196, 62)
        pen.ellipse(gx - 9, gy - 9, gx + 9, gy + 9, col, ow=3)
        if i % 4 == 2:
            pen.line([(gx, gy + 9), (gx, gy + 30)], fill=(72, 110, 56), width=4)
            pen.ellipse(gx - 8, gy + 26, gx + 8, gy + 46, (84, 128, 62), ow=3)
    # stone threshold step + worn paint at door base
    pen.rect(404, 1524, 676, 1560, (84, 78, 74), ow=6)
    pen.line([(404, 1536), (676, 1536)], fill=(120, 112, 104), width=4)
    # stone slabs on the ground in front
    for sy in (1600, 1700, 1810, 1910):
        pen.line([(0, sy), (W, sy)], fill=(74, 56, 46), width=3)
    for k in range(9):
        sx = 70 + k * 130 + (40 if k % 2 else 0)
        pen.line([(sx, 1600 + (k % 3) * 110), (sx + 16, 1700 + (k % 3) * 110)], fill=(74, 56, 46), width=3)
    # grass tufts at the plinth and a puddle catching the door light
    for gx in (140, 372, 706, 962, 1040):
        for k in range(4):
            pen.line([(gx + k * 7, 1526), (gx + k * 7 - 6 + k * 4, 1496 - (k % 2) * 10)], fill=(40, 74, 48), width=4)
    pen.ellipse(446, 1648, 706, 1706, (44, 40, 48), ow=4)
    pen.ellipse(486, 1660, 666, 1688, (120, 92, 58), outline=False)
    pen.line([(530, 1668), (620, 1668)], fill=(122, 190, 230), width=4)
    # handpump far left
    pen.rect(52, 1500, 84, 1608, (46, 52, 58), ow=6)
    pen.limb([(68, 1584), (68, 1510), (112, 1500)], (52, 58, 64), 16, ow=5)
    pen.rrect(30, 1600, 110, 1630, r=6, fill=(70, 76, 82), ow=5)
    # ---- cycle (detailed) far right ----
    for wx, wy in ((966, 1536), (1038, 1536)):
        pen.ellipse(wx - 40, wy - 40, wx + 40, wy + 40, (30, 30, 40), ow=8)
        pen.ellipse(wx - 28, wy - 28, wx + 28, wy + 28, (86, 66, 52), ow=5)
        for a in range(0, 180, 30):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            pen.line([(wx - 26 * ca, wy - 26 * sa), (wx + 26 * ca, wy + 26 * sa)], fill=(20, 20, 28), width=3)
        pen.ellipse(wx - 7, wy - 7, wx + 7, wy + 7, (150, 150, 156), ow=3)
    pen.line([(966, 1536), (1002, 1474), (1026, 1474), (1002, 1536), (966, 1536)], fill=(34, 34, 44), width=6)
    pen.line([(1002, 1536), (1038, 1536)], fill=(34, 34, 44), width=6)
    pen.line([(1026, 1474), (1038, 1536)], fill=(34, 34, 44), width=6)
    pen.line([(1022, 1466), (1010, 1436), (1040, 1428), (1046, 1452)], fill=(24, 24, 32), width=6)
    pen.rrect(990, 1448, 1026, 1466, r=8, fill=(42, 30, 26), ow=5)
    pen.line([(1026, 1466), (1030, 1500), (1034, 1512)], fill=(30, 30, 40), width=5)
    pen.rrect(960, 1470, 1012, 1484, r=5, fill=(30, 30, 40), ow=4)
    # ---- lighting: bulbs, door spill, moon, hanging lamp ----
    add_light(img, 540, 1400, 190, 170, (255, 198, 112), 0.22)
    add_light(img, 540, 1600, 230, 60, (250, 190, 110), 0.22)
    for bx, by in ((420, 800), (500, 822), (580, 822), (660, 800)):
        add_light(img, bx, by, 46, 46, (255, 216, 140), 0.55)
    add_light(img, 118, 880, 130, 130, (255, 208, 130), 0.45)
    add_light(img, 900, 130, 110, 110, (220, 220, 200), 0.22)
    add_light(img, 540, 560, 420, 120, (255, 200, 120), 0.12)
    img = texture(img, 5.0, seed=21)
    return img


# ---------------------------------------------------------------------------
# Corridor + popcorn counter (1080x1920)
# ---------------------------------------------------------------------------
@lru_cache(maxsize=None)
def corridor_bg() -> Image.Image:
    k = 1.0
    img = Image.new("RGB", (W, H), (24, 34, 38))
    pen = Pen(img, k=k)
    d = ImageDraw.Draw(img)
    pen.rect(0, 0, W, 150, (12, 20, 24), outline=False)
    pen.rect(0, 150, W, 1500, (40, 52, 52), outline=False)
    pen.rect(0, 1500, W, H, (56, 44, 40), outline=False)
    pen.line([(0, 1500), (W, 1500)], width=8)
    # wall stripes + dust
    for x in range(0, W, 120):
        pen.rect(x, 150, x + 40, 1500, (36, 48, 48), outline=False)
    # old posters on left wall
    rng = random.Random(11)
    for i, (px, py, w_, h_, pc) in enumerate(((50, 420, 180, 280, (110, 44, 44)), (90, 760, 150, 240, (40, 70, 104)),
                                              (40, 1060, 170, 250, (116, 92, 44)))):
        pen.rect(px, py, px + w_, py + h_, (198, 184, 150), ow=6)
        pen.rect(px + 12, py + 12, px + w_ - 12, py + h_ - 54, pc, ow=4)
        pen.ellipse(px + w_ * 0.3, py + 30, px + w_ * 0.7, py + 88, (210, 168, 126), ow=4)
        pen.poly([(px + 10, py + h_ - 22), (px + w_ * 0.55, py + 110), (px + w_ - 10, py + h_ - 22)], pc, outline=False)
        pen.poly([(px + w_ - 30, py + h_ - 30), (px + w_ - 6, py + h_ - 70), (px + w_ - 14, py + h_ - 34)],
                 (60, 50, 44), ow=3)
    # cobweb top-left
    for a in range(0, 5):
        pen.line([(0, 160), (120 + a * 26, 160 + 40 + a * 30)], fill=(160, 164, 160), width=2)
    pen.arc(0, 160, 240, 380, 10, 80, fill=(160, 164, 160), width=2)
    # bulb
    pen.line([(540, 0), (540, 300)], fill=(14, 14, 20), width=4)
    pen.ellipse(512, 296, 568, 352, (250, 198, 88), ow=6)
    pen.ellipse(526, 310, 554, 338, (255, 244, 200), outline=False)
    # counter
    pen.rect(360, 1080, 1040, 1420, (108, 74, 48), ow=9)
    pen.rect(360, 1080, 1040, 1128, (140, 100, 64), ow=7)
    pen.line([(360, 1260), (1040, 1260)], fill=(74, 50, 32), width=5)
    # glass popcorn box
    pen.rect(470, 920, 760, 1080, (150, 190, 190), ow=7)
    pen.rect(486, 940, 744, 1080, (216, 190, 120), outline=False)
    for i in range(34):
        pen.ellipse(496 + (i * 37) % 230, 962 + (i * 53) % 104, 520 + (i * 37) % 230, 986 + (i * 53) % 104,
                    (250, 232, 170), ow=2)
    pen.line([(470, 920), (760, 920)], fill=(60, 80, 80), width=7)
    for tx in (486, 460, 700, 780):
        pen.line([(750, 0), (tx, 920)], fill=(40, 30, 24), width=2)
    # red striped popcorn machine
    pen.rect(800, 880, 1010, 1080, (190, 50, 44), ow=8)
    for sx in range(824, 1000, 36):
        pen.rect(sx, 890, sx + 18, 1076, (240, 224, 190), outline=False)
    pen.rect(790, 860, 1020, 892, (120, 30, 30), ow=6)
    pen.ellipse(860, 792, 952, 884, (190, 50, 44), ow=7)
    pen.ellipse(886, 812, 926, 852, (250, 220, 160), ow=4)
    d.text((910, 840), "POPCORN", font=font(22), fill=(250, 232, 190), anchor="mm")
    # counterman (old man, white cap, moustache)
    pen.rrect(590, 880, 760, 1090, r=40, fill=(206, 198, 180), ow=8)  # body
    pen.rect(640, 830, 710, 900, (196, 138, 96), ow=6)
    pen.ellipse(620, 742, 730, 866, (200, 146, 104), ow=7)
    pen.rrect(612, 716, 738, 782, r=22, fill=(236, 232, 220), ow=7)
    pen.rrect(634, 776, 716, 796, r=8, fill=(226, 222, 212), ow=5)
    for ex in (650, 700):
        pen.ellipse(ex - 10, 806, ex + 10, 826, (250, 248, 240), ow=4)
        pen.ellipse(ex - 4, 810, ex + 4, 820, BLACK, outline=False)
    pen.line([(646, 838), (672, 846), (704, 838)], fill=(232, 228, 218), width=8)
    # counter front text
    d.text((700, 1340), "बसंत टॉकीज़", font=font(48), fill=(70, 46, 28), anchor="mm")

    # ---- extra detail pass: corridor dressing ----
    # dado tiles along the wall bottom + skirting
    pen.rect(0, 1350, 360, 1500, (52, 66, 66), outline=False)
    for tx in range(0, 360, 72):
        pen.line([(tx, 1350), (tx, 1500)], fill=(36, 48, 48), width=4)
    pen.rect(0, 1334, 360, 1352, (84, 72, 58), ow=5)
    # wainscot on the right wall strip
    pen.rect(1030, 150, W, 1500, (34, 44, 44), outline=False)
    pen.line([(1030, 150), (1030, 1500)], fill=(14, 22, 26), width=6)
    # wall clock + cobweb right
    pen.ellipse(116, 340, 212, 436, (46, 34, 28), ow=7)
    pen.ellipse(128, 352, 200, 424, (232, 224, 200), ow=4)
    pen.line([(164, 388), (164, 362)], fill=(30, 26, 26), width=5)
    pen.line([(164, 388), (186, 398)], fill=(30, 26, 26), width=5)
    for a in range(4):
        pen.line([(W, 160), (W - 70 - a * 26, 220 + a * 30)], fill=(150, 158, 154), width=2)
    pen.arc(W - 210, 150, W, 360, 100, 168, fill=(150, 158, 154), width=2)
    # ceiling fan (static) + its rod
    pen.line([(880, 0), (880, 60)], fill=(14, 14, 20), width=6)
    pen.ellipse(862, 52, 898, 84, (72, 80, 84), ow=5)
    for a in (-20, 70, 160, 250):
        ang = math.radians(a)
        pen.limb([(880, 68), (880 + 96 * math.cos(ang), 68 + 20 * math.sin(ang))], (48, 58, 62), 14, ow=4)
    # hanging "interval" board with two chains
    for cx_ in (214, 498):
        pen.line([(cx_, 0), (cx_, 560)], fill=(18, 18, 24), width=4)
    pen.rrect(200, 556, 512, 652, r=10, fill=(150, 34, 30), ow=7)
    pen.rrect(214, 568, 498, 640, r=6, fill=(30, 22, 20), ow=4)
    d.text((356, 602), "इंटरवल", font=font(46), fill=(250, 214, 120), anchor="mm")
    # garland across the counter edge
    for i in range(19):
        u = i / 18.0
        gx = 380 + 660 * u
        gy = 1128 + 30 * math.sin(u * math.pi * 3)
        pen.ellipse(gx - 9, gy - 9, gx + 9, gy + 9, (232, 146, 44) if i % 2 else (250, 196, 62), ow=3)
    # wood panels on the counter front
    for px in range(388, 1030, 82):
        pen.rrect(px, 1160, px + 64, 1408, r=6, fill=(96, 64, 42), ow=4)
    pen.rect(360, 1408, 1040, 1420, (72, 48, 30), ow=5)
    # jars and bottles on the counter left
    for jx, jc, jh in ((390, (190, 70, 50), 92), (438, (206, 170, 74), 76)):
        pen.rrect(jx - 20, 1080 - jh, jx + 20, 1080, r=10, fill=jc, ow=5)
        pen.rrect(jx - 16, 1010 - jh, jx + 16, 1080 - jh + 6, r=5, fill=(150, 70, 50), ow=4)
        pen.rrect(jx - 13, 1086 - jh * 0.62, jx + 13, 1086 - jh * 0.36, r=4, fill=(236, 226, 200), ow=3)
    # counterman apron + collar + arms on the counter
    pen.rrect(604, 916, 748, 1090, r=18, fill=(226, 220, 204), ow=6)
    pen.poly([(626, 892), (676, 922), (726, 892)], (182, 174, 158), ow=5)
    for k in range(2):
        pen.ellipse(668, 940 + k * 44, 684, 956 + k * 44, (150, 142, 128), ow=3)
    pen.limb([(612, 920), (560, 1010), (614, 1052)], (206, 198, 180), 34, ow=7)
    pen.ellipse(598, 1038, 634, 1070, (200, 146, 104), ow=6)
    pen.limb([(742, 920), (800, 1000), (760, 1052)], (206, 198, 180), 34, ow=7)
    pen.ellipse(744, 1038, 780, 1070, (200, 146, 104), ow=6)
    # floor tiles in perspective
    for k in range(5):
        fy = 1500 + k * k * 9 + k * 44
        pen.line([(0, fy), (W, fy)], fill=(40, 32, 30), width=4)
    for k in range(-4, 8):
        pen.line([(W / 2 + k * 90, 1500), (W / 2 + k * 230, H)], fill=(40, 32, 30), width=4)
    # small mat in front of the counter
    pen.rrect(560, 1520, 860, 1610, r=8, fill=(104, 40, 40), ow=5)
    for mx in range(580, 850, 40):
        pen.line([(mx, 1528), (mx + 20, 1602)], fill=(132, 60, 52), width=4)
    # ---- lighting ----
    add_light(img, 540, 330, 300, 280, (255, 208, 120), 0.18)
    add_light(img, 880, 1020, 140, 120, (255, 190, 110), 0.22)
    add_light(img, 920, 1400, 130, 100, (255, 200, 120), 0.15)
    img = texture(img, 5.0, seed=31)
    return img


# ---------------------------------------------------------------------------
# Kitchen (Maa's home) 1080x1920
# ---------------------------------------------------------------------------
@lru_cache(maxsize=None)
def kitchen_bg() -> Image.Image:
    k = 1.0
    img = Image.new("RGB", (W, H), (60, 48, 36))
    pen = Pen(img, k=k)
    d = ImageDraw.Draw(img)
    pen.rect(0, 0, W, 1500, (74, 64, 44), outline=False)
    for x in range(0, W, 140):
        pen.rect(x, 0, x + 50, 1500, (68, 59, 41), outline=False)
    pen.rect(0, 1500, W, H, (44, 36, 34), outline=False)
    pen.line([(0, 1500), (W, 1500)], width=8)
    # window (night)
    pen.rect(700, 330, 980, 700, (52, 38, 28), ow=8)
    pen.rect(716, 346, 964, 684, (14, 20, 48), ow=6)
    pen.ellipse(866, 386, 926, 446, (244, 236, 204), ow=4)
    pen.line([(840, 346), (840, 684)], width=7)
    pen.line([(716, 514), (964, 514)], width=7)
    for fx in (740, 900):
        pen.rect(fx, 520, fx + 12, 680, (70, 50, 34), outline=False)
    for fy in (430, 590):
        pen.rect(730, fy, 958, fy + 10, (70, 50, 34), outline=False)
    # shelf with steel utensils
    pen.rect(120, 520, 600, 548, (52, 38, 26), ow=7)
    for ux, uh in ((170, 62), (250, 46), (330, 70), (420, 52), (500, 60)):
        pen.ellipse(ux - 22, 462 - uh + 40, ux + 22, 524, (176, 184, 190), ow=5)
        pen.ellipse(ux - 10, 470 - uh + 40, ux + 10, 514, (206, 212, 216), outline=False)
    # wall photo of Ravi (alone)
    pen.rect(250, 712, 410, 928, (60, 40, 26), ow=7)
    pen.rect(266, 728, 394, 888, (206, 190, 156), ow=4)
    pen.rrect(286, 848, 374, 894, r=16, fill=BLUE, ow=5)
    pen.poly([(298, 848), (330, 866), (362, 848)], (238, 236, 228), ow=4)
    pen.ellipse(302, 754, 358, 818, SKIN, ow=5)
    pen.rrect(300, 742, 360, 784, r=20, fill=HAIR, ow=5)
    pen.arc(310, 748, 336, 770, 204, 320, fill=(78, 68, 78), width=4)
    pen.line([(314, 790), (324, 788)], fill=(30, 26, 28), width=4)
    pen.line([(336, 788), (346, 790)], fill=(30, 26, 28), width=4)
    pen.arc(316, 794, 346, 814, 20, 160, fill=(120, 66, 50), width=4)
    d.text((330, 908), "रवि", font=font(26), fill=(70, 48, 30), anchor="mm")
    # stove + counter left
    pen.rect(40, 980, 380, 1500, (66, 54, 46), ow=8)
    pen.rect(28, 950, 392, 992, (86, 70, 58), ow=7)
    pen.ellipse(120, 952, 220, 1002, (40, 40, 46), ow=6)
    pen.ellipse(134, 960, 206, 994, (70, 70, 78), outline=False)
    pen.ellipse(250, 930, 360, 978, (176, 184, 190), ow=6)   # kadhai
    pen.ellipse(262, 938, 348, 970, (120, 128, 134), outline=False)
    pen.line([(360, 940), (392, 928)], fill=(30, 28, 32), width=8)
    pen.rect(70, 1080, 350, 1112, (50, 40, 36), ow=5)
    pen.rect(70, 1260, 350, 1292, (50, 40, 36), ow=5)
    for hx in (120, 280):
        pen.ellipse(hx - 8, 1236, hx + 8, 1252, (170, 140, 70), ow=4)
    # window curtain panels + moon light
    pen.poly([(694, 326), (758, 326), (742, 520), (730, 700), (686, 700)], (108, 62, 52), ow=6)
    pen.line([(720, 340), (712, 690)], fill=(78, 42, 36), width=5)
    pen.poly([(986, 326), (922, 326), (938, 520), (950, 700), (994, 700)], (108, 62, 52), ow=6)
    pen.line([(960, 340), (968, 690)], fill=(78, 42, 36), width=5)
    pen.rrect(672, 312, 1008, 330, r=8, fill=(66, 46, 30), ow=6)
    # second shelf with masala jars and a steel canister
    pen.rect(110, 690, 560, 714, (52, 38, 26), ow=7)
    for jx, jc, jh in ((150, (196, 120, 60), 84), (204, (176, 52, 48), 72), (258, (204, 176, 86), 94),
                       (318, (98, 126, 70), 64), (378, (150, 90, 54), 80)):
        pen.rrect(jx - 20, 690 - jh, jx + 20, 690, r=8, fill=jc, ow=5)
        pen.rrect(jx - 22, 690 - jh - 12, jx + 22, 690 - jh + 2, r=6, fill=(72, 54, 44), ow=4)
        pen.rrect(jx - 13, 690 - jh * 0.62, jx + 13, 690 - jh * 0.38, r=4, fill=(236, 226, 200), ow=3)
    pen.rrect(466, 604, 534, 690, r=8, fill=(176, 184, 190), ow=5)
    pen.rrect(456, 594, 544, 612, r=6, fill=(200, 206, 212), ow=4)
    pen.line([(478, 626), (522, 626)], fill=(120, 128, 134), width=4)
    # hanging ladles on hooks right of the photo
    pen.rect(436, 720, 660, 736, (52, 38, 26), ow=6)
    for hx, hl in ((462, 118), (514, 150), (570, 100), (622, 130)):
        pen.line([(hx, 736), (hx, 736 + hl)], fill=(34, 30, 34), width=5)
        pen.ellipse(hx - 22, 736 + hl - 8, hx + 22, 736 + hl + 40, (166, 174, 180), ow=5)
        pen.ellipse(hx - 12, 736 + hl + 2, hx + 12, 736 + hl + 30, (206, 212, 216), outline=False)
    # gas cylinder beside the stove
    pen.rrect(388, 1210, 476, 1500, r=18, fill=(150, 64, 56), ow=8)
    pen.rrect(388, 1330, 476, 1348, r=6, fill=(112, 42, 38), outline=False)
    pen.rrect(404, 1180, 460, 1216, r=8, fill=(72, 74, 80), ow=6)
    pen.ellipse(420, 1164, 444, 1190, (60, 62, 68), ow=5)
    pen.line([(460, 1180), (486, 1236)], fill=(40, 36, 34), width=8)
    # floor tiles + rangoli
    for k in range(5):
        fy = 1500 + k * k * 9 + k * 44
        pen.line([(0, fy), (W, fy)], fill=(38, 32, 30), width=4)
    for k in range(-4, 8):
        pen.line([(W / 2 + k * 90, 1500), (W / 2 + k * 230, H)], fill=(38, 32, 30), width=4)
    rx_, ry_ = 700, 1720
    for r_, col in ((170, (150, 52, 44)), (120, (226, 180, 86)), (76, (150, 52, 44)), (34, (226, 180, 86))):
        pen.arc(rx_ - r_, ry_ - r_ * 0.5, rx_ + r_, ry_ + r_ * 0.5, 0, 360, fill=col, width=8)
    for a in range(0, 360, 45):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        pen.ellipse(rx_ + 132 * ca - 14, ry_ + 66 * sa - 9, rx_ + 132 * ca + 14, ry_ + 66 * sa + 9, (196, 70, 54), ow=3)
    # stack of rotis in a steel plate on the counter
    pen.ellipse(150, 1030, 320, 1074, (176, 184, 190), ow=6)
    for k in range(3):
        pen.ellipse(168 + k * 6, 1004 - k * 12, 302 - k * 6, 1046 - k * 12, (226, 188, 118), ow=5)
    # photos of little Tina tucked in the frame corner (faded)
    # hanging bulb
    pen.line([(540, 0), (540, 250)], fill=(14, 14, 20), width=4)
    pen.ellipse(512, 246, 568, 302, (250, 200, 90), ow=6)
    pen.ellipse(526, 260, 554, 288, (255, 244, 200), outline=False)
    # ---- lighting: bulb cone, window moon, stove glow ----
    add_light(img, 540, 290, 340, 320, (255, 212, 130), 0.18)
    add_light(img, 470, 1180, 300, 240, (255, 210, 130), 0.16)
    add_light(img, 840, 500, 190, 200, (150, 180, 236), 0.20)
    add_light(img, 120, 950, 170, 130, (240, 130, 70), 0.20)
    img = texture(img, 5.0, seed=41)
    return img


# ---------------------------------------------------------------------------
# Screens (film inside the hall) 888x448
# ---------------------------------------------------------------------------
RSW, RSH = 888, 448


def _film_room(pen: Pen):
    pen.rect(0, 0, RSW, RSH, (228, 190, 122), outline=False)
    # wall stripes + dado + floor
    for sx in range(30, RSW, 84):
        pen.rect(sx, 0, sx + 30, 320, (220, 182, 112), outline=False)
    pen.rect(0, 250, RSW, 320, (170, 112, 74), outline=False)
    pen.line([(0, 250), (RSW, 250)], fill=(120, 76, 50), width=5)
    pen.rect(0, 320, RSW, RSH, (150, 96, 62), outline=False)
    pen.line([(0, 320), (RSW, 320)], width=6)
    # patterned rug
    pen.ellipse(120, 336, 760, 440, (176, 66, 70), ow=5)
    pen.ellipse(170, 352, 710, 424, (232, 190, 120), ow=4)
    pen.ellipse(240, 366, 640, 410, (150, 52, 60), ow=3)
    # curtains with folds
    pen.poly([(0, 0), (110, 0), (70, 320), (0, 320)], (150, 44, 48), ow=5)
    pen.poly([(RSW, 0), (RSW - 110, 0), (RSW - 70, 320), (RSW, 320)], (150, 44, 48), ow=5)
    for k in range(3):
        pen.line([(20 + k * 24, 10), (14 + k * 16, 314)], fill=(112, 30, 36), width=5)
        pen.line([(RSW - 20 - k * 24, 10), (RSW - 14 - k * 16, 314)], fill=(112, 30, 36), width=5)
    # picture frame + sofa with cushions
    pen.rect(360, 60, 530, 200, (110, 70, 44), ow=6)
    pen.rect(376, 76, 514, 184, (96, 150, 178), ow=4)
    pen.poly([(384, 152), (440, 104), (466, 130), (496, 96), (508, 152)], (70, 120, 110), outline=False)
    pen.ellipse(470, 88, 496, 114, (248, 214, 130), outline=False)
    pen.rrect(280, 300, 640, 420, r=30, fill=(92, 52, 110), ow=6)
    pen.rrect(296, 308, 624, 328, r=10, fill=(122, 78, 140), outline=False)
    pen.rrect(318, 332, 400, 400, r=14, fill=(206, 140, 70), ow=5)
    pen.rrect(520, 332, 602, 400, r=14, fill=(206, 140, 70), ow=5)
    # ceiling fan + side table with lamp and plant
    pen.line([(444, 0), (444, 26)], fill=(80, 60, 44), width=5)
    pen.ellipse(430, 22, 458, 42, (110, 80, 56), ow=4)
    for dx, dy in ((-46, 8), (46, 8), (-8, 16)):
        pen.limb([(444, 32), (444 + dx, 32 + dy)], (130, 96, 66), 10, ow=3)
    pen.rect(706, 322, 760, 428, (110, 70, 44), ow=5)
    pen.line([(733, 322), (733, 270)], fill=(70, 50, 34), width=5)
    pen.poly([(706, 270), (760, 270), (774, 226), (692, 226)], (246, 214, 130), ow=5)
    pen.ellipse(732, 210, 736, 218, (250, 226, 140), ow=3)
    pen.rrect(790, 372, 838, 428, r=6, fill=(168, 96, 60), ow=4)
    for ly in range(4):
        for lx in range(3):
            pen.ellipse(794 + lx * 16, 336 + ly * 14 - (lx + ly) % 2 * 6, 818 + lx * 16, 366 + ly * 14 - (lx + ly) % 2 * 6,
                        (60, 126, 74), ow=3)


def screen_film(t: float) -> Image.Image:
    """Bright comedy-dance number: heroine + hero dancing in a room."""
    img = Image.new("RGB", (RSW, RSH), (228, 190, 122))
    pen = Pen(img, k=1.0)
    _film_room(pen)
    bob = 8 * math.sin(t * 8.0)
    bob2 = 8 * math.sin(t * 8.0 + 1.6)
    # heroine (left): big hair, pink saree with gold border and jewellery
    hx, hy = 250, 150 + bob
    pen.ellipse(hx - 86, hy - 96, hx + 86, hy + 70, (24, 20, 24), ow=6)
    pen.arc(hx - 66, hy - 88, hx + 10, hy - 10, 204, 320, fill=(78, 68, 78), width=5)
    pen.ellipse(hx - 52, hy - 54, hx + 52, hy + 62, (214, 160, 116), ow=6)
    pen.arc(hx - 44, hy - 26, hx + 44, hy + 58, 28, 152, fill=(176, 120, 84), width=6)
    pen.ellipse(hx - 44, hy + 2, hx - 22, hy + 22, (228, 152, 122), outline=False)
    pen.ellipse(hx + 22, hy + 2, hx + 44, hy + 22, (228, 152, 122), outline=False)
    pen.poly([(hx - 64, hy + 50), (hx + 64, hy + 50), (hx + 108, hy + 250), (hx - 108, hy + 250)], (226, 84, 120), ow=6)
    pen.poly([(hx - 64, hy + 50), (hx + 30, hy + 50), (hx - 20, hy + 250), (hx - 108, hy + 250)], (200, 62, 100), ow=5)
    pen.poly([(hx + 40, hy + 50), (hx + 64, hy + 50), (hx + 108, hy + 250), (hx + 62, hy + 250)], (240, 190, 96), ow=4)
    pen.line([(hx - 2, hy + 70), (hx - 14, hy + 240)], fill=(180, 52, 90), width=5)
    pen.ellipse(hx - 28, hy + 54, hx + 28, hy + 100, (244, 206, 110), ow=4)   # necklace
    pen.ellipse(hx - 6, hy + 70, hx + 6, hy + 90, (196, 30, 36), ow=3)
    for side in (-1, 1):
        pen.ellipse(hx + side * 20 - 8, hy - 8, hx + side * 20 + 8, hy + 8, (250, 250, 246), outline=False)
        pen.ellipse(hx + side * 20 - 3, hy - 4, hx + side * 20 + 3, hy + 4, (30, 24, 28), outline=False)
        pen.line([(hx + side * 28 - 14, hy - 26), (hx + side * 28 + 14, hy - 22)], fill=(30, 24, 28), width=5)
        pen.ellipse(hx + side * 50 - 12, hy + 14, hx + side * 50 + 12, hy + 40, (244, 206, 110), ow=4)   # earring
        hhx = hx + side * 100
        hhy = hy + 70 - side * bob
        pen.limb([(hx + side * 58, hy + 70), (hhx, hhy)], (214, 160, 116), 26, ow=5)
        for k in range(3):
            pen.ellipse(hhx - side * 22 - 12 + k * 2, hhy - 16 + k * 10, hhx - side * 22 + 12 + k * 2, hhy + 6 + k * 10,
                        (244, 206, 110), ow=3)   # bangles
        pen.ellipse(hhx - 18, hhy - 18, hhx + 18, hhy + 18, (214, 160, 116), ow=5)
    pen.arc(hx - 26, hy + 16, hx + 26, hy + 44, 15, 165, fill=(150, 40, 50), width=6)
    pen.ellipse(hx - 6, hy - 24, hx + 6, hy - 12, (190, 30, 36), outline=False)
    # hero (right): green shirt with collar/buttons, moustache
    mx, my = 640, 156 + bob2
    pen.ellipse(mx - 56, my - 72, mx + 56, my + 36, (26, 22, 26), ow=6)
    pen.arc(mx - 40, my - 64, mx + 10, my - 12, 204, 320, fill=(78, 68, 78), width=5)
    pen.ellipse(mx - 48, my - 50, mx + 48, my + 54, (176, 120, 82), ow=6)
    pen.arc(mx - 40, my - 24, mx + 40, my + 50, 28, 152, fill=(140, 92, 60), width=6)
    pen.ellipse(mx - 40, my + 2, mx - 20, my + 20, (198, 144, 100), outline=False)
    pen.poly([(mx - 60, my + 40), (mx + 60, my + 40), (mx + 86, my + 250), (mx - 86, my + 250)], (44, 132, 96), ow=6)
    pen.poly([(mx - 26, my + 40), (mx, my + 70), (mx + 26, my + 40)], (238, 232, 214), ow=4)
    pen.line([(mx, my + 70), (mx, my + 230)], fill=(32, 100, 72), width=5)
    for k in range(3):
        pen.ellipse(mx - 6, my + 96 + k * 44, mx + 6, my + 108 + k * 44, (226, 214, 190), ow=3)
    pen.line([(mx - 28, my + 24), (mx + 28, my + 24)], fill=(26, 22, 26), width=10)
    pen.line([(mx - 28, my + 24), (mx + 28, my + 24)], fill=(26, 22, 26), width=10)
    for side in (-1, 1):
        pen.ellipse(mx + side * 18 - 9, my - 8, mx + side * 18 + 9, my + 8, (250, 250, 246), outline=False)
        pen.ellipse(mx + side * 18 - 4, my - 4, mx + side * 18 + 4, my + 4, (26, 22, 24), outline=False)
        pen.line([(mx + side * 26 - 14, my - 26 - (0 if side < 0 else 6)), (mx + side * 26 + 14, my - 26 + (6 if side > 0 else 0))], fill=(26, 22, 24), width=6)
        hhx = mx + side * 92
        hhy = my + 60 + side * bob2
        pen.limb([(mx + side * 54, my + 62), (hhx, hhy)], (176, 120, 82), 26, ow=5)
        pen.ellipse(hhx - 18, hhy - 18, hhx + 18, hhy + 18, (176, 120, 82), ow=5)
    pen.arc(mx - 22, my + 6, mx + 22, my + 34, 15, 165, fill=(120, 50, 40), width=6)
    # warm lamp glow on the wall
    add_light(img, 733, 250, 150, 150, (255, 224, 150), 0.35)
    # sparkle bits
    for i in range(6):
        sx = 120 + (i * 137) % 660
        sy = 40 + (i * 73) % 240
        pen.ellipse(sx - 5, sy - 5, sx + 5, sy + 5, (252, 240, 180), outline=False)
    return img


def screen_close(turn: float = 0.0, glitch: float = 0.0, t: float = 0.0) -> Image.Image:
    """Heroine close-up on screen. turn 0 = looking off-screen; turn 1 = staring at the boy."""
    img = Image.new("RGB", (RSW, RSH), (60, 26, 30))
    pen = Pen(img, k=1.0)
    # dark room behind
    pen.rect(0, 0, RSW, RSH, (54, 30, 34), outline=False)
    pen.rect(0, 330, RSW, RSH, (36, 22, 26), outline=False)
    for x in (60, 790):
        pen.rect(x, 0, x + 42, 330, (92, 40, 46), outline=False)
    # old film specks and a vertical scratch
    rng0 = random.Random(3)
    for _ in range(14):
        px, py = rng0.randint(10, RSW - 10), rng0.randint(10, RSH - 10)
        pen.ellipse(px - 2, py - 2, px + 2, py + 2, (238, 228, 204), outline=False)
    pen.line([(708, 0), (704, 180), (710, 320), (706, RSH)], fill=(214, 202, 180), width=2)
    cx, cy = 444, 230
    # neck, shoulders and necklace (so she feels like a person, not a floating head)
    pen.poly([(cx - 60, cy + 138), (cx + 60, cy + 138), (cx + 120, RSH), (cx - 120, RSH)], (214, 160, 116), ow=7)
    pen.rect(cx - 40, cy + 110, cx + 40, cy + 160, (176, 124, 88), ow=6)
    pen.poly([(cx - 128, cy + 236), (cx - 60, cy + 196), (cx + 60, cy + 196), (cx + 128, cy + 236), (cx + 150, RSH), (cx - 150, RSH)],
             (226, 84, 120), ow=7)
    pen.poly([(cx - 60, cy + 196), (cx + 60, cy + 196), (cx + 80, RSH), (cx - 80, RSH)], (200, 62, 100), ow=5)
    for k in range(9):
        pen.ellipse(cx - 72 + k * 18, cy + 196 + (14 if 2 < k < 7 else 0), cx - 60 + k * 18, cy + 208 + (14 if 2 < k < 7 else 0),
                    (244, 206, 110), ow=3)
    pen.ellipse(cx - 16, cy + 214, cx + 16, cy + 250, (196, 30, 36), ow=4)
    # big hair with shine
    pen.ellipse(cx - 210, cy - 220, cx + 210, cy + 150, (24, 18, 22), ow=8)
    pen.arc(cx - 156, cy - 200, cx + 30, cy - 60, 204, 318, fill=(78, 68, 78), width=10)
    pen.ellipse(cx - 150, cy - 66, cx - 118, cy + 130, (40, 32, 36), ow=6)
    pen.ellipse(cx + 118, cy - 66, cx + 150, cy + 130, (40, 32, 36), ow=6)
    pen.ellipse(cx - 158, cy + 40, cx - 128, cy + 90, (244, 206, 110), ow=4)   # earrings
    pen.ellipse(cx + 128, cy + 40, cx + 158, cy + 90, (244, 206, 110), ow=4)
    # face with jaw shade, cheeks, forehead light
    pen.ellipse(cx - 140, cy - 150, cx + 140, cy + 150, (210, 156, 112), ow=8)
    pen.arc(cx - 128, cy - 40, cx + 128, cy + 148, 26, 154, fill=(172, 116, 78), width=12)
    pen.ellipse(cx - 124, cy + 10, cx - 76, cy + 46, (228, 152, 122), outline=False)
    pen.ellipse(cx + 76, cy + 10, cx + 124, cy + 46, (228, 152, 122), outline=False)
    pen.ellipse(cx - 50, cy - 108, cx + 40, cy - 66, (236, 186, 140), outline=False)
    # hair fringe
    pen.poly([(cx - 150, cy - 90), (cx - 120, cy - 176), (cx - 40, cy - 150), (cx + 10, cy - 190),
              (cx + 70, cy - 150), (cx + 130, cy - 180), (cx + 150, cy - 80), (cx + 138, cy - 130),
              (cx - 138, cy - 126)], (24, 18, 22), ow=6)
    pen.line([(cx - 100, cy - 152), (cx - 70, cy - 116)], fill=(80, 70, 80), width=6)
    pen.line([(cx + 60, cy - 158), (cx + 96, cy - 118)], fill=(80, 70, 80), width=6)
    # bindi
    pen.ellipse(cx - 10, cy - 84, cx + 10, cy - 64, (196, 28, 34), outline=False)
    # eyes with iris, glint, lashes and lower lid
    look = 26 * turn
    for side in (-1, 1):
        ex = cx + side * 62
        ey = cy - 30
        lx = ex + look
        pen.ellipse(ex - 42, ey - 30, ex + 42, ey + 30, (250, 246, 238), ow=6)
        pen.ellipse(lx - 20, ey - 20, lx + 20, ey + 20, (84, 52, 34), outline=False)
        pen.ellipse(lx - 12, ey - 12, lx + 12, ey + 12, (26, 18, 16), outline=False)
        pen.ellipse(lx - 11, ey - 12, lx - 3, ey - 4, (255, 255, 255), outline=False)
        pen.ellipse(lx + 4, ey + 4, lx + 10, ey + 10, (250, 232, 170), outline=False)
        pen.line([(ex - 46, ey - 46), (ex + 46, ey - 42 + (10 if turn > 0.6 else 0))], width=8)
        pen.arc(ex - 38, ey - 22, ex + 38, ey + 40, 26, 154, fill=(116, 74, 52), width=5)
        px = ex + side * 40
        for k in range(3):
            pen.line([(px - side * 2, ey - 22 + k * 10), (px + side * 12, ey - 30 + k * 12)], fill=(26, 18, 22), width=5)
    # nose with highlight + nostril
    pen.line([(cx - 4, cy + 4), (cx + 12, cy + 44), (cx - 10, cy + 48)], width=6)
    pen.ellipse(cx - 8, cy + 8, cx + 4, cy + 34, (230, 180, 138), outline=False)
    pen.ellipse(cx - 14, cy + 40, cx + 2, cy + 49, (130, 82, 60), outline=False)
    # lips
    if turn > 0.55:
        pen.ellipse(cx - 46, cy + 74, cx + 46, cy + 138, (40, 16, 20), ow=7)
        pen.rrect(cx - 34, cy + 78, cx + 34, cy + 94, r=6, fill=(236, 228, 214), outline=False)
        pen.ellipse(cx - 22, cy + 124, cx + 22, cy + 136, (150, 40, 46), ow=3)
    else:
        pen.ellipse(cx - 44, cy + 78, cx + 44, cy + 128, (40, 16, 20), ow=7)
        pen.rrect(cx - 32, cy + 82, cx + 32, cy + 96, r=6, fill=(236, 228, 214), outline=False)
        pen.ellipse(cx - 22, cy + 114, cx + 22, cy + 126, (150, 40, 46), ow=3)
    # warm red tint turns cold/pale-red when she looks at the boy
    if turn > 0:
        red = Image.new("RGB", (RSW, RSH), (150, 30, 34))
        img = Image.blend(img, red, 0.20 * turn)
    # glitch bars / tear
    if glitch > 0:
        rng = random.Random(int(t * 60))
        for _ in range(int(2 + glitch * 6)):
            gy = rng.randint(0, RSH - 16)
            gh = rng.randint(4, 18)
            gx = rng.randint(0, 220)
            gw = rng.randint(180, 620)
            strip = img.crop((gx, gy, min(RSW, gx + gw), gy + gh))
            img.paste(strip, (min(RSW - strip.width, max(0, gx + rng.randint(-70, 70))), gy))
        if glitch > 0.6:
            pen2 = Pen(img, k=1.0)
            pen2.line([(80, 60), (260, 200), (200, 300), (420, 430)], fill=(236, 240, 240), width=4)
            pen2.line([(720, 40), (620, 170), (700, 250), (560, 380)], fill=(236, 240, 240), width=4)
    return img


def screen_hall(t: float = 0.0) -> Image.Image:
    """The screen now shows the hall itself (from the front), everyone turned to Ravi."""
    img = Image.new("RGB", (RSW, RSH), (18, 34, 40))
    pen = Pen(img, k=1.0)
    pen.rect(0, 0, RSW, RSH, (18, 34, 40), outline=False)
    rng = random.Random(5)
    # rows of seats facing camera + white-eyed heads turned to center
    for r, y in enumerate((70, 150, 236, 328)):
        for c in range(7):
            cx = 70 + c * 122 + (r % 2) * 20
            pen.rrect(cx - 44, y, cx + 44, y + 80, r=16, fill=(104, 30, 36), ow=5)
            if rng.random() < 0.85 and not (r == 3 and c == 3):
                skin, hair = rng.choice(SKINS), rng.choice(HAIRS)
                pen.ellipse(cx + 14, y - 30, cx + 60, y + 12, skin, ow=5)
                pen.ellipse(cx + 14, y - 40, cx + 60, y - 8, hair, ow=4)
                pen.ellipse(cx + 26, y - 16, cx + 36, y - 6, (250, 248, 242), outline=False)
                pen.ellipse(cx + 42, y - 16, cx + 52, y - 6, (250, 248, 242), outline=False)
                pen.ellipse(cx + 30, y - 13, cx + 35, y - 8, (20, 16, 20), outline=False)
                pen.ellipse(cx + 46, y - 13, cx + 51, y - 8, (20, 16, 20), outline=False)
                pen.arc(cx + 24, y - 8, cx + 54, y + 10, 15, 165, fill=(250, 246, 238), width=4)
    # Ravi small back in the middle
    pen.rrect(408, 300, 480, 400, r=22, fill=BLUE, ow=5)
    pen.ellipse(416, 250, 472, 310, HAIR, ow=5)
    # screen scanlines
    for y in range(0, RSH, 8):
        pen.line([(0, y), (RSW, y)], fill=(10, 22, 28), width=1)
    jit = int(3 * math.sin(t * 20))
    return img.crop((0, 0, RSW, RSH)).transform((RSW, RSH), Image.AFFINE, (1, 0, jit, 0, 1, 0), resample=Image.BILINEAR)


def screen_static(t: float) -> Image.Image:
    rng = random.Random(int(t * 30))
    img = Image.new("RGB", (RSW, RSH), (20, 20, 24))
    pen = Pen(img, k=1.0)
    for _ in range(140):
        x = rng.randrange(0, RSW, 8)
        y = rng.randrange(0, RSH, 6)
        g = rng.randrange(30, 160)
        pen.rect(x, y, x + 8, y + 6, (g, g, g), outline=False)
    return img


# ---------------------------------------------------------------------------
# Character sprites
# ---------------------------------------------------------------------------
SPR = 2.0


def _canvas(w: int, h: int):
    img = Image.new("RGBA", (int(w * SPR), int(h * SPR)), (0, 0, 0, 0))
    return img, Pen(img, k=SPR)


def _ravi_head(pen: Pen, cx: float, cy: float, expr: str = "worry"):
    # ears with inner shade
    for s in (-1, 1):
        pen.ellipse(cx + s * 92 - 16, cy - 6, cx + s * 92 + 16, cy + 38, SKIN, ow=6)
        pen.ellipse(cx + s * 92 - 7, cy + 2, cx + s * 92 + 5, cy + 26, SKIN_D, outline=False)
    # face + jaw shadow + cheek light
    pen.ellipse(cx - 88, cy - 104, cx + 88, cy + 104, SKIN, ow=8)
    pen.arc(cx - 78, cy - 10, cx + 78, cy + 96, 28, 152, fill=(174, 118, 80), width=8)
    pen.ellipse(cx - 78, cy - 16, cx - 42, cy + 16, (214, 158, 114), outline=False)
    pen.ellipse(cx + 44, cy - 16, cx + 78, cy + 16, (182, 124, 84), outline=False)
    # hair with shine + fringe
    pen.ellipse(cx - 96, cy - 122, cx + 96, cy - 6, HAIR, ow=8)
    pen.poly([(cx - 92, cy - 40), (cx - 44, cy - 76), (cx - 4, cy - 34), (cx + 34, cy - 78),
              (cx + 92, cy - 38), (cx + 84, cy - 94), (cx - 84, cy - 96)], HAIR, ow=6)
    pen.arc(cx - 76, cy - 114, cx + 8, cy - 54, 202, 318, fill=(78, 68, 78), width=6)
    pen.line([(cx - 60, cy - 58), (cx - 22, cy - 50)], width=7)
    pen.line([(cx + 22, cy - 50), (cx + 60, cy - 58)], width=7)
    for s in (-1, 1):
        ex = cx + s * 38
        ey = cy - 8
        if expr == "worry":
            pen.ellipse(ex - 24, ey - 20, ex + 24, ey + 20, (250, 248, 240), ow=5)
            pen.ellipse(ex - 11, ey - 11, ex + 11, ey + 11, (74, 48, 34), outline=False)
            pen.ellipse(ex - 7, ey - 7, ex + 7, ey + 7, (24, 18, 18), outline=False)
            pen.ellipse(ex - 8, ey - 8, ex - 2, ey - 2, (255, 255, 255), outline=False)
            pen.line([(ex - 28, ey - 34), (ex + 26, ey - 28)], width=7)
            pen.arc(ex - 24, ey - 18, ex + 24, ey + 26, 24, 156, fill=(116, 74, 52), width=4)
        else:  # shock / frozen
            pen.ellipse(ex - 28, ey - 26, ex + 28, ey + 26, (252, 250, 244), ow=6)
            pr = 11 if expr == "shock" else 6
            pen.ellipse(ex - pr, ey - pr, ex + pr, ey + pr, (52, 32, 26) if expr == "shock" else (22, 18, 22), outline=False)
            pen.ellipse(ex - 4, ey - 6, ex + 1, ey - 1, (255, 255, 255), outline=False)
            pen.line([(ex - 30, ey - 42), (ex + 28, ey - 38)], width=8)
            if expr == "frozen":  # lower lid tension
                pen.arc(ex - 26, ey - 14, ex + 26, ey + 30, 24, 156, fill=(110, 70, 50), width=4)
    # nose bridge shade + tip highlight + nostril
    pen.line([(cx - 14, cy + 10), (cx - 4, cy - 2)], fill=SKIN_D, width=5)
    pen.line([(cx - 2, cy + 12), (cx + 12, cy + 42), (cx - 8, cy + 46)], width=6)
    pen.ellipse(cx - 8, cy + 38, cx + 2, cy + 45, (228, 176, 132), outline=False)
    if expr == "shock":
        pen.ellipse(cx - 26, cy + 56, cx + 26, cy + 92, (48, 22, 26), ow=6)
        pen.ellipse(cx - 16, cy + 80, cx + 16, cy + 90, (120, 44, 48), outline=False)
        pen.rrect(cx - 18, cy + 58, cx + 18, cy + 66, r=3, fill=(240, 234, 222), ow=2)
    elif expr == "frozen":
        pen.ellipse(cx - 18, cy + 58, cx + 18, cy + 84, (48, 22, 26), ow=6)
        pen.rrect(cx - 12, cy + 60, cx + 12, cy + 66, r=2, fill=(240, 234, 222), ow=2)
    else:
        pen.line([(cx - 22, cy + 68), (cx + 22, cy + 68)], width=7)
        pen.line([(cx - 14, cy + 78), (cx + 14, cy + 78)], fill=(158, 96, 74), width=5)
        pen.line([(cx - 6, cy + 90), (cx + 8, cy + 90)], fill=SKIN_D, width=5)  # chin crease
    if expr in ("shock", "frozen"):  # cold sweat shine
        pen.line([(cx - 74, cy - 58), (cx - 64, cy - 38)], fill=(180, 220, 240), width=5)
        pen.ellipse(cx - 76, cy - 36, cx - 64, cy - 24, (186, 224, 244), outline=False)
        pen.line([(cx + 70, cy - 60), (cx + 60, cy - 40)], fill=(180, 220, 240), width=5)
        pen.ellipse(cx + 58, cy - 38, cx + 70, cy - 26, (186, 224, 244), outline=False)


def _ravi_phone(expr: str):
    img, pen = _canvas(420, 780)
    cx = 230
    # torso with shoulder light, collar, placket, pocket and cloth folds
    pen.rrect(50, 396, 410, 800, r=44, fill=BLUE, ow=9)
    pen.rrect(66, 404, 394, 424, r=10, fill=(94, 130, 174), outline=False)
    pen.poly([(cx - 56, 396), (cx, 476), (cx + 56, 396)], (238, 236, 228), ow=7)
    pen.poly([(cx - 38, 404), (cx, 458), (cx + 38, 404)], (56, 88, 126), ow=4)
    pen.line([(cx, 476), (cx, 760)], fill=BLUE_D, width=6)
    for by in (540, 620, 700):
        pen.ellipse(cx - 7, by - 7, cx + 7, by + 7, (206, 210, 214), ow=3)
        pen.ellipse(cx - 4, by - 5, cx, by - 1, (250, 250, 250), outline=False)
    pen.rrect(300, 560, 372, 636, r=8, fill=(60, 94, 134), ow=5)   # chest pocket
    pen.line([(304, 572), (368, 572)], fill=BLUE_D, width=4)
    pen.line([(84, 520), (104, 640)], fill=BLUE_D, width=6)
    pen.line([(372, 500), (356, 690)], fill=BLUE_D, width=6)
    pen.line([(140, 700), (170, 760)], fill=BLUE_D, width=5)
    # neck with chin shadow
    pen.rect(cx - 34, 320, cx + 34, 410, SKIN, ow=7)
    pen.rect(cx - 34, 320, cx + 34, 356, SKIN_D, outline=False)
    _ravi_head(pen, cx, 216, expr)
    # raised arm (right hand holds phone at the ear, viewer's left)
    pen.limb([(94, 470), (30, 590), (96, 430)], BLUE, 56, ow=9)
    pen.line([(70, 520), (48, 570)], fill=BLUE_D, width=5)
    pen.limb([(96, 430), (126, 286)], SKIN, 46, ow=8)
    pen.limb([(74, 446), (72, 474)], BLUE, 62, ow=8)   # sleeve cuff
    # phone (body, camera, screen, glare, side buttons)
    pen.rrect(96, 130, 158, 290, r=18, fill=(30, 32, 40), ow=8)
    pen.rrect(106, 146, 148, 270, r=10, fill=(150, 196, 240), ow=4)
    pen.poly([(106, 200), (148, 146), (148, 176), (106, 236)], (196, 224, 250), outline=False)
    pen.ellipse(112, 160, 142, 190, (226, 238, 250), outline=False)
    pen.ellipse(118, 168, 136, 184, (120, 150, 186), outline=False)   # caller avatar
    pen.rrect(114, 198, 140, 206, r=3, fill=(70, 100, 140), outline=False)
    pen.rrect(112, 214, 142, 222, r=3, fill=(70, 100, 140), outline=False)
    pen.rrect(150, 180, 158, 206, r=3, fill=(70, 74, 86), ow=3)
    # fingers over the phone
    for k in range(3):
        pen.limb([(126 + k * 6, 180 + k * 26), (156, 190 + k * 26)], SKIN, 16, ow=5)
        pen.ellipse(150, 183 + k * 26, 162, 195 + k * 26, (212, 156, 112), outline=False)
    # other arm resting with hand
    pen.limb([(300, 486), (356, 620)], BLUE, 56, ow=9)
    pen.line([(318, 540), (336, 592)], fill=BLUE_D, width=5)
    pen.limb([(356, 620), (300, 700)], SKIN, 46, ow=8)
    pen.ellipse(276, 686, 322, 726, SKIN, ow=7)
    for k in range(3):
        pen.line([(288 + k * 10, 696), (286 + k * 10, 720)], fill=SKIN_D, width=4)
    return img


@lru_cache(maxsize=None)
def ravi_phone(expr: str = "worry") -> Image.Image:
    return _ravi_phone(expr)


def _ravi_back():
    img, pen = _canvas(320, 380)
    cx = 160
    pen.rrect(16, 188, 304, 396, r=54, fill=BLUE, ow=9)
    pen.rrect(34, 196, 286, 214, r=9, fill=(94, 130, 174), outline=False)
    pen.rrect(96, 182, 224, 208, r=10, fill=(236, 234, 226), ow=6)
    pen.poly([(110, 208), (160, 226), (210, 208)], (222, 220, 212), ow=5)
    pen.line([(160, 226), (160, 330)], fill=BLUE_D, width=6)
    pen.line([(52, 250), (70, 336)], fill=BLUE_D, width=6)
    pen.line([(268, 250), (252, 336)], fill=BLUE_D, width=6)
    pen.line([(214, 270), (238, 302)], fill=BLUE_D, width=5)
    pen.rect(132, 148, 188, 202, SKIN, ow=7)
    pen.rect(132, 148, 188, 172, SKIN_D, outline=False)
    for s in (-1, 1):
        pen.ellipse(cx + s * 74 - 12, 122, cx + s * 74 + 12, 160, SKIN, ow=6)
        pen.ellipse(cx + s * 74 - 5, 130, cx + s * 74 + 4, 152, SKIN_D, outline=False)
    pen.ellipse(cx - 70, 62, cx + 70, 196, HAIR, ow=9)
    pen.arc(cx - 54, 76, cx + 16, 152, 200, 330, fill=(76, 66, 74), width=6)
    pen.line([(cx - 28, 84), (cx - 22, 168)], fill=(56, 48, 54), width=6)
    pen.line([(cx + 30, 80), (cx + 24, 150)], fill=(56, 48, 54), width=6)
    return img


@lru_cache(maxsize=None)
def ravi_back() -> Image.Image:
    return _ravi_back()


def _ravi_stand_back():
    img, pen = _canvas(320, 660)
    cx = 160
    for s in (-1, 1):
        pen.rrect(cx + s * 34 - 30, 440, cx + s * 34 + 30, 620, r=18, fill=PANTS, ow=8)
        pen.line([(cx + s * 34 - 12, 470), (cx + s * 34 - 8, 590)], fill=(26, 30, 54), width=5)
        pen.ellipse(cx + s * 36 - 40, 604, cx + s * 36 + 40, 640, (40, 32, 32), ow=7)
        pen.line([(cx + s * 36 - 20, 616), (cx + s * 36 + 16, 616)], fill=(88, 70, 62), width=4)
    pen.rrect(24, 180, 296, 480, r=50, fill=BLUE, ow=9)
    pen.rrect(40, 188, 280, 206, r=9, fill=(94, 130, 174), outline=False)
    pen.rrect(96, 174, 224, 200, r=10, fill=(236, 234, 226), ow=6)
    pen.poly([(110, 200), (160, 218), (210, 200)], (222, 220, 212), ow=5)
    pen.line([(160, 218), (160, 448)], fill=BLUE_D, width=6)
    pen.line([(58, 246), (78, 400)], fill=BLUE_D, width=6)
    pen.line([(262, 246), (244, 400)], fill=BLUE_D, width=6)
    pen.rrect(42, 430, 278, 462, r=10, fill=(54, 84, 122), ow=6)   # shirt hem
    pen.rect(132, 140, 188, 194, SKIN, ow=7)
    pen.rect(132, 140, 188, 162, SKIN_D, outline=False)
    for s in (-1, 1):
        pen.ellipse(cx + s * 74 - 12, 114, cx + s * 74 + 12, 152, SKIN, ow=6)
        pen.ellipse(cx + s * 74 - 5, 122, cx + s * 74 + 4, 144, SKIN_D, outline=False)
    pen.ellipse(cx - 70, 54, cx + 70, 188, HAIR, ow=9)
    pen.arc(cx - 54, 68, cx + 16, 144, 200, 330, fill=(76, 66, 74), width=6)
    pen.line([(cx - 26, 76), (cx - 20, 160)], fill=(56, 48, 54), width=6)
    pen.line([(cx + 28, 74), (cx + 22, 146)], fill=(56, 48, 54), width=6)
    return img


@lru_cache(maxsize=None)
def ravi_stand_back() -> Image.Image:
    return _ravi_stand_back()


def _tina_back():
    img, pen = _canvas(280, 350)
    cx = 140
    pen.rrect(22, 186, 258, 350, r=52, fill=YELLOW, ow=9)
    pen.rrect(36, 194, 244, 212, r=9, fill=(248, 206, 100), outline=False)
    pen.rrect(84, 180, 196, 204, r=10, fill=(250, 244, 226), ow=6)
    pen.poly([(100, 204), (140, 220), (180, 204)], (246, 236, 210), ow=5)   # collar
    for k in range(3):
        pen.ellipse(cx - 5, 246 + k * 34, cx + 5, 256 + k * 34, (206, 152, 48), ow=3)  # back buttons
    pen.line([(56, 250), (72, 320)], fill=(198, 146, 46), width=5)   # fold
    pen.line([(224, 250), (208, 320)], fill=(198, 146, 46), width=5)
    pen.line([(140, 230), (140, 330)], fill=(198, 146, 46), width=4)
    pen.rrect(30, 302, 250, 322, r=8, fill=(150, 40, 44), ow=5)   # red waist belt
    # neck with shade
    pen.rect(120, 158, 160, 200, SKIN, ow=6)
    pen.rect(120, 158, 160, 176, SKIN_D, outline=False)
    # plaits with shine and ribbon tails
    for s in (-1, 1):
        pen.limb([(cx + s * 58, 120), (cx + s * 78, 210)], HAIR, 22, ow=7)
        pen.line([(cx + s * 62, 132), (cx + s * 76, 192)], fill=(74, 64, 72), width=5)
        pen.ellipse(cx + s * 78 - 15, 196, cx + s * 78 + 15, 226, (214, 36, 40), ow=6)
        pen.poly([(cx + s * 78, 214), (cx + s * (78 + 22), 240), (cx + s * (78 - 2), 230)], (214, 36, 40), ow=4)
    pen.ellipse(cx - 58, 56, cx + 58, 172, HAIR, ow=9)
    pen.arc(cx - 44, 66, cx + 12, 138, 200, 330, fill=(76, 66, 74), width=6)
    pen.line([(cx - 20, 76), (cx - 16, 148)], fill=(56, 48, 54), width=5)
    pen.line([(cx + 18, 72), (cx + 14, 132)], fill=(56, 48, 54), width=5)
    return img


@lru_cache(maxsize=None)
def tina_back() -> Image.Image:
    return _tina_back()


def _tina_turn():
    """Tina's head turned round (white eyes, wide smile)."""
    img, pen = _canvas(300, 380)
    cx = 150
    pen.rrect(22, 206, 278, 380, r=54, fill=YELLOW, ow=9)
    pen.rrect(36, 214, 264, 232, r=9, fill=(248, 206, 100), outline=False)
    pen.rrect(88, 200, 212, 224, r=10, fill=(250, 244, 226), ow=6)
    for s in (-1, 1):
        pen.limb([(cx + s * 78, 130), (cx + s * 98, 236)], HAIR, 24, ow=7)
        pen.line([(cx + s * 84, 150), (cx + s * 96, 210)], fill=(74, 64, 72), width=5)
        pen.ellipse(cx + s * 98 - 16, 220, cx + s * 98 + 16, 252, (214, 36, 40), ow=6)
    # neck
    pen.rect(cx - 22, 178, cx + 22, 214, SKIN_D, ow=6)
    # face (slightly tilted) with cheeks and shade
    pen.ellipse(cx - 70, 52, cx + 70, 196, SKIN, ow=9)
    pen.arc(cx - 62, 70, cx + 62, 190, 28, 152, fill=(174, 118, 80), width=7)
    pen.ellipse(cx - 62, 132, cx - 32, 158, (224, 150, 122), outline=False)
    pen.ellipse(cx + 32, 132, cx + 62, 158, (224, 150, 122), outline=False)
    pen.ellipse(cx - 74, 40, cx + 74, 108, HAIR, ow=8)
    pen.poly([(cx - 72, 94), (cx - 30, 70), (cx, 96), (cx + 34, 70), (cx + 72, 94), (cx + 66, 46), (cx - 66, 46)], HAIR, ow=5)
    pen.arc(cx - 56, 46, cx + 10, 96, 204, 326, fill=(76, 66, 74), width=5)
    pen.ellipse(cx - 7, 100, cx + 7, 114, (190, 30, 36), outline=False)   # bindi
    for s in (-1, 1):
        ex = cx + s * 30
        ey = 128
        pen.ellipse(ex - 24, ey - 20, ex + 24, ey + 20, (250, 250, 246), ow=6)
        pen.ellipse(ex - 6, ey - 6, ex + 6, ey + 6, (20, 16, 20), outline=False)
        pen.ellipse(ex - 5, ey - 7, ex - 1, ey - 3, (255, 255, 255), outline=False)
        pen.line([(ex - 26, ey - 30), (ex + 24, ey - 32)], fill=(26, 22, 26), width=6)
        pen.arc(ex - 24, ey - 18, ex + 24, ey + 26, 22, 158, fill=(116, 74, 52), width=4)
    pen.line([(cx - 4, 134), (cx + 6, 148), (cx - 6, 152)], width=5)
    pen.ellipse(cx - 28, 148, cx + 28, 188, (46, 20, 24), ow=6)
    pen.rrect(cx - 22, 152, cx + 22, 166, r=5, fill=(244, 238, 224), ow=3)
    pen.line([(cx - 14, 184), (cx + 14, 184)], fill=(150, 76, 70), width=4)
    return img


@lru_cache(maxsize=None)
def tina_turn() -> Image.Image:
    return _tina_turn()


def _maa(expr: str = "shock"):
    img, pen = _canvas(420, 820)
    cx = 210
    MS = (182, 126, 88)
    MS_D = (150, 100, 68)
    GOLD = (226, 180, 84)
    # saree body with fold lines and gold border
    pen.poly([(70, 430), (350, 430), (392, 820), (28, 820)], GREEN, ow=9)
    pen.poly([(cx - 30, 430), (cx + 60, 430), (cx + 150, 820), (cx + 40, 820)], GREEN_D, ow=7)
    pen.line([(250, 470), (300, 640), (330, 800)], fill=(34, 68, 52), width=6)
    pen.line([(190, 480), (160, 640), (120, 790)], fill=(34, 68, 52), width=5)
    pen.line([(60, 650), (372, 650)], fill=GREEN_D, width=6)
    pen.line([(330, 500), (372, 700)], fill=GOLD, width=7)
    for k in range(4):
        pen.ellipse(336 + k * 9, 540 + k * 40, 350 + k * 9, 554 + k * 40, (244, 210, 130), ow=3)
    # pallu over shoulder with gold border
    pen.poly([(70, 430), (150, 420), (250, 610), (210, 820), (140, 700), (96, 540)], (82, 134, 102), ow=7)
    pen.line([(140, 470), (200, 700)], fill=GREEN_D, width=5)
    pen.line([(102, 508), (146, 706), (212, 812)], fill=GOLD, width=6)
    for k in range(5):
        pen.ellipse(112 + k * 16, 570 + k * 44, 126 + k * 16, 584 + k * 44, (244, 210, 130), ow=3)
    # blouse sleeve
    pen.poly([(66, 430), (150, 420), (186, 478), (122, 520), (86, 500)], (48, 86, 70), ow=6)
    # neck with shade + mangalsutra
    pen.rect(cx - 30, 350, cx + 30, 440, MS, ow=7)
    pen.rect(cx - 30, 350, cx + 30, 380, MS_D, outline=False)
    for k in range(7):
        bx = cx - 54 + k * 18
        by = 446 + (16 if 1 < k < 5 else 4)
        pen.ellipse(bx - 5, by - 5, bx + 5, by + 5, GOLD, ow=3)
    pen.ellipse(cx - 14, 464, cx + 14, 492, (60, 44, 34), ow=5)
    pen.ellipse(cx - 6, 470, cx + 6, 482, (240, 200, 90), outline=False)
    # head with jaw shade and cheeks
    pen.ellipse(cx - 86, 170, cx + 86, 356, (188, 132, 92), ow=9)
    pen.arc(cx - 76, 196, cx + 76, 352, 28, 152, fill=(154, 104, 72), width=8)
    pen.ellipse(cx - 78, 270, cx - 46, 300, (210, 156, 116), outline=False)
    pen.ellipse(cx + 46, 270, cx + 78, 300, (176, 118, 84), outline=False)
    # ears (under the jhumkas)
    for s in (-1, 1):
        ex = cx + s * 88
        pen.ellipse(ex - 14, 268, ex + 14, 316, (188, 132, 92), ow=6)
        pen.ellipse(ex - 7, 276, ex + 6, 306, (154, 104, 72), outline=False)
    # hair (higher hairline) + bun + grey streaks + shine
    pen.ellipse(cx - 92, 150, cx + 92, 248, (40, 34, 36), ow=8)
    pen.poly([(cx - 92, 232), (cx - 30, 190), (cx + 10, 222), (cx + 50, 188), (cx + 92, 234), (cx + 84, 146), (cx - 84, 146)], (44, 38, 40), ow=6)
    pen.arc(cx - 72, 156, cx + 10, 212, 204, 320, fill=(84, 76, 82), width=6)
    pen.ellipse(cx - 120, 132, cx - 64, 192, (44, 38, 40), ow=7)
    pen.line([(cx - 82, 196), (cx - 76, 228)], fill=(170, 164, 160), width=5)
    pen.line([(cx - 68, 188), (cx - 62, 220)], fill=(150, 144, 142), width=4)
    # jhumka earrings
    for s in (-1, 1):
        ex = cx + s * 92
        pen.ellipse(ex - 12, 286, ex + 12, 310, GOLD, ow=4)
        pen.poly([(ex - 18, 312), (ex + 18, 312), (ex + 26, 344), (ex - 26, 344)], GOLD, ow=4)
        for k in range(3):
            pen.ellipse(ex - 22 + k * 16, 340, ex - 10 + k * 16, 356, (246, 210, 120), ow=3)
    # nose ring (nath)
    pen.arc(cx - 28, 280, cx + 4, 316, 20, 200, fill=GOLD, width=5)
    pen.ellipse(cx - 26, 306, cx - 12, 320, (248, 244, 234), ow=3)
    pen.ellipse(cx - 8, 250, cx + 8, 264, (176, 28, 34), outline=False)
    # eyes
    for s in (-1, 1):
        ex = cx + s * 34
        ey = 262
        if expr == "shock":
            pen.ellipse(ex - 22, ey - 18, ex + 22, ey + 18, (252, 248, 240), ow=5)
            pen.ellipse(ex - 8, ey - 8, ex + 8, ey + 8, (58, 38, 30), outline=False)
            pen.ellipse(ex - 5, ey - 5, ex + 5, ey + 5, (26, 20, 22), outline=False)
            pen.ellipse(ex - 5, ey - 6, ex - 1, ey - 2, (255, 255, 255), outline=False)
            pen.line([(ex - 26, ey - 34), (ex + 24, ey - 28)], width=7)
            pen.arc(ex - 22, ey - 16, ex + 22, ey + 24, 24, 156, fill=(116, 74, 52), width=4)
        else:
            pen.ellipse(ex - 20, ey - 12, ex + 20, ey + 12, (252, 248, 240), ow=5)
            pen.ellipse(ex - 8, ey - 8, ex + 8, ey + 8, (26, 20, 22), outline=False)
            pen.ellipse(ex - 6, ey - 6, ex - 1, ey - 1, (255, 255, 255), outline=False)
            pen.line([(ex - 24, ey - 26), (ex + 22, ey - 30)], width=6)
    # nose + mouth
    pen.line([(cx - 4, 272), (cx + 8, 296), (cx - 8, 300)], width=6)
    pen.ellipse(cx + 2, 292, cx + 14, 302, (212, 158, 120), outline=False)
    if expr == "shock":
        pen.ellipse(cx - 22, 308, cx + 22, 346, (50, 22, 26), ow=6)
        pen.ellipse(cx - 12, 334, cx + 12, 344, (124, 46, 50), outline=False)
        pen.rrect(cx - 14, 310, cx + 14, 318, r=3, fill=(240, 234, 222), ow=2)
    else:
        pen.line([(cx - 18, 324), (cx + 18, 324)], width=7)
        pen.line([(cx - 12, 334), (cx + 12, 334)], fill=(156, 94, 72), width=5)
    # raised right arm with phone at the ear (viewer right)
    pen.limb([(350, 500), (388, 430)], GREEN, 52, ow=9)
    pen.limb([(372, 462), (392, 442)], (82, 134, 102), 58, ow=8)   # sleeve edge
    for k in range(3):
        pen.ellipse(374 - k * 4, 446 + k * 8, 396 - k * 4, 458 + k * 8, GOLD, ow=3)   # bangles
    pen.limb([(388, 430), (330, 300)], MS, 44, ow=8)
    pen.rrect(292, 190, 346, 330, r=16, fill=(30, 32, 40), ow=8)
    pen.rrect(300, 204, 338, 316, r=8, fill=(150, 196, 240), ow=4)
    pen.poly([(300, 256), (338, 204), (338, 232), (300, 284)], (198, 224, 250), outline=False)
    pen.ellipse(308, 214, 330, 236, (226, 238, 250), outline=False)
    for k in range(3):
        pen.limb([(322, 236 + k * 24), (296, 244 + k * 24)], MS, 14, ow=5)
    # left arm holding steel thali with food
    pen.limb([(80, 500), (36, 600)], GREEN, 52, ow=9)
    for k in range(3):
        pen.ellipse(32 + k * 6, 586 + k * 8, 56 + k * 6, 600 + k * 8, GOLD, ow=3)   # bangles
    pen.limb([(36, 600), (104, 668)], MS, 44, ow=8)
    tx, ty = 130, (686 if expr == "shock" else 672)
    pen.ellipse(tx - 84, ty - 22, tx + 84, ty + 22, STEEL, ow=8)
    pen.ellipse(tx - 58, ty - 12, tx + 58, ty + 10, STEEL_D, outline=False)
    pen.ellipse(tx - 60, ty - 30, tx + 60, ty - 12, (214, 220, 224), outline=False)
    # food on the thali: roti stack + two katoris
    pen.ellipse(tx - 62, ty - 24, tx - 14, ty + 2, (228, 190, 120), ow=4)
    pen.ellipse(tx - 56, ty - 30, tx - 10, ty - 8, (238, 204, 136), ow=4)
    pen.ellipse(tx + 8, ty - 24, tx + 42, ty - 4, (176, 184, 190), ow=4)
    pen.ellipse(tx + 14, ty - 24, tx + 36, ty - 12, (214, 150, 60), outline=False)
    pen.ellipse(tx + 44, ty - 22, tx + 72, ty - 4, (176, 184, 190), ow=4)
    pen.ellipse(tx + 50, ty - 20, tx + 66, ty - 10, (96, 128, 70), outline=False)
    pen.ellipse(70, 660, 104, 692, MS, ow=6)
    for k in range(3):
        pen.line([(80 + k * 8, 666), (76 + k * 8, 690)], fill=MS_D, width=4)
    return img


@lru_cache(maxsize=None)
def maa_sprite(expr: str = "shock") -> Image.Image:
    return _maa(expr)


def _girl(white: bool = False, sit: bool = True):
    img, pen = _canvas(320, 440)
    cx = 160
    if sit:
        # step edge with highlight
        pen.rrect(20, 392, 300, 430, r=8, fill=(40, 58, 60), ow=5)
        pen.line([(30, 399), (290, 399)], fill=(76, 100, 100), width=4)
        # dangling bare legs + feet
        for s in (-1, 1):
            lx = cx + s * 26
            pen.limb([(lx, 300), (lx + s * 4, 392)], SKIN, 26, ow=7)
            pen.line([(lx - 4, 322), (lx - 1, 384)], fill=SKIN_D, width=4)
            pen.ellipse(lx + s * 4 - 20, 400, lx + s * 4 + 22, 432, SKIN, ow=7)
            for k in range(3):
                pen.ellipse(lx + s * 4 - 16 + k * 12, 418, lx + s * 4 - 8 + k * 12, 430, SKIN_D, ow=2)
            pen.line([(lx + s * 4 - 14, 406), (lx + s * 4 + 14, 406)], fill=(228, 176, 132), width=4)
        # frock with folds, lace hem, white collar and waist bow
        pen.poly([(cx - 62, 210), (cx + 62, 210), (cx + 96, 346), (cx - 96, 346)], RED_FROCK, ow=9)
        pen.poly([(cx - 44, 218), (cx - 32, 218), (cx - 56, 340), (cx - 70, 340)], RED_D, outline=False)
        pen.poly([(cx + 16, 218), (cx + 28, 218), (cx + 48, 340), (cx + 34, 340)], RED_D, outline=False)
        pen.poly([(cx - 6, 218), (cx + 2, 218), (cx + 6, 340), (cx - 2, 340)], RED_D, outline=False)
        pen.line([(cx - 70, 306), (cx + 70, 306)], fill=RED_D, width=6)
        pen.rrect(cx - 96, 336, cx + 96, 354, r=8, fill=(236, 228, 214), ow=6)
        for k in range(7):
            pen.ellipse(cx - 80 + k * 26, 350, cx - 64 + k * 26, 364, (236, 228, 214), ow=4)
        pen.poly([(cx - 30, 206), (cx, 234), (cx + 30, 206)], (240, 232, 216), ow=5)
        pen.ellipse(cx - 28, 296, cx - 4, 316, (214, 60, 60), ow=4)
        pen.ellipse(cx + 4, 296, cx + 28, 316, (214, 60, 60), ow=4)
        pen.ellipse(cx - 8, 298, cx + 8, 314, (238, 104, 100), ow=4)
        # arms to knees with hands
        for s in (-1, 1):
            pen.limb([(cx + s * 56, 226), (cx + s * 40, 300 + 6)], SKIN, 22, ow=6)
            pen.ellipse(cx + s * 40 - 13, 292, cx + s * 40 + 13, 318, SKIN, ow=5)
    else:
        for s in (-1, 1):
            pen.rrect(cx + s * 26 - 18, 340, cx + s * 26 + 18, 424, r=12, fill=SKIN, ow=7)
        pen.poly([(cx - 58, 200), (cx + 58, 200), (cx + 86, 360), (cx - 86, 360)], RED_FROCK, ow=9)
        pen.line([(cx - 66, 320), (cx + 66, 320)], fill=RED_D, width=6)
        pen.rrect(cx - 86, 350, cx + 86, 368, r=8, fill=(236, 228, 214), ow=6)
        pen.poly([(cx - 28, 196), (cx, 222), (cx + 28, 196)], (240, 232, 216), ow=5)
    # plaits with shine and ribbons
    for s in (-1, 1):
        pen.limb([(cx + s * 62, 128), (cx + s * 82, 214)], HAIR, 22, ow=7)
        pen.line([(cx + s * 66, 138), (cx + s * 78, 196)], fill=(76, 66, 74), width=5)
        pen.ellipse(cx + s * 82 - 14, 200, cx + s * 82 + 14, 228, (214, 36, 40), ow=5)
        pen.poly([(cx + s * 82, 214), (cx + s * 82 + s * 22, 240), (cx + s * 82 - s * 2, 230)], (214, 36, 40), ow=4)
    # neck
    pen.rect(cx - 16, 172, cx + 16, 212, SKIN_D, ow=6)
    # head with jaw shade, cheeks, ears
    pen.ellipse(cx - 74, 52, cx + 74, 190, SKIN, ow=9)
    pen.arc(cx - 66, 76, cx + 66, 188, 28, 152, fill=(174, 118, 80), width=7)
    pen.ellipse(cx - 64, 132, cx - 36, 156, (228, 152, 122), outline=False)
    pen.ellipse(cx + 36, 132, cx + 64, 156, (228, 152, 122), outline=False)
    for s in (-1, 1):
        pen.ellipse(cx + s * 76 - 10, 112, cx + s * 76 + 10, 144, SKIN, ow=5)
        pen.ellipse(cx + s * 76 - 4, 120, cx + s * 76 + 4, 138, SKIN_D, outline=False)
    pen.ellipse(cx - 78, 44, cx + 78, 116, HAIR, ow=8)
    pen.poly([(cx - 76, 102), (cx - 30, 76), (cx, 104), (cx + 34, 76), (cx + 76, 102), (cx + 70, 48), (cx - 70, 48)], HAIR, ow=5)
    pen.arc(cx - 60, 48, cx + 8, 98, 204, 326, fill=(76, 66, 74), width=5)
    for s in (-1, 1):
        ex = cx + s * 32
        ey = 132
        if white:
            pen.ellipse(ex - 24, ey - 22, ex + 24, ey + 22, (250, 250, 246), ow=6)
            pen.ellipse(ex - 5, ey - 5, ex + 5, ey + 5, (18, 14, 18), outline=False)
        else:
            pen.ellipse(ex - 24, ey - 22, ex + 24, ey + 22, (252, 248, 240), ow=6)
            pen.ellipse(ex - 16, ey - 18, ex + 16, ey + 18, (66, 42, 30), outline=False)
            pen.ellipse(ex - 11, ey - 13, ex + 11, ey + 13, (30, 20, 18), outline=False)
            pen.ellipse(ex - 12, ey - 14, ex - 3, ey - 5, (255, 255, 255), outline=False)
            # hall reflection in the pupil
            pen.rrect(ex + 1, ey + 3, ex + 10, ey + 12, r=2, fill=(250, 232, 170), outline=False)
            pen.rrect(ex + 3, ey + 5, ex + 6, ey + 9, r=1, fill=(70, 110, 150), outline=False)
        pen.line([(ex - 26, ey - 36), (ex + 24, ey - 34)], fill=(26, 22, 26), width=6)
        pen.arc(ex - 24, ey - 20, ex + 24, ey + 24, 22, 158, fill=(116, 74, 52), width=4)
    pen.line([(cx - 2, 148), (cx + 6, 160), (cx - 4, 162)], width=4)
    if white:
        pen.arc(cx - 22, 160, cx + 22, 186, 15, 165, fill=(120, 30, 36), width=6)
    else:
        pen.ellipse(cx - 8, 168, cx + 8, 178, (150, 60, 58), ow=4)
        pen.line([(cx - 8, 178), (cx + 8, 178)], fill=(198, 120, 100), width=4)
    return img


@lru_cache(maxsize=None)
def girl_sprite(white: bool = False, sit: bool = True) -> Image.Image:
    return _girl(white, sit)


def _girl_close(white: bool = False):
    """Big close-up of the little girl's face (insert, 520x640)."""
    img, pen = _canvas(520, 640)
    cx, cy = 260, 270
    # plaits at edges
    for s in (-1, 1):
        pen.limb([(cx + s * 196, 220), (cx + s * 214, 470)], HAIR, 34, ow=8)
        pen.ellipse(cx + s * 214 - 24, 440, cx + s * 214 + 24, 488, (214, 36, 40), ow=6)
    # hair + face
    pen.ellipse(cx - 196, cy - 200, cx + 196, cy + 150, HAIR, ow=10)
    pen.arc(cx - 150, cy - 180, cx + 30, cy - 70, 202, 318, fill=(78, 68, 78), width=10)
    pen.ellipse(cx - 164, cy - 150, cx + 164, cy + 190, SKIN, ow=10)
    # jaw shade + cheek blush + forehead light
    pen.arc(cx - 150, cy - 50, cx + 150, cy + 182, 26, 154, fill=(172, 116, 78), width=12)
    pen.ellipse(cx - 134, cy + 60, cx - 78, cy + 100, (226, 150, 120), outline=False)
    pen.ellipse(cx + 78, cy + 60, cx + 134, cy + 100, (226, 150, 120), outline=False)
    pen.ellipse(cx - 60, cy - 110, cx + 40, cy - 60, (214, 158, 114), outline=False)
    # hair fringe with shine strands
    pen.poly([(cx - 168, cy - 66), (cx - 80, cy - 128), (cx - 6, cy - 66), (cx + 70, cy - 128),
              (cx + 168, cy - 62), (cx + 150, cy - 168), (cx - 150, cy - 170)], HAIR, ow=7)
    pen.line([(cx - 120, cy - 120), (cx - 90, cy - 84)], fill=(80, 70, 80), width=6)
    pen.line([(cx + 60, cy - 124), (cx + 96, cy - 86)], fill=(80, 70, 80), width=6)
    for s in (-1, 1):
        ex = cx + s * 74
        ey = cy + 26
        # brow, raised towards the middle
        bx0, bx1 = ex - 56, ex + 56
        by0, by1 = ey - 66 - (8 if s > 0 else 0), ey - 66 + (10 if s > 0 else 0)
        pen.line([(bx0, by0 + 10), ((bx0 + bx1) / 2, by0 - 4), (bx1, by1 + 8)], fill=(26, 22, 26), width=9)
        if white:
            pen.ellipse(ex - 56, ey - 50, ex + 56, ey + 50, (250, 250, 246), ow=8)
            pen.ellipse(ex - 9, ey - 9, ex + 9, ey + 9, (16, 12, 16), outline=False)
        else:
            pen.ellipse(ex - 56, ey - 50, ex + 56, ey + 50, (252, 248, 240), ow=8)
            pen.ellipse(ex - 42, ey - 46, ex + 42, ey + 46, (84, 52, 34), outline=False)
            pen.ellipse(ex - 36, ey - 40, ex + 36, ey + 40, (44, 28, 22), outline=False)
            pen.ellipse(ex - 30, ey - 34, ex - 8, ey - 12, (255, 255, 255), outline=False)
            # tiny glowing hall reflected in each eye
            pen.rrect(ex - 18, ey + 2, ex + 18, ey + 28, r=4, fill=(250, 230, 160), outline=False)
            pen.rrect(ex - 11, ey + 9, ex + 2, ey + 20, r=2, fill=(60, 110, 150), outline=False)
            pen.ellipse(ex + 8, ey - 30, ex + 20, ey - 18, (255, 255, 255), outline=False)
            pen.ellipse(ex - 20, ey + 22, ex - 8, ey + 32, (255, 246, 214), outline=False)
        # lower lid line + lashes on the outer corner
        pen.arc(ex - 50, ey - 26, ex + 50, ey + 54, 26, 154, fill=(116, 74, 52), width=5)
        px = ex + s * 52
        for k in range(3):
            pen.line([(px - s * 4, ey - 18 + k * 12), (px + s * 14, ey - 26 + k * 14)], fill=(26, 22, 26), width=5)
    # nose with highlight + nostrils
    pen.line([(cx - 4, cy + 60), (cx + 8, cy + 86), (cx - 8, cy + 90)], width=7)
    pen.ellipse(cx - 10, cy + 66, cx + 2, cy + 82, (224, 172, 130), outline=False)
    pen.ellipse(cx - 12, cy + 84, cx - 2, cy + 92, (120, 76, 54), outline=False)
    if white:
        pen.ellipse(cx - 40, cy + 118, cx + 40, cy + 160, (50, 20, 24), ow=7)
        pen.rrect(cx - 26, cy + 122, cx + 26, cy + 136, r=5, fill=(240, 234, 220), ow=3)
        pen.ellipse(cx - 20, cy + 148, cx + 20, cy + 158, (130, 44, 50), outline=False)
    else:
        pen.ellipse(cx - 22, cy + 122, cx + 22, cy + 148, (168, 66, 62), ow=6)
        pen.line([(cx - 18, cy + 132), (cx + 18, cy + 132)], fill=(120, 40, 44), width=5)
        pen.ellipse(cx - 12, cy + 124, cx + 2, cy + 132, (216, 130, 112), outline=False)
    # neck + shoulders + red frock (so the head is not floating)
    pen.rect(cx - 46, cy + 170, cx + 46, cy + 250, SKIN_D, ow=8)
    pen.poly([(cx - 150, cy + 260), (cx - 60, cy + 226), (cx + 60, cy + 226), (cx + 150, cy + 260),
              (cx + 196, 640), (cx - 196, 640)], RED_FROCK, ow=10)
    pen.poly([(cx - 70, cy + 228), (cx, cy + 282), (cx + 70, cy + 228), (cx + 44, cy + 222), (cx, cy + 254),
              (cx - 44, cy + 222)], (240, 232, 216), ow=6)
    pen.line([(cx, cy + 282), (cx, 632)], fill=RED_D, width=8)
    pen.line([(cx - 100, cy + 286), (cx - 116, 620)], fill=RED_D, width=7)
    pen.line([(cx + 100, cy + 286), (cx + 116, 620)], fill=RED_D, width=7)
    for k in range(4):
        pen.ellipse(cx - 12, cy + 300 + k * 42, cx + 12, cy + 316 + k * 42, (232, 190, 100), ow=4)
    return img


@lru_cache(maxsize=None)
def girl_close(white: bool = False) -> Image.Image:
    return _girl_close(white)


def _turned(seed: int):
    img, pen = _canvas(240, 270)
    rng = random.Random(seed)
    skin = rng.choice(SKINS)
    hair = rng.choice(HAIRS)
    shirt = rng.choice(SHIRTS)
    cx = 120
    # shoulders with highlight, collar and folds
    pen.rrect(18, 168, 222, 280, r=44, fill=shirt, ow=8)
    pen.rrect(34, 176, 206, 190, r=8, fill=_shade(shirt, 1.22, 18), outline=False)
    pen.poly([(cx - 30, 166), (cx, 190), (cx + 30, 166)], _shade(shirt, 0.68), ow=4)
    pen.line([(cx - 64, 196), (cx - 52, 250)], fill=_shade(shirt, 0.70), width=5)
    pen.line([(cx + 64, 196), (cx + 54, 250)], fill=_shade(shirt, 0.70), width=5)
    # neck
    pen.rect(cx - 16, 150, cx + 16, 182, SKIN_D if skin == (196, 138, 96) else _shade(skin, 0.82), ow=5)
    # face with shade, cheeks, ears
    pen.ellipse(cx - 56, 44, cx + 56, 176, skin, ow=8)
    pen.arc(cx - 48, 64, cx + 48, 172, 28, 152, fill=_shade(skin, 0.84), width=6)
    pen.ellipse(cx - 48, 112, cx - 26, 130, (214, 140, 112), outline=False)
    pen.ellipse(cx + 26, 112, cx + 48, 130, (214, 140, 112), outline=False)
    for s in (-1, 1):
        pen.ellipse(cx + s * 58 - 9, 96, cx + s * 58 + 9, 122, skin, ow=5)
        pen.ellipse(cx + s * 58 - 4, 102, cx + s * 58 + 3, 116, _shade(skin, 0.82), outline=False)
    # hair + fringe + shine
    pen.ellipse(cx - 60, 34, cx + 60, 96, hair, ow=7)
    pen.poly([(cx - 58, 84), (cx - 24, 64), (cx, 86), (cx + 28, 64), (cx + 58, 84), (cx + 54, 36), (cx - 54, 36)], hair, ow=5)
    pen.arc(cx - 44, 38, cx + 8, 82, 204, 326, fill=_shade(hair, 1.0, 62), width=5)
    for s in (-1, 1):
        ex = cx + s * 24
        ey = 106
        pen.ellipse(ex - 20, ey - 17, ex + 20, ey + 17, (252, 252, 248), ow=5)
        pen.ellipse(ex - 7, ey - 7, ex + 7, ey + 7, (42, 28, 22), outline=False)
        pen.ellipse(ex - 6, ey - 8, ex - 2, ey - 4, (255, 255, 255), outline=False)
        pen.line([(ex - 22, ey - 28), (ex + 20, ey - 26 - (4 if s > 0 else 0))], fill=(26, 22, 26), width=5)
        pen.arc(ex - 20, ey - 14, ex + 20, ey + 24, 24, 156, fill=_shade(skin, 0.74), width=4)
    pen.line([(cx - 2, 116), (cx + 5, 128), (cx - 4, 131)], width=4)
    pen.ellipse(cx - 30, 130, cx + 30, 164, (44, 18, 22), ow=6)
    pen.rrect(cx - 24, 133, cx + 24, 145, r=4, fill=(244, 238, 224), ow=3)
    pen.ellipse(cx - 16, 160, cx + 16, 168, (120, 42, 46), outline=False)
    return img


@lru_cache(maxsize=None)
def turned_head(seed: int) -> Image.Image:
    return _turned(seed)


# ---------------------------------------------------------------------------
# Pasting helpers
# ---------------------------------------------------------------------------
_RESIZE_CACHE: dict = {}


def _resized(im: Image.Image, w: int, h: int) -> Image.Image:
    w, h = max(1, int(w)), max(1, int(h))
    if im.size == (w, h):
        return im
    key = (id(im), im.size, w, h)
    out = _RESIZE_CACHE.get(key)
    if out is None:
        if len(_RESIZE_CACHE) > 400:
            _RESIZE_CACHE.clear()
        out = im.resize((w, h), Image.LANCZOS)
        _RESIZE_CACHE[key] = out
    return out


def _styled(im: Image.Image, alpha: float = 1.0, brightness: float = 1.0, tint=None) -> Image.Image:
    if brightness != 1.0 or tint is not None or alpha < 1.0:
        rgb = im.convert("RGB")
        if brightness != 1.0:
            rgb = ImageEnhance.Brightness(rgb).enhance(brightness)
        if tint is not None:
            r, g, b = rgb.split()
            rgb = Image.merge("RGB", (r.point(lambda v: int(v * tint[0])), g.point(lambda v: int(v * tint[1])),
                                      b.point(lambda v: int(v * tint[2]))))
        a = im.getchannel("A")
        if alpha < 1.0:
            a = a.point(lambda v: int(v * alpha))
        return Image.merge("RGBA", (*rgb.split(), a))
    return im


def paste(frame: Image.Image, spr: Image.Image, view: View, cx: float, base_y: float, world_h: float,
          anchor: float = 0.98, alpha: float = 1.0, flip: bool = False, brightness: float = 1.0,
          tint=None, squash: float = 1.0, rot: float = 0.0) -> None:
    sh = max(8, int(round(world_h * view.s)))
    sw = max(2, int(round(sh * spr.width / spr.height * max(0.06, squash))))
    im = _resized(spr, sw, sh)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    im = _styled(im, alpha, brightness, tint)
    fx, fy = view.pt(cx, base_y)
    frame.paste(im, (int(round(fx - im.width * 0.5)), int(round(fy - sh * anchor if not rot else fy - im.height * 0.5))), im)


def crop_hall(view: View) -> Image.Image:
    m = K
    img = hall_mid().crop((int(round(view.x * m)), int(round(view.y * m)),
                           int(round((view.x + view.w) * m)), int(round((view.y + view.h) * m))))
    return img.resize((RW, RH), Image.LANCZOS)


def crop_bg(bg: Image.Image, view: View) -> Image.Image:
    img = bg.crop((int(round(view.x)), int(round(view.y)), int(round(view.x + view.w)), int(round(view.y + view.h))))
    return img.resize((RW, RH), Image.LANCZOS)


def paste_screen(frame: Image.Image, view: View, content: Image.Image, brightness: float = 1.0) -> None:
    x0, y0, x1, y1 = SCREEN
    fx0, fy0 = view.pt(x0, y0)
    fx1, fy1 = view.pt(x1, y1)
    w_, h_ = max(2, int(round(fx1 - fx0))), max(2, int(round(fy1 - fy0)))
    im = content.resize((w_, h_), Image.BILINEAR)
    if brightness != 1.0:
        im = ImageEnhance.Brightness(im).enhance(brightness)
    frame.paste(im, (int(round(fx0)), int(round(fy0))))


def glow_ellipse(frame: Image.Image, cx: float, cy: float, rx: float, ry: float, color, strength: float = 0.6) -> None:
    """Soft additive-looking light blob (screen blend)."""
    from PIL import ImageFilter
    lay = Image.new("RGB", frame.size, (0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=color)
    lay = lay.filter(ImageFilter.GaussianBlur(max(rx, ry) * 0.45))
    base = frame.convert("RGB")
    out = Image.eval(Image.blend(base, Image.new("RGB", base.size, (255, 255, 255)), 0.0), lambda v: v)
    # screen-like add: base + layer*strength (clip)
    import numpy as np
    a = np.asarray(base, dtype=np.float32)
    b = np.asarray(lay, dtype=np.float32) * strength
    frame.paste(Image.fromarray(np.clip(a + b, 0, 255).astype("uint8")))


def vignette(frame: Image.Image, strength: float = 0.55, fog: float = 0.0) -> Image.Image:
    """Fast vignette + darkening. Uses a cached radial mask."""
    import numpy as np
    global _VIG_MASK
    try:
        mask = _VIG_MASK
    except NameError:
        yy, xx = np.mgrid[0:RH, 0:RW].astype(np.float32)
        u = ((xx - RW / 2) / (RW / 2)) ** 2 + ((yy - RH / 2) / (RH / 2)) ** 2
        _VIG_MASK = mask = np.clip(1.0 - 0.42 * u, 0.25, 1.0)
    a = np.asarray(frame.convert("RGB"), dtype=np.float32) * mask[:, :, None]
    if fog > 0:
        a = a + (1.0 - mask[:, :, None]) * 0 + fog * 0
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def fade_dark(frame: Image.Image, amount: float) -> Image.Image:
    if amount <= 0:
        return frame
    black = Image.new("RGB", frame.size, (0, 0, 0))
    return Image.blend(frame, black, max(0.0, min(1.0, amount)))


def text_center(frame: Image.Image, text: str, y: float, size: int, fill=(250, 240, 214), stroke=6,
                stroke_fill=(20, 10, 10), x: float | None = None) -> None:
    d = ImageDraw.Draw(frame)
    d.text((RW / 2 if x is None else x, y), text, font=font(size), fill=fill, anchor="mm",
           stroke_width=stroke, stroke_fill=stroke_fill)
