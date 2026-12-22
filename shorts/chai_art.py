"""Art engine for "आख़िरी ट्रेन के बाद की चाय" (The tea after the last train).

One locked world: Kamalpur railway station at night — a small chai tapri with a
warm hanging bulb, a station board, a bench facing the tracks, a lamp post and
a peepal tree. A second small background is Munna's home room (one cot, one
kerosene lantern).

Cast: Munna (12-year-old boy in a mustard shirt, sells tea with his father),
Papa (faded kurta, grey-flecked hair, thick moustache) and the woman in the
white saree (long black hair over half her face, pale blue skin, barefoot).

Everything is flat 2D cut-out cartoon drawn in code with Pillow.
World coordinates are 1080x1920 logical; static backgrounds are drawn at 3x.
"""
import math
import random
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from .cartoon import BLACK, Pen
from .settings import TMP_DIR, FONT_DIR  # noqa: F401
from .wardrobe_art import (  # noqa: F401
    W, H, RW, RH, K, View, ease, ease_out, prog, lerp,
    apply_cinematic_fx, flash_white, fade_dark,
    paste_sprite, paste_sprite_squash, paste_rect_sprite, paste_limb, paste_hand,
    _resize_cached, _tint, _style_sprite,
)
from .bed_art import paste_sprite_rot  # noqa: F401
from .tv_art import warm_light  # noqa: F401

# ---------------------------------------------------------------------------
# Locked world coordinates
# ---------------------------------------------------------------------------
PLAT_Y = 900.0
COUNTER_TOP = 1300.0
COUNTER_BOT = 1620.0
CLOCK_C = (296.0, 948.0)
CLOCK_R = 56.0
BULB = (300.0, 790.0)
BENCH_SEAT = 1500.0
MUNNA_CX = 250.0
MUNNA_FEET = 1640.0
PAPA_CX = 470.0
WOMAN_CX = 350.0
WOMAN_FEET = 1690.0
# home room
COT_TOP = 1330.0
COT_RECT = (120.0, 1330.0, 860.0, 86.0)
LANTERN_POS = (934.0, 1400.0)
HOME_MUNNA = (800.0, 1800.0)

# Palette
SKY_TOP = (8, 12, 32)
SKY_MID = (22, 30, 62)
SKY_LOW = (48, 56, 90)
TREE = (12, 20, 32)
TREE_HI = (20, 32, 46)
GRAVEL = (38, 36, 46)
SLEEPER = (60, 46, 36)
RAIL = (110, 118, 136)
RAIL_HI = (190, 198, 212)
PLAT = (64, 68, 86)
PLAT_DK = (48, 52, 66)
YELLOW = (198, 154, 46)
STALL_WOOD = (106, 68, 42)
STALL_DK = (76, 50, 32)
STALL_LT = (148, 102, 62)
PANEL = (44, 72, 74)
PANEL_DK = (32, 54, 58)
PANEL_LT = (66, 98, 98)
TIN = (72, 78, 94)
TIN_DK = (52, 58, 72)
TIN_RUST = (124, 78, 52)
CREAM = (240, 230, 206)
WARM = (255, 186, 98)
TEA = (178, 106, 46)
TEA_DK = (132, 72, 30)
GLASS = (212, 222, 232)
TEAR = (160, 206, 244)

# Munna
M_SKIN = (154, 102, 70)
M_SH = (118, 76, 52)
M_HAIR = (22, 17, 19)
M_SHIRT = (218, 164, 56)
M_SHIRT_SH = (176, 126, 38)
M_SHORTS = (50, 62, 98)
M_SHOE = (70, 50, 40)
M_RED = (198, 54, 44)
# Papa
P_SKIN = (128, 84, 58)
P_SH = (98, 62, 44)
P_HAIR = (26, 22, 24)
P_GREY = (152, 148, 142)
P_KURTA = (208, 200, 182)
P_KURTA_SH = (166, 158, 142)
P_LUNGI = (86, 92, 110)
P_GAMCHA = (188, 84, 52)
P_GAMCHA_DK = (140, 58, 38)
# Woman in the white saree
W_SKIN = (178, 194, 214)
W_SH = (132, 150, 178)
W_SAREE = (228, 236, 240)
W_SAREE_SH = (176, 190, 208)
W_SAREE_HI = (248, 250, 252)
W_BORDER = (146, 174, 204)
W_HAIR = (12, 12, 20)
W_HAIR_HI = (64, 82, 116)
W_EYE = (8, 8, 14)
W_GLINT = (192, 222, 252)


def V(x: float, y: float, w: float) -> View:
    """Clamped 9:16 camera view that always stays inside the 1080x1920 world."""
    w = min(1080.0, max(240.0, float(w)))
    h = w * 16.0 / 9.0
    x = min(max(0.0, float(x)), 1080.0 - w)
    y = min(max(0.0, float(y)), 1920.0 - h)
    return View(x, y, w)


def _font(size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / "Mukta-Bold.ttf"), int(size * K))


