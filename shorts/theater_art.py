"""Flat 2D art for "बसंत टॉकीज़" (Part 1).

New world: one village cinema hall ("Basant Talkies"), its corridor counter,
Ravi's home kitchen, plus the cast: Ravi, Tina, Maa, the little girl in the
red frock and the audience. Everything is drawn with Pillow (flat fills, thick
black outlines). World coordinates are 1080 wide; the hall is 2120 tall.
"""
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

from .cartoon import BLACK, Pen
from .settings import FONT_DIR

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


def _seat(pen: Pen, cx: float, yt: float):
    pen.rrect(cx - 92, yt + 52, cx + 92, yt + 76, r=10, fill=(54, 40, 40), ow=5)
    pen.rrect(cx - 76, yt, cx + 76, yt + 134, r=24, fill=SEAT_RED, ow=6)
    pen.rrect(cx - 60, yt + 10, cx + 60, yt + 84, r=18, fill=SEAT_HI, outline=False)
    pen.line([(cx, yt + 86), (cx, yt + 126)], fill=(74, 20, 26), width=5)


def _person_back(pen: Pen, cx: float, yt: float, seed: int):
    skin, hair, shirt, r = _person_cols(seed)
    hw = 30 + r * 8
    pen.rrect(cx - 60, yt - 20, cx + 60, yt + 72, r=26, fill=shirt, ow=6)
    # head (back of hair) + ears
    for s in (-1, 1):
        ex = cx + s * (hw + 4)
        pen.ellipse(ex - 9, yt - 40 - hw * 0.3, ex + 9, yt - 40 + hw * 0.3, skin, ow=4)
    pen.ellipse(cx - hw, yt - 42 - hw * 1.25, cx + hw, yt - 42 + hw * 0.55, hair, ow=6)
    if r > 0.72:  # bun / top knot
        pen.ellipse(cx - 16, yt - 52 - hw * 1.55, cx + 16, yt - 52 - hw * 0.9, hair, ow=5)
    elif r < 0.14:  # cap
        pen.rrect(cx - hw - 4, yt - 44 - hw * 1.35, cx + hw + 4, yt - 44 - hw * 0.55, r=12, fill=(200, 190, 170), ow=5)
    pen.line([(cx - 14, yt - 52 - hw * 0.6), (cx - 10, yt - 40 - hw * 0.2)], fill=(60, 54, 60), width=4)


