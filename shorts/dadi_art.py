"""Art engine for "दादी का गलत पता" (Dadi's wrong address).

One locked village world on the bank of the Yamuna:
  * ghat_bg()      - Yamuna ghat at night: river, steps, sand bank, big neem tree.
  * lane_bg()      - village lane between two mud huts (the dead man's house).
  * courtyard_bg() - the old house courtyard where Tauji's body lies.
  * gate_bg()      - inside the house, facing the big wooden gate (+ gate_leaf sprites).

Cast: Dadi (bent old woman, white saree + odhni, stick), the boy (teal kurta),
Tauji (ghost of Dadi's elder son, white kurta, pale blue-grey skin), the
covered corpse on a bamboo bier, and the crowd of the village dead.

Everything is flat 2D cut-out cartoon drawn in code with Pillow.
World coordinates are 1080x1920 logical; static backgrounds are drawn at 3x.
"""
import math
import random
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from .cartoon import BLACK, Pen
from .settings import FONT_DIR  # noqa: F401
from .wardrobe_art import (  # noqa: F401
    W, H, RW, RH, K, View, ease, ease_out, prog, lerp,
    apply_cinematic_fx, flash_white, fade_dark,
    paste_sprite, paste_sprite_squash, paste_rect_sprite, paste_limb, paste_hand,
    _resize_cached, _tint, _style_sprite,
)
from .bed_art import paste_sprite_rot  # noqa: F401
from .tv_art import warm_light  # noqa: F401
from .chai_art import glow_add, tint_cold, steam, motes, frost, V, _font  # noqa: F401


def _f(size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / "Mukta-Bold.ttf"), int(size * K))


# ---------------------------------------------------------------------------
# Locked world coordinates
# ---------------------------------------------------------------------------
GHAT_BIER = (400.0, 1668.0)      # centre of the bier on the upper ghat
GHAT_DADI_X = 225.0
GHAT_DADI_FEET = 1690.0
CY_DADI = (318.0, 1672.0)
CY_BOY = (880.0, 1716.0)
CY_TAUJI = (664.0, 1660.0)
CY_BIER = (360.0, 1620.0)
GATE_DOOR = (200.0, 470.0, 880.0, 1480.0)   # x0, y0, x1, y1 of the doorway opening
GATE_LAMP = (92.0, 700.0)

# Palette
SKY_TOP = (7, 11, 30)
SKY_MID = (18, 28, 52)
SKY_LOW = (44, 56, 78)
MOON = (246, 238, 200)
WATER_T = (30, 46, 66)
WATER_B = (12, 24, 42)
STONE = (78, 82, 90)
STONE_DK = (46, 50, 58)
EARTH = (60, 53, 47)
EARTH_DK = (44, 38, 34)
WALL = (62, 51, 43)
WALL_DK = (46, 38, 32)
WALL_LT = (82, 68, 56)
WOOD = (64, 46, 32)
WOOD_DK = (42, 30, 22)
WOOD_LT = (96, 70, 48)
THATCH = (56, 48, 36)
THATCH_DK = (40, 34, 26)
NEEM_D = (14, 38, 34)
NEEM_M = (22, 54, 44)
NEEM_H = (34, 72, 54)
NEEM_BARK = (52, 42, 34)
NEEM_BARK_LT = (78, 64, 50)
CLOTH = (228, 230, 224)
CLOTH_SH = (174, 182, 190)
FLAME = (255, 186, 96)
FLAME_CORE = (255, 244, 206)
COLD = (96, 150, 255)

# Dadi
D_SKIN = (120, 90, 68)
D_SH = (86, 62, 48)
D_HAIR = (224, 224, 220)
D_SAREE = (234, 234, 228)
D_SAREE_SH = (176, 182, 188)
D_SAREE_HI = (250, 250, 246)
D_BORDER = (120, 136, 156)
D_STICK = (84, 60, 40)
D_EYE = (18, 14, 14)
# Boy
B_SKIN = (152, 104, 72)
B_SH = (112, 74, 52)
B_HAIR = (20, 16, 18)
B_KURTA = (58, 116, 122)
B_KURTA_SH = (38, 86, 94)
B_PAJAMA = (222, 212, 190)
B_PAJAMA_SH = (182, 170, 148)
B_SHOE = (70, 50, 40)
# Tauji / ghosts / corpse
T_SKIN = (150, 170, 190)
T_SH = (112, 132, 156)
T_KURTA = (222, 222, 220)
T_KURTA_SH = (176, 180, 186)
T_SHAWL = (196, 170, 132)
T_HAIR = (196, 198, 200)
T_EYE = (10, 14, 22)
G_PALE = (150, 168, 190)
G_SH = (108, 126, 150)
G_HAIR = (12, 14, 22)
G_EYE = (190, 232, 255)


# ---------------------------------------------------------------------------
# Backgrounds
# ---------------------------------------------------------------------------