# ---------------------------------------------------------------------------
# Station background (locked layout)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def station_bg() -> Image.Image:
    img = Image.new("RGB", (W * K, H * K), (10, 14, 32))
    pen = Pen(img, k=float(K))
    rng = random.Random(57)

    # ---- sky gradient ----
    for i in range(16):
        u = i / 15.0
        if u < 0.6:
            v = u / 0.6
            col = tuple(int(SKY_TOP[c] + (SKY_MID[c] - SKY_TOP[c]) * v) for c in range(3))
        else:
            v = (u - 0.6) / 0.4
            col = tuple(int(SKY_MID[c] + (SKY_LOW[c] - SKY_MID[c]) * v) for c in range(3))
        pen.rect(0, 620 * i / 16.0, W, 620 * (i + 1) / 16.0 + 1, col, outline=False)
    # stars
    for _ in range(80):
        sx, sy = rng.randint(0, W), rng.randint(10, 520)
        if 790 < sx < 930 and 70 < sy < 230:
            continue
        rr = rng.choice([2, 2, 3, 4])
        pen.ellipse(sx - rr, sy - rr, sx + rr, sy + rr,
                    rng.choice([(230, 234, 246), (196, 208, 236), (246, 228, 190)]), outline=False)
    # moon + halo
    pen.ellipse(790, 70, 930, 210, (26, 34, 66), outline=False)
    pen.ellipse(806, 86, 914, 194, (40, 50, 84), outline=False)
    pen.ellipse(822, 102, 898, 178, (246, 238, 202), outline=False)
    pen.ellipse(842, 122, 870, 146, (222, 212, 170), outline=False)
    pen.ellipse(866, 150, 882, 164, (222, 212, 170), outline=False)
    # soft clouds
    for cx, cy, cw, ch in ((140, 190, 260, 34), (520, 120, 200, 26), (740, 300, 300, 30), (300, 330, 240, 24)):
        pen.ellipse(cx - cw // 2, cy - ch // 2, cx + cw // 2, cy + ch // 2, (32, 40, 72), outline=False)

    # ---- distant tree line ----
    for i in range(22):
        bx = i * 56 - 20 + rng.randint(-14, 14)
        rr = rng.randint(34, 70)
        pen.ellipse(bx - rr, 600 - rr, bx + rr, 600 + rr * 0.5, (16, 22, 38), outline=False)
    pen.rect(0, 600, W, 640, (14, 20, 34), outline=False)

    # ---- tracks ----
    pen.rect(0, 640, W, PLAT_Y, GRAVEL, outline=False)
    for _ in range(260):
        gx, gy = rng.randint(0, W), rng.randint(646, 896)
        rr = rng.choice([2, 3, 4])
        pen.ellipse(gx - rr, gy - rr * 0.6, gx + rr, gy + rr * 0.6,
                    rng.choice([(52, 50, 62), (26, 26, 34), (64, 60, 70)]), outline=False)
    for x in range(-24, W + 40, 70):
        pen.rect(x, 694, x + 40, 880, SLEEPER, outline=False)
        pen.rect(x, 694, x + 40, 706, (44, 34, 28), outline=False)
    # far rail + near rail
    pen.rect(0, 736, W, 754, RAIL, outline=False)
    pen.rect(0, 740, W, 745, RAIL_HI, outline=False)
    pen.rect(0, 838, W, 860, RAIL, outline=False)
    pen.rect(0, 842, W, 848, RAIL_HI, outline=False)
    for x in range(40, W, 190):
        pen.rect(x, 740, x + 70, 745, (232, 238, 246), outline=False)
        pen.rect(x + 90, 842, x + 160, 848, (232, 238, 246), outline=False)
    pen.rect(0, 880, W, PLAT_Y, (26, 26, 36), outline=False)

    # ---- platform floor ----
    pen.rect(0, PLAT_Y, W, H, PLAT, outline=False)
    pen.rect(0, PLAT_Y, W, 918, (40, 44, 58), outline=False)
    for i in range(10):
        u = i / 9.0
        col = tuple(int(PLAT[c] - 14 * u) for c in range(3))
        pen.rect(0, 918 + 100 * i, W, 918 + 100 * (i + 1) + 1, col, outline=False)
    # yellow safety line
    pen.rect(0, 946, W, 976, YELLOW, outline=False)
    for x in range(20, W, 130):
        pen.rect(x, 946, x + rng.randint(24, 60), 976, (168, 132, 52), outline=False)
    pen.rect(0, 944, W, 948, (120, 96, 36), outline=False)
    # slab joints
    for yy in (1090, 1260, 1460, 1710, 1900):
        pen.line([(0, yy), (W, yy)], fill=(46, 50, 64), width=5)
    for x0 in range(-220, 1320, 170):
        xa = 540 + (x0 - 540) * 0.34
        pen.line([(xa, 976), (x0, 1920)], fill=(46, 50, 64), width=5)
    # litter / stains
    for _ in range(12):
        sx, sy = rng.randint(20, W - 20), rng.randint(1000, 1880)
        rr = rng.randint(14, 42)
        pen.ellipse(sx - rr, sy - rr * 0.4, sx + rr, sy + rr * 0.4, (56, 60, 76), outline=False)

    # ---- peepal tree (left, framing the stall) ----
    pen.poly([(-20, 910), (16, 760), (8, 560), (54, 540), (62, 760), (96, 910)], (20, 26, 36), outline=False)
    pen.poly([(26, 640), (86, 520), (96, 540), (40, 690)], (20, 26, 36), outline=False)
    for cx, cy, rx, ry in ((-30, 240, 170, 150), (120, 150, 170, 130), (270, 220, 150, 120),
                           (40, 420, 150, 120), (200, 380, 150, 110), (350, 330, 100, 80),
                           (90, 80, 120, 80), (420, 180, 70, 56)):
        pen.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, TREE, outline=False)
    for cx, cy, rx, ry in ((20, 210, 90, 60), (170, 130, 80, 46), (90, 330, 80, 50), (280, 200, 60, 40),
                           (30, 420, 70, 40), (220, 380, 60, 34)):
        pen.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, TREE_HI, outline=False)

    # ---- telegraph pole + wires ----
    pen.rect(1008, 300, 1024, PLAT_Y + 300, (46, 52, 68), outline=False)
    pen.rect(978, 322, 1054, 334, (46, 52, 68), outline=False)
    pen.rect(982, 352, 1050, 362, (46, 52, 68), outline=False)
    for x1, y1, x2, y2 in ((0, 250, 1008, 330), (0, 280, 1008, 358), (0, 308, 1008, 384)):
        pen.line([(x1, y1), ((x1 + x2) // 2, (y1 + y2) // 2 + 22), (x2, y2)], fill=(28, 38, 64), width=4)

    # ---- lamp post (right) ----
    pen.rect(1036, 470, 1052, 1290, (54, 60, 78), outline=False)
    pen.rect(1038, 470, 1044, 1290, (84, 92, 114), outline=False)
    pen.rect(996, 470, 1040, 484, (54, 60, 78), outline=False)
    pen.poly([(962, 486), (1012, 486), (1022, 506), (952, 506)], (44, 50, 66), outline=False)
    pen.ellipse(966, 500, 1010, 530, (252, 238, 190), outline=False)
    pen.ellipse(978, 508, 998, 522, (255, 252, 232), outline=False)

    # ---- station board ----
    pen.rect(622, 892, 646, 1210, (58, 62, 80), outline=False)
    pen.rect(952, 892, 976, 1210, (58, 62, 80), outline=False)
    pen.rect(626, 892, 636, 1210, (86, 92, 112), outline=False)
    pen.rect(956, 892, 966, 1210, (86, 92, 112), outline=False)
    pen.rrect(598, 760, 1000, 896, r=10, fill=(24, 28, 40), ow=8)
    pen.rrect(610, 772, 988, 884, r=6, fill=(212, 168, 52), ow=5)
    pen.rrect(618, 780, 980, 876, r=4, fill=(224, 182, 62), ow=0, outline=False)
    d = ImageDraw.Draw(img)
    d.text((799 * K, 824 * K), "KAMALPUR", font=_font(64), fill=(22, 26, 40), anchor="mm")
    for rx, ry in ((620, 782), (978, 782), (620, 874), (978, 874)):
        pen.ellipse(rx - 5, ry - 5, rx + 5, ry + 5, (90, 72, 34), outline=False)

    # ---- bench (right) ----
    for x in (690, 812, 934):
        pen.rrect(x, 1330, x + 50, 1500, r=6, fill=(112, 74, 48), ow=6)
        pen.line([(x + 10, 1344), (x + 10, 1486)], fill=(146, 100, 64), width=4)
    pen.rrect(660, 1496, 1012, 1534, r=8, fill=(120, 80, 52), ow=8)
    pen.line([(672, 1508), (1000, 1508)], fill=(156, 108, 68), width=5)
    pen.rrect(672, 1534, 700, 1720, r=6, fill=(88, 58, 40), ow=7)
    pen.rrect(974, 1534, 1002, 1720, r=6, fill=(88, 58, 40), ow=7)
    pen.rrect(660, 1420, 680, 1500, r=6, fill=(96, 64, 44), ow=6)
    pen.rrect(994, 1420, 1014, 1500, r=6, fill=(96, 64, 44), ow=6)

    # ---- chai tapri ----
    # back panel
    pen.rect(70, 900, 520, 1330, PANEL, ow=0, outline=False)
    for x in range(134, 520, 64):
        pen.line([(x, 904), (x, 1326)], fill=PANEL_DK, width=4)
    pen.rect(70, 900, 520, 922, PANEL_DK, ow=0, outline=False)
    pen.line([(70, 922), (520, 922)], fill=BLACK, width=6)
    pen.rect(54, 896, 78, 1334, STALL_DK, ow=6)   # left post of the panel
    pen.rect(516, 896, 540, 1334, STALL_DK, ow=6)
    # upper shelf with glasses + jars
    pen.rect(86, 1090, 506, 1106, STALL_LT, ow=5)
    for i in range(6):
        gx = 104 + i * 26
        pen.rrect(gx, 1050, gx + 18, 1090, r=5, fill=GLASS, ow=4)
    for jx, jc in ((286, (184, 152, 96)), (350, (160, 120, 74)), (418, (190, 158, 100))):
        pen.rrect(jx, 1016, jx + 48, 1090, r=8, fill=jc, ow=5)
        pen.rrect(jx + 8, 1002, jx + 40, 1020, r=4, fill=(96, 70, 44), ow=4)
        pen.rect(jx + 6, 1046, jx + 42, 1070, (226, 214, 188), ow=4)
    # lower shelf with steel plates + kettle silhouette + cups
    pen.rect(86, 1210, 506, 1226, STALL_LT, ow=5)
    for i in range(4):
        pen.ellipse(104, 1196 - i * 8, 186, 1212 - i * 8, (186, 194, 206), ow=4)
    pen.rrect(236, 1150, 306, 1210, r=10, fill=(172, 180, 192), ow=5)
    pen.poly([(306, 1180), (336, 1164), (338, 1176), (308, 1194)], (172, 180, 192), ow=5)
    for i in range(3):
        cx0 = 372 + i * 42
        pen.rrect(cx0, 1172, cx0 + 28, 1210, r=6, fill=(214, 224, 232), ow=4)
        pen.rect(cx0 + 4, 1192, cx0 + 24, 1206, TEA, ow=0, outline=False)
    # wall clock on the panel (2:15)
    ccx, ccy = CLOCK_C
    cr = CLOCK_R
    pen.ellipse(ccx - cr - 10, ccy - cr - 10, ccx + cr + 10, ccy + cr + 10, (84, 58, 36), ow=7)
    pen.ellipse(ccx - cr + 4, ccy - cr + 4, ccx + cr - 4, ccy + cr - 4, (238, 232, 214), ow=5)
    for i in range(12):
        ang = math.radians(i * 30)
        r0 = cr - 18 if i % 3 == 0 else cr - 12
        r1 = cr - 8
        pen.line([(ccx + math.sin(ang) * r0, ccy - math.cos(ang) * r0),
                  (ccx + math.sin(ang) * r1, ccy - math.cos(ang) * r1)], width=6 if i % 3 == 0 else 3)
    # hour hand at 2:15 (67.5 deg), minute hand at 3 (90 deg)
    ah = math.radians(67.5)
    pen.line([(ccx, ccy), (ccx + math.sin(ah) * 26, ccy - math.cos(ah) * 26)], width=8)
    pen.line([(ccx, ccy), (ccx + 40, ccy)], width=6)
    pen.ellipse(ccx - 7, ccy - 7, ccx + 7, ccy + 7, (150, 110, 54), ow=4)

    # "CHAI" sign under the roof
    pen.rrect(168, 650, 434, 746, r=8, fill=(150, 44, 40), ow=8)
    pen.rrect(178, 660, 424, 736, r=5, fill=(166, 52, 46), ow=4)
    d.text((301 * K, 696 * K), "CHAI", font=_font(56), fill=CREAM, anchor="mm")
    # hanging cord + bulb
    pen.line([(300, 632), (300, 774)], fill=(20, 18, 22), width=6)
    pen.rrect(288, 760, 312, 780, r=5, fill=(64, 60, 68), ow=4)
    pen.ellipse(284, 772, 316, 812, (252, 224, 148), ow=6)
    pen.ellipse(292, 778, 304, 792, (255, 248, 216), outline=False)

    # roof (corrugated tin)
    pen.poly([(-10, 600), (606, 552), (654, 640), (-10, 698)], TIN, ow=9)
    for i in range(16):
        x0 = i * 42
        pen.line([(x0, 606 - i * 1.8), (x0 + 28, 664 - i * 1.8)], fill=TIN_DK, width=5)
    pen.poly([(90, 640), (190, 632), (210, 664), (110, 672)], TIN_RUST, ow=0, outline=False)
    pen.poly([(420, 602), (500, 596), (520, 620), (440, 630)], TIN_RUST, ow=0, outline=False)
    pen.line([(-10, 690), (648, 634)], fill=(40, 32, 34), width=12)
    pen.line([(-10, 604), (602, 556)], fill=(110, 118, 138), width=6)
    # bamboo posts
    for px, y1 in ((26, 640), (566, 600)):
        pen.rect(px - 9, y1, px + 9, 1334, STALL_WOOD, ow=7)
        pen.line([(px - 3, y1 + 12), (px - 3, 1320)], fill=STALL_LT, width=4)
        pen.line([(px, y1 + 150), (px, y1 + 390)], fill=STALL_DK, width=4)

    # counter
    pen.poly([(-10, 1300), (600, 1300), (622, 1344), (-10, 1344)], STALL_LT, ow=8)
    pen.line([(0, 1312), (604, 1312)], fill=(182, 132, 82), width=5)
    pen.rect(0, 1344, 610, COUNTER_BOT, STALL_WOOD, ow=8)
    for x in range(70, 600, 78):
        pen.line([(x, 1352), (x, 1608)], fill=STALL_DK, width=4)
    pen.line([(10, 1372), (606, 1372)], fill=STALL_LT, width=5)
    pen.rect(0, 1598, 610, 1620, STALL_DK, ow=0, outline=False)
    pen.line([(0, 1598), (610, 1598)], fill=BLACK, width=6)
    # jar of biscuits + matchbox on the counter (left side)
    pen.rrect(40, 1222, 112, 1302, r=10, fill=(198, 210, 220), ow=6)
    for bx, by in ((58, 1272), (82, 1278), (70, 1252), (92, 1254), (54, 1250)):
        pen.ellipse(bx - 10, by - 10, bx + 10, by + 10, (196, 152, 88), ow=4)
    pen.rrect(46, 1210, 106, 1230, r=5, fill=(150, 60, 44), ow=5)
    pen.rrect(126, 1280, 172, 1302, r=4, fill=(88, 108, 140), ow=4)
    pen.rect(132, 1284, 166, 1290, (226, 210, 160), ow=0, outline=False)
    # under-counter shadow strip / puddle near the bench
    pen.ellipse(760, 1760, 980, 1806, (52, 58, 76), outline=False)
    pen.ellipse(800, 1770, 920, 1790, (86, 98, 122), outline=False)

    del rng
    return img


# ---------------------------------------------------------------------------
# Home room (one cot, one lantern)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def home_bg() -> Image.Image:
    img = Image.new("RGB", (W * K, H * K), (40, 32, 28))
    pen = Pen(img, k=float(K))
    rng = random.Random(91)

    # plaster wall
    pen.rect(0, 0, W, 1560, (62, 50, 42), outline=False)
    for cx, cy, rx, ry in ((240, 720, 190, 120), (820, 880, 220, 140), (560, 420, 240, 100), (120, 1500, 180, 80)):
        pen.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, (54, 44, 38), outline=False)
    # cracks
    pen.line([(620, 0), (636, 140), (610, 260), (640, 400)], fill=(40, 32, 28), width=5)
    pen.line([(610, 260), (560, 330)], fill=(40, 32, 28), width=4)
    pen.line([(990, 480), (960, 620), (990, 760)], fill=(40, 32, 28), width=4)
    # floor
    pen.rect(0, 1560, W, H, (46, 36, 30), outline=False)
    pen.line([(0, 1560), (W, 1560)], fill=(26, 20, 18), width=8)
    for y in range(1640, H, 84):
        pen.line([(0, y), (W, y)], fill=(34, 26, 22), width=4)

    # window (night outside, a far lamp glow)
    wx0, wy0, wx1, wy1 = 70, 250, 290, 500
    pen.rect(wx0 - 18, wy0 - 18, wx1 + 18, wy1 + 18, (92, 62, 40), ow=8)
    pen.rect(wx0, wy0, wx1, wy1, (14, 20, 48), ow=6)
    pen.ellipse(190, 400, 250, 460, (42, 52, 86), outline=False)
    pen.ellipse(206, 416, 234, 444, (240, 226, 180), outline=False)
    pen.line([((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], width=8)
    pen.line([(wx0, wy0 + 124), (wx1, wy0 + 124)], width=8)
    pen.rect(wx0 - 30, wy1 + 14, wx1 + 30, wy1 + 42, (122, 84, 54), ow=7)

    # calendar on the wall
    pen.rrect(762, 210, 902, 420, r=6, fill=(158, 40, 36), ow=7)
    pen.rect(770, 268, 894, 412, (222, 214, 196), ow=4)
    for r in range(4):
        for c in range(5):
            pen.ellipse(788 + c * 22 - 5, 292 + r * 28 - 5, 788 + c * 22 + 5, 292 + r * 28 + 5, (70, 62, 56), outline=False)
    pen.ellipse(810 - 8, 318 - 8, 810 + 8, 318 + 8, (180, 50, 44), outline=False)

    # wall shelf with bottles (right)
    pen.rrect(660, 600, 940, 618, r=4, fill=(112, 74, 48), ow=6)
    for bx, bh, col in ((700, 70, (128, 88, 52)), (760, 92, (96, 110, 84)), (820, 60, (150, 104, 56)), (884, 80, (110, 76, 50))):
        pen.rrect(bx, 600 - bh, bx + 34, 600, r=8, fill=col, ow=5)
        pen.rrect(bx + 9, 600 - bh - 14, bx + 25, 600 - bh + 4, r=4, fill=(214, 208, 190), ow=4)
        pen.rect(bx + 4, 600 - bh + 26, bx + 30, 600 - bh + 48, (222, 214, 192), ow=4)

    # low stool with an empty medicine bottle (left of the cot)
    pen.rrect(78, 1338, 176, 1354, r=5, fill=(116, 78, 50), ow=6)
    pen.rect(86, 1354, 102, 1480, (92, 60, 40), ow=6)
    pen.rect(152, 1354, 168, 1480, (92, 60, 40), ow=6)

    # charpai (cot): woven bed + wooden frame
    pen.poly([(160, 1318), (940, 1318), (984, 1432), (116, 1432)], (152, 126, 88), ow=9)
    for i in range(1, 15):
        x0 = 160 + i * 52
        pen.line([(x0, 1322), (x0 - 14 + i * 3, 1428)], fill=(120, 96, 64), width=4)
        pen.line([(x0, 1322), (x0 + 18 - i * 2, 1428)], fill=(120, 96, 64), width=4)
    pen.rect(116, 1432, 984, 1474, (100, 66, 42), ow=8)
    pen.line([(128, 1444), (972, 1444)], fill=(146, 100, 62), width=5)
    for lx in (150, 916):
        pen.rect(lx, 1474, lx + 38, 1620, (88, 58, 38), ow=7)
    # folded blanket at the foot of the cot
    pen.rrect(820, 1286, 950, 1344, r=14, fill=(112, 62, 60), ow=6)
    pen.line([(834, 1304), (938, 1304)], fill=(80, 44, 44), width=4)

    # stool for the lantern (right foreground)
    pen.rrect(870, 1400, 1002, 1420, r=6, fill=(116, 78, 50), ow=6)
    pen.rect(882, 1420, 900, 1540, (92, 60, 40), ow=6)
    pen.rect(972, 1420, 990, 1540, (92, 60, 40), ow=6)

    del rng
    return img


@lru_cache(maxsize=None)
def _hd(bg_key: str) -> Image.Image:
    return station_bg() if bg_key == "station" else home_bg()


def restore_counter(frame: Image.Image, view: View) -> Image.Image:
    """Re-paste the counter front from the locked background (hides whoever stands behind it)."""
    bg = station_bg()
    m = float(K)
    fx0, fy0 = view.pt(0.0, 1296.0)
    fx1, fy1 = view.pt(614.0, 1622.0)
    ix0, iy0 = max(0, int(round(fx0))), max(0, int(round(fy0)))
    ix1, iy1 = min(RW, int(round(fx1))), min(RH, int(round(fy1)))
    if ix1 <= ix0 or iy1 <= iy0:
        return frame
    wx_a = view.x + ix0 * view.w / RW
    wy_a = view.y + iy0 * view.h / RH
    wx_b = view.x + ix1 * view.w / RW
    wy_b = view.y + iy1 * view.h / RH
    crop = bg.crop((int(round(wx_a * m)), int(round(wy_a * m)), int(round(wx_b * m)), int(round(wy_b * m))))
    crop = crop.resize((ix1 - ix0, iy1 - iy0), Image.LANCZOS)
    frame.paste(crop, (ix0, iy0))
    return frame


def bg_crop(bg_key: str, view: View) -> Image.Image:
    bg = _hd(bg_key)
    m = float(K)
    x0, y0 = int(round(view.x * m)), int(round(view.y * m))
    x1, y1 = int(round((view.x + view.w) * m)), int(round((view.y + view.h) * m))
    x0, y0 = max(0, min(bg.width - 2, x0)), max(0, min(bg.height - 2, y0))
    x1, y1 = max(x0 + 2, min(bg.width, x1)), max(y0 + 2, min(bg.height, y1))
    im = bg.crop((x0, y0, x1, y1)).resize((RW, RH), Image.LANCZOS)
    if bg_key == "home":
        im = ImageEnhance.Brightness(im).enhance(1.22)
    return im


# ---------------------------------------------------------------------------
# Munna
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def munna_sprite(expr: str = "neutral") -> Image.Image:
    S = 2.5
    img = Image.new("RGBA", (int(300 * S), int(640 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    # legs + worn canvas shoes
    p.rect(112, 468, 138, 556, M_SKIN, ow=6)
    p.rect(162, 468, 188, 556, M_SKIN, ow=6)
    p.ellipse(94, 550, 148, 592, M_SHOE, ow=6)
    p.ellipse(152, 550, 206, 592, M_SHOE, ow=6)
    p.line([(102, 582), (140, 582)], fill=(124, 92, 70), width=4)
    p.line([(160, 582), (198, 582)], fill=(124, 92, 70), width=4)
    # shorts
    p.rrect(100, 384, 200, 500, r=18, fill=M_SHORTS, ow=8)
    p.line([(150, 402), (150, 494)], fill=(36, 46, 76), width=5)
    p.line([(110, 486), (190, 486)], fill=(36, 46, 76), width=5)
    # arms (short sleeves + bare forearms)
    p.limb([(100, 280), (80, 352)], M_SHIRT, width=30, ow=7)
    p.limb([(80, 348), (78, 424)], M_SKIN, width=22, ow=6)
    p.ellipse(64, 414, 96, 448, M_SKIN, ow=6)
    p.limb([(200, 280), (220, 352)], M_SHIRT, width=30, ow=7)
    p.limb([(220, 348), (222, 424)], M_SKIN, width=22, ow=6)
    p.ellipse(206, 414, 238, 448, M_SKIN, ow=6)
    p.line([(210, 410), (234, 406)], fill=M_RED, width=7)   # mauli thread
    # torso
    p.rrect(92, 248, 208, 406, r=26, fill=M_SHIRT, ow=8)
    for yy in (300, 342, 384):
        p.line([(104, yy), (196, yy)], fill=M_SHIRT_SH, width=5)
    p.poly([(126, 248), (150, 276), (174, 248)], (242, 208, 124), ow=5)
    # neck + ears + head
    p.rect(138, 224, 162, 260, M_SKIN, ow=5)
    p.ellipse(74, 138, 100, 176, M_SKIN, ow=6)
    p.ellipse(200, 138, 226, 176, M_SKIN, ow=6)
    p.ellipse(88, 70, 212, 236, M_SKIN, ow=8)
    # messy hair
    p.rrect(82, 42, 218, 122, r=46, fill=M_HAIR, ow=8)
    p.poly([(92, 116), (118, 78), (130, 120)], M_HAIR, ow=6)
    p.poly([(138, 116), (160, 72), (172, 118)], M_HAIR, ow=6)
    p.poly([(180, 116), (204, 86), (206, 126)], M_HAIR, ow=6)
    p.poly([(118, 52), (140, 24), (156, 50)], M_HAIR, ow=6)
    p.poly([(166, 50), (190, 28), (198, 58)], M_HAIR, ow=6)
    p.poly([(96, 60), (72, 42), (86, 80)], M_HAIR, ow=6)
    # cheeks
    p.ellipse(104, 176, 128, 194, (180, 114, 82), outline=False)
    p.ellipse(172, 176, 196, 194, (180, 114, 82), outline=False)
    # eyes
    for ex in (128, 172):
        if expr == "scared":
            p.ellipse(ex - 19, 130, ex + 19, 170, (244, 240, 230), ow=5)
            p.ellipse(ex - 7, 142, ex + 7, 158, M_HAIR, outline=False)
            p.ellipse(ex - 5, 144, ex - 1, 148, (240, 244, 250), outline=False)
        else:
            p.ellipse(ex - 17, 134, ex + 17, 168, (244, 240, 230), ow=5)
            p.ellipse(ex - 8, 143, ex + 8, 161, M_HAIR, outline=False)
            p.ellipse(ex - 6, 145, ex - 2, 149, (240, 244, 250), outline=False)
    # brows
    if expr in ("scared", "worried", "open"):
        p.line([(108, 126), (140, 118)], width=5)
        p.line([(160, 118), (192, 126)], width=5)
    else:
        p.line([(110, 122), (142, 124)], width=5)
        p.line([(158, 124), (190, 122)], width=5)
    p.line([(150, 166), (146, 178)], fill=M_SH, width=4)
    # mouth
    if expr == "scared":
        p.ellipse(138, 196, 164, 220, (64, 28, 30), ow=5)
    elif expr == "open":
        p.ellipse(132, 194, 170, 226, (64, 28, 30), ow=5)
        p.rrect(144, 216, 160, 224, r=4, fill=(196, 120, 110), ow=3)
    elif expr == "worried":
        p.line([(138, 208), (150, 204), (164, 208)], width=5)
    else:
        p.arc(136, 192, 166, 214, 20, 160, width=5)
    return img


def paste_munna(frame, view, cx, feet, H, expr="neutral", alpha=1.0, flip=False, rot=0.0):
    if rot:
        paste_sprite_rot(frame, munna_sprite(expr), view, cx, feet, H, angle=rot, alpha=alpha,
                         flip=flip, anchor_y=0.925)
    else:
        paste_sprite(frame, munna_sprite(expr), view, cx, feet, H, alpha=alpha, flip=flip, anchor_y=0.925)


def munna_pt(cx, feet, H, lx, ly):
    """Munna sprite local point (300x640 canvas, feet at y=592) -> world."""
    return (cx + (lx - 150.0) * H / 640.0, feet + (ly - 592.0) * H / 640.0)


# ---------------------------------------------------------------------------
# Papa
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def papa_sprite(expr: str = "neutral") -> Image.Image:
    S = 2.2
    img = Image.new("RGBA", (int(380 * S), int(1000 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    # sandals + feet
    p.ellipse(122, 940, 190, 982, (96, 64, 42), ow=6)
    p.ellipse(190, 940, 258, 982, (96, 64, 42), ow=6)
    p.line([(132, 972), (180, 972)], fill=(64, 42, 28), width=5)
    p.line([(200, 972), (248, 972)], fill=(64, 42, 28), width=5)
    # lungi
    p.rrect(128, 690, 252, 950, r=16, fill=P_LUNGI, ow=8)
    p.line([(190, 726), (190, 940)], fill=(62, 68, 86), width=5)
    p.line([(140, 880), (180, 880)], fill=(62, 68, 86), width=4)
    p.line([(200, 880), (240, 880)], fill=(62, 68, 86), width=4)
    # arms
    p.limb([(122, 304), (92, 430), (90, 560)], P_KURTA, width=34, ow=8)
    p.limb([(92, 548), (92, 610)], P_SKIN, width=24, ow=7)
    p.ellipse(72, 598, 112, 642, P_SKIN, ow=6)
    p.limb([(258, 304), (288, 430), (290, 560)], P_KURTA, width=34, ow=8)
    p.limb([(288, 548), (288, 610)], P_SKIN, width=24, ow=7)
    p.ellipse(268, 598, 308, 642, P_SKIN, ow=6)
    # kurta
    p.poly([(118, 268), (262, 268), (276, 430), (288, 716), (190, 742), (92, 716), (104, 430)], P_KURTA, ow=8)
    p.line([(190, 304), (190, 728)], fill=P_KURTA_SH, width=5)
    p.line([(128, 600), (118, 712)], fill=P_KURTA_SH, width=4)
    p.line([(252, 600), (262, 712)], fill=P_KURTA_SH, width=4)
    p.line([(100, 660), (280, 660)], fill=P_KURTA_SH, width=4)
    # gamcha on his right shoulder (viewer's left)
    p.poly([(104, 262), (150, 272), (140, 470), (106, 524), (86, 444)], P_GAMCHA, ow=7)
    for i in range(4):
        p.line([(98, 320 + i * 44), (142, 332 + i * 44)], fill=P_GAMCHA_DK, width=4)
    # neck + collar
    p.rect(168, 228, 212, 280, P_SKIN, ow=5)
    p.poly([(148, 262), (190, 308), (232, 262), (212, 256), (190, 284), (168, 256)], (232, 224, 206), ow=5)
    # ears + head
    p.ellipse(84, 148, 114, 190, P_SKIN, ow=6)
    p.ellipse(250, 148, 280, 190, P_SKIN, ow=6)
    p.ellipse(98, 74, 266, 264, P_SKIN, ow=8)
    # hair with grey flecks
    p.rrect(92, 46, 272, 132, r=48, fill=P_HAIR, ow=8)
    p.line([(122, 70), (160, 62)], fill=P_GREY, width=5)
    p.line([(196, 62), (242, 72)], fill=P_GREY, width=5)
    p.line([(152, 122), (214, 122)], fill=P_SH, width=4)
    # eyes
    for ex in (150, 214):
        if expr == "fear":
            p.ellipse(ex - 20, 140, ex + 20, 176, (244, 238, 226), ow=5)
            p.ellipse(ex - 8, 150, ex + 8, 166, P_HAIR, outline=False)
        elif expr == "cry":
            p.arc(ex - 18, 148, ex + 18, 172, 195, 345, width=6)
        else:
            p.ellipse(ex - 17, 142, ex + 17, 172, (244, 238, 226), ow=5)
            p.ellipse(ex - 7, 150, ex + 7, 164, P_HAIR, outline=False)
            p.ellipse(ex - 5, 152, ex - 1, 156, (240, 244, 250), outline=False)
        p.line([(ex - 20, 134), (ex + 20, 134)], fill=P_SH, width=4)
    # brows
    if expr in ("fear", "cry"):
        p.line([(126, 128), (166, 118)], width=6)
        p.line([(198, 118), (238, 128)], width=6)
    elif expr == "soft":
        p.line([(128, 124), (166, 126)], width=5)
        p.line([(198, 126), (236, 124)], width=5)
    else:
        p.line([(128, 124), (166, 128)], width=6)
        p.line([(198, 128), (236, 124)], width=6)
    p.line([(190, 170), (184, 192)], fill=P_SH, width=5)
    # mouth
    if expr == "fear":
        p.ellipse(170, 220, 212, 250, (58, 26, 28), ow=5)
    elif expr == "cry":
        p.ellipse(170, 222, 212, 250, (58, 26, 28), ow=5)
    elif expr == "soft":
        p.arc(170, 222, 212, 246, 20, 160, width=6)
    else:
        p.line([(174, 236), (206, 236)], width=5)
    # moustache over the mouth
    p.poly([(148, 208), (190, 192), (232, 208), (228, 228), (190, 214), (152, 228)], P_HAIR, ow=6)
    # tears
    if expr == "cry":
        p.line([(134, 176), (128, 250)], fill=TEAR, width=6)
        p.line([(230, 176), (236, 250)], fill=TEAR, width=6)
        p.ellipse(121, 248, 135, 268, TEAR, ow=3)
        p.ellipse(229, 248, 243, 268, TEAR, ow=3)
    return img


def paste_papa(frame, view, cx, feet, H, expr="neutral", alpha=1.0, flip=False, rot=0.0):
    if rot:
        paste_sprite_rot(frame, papa_sprite(expr), view, cx, feet, H, angle=rot, alpha=alpha,
                         flip=flip, anchor_y=0.98)
    else:
        paste_sprite(frame, papa_sprite(expr), view, cx, feet, H, alpha=alpha, flip=flip, anchor_y=0.98)


def papa_pt(cx, feet, H, lx, ly):
    """Papa sprite local point (380x1000 canvas, feet at y=980) -> world."""
    return (cx + (lx - 190.0) * H / 1000.0, feet + (ly - 980.0) * H / 1000.0)


@lru_cache(maxsize=None)
def papa_sick_sprite() -> Image.Image:
    """Papa lying on the cot (head left, blanket up to the chest). Canvas 640x340."""
    S = 2.4
    img = Image.new("RGBA", (int(640 * S), int(340 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    # pillow
    p.rrect(14, 92, 206, 252, r=42, fill=(206, 198, 180), ow=7)
    p.line([(40, 120), (150, 112)], fill=(176, 168, 150), width=4)
    # blanket over the body
    p.poly([(236, 118), (588, 96), (628, 196), (612, 288), (240, 302), (208, 232)], (116, 64, 62), ow=8)
    p.ellipse(556, 114, 632, 214, (116, 64, 62), ow=7)   # feet hump
    for i in range(4):
        xx = 300 + i * 78
        p.line([(xx, 132), (xx - 16, 286)], fill=(88, 48, 50), width=5)
    p.line([(246, 150), (596, 130)], fill=(150, 90, 80), width=5)
    p.line([(234, 262), (606, 250)], fill=(88, 48, 50), width=5)
    # forearm + hand resting on the blanket
    p.limb([(300, 300), (350, 262)], P_KURTA, width=42, ow=7)
    p.ellipse(336, 226, 398, 276, P_SKIN, ow=6)
    p.line([(350, 250), (386, 244)], fill=P_SH, width=4)
    # head
    p.ellipse(134, 104, 264, 238, P_SKIN, ow=8)
    p.rrect(130, 84, 266, 138, r=34, fill=P_HAIR, ow=7)
    p.ellipse(250, 160, 276, 198, P_SKIN, ow=6)
    # tired brows + closed eyes
    p.line([(154, 150), (188, 144)], width=5)
    p.line([(210, 144), (244, 152)], width=5)
    p.arc(160, 154, 190, 176, 195, 345, width=5)
    p.arc(208, 156, 238, 178, 195, 345, width=5)
    p.line([(172, 170), (178, 182)], fill=P_SH, width=4)
    # wet cloth folded on the forehead
    p.rrect(146, 106, 262, 142, r=14, fill=(232, 234, 230), ow=5)
    p.line([(170, 116), (238, 116)], fill=(196, 202, 204), width=4)
    # moustache + panting mouth
    p.ellipse(182, 214, 212, 236, (58, 26, 28), ow=5)
    p.poly([(166, 196), (200, 184), (236, 196), (230, 212), (200, 202), (172, 212)], P_HAIR, ow=5)
    # sweat drop
    p.ellipse(256, 184, 266, 200, TEAR, ow=3)
    return img


# ---------------------------------------------------------------------------
# The woman in the white saree
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def woman_sprite(mode: str = "stand", mood: str = "hollow") -> Image.Image:
    S = 2.2
    if mode == "close":
        cw, chh = 480, 520
        img = Image.new("RGBA", (int(cw * S), int(chh * S)), (0, 0, 0, 0))
        p = Pen(img, k=S)
        # hair mass behind
        p.rrect(56, 36, 424, 520, r=150, fill=W_HAIR, ow=9)
        # shoulders / saree
        p.poly([(36, 520), (78, 424), (160, 384), (320, 384), (402, 424), (444, 520)], W_SAREE, ow=9)
        p.line([(122, 410), (98, 520)], fill=W_SAREE_SH, width=6)
        p.line([(358, 410), (382, 520)], fill=W_SAREE_SH, width=6)
        p.line([(240, 404), (240, 520)], fill=W_SAREE_SH, width=6)
        p.poly([(150, 390), (330, 390), (350, 430), (130, 430)], W_SAREE_HI, ow=6)
        # neck
        p.rect(214, 332, 270, 410, W_SKIN, ow=7)
        p.ellipse(218, 360, 266, 396, W_SH, outline=False)
        # face
        p.ellipse(132, 96, 348, 376, W_SKIN, ow=9)
        p.ellipse(160, 270, 186, 318, W_SH, outline=False)
        p.ellipse(306, 270, 332, 318, W_SH, outline=False)
        # hair cap + long lock over the left of the face
        p.rrect(118, 58, 362, 196, r=84, fill=W_HAIR, ow=8)
        p.poly([(124, 150), (196, 138), (214, 330), (186, 440), (130, 392), (108, 250)], W_HAIR, ow=8)
        p.poly([(352, 176), (374, 176), (390, 360), (364, 348)], W_HAIR, ow=4)
        p.line([(140, 150), (150, 320)], fill=W_HAIR_HI, width=5)
        p.line([(176, 112), (186, 170)], fill=W_HAIR_HI, width=4)
        # eyes + mouth by mood
        if mood == "smile":
            p.arc(262, 196, 320, 240, 200, 340, fill=W_EYE, width=8)
            p.arc(190, 198, 234, 238, 200, 340, fill=W_EYE, width=7)
            p.line([(262, 262), (312, 256)], fill=(198, 162, 164), width=8)
            p.arc(238, 288, 320, 348, 25, 155, fill=(52, 44, 70), width=8)
            p.line([(296, 246), (288, 330)], fill=TEAR, width=6)
            p.ellipse(280, 326, 296, 348, TEAR, ow=3)
        elif mood == "tears":
            p.ellipse(262, 196, 320, 242, W_EYE, ow=5)
            p.ellipse(198, 200, 236, 240, W_EYE, ow=5)
            p.ellipse(280, 208, 300, 228, W_GLINT, outline=False)
            p.ellipse(206, 210, 222, 226, W_GLINT, outline=False)
            p.line([(256, 184), (322, 172)], width=6)
            p.line([(190, 190), (236, 184)], width=6)
            p.ellipse(258, 308, 304, 334, (44, 34, 52), ow=5)
            p.line([(296, 246), (288, 344)], fill=TEAR, width=7)
            p.line([(214, 242), (206, 330)], fill=TEAR, width=6)
            p.ellipse(280, 340, 298, 364, TEAR, ow=3)
        elif mood == "ask":
            p.ellipse(262, 194, 322, 240, W_EYE, ow=5)
            p.ellipse(198, 198, 236, 240, W_EYE, ow=5)
            p.ellipse(281, 206, 303, 228, W_GLINT, outline=False)
            p.ellipse(206, 208, 224, 226, W_GLINT, outline=False)
            p.line([(258, 180), (322, 178)], width=5)
            p.line([(190, 186), (236, 182)], width=5)
            p.ellipse(256, 302, 306, 330, (40, 28, 44), ow=5)
        else:
            p.ellipse(260, 194, 322, 242, W_EYE, ow=5)
            p.ellipse(196, 198, 238, 242, W_EYE, ow=5)
            p.ellipse(282, 210, 298, 226, W_GLINT, outline=False)
            p.ellipse(208, 212, 220, 224, W_GLINT, outline=False)
            p.line([(258, 180), (322, 178)], width=6)
            p.line([(190, 186), (236, 182)], width=6)
            p.line([(260, 312), (304, 312)], fill=(40, 30, 46), width=7)
        p.line([(244, 244), (238, 268)], fill=W_SH, width=5)
        return img

    if mode == "sit_back":
        img = Image.new("RGBA", (int(380 * S), int(620 * S)), (0, 0, 0, 0))
        p = Pen(img, k=S)
        p.poly([(92, 196), (288, 196), (342, 470), (352, 600), (28, 600), (38, 470)], W_SAREE, ow=9)
        p.line([(124, 260), (72, 592)], fill=W_SAREE_SH, width=6)
        p.line([(256, 260), (308, 592)], fill=W_SAREE_SH, width=6)
        p.line([(190, 372), (190, 592)], fill=W_SAREE_SH, width=6)
        p.poly([(104, 196), (276, 196), (290, 244), (90, 244)], W_SAREE_HI, ow=6)
        p.ellipse(116, 34, 264, 196, W_HAIR, ow=9)
        p.rrect(122, 110, 258, 440, r=56, fill=W_HAIR, ow=8)
        p.line([(158, 150), (148, 420)], fill=W_HAIR_HI, width=5)
        p.line([(224, 150), (236, 420)], fill=W_HAIR_HI, width=5)
        return img

    if mode == "back":
        img = Image.new("RGBA", (int(380 * S), int(960 * S)), (0, 0, 0, 0))
        p = Pen(img, k=S)
        p.ellipse(118, 908, 176, 944, W_SKIN, ow=6)
        p.ellipse(204, 908, 262, 944, W_SKIN, ow=6)
        p.poly([(112, 256), (268, 256), (320, 560), (322, 900), (288, 930), (244, 910), (200, 932),
                (156, 910), (112, 930), (66, 900), (68, 560)], W_SAREE, ow=9)
        p.line([(132, 300), (104, 892)], fill=W_SAREE_SH, width=6)
        p.line([(250, 300), (276, 892)], fill=W_SAREE_SH, width=6)
        p.line([(190, 420), (190, 916)], fill=W_SAREE_SH, width=6)
        p.line([(70, 896), (112, 920), (156, 902), (200, 922), (244, 902), (288, 920), (320, 894)],
               fill=W_BORDER, width=7)
        p.limb([(114, 292), (84, 456), (84, 590)], W_SAREE, width=30, ow=8)
        p.limb([(266, 292), (296, 456), (296, 590)], W_SAREE, width=30, ow=8)
        p.ellipse(68, 584, 102, 624, W_SKIN, ow=6)
        p.ellipse(278, 584, 312, 624, W_SKIN, ow=6)
        p.ellipse(118, 46, 262, 208, W_HAIR, ow=9)
        p.rrect(112, 108, 268, 700, r=78, fill=W_HAIR, ow=9)
        p.line([(152, 160), (136, 670)], fill=W_HAIR_HI, width=5)
        p.line([(228, 160), (248, 670)], fill=W_HAIR_HI, width=5)
        p.line([(190, 170), (190, 690)], fill=(26, 30, 52), width=5)
        return img

    # ---- standing, facing the viewer ----
    img = Image.new("RGBA", (int(380 * S), int(960 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    # long hair mass behind the body
    p.rrect(104, 40, 276, 680, r=112, fill=W_HAIR, ow=9)
    # bare feet
    p.ellipse(118, 906, 178, 944, W_SKIN, ow=6)
    p.ellipse(202, 906, 262, 944, W_SKIN, ow=6)
    # saree skirt
    p.poly([(122, 400), (258, 400), (292, 600), (316, 900), (292, 928), (250, 908), (210, 930),
            (168, 908), (128, 930), (88, 924), (66, 900), (96, 600)], W_SAREE, ow=9)
    p.line([(150, 420), (112, 898)], fill=W_SAREE_SH, width=5)
    p.line([(190, 420), (176, 912)], fill=W_SAREE_SH, width=5)
    p.line([(226, 420), (250, 902)], fill=W_SAREE_SH, width=5)
    p.line([(70, 894), (94, 916), (128, 920), (168, 900), (210, 920), (250, 900), (292, 918), (312, 892)],
           fill=W_BORDER, width=7)
    # arms + long hands
    p.limb([(116, 300), (88, 460), (86, 586)], W_SKIN, width=24, ow=7)
    p.limb([(262, 300), (292, 460), (294, 586)], W_SKIN, width=24, ow=7)
    for hx, hy in ((86, 596), (294, 596)):
        p.ellipse(hx - 18, hy - 16, hx + 18, hy + 22, W_SKIN, ow=6)
        for i in range(4):
            fx = hx - 16 + i * 10
            p.rrect(fx, hy + 6, fx + 8, hy + 62 - abs(i - 1.5) * 8, r=4, fill=W_SKIN, ow=4)
    # torso + pallu
    p.rrect(120, 250, 260, 462, r=30, fill=W_SAREE, ow=8)
    p.poly([(160, 250), (250, 250), (286, 336), (282, 500), (240, 470), (212, 360), (148, 300)], W_SAREE, ow=8)
    p.line([(214, 300), (238, 470)], fill=W_SAREE_SH, width=5)
    p.poly([(128, 252), (252, 252), (258, 292), (124, 292)], W_SAREE_HI, ow=6)
    # head
    p.ellipse(128, 72, 252, 224, W_SKIN, ow=8)
    p.rrect(118, 40, 262, 142, r=52, fill=W_HAIR, ow=8)
    p.poly([(124, 120), (178, 112), (194, 306), (170, 392), (126, 340), (110, 210)], W_HAIR, ow=8)
    p.poly([(242, 112), (262, 112), (282, 372), (254, 360)], W_HAIR, ow=4)
    p.line([(134, 130), (144, 300)], fill=W_HAIR_HI, width=5)
    # visible eye + mouth by mood
    if mood == "smile":
        p.arc(204, 166, 240, 196, 200, 340, fill=W_EYE, width=6)
        p.arc(170, 190, 210, 212, 20, 160, fill=(52, 44, 70), width=6)
        p.ellipse(164, 176, 178, 190, (206, 162, 164), outline=False)
    elif mood == "tears":
        p.ellipse(204, 154, 236, 186, W_EYE, ow=4)
        p.ellipse(214, 162, 222, 172, W_GLINT, outline=False)
        p.line([(212, 190), (200, 232)], fill=TEAR, width=5)
        p.ellipse(195, 230, 205, 242, TEAR, ow=2)
        p.ellipse(174, 196, 198, 214, (44, 34, 52), ow=4)
    else:
        p.ellipse(204, 154, 236, 186, W_EYE, ow=4)
        p.ellipse(214, 162, 222, 172, W_GLINT, outline=False)
        p.line([(172, 198), (200, 198)], fill=(40, 30, 46), width=5)
    p.line([(186, 178), (182, 190)], fill=W_SH, width=4)
    return img


def paste_woman(frame, view, cx, feet, H, mode="stand", mood="hollow", alpha=1.0, flip=False,
                rot=0.0, tint=None):
    spr = woman_sprite(mode, mood)
    if rot:
        paste_sprite_rot(frame, spr, view, cx, feet, H, angle=rot, alpha=alpha, flip=flip,
                         anchor_y=0.979, tint=tint)
    else:
        paste_sprite(frame, spr, view, cx, feet, H, alpha=alpha, flip=flip, anchor_y=0.979, tint=tint)


def woman_pt(cx, feet, H, lx, ly, mode="stand"):
    """Woman sprite local point -> world (380x960 canvas, feet at y=940)."""
    return (cx + (lx - 190.0) * H / 960.0, feet + (ly - 940.0) * H / 960.0)


# ---------------------------------------------------------------------------
# Props: photo, glasses, kettle, coin, bottle, lantern, train
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def photo_sprite() -> Image.Image:
    """Old sepia photo: the woman (younger, smiling) and little Papa. Canvas 520x640."""
    cw, chh = 520, 640
    S = 2.0
    img = Image.new("RGBA", (int(cw * S), int(chh * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    p.rect(0, 0, cw, chh, (238, 230, 212), ow=6)
    p.rect(26, 26, cw - 26, chh - 26, (126, 130, 132), ow=5)
    # background: sky + platform + board
    p.rect(28, 28, cw - 28, 330, (118, 134, 156), outline=False)
    p.rect(28, 330, cw - 28, chh - 28, (116, 108, 92), outline=False)
    p.rrect(300, 52, 472, 108, r=6, fill=(206, 184, 118), ow=6)
    for i in range(4):
        p.line([(320 + i * 40, 70), (320 + i * 40, 92)], fill=(40, 40, 48), width=6)
    # bench
    p.rect(270, 476, 488, 504, (104, 76, 52), ow=6)
    p.rect(284, 504, 302, 590, (84, 60, 42), ow=5)
    p.rect(456, 504, 474, 590, (84, 60, 42), ow=5)
    # ---- mother (seated, right) ----
    p.poly([(302, 300), (398, 284), (462, 366), (486, 584), (262, 584), (268, 430)], (232, 228, 214), ow=7)
    p.line([(340, 320), (300, 570)], fill=(176, 170, 154), width=5)
    p.line([(398, 300), (440, 574)], fill=(176, 170, 154), width=5)
    p.line([(268, 566), (484, 566)], fill=(150, 120, 90), width=8)
    p.poly([(340, 288), (404, 286), (438, 360), (420, 470), (384, 430), (368, 350), (332, 318)],
           (240, 236, 222), ow=6)
    # arm around the boy
    p.limb([(316, 322), (254, 398), (236, 420)], (232, 228, 214), width=24, ow=6)
    p.ellipse(212, 404, 248, 436, (170, 134, 108), ow=5)
    # head
    p.ellipse(348, 190, 446, 300, (184, 148, 122), ow=7)
    p.ellipse(360, 138, 434, 188, (24, 20, 24), ow=6)
    p.rrect(342, 166, 452, 232, r=36, fill=(24, 20, 24), ow=6)
    p.ellipse(430, 214, 452, 260, (24, 20, 24), ow=5)
    p.ellipse(372, 234, 388, 242, (30, 24, 26), outline=False)
    p.ellipse(414, 234, 430, 242, (30, 24, 26), outline=False)
    p.line([(366, 224), (388, 220)], width=4)
    p.line([(412, 220), (434, 224)], width=4)
    p.ellipse(396, 224, 408, 236, (150, 40, 40), outline=False)
    p.arc(384, 252, 428, 276, 20, 160, fill=(60, 36, 36), width=5)
    p.line([(400, 240), (396, 258)], fill=(140, 106, 84), width=4)
    # ---- boy (standing, left) ----
    p.rect(168, 486, 190, 550, (170, 134, 108), ow=5)
    p.rect(206, 486, 228, 550, (170, 134, 108), ow=5)
    p.ellipse(160, 546, 194, 570, (70, 52, 44), ow=5)
    p.ellipse(204, 546, 238, 570, (70, 52, 44), ow=5)
    p.rrect(158, 446, 238, 500, r=10, fill=(104, 112, 132), ow=6)
    p.rrect(150, 350, 246, 466, r=18, fill=(214, 176, 92), ow=7)
    p.line([(158, 400), (238, 400)], fill=(176, 140, 64), width=5)
    p.limb([(154, 372), (128, 430)], (214, 176, 92), width=24, ow=6)
    p.ellipse(112, 420, 142, 448, (170, 134, 108), ow=5)
    p.limb([(242, 372), (268, 430)], (214, 176, 92), width=24, ow=6)
    p.ellipse(254, 420, 284, 448, (170, 134, 108), ow=5)
    p.rect(184, 332, 210, 360, (170, 134, 108), ow=5)
    p.ellipse(154, 250, 242, 350, (170, 134, 108), ow=7)
    p.rrect(150, 228, 246, 290, r=34, fill=(24, 20, 24), ow=6)
    p.poly([(164, 284), (178, 262), (188, 288)], (24, 20, 24), ow=4)
    p.poly([(204, 288), (218, 262), (228, 284)], (24, 20, 24), ow=4)
    for ex in (182, 216):
        p.ellipse(ex - 8, 292, ex + 8, 306, (30, 24, 26), outline=False)
        p.ellipse(ex - 4, 294, ex - 1, 298, (238, 234, 224), outline=False)
    p.arc(184, 314, 212, 332, 20, 160, fill=(70, 40, 36), width=4)
    # creases + stain
    p.line([(30, 470), (120, 420)], fill=(208, 198, 176), width=4)
    p.line([(420, 30), (470, 130)], fill=(208, 198, 176), width=4)
    p.ellipse(56, 104, 110, 148, (202, 188, 162), outline=False)
    # sepia
    gray = ImageOps.grayscale(img.convert("RGB"))
    sep = ImageOps.colorize(gray, black=(40, 28, 18), mid=(150, 120, 86), white=(242, 226, 190)).convert("RGBA")
    sep.putalpha(img.getchannel("A"))
    return sep


@lru_cache(maxsize=None)
def cup_sprite() -> Image.Image:
    S = 3.0
    img = Image.new("RGBA", (int(110 * S), int(150 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    p.poly([(22, 32), (88, 32), (80, 140), (30, 140)], (206, 218, 228), ow=6)
    p.poly([(27, 54), (83, 54), (77, 134), (33, 134)], TEA, ow=0, outline=False)
    p.poly([(27, 54), (83, 54), (82, 64), (28, 64)], TEA_DK, ow=0, outline=False)
    p.ellipse(20, 22, 90, 44, (224, 234, 242), ow=6)
    p.ellipse(28, 28, 82, 40, (196, 124, 54), ow=0, outline=False)
    p.line([(36, 62), (38, 126)], fill=(244, 248, 252), width=6)
    return img


@lru_cache(maxsize=None)
def kettle_sprite() -> Image.Image:
    S = 2.6
    img = Image.new("RGBA", (int(190 * S), int(180 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    p.poly([(150, 96), (186, 78), (190, 96), (156, 118)], (172, 182, 196), ow=6)
    p.ellipse(22, 52, 150, 164, (186, 196, 208), ow=8)
    p.ellipse(36, 64, 104, 110, (226, 232, 240), outline=False)
    p.ellipse(66, 34, 106, 62, (150, 160, 174), ow=6)
    p.ellipse(78, 24, 94, 42, (60, 56, 62), ow=5)
    p.arc(40, 2, 132, 92, 200, 340, fill=BLACK, width=14)
    p.arc(40, 2, 132, 92, 200, 340, fill=(64, 58, 62), width=7)
    return img


@lru_cache(maxsize=None)
def coin_sprite() -> Image.Image:
    S = 3.0
    img = Image.new("RGBA", (int(160 * S), int(160 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    p.ellipse(12, 12, 148, 148, (140, 148, 162), ow=8)
    p.ellipse(28, 28, 132, 132, (176, 184, 198), ow=5)
    p.ellipse(44, 44, 116, 116, (150, 158, 172), ow=4)
    p.poly([(80, 54), (96, 80), (80, 106), (64, 80)], (188, 196, 210), ow=4)
    p.line([(30, 40), (54, 24)], fill=(232, 238, 246), width=6)
    for i in range(8):
        ang = math.radians(i * 45 + 22)
        p.ellipse(80 + math.cos(ang) * 58 - 4, 80 + math.sin(ang) * 58 - 4,
                  80 + math.cos(ang) * 58 + 4, 80 + math.sin(ang) * 58 + 4, (120, 128, 142), outline=False)
    return img


@lru_cache(maxsize=None)
def bottle_sprite() -> Image.Image:
    S = 3.0
    img = Image.new("RGBA", (int(70 * S), int(150 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    p.rrect(14, 48, 56, 140, r=10, fill=(170, 98, 46), ow=6)
    p.rect(24, 26, 46, 52, (146, 82, 40), ow=5)
    p.rrect(20, 8, 50, 30, r=5, fill=(222, 216, 204), ow=5)
    p.rect(20, 78, 50, 116, (226, 218, 198), ow=4)
    p.line([(26, 90), (44, 90)], fill=(168, 48, 42), width=4)
    p.line([(26, 102), (40, 102)], fill=(96, 86, 76), width=4)
    p.line([(24, 58), (24, 128)], fill=(214, 150, 96), width=4)
    return img


@lru_cache(maxsize=None)
def lantern_sprite() -> Image.Image:
    S = 3.0
    img = Image.new("RGBA", (int(120 * S), int(190 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    p.arc(34, 2, 86, 56, 180, 360, fill=BLACK, width=8)
    p.rrect(28, 40, 92, 62, r=8, fill=(66, 56, 50), ow=6)
    p.poly([(40, 62), (80, 62), (90, 92), (30, 92)], (54, 46, 42), ow=5)
    p.rrect(26, 92, 94, 160, r=22, fill=(252, 208, 112), ow=7)
    p.ellipse(46, 108, 74, 152, (255, 244, 200), outline=False)
    p.line([(52, 100), (52, 152)], fill=(206, 150, 70), width=4)
    p.line([(68, 100), (68, 152)], fill=(206, 150, 70), width=4)
    p.rrect(22, 158, 98, 182, r=8, fill=(70, 58, 50), ow=6)
    return img


@lru_cache(maxsize=None)
def train_sprite() -> Image.Image:
    """Night passenger train with lit windows (canvas 2200x230, engine at the right end)."""
    cw, chh = 2200, 230
    img = Image.new("RGBA", (int(cw), int(chh)), (0, 0, 0, 0))
    p = Pen(img, k=1.0)
    for c in range(5):
        x0 = c * 420
        x1 = x0 + 400
        top = 26 if c < 4 else 8
        body = (28, 38, 58) if c < 4 else (22, 30, 46)
        p.rrect(x0, top, x1, 190, r=8, fill=body, ow=6)
        p.rrect(x0, top, x1, top + 26, r=8, fill=(16, 22, 36), ow=5)
        p.line([(x0 + 6, 146), (x1 - 6, 146)], fill=(198, 164, 72), width=6)
        if c < 4:
            for i in range(7):
                wx = x0 + 22 + i * 52
                lit = (i * 7 + c * 3) % 5 != 0
                p.rrect(wx, top + 44, wx + 34, top + 94, r=6,
                        fill=(250, 216, 132) if lit else (36, 46, 66), ow=4)
                if lit:
                    p.rrect(wx + 6, top + 52, wx + 28, top + 86, r=4, fill=(255, 236, 176), ow=0, outline=False)
                    p.line([(wx + 12, top + 52), (wx + 12, top + 86)], fill=(60, 48, 40), width=3)
        else:
            p.rrect(x0 + 34, top + 30, x0 + 124, top + 100, r=8, fill=(250, 216, 132), ow=5)   # cab window
            p.line([(x0 + 79, top + 30), (x0 + 79, top + 100)], fill=(60, 48, 40), width=4)
            p.ellipse(x0 + 300, 70, x0 + 380, 150, (44, 54, 74), ow=6)
            p.ellipse(x0 + 322, 92, x0 + 358, 128, (250, 226, 150), ow=4)
        for wx in (x0 + 50, x0 + 150, x0 + 260, x0 + 350):
            p.ellipse(wx - 16, 190, wx + 16, 222, (12, 14, 20), ow=5)
            p.ellipse(wx - 5, 201, wx + 5, 211, (74, 78, 90), outline=False)
    # red tail lamp at the right end + halo
    p.ellipse(2130, 70, 2196, 136, (96, 26, 24), outline=False)
    p.ellipse(2142, 82, 2184, 124, (248, 92, 76), ow=5)
    p.ellipse(2154, 94, 2172, 112, (255, 214, 190), outline=False)
    return img


# ---------------------------------------------------------------------------
# Effects
# ---------------------------------------------------------------------------

def glow_add(frame: Image.Image, view: View, wx: float, wy: float, r_world: float, amount: float,
             color=(255, 186, 98)) -> Image.Image:
    """Additive warm/cold radial glow around a world point (screen-aligned, fast slice)."""
    if amount <= 0.004 or r_world <= 0.0:
        return frame
    fx, fy = view.pt(wx, wy)
    r = max(2.0, r_world * view.s)
    x0, y0 = max(0, int(fx - r)), max(0, int(fy - r))
    x1, y1 = min(RW, int(fx + r) + 1), min(RH, int(fy + r) + 1)
    if x1 <= x0 or y1 <= y0:
        return frame
    arr = np.asarray(frame).astype(np.float32)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    rr = np.sqrt((xx - fx) ** 2 + (yy - fy) ** 2) / r
    m = np.clip(1.0 - rr, 0.0, 1.0) ** 2 * amount
    sub = arr[y0:y1, x0:x1]
    for c in range(3):
        sub[..., c] += m * color[c]
    arr[y0:y1, x0:x1] = sub
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def tint_cold(frame: Image.Image, amount: float) -> Image.Image:
    """Cold blue wash (0..1) for ghost presence."""
    amount = max(0.0, min(1.0, amount))
    if amount <= 0.004:
        return frame
    arr = np.asarray(frame).astype(np.float32)
    arr[..., 0] *= (1.0 - 0.10 * amount)
    arr[..., 1] *= (1.0 - 0.02 * amount) + 0.06 * amount
    arr[..., 2] = arr[..., 2] * (1.0 + 0.10 * amount) + 16.0 * amount
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def steam(frame: Image.Image, view: View, wx: float, wy: float, t: float, height: float = 170.0,
          amount: float = 0.5, width: float = 16.0) -> Image.Image:
    """Wavy rising steam wisps from a world point."""
    if amount <= 0.01:
        return frame
    lay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    w = max(2, int(5 * view.s))
    for k in range(3):
        pts = []
        for i in range(9):
            u = i / 8.0
            px = wx + (k - 1) * width + 13 * math.sin(u * 5.0 + t * 2.6 + k * 1.7) * u
            py = wy - u * height
            pts.append(view.pt(px, py))
        a = int(120 * amount * (1.0 - k * 0.18))
        d.line(pts, fill=(228, 234, 242, a), width=w, joint="curve")
    lay = lay.filter(ImageFilter.GaussianBlur(3))
    frame.paste(lay, (0, 0), lay)
    return frame


def motes(frame: Image.Image, view: View, cx: float, cy: float, spread_w: float, spread_h: float,
          t: float, n: int = 18, amount: float = 0.8, color=(255, 216, 140), rise: float = 140.0) -> Image.Image:
    """Glowing motes drifting upward (ghost turning to light)."""
    if amount <= 0.01:
        return frame
    lay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(n):
        ph = (i * 0.6180339) % 1.0
        u = (t * 0.55 + ph) % 1.0
        sx = cx + math.sin(i * 2.3 + t * 1.4) * spread_w * (0.35 + 0.65 * ((i * 0.37) % 1.0))
        sy = cy - u * rise + math.cos(i * 1.7) * spread_h * 0.12
        fx, fy = view.pt(sx, sy)
        r = max(1.5, (3.0 + 3.0 * ((i * 0.73) % 1.0)) * view.s)
        a = int(230 * amount * math.sin(u * math.pi))
        d.ellipse((fx - r, fy - r, fx + r, fy + r), fill=color + (a,))
    lay = lay.filter(ImageFilter.GaussianBlur(1.4))
    frame.paste(lay, (0, 0), lay)
    return frame


def clock_hand(frame: Image.Image, view: View, t: float, start_deg: float = 0.0, speed: float = 6.0) -> Image.Image:
    """Draw the wall clock's second hand on top of the background."""
    ang = math.radians(start_deg + t * speed - 90.0)
    cx, cy = CLOCK_C
    tip = (cx + math.cos(ang) * (CLOCK_R - 9), cy + math.sin(ang) * (CLOCK_R - 9))
    fx0, fy0 = view.pt(cx, cy)
    fx1, fy1 = view.pt(*tip)
    lay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line([(fx0, fy0), (fx1, fy1)], fill=(168, 44, 40, 255), width=max(2, int(4 * view.s)))
    frame.paste(lay, (0, 0), lay)
    return frame


def frost(frame: Image.Image, view: View, wx: float, wy: float, r_world: float, t: float, amount: float = 1.0) -> Image.Image:
    """Cold ice glints around a world point (the frozen coin)."""
    if amount <= 0.01:
        return frame
    lay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(12):
        ang = i * 0.5236 + 0.3
        rr = r_world * (0.55 + 0.45 * math.sin(i * 1.9 + t * 3.0))
        sx = wx + math.cos(ang) * rr * 1.25
        sy = wy + math.sin(ang) * rr * 0.62
        fx, fy = view.pt(sx, sy)
        s = max(1.5, (4.0 + 3.0 * ((i * 0.41) % 1.0)) * view.s)
        tw = 0.55 + 0.45 * math.sin(t * 6.0 + i * 1.3)
        a = int(210 * amount * max(0.0, tw))
        d.line([(fx - s, fy), (fx + s, fy)], fill=(214, 236, 255, a), width=2)
        d.line([(fx, fy - s), (fx, fy + s)], fill=(214, 236, 255, a), width=2)
    lay = lay.filter(ImageFilter.GaussianBlur(0.8))
    frame.paste(lay, (0, 0), lay)
    return frame