@lru_cache(maxsize=None)
def hall_bg() -> Image.Image:
    img = Image.new("RGB", (int(W * K), int(HALL_H * K)), TEAL_BG)
    pen = Pen(img, k=K)
    # walls + ceiling
    pen.rect(0, 0, W, 116, TEAL_D, outline=False)
    pen.rect(40, 120, W - 40, 700, (21, 38, 44), ow=5)
    # side wall strips
    pen.rect(0, 120, 40, HALL_H, (11, 20, 25), outline=False)
    pen.rect(W - 40, 120, W, HALL_H, (11, 20, 25), outline=False)
    # screen frame
    pen.rect(66, 172, 1014, 676, (72, 50, 30), ow=8)
    pen.rect(84, 190, 996, 658, (34, 26, 20), ow=5)
    # curtain valance + side drapes
    val = [(72, 176), (1008, 176), (1008, 250)]
    xs = [1008, 950, 890, 830, 770, 710, 650, 590, 530, 470, 410, 350, 290, 230, 170, 110, 72]
    for i, x in enumerate(xs[1:], start=1):
        val.append((x, 226 if i % 2 else 250))
    pen.poly(val, (96, 26, 32), ow=6)
    pen.poly([(46, 210), (150, 210), (132, 700), (88, 724), (46, 700)], (112, 30, 36), ow=6)
    pen.poly([(1034, 210), (930, 210), (948, 700), (992, 724), (1034, 700)], (112, 30, 36), ow=6)
    for y in (330, 480, 620):
        pen.line([(64, y), (120, y + 16)], fill=(76, 18, 24), width=4)
        pen.line([(1016, y), (960, y + 16)], fill=(76, 18, 24), width=4)
    # stage strip
    pen.rect(0, 692, W, 756, (34, 26, 24), ow=6)
    pen.line([(0, 704), (W, 704)], fill=(88, 62, 44), width=5)
    # aisle + steps (left)
    pen.rect(30, 760, 252, HALL_H, (24, 38, 43), outline=False)
    pen.line([(252, 760), (252, HALL_H)], fill=(8, 14, 18), width=8)
    for y in range(900, 2010, 110):
        pen.rect(30, y, 252, y + 16, (40, 58, 60), ow=4)
        pen.line([(60, y + 34), (206, y + 34)], fill=(30, 46, 50), width=5)
    # rows: far to near, people then seat backs
    for r, yt in enumerate(ROWS):
        for a in AUD:
            if a["row"] == r:
                _person_back(pen, a["cx"], yt, a["seed"])
        for cx in COLS:
            _seat(pen, cx, yt)
    # front floor
    pen.rect(0, 2000, W, HALL_H, FLOOR, outline=False)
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
    # cycle parked far right
    pen.ellipse(930, 1500, 1002, 1572, (18, 18, 26), ow=6)
    pen.ellipse(1002, 1500, 1074, 1572, (18, 18, 26), ow=6)
    pen.line([(966, 1536), (1014, 1470), (1044, 1536)], fill=(18, 18, 26), width=6)
    pen.line([(1002, 1470), (990, 1444), (1020, 1440)], fill=(18, 18, 26), width=6)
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
    for r in (120, 190, 330, 520):  # simple glow discs
        pen.ellipse(540 - r, 324 - r, 540 + r, 324 + r, (66, 58, 38), outline=False) if r > 400 else None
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
    pen.rect(250, 760, 410, 980, (60, 40, 26), ow=7)
    pen.rect(266, 776, 394, 940, (206, 190, 156), ow=4)
    pen.rrect(286, 900, 374, 946, r=16, fill=BLUE, ow=5)
    pen.ellipse(302, 806, 358, 870, SKIN, ow=5)
    pen.rrect(300, 794, 360, 836, r=20, fill=HAIR, ow=5)
    pen.line([(318, 840), (328, 840)], width=4)
    pen.line([(338, 840), (348, 840)], width=4)
    pen.arc(318, 846, 348, 868, 20, 160, fill=(90, 50, 40), width=4)
    d.text((330, 962), "रवि", font=font(28), fill=(70, 48, 30), anchor="mm")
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
    # hanging bulb
    pen.line([(540, 0), (540, 250)], fill=(14, 14, 20), width=4)
    pen.ellipse(512, 246, 568, 302, (250, 200, 90), ow=6)
    pen.ellipse(526, 260, 554, 288, (255, 244, 200), outline=False)
    # light cone
    lay = Image.new("RGB", (W, H), (0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.polygon([(500, 292), (580, 292), (960, 1500), (120, 1500)], fill=(120, 92, 40))
    img = Image.blend(img, Image.eval(Image.composite(img, Image.new("RGB", (W, H), (255, 220, 130)), lay.convert("L")), lambda v: v), 0.20)
    return img


# ---------------------------------------------------------------------------
# Screens (film inside the hall) 888x448
# ---------------------------------------------------------------------------
RSW, RSH = 888, 448


def _film_room(pen: Pen):
    pen.rect(0, 0, RSW, RSH, (228, 190, 122), outline=False)
    pen.rect(0, 320, RSW, RSH, (150, 96, 62), outline=False)
    pen.line([(0, 320), (RSW, 320)], width=6)
    # curtains
    pen.poly([(0, 0), (110, 0), (70, 320), (0, 320)], (150, 44, 48), ow=5)
    pen.poly([(RSW, 0), (RSW - 110, 0), (RSW - 70, 320), (RSW, 320)], (150, 44, 48), ow=5)
    # picture frame + sofa
    pen.rect(360, 60, 530, 200, (110, 70, 44), ow=6)
    pen.rect(376, 76, 514, 184, (60, 104, 128), ow=4)
    pen.rrect(280, 300, 640, 420, r=30, fill=(92, 52, 110), ow=6)


def screen_film(t: float) -> Image.Image:
    """Bright comedy-dance number: heroine + hero dancing in a room."""
    img = Image.new("RGB", (RSW, RSH), (228, 190, 122))
    pen = Pen(img, k=1.0)
    _film_room(pen)
    bob = 8 * math.sin(t * 8.0)
    bob2 = 8 * math.sin(t * 8.0 + 1.6)
    # heroine (left): big hair, pink saree
    hx, hy = 250, 150 + bob
    pen.ellipse(hx - 86, hy - 96, hx + 86, hy + 70, (24, 20, 24), ow=6)
    pen.ellipse(hx - 52, hy - 54, hx + 52, hy + 62, (214, 160, 116), ow=6)
    pen.poly([(hx - 64, hy + 50), (hx + 64, hy + 50), (hx + 108, hy + 250), (hx - 108, hy + 250)], (226, 84, 120), ow=6)
    pen.poly([(hx - 64, hy + 50), (hx + 30, hy + 50), (hx - 20, hy + 250), (hx - 108, hy + 250)], (200, 62, 100), ow=5)
    for side in (-1, 1):
        pen.ellipse(hx + side * 20 - 8, hy - 10, hx + side * 20 + 8, hy + 6, (30, 24, 28), outline=False)
        pen.rrect(hx + side * 26 - 16, hy - 30, hx + side * 26 + 16, hy - 22, r=4, fill=(30, 24, 28), outline=False)
        hhx = hx + side * 100
        hhy = hy + 70 - side * bob
        pen.limb([(hx + side * 58, hy + 70), (hhx, hhy)], (214, 160, 116), 26, ow=5)
        pen.ellipse(hhx - 18, hhy - 18, hhx + 18, hhy + 18, (214, 160, 116), ow=5)
    pen.arc(hx - 26, hy + 16, hx + 26, hy + 44, 15, 165, fill=(150, 40, 50), width=6)
    pen.ellipse(hx - 6, hy - 24, hx + 6, hy - 12, (190, 30, 36), outline=False)
    # hero (right): green shirt, moustache
    mx, my = 640, 156 + bob2
    pen.ellipse(mx - 56, my - 72, mx + 56, my + 36, (26, 22, 26), ow=6)
    pen.ellipse(mx - 48, my - 50, mx + 48, my + 54, (176, 120, 82), ow=6)
    pen.poly([(mx - 60, my + 40), (mx + 60, my + 40), (mx + 86, my + 250), (mx - 86, my + 250)], (44, 132, 96), ow=6)
    pen.line([(mx - 28, my + 24), (mx + 28, my + 24)], fill=(26, 22, 26), width=10)
    for side in (-1, 1):
        pen.ellipse(mx + side * 18 - 7, my - 10, mx + side * 18 + 7, my + 4, (26, 22, 26), outline=False)
        hhx = mx + side * 92
        hhy = my + 60 + side * bob2
        pen.limb([(mx + side * 54, my + 62), (hhx, hhy)], (176, 120, 82), 26, ow=5)
        pen.ellipse(hhx - 18, hhy - 18, hhx + 18, hhy + 18, (176, 120, 82), ow=5)
    pen.arc(mx - 22, my + 6, mx + 22, my + 34, 15, 165, fill=(120, 50, 40), width=6)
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
    cx, cy = 444, 230
    # big hair
    pen.ellipse(cx - 210, cy - 220, cx + 210, cy + 150, (24, 18, 22), ow=8)
    # face
    pen.ellipse(cx - 140, cy - 150, cx + 140, cy + 150, (210, 156, 112), ow=8)
    # hair fringe
    pen.poly([(cx - 150, cy - 90), (cx - 120, cy - 176), (cx - 40, cy - 150), (cx + 10, cy - 190),
              (cx + 70, cy - 150), (cx + 130, cy - 180), (cx + 150, cy - 80), (cx + 138, cy - 130),
              (cx - 138, cy - 126)], (24, 18, 22), ow=6)
    # bindi
    pen.ellipse(cx - 10, cy - 84, cx + 10, cy - 64, (196, 28, 34), outline=False)
    # eyes
    look = 26 * turn
    for side in (-1, 1):
        ex = cx + side * 62
        ey = cy - 30
        pen.ellipse(ex - 42, ey - 30, ex + 42, ey + 30, (250, 246, 238), ow=6)
        pen.ellipse(ex - 18 + look + side * 4, ey - 18, ex + 18 + look + side * 4, ey + 18, (58, 34, 24), outline=False)
        pen.ellipse(ex - 6 + look + side * 4, ey - 10, ex + 6 + look + side * 4, ey + 2, (16, 12, 14), outline=False)
        pen.ellipse(ex - 12 + look + side * 4, ey - 12, ex - 4 + look + side * 4, ey - 4, (255, 255, 255), outline=False)
        pen.line([(ex - 46, ey - 46), (ex + 46, ey - 42 + (10 if turn > 0.6 else 0))], width=8)
    # nose
    pen.line([(cx - 4, cy + 4), (cx + 12, cy + 44), (cx - 10, cy + 48)], width=6)
    # mouth
    if turn > 0.55:
        pen.ellipse(cx - 46, cy + 74, cx + 46, cy + 138, (40, 16, 20), ow=7)
        pen.rrect(cx - 34, cy + 78, cx + 34, cy + 94, r=6, fill=(236, 228, 214), outline=False)
    else:
        pen.ellipse(cx - 44, cy + 78, cx + 44, cy + 128, (40, 16, 20), ow=7)
        pen.rrect(cx - 32, cy + 82, cx + 32, cy + 96, r=6, fill=(236, 228, 214), outline=False)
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
    # ears + face + hair
    for s in (-1, 1):
        pen.ellipse(cx + s * 92 - 16, cy - 6, cx + s * 92 + 16, cy + 38, SKIN, ow=6)
    pen.ellipse(cx - 88, cy - 104, cx + 88, cy + 104, SKIN, ow=8)
    pen.ellipse(cx - 96, cy - 122, cx + 96, cy - 6, HAIR, ow=8)
    pen.poly([(cx - 92, cy - 40), (cx - 44, cy - 76), (cx - 4, cy - 34), (cx + 34, cy - 78),
              (cx + 92, cy - 38), (cx + 84, cy - 94), (cx - 84, cy - 96)], HAIR, ow=6)
    pen.line([(cx - 60, cy - 58), (cx - 22, cy - 50)], width=7)
    pen.line([(cx + 22, cy - 50), (cx + 60, cy - 58)], width=7)
    for s in (-1, 1):
        ex = cx + s * 38
        ey = cy - 8
        if expr == "worry":
            pen.ellipse(ex - 24, ey - 20, ex + 24, ey + 20, (250, 248, 240), ow=5)
            pen.ellipse(ex - 10, ey - 10, ex + 10, ey + 10, (40, 28, 24), outline=False)
            pen.line([(ex - 28, ey - 34), (ex + 26, ey - 28)], width=7)
        else:  # shock / frozen
            pen.ellipse(ex - 28, ey - 26, ex + 28, ey + 26, (252, 250, 244), ow=6)
            pr = 9 if expr == "shock" else 5
            pen.ellipse(ex - pr, ey - pr, ex + pr, ey + pr, (22, 18, 22), outline=False)
            pen.line([(ex - 30, ey - 42), (ex + 28, ey - 38)], width=8)
    pen.line([(cx - 2, cy + 12), (cx + 12, cy + 42), (cx - 8, cy + 46)], width=6)
    if expr == "shock":
        pen.ellipse(cx - 26, cy + 56, cx + 26, cy + 92, (48, 22, 26), ow=6)
    elif expr == "frozen":
        pen.ellipse(cx - 18, cy + 58, cx + 18, cy + 84, (48, 22, 26), ow=6)
    else:
        pen.line([(cx - 22, cy + 68), (cx + 22, cy + 68)], width=7)
    if expr in ("shock", "frozen"):  # sweat / cold shine
        pen.line([(cx - 74, cy - 58), (cx - 64, cy - 38)], fill=(180, 220, 240), width=5)
        pen.line([(cx + 70, cy - 60), (cx + 60, cy - 40)], fill=(180, 220, 240), width=5)


def _ravi_phone(expr: str):
    img, pen = _canvas(420, 780)
    cx = 230
    # torso
    pen.rrect(50, 396, 410, 800, r=44, fill=BLUE, ow=9)
    pen.poly([(cx - 56, 396), (cx, 476), (cx + 56, 396)], (238, 236, 228), ow=7)
    pen.line([(cx, 476), (cx, 760)], fill=BLUE_D, width=6)
    for by in (540, 620, 700):
        pen.ellipse(cx - 7, by - 7, cx + 7, by + 7, (206, 210, 214), ow=3)
    # neck
    pen.rect(cx - 34, 320, cx + 34, 410, SKIN, ow=7)
    _ravi_head(pen, cx, 216, expr)
    # raised arm (right hand holds phone at the ear, viewer's left)
    pen.limb([(94, 470), (30, 590), (96, 430)], BLUE, 56, ow=9)
    pen.limb([(96, 430), (126, 286)], SKIN, 46, ow=8)
    # phone
    pen.rrect(96, 130, 158, 290, r=18, fill=(30, 32, 40), ow=8)
    pen.rrect(106, 146, 148, 270, r=10, fill=(150, 196, 240), ow=4)
    pen.ellipse(112, 164, 142, 194, (226, 238, 250), outline=False)
    # fingers over the phone
    for k in range(3):
        pen.limb([(126 + k * 6, 180 + k * 26), (156, 190 + k * 26)], SKIN, 16, ow=5)
    # other arm resting
    pen.limb([(300, 486), (356, 620)], BLUE, 56, ow=9)
    pen.limb([(356, 620), (300, 700)], SKIN, 46, ow=8)
    return img


@lru_cache(maxsize=None)
def ravi_phone(expr: str = "worry") -> Image.Image:
    return _ravi_phone(expr)


def _ravi_back():
    img, pen = _canvas(320, 360)
    cx = 160
    pen.rrect(16, 188, 304, 380, r=54, fill=BLUE, ow=9)
    pen.rrect(96, 182, 224, 208, r=10, fill=(236, 234, 226), ow=6)
    pen.rect(132, 148, 188, 202, SKIN, ow=7)
    for s in (-1, 1):
        pen.ellipse(cx + s * 74 - 12, 122, cx + s * 74 + 12, 160, SKIN, ow=6)
    pen.ellipse(cx - 70, 62, cx + 70, 196, HAIR, ow=9)
    pen.line([(cx - 28, 84), (cx - 22, 168)], fill=(56, 48, 54), width=6)
    pen.line([(cx + 30, 80), (cx + 24, 150)], fill=(56, 48, 54), width=6)
    return img


@lru_cache(maxsize=None)
def ravi_back() -> Image.Image:
    return _ravi_back()


def _ravi_stand_back():
    img, pen = _canvas(320, 640)
    cx = 160
    for s in (-1, 1):
        pen.rrect(cx + s * 34 - 30, 440, cx + s * 34 + 30, 620, r=18, fill=PANTS, ow=8)
        pen.ellipse(cx + s * 36 - 40, 604, cx + s * 36 + 40, 640, (40, 32, 32), ow=7)
    pen.rrect(24, 180, 296, 480, r=50, fill=BLUE, ow=9)
    pen.rrect(96, 174, 224, 200, r=10, fill=(236, 234, 226), ow=6)
    pen.rect(132, 140, 188, 194, SKIN, ow=7)
    for s in (-1, 1):
        pen.ellipse(cx + s * 74 - 12, 114, cx + s * 74 + 12, 152, SKIN, ow=6)
    pen.ellipse(cx - 70, 54, cx + 70, 188, HAIR, ow=9)
    pen.line([(cx - 26, 76), (cx - 20, 160)], fill=(56, 48, 54), width=6)
    return img


@lru_cache(maxsize=None)
def ravi_stand_back() -> Image.Image:
    return _ravi_stand_back()


def _tina_back():
    img, pen = _canvas(280, 330)
    cx = 140
    pen.rrect(22, 186, 258, 350, r=52, fill=YELLOW, ow=9)
    pen.rrect(84, 180, 196, 204, r=10, fill=(250, 244, 226), ow=6)
    # plaits
    for s in (-1, 1):
        pen.limb([(cx + s * 58, 120), (cx + s * 78, 210)], HAIR, 22, ow=7)
        pen.ellipse(cx + s * 78 - 15, 196, cx + s * 78 + 15, 226, (214, 36, 40), ow=6)
    pen.ellipse(cx - 58, 56, cx + 58, 172, HAIR, ow=9)
    pen.line([(cx - 20, 76), (cx - 16, 148)], fill=(56, 48, 54), width=5)
    return img


@lru_cache(maxsize=None)
def tina_back() -> Image.Image:
    return _tina_back()


def _tina_turn():
    """Tina's head turned round (white eyes, wide smile)."""
    img, pen = _canvas(300, 360)
    cx = 150
    pen.rrect(22, 206, 278, 380, r=54, fill=YELLOW, ow=9)
    pen.rrect(88, 200, 212, 224, r=10, fill=(250, 244, 226), ow=6)
    for s in (-1, 1):
        pen.limb([(cx + s * 78, 130), (cx + s * 98, 236)], HAIR, 24, ow=7)
        pen.ellipse(cx + s * 98 - 16, 220, cx + s * 98 + 16, 252, (214, 36, 40), ow=6)
    # face (slightly tilted)
    pen.ellipse(cx - 70, 52, cx + 70, 196, SKIN, ow=9)
    pen.ellipse(cx - 74, 40, cx + 74, 108, HAIR, ow=8)
    pen.poly([(cx - 72, 94), (cx - 30, 70), (cx, 96), (cx + 34, 70), (cx + 72, 94), (cx + 66, 46), (cx - 66, 46)], HAIR, ow=5)
    for s in (-1, 1):
        ex = cx + s * 30
        ey = 124
        pen.ellipse(ex - 24, ey - 20, ex + 24, ey + 20, (250, 250, 246), ow=6)
        pen.ellipse(ex - 5, ey - 5, ex + 5, ey + 5, (20, 16, 20), outline=False)
    pen.ellipse(cx - 26, 146, cx + 26, 184, (46, 20, 24), ow=6)
    pen.rrect(cx - 20, 150, cx + 20, 164, r=5, fill=(244, 238, 224), ow=3)
    return img


@lru_cache(maxsize=None)
def tina_turn() -> Image.Image:
    return _tina_turn()


def _maa(expr: str = "shock"):
    img, pen = _canvas(420, 820)
    cx = 210
    # saree body
    pen.poly([(70, 430), (350, 430), (392, 820), (28, 820)], GREEN, ow=9)
    pen.poly([(cx - 30, 430), (cx + 60, 430), (cx + 150, 820), (cx + 40, 820)], GREEN_D, ow=7)
    pen.line([(60, 650), (372, 650)], fill=GREEN_D, width=6)
    # pallu over shoulder
    pen.poly([(70, 430), (150, 420), (250, 610), (210, 820), (140, 700), (96, 540)], (82, 134, 102), ow=7)
    pen.line([(140, 470), (200, 700)], fill=GREEN_D, width=5)
    # neck
    pen.rect(cx - 30, 350, cx + 30, 440, (182, 126, 88), ow=7)
    # head
    pen.ellipse(cx - 86, 170, cx + 86, 356, (188, 132, 92), ow=9)
    # hair + bun + grey streak
    pen.ellipse(cx - 92, 150, cx + 92, 268, (40, 34, 36), ow=8)
    pen.poly([(cx - 92, 246), (cx - 30, 200), (cx + 10, 236), (cx + 50, 198), (cx + 92, 248), (cx + 84, 146), (cx - 84, 146)], (44, 38, 40), ow=6)
    pen.ellipse(cx - 120, 132, cx - 64, 192, (44, 38, 40), ow=7)
    pen.line([(cx - 76, 190), (cx - 66, 250)], fill=(170, 164, 160), width=5)
    pen.ellipse(cx - 8, 250, cx + 8, 266, (176, 28, 34), outline=False)
    # eyes
    for s in (-1, 1):
        ex = cx + s * 34
        ey = 262
        if expr == "shock":
            pen.ellipse(ex - 22, ey - 18, ex + 22, ey + 18, (252, 248, 240), ow=5)
            pen.ellipse(ex - 7, ey - 7, ex + 7, ey + 7, (28, 22, 24), outline=False)
            pen.line([(ex - 26, ey - 34), (ex + 24, ey - 28)], width=7)
        else:
            pen.ellipse(ex - 20, ey - 12, ex + 20, ey + 12, (252, 248, 240), ow=5)
            pen.ellipse(ex - 8, ey - 8, ex + 8, ey + 8, (28, 22, 24), outline=False)
            pen.line([(ex - 24, ey - 26), (ex + 22, ey - 30)], width=6)
    pen.line([(cx, 272), (cx + 10, 296), (cx - 8, 300)], width=6)
    if expr == "shock":
        pen.ellipse(cx - 22, 308, cx + 22, 346, (50, 22, 26), ow=6)
    else:
        pen.line([(cx - 18, 324), (cx + 18, 324)], width=7)
    # raised right arm with phone at the ear (viewer right)
    pen.limb([(350, 500), (388, 430)], GREEN, 52, ow=9)
    pen.limb([(388, 430), (330, 300)], (182, 126, 88), 44, ow=8)
    pen.rrect(292, 190, 346, 330, r=16, fill=(30, 32, 40), ow=8)
    pen.rrect(300, 204, 338, 316, r=8, fill=(150, 196, 240), ow=4)
    for k in range(3):
        pen.limb([(322, 236 + k * 24), (296, 244 + k * 24)], (182, 126, 88), 14, ow=5)
    # left arm holding steel thali
    pen.limb([(80, 500), (36, 600)], GREEN, 52, ow=9)
    pen.limb([(36, 600), (104, 668)], (182, 126, 88), 44, ow=8)
    tx, ty = 130, (686 if expr == "shock" else 672)
    pen.ellipse(tx - 84, ty - 22, tx + 84, ty + 22, STEEL, ow=8)
    pen.ellipse(tx - 58, ty - 12, tx + 58, ty + 10, STEEL_D, outline=False)
    pen.ellipse(tx - 60, ty - 30, tx + 60, ty - 12, (214, 220, 224), outline=False)
    pen.ellipse(70, 660, 104, 692, (182, 126, 88), ow=6)
    return img


@lru_cache(maxsize=None)
def maa_sprite(expr: str = "shock") -> Image.Image:
    return _maa(expr)


def _girl(white: bool = False, sit: bool = True):
    img, pen = _canvas(320, 440)
    cx = 160
    if sit:
        # step edge
        pen.rrect(20, 392, 300, 430, r=8, fill=(40, 58, 60), ow=5)
        # dangling bare legs + feet
        for s in (-1, 1):
            lx = cx + s * 26
            pen.limb([(lx, 300), (lx + s * 4, 392)], SKIN, 26, ow=7)
            pen.ellipse(lx + s * 4 - 20, 400, lx + s * 4 + 22, 432, SKIN, ow=7)
            for k in range(3):
                pen.ellipse(lx + s * 4 - 16 + k * 12, 418, lx + s * 4 - 8 + k * 12, 430, SKIN_D, ow=2)
        # frock
        pen.poly([(cx - 62, 210), (cx + 62, 210), (cx + 96, 346), (cx - 96, 346)], RED_FROCK, ow=9)
        pen.line([(cx - 70, 306), (cx + 70, 306)], fill=RED_D, width=6)
        # arms to knees
        for s in (-1, 1):
            pen.limb([(cx + s * 56, 226), (cx + s * 40, 300 + 6)], SKIN, 22, ow=6)
    else:
        for s in (-1, 1):
            pen.rrect(cx + s * 26 - 18, 340, cx + s * 26 + 18, 424, r=12, fill=SKIN, ow=7)
        pen.poly([(cx - 58, 200), (cx + 58, 200), (cx + 86, 360), (cx - 86, 360)], RED_FROCK, ow=9)
    # plaits with ribbons
    for s in (-1, 1):
        pen.limb([(cx + s * 62, 128), (cx + s * 82, 214)], HAIR, 22, ow=7)
        pen.ellipse(cx + s * 82 - 14, 200, cx + s * 82 + 14, 228, (214, 36, 40), ow=5)
    # head
    pen.ellipse(cx - 74, 52, cx + 74, 190, SKIN, ow=9)
    pen.ellipse(cx - 78, 44, cx + 78, 116, HAIR, ow=8)
    pen.poly([(cx - 76, 102), (cx - 30, 76), (cx, 104), (cx + 34, 76), (cx + 76, 102), (cx + 70, 48), (cx - 70, 48)], HAIR, ow=5)
    for s in (-1, 1):
        ex = cx + s * 32
        ey = 132
        if white:
            pen.ellipse(ex - 24, ey - 22, ex + 24, ey + 22, (250, 250, 246), ow=6)
            pen.ellipse(ex - 5, ey - 5, ex + 5, ey + 5, (18, 14, 18), outline=False)
        else:
            pen.ellipse(ex - 24, ey - 22, ex + 24, ey + 22, (252, 248, 240), ow=6)
            pen.ellipse(ex - 16, ey - 18, ex + 16, ey + 18, (38, 26, 22), outline=False)
            pen.ellipse(ex - 12, ey - 14, ex - 3, ey - 5, (255, 255, 255), outline=False)
            # hall reflection dots in the pupil
            pen.ellipse(ex + 2, ey + 4, ex + 9, ey + 11, (250, 232, 170), outline=False)
        pen.line([(ex - 26, ey - 36), (ex + 24, ey - 34)], width=6)
    pen.line([(cx - 2, 148), (cx + 6, 160), (cx - 4, 162)], width=4)
    if white:
        pen.arc(cx - 22, 160, cx + 22, 186, 15, 165, fill=(120, 30, 36), width=6)
    else:
        pen.line([(cx - 10, 172), (cx + 10, 172)], width=5)
    return img


@lru_cache(maxsize=None)
def girl_sprite(white: bool = False, sit: bool = True) -> Image.Image:
    return _girl(white, sit)


def _girl_close(white: bool = False):
    """Big close-up of the little girl's face (insert, 520x520)."""
    img, pen = _canvas(520, 520)
    cx, cy = 260, 270
    # plaits at edges
    for s in (-1, 1):
        pen.limb([(cx + s * 196, 220), (cx + s * 214, 470)], HAIR, 34, ow=8)
        pen.ellipse(cx + s * 214 - 24, 440, cx + s * 214 + 24, 488, (214, 36, 40), ow=6)
    # hair + face
    pen.ellipse(cx - 196, cy - 200, cx + 196, cy + 150, HAIR, ow=10)
    pen.ellipse(cx - 164, cy - 150, cx + 164, cy + 190, SKIN, ow=10)
    pen.poly([(cx - 168, cy - 66), (cx - 80, cy - 128), (cx - 6, cy - 66), (cx + 70, cy - 128),
              (cx + 168, cy - 62), (cx + 150, cy - 168), (cx - 150, cy - 170)], HAIR, ow=7)
    pen.line([(cx - 40, cy - 30), (cx + 40, cy - 30)], fill=(60, 40, 34), width=9)  # brow line
    for s in (-1, 1):
        ex = cx + s * 74
        ey = cy + 26
        if white:
            pen.ellipse(ex - 56, ey - 50, ex + 56, ey + 50, (250, 250, 246), ow=8)
            pen.ellipse(ex - 9, ey - 9, ex + 9, ey + 9, (16, 12, 16), outline=False)
        else:
            pen.ellipse(ex - 56, ey - 50, ex + 56, ey + 50, (252, 248, 240), ow=8)
            pen.ellipse(ex - 40, ey - 44, ex + 40, ey + 44, (40, 28, 24), outline=False)
            pen.ellipse(ex - 30, ey - 34, ex - 8, ey - 12, (255, 255, 255), outline=False)
            # tiny glowing hall reflected in each eye
            pen.rrect(ex - 14, ey + 6, ex + 16, ey + 28, r=4, fill=(250, 230, 160), outline=False)
            pen.rrect(ex - 8, ey + 12, ex + 2, ey + 20, r=2, fill=(60, 110, 150), outline=False)
            pen.ellipse(ex + 8, ey - 26, ex + 16, ey - 18, (255, 255, 255), outline=False)
        pen.line([(ex - 54, ey - 64), (ex + 54, ey - 60)], fill=(26, 22, 26), width=7)
    pen.line([(cx - 4, cy + 60), (cx + 8, cy + 86), (cx - 8, cy + 90)], width=7)
    if white:
        pen.ellipse(cx - 40, cy + 118, cx + 40, cy + 160, (50, 20, 24), ow=7)
        pen.rrect(cx - 26, cy + 122, cx + 26, cy + 136, r=5, fill=(240, 234, 220), ow=3)
    else:
        pen.ellipse(cx - 12, cy + 126, cx + 12, cy + 140, (110, 40, 44), ow=5)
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
    pen.rrect(18, 168, 222, 280, r=44, fill=shirt, ow=8)
    pen.ellipse(cx - 56, 44, cx + 56, 176, skin, ow=8)
    pen.ellipse(cx - 60, 34, cx + 60, 96, hair, ow=7)
    pen.poly([(cx - 58, 84), (cx - 24, 64), (cx, 86), (cx + 28, 64), (cx + 58, 84), (cx + 54, 36), (cx - 54, 36)], hair, ow=5)
    for s in (-1, 1):
        ex = cx + s * 24
        ey = 104
        pen.ellipse(ex - 20, ey - 17, ex + 20, ey + 17, (252, 252, 248), ow=5)
        pen.ellipse(ex - 5, ey - 5, ex + 5, ey + 5, (16, 12, 16), outline=False)
    pen.ellipse(cx - 30, 126, cx + 30, 160, (44, 18, 22), ow=6)
    pen.rrect(cx - 24, 129, cx + 24, 141, r=4, fill=(244, 238, 224), ow=3)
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