def _sky(pen, rng, moon_xy, horizon=600, nstars=90):
    for i in range(16):
        u = i / 15.0
        if u < 0.6:
            v = u / 0.6
            col = tuple(int(SKY_TOP[c] + (SKY_MID[c] - SKY_TOP[c]) * v) for c in range(3))
        else:
            v = (u - 0.6) / 0.4
            col = tuple(int(SKY_MID[c] + (SKY_LOW[c] - SKY_MID[c]) * v) for c in range(3))
        pen.rect(0, horizon * i / 16.0, W, horizon * (i + 1) / 16.0 + 1, col, outline=False)
    mx, my = moon_xy
    for _ in range(nstars):
        sx, sy = rng.randint(0, W), rng.randint(8, int(horizon * 0.82))
        if abs(sx - mx) < 110 and abs(sy - my) < 110:
            continue
        rr = rng.choice([2, 2, 3, 4])
        pen.ellipse(sx - rr, sy - rr, sx + rr, sy + rr,
                    rng.choice([(230, 234, 246), (196, 208, 236), (246, 228, 190)]), outline=False)
    pen.ellipse(mx - 92, my - 92, mx + 92, my + 92, (24, 32, 62), outline=False)
    pen.ellipse(mx - 76, my - 76, mx + 76, my + 76, (36, 46, 80), outline=False)
    pen.ellipse(mx - 60, my - 60, mx + 60, my + 60, MOON, outline=False)
    pen.ellipse(mx - 38, my - 38, mx - 14, my - 14, (222, 212, 170), outline=False)
    pen.ellipse(mx + 8, my + 6, mx + 26, my + 22, (222, 212, 170), outline=False)
    pen.ellipse(mx + 26, my - 30, mx + 38, my - 18, (222, 212, 170), outline=False)
    for cx, cy, cw, ch in ((680, 150, 320, 34), (470, 250, 220, 26), (900, 320, 280, 28), (140, 360, 240, 24)):
        pen.ellipse(cx - cw // 2, cy - ch // 2, cx + cw // 2, cy + ch // 2, (26, 34, 62), outline=False)


@lru_cache(maxsize=None)
def ghat_bg() -> Image.Image:
    img = Image.new("RGB", (W * K, H * K), (8, 12, 30))
    pen = Pen(img, k=float(K))
    rng = random.Random(101)
    _sky(pen, rng, (250, 168), horizon=600)

    # far bank: trees + two huts
    for i in range(24):
        bx = i * 48 - 16 + rng.randint(-12, 12)
        rr = rng.randint(26, 54)
        pen.ellipse(bx - rr, 590 - rr, bx + rr, 590 + rr * 0.4, (14, 20, 34), outline=False)
    pen.rect(0, 588, W, 612, (12, 18, 30), outline=False)
    for hx, hw, hh in ((120, 120, 62), (1010, 150, 70)):
        pen.rect(hx - hw // 2, 590 - hh, hx + hw // 2, 592, (20, 26, 38), outline=False)
        pen.poly([(hx - hw // 2 - 18, 590 - hh), (hx, 590 - hh - 44), (hx + hw // 2 + 18, 590 - hh)], (24, 28, 36), outline=False)
        pen.rect(hx - 12, 566, hx + 8, 592, (240, 190, 100), outline=False)

    # river
    pen.rect(0, 610, W, 1130, WATER_T, outline=False)
    for i in range(14):
        u = i / 13.0
        col = tuple(int(WATER_T[c] + (WATER_B[c] - WATER_T[c]) * u) for c in range(3))
        pen.rect(0, 610 + 520 * i / 14.0, W, 610 + 520 * (i + 1) / 14.0 + 1, col, outline=False)
    # ripples
    for _ in range(90):
        ry = rng.randint(626, 1110)
        rx = rng.randint(-30, W)
        rw = rng.randint(30, 130)
        pen.ellipse(rx, ry, rx + rw, ry + rng.choice([4, 5, 7]), (44, 64, 88), outline=False)
    # moon reflection column
    for i in range(20):
        ry = 626 + i * 24 + rng.randint(-4, 4)
        rw = rng.randint(52, 116) * (1.0 - i * 0.02)
        rx = 250 + rng.randint(-22, 22)
        col = rng.choice([(196, 194, 164), (150, 156, 150), (110, 126, 140)])
        pen.ellipse(rx - rw / 2, ry, rx + rw / 2, ry + rng.choice([5, 6, 8]), col, outline=False)
    # far bank line highlight
    pen.line([(0, 610), (W, 610)], fill=(70, 86, 104), width=4)

    # ghat steps going down to the water
    y = 1120
    for i in range(5):
        top = (92 - i * 10, 96 - i * 10, 104 - i * 10)
        rise = (52 - i * 4, 56 - i * 4, 64 - i * 4)
        pen.rect(0, y, W, y + 34, top, outline=False)
        pen.rect(0, y + 34, W, y + 56, rise, outline=False)
        pen.line([(0, y), (W, y)], fill=(132, 136, 142), width=4)
        pen.line([(0, y + 34), (W, y + 34)], fill=(24, 26, 34), width=5)
        for _ in range(7):
            jx = rng.randint(0, W - 10)
            pen.line([(jx, y + 3), (jx + rng.randint(-6, 6), y + 32)], fill=(70 - i * 5, 74 - i * 5, 82 - i * 5), width=4)
        y += 56
    # wet lower steps
    pen.rect(0, 1340, W, 1400, (30, 42, 56), outline=False)
    pen.ellipse(120, 1338, 560, 1372, (60, 82, 96), outline=False)
    pen.ellipse(640, 1348, 1060, 1384, (50, 70, 86), outline=False)
    # scattered marigolds + diya leaf boats on the water edge
    for dx, dy in ((180, 1290), (420, 1320), (720, 1284), (900, 1310)):
        pen.ellipse(dx - 16, dy - 8, dx + 16, dy + 8, (88, 62, 40), outline=False)
        pen.ellipse(dx - 8, dy - 20, dx + 8, dy - 2, FLAME, outline=False)
        pen.ellipse(dx - 3, dy - 16, dx + 3, dy - 6, FLAME_CORE, outline=False)

    # upper ghat platform (sand / packed earth)
    pen.rect(0, 1400, W, H, EARTH, outline=False)
    pen.rect(0, 1400, W, 1424, (76, 80, 88), outline=False)
    pen.line([(0, 1400), (W, 1400)], fill=(120, 124, 130), width=5)
    pen.line([(0, 1424), (W, 1424)], fill=(22, 22, 28), width=6)
    for i in range(8):
        u = i / 7.0
        col = tuple(int(EARTH[c] - 12 * u) for c in range(3))
        pen.rect(0, 1424 + 62 * i, W, 1424 + 62 * (i + 1) + 1, col, outline=False)
    for _ in range(40):
        sx = rng.randint(0, W)
        sy = rng.randint(1440, 1900)
        rr = rng.randint(4, 14)
        pen.ellipse(sx - rr, sy - rr * 0.5, sx + rr, sy + rr * 0.5,
                    rng.choice([(74, 66, 58), (46, 40, 36)]), outline=False)
    # dark patch where the pyre / bier usually sits
    pen.ellipse(120, 1560, 640, 1760, (48, 42, 38), outline=False)
    pen.ellipse(240, 1600, 540, 1720, (40, 36, 34), outline=False)

    # ---- the old neem tree (right) ----
    pen.poly([(936, 1500), (1000, 1500), (952, 1180), (900, 1000), (846, 1002), (886, 1200), (902, 1420)], NEEM_BARK, ow=8)
    pen.poly([(1000, 1500), (1060, 1440), (1020, 1470)], NEEM_BARK, ow=7)
    pen.poly([(936, 1500), (872, 1452), (914, 1470)], NEEM_BARK, ow=7)
    pen.line([(936, 1460), (920, 1200), (894, 1060)], fill=NEEM_BARK_LT, width=9)
    for i in range(5):
        pen.line([(928 + i * 8, 1400 - i * 30), (960 + i * 4, 1330 - i * 60)], fill=(36, 28, 24), width=5)
    # main branches
    for x0, y0, x1, y1, w0 in ((880, 1120, 720, 900, 34), (900, 1060, 1010, 800, 30), (860, 1020, 620, 760, 28),
                               (930, 1010, 1070, 640, 26), (800, 960, 760, 600, 22)):
        pen.line([(x0, y0), ((x0 + x1) / 2 + 18, (y0 + y1) / 2 - 20), (x1, y1)], fill=NEEM_BARK, width=w0)
        pen.line([(x0, y0 - 6), ((x0 + x1) / 2 + 18, (y0 + y1) / 2 - 26), (x1, y1 - 6)], fill=NEEM_BARK_LT, width=max(4, w0 // 4))
    # canopy clusters
    for cx, cy, rx, ry in ((760, 560, 240, 150), (960, 480, 200, 140), (560, 640, 200, 130), (860, 700, 230, 140),
                           (680, 420, 180, 110), (1020, 660, 130, 100), (470, 760, 130, 90), (880, 380, 130, 80)):
        pen.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, NEEM_D, outline=False)
    for cx, cy, rx, ry in ((800, 520, 150, 80), (980, 460, 120, 70), (590, 610, 120, 66), (880, 660, 140, 70),
                           (700, 400, 100, 56), (1000, 640, 70, 46)):
        pen.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, NEEM_M, outline=False)
    for cx, cy, rx, ry in ((820, 500, 70, 34), (1000, 450, 54, 28), (610, 596, 50, 26), (900, 650, 60, 28)):
        pen.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, NEEM_H, outline=False)
    # hanging sprays of neem leaves
    for hx, hy, hh in ((560, 700, 120), (720, 760, 150), (900, 780, 130), (1020, 740, 110), (430, 790, 90)):
        for k in range(3):
            ax = hx + (k - 1) * 18
            pen.line([(ax, hy), (ax + (k - 1) * 10, hy + hh)], fill=(26, 44, 34), width=5)
            for j in range(5):
                ly = hy + 20 + j * (hh - 24) / 5.0
                pen.ellipse(ax - 13 + (k - 1) * 6, ly - 7, ax + 15 + (k - 1) * 6, ly + 7, (24, 54, 42), outline=False)

    # a clay pot + ashes near the tree root
    pen.ellipse(1040, 1430, 1080, 1480, (92, 60, 44), ow=6)
    pen.ellipse(1044, 1438, 1080, 1470, (66, 44, 34), outline=False)
    del rng
    return img


@lru_cache(maxsize=None)
def ghat_close_bg() -> Image.Image:
    """Closer ghat view: river at the top, big steps, sand in front, the neem trunk on the right."""
    img = Image.new("RGB", (W * K, H * K), (8, 12, 30))
    pen = Pen(img, k=float(K))
    rng = random.Random(505)
    # far bank + sky sliver
    for i in range(12):
        u = i / 11.0
        pen.rect(0, 180 * i / 12.0, W, 180 * (i + 1) / 12.0 + 1, (int(10 + 14 * u), int(16 + 18 * u), int(36 + 16 * u)), outline=False)
    for i in range(16):
        bx = i * 72 - 20 + rng.randint(-18, 18)
        rr = rng.randint(46, 86)
        pen.ellipse(bx - rr, 186 - rr, bx + rr, 186 + rr * 0.4, (12, 18, 32), outline=False)
    pen.rect(0, 178, W, 200, (10, 16, 28), outline=False)
    # moon top right + halo
    pen.ellipse(760, 30, 916, 186, (26, 34, 64), outline=False)
    pen.ellipse(786, 56, 890, 160, (40, 50, 84), outline=False)
    pen.ellipse(802, 72, 874, 144, MOON, outline=False)
    pen.ellipse(820, 90, 842, 108, (222, 212, 170), outline=False)
    pen.ellipse(848, 110, 864, 124, (222, 212, 170), outline=False)
    # water
    pen.rect(0, 200, W, 960, (26, 42, 62), outline=False)
    for i in range(14):
        u = i / 13.0
        col = (int(26 - 12 * u), int(42 - 16 * u), int(62 - 16 * u))
        pen.rect(0, 200 + 760 * i / 14.0, W, 200 + 760 * (i + 1) / 14.0 + 1, col, outline=False)
    for _ in range(80):
        ry = rng.randint(212, 940)
        rx = rng.randint(-40, W)
        rw = rng.randint(50, 200)
        pen.ellipse(rx, ry, rx + rw, ry + rng.choice([6, 8, 10]), (46, 68, 92), outline=False)
    for i in range(18):
        ry = 214 + i * 40 + rng.randint(-6, 6)
        rw = rng.randint(70, 190) * (1.0 - i * 0.02)
        rx = 838 + rng.randint(-30, 30)
        col = rng.choice([(196, 194, 164), (150, 158, 154), (112, 130, 146)])
        pen.ellipse(rx - rw / 2, ry, rx + rw / 2, ry + rng.choice([7, 9, 11]), col, outline=False)
    pen.line([(0, 200), (W, 200)], fill=(74, 90, 108), width=5)

    # big ghat steps
    y = 960
    for i in range(4):
        top = (96 - i * 10, 100 - i * 10, 108 - i * 10)
        rise = (54 - i * 4, 58 - i * 4, 66 - i * 4)
        pen.rect(0, y, W, y + 74, top, outline=False)
        pen.rect(0, y + 74, W, y + 122, rise, outline=False)
        pen.line([(0, y), (W, y)], fill=(140, 144, 150), width=6)
        pen.line([(0, y + 74), (W, y + 74)], fill=(24, 26, 34), width=7)
        for _ in range(8):
            jx = rng.randint(0, W - 10)
            pen.line([(jx, y + 6), (jx + rng.randint(-8, 8), y + 70)], fill=(72 - i * 6, 76 - i * 6, 84 - i * 6), width=5)
        y += 122
    pen.rect(0, 1420, W, 1458, (30, 42, 56), outline=False)
    pen.ellipse(120, 1418, 640, 1452, (62, 84, 98), outline=False)
    pen.ellipse(700, 1428, 1060, 1460, (52, 72, 88), outline=False)
    for dx, dy in ((230, 1330), (520, 1362), (930, 1336)):
        pen.ellipse(dx - 20, dy - 10, dx + 20, dy + 10, (88, 62, 40), outline=False)
        pen.ellipse(dx - 10, dy - 26, dx + 10, dy - 2, FLAME, outline=False)
        pen.ellipse(dx - 4, dy - 20, dx + 4, dy - 8, FLAME_CORE, outline=False)

    # sand platform
    pen.rect(0, 1458, W, H, EARTH, outline=False)
    pen.rect(0, 1458, W, 1486, (78, 82, 90), outline=False)
    pen.line([(0, 1458), (W, 1458)], fill=(122, 126, 132), width=6)
    pen.line([(0, 1486), (W, 1486)], fill=(22, 22, 28), width=7)
    for i in range(8):
        u = i / 7.0
        pen.rect(0, 1486 + 56 * i, W, 1486 + 56 * (i + 1) + 1, tuple(int(EARTH[c] - 12 * u) for c in range(3)), outline=False)
    for _ in range(44):
        sx, sy = rng.randint(0, W), rng.randint(1500, 1900)
        rr = rng.randint(6, 20)
        pen.ellipse(sx - rr, sy - rr * 0.5, sx + rr, sy + rr * 0.5, rng.choice([(74, 66, 58), (46, 40, 36)]), outline=False)
    pen.ellipse(40, 1560, 700, 1800, (48, 42, 38), outline=False)
    pen.ellipse(160, 1620, 560, 1740, (40, 36, 34), outline=False)

    # the old neem: trunk on the right edge, canopy in the top right corner
    pen.poly([(946, 1560), (1010, 1560), (1000, 1180), (960, 800), (912, 520), (852, 524), (886, 820), (906, 1200), (910, 1500)], NEEM_BARK, ow=9)
    for x0, y0, x1, y1, w0 in ((880, 640, 760, 380, 34), (900, 560, 1010, 260, 34), (860, 700, 700, 560, 26)):
        pen.line([(x0, y0), ((x0 + x1) / 2 + 14, (y0 + y1) / 2 - 16), (x1, y1)], fill=NEEM_BARK, width=w0)
    for cx, cy, rx, ry in ((860, 200, 250, 150), (1040, 120, 180, 130), (680, 320, 190, 120), (960, 400, 190, 110), (560, 420, 130, 86)):
        pen.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, NEEM_D, outline=False)
    for cx, cy, rx, ry in ((880, 180, 150, 76), (1040, 110, 110, 66), (700, 300, 110, 60), (960, 380, 110, 56)):
        pen.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, NEEM_M, outline=False)
    for cx, cy, rx, ry in ((900, 160, 66, 30), (1030, 100, 50, 26), (710, 290, 46, 24)):
        pen.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, NEEM_H, outline=False)
    for hx, hy, hh in ((700, 420, 130), (860, 460, 150), (1020, 430, 120)):
        for k in range(3):
            ax = hx + (k - 1) * 20
            pen.line([(ax, hy), (ax + (k - 1) * 10, hy + hh)], fill=(26, 44, 34), width=6)
            for j in range(5):
                ly = hy + 22 + j * (hh - 26) / 5.0
                pen.ellipse(ax - 14 + (k - 1) * 6, ly - 8, ax + 16 + (k - 1) * 6, ly + 8, (24, 54, 42), outline=False)
    del rng
    return img


@lru_cache(maxsize=None)
def lane_bg() -> Image.Image:
    img = Image.new("RGB", (W * K, H * K), (8, 12, 30))
    pen = Pen(img, k=float(K))
    rng = random.Random(202)
    _sky(pen, rng, (850, 140), horizon=430)

    # far trees + horizon
    for i in range(26):
        bx = i * 44 - 10 + rng.randint(-12, 12)
        rr = rng.randint(24, 52)
        pen.ellipse(bx - rr, 436 - rr, bx + rr, 436 + rr * 0.4, (14, 20, 34), outline=False)
    pen.rect(0, 430, W, 470, (12, 18, 30), outline=False)

    # lane path (perspective wedge from vanishing point)
    pen.poly([(500, 470), (580, 470), (W, H), (0, H)], (66, 58, 52), outline=False)
    for i in range(10):
        u = i / 9.0
        col = (56 + int(10 * u), 50 + int(8 * u), 44 + int(8 * u))
        y0 = 470 + 145 * (i ** 1.35)
        y1 = 470 + 145 * ((i + 1) ** 1.35)
        half0 = 40 + 520 * ((y0 - 470) / 1450.0) ** 1.05
        half1 = 40 + 520 * ((y1 - 470) / 1450.0) ** 1.05
        pen.poly([(540 - half0, y0), (540 + half0, y0), (540 + half1, y1), (540 - half1, y1)], col, outline=False)
    for _ in range(60):
        py = rng.randint(560, 1900)
        u = (py - 470) / 1450.0
        half = 40 + 520 * u ** 1.05
        px = 540 + rng.randint(int(-half * 0.8), int(half * 0.8))
        rr = max(3, int(rng.randint(4, 14) * (0.4 + u)))
        pen.ellipse(px - rr * 1.6, py - rr * 0.5, px + rr * 1.6, py + rr * 0.5,
                    rng.choice([(78, 70, 62), (50, 44, 40)]), outline=False)

    # ---- left hut (his home, warm diya at the door) ----
    pen.rect(-20, 700, 380, 1460, (72, 58, 48), ow=9)
    for _ in range(10):
        cx, cy = rng.randint(0, 360), rng.randint(740, 1420)
        rr = rng.randint(30, 70)
        pen.ellipse(cx - rr, cy - rr * 0.6, cx + rr, cy + rr * 0.6, (64, 52, 44), outline=False)
    pen.line([(110, 760), (128, 900), (104, 1010)], fill=(44, 36, 30), width=5)
    pen.poly([(-60, 720), (170, 470), (450, 720)], THATCH, ow=9)
    for i in range(7):
        x0 = -40 + i * 66
        pen.line([(x0, 716 - i * 0.5), (x0 + 110, 520 + i * 12)], fill=THATCH_DK, width=5)
    pen.line([(-60, 722), (448, 722)], fill=(30, 24, 20), width=12)
    pen.line([(-30, 714), (430, 714)], fill=(92, 80, 60), width=5)
    # door (dark, half open with a warm lamp inside)
    pen.rrect(120, 960, 320, 1460, r=10, fill=(26, 20, 18), ow=9)
    pen.rrect(134, 976, 220, 1460, r=6, fill=(74, 50, 34), ow=7)
    pen.line([(176, 990), (176, 1450)], fill=(48, 32, 22), width=5)
    pen.rrect(232, 1016, 306, 1146, r=8, fill=(240, 176, 86), ow=6)
    pen.rrect(244, 1028, 294, 1134, r=6, fill=(255, 220, 140), ow=0, outline=False)
    # little niche lamp by the door
    pen.rrect(336, 1104, 372, 1150, r=6, fill=(30, 24, 20), ow=6)
    pen.ellipse(344, 1126, 366, 1146, (92, 62, 44), outline=False)
    pen.ellipse(350, 1108, 360, 1128, FLAME, outline=False)
    # a charpai leaning by the wall
    pen.rrect(22, 1120, 50, 1440, r=8, fill=(88, 62, 42), ow=6)
    pen.rrect(66, 1120, 94, 1440, r=8, fill=(88, 62, 42), ow=6)
    for j in range(5):
        pen.line([(22, 1160 + j * 56), (94, 1160 + j * 56)], fill=(120, 90, 62), width=6)

    # ---- right hut ----
    pen.rect(690, 760, 1100, 1440, (66, 54, 46), ow=9)
    for _ in range(8):
        cx, cy = rng.randint(700, 1080), rng.randint(800, 1400)
        rr = rng.randint(30, 64)
        pen.ellipse(cx - rr, cy - rr * 0.6, cx + rr, cy + rr * 0.6, (58, 48, 42), outline=False)
    pen.poly([(640, 770), (900, 520), (1140, 770)], THATCH, ow=9)
    for i in range(6):
        x0 = 660 + i * 70
        pen.line([(x0, 764), (x0 + 120, 566 + i * 10)], fill=THATCH_DK, width=5)
    pen.line([(640, 772), (1140, 772)], fill=(30, 24, 20), width=12)
    # shut door with a tiny cold crack of light under it
    pen.rrect(808, 1010, 976, 1440, r=8, fill=(78, 54, 36), ow=9)
    for px in (850, 892, 934):
        pen.line([(px, 1020), (px, 1432)], fill=(52, 34, 24), width=5)
    pen.line([(818, 1436), (966, 1436)], fill=(180, 196, 210), width=5)
    # small window, dark
    pen.rrect(732, 860, 806, 950, r=6, fill=(16, 24, 44), ow=7)
    pen.line([(769, 866), (769, 944)], width=6)
    pen.line([(738, 906), (800, 906)], width=6)
    # broken jar + dry grass at the lane edge
    pen.ellipse(572, 1560, 640, 1660, (84, 58, 44), ow=7)
    pen.ellipse(584, 1548, 632, 1590, (52, 38, 30), ow=5)
    for gx in (40, 90, 980, 1030):
        for k in range(5):
            pen.line([(gx + k * 6, 1900), (gx + k * 10 - 8, 1800 - k * 14)], fill=(40, 46, 34), width=5)

    # earth in the bottom corners (outside the lane and below the huts)
    pen.poly([(0, 1440), (150, 1452), (176, 1500), (176, 1920), (0, 1920)], (54, 46, 40), outline=False)
    pen.poly([(1080, 1424), (940, 1438), (912, 1490), (912, 1920), (1080, 1920)], (54, 46, 40), outline=False)
    for _ in range(26):
        sx = rng.choice([rng.randint(10, 150), rng.randint(935, 1070)])
        sy = rng.randint(1500, 1900)
        rr = rng.randint(6, 20)
        pen.ellipse(sx - rr, sy - rr * 0.5, sx + rr, sy + rr * 0.5, rng.choice([(66, 58, 50), (44, 38, 34)]), outline=False)

    del rng
    return img


@lru_cache(maxsize=None)
def courtyard_bg() -> Image.Image:
    img = Image.new("RGB", (W * K, H * K), (24, 20, 18))
    pen = Pen(img, k=float(K))
    rng = random.Random(303)
    # mud wall
    pen.rect(0, 0, W, 1240, WALL, outline=False)
    for _ in range(26):
        cx, cy = rng.randint(-40, W + 40), rng.randint(-20, 1220)
        rx, ry = rng.randint(60, 190), rng.randint(40, 110)
        pen.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, rng.choice([WALL_DK, (70, 58, 48)]), outline=False)
    pen.rect(0, 0, W, 190, (42, 35, 30), outline=False)
    pen.line([(0, 190), (W, 190)], fill=(28, 22, 20), width=8)
    # cracks
    pen.line([(640, 0), (656, 160), (630, 300), (664, 440)], fill=(38, 31, 27), width=5)
    pen.line([(630, 300), (576, 360)], fill=(38, 31, 27), width=4)
    pen.line([(420, 940), (470, 1040), (452, 1180)], fill=(38, 31, 27), width=4)
    # clay shelf embedded in the wall (left), with two pots
    pen.rrect(56, 700, 300, 722, r=6, fill=(104, 76, 52), ow=7)
    pen.ellipse(88, 606, 168, 706, (128, 78, 52), ow=7)
    pen.ellipse(96, 596, 160, 640, (150, 96, 62), ow=6)
    pen.ellipse(188, 632, 256, 706, (150, 100, 62), ow=7)
    pen.ellipse(194, 622, 250, 660, (176, 122, 78), ow=6)
    for _ in range(4):
        gx = rng.randint(120, 250)
        pen.line([(gx, 990), (gx + 20, 990)], fill=(46, 38, 32), width=4)
    # a closed wooden door on the left
    pen.rrect(46, 840, 300, 1240, r=10, fill=WOOD, ow=9)
    for px in (94, 144, 194, 244):
        pen.line([(px, 850), (px, 1230)], fill=WOOD_DK, width=6)
    pen.line([(56, 920), (292, 920)], fill=WOOD_DK, width=8)
    pen.line([(56, 1140), (292, 1140)], fill=WOOD_DK, width=8)
    pen.ellipse(250, 1040, 274, 1064, (28, 24, 22), ow=5)
    # window (right) with cold night glass + wooden bars
    pen.rrect(744, 620, 1004, 900, r=10, fill=(22, 30, 54), ow=10)
    pen.rrect(760, 636, 988, 884, r=6, fill=(26, 38, 64), ow=5)
    for i in range(3):
        pen.line([(820 + i * 54, 640), (820 + i * 54, 880)], fill=(62, 46, 34), width=9)
    pen.line([(760, 760), (988, 760)], fill=(62, 46, 34), width=9)
    pen.ellipse(900, 690, 960, 726, (60, 78, 110), outline=False)
    pen.rect(730, 900, 1018, 930, (108, 80, 56), ow=8)
    # wall niche with a lit diya
    pen.rrect(486, 860, 580, 946, r=8, fill=(30, 24, 20), ow=8)
    pen.rrect(496, 870, 570, 936, r=5, fill=(44, 34, 26), ow=0, outline=False)
    pen.ellipse(506, 914, 562, 940, (112, 72, 46), outline=False)
    pen.ellipse(522, 886, 546, 918, FLAME, outline=False)
    pen.ellipse(528, 894, 540, 910, FLAME_CORE, outline=False)

    # plinth + courtyard floor
    pen.rect(0, 1216, W, 1268, (74, 70, 66), outline=False)
    pen.line([(0, 1216), (W, 1216)], fill=(104, 100, 96), width=5)
    pen.line([(0, 1268), (W, 1268)], fill=(24, 20, 18), width=8)
    for i in range(11):
        pen.rect(0, 1268 + 60 * i, W, 1268 + 60 * (i + 1) + 1, tuple(int(EARTH[c] - 10 * i / 10.0) for c in range(3)), outline=False)
    for _ in range(46):
        sx, sy = rng.randint(0, W), rng.randint(1280, 1900)
        rr = rng.randint(6, 22)
        pen.ellipse(sx - rr, sy - rr * 0.5, sx + rr, sy + rr * 0.5, rng.choice([(72, 64, 56), (46, 40, 36)]), outline=False)
    # dry leaves + a few straw strands
    for _ in range(14):
        lx, ly = rng.randint(40, W - 40), rng.randint(1400, 1860)
        pen.line([(lx, ly), (lx + rng.randint(14, 34), ly + rng.randint(-10, 10))], fill=(96, 78, 50), width=5)
    # tulsi chaura by the wall (right)
    pen.rrect(950, 1180, 1040, 1310, r=8, fill=(112, 74, 56), ow=8)
    pen.line([(958, 1230), (1032, 1230)], fill=(76, 48, 36), width=5)
    pen.line([(958, 1270), (1032, 1270)], fill=(76, 48, 36), width=5)
    for ang in (-38, -12, 12, 38):
        a = math.radians(ang - 90)
        tx = 995 + math.cos(a) * 84
        ty = 1170 + math.sin(a) * 84
        pen.line([(995, 1186), (tx, ty)], fill=(30, 52, 42), width=6)
        pen.ellipse(tx - 16, ty - 12, tx + 16, ty + 12, (26, 58, 44), ow=5)
    del rng
    return img


@lru_cache(maxsize=None)
def gate_bg() -> Image.Image:
    """Inside the house, facing the big wooden gate. The doorway is open to the night."""
    img = Image.new("RGB", (W * K, H * K), (22, 18, 16))
    pen = Pen(img, k=float(K))
    rng = random.Random(404)
    x0, y0, x1, y1 = GATE_DOOR
    # wall
    pen.rect(0, 0, W, 1500, (52, 43, 37), outline=False)
    for _ in range(24):
        cx, cy = rng.randint(-40, W + 40), rng.randint(-20, 1480)
        rx, ry = rng.randint(60, 190), rng.randint(40, 110)
        pen.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, rng.choice([(44, 36, 31), (60, 50, 42)]), outline=False)
    pen.line([(80, 0), (96, 180), (70, 360), (100, 520)], fill=(36, 29, 25), width=5)
    pen.line([(1010, 520), (980, 700), (1014, 880)], fill=(36, 29, 25), width=5)
    # ---- outside view inside the doorway ----
    pen.rect(x0, y0, x1, y1, (14, 20, 40), outline=False)
    for i in range(14):
        u = i / 13.0
        col = (int(14 + 24 * u), int(20 + 30 * u), int(40 + 34 * u))
        pen.rect(x0, y0 + (y1 - y0) * i / 14.0, x1, y0 + (y1 - y0) * (i + 1) / 14.0 + 1, col, outline=False)
    # far lane + trees outside
    for i in range(8):
        bx = x0 + 40 + i * 84 + rng.randint(-20, 20)
        rr = rng.randint(40, 80)
        pen.ellipse(bx - rr, 1010 - rr, bx + rr, 1010 + rr * 0.5, (12, 18, 32), outline=False)
    pen.rect(x0, 1000, x1, y1, (40, 44, 56), outline=False)
    for i in range(8):
        col = (int(40 - 3 * i), int(44 - 3 * i), int(56 - 3 * i))
        pen.rect(x0, 1000 + 60 * i, x1, 1000 + 60 * (i + 1) + 1, col, outline=False)
    pen.ellipse(430, 1250, 700, 1360, (64, 74, 94), outline=False)
    pen.ellipse(240, 1330, 520, 1430, (74, 84, 104), outline=False)
    # door frame
    pen.rect(x0 - 34, y0 - 40, x0, 1500, (64, 46, 34), ow=9)
    pen.rect(x1, y0 - 40, x1 + 34, 1500, (64, 46, 34), ow=9)
    pen.rect(x0 - 54, y0 - 76, x1 + 54, y0 - 32, (70, 50, 36), ow=9)
    pen.line([(x0 - 20, y0 - 30), (x0 - 20, 1480)], fill=(96, 70, 48), width=6)
    pen.line([(x1 + 20, y0 - 30), (x1 + 20, 1480)], fill=(96, 70, 48), width=6)
    # hanging lamp on the left wall
    pen.line([(GATE_LAMP[0], 420), (GATE_LAMP[0], 640)], fill=(20, 18, 16), width=6)
    pen.rrect(GATE_LAMP[0] - 34, 640, GATE_LAMP[0] + 34, 720, r=8, fill=(58, 50, 44), ow=7)
    pen.rrect(GATE_LAMP[0] - 26, 672, GATE_LAMP[0] + 26, 700, r=6, fill=(255, 222, 150), ow=0, outline=False)
    pen.ellipse(GATE_LAMP[0] - 14, 704, GATE_LAMP[0] + 14, 754, FLAME, ow=6)
    pen.ellipse(GATE_LAMP[0] - 6, 712, GATE_LAMP[0] + 6, 738, FLAME_CORE, outline=False)
    # floor + threshold
    pen.rect(0, 1500, W, H, (50, 44, 40), outline=False)
    pen.rect(x0 - 20, 1480, x1 + 20, 1524, (84, 86, 92), ow=7)
    pen.line([(0, 1500), (W, 1500)], fill=(22, 18, 16), width=8)
    for i in range(7):
        pen.rect(0, 1524 + 58 * i, W, 1524 + 58 * (i + 1) + 1, tuple(int(50 - 12 * i / 7.0) for _ in range(3)), outline=False)
    for _ in range(30):
        sx, sy = rng.randint(0, W), rng.randint(1540, 1900)
        rr = rng.randint(6, 18)
        pen.ellipse(sx - rr, sy - rr * 0.5, sx + rr, sy + rr * 0.5, rng.choice([(60, 52, 46), (38, 32, 28)]), outline=False)
    del rng
    return img


@lru_cache(maxsize=None)
def _hd(bg_key: str) -> Image.Image:
    return {"ghat": ghat_bg, "ghatc": ghat_close_bg, "lane": lane_bg, "courtyard": courtyard_bg, "gate": gate_bg}[bg_key]()


def restore_rect(frame: Image.Image, bg_key: str, view: View, x0: float, y0: float, x1: float, y1: float) -> Image.Image:
    """Re-paste a locked world rectangle from a background (hides whoever stands behind it)."""
    bg = _hd(bg_key)
    m = float(K)
    fx0, fy0 = view.pt(x0, y0)
    fx1, fy1 = view.pt(x1, y1)
    ix0, iy0 = max(0, int(round(fx0))), max(0, int(round(fy0)))
    ix1, iy1 = min(RW, int(round(fx1))), min(RH, int(round(fy1)))
    if ix1 <= ix0 or iy1 <= iy0:
        return frame
    wa_x = view.x + ix0 * view.w / RW
    wa_y = view.y + iy0 * view.h / RH
    wb_x = view.x + ix1 * view.w / RW
    wb_y = view.y + iy1 * view.h / RH
    crop = bg.crop((int(round(wa_x * m)), int(round(wa_y * m)), int(round(wb_x * m)), int(round(wb_y * m))))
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
    if bg_key in ("courtyard", "gate"):
        im = ImageEnhance.Brightness(im).enhance(1.18)
    return im


# ---------------------------------------------------------------------------
# Dadi
# ---------------------------------------------------------------------------

def _dadi_face(p: Pen, cx: float, cy: float, r: float, mood: str, k: float = 1.0):
    """Dadi's face on the Pen canvas. r = half face width."""
    # ears
    p.ellipse(cx - r - 6 * k, cy - 4 * k, cx - r + 14 * k, cy + 34 * k, D_SKIN, ow=6)
    p.ellipse(cx + r - 14 * k, cy - 4 * k, cx + r + 6 * k, cy + 34 * k, D_SKIN, ow=6)
    # head
    p.ellipse(cx - r, cy - r * 1.04, cx + r, cy + r * 1.0, D_SKIN, ow=8)
    # cheek hollows
    p.ellipse(cx - r * 0.78, cy + r * 0.30, cx - r * 0.40, cy + r * 0.62, D_SH, outline=False)
    p.ellipse(cx + r * 0.40, cy + r * 0.30, cx + r * 0.78, cy + r * 0.62, D_SH, outline=False)
    # white hair fringe at the temples
    p.poly([(cx - r - 2 * k, cy - r * 0.30), (cx - r * 0.76, cy - r * 0.92), (cx - r * 0.52, cy - r * 0.56),
            (cx - r * 0.72, cy + 4 * k)], D_HAIR, ow=5)
    p.poly([(cx + r + 2 * k, cy - r * 0.30), (cx + r * 0.76, cy - r * 0.92), (cx + r * 0.52, cy - r * 0.56),
            (cx + r * 0.72, cy + 4 * k)], D_HAIR, ow=5)
    # forehead wrinkles
    for i, dy in enumerate((-0.62, -0.48, -0.35)):
        w = r * (0.36 - i * 0.04)
        p.line([(cx - w, cy + r * dy), (cx + w, cy + r * dy - 4 * k)], fill=D_SH, width=int(5 * k))
    # nose
    p.line([(cx - 4 * k, cy - 6 * k), (cx - 10 * k, cy + r * 0.28)], fill=D_SH, width=int(6 * k))
    p.line([(cx - 22 * k, cy + r * 0.34), (cx + 10 * k, cy + r * 0.36)], fill=D_SH, width=int(5 * k))
    # nose ring
    p.ellipse(cx + 14 * k, cy + r * 0.28, cx + 30 * k, cy + r * 0.46, (226, 222, 210), ow=4)
    ex1, ex2 = cx - r * 0.42, cx + r * 0.42
    ey = cy - r * 0.08
    if mood == "evil":
        # narrowed crescent eyes with a bright glint
        p.line([(ex1 - 30 * k, ey + 4 * k), (ex1 + 6 * k, ey - 10 * k), (ex1 + 34 * k, ey + 2 * k)], fill=D_EYE, width=int(8 * k))
        p.line([(ex2 - 34 * k, ey + 2 * k), (ex2 - 6 * k, ey - 10 * k), (ex2 + 30 * k, ey + 4 * k)], fill=D_EYE, width=int(8 * k))
        p.ellipse(ex1 - 12 * k, ey - 2 * k, ex1 - 2 * k, ey + 8 * k, (226, 64, 54), outline=False)
        p.ellipse(ex2 + 2 * k, ey - 2 * k, ex2 + 12 * k, ey + 8 * k, (226, 64, 54), outline=False)
        p.line([(ex1 - 34 * k, ey - 34 * k), (ex1 + 26 * k, ey - 46 * k)], fill=D_HAIR, width=int(9 * k))
        p.line([(ex2 - 26 * k, ey - 46 * k), (ex2 + 34 * k, ey - 34 * k)], fill=D_HAIR, width=int(9 * k))
    elif mood == "shock":
        for ex in (ex1, ex2):
            p.ellipse(ex - 26 * k, ey - 26 * k, ex + 26 * k, ey + 26 * k, (240, 236, 224), ow=5)
            p.ellipse(ex - 9 * k, ey - 9 * k, ex + 9 * k, ey + 9 * k, D_EYE, outline=False)
        p.line([(ex1 - 26 * k, ey - 40 * k), (ex1 + 22 * k, ey - 50 * k)], fill=D_HAIR, width=int(7 * k))
        p.line([(ex2 - 22 * k, ey - 50 * k), (ex2 + 26 * k, ey - 40 * k)], fill=D_HAIR, width=int(7 * k))
    elif mood == "sad":
        for ex in (ex1, ex2):
            p.arc(ex - 24 * k, ey - 16 * k, ex + 24 * k, ey + 18 * k, 195, 345, width=int(7 * k))
        p.line([(ex1 - 26 * k, ey - 34 * k), (ex1 + 16 * k, ey - 48 * k)], fill=D_HAIR, width=int(7 * k))
        p.line([(ex2 - 16 * k, ey - 48 * k), (ex2 + 26 * k, ey - 34 * k)], fill=D_HAIR, width=int(7 * k))
    else:
        for ex in (ex1, ex2):
            p.ellipse(ex - 22 * k, ey - 16 * k, ex + 22 * k, ey + 16 * k, (238, 232, 220), ow=5)
            p.ellipse(ex - 9 * k, ey - 9 * k, ex + 9 * k, ey + 9 * k, D_EYE, outline=False)
            p.ellipse(ex - 6 * k, ey - 7 * k, ex - 2 * k, ey - 3 * k, (240, 244, 250), outline=False)
        if mood == "whisper":
            p.line([(ex1 - 26 * k, ey - 26 * k), (ex1 + 18 * k, ey - 22 * k)], fill=D_HAIR, width=int(6 * k))
            p.line([(ex2 - 18 * k, ey - 22 * k), (ex2 + 26 * k, ey - 26 * k)], fill=D_HAIR, width=int(6 * k))
        elif mood == "calm":
            p.line([(ex1 - 24 * k, ey - 26 * k), (ex1 + 20 * k, ey - 30 * k)], fill=D_HAIR, width=int(6 * k))
            p.line([(ex2 - 20 * k, ey - 30 * k), (ex2 + 24 * k, ey - 26 * k)], fill=D_HAIR, width=int(6 * k))
        else:  # stern / flat
            p.line([(ex1 - 28 * k, ey - 34 * k), (ex1 + 18 * k, ey - 22 * k)], fill=D_HAIR, width=int(7 * k))
            p.line([(ex2 - 18 * k, ey - 22 * k), (ex2 + 28 * k, ey - 34 * k)], fill=D_HAIR, width=int(7 * k))
    # mouth
    my = cy + r * 0.64
    if mood == "evil":
        # wide grin with teeth, dark corners
        p.ellipse(cx - r * 0.58, my - 26 * k, cx + r * 0.58, my + 40 * k, (30, 16, 20), ow=6)
        p.poly([(cx - r * 0.46, my - 14 * k), (cx + r * 0.46, my - 14 * k), (cx + r * 0.40, my + 6 * k),
                (cx - r * 0.40, my + 6 * k)], (232, 224, 204), ow=0, outline=False)
        for i in range(5):
            tx = cx - r * 0.32 + i * r * 0.16
            p.line([(tx, my - 14 * k), (tx, my + 6 * k)], fill=(150, 136, 120), width=int(4 * k))
        p.line([(cx - r * 0.66, my - 34 * k), (cx - r * 0.58, my + 26 * k)], fill=D_SH, width=int(6 * k))
        p.line([(cx + r * 0.66, my - 34 * k), (cx + r * 0.58, my + 26 * k)], fill=D_SH, width=int(6 * k))
    elif mood == "shock":
        p.ellipse(cx - 26 * k, my - 22 * k, cx + 26 * k, my + 34 * k, (30, 16, 20), ow=6)
    elif mood == "whisper":
        p.ellipse(cx - 18 * k, my - 8 * k, cx + 18 * k, my + 22 * k, (34, 18, 22), ow=5)
        p.line([(cx - 26 * k, my - 14 * k), (cx - 18 * k, my + 4 * k)], fill=D_SH, width=int(5 * k))
        p.line([(cx + 26 * k, my - 14 * k), (cx + 18 * k, my + 4 * k)], fill=D_SH, width=int(5 * k))
    elif mood == "sad":
        p.line([(cx - 34 * k, my + 14 * k), (cx, my - 2 * k), (cx + 34 * k, my + 14 * k)], fill=(54, 30, 30), width=int(7 * k))
    else:
        p.line([(cx - 34 * k, my + 6 * k), (cx, my + 2 * k), (cx + 34 * k, my + 6 * k)], fill=(54, 30, 30), width=int(7 * k))
    # chin wrinkles
    p.line([(cx - 30 * k, my + 44 * k), (cx, my + 50 * k), (cx + 30 * k, my + 44 * k)], fill=D_SH, width=int(5 * k))


@lru_cache(maxsize=None)
def dadi_sprite(mode: str = "stand", mood: str = "calm") -> Image.Image:
    S = 2.2
    if mode == "close":
        cw, chh = 520, 560
        img = Image.new("RGBA", (int(cw * S), int(chh * S)), (0, 0, 0, 0))
        p = Pen(img, k=S)
        # odhni backdrop
        p.rrect(16, 20, 504, 560, r=150, fill=D_SAREE, ow=9)
        p.rrect(40, 44, 480, 560, r=130, fill=D_SAREE_HI, ow=0, outline=False)
        p.rrect(56, 64, 464, 500, r=116, fill=(226, 228, 222), ow=0, outline=False)
        # neck + shoulders
        p.poly([(60, 560), (96, 470), (176, 440), (344, 440), (424, 470), (460, 560)], D_SAREE, ow=9)
        p.rect(222, 396, 300, 466, D_SKIN, ow=7)
        p.ellipse(226, 420, 296, 456, D_SH, outline=False)
        # odhni frame over the head
        p.rrect(74, 30, 446, 250, r=120, fill=D_SAREE, ow=9)
        p.poly([(74, 200), (120, 120), (126, 420), (92, 500)], D_SAREE, ow=9)
        p.poly([(446, 200), (400, 120), (394, 420), (428, 500)], D_SAREE, ow=9)
        p.line([(104, 140), (94, 470)], fill=D_SAREE_SH, width=7)
        p.line([(416, 140), (426, 470)], fill=D_SAREE_SH, width=7)
        _dadi_face(p, 260, 268, 148, mood, k=1.55)
        # odhni edge over the forehead
        p.rrect(110, 40, 410, 140, r=70, fill=D_SAREE, ow=8)
        p.line([(130, 116), (260, 142), (392, 112)], fill=D_SAREE_SH, width=7)
        return img

    # ---- standing, hunched, with a stick ----
    img = Image.new("RGBA", (int(420 * S), int(900 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    # feet
    p.ellipse(142, 850, 214, 886, D_SKIN, ow=6)
    p.ellipse(228, 850, 300, 886, D_SKIN, ow=6)
    # saree skirt
    p.poly([(140, 520), (300, 520), (326, 720), (322, 876), (286, 862), (252, 880), (214, 860), (176, 880),
            (136, 864), (118, 720)], D_SAREE, ow=9)
    p.line([(170, 540), (140, 856)], fill=D_SAREE_SH, width=6)
    p.line([(214, 540), (200, 866)], fill=D_SAREE_SH, width=6)
    p.line([(258, 540), (284, 858)], fill=D_SAREE_SH, width=6)
    p.line([(120, 858), (142, 874), (176, 862), (214, 874), (252, 862), (286, 866), (322, 858)], fill=D_BORDER, width=7)
    # stick in her right hand (viewer's right)
    p.limb([(318, 520), (352, 860)], D_STICK, width=16, ow=6)
    p.ellipse(330, 500, 358, 534, D_SKIN, ow=6)
    # hunched torso + odhni over the back
    p.poly([(118, 300), (262, 268), (336, 380), (330, 548), (110, 548), (98, 420)], D_SAREE, ow=9)
    p.poly([(124, 300), (238, 280), (270, 470), (130, 500)], D_SAREE_HI, ow=6)
    p.line([(196, 330), (180, 520)], fill=D_SAREE_SH, width=6)
    p.line([(246, 340), (276, 520)], fill=D_SAREE_SH, width=6)
    # left arm hanging, hand resting near the stick hand
    p.limb([(126, 372), (104, 480), (112, 552)], D_SAREE, width=30, ow=8)
    p.ellipse(96, 548, 136, 590, D_SKIN, ow=6)
    # head leaning forward, odhni draped on top
    p.ellipse(196, 150, 336, 310, D_SAREE, ow=9)
    p.ellipse(210, 168, 324, 300, D_HAIR, ow=0, outline=False)
    p.rrect(196, 140, 340, 250, r=70, fill=D_SAREE, ow=9)
    p.poly([(196, 220), (232, 190), (250, 330), (216, 396), (180, 320)], D_SAREE, ow=8)
    p.line([(206, 210), (196, 360)], fill=D_SAREE_SH, width=6)
    # neck
    p.rect(232, 286, 292, 336, D_SKIN, ow=6)
    _dadi_face(p, 262, 256, 62, mood, k=0.66)
    # odhni edge back over the forehead
    p.poly([(206, 200), (262, 176), (324, 196), (330, 226), (262, 204), (212, 232)], D_SAREE, ow=7)
    return img


def paste_dadi(frame, view, cx, feet, H, mode="stand", mood="calm", alpha=1.0, flip=False, rot=0.0, tint=None):
    spr = dadi_sprite(mode, mood)
    ay = 0.979 if mode == "stand" else 0.5
    if rot:
        paste_sprite_rot(frame, spr, view, cx, feet, H, angle=rot, alpha=alpha, flip=flip, anchor_y=ay, tint=tint)
    else:
        paste_sprite(frame, spr, view, cx, feet, H, alpha=alpha, flip=flip, anchor_y=ay, tint=tint)


def dadi_pt(cx, feet, H, lx, ly):
    """Standing Dadi sprite local point (420x900 canvas, feet at y=880) -> world."""
    return (cx + (lx - 210.0) * H / 900.0, feet + (ly - 880.0) * H / 900.0)


@lru_cache(maxsize=None)
def dadi_kneel_sprite(mood: str = "whisper") -> Image.Image:
    """Dadi sitting on the ground, leaning right, one hand cupped beside her mouth. Canvas 560x560."""
    S = 2.2
    img = Image.new("RGBA", (int(560 * S), int(560 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    # saree mound (seated legs)
    p.ellipse(24, 352, 440, 556, D_SAREE, ow=9)
    p.line([(120, 388), (86, 540)], fill=D_SAREE_SH, width=6)
    p.line([(196, 376), (186, 548)], fill=D_SAREE_SH, width=6)
    p.line([(270, 380), (300, 544)], fill=D_SAREE_SH, width=6)
    p.line([(54, 540), (96, 520), (150, 542), (210, 522), (270, 544), (330, 524)], fill=D_BORDER, width=7)
    # hunched back with odhni
    p.poly([(120, 360), (168, 196), (268, 128), (352, 172), (380, 320), (350, 420), (130, 436)], D_SAREE, ow=9)
    p.poly([(140, 340), (182, 206), (262, 150), (300, 190), (252, 330), (160, 396)], D_SAREE_HI, ow=6)
    p.line([(196, 250), (176, 400)], fill=D_SAREE_SH, width=6)
    p.line([(276, 210), (300, 380)], fill=D_SAREE_SH, width=6)
    # neck
    p.rect(376, 292, 440, 352, D_SKIN, ow=6)
    # head (odhni)
    p.ellipse(336, 138, 490, 306, D_SAREE, ow=9)
    _dadi_face(p, 412, 224, 58, mood, k=0.62)
    p.rrect(338, 132, 488, 220, r=46, fill=D_SAREE, ow=8)
    p.poly([(338, 196), (372, 168), (390, 300), (356, 364), (322, 290)], D_SAREE, ow=7)
    p.line([(346, 190), (334, 320)], fill=D_SAREE_SH, width=6)
    p.poly([(356, 190), (412, 166), (472, 184), (480, 214), (412, 194), (362, 220)], D_SAREE, ow=7)
    # cupped hand beside the mouth + forearm from the shoulder
    p.limb([(318, 356), (446, 380)], D_SAREE, width=30, ow=8)
    p.limb([(446, 380), (492, 286)], D_SKIN, width=22, ow=6)
    p.ellipse(474, 232, 518, 288, D_SKIN, ow=6)
    for i in range(3):
        p.line([(480 + i * 10, 238), (486 + i * 10, 214)], fill=D_SKIN, width=9)
    return img


def paste_dadi_kneel(frame, view, cx, feet, H, mood="whisper", alpha=1.0, flip=False, tint=None):
    paste_sprite(frame, dadi_kneel_sprite(mood), view, cx, feet, H, alpha=alpha, flip=flip, anchor_y=0.975, tint=tint)


def kneel_pt(cx, feet, H, lx, ly):
    """Kneeling Dadi canvas point (560x560, baseline y=556) -> world."""
    return (cx + (lx - 280.0) * H / 560.0, feet + (ly - 556.0) * H / 560.0)


# ---------------------------------------------------------------------------
# The boy (narrator)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def boy_sprite(expr: str = "neutral") -> Image.Image:
    S = 2.5
    img = Image.new("RGBA", (int(300 * S), int(640 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    # pajama legs + shoes
    p.rect(112, 470, 140, 560, B_PAJAMA, ow=6)
    p.rect(160, 470, 188, 560, B_PAJAMA, ow=6)
    p.line([(120, 500), (120, 552)], fill=B_PAJAMA_SH, width=5)
    p.line([(168, 500), (168, 552)], fill=B_PAJAMA_SH, width=5)
    p.ellipse(94, 554, 148, 594, B_SHOE, ow=6)
    p.ellipse(152, 554, 206, 594, B_SHOE, ow=6)
    # kurta hem + torso
    p.rrect(96, 380, 204, 500, r=14, fill=B_KURTA, ow=8)
    p.line([(100, 470), (200, 470)], fill=B_KURTA_SH, width=5)
    p.limb([(100, 280), (76, 356)], B_KURTA, width=32, ow=7)
    p.limb([(76, 352), (78, 424)], B_SKIN, width=22, ow=6)
    p.ellipse(64, 414, 96, 448, B_SKIN, ow=6)
    p.limb([(200, 280), (224, 356)], B_KURTA, width=32, ow=7)
    p.limb([(224, 352), (222, 424)], B_SKIN, width=22, ow=6)
    p.ellipse(206, 414, 238, 448, B_SKIN, ow=6)
    p.rrect(92, 250, 208, 408, r=26, fill=B_KURTA, ow=8)
    p.line([(150, 286), (150, 402)], fill=B_KURTA_SH, width=5)
    for yy in (322, 360):
        p.ellipse(141, yy - 6, 159, yy + 6, (228, 220, 200), ow=0, outline=False)
    p.poly([(126, 250), (150, 278), (174, 250)], (232, 222, 200), ow=5)
    # neck + ears + head
    p.rect(138, 226, 162, 260, B_SKIN, ow=5)
    p.ellipse(76, 138, 102, 176, B_SKIN, ow=6)
    p.ellipse(198, 138, 224, 176, B_SKIN, ow=6)
    p.ellipse(88, 70, 212, 238, B_SKIN, ow=8)
    # curly hair
    p.ellipse(84, 40, 216, 120, B_HAIR, ow=8)
    for cx, cy, rr in ((98, 52, 24), (132, 34, 26), (170, 32, 26), (202, 52, 24), (216, 86, 20), (84, 86, 20)):
        p.ellipse(cx - rr, cy - rr, cx + rr, cy + rr, B_HAIR, ow=6)
    p.ellipse(124, 96, 142, 112, B_SH, outline=False)
    p.ellipse(168, 96, 186, 112, B_SH, outline=False)
    # cheeks
    p.ellipse(102, 178, 128, 196, (180, 114, 82), outline=False)
    p.ellipse(172, 178, 198, 196, (180, 114, 82), outline=False)
    # eyes
    for ex in (126, 174):
        if expr == "scared":
            p.ellipse(ex - 21, 128, ex + 21, 172, (244, 240, 230), ow=5)
            p.ellipse(ex - 8, 142, ex + 8, 160, B_HAIR, outline=False)
            p.ellipse(ex - 6, 144, ex - 1, 149, (240, 244, 250), outline=False)
        elif expr == "whisper":
            p.ellipse(ex - 17, 136, ex + 17, 166, (244, 240, 230), ow=5)
            p.ellipse(ex - 7, 144, ex + 7, 160, B_HAIR, outline=False)
            p.line([(ex - 20, 128), (ex + 20, 124)], width=5)
        else:
            p.ellipse(ex - 18, 134, ex + 18, 168, (244, 240, 230), ow=5)
            p.ellipse(ex - 9, 143, ex + 9, 161, B_HAIR, outline=False)
            p.ellipse(ex - 7, 145, ex - 2, 150, (240, 244, 250), outline=False)
    if expr in ("scared", "worried"):
        p.line([(106, 122), (140, 112)], width=5)
        p.line([(160, 112), (194, 122)], width=5)
    else:
        p.line([(110, 122), (142, 122)], width=5)
        p.line([(158, 122), (190, 122)], width=5)
    p.line([(150, 166), (146, 180)], fill=B_SH, width=4)
    if expr == "scared":
        p.ellipse(138, 196, 164, 222, (64, 28, 30), ow=5)
    elif expr == "whisper":
        p.ellipse(144, 198, 160, 218, (64, 28, 30), ow=5)
    elif expr == "worried":
        p.line([(136, 210), (150, 204), (164, 210)], width=5)
    else:
        p.line([(140, 206), (164, 206)], width=5)
    return img


def paste_boy(frame, view, cx, feet, H, expr="neutral", alpha=1.0, flip=False, rot=0.0):
    if rot:
        paste_sprite_rot(frame, boy_sprite(expr), view, cx, feet, H, angle=rot, alpha=alpha, flip=flip, anchor_y=0.928)
    else:
        paste_sprite(frame, boy_sprite(expr), view, cx, feet, H, alpha=alpha, flip=flip, anchor_y=0.928)


def boy_pt(cx, feet, H, lx, ly):
    return (cx + (lx - 150.0) * H / 640.0, feet + (ly - 592.0) * H / 640.0)


# ---------------------------------------------------------------------------
# Tauji (ghost of the elder son)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def tauji_sprite(expr: str = "call") -> Image.Image:
    S = 2.2
    img = Image.new("RGBA", (int(420 * S), int(1020 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    # bare feet
    p.ellipse(140, 960, 208, 998, T_SKIN, ow=6)
    p.ellipse(222, 960, 290, 998, T_SKIN, ow=6)
    # dhoti
    p.rrect(144, 716, 280, 972, r=16, fill=T_KURTA, ow=8)
    p.line([(212, 748), (212, 960)], fill=T_KURTA_SH, width=6)
    p.line([(156, 904), (200, 904)], fill=T_KURTA_SH, width=5)
    p.line([(224, 904), (272, 904)], fill=T_KURTA_SH, width=5)
    p.line([(150, 934), (276, 934)], fill=T_KURTA_SH, width=5)
    # sleeves + forearms
    p.limb([(140, 310), (96, 450), (94, 590)], T_KURTA, width=38, ow=8)
    p.limb([(94, 580), (96, 650)], T_SKIN, width=26, ow=7)
    p.ellipse(74, 646, 118, 694, T_SKIN, ow=6)
    p.limb([(284, 310), (328, 450), (330, 590)], T_KURTA, width=38, ow=8)
    p.limb([(330, 580), (328, 650)], T_SKIN, width=26, ow=7)
    p.ellipse(306, 646, 350, 694, T_SKIN, ow=6)
    # kurta
    p.poly([(134, 272), (292, 272), (306, 440), (318, 730), (212, 760), (106, 730), (118, 440)], T_KURTA, ow=8)
    p.line([(212, 310), (212, 744)], fill=T_KURTA_SH, width=6)
    p.line([(142, 620), (130, 722)], fill=T_KURTA_SH, width=5)
    p.line([(282, 620), (294, 722)], fill=T_KURTA_SH, width=5)
    p.line([(114, 682), (310, 682)], fill=T_KURTA_SH, width=5)
    # shawl over one shoulder (viewer's left)
    p.poly([(120, 268), (172, 280), (156, 470), (126, 560), (96, 460)], T_SHAWL, ow=7)
    for i in range(4):
        p.line([(108, 330 + i * 48), (160, 342 + i * 48)], fill=(150, 126, 94), width=5)
    # collar
    p.poly([(166, 264), (212, 314), (258, 264), (236, 258), (212, 290), (188, 258)], (244, 244, 240), ow=5)
    # ears + head
    p.ellipse(100, 152, 132, 198, T_SKIN, ow=6)
    p.ellipse(292, 152, 324, 198, T_SKIN, ow=6)
    p.ellipse(112, 70, 312, 278, T_SKIN, ow=8)
    p.ellipse(130, 190, 168, 250, T_SH, outline=False)
    p.ellipse(256, 190, 294, 250, T_SH, outline=False)
    # grey hair + receding hairline
    p.rrect(104, 40, 320, 128, r=52, fill=T_HAIR, ow=8)
    p.ellipse(188, 56, 236, 96, T_SKIN, ow=0, outline=False)
    p.line([(132, 96), (180, 84)], fill=(150, 152, 156), width=5)
    p.line([(244, 84), (292, 96)], fill=(150, 152, 156), width=5)
    for ex in (162, 262):
        # hollow dark eyes with a pale glint
        p.ellipse(ex - 26, 146, ex + 26, 190, (18, 220 // 10, 34), outline=False)
        p.ellipse(ex - 22, 150, ex + 22, 186, T_EYE, ow=5)
        p.ellipse(ex - 6, 160, ex + 6, 174, G_EYE, outline=False)
        p.line([(ex - 28, 136), (ex + 26, 132)], fill=T_HAIR, width=6)
    p.line([(212, 180), (204, 206)], fill=T_SH, width=5)
    # grey moustache
    p.poly([(164, 220), (212, 204), (260, 220), (256, 242), (212, 228), (168, 242)], T_HAIR, ow=6)
    if expr == "call":
        p.ellipse(188, 240, 236, 278, (20, 16, 26), ow=6)
        p.rrect(198, 262, 226, 274, r=4, fill=(120, 130, 150), ow=3)
    elif expr == "ask":
        p.ellipse(190, 244, 234, 272, (20, 16, 26), ow=6)
    elif expr == "sad":
        p.line([(188, 262), (212, 266), (236, 262)], width=6)
    else:
        p.line([(192, 256), (232, 256)], width=5)
    return img


def paste_tauji(frame, view, cx, feet, H, expr="call", alpha=1.0, flip=False, rot=0.0, tint=None, glow=0.0):
    spr = tauji_sprite(expr)
    if glow > 0:
        # soft pale halo behind the ghost
        from PIL import ImageFilter as _IF
        halo = _tint(spr.resize((spr.width // 4, spr.height // 4), Image.LANCZOS), (150, 210, 255), alpha=0.55 * glow)
        halo = halo.filter(_IF.GaussianBlur(10))
        fx, fy = view.pt(cx, feet)
        hw = H * view.s * (spr.width / spr.height) * 1.25
        hh = H * view.s * 1.2
        halo = halo.resize((max(2, int(hw)), max(2, int(hh))), Image.BILINEAR)
        frame.paste(halo, (int(fx - hw / 2), int(fy - hh * 0.86)), halo)
    if rot:
        paste_sprite_rot(frame, spr, view, cx, feet, H, angle=rot, alpha=alpha, flip=flip, anchor_y=0.961, tint=tint)
    else:
        paste_sprite(frame, spr, view, cx, feet, H, alpha=alpha, flip=flip, anchor_y=0.961, tint=tint)


def tauji_pt(cx, feet, H, lx, ly):
    """Tauji sprite local point (420x1020 canvas, feet at y=998) -> world."""
    return (cx + (lx - 210.0) * H / 1020.0, feet + (ly - 998.0) * H / 1020.0)


# ---------------------------------------------------------------------------
# The village dead (crowd ghosts)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def ghost_sprite(variant: int = 0, mood: str = "ask") -> Image.Image:
    """Pale shroud ghost. Canvas 320x800. Variants: 0 man, 1 woman (long hair), 2 old man, 3 man (dhoti)."""
    S = 2.0
    img = Image.new("RGBA", (int(320 * S), int(800 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    # shroud body
    p.poly([(96, 240), (224, 240), (270, 520), (286, 770), (250, 790), (214, 772), (176, 792), (138, 772),
            (102, 790), (34, 770), (50, 520)], G_PALE, ow=8)
    p.line([(112, 280), (74, 766)], fill=G_SH, width=6)
    p.line([(208, 280), (246, 766)], fill=G_SH, width=6)
    p.line([(160, 400), (160, 780)], fill=G_SH, width=6)
    # arms hanging
    p.limb([(98, 280), (66, 430), (64, 556)], G_PALE, width=26, ow=7)
    p.ellipse(46, 552, 86, 604, G_PALE, ow=6)
    p.limb([(222, 280), (254, 430), (256, 556)], G_PALE, width=26, ow=7)
    p.ellipse(234, 552, 274, 604, G_PALE, ow=6)
    # neck + head
    p.rect(146, 212, 174, 250, G_SH, ow=5)
    p.ellipse(110, 96, 210, 226, G_PALE, ow=8)
    if variant == 1:
        # woman: long black hair down both sides
        p.rrect(96, 54, 224, 470, r=64, fill=G_HAIR, ow=8)
        p.ellipse(112, 90, 208, 222, G_PALE, ow=8)
        p.poly([(106, 110), (144, 100), (150, 330), (120, 400), (98, 300)], G_HAIR, ow=7)
        p.poly([(214, 110), (178, 100), (172, 330), (200, 400), (222, 300)], G_HAIR, ow=7)
        p.ellipse(214, 60, 240, 84, G_PALE, outline=False)
    elif variant == 2:
        # old man: white hair + white beard
        p.rrect(100, 46, 220, 122, r=44, fill=(200, 204, 208), ow=7)
        p.poly([(116, 180), (160, 196), (204, 180), (216, 300), (160, 350), (104, 300)], (200, 204, 208), ow=7)
    else:
        # short hair
        p.rrect(104, 50, 216, 122, r=42, fill=G_HAIR, ow=7)
    # sunken dark eyes with glowing points
    for ex in (138, 180):
        p.ellipse(ex - 15, 132, ex + 15, 162, (16, 20, 30), outline=False)
        p.ellipse(ex - 6, 141, ex + 6, 153, G_EYE, outline=False)
        p.line([(ex - 16, 122), (ex + 14, 118)], fill=G_HAIR, width=5)
    if variant != 2:
        if mood == "ask":
            p.ellipse(148, 178, 172, 200, (22, 22, 34), ow=5)
        else:
            p.line([(150, 190), (172, 190)], fill=(40, 40, 56), width=6)
    else:
        p.ellipse(148, 182, 172, 202, (22, 22, 34), ow=5)
    return img


def paste_ghost(frame, view, cx, feet, H, variant=0, mood="ask", alpha=1.0, tint=None, flip=False):
    paste_sprite(frame, ghost_sprite(variant, mood), view, cx, feet, H, alpha=alpha, flip=flip,
                 anchor_y=0.985, tint=tint if tint else (0.86, 0.92, 1.0))


def ghost_pt(cx, feet, H, lx, ly):
    return (cx + (lx - 160.0) * H / 800.0, feet + (ly - 790.0) * H / 800.0)


# ---------------------------------------------------------------------------
# Corpse on a bamboo bier
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def bier_sprite() -> Image.Image:
    """Bamboo bier frame seen from the side (canvas 760x130)."""
    S = 2.0
    img = Image.new("RGBA", (int(760 * S), int(130 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    p.rrect(4, 26, 756, 46, r=8, fill=(150, 124, 72), ow=6)
    p.line([(12, 34), (748, 34)], fill=(186, 158, 96), width=5)
    p.rrect(4, 74, 756, 96, r=8, fill=(128, 104, 60), ow=6)
    p.line([(12, 84), (748, 84)], fill=(170, 144, 88), width=5)
    for x in range(40, 740, 74):
        p.rrect(x, 16, x + 22, 106, r=6, fill=(140, 114, 66), ow=6)
    for x in (26, 706):
        p.rrect(x, 10, x + 34, 122, r=8, fill=(158, 130, 76), ow=6)
        p.line([(x + 10, 22), (x + 10, 110)], fill=(196, 166, 100), width=4)
    return img


@lru_cache(maxsize=None)
def corpse_sprite() -> Image.Image:
    """Body covered in a white cloth on the bier; head at the RIGHT end. Canvas 760x280."""
    S = 2.0
    img = Image.new("RGBA", (int(760 * S), int(280 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    # pillow cloth
    p.rrect(556, 114, 742, 232, r=34, fill=CLOTH_SH, ow=7)
    # cloth over the body (head end at right x~600, feet bump at left)
    p.poly([(46, 140), (150, 84), (330, 68), (520, 66), (620, 86), (668, 140), (676, 208), (610, 242),
            (360, 252), (120, 246), (54, 210)], CLOTH, ow=8)
    p.ellipse(30, 128, 132, 228, CLOTH, ow=8)   # feet bump
    for i in range(6):
        xx = 130 + i * 74
        p.line([(xx, 92 + (i % 2) * 6), (xx - 16 + (i % 3) * 10, 238)], fill=CLOTH_SH, width=5)
    p.line([(80, 128), (240, 100), (420, 100)], fill=(250, 250, 246), width=6)
    p.line([(60, 196), (330, 216), (600, 206)], fill=CLOTH_SH, width=5)
    # head on the pillow (face up, eyes closed)
    p.ellipse(574, 122, 706, 232, T_SKIN, ow=8)
    p.rrect(578, 112, 704, 154, r=26, fill=T_HAIR, ow=7)
    p.ellipse(700, 168, 724, 194, T_SKIN, ow=5)
    p.arc(602, 160, 642, 180, 200, 340, fill=(40, 40, 54), width=6)
    p.arc(654, 160, 694, 180, 200, 340, fill=(40, 40, 54), width=6)
    p.line([(598, 152), (642, 150)], fill=T_HAIR, width=5)
    p.line([(654, 150), (698, 152)], fill=T_HAIR, width=5)
    p.poly([(606, 190), (640, 178), (678, 190), (672, 204), (640, 192), (612, 204)], T_HAIR, ow=5)
    p.line([(634, 202), (650, 202)], fill=(52, 34, 40), width=5)
    p.line([(650, 210), (652, 232)], fill=T_SH, width=5)
    # cloth edge folded under the chin
    p.poly([(540, 150), (590, 120), (608, 236), (556, 250)], CLOTH, ow=7)
    return img


def paste_corpse(frame, view, cx, cy, w, angle=0.0, alpha=1.0):
    h = w * 280.0 / 760.0
    paste_rect_sprite(frame, corpse_sprite(), view, cx - w / 2.0, cy - h / 2.0, w, h, angle=angle, alpha=alpha)


def paste_bier(frame, view, cx, cy, w, angle=0.0, alpha=1.0):
    h = w * 130.0 / 760.0
    paste_rect_sprite(frame, bier_sprite(), view, cx - w / 2.0, cy - h / 2.0, w, h, angle=angle, alpha=alpha)


def corpse_ear_pt(cx, cy, w):
    """World point of the corpse's ear (right end, top side) when the body is at (cx, cy) width w."""
    return (cx + w * (598.0 - 380.0) / 760.0, cy + w * (142.0 - 140.0) / 760.0)


# ---------------------------------------------------------------------------
# Props: diya, gate leaves
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def diya_sprite() -> Image.Image:
    S = 3.0
    img = Image.new("RGBA", (int(130 * S), int(130 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    p.poly([(18, 78), (112, 78), (98, 116), (32, 116)], (150, 82, 52), ow=7)
    p.ellipse(16, 64, 114, 94, (168, 96, 60), ow=7)
    p.ellipse(40, 70, 90, 86, (110, 62, 42), outline=False)
    p.poly([(65, 14), (88, 54), (80, 74), (50, 74), (42, 54)], FLAME, ow=6)
    p.poly([(65, 34), (78, 58), (72, 70), (58, 70), (52, 58)], FLAME_CORE, outline=False)
    return img


@lru_cache(maxsize=None)
def gate_leaf(flip: bool = False) -> Image.Image:
    """One heavy wooden gate leaf, hinge on the LEFT edge. Canvas 350x1040."""
    S = 2.0
    img = Image.new("RGBA", (int(350 * S), int(1040 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    p.rect(4, 4, 346, 1036, (70, 50, 34), ow=9)
    for x in (74, 144, 214, 284):
        p.line([(x, 10), (x, 1030)], fill=(44, 30, 20), width=7)
    for x in (36, 106, 176, 246, 316):
        p.line([(x - 12, 16), (x - 12, 1024)], fill=(104, 76, 50), width=5)
    for y in (120, 500, 900):
        p.rect(8, y - 22, 342, y + 22, (44, 42, 46), ow=7)
        for bx in (40, 110, 180, 250, 316):
            p.ellipse(bx - 9, y - 9, bx + 9, y + 9, (96, 92, 96), ow=4)
    # iron ring handle near the meeting edge
    p.arc(240, 470, 320, 550, 0, 360, fill=(30, 28, 32), width=12)
    p.ellipse(272, 440, 298, 466, (60, 56, 60), ow=5)
    # scratches + damp stain
    p.line([(40, 320), (126, 360)], fill=(96, 68, 46), width=5)
    p.line([(180, 700), (270, 740)], fill=(96, 68, 46), width=5)
    p.ellipse(60, 780, 190, 880, (52, 36, 26), outline=False)
    if flip:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    return img


def paste_gate(frame, view, openness=0.0, alpha=1.0):
    """Draw the two door leaves in the doorway of gate_bg(); openness 0..1."""
    x0, y0, x1, y1 = GATE_DOOR
    dw = (x1 - x0) / 2.0
    dh = y1 - y0
    lw = dw * (1.0 - 0.86 * openness)
    # left leaf: hinged at x0, right edge moves left
    paste_rect_sprite(frame, gate_leaf(False), view, x0, y0, lw, dh, alpha=alpha)
    # right leaf: hinged at x1, left edge moves right
    paste_rect_sprite(frame, gate_leaf(True), view, x1 - lw, y0, lw, dh, alpha=alpha)
