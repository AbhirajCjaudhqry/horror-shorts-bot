"""Art engine for "बिस्तर के नीचे क्या था?" (What was under the bed?)

One locked bedroom at night: a bed with a dark gap underneath, a door that
opens by itself, a study table with a lamp, a wall clock at 3:00 and a
garlanded photo of Chizu. Cast: Rohan (same hero as the earlier episodes),
Chizu (his little sister's ghost, white frock, two plaits), the black woman
(tall, long wet hair, trailing black saree) and a rag doll.

Everything is flat 2D cut-out cartoon drawn in code with Pillow.
World coordinates are 1080x1920 logical; static backgrounds are drawn at 3x.
"""
import math
import random
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps, ImageFilter

from .cartoon import BLACK, Pen
from .settings import TMP_DIR, FONT_DIR
from .wardrobe_art import (  # noqa: F401
    W, H, RW, RH, K, View, ease, ease_out, prog, lerp,
    rohan_sprite, apply_cinematic_fx, flashlight_cone, flash_white, fade_dark,
    paste_sprite, paste_sprite_squash, paste_rect_sprite, paste_limb, paste_hand, paste_arm,
    _resize_cached, _tint, _style_sprite,
    SKIN, SKIN_SHADE, SHIRT, SHIRT_SHADE, PANTS, FOOT,
)
from .tv_art import warm_light, tint_screen_light  # noqa: F401

# ---------------------------------------------------------------------------
# Locked room coordinates
# ---------------------------------------------------------------------------
FLOOR_Y = 1460
WIN = (64, 226, 308, 600)
CLOCK_CX, CLOCK_CY, CLOCK_R = 430, 190, 58
PHOTO_RECT = (604.0, 244.0, 144.0, 196.0)
PHOTO_C = (676.0, 342.0)
DOOR_X0, DOOR_X1, DOOR_TOP, DOOR_BOT = 588.0, 772.0, 760.0, 1460.0
BED_X0, BED_X1 = 104.0, 700.0
BED_TOP = 1128.0
MATT_BOT = 1284.0
RAIL_BOT = 1322.0
GAP = (158.0, 1322.0, 646.0, 1460.0)          # dark opening under the bed
DOLL_HOME = (516.0, 1452.0)
TABLE_RECT = (800.0, 1396.0, 280.0, 304.0)

# Palette
WALL = (42, 50, 72)
WALL_STRIPE = (37, 44, 64)
WALL_TOP = (29, 35, 53)
FLOOR = (58, 42, 38)
FLOOR_LINE = (40, 30, 28)
WOOD = (112, 74, 46)
WOOD_DARK = (82, 54, 36)
WOOD_LIGHT = (144, 100, 62)
SHEET = (168, 166, 156)
SHEET_SH = (132, 132, 124)
PILLOW = (194, 186, 168)
BLANKET = (38, 86, 94)
BLANKET_DK = (28, 64, 72)
BLANKET_HI = (60, 112, 118)

# Chizu (ghost girl)
CH_SKIN = (204, 218, 230)
CH_SH = (164, 182, 204)
CH_HAIR = (20, 18, 28)
CH_FROCK = (226, 232, 232)
CH_FSH = (178, 192, 200)
RIBBON = (176, 52, 52)
TEAR = (150, 200, 244)
EYE_DARK = (12, 10, 18)

# The black woman
KS_SKIN = (158, 170, 186)
KS_SH = (116, 128, 148)
SAREE = (18, 16, 26)
SAREE_HI = (46, 42, 64)
KS_HAIR = (9, 9, 15)
KS_HAIR_HI = (58, 72, 104)
EYE_RED = (204, 72, 64)

# Doll
DOLL_FROCK = (176, 48, 44)
DOLL_FSH = (128, 32, 34)
DOLL_SKIN = (222, 206, 186)
DOLL_HAIR = (92, 58, 40)

ASSET_DIR = TMP_DIR / "bed_assets"
ASSET_DIR.mkdir(parents=True, exist_ok=True)

SPRITE_SCALE = 2.5


def V(x: float, y: float, w: float) -> View:
    """Clamped 9:16 camera view that always stays inside the 1080x1920 world."""
    w = min(1080.0, max(240.0, float(w)))
    h = w * 16.0 / 9.0
    x = min(max(0.0, float(x)), 1080.0 - w)
    y = min(max(0.0, float(y)), 1920.0 - h)
    return View(x, y, w)


# ---------------------------------------------------------------------------
# Room background
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def world_bg() -> Image.Image:
    img = Image.new("RGB", (W * K, H * K), (30, 30, 44))
    pen = Pen(img, k=float(K))
    rng = random.Random(41)

    # Wall + wallpaper stripes
    pen.rect(0, 0, W, FLOOR_Y, WALL, outline=False)
    for x in range(46, W, 86):
        pen.rect(x, 0, x + 22, FLOOR_Y - 40, WALL_STRIPE, outline=False)
    pen.rect(0, 0, W, 62, WALL_TOP, outline=False)
    pen.rect(0, FLOOR_Y - 42, W, FLOOR_Y, WALL_TOP, ow=0, outline=False)
    pen.line([(0, FLOOR_Y - 42), (W, FLOOR_Y - 42)], width=6)
    # faint stains
    pen.poly([(742, 860), (800, 836), (846, 900), (800, 980), (750, 950)], (38, 46, 68), ow=0, outline=False)
    pen.ellipse(360, 620, 470, 720, (38, 46, 68), outline=False)

    # Floor with wooden planks
    pen.rect(0, FLOOR_Y, W, H, FLOOR, outline=False)
    pen.line([(0, FLOOR_Y), (W, FLOOR_Y)], width=8)
    for i, y in enumerate(range(FLOOR_Y + 74, H, 74)):
        pen.line([(0, y), (W, y)], fill=FLOOR_LINE, width=5)
        off = 90 if i % 2 else 0
        for x in range(off, W, 300):
            pen.line([(x, y), (x, y + 74)], fill=FLOOR_LINE, width=4)
    # cold moonlight from the window
    pen.poly([(90, FLOOR_Y + 6), (300, FLOOR_Y + 6), (540, 1880), (200, 1896)], (62, 72, 96), outline=False)
    pen.poly([(140, FLOOR_Y + 6), (164, FLOOR_Y + 6), (380, 1884), (336, 1888)], (46, 56, 80), outline=False)
    pen.poly([(218, FLOOR_Y + 6), (242, FLOOR_Y + 6), (462, 1876), (416, 1882)], (46, 56, 80), outline=False)

    # Rug at the foot of the bed
    pen.rrect(30, 1530, 716, 1836, r=22, fill=(78, 46, 46), ow=7)
    pen.rrect(58, 1556, 688, 1810, r=14, fill=(96, 52, 52), ow=4)
    for x in (140, 258, 376, 494, 610):
        pen.poly([(x, 1620), (x + 38, 1670), (x, 1720), (x - 38, 1670)], (122, 68, 60), ow=4)
    pen.line([(74, 1790), (672, 1790)], fill=(126, 76, 64), width=5)

    # ---------------- Window (left) ----------------
    wx0, wy0, wx1, wy1 = WIN
    pen.rect(wx0 - 18, wy0 - 18, wx1 + 18, wy1 + 18, WOOD, ow=8)
    pen.rect(wx0, wy0, wx1, wy1, (14, 20, 52), ow=6)
    pen.ellipse(212, 280, 276, 344, (246, 240, 202), ow=6)      # moon
    pen.ellipse(232, 300, 250, 316, (224, 212, 166), outline=False)
    pen.ellipse(254, 322, 268, 334, (224, 212, 166), outline=False)
    for _ in range(14):
        sx, sy = rng.randint(wx0 + 12, wx1 - 12), rng.randint(wy0 + 12, wy0 + 250)
        if 204 < sx < 284 and 272 < sy < 352:
            continue
        rr = rng.choice([2, 2, 3])
        pen.ellipse(sx - rr, sy - rr, sx + rr, sy + rr, (238, 234, 214), outline=False)
    pen.line([((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], width=8)
    pen.line([(wx0, wy0 + 186), (wx1, wy0 + 186)], width=8)
    pen.rect(wx0 - 30, wy1 + 14, wx1 + 30, wy1 + 42, WOOD_LIGHT, ow=7)   # sill
    pen.line([(wx0 - 46, wy0 - 32), (wx1 + 50, wy0 - 32)], fill=(58, 44, 36), width=10)
    pen.ellipse(wx0 - 58, wy0 - 44, wx0 - 34, wy0 - 20, (160, 120, 62), ow=5)
    pen.ellipse(wx1 + 38, wy0 - 44, wx1 + 62, wy0 - 20, (160, 120, 62), ow=5)
    # mustard curtains
    pen.poly([(wx0 - 44, wy0 - 24), (wx0 + 40, wy0 - 24), (wx0 + 22, 510), (wx0 + 16, 706), (wx0 - 44, 706)], (132, 104, 54), ow=7)
    pen.poly([(wx1 - 32, wy0 - 24), (wx1 + 46, wy0 - 24), (wx1 + 46, 706), (wx1 - 26, 706), (wx1 - 34, 510)], (132, 104, 54), ow=7)
    for y in (410, 520, 630):
        pen.line([(wx0 - 30, y), (wx0 + 12, y + 14)], fill=(92, 70, 36), width=4)
        pen.line([(wx1 - 18, y), (wx1 + 34, y + 12)], fill=(92, 70, 36), width=4)

    # ---------------- Wall clock (3:00) ----------------
    ccx, ccy, cr = CLOCK_CX, CLOCK_CY, CLOCK_R
    pen.ellipse(ccx - cr - 11, ccy - cr - 11, ccx + cr + 11, ccy + cr + 11, (86, 58, 38), ow=8)
    pen.ellipse(ccx - cr + 6, ccy - cr + 6, ccx + cr - 6, ccy + cr - 6, (232, 224, 202), ow=5)
    for i in range(12):
        ang = math.radians(i * 30)
        r0 = cr - 18 if i % 3 == 0 else cr - 12
        r1 = cr - 7
        pen.line([(ccx + math.sin(ang) * r0, ccy - math.cos(ang) * r0),
                  (ccx + math.sin(ang) * r1, ccy - math.cos(ang) * r1)], width=5 if i % 3 == 0 else 3)
    pen.line([(ccx, ccy), (ccx, ccy - cr + 18)], width=7)
    pen.line([(ccx, ccy), (ccx + cr - 24, ccy)], width=10)
    pen.ellipse(ccx - 7, ccy - 7, ccx + 7, ccy + 7, (150, 110, 54), ow=4)

    # ---------------- Garlanded memorial photo of Chizu ----------------
    px, py, pw, ph = PHOTO_RECT
    pen.rrect(px - 10, py - 10, px + pw + 10, py + ph + 10, r=10, fill=(104, 68, 42), ow=8)
    pen.rrect(px, py, px + pw, py + ph, r=6, fill=(74, 50, 34), ow=5)
    # sepia portrait inside the frame
    iw, ih = int(round(124 * K)), int(round(162 * K))
    portrait = Image.new("RGB", (iw, ih), (170, 148, 114))
    dp = ImageDraw.Draw(portrait)
    dp.rectangle((0, int(ih * 0.70), iw, ih), fill=(126, 102, 76))
    dp.rectangle((int(iw * 0.10), int(ih * 0.12), int(iw * 0.38), int(ih * 0.44)), fill=(146, 124, 96))
    cg = _sepia(_chizu_px(int(ih * 0.88), "stand"))
    portrait.paste(cg, (int(iw * 0.52 - cg.width / 2), int(ih * 0.99 - cg.height)), cg)
    img.paste(portrait, (int((px + 10) * K), int((py + 14) * K)))
    # glass shine
    pen.line([(px + 18, py + 96), (px + 36, py + 26)], fill=(226, 214, 190), width=6)
    # marigold garland over the top and sides of the frame
    gems = []
    for i in range(9):
        gx = px - 4 + (pw + 8) * i / 8.0
        gy = py - 16 + 7 * math.sin(i * 1.3)
        gems.append((gx, gy))
    for i in range(5):
        gems.append((px - 12 - 3 * math.sin(i * 1.1), py + 8 + i * 22))
        gems.append((px + pw + 12 + 3 * math.sin(i * 1.1), py + 8 + i * 22))
    for i, (gx, gy) in enumerate(gems):
        col = (216, 128, 52) if i % 2 == 0 else (232, 186, 70)
        pen.ellipse(gx - 9, gy - 9, gx + 9, gy + 9, col, ow=4)

    # ---------------- Door (back right) ----------------
    pen.rect(DOOR_X0 - 18, DOOR_TOP - 20, DOOR_X1 + 18, DOOR_BOT + 6, WOOD_DARK, ow=8)
    pen.rect(DOOR_X0, DOOR_TOP, DOOR_X1, DOOR_BOT, (11, 12, 22), ow=6)
    # cold corridor hints inside the opening
    pen.rect(DOOR_X0 + 18, DOOR_TOP + 90, DOOR_X1 - 18, DOOR_TOP + 112, (24, 28, 46), outline=False)
    pen.rect(DOOR_X0 + 18, DOOR_TOP + 250, DOOR_X1 - 18, DOOR_TOP + 268, (20, 24, 40), outline=False)
    pen.rect(DOOR_X0 + 30, DOOR_TOP + 210, DOOR_X1 - 30, DOOR_TOP + 420, (16, 20, 36), outline=False)
    pen.rect(DOOR_X0 + 14, DOOR_BOT - 8, DOOR_X1 - 14, DOOR_BOT + 2, (36, 34, 44), outline=False)

    # ---------------- Bed (center left) ----------------
    # shadow under bed
    pen.ellipse(60, 1436, 730, 1516, (24, 20, 24), outline=False)
    # headboard
    pen.rrect(84, 964, 138, FLOOR_Y + 2, r=18, fill=WOOD, ow=8)
    pen.rrect(96, 990, 126, 1300, r=10, fill=(96, 62, 40), ow=5)
    pen.ellipse(86, 946, 136, 996, WOOD_LIGHT, ow=7)
    # dark gap under the bed
    pen.rect(BED_X0, RAIL_BOT, BED_X1, FLOOR_Y, (8, 8, 14), ow=6)
    pen.rect(GAP[0], RAIL_BOT + 4, GAP[2], FLOOR_Y, (10, 10, 16), ow=0, outline=False)
    # dust hint inside the gap
    for dx, dy, dr in ((250, 1436, 10), (300, 1440, 8), (596, 1438, 9)):
        pen.ellipse(dx - dr, dy - dr * 0.5, dx + dr, dy + dr * 0.5, (30, 30, 42), outline=False)
    # legs
    pen.rect(112, RAIL_BOT, 158, FLOOR_Y, WOOD_DARK, ow=7)
    pen.rect(646, RAIL_BOT, 692, FLOOR_Y, WOOD_DARK, ow=7)
    # mattress
    pen.rrect(104, BED_TOP, 700, MATT_BOT, r=26, fill=SHEET, ow=8)
    pen.line([(120, BED_TOP + 42), (690, BED_TOP + 42)], fill=SHEET_SH, width=5)
    pen.line([(120, BED_TOP + 108), (690, BED_TOP + 108)], fill=(150, 148, 140), width=4)
    # pillow
    pen.rrect(140, 1098, 302, 1182, r=30, fill=PILLOW, ow=8)
    pen.line([(176, 1118), (262, 1152)], fill=(160, 152, 134), width=5)
    pen.line([(196, 1162), (268, 1132)], fill=(160, 152, 134), width=4)
    # side rail
    pen.rrect(104, MATT_BOT, 700, RAIL_BOT, r=8, fill=WOOD, ow=8)
    pen.line([(120, MATT_BOT + 12), (686, MATT_BOT + 12)], fill=WOOD_LIGHT, width=5)
    # blanket over the mattress, hanging down the front
    pen.poly([(300, BED_TOP - 2), (700, BED_TOP - 2), (702, MATT_BOT - 6), (694, 1378),
              (620, 1362), (530, 1382), (440, 1360), (356, 1376), (304, 1352), (296, MATT_BOT - 8)],
             BLANKET, ow=8)
    pen.poly([(310, BED_TOP + 26), (696, BED_TOP + 26), (696, BED_TOP + 58), (310, BED_TOP + 58)], (48, 98, 104), ow=5)
    pen.line([(400, BED_TOP + 70), (392, 1352)], fill=BLANKET_DK, width=5)
    pen.line([(492, BED_TOP + 66), (486, 1368)], fill=BLANKET_DK, width=5)
    pen.line([(586, BED_TOP + 68), (590, 1352)], fill=BLANKET_DK, width=5)
    pen.line([(652, BED_TOP + 64), (664, 1356)], fill=BLANKET_HI, width=4)
    pen.line([(330, 1318), (690, 1318)], fill=BLANKET_HI, width=4)
    pen.ellipse(486, BED_TOP + 82, 494, BED_TOP + 90, (150, 176, 150), ow=0, outline=False)

    # ---------------- Study table (right foreground) ----------------
    tx, ty, tw, th = TABLE_RECT
    pen.ellipse(tx + 6, ty + th - 10, tx + tw + 10, ty + th + 44, (26, 20, 22), outline=False)
    pen.rrect(tx, ty, tx + tw + 40, ty + 44, r=8, fill=WOOD_LIGHT, ow=8)
    pen.rect(tx + 18, ty + 44, tx + 50, ty + th + 30, WOOD_DARK, ow=7)
    pen.rect(tx + 118, ty + 94, tx + 126, ty + th + 24, (90, 60, 40), ow=5)
    pen.rrect(tx + 136, ty + 60, tx + tw + 24, ty + th + 26, r=8, fill=(74, 50, 36), ow=7)
    # books on the table
    for i, col in enumerate(((64, 86, 112), (128, 64, 58), (92, 104, 70))):
        pen.rrect(tx + 20 + i * 6, ty - 16 - i * 18, tx + 124 - i * 6, ty + 4 - i * 18, r=5, fill=col, ow=5)
    # table lamp (off/shade; the scene adds its glow)
    pen.ellipse(tx + 166, ty - 12, tx + 248, ty + 16, (58, 52, 56), ow=6)
    pen.rect(tx + 200, ty - 110, tx + 216, ty - 8, (72, 64, 66), ow=5)
    pen.poly([(tx + 152, ty - 158), (tx + 262, ty - 158), (tx + 286, ty - 82), (tx + 128, ty - 82)], (196, 154, 84), ow=7)
    pen.line([(tx + 160, ty - 146), (tx + 254, ty - 146)], fill=(240, 208, 140), width=5)

    # cobweb in the top-right corner
    for i in range(4):
        rr = 40 + i * 34
        pen.arc(W - rr, -rr + 20, W + rr, rr + 20, 92, 182, fill=(70, 78, 96), width=3)
    pen.line([(W - 150, 14), (W, 168)], fill=(70, 78, 96), width=3)
    pen.line([(W - 110, 40), (W - 30, 150)], fill=(70, 78, 96), width=3)

    del rng
    return img


# ---------------------------------------------------------------------------
# Under-bed world (the view from inside the gap under the bed)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def gap_bg() -> Image.Image:
    img = Image.new("RGB", (W * K, H * K), (14, 14, 22))
    pen = Pen(img, k=float(K))
    rng = random.Random(77)

    # floor (perspective planks)
    pen.rect(0, 1240, W, H, (34, 28, 30), outline=False)
    for i, y in enumerate((1300, 1364, 1444, 1544, 1660, 1800, 1902)):
        pen.line([(0, y), (W, y)], fill=(20, 16, 18), width=5 if i else 7)
    for x in (40, 220, 400, 590, 760, 940, 1060):
        pen.poly([(540 + (x - 540) * 0.16, 1240), (540 + (x - 540) * 0.20, 1240),
                  (x - 4, H), (x + 4, H)], (22, 18, 20), ow=0, outline=False)
    pen.poly([(0, 1240), (W, 1240), (W, 1290), (0, 1290)], (24, 20, 22), ow=0, outline=False)
    pen.line([(0, 1240), (W, 1240)], fill=(8, 8, 12), width=8)

    # back wall in shadow
    pen.rect(0, 300, W, 1240, (17, 18, 28), outline=False)
    for x in range(60, W, 92):
        pen.rect(x, 300, x + 20, 1240, (20, 21, 33), outline=False)
    pen.ellipse(120, 700, 330, 900, (13, 14, 22), outline=False)
    pen.ellipse(680, 520, 930, 760, (13, 14, 22), outline=False)
    # damp stains
    for _ in range(5):
        sx, sy = rng.randint(160, 900), rng.randint(420, 1100)
        pen.ellipse(sx - 40, sy - 22, sx + 40, sy + 22, (14, 15, 23), outline=False)

    # low dark wood ceiling (the underside of the bed)
    pen.rect(0, 0, W, 300, (32, 24, 24), outline=False)
    for y, hgt in ((24, 46), (132, 54), (252, 48)):
        pen.rect(0, y, W, y + hgt, (44, 32, 30), ow=6)
        for x in range(70, W, 260):
            pen.ellipse(x, y + hgt // 2, x + 8, y + hgt // 2 + 8, (24, 18, 18), outline=False)
    pen.rect(0, 0, W, 22, (16, 12, 14), outline=False)
    pen.line([(0, 300), (W, 300)], fill=(8, 8, 12), width=8)

    # bed leg post at the left
    pen.rect(0, 0, 94, H, (32, 24, 24), ow=8)
    for x in (26, 60):
        pen.line([(x, 40), (x + 6, 1880)], fill=(22, 16, 16), width=5)
    pen.rect(0, 0, 94, 26, (18, 13, 15), ow=0, outline=False)

    # cold light coming from the gap mouth at the right
    for i in range(12):
        t = i / 11.0
        x0 = 1000 + i * 7
        col = (int(30 + 32 * t), int(36 + 36 * t), int(54 + 44 * t))
        pen.rect(x0, 300, min(W, x0 + 8), H, col, ow=0, outline=False)
    pen.rect(998, 300, 1004, H, (12, 12, 20), ow=0, outline=False)

    # cobwebs in the back-left corner
    for i in range(4):
        rr = 60 + i * 46
        pen.arc(-rr, 300 - rr + 50, rr, 300 + rr + 50, 0, 92, fill=(58, 66, 84), width=3)
    pen.line([(0, 310), (190, 480)], fill=(58, 66, 84), width=3)
    pen.line([(46, 300), (150, 430)], fill=(58, 66, 84), width=3)

    # dust bunnies + forgotten slipper on the floor
    for dx, dy, dr in ((210, 1420, 34), (300, 1444, 24), (880, 1500, 30), (160, 1600, 40)):
        pen.ellipse(dx - dr, dy - dr * 0.42, dx + dr, dy + dr * 0.42, (50, 48, 58), ow=5)
        pen.ellipse(dx - dr * 0.4, dy - dr * 0.3, dx - dr * 0.1, dy - dr * 0.16, (66, 64, 76), outline=False)
    pen.poly([(760, 1320), (880, 1306), (906, 1340), (868, 1368), (770, 1362)], (84, 56, 46), ow=6)
    pen.line([(800, 1322), (846, 1316)], fill=(134, 96, 70), width=4)

    del rng
    return img


@lru_cache(maxsize=None)
def _hd(bg_key: str) -> Image.Image:
    return world_bg() if bg_key == "room" else gap_bg()


def bg_crop(bg_key: str, view: View) -> Image.Image:
    bg = _hd(bg_key)
    m = float(K)
    x0, y0 = int(round(view.x * m)), int(round(view.y * m))
    x1, y1 = int(round((view.x + view.w) * m)), int(round((view.y + view.h) * m))
    x0, y0 = max(0, min(bg.width - 2, x0)), max(0, min(bg.height - 2, y0))
    x1, y1 = max(x0 + 2, min(bg.width, x1)), max(y0 + 2, min(bg.height, y1))
    im = bg.crop((x0, y0, x1, y1)).resize((RW, RH), Image.LANCZOS)
    if bg_key == "gap":
        im = ImageEnhance.Brightness(im).enhance(1.42)
        im = ImageEnhance.Contrast(im).enhance(1.08)
    return im


# ---------------------------------------------------------------------------
# Door leaf + phone + photo helpers
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def door_leaf_sprite() -> Image.Image:
    w, h = 184, 700
    img = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
    pen = Pen(img, k=float(K))
    pen.rect(0, 0, w, h, (118, 78, 48), ow=8)
    for a, ph in ((18, 142), (180, 148), (352, 150), (520, 164)):
        pen.rrect(18, a, w - 18, a + ph, r=6, fill=(102, 66, 42), ow=5)
        pen.line([(30, a + 14), (w - 30, a + 14)], fill=(146, 100, 62), width=4)
    # brass handle on the left edge
    hx, hy = 30, 392
    pen.rrect(hx - 12, hy - 40, hx + 10, hy + 38, r=9, fill=(152, 116, 54), ow=4)
    pen.ellipse(hx - 16, hy - 14, hx + 6, hy + 8, (226, 184, 84), ow=4)
    pen.ellipse(hx - 8, hy - 6, hx - 2, hy, (252, 230, 150), outline=False)
    return img


def _sepia(rgba: Image.Image) -> Image.Image:
    if rgba.mode != "RGBA":
        rgba = rgba.convert("RGBA")
    rgb = ImageOps.grayscale(rgba.convert("RGB"))
    rgb = ImageOps.colorize(rgb, black=(34, 24, 18), white=(236, 218, 182), mid=(146, 116, 80))
    out = rgb.convert("RGBA")
    out.putalpha(rgba.getchannel("A"))
    return out


# ---------------------------------------------------------------------------
# Chizu (ghost girl in a white frock)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=64)
def _chizu_px(h_px: int, mode: str = "stand") -> Image.Image:
    spr = chizu_sprite(mode)
    w = max(2, int(round(h_px * spr.width / spr.height)))
    return spr.resize((w, h_px), Image.LANCZOS)


@lru_cache(maxsize=None)
def chizu_sprite(mode: str = "stand") -> Image.Image:
    S = SPRITE_SCALE
    if mode == "peek":
        img = Image.new("RGBA", (int(320 * S), int(270 * S)), (0, 0, 0, 0))
        p = Pen(img, k=S)
        # hair behind
        p.rrect(92, 52, 228, 196, r=66, fill=CH_HAIR, ow=8)
        # two plaits hanging forward
        for bx in (98, 222):
            p.rrect(bx - 13, 116, bx + 13, 206, r=11, fill=CH_HAIR, ow=7)
            p.ellipse(bx - 15, 198, bx + 15, 226, RIBBON, ow=6)
        # little hands gripping the edge
        for hx in (44, 220):
            for i in range(4):
                fx = hx + 8 + i * 13
                p.rrect(fx, 190, fx + 11, 236, r=5, fill=CH_SKIN, ow=5)
            p.ellipse(hx, 214, hx + 58, 262, CH_SKIN, ow=7)
        # face
        p.ellipse(116, 92, 204, 208, CH_SKIN, ow=8)
        p.rrect(108, 62, 212, 122, r=36, fill=CH_HAIR, ow=7)
        p.poly([(130, 112), (146, 140), (160, 114)], CH_HAIR, ow=5)
        p.poly([(164, 114), (178, 140), (194, 112)], CH_HAIR, ow=5)
        for ex in (142, 180):
            p.ellipse(ex - 14, 136, ex + 14, 172, EYE_DARK, ow=4)
            p.ellipse(ex - 8, 141, ex - 2, 148, (236, 244, 255), outline=False)
        p.ellipse(140, 172, 148, 183, TEAR, outline=False)
        p.ellipse(180, 174, 187, 184, TEAR, outline=False)
        return img

    # full body sprite (300 x 560, feet ~545)
    img = Image.new("RGBA", (int(300 * S), int(560 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)

    if mode == "sit":
        # feet poking out at the bottom
        p.ellipse(96, 512, 146, 548, CH_SKIN, ow=6)
        p.ellipse(156, 512, 206, 548, CH_SKIN, ow=6)
        # frock tent around the knees
        p.poly([(116, 286), (184, 286), (236, 486), (212, 528), (176, 508), (150, 530),
                (122, 508), (88, 530), (64, 486)], CH_FROCK, ow=8)
        p.poly([(172, 300), (190, 300), (232, 480), (212, 512), (196, 496)], CH_FSH, ow=4)
        p.line([(120, 380), (98, 490)], fill=CH_FSH, width=5)
        p.line([(160, 376), (158, 512)], fill=CH_FSH, width=5)
        # arms hugging the knees
        p.limb([(108, 330), (92, 418), (128, 430)], CH_SKIN, width=22, ow=6)
        p.limb([(192, 330), (208, 418), (172, 430)], CH_SKIN, width=22, ow=6)
        # hair behind + plaits
        p.rrect(88, 50, 212, 250, r=70, fill=CH_HAIR, ow=8)
        for bx, dirn in ((82, -1), (218, 1)):
            p.rrect(bx - 12, 130, bx + 12, 300, r=11, fill=CH_HAIR, ow=7)
            p.ellipse(bx - 14, 292, bx + 14, 320, RIBBON, ow=6)
        # head
        p.ellipse(96, 66, 204, 196, CH_SKIN, ow=8)
        p.rrect(88, 38, 212, 112, r=42, fill=CH_HAIR, ow=7)
        p.poly([(118, 100), (134, 132), (150, 102)], CH_HAIR, ow=5)
        p.poly([(154, 102), (170, 132), (186, 100)], CH_HAIR, ow=5)
        for ex in (130, 172):
            p.ellipse(ex - 15, 118, ex + 15, 142, EYE_DARK, ow=4)
            p.ellipse(ex - 8, 123, ex - 2, 130, (236, 244, 255), outline=False)
        # sad brows
        p.line([(112, 108), (144, 114)], width=4)
        p.line([(158, 114), (190, 108)], width=4)
        # tears
        p.ellipse(126, 144, 134, 158, TEAR, ow=3)
        p.ellipse(174, 146, 181, 159, TEAR, ow=3)
        # small sad mouth
        p.arc(138, 158, 166, 176, 200, 340, width=5)
        return img

    # standing body: legs, frock, arms, hair, head
    p.rect(118, 462, 136, 532, CH_SKIN, ow=6)
    p.rect(164, 462, 182, 532, CH_SKIN, ow=6)
    p.ellipse(106, 524, 142, 550, CH_SKIN, ow=6)
    p.ellipse(158, 524, 194, 550, CH_SKIN, ow=6)
    # frock
    p.poly([(104, 318), (196, 318), (232, 492), (208, 480), (182, 502), (152, 484),
            (124, 502), (96, 480), (68, 492)], CH_FROCK, ow=8)
    p.poly([(176, 326), (196, 326), (230, 486), (208, 478), (192, 492)], CH_FSH, ow=4)
    p.line([(128, 334), (106, 482)], fill=CH_FSH, width=5)
    p.line([(160, 334), (162, 478)], fill=CH_FSH, width=5)
    p.rrect(112, 314, 188, 334, r=10, fill=(240, 244, 244), ow=5)   # collar
    # left arm hanging
    p.limb([(104, 342), (86, 420), (78, 470)], CH_SKIN, width=21, ow=6)
    # hair behind + plaits
    p.rrect(88, 50, 212, 260, r=72, fill=CH_HAIR, ow=8)
    for bx in (80, 220):
        p.rrect(bx - 12, 132, bx + 12, 308, r=11, fill=CH_HAIR, ow=7)
        p.ellipse(bx - 14, 300, bx + 14, 328, RIBBON, ow=6)
    # head
    p.ellipse(96, 66, 204, 196, CH_SKIN, ow=8)
    p.rrect(88, 38, 212, 112, r=42, fill=CH_HAIR, ow=7)
    p.poly([(118, 100), (134, 132), (150, 102)], CH_HAIR, ow=5)
    p.poly([(154, 102), (170, 132), (186, 100)], CH_HAIR, ow=5)
    for ex in (130, 172):
        p.ellipse(ex - 15, 118, ex + 15, 142, EYE_DARK, ow=4)
        p.ellipse(ex - 8, 123, ex - 2, 130, (236, 244, 255), outline=False)
    p.line([(112, 108), (144, 114)], width=4)
    p.line([(158, 114), (190, 108)], width=4)
    p.ellipse(126, 144, 134, 158, TEAR, ow=3)
    p.ellipse(174, 146, 181, 159, TEAR, ow=3)

    if mode == "shush":
        # right arm raised: finger on the lips
        p.limb([(194, 342), (224, 388), (160, 200)], CH_SKIN, width=21, ow=6)
        p.rrect(151, 150, 168, 210, r=8, fill=CH_SKIN, ow=5)      # index finger
        p.ellipse(146, 188, 184, 222, CH_SKIN, ow=6)
        p.line([(136, 178), (164, 178)], width=5)                 # closed lips
    else:
        p.limb([(194, 342), (214, 420), (222, 470)], CH_SKIN, width=21, ow=6)
        p.arc(138, 158, 166, 176, 200, 340, width=5)
    return img


# ---------------------------------------------------------------------------
# The black woman (Kali aurat)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=64)
def _kali_px(h_px: int, mode: str = "stand") -> Image.Image:
    spr = kali_sprite(mode)
    w = max(2, int(round(h_px * spr.width / spr.height)))
    return spr.resize((w, h_px), Image.LANCZOS)


@lru_cache(maxsize=None)
def kali_sprite(mode: str = "stand") -> Image.Image:
    S = 2.2
    if mode == "peek":
        # low, floor-level face framed by wet hair, two hands planted forward
        img = Image.new("RGBA", (int(600 * S), int(480 * S)), (0, 0, 0, 0))
        p = Pen(img, k=S)
        # long wet hair spread on the floor
        p.ellipse(36, 150, 566, 452, KS_HAIR, ow=9)
        for i in range(6):
            x0 = 60 + i * 90
            p.poly([(x0, 300), (x0 + 66, 306), (x0 + 44, 468), (x0 + 8, 456)], KS_HAIR, ow=6)
        for i in range(5):
            x0 = 110 + i * 96
            p.line([(x0, 220), (x0 - 14, 400)], fill=KS_HAIR_HI, width=5)
        # black shoulders behind
        p.rrect(168, 58, 436, 244, r=88, fill=SAREE, ow=9)
        # face
        p.ellipse(198, 142, 404, 382, KS_SKIN, ow=9)
        # hair cap falling over the left half of the face
        p.rrect(168, 84, 478, 288, r=118, fill=KS_HAIR, ow=8)
        p.poly([(204, 200), (304, 204), (288, 404), (212, 388)], KS_HAIR, ow=7)
        p.poly([(318, 196), (360, 196), (352, 350), (322, 344)], KS_HAIR, ow=6)
        p.poly([(236, 120), (262, 120), (250, 250), (226, 244)], KS_HAIR_HI, ow=4)
        # one hollow eye with a dull red glint
        p.ellipse(326, 252, 380, 304, (10, 9, 14), ow=5)
        p.ellipse(344, 266, 362, 286, EYE_RED, outline=False)
        # wet lips
        p.rrect(296, 330, 358, 352, r=9, fill=(36, 20, 26), ow=4)
        p.line([(300, 380), (330, 392)], fill=KS_SH, width=4)
        # two long hands planted on the floor
        for hx in (64, 432):
            for i in range(4):
                fx = hx + 10 + i * 24
                p.rrect(fx, 414, fx + 17, 474, r=7, fill=KS_SKIN, ow=5)
            p.ellipse(hx, 358, hx + 104, 456, KS_SKIN, ow=8)
        return img

    # towering standing figure (360 x 920, feet ~903)
    img = Image.new("RGBA", (int(360 * S), int(920 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    # huge hair mass behind the body
    p.rrect(102, 40, 258, 664, r=118, fill=KS_HAIR, ow=9)
    for hx0, hy0, hx1 in ((140, 260, 122), (182, 320, 176), (224, 300, 236)):
        p.line([(hx0, hy0), (hx1, 628)], fill=KS_HAIR_HI, width=5)
    # trailing black saree
    p.poly([(122, 250), (238, 250), (274, 520), (300, 856), (356, 896), (12, 900),
            (72, 846), (88, 540), (86, 330)], SAREE, ow=9)
    p.line([(152, 300), (132, 830)], fill=SAREE_HI, width=6)
    p.line([(220, 330), (252, 850)], fill=SAREE_HI, width=6)
    p.line([(258, 540), (280, 850)], fill=(34, 32, 48), width=5)
    p.line([(96, 600), (112, 820)], fill=(34, 32, 48), width=5)
    p.line([(110, 876), (336, 880)], fill=SAREE_HI, width=5)
    # pallu across the chest
    p.poly([(122, 250), (238, 250), (212, 420), (150, 468), (102, 420)], (30, 28, 42), ow=7)
    # long pale arms
    p.limb([(124, 300), (78, 520), (70, 644)], KS_SKIN, width=24, ow=7)
    p.limb([(236, 300), (288, 520), (300, 654)], KS_SKIN, width=24, ow=7)
    for hx, hy, ang in ((70, 660, 265), (300, 670, 275)):
        p.ellipse(hx - 18, hy - 12, hx + 22, hy + 30, KS_SKIN, ow=6)
        for i in range(4):
            fa = math.radians(ang - 28 + i * 19)
            fx, fy = hx + math.cos(fa) * 44, hy + 10 + math.sin(fa) * 44
            p.line([(hx, hy + 8), (fx, fy)], fill=KS_SKIN, width=13)
            p.line([(hx, hy + 8), (fx, fy)], fill=BLACK, width=3)
    # face
    p.ellipse(134, 76, 228, 198, KS_SKIN, ow=8)
    p.rrect(116, 44, 246, 134, r=46, fill=KS_HAIR, ow=7)
    p.poly([(132, 108), (180, 110), (168, 288), (140, 258), (124, 190)], KS_HAIR, ow=7)
    p.poly([(238, 150), (252, 152), (262, 250), (246, 244)], KS_HAIR, ow=5)
    p.line([(150, 130), (164, 220)], fill=KS_HAIR_HI, width=4)
    # right eye
    p.ellipse(192, 128, 218, 154, (10, 9, 14), ow=4)
    p.ellipse(201, 137, 209, 146, EYE_RED, outline=False)
    # mouth
    p.rrect(176, 168, 212, 180, r=6, fill=(34, 18, 24), ow=4)
    # water dripping from the hem
    for fx, fy in ((120, 890), (210, 896), (58, 700), (312, 706)):
        p.ellipse(fx - 4, fy, fx + 4, fy + 14, (176, 204, 234), ow=2)
    return img


# ---------------------------------------------------------------------------
# Rag doll
# ---------------------------------------------------------------------------

@lru_cache(maxsize=64)
def _doll_px(h_px: int) -> Image.Image:
    spr = doll_sprite()
    w = max(2, int(round(h_px * spr.width / spr.height)))
    return spr.resize((w, h_px), Image.LANCZOS)


@lru_cache(maxsize=None)
def doll_sprite() -> Image.Image:
    S = 3.0
    img = Image.new("RGBA", (int(160 * S), int(200 * S)), (0, 0, 0, 0))
    p = Pen(img, k=S)
    # legs (striped socks)
    for lx in (58, 86):
        p.rrect(lx, 150, lx + 16, 190, r=6, fill=(196, 194, 188), ow=5)
        p.rrect(lx, 166, lx + 16, 176, r=3, fill=(128, 60, 60), ow=3)
    p.ellipse(54, 182, 80, 198, (72, 50, 40), ow=5)
    p.ellipse(82, 182, 108, 198, (72, 50, 40), ow=5)
    # arms
    p.limb([(50, 104), (24, 142)], DOLL_FROCK, width=17, ow=5)
    p.limb([(110, 104), (136, 142)], DOLL_FROCK, width=17, ow=5)
    p.ellipse(14, 136, 36, 156, DOLL_SKIN, ow=5)
    p.ellipse(124, 136, 146, 156, DOLL_SKIN, ow=5)
    # red frock
    p.poly([(52, 96), (108, 96), (128, 166), (112, 158), (96, 170), (80, 158),
            (64, 170), (48, 158), (32, 166)], DOLL_FROCK, ow=6)
    p.line([(66, 104), (54, 158)], fill=DOLL_FSH, width=4)
    p.line([(96, 104), (110, 156)], fill=DOLL_FSH, width=4)
    # head
    p.ellipse(42, 28, 118, 104, DOLL_SKIN, ow=7)
    # yarn hair
    p.ellipse(40, 16, 120, 68, DOLL_HAIR, ow=6)
    for i in range(4):
        hx = 48 + i * 18
        p.line([(hx, 44), (hx - 4 + i * 3, 86)], fill=DOLL_HAIR, width=6)
    # button eye (left) + stitched X eye (right)
    p.ellipse(60, 62, 78, 80, (20, 18, 22), ow=3)
    p.ellipse(65, 67, 70, 72, (230, 226, 214), outline=False)
    p.line([(88, 62), (104, 80)], fill=(40, 30, 30), width=4)
    p.line([(104, 62), (88, 80)], fill=(40, 30, 30), width=4)
    # stitched smile + tear stain
    p.line([(70, 90), (88, 96)], fill=(60, 40, 40), width=3)
    for i in range(3):
        sx = 76 + i * 6
        p.line([(sx, 88), (sx, 99)], fill=(60, 40, 40), width=2)
    return img


# ---------------------------------------------------------------------------
# Phone (incoming call screen)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=16)
def phone_sprite(mode: str = "off") -> Image.Image:
    """Design 360 x 700 (body + screen)."""
    w, h = 360, 700
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    p = Pen(img, k=1.0)
    p.rrect(14, 14, w - 14, h - 14, r=42, fill=(24, 24, 32), ow=10)
    p.rrect(24, 24, w - 24, h - 24, r=34, fill=(38, 38, 50), ow=4)
    p.rrect(40, 56, w - 40, h - 56, r=20, fill=(12, 14, 24), ow=6)
    p.rrect(132, 34, 228, 48, r=7, fill=(12, 12, 16), ow=3)
    if mode == "light":
        p.rrect(40, 56, w - 40, h - 56, r=20, fill=(206, 224, 246), ow=0, outline=False)
        p.rrect(70, 120, 290, 600, r=24, fill=(240, 248, 255), ow=0, outline=False)
        return img
    if mode == "dim":
        p.rrect(40, 56, w - 40, h - 56, r=20, fill=(26, 32, 48), ow=0, outline=False)
        return img
    # incoming call screen
    p.rrect(40, 56, w - 40, h - 56, r=20, fill=(22, 32, 54), ow=0, outline=False)
    p.rrect(40, 56, w - 40, 200, r=20, fill=(28, 40, 66), ow=0, outline=False)
    # avatar: Chizu face in a circle
    ax, ay, ar = w // 2, 230, 72
    p.ellipse(ax - ar - 8, ay - ar - 8, ax + ar + 8, ay + ar + 8, (150, 170, 200), ow=0, outline=False)
    p.ellipse(ax - ar, ay - ar, ax + ar, ay + ar, (54, 66, 98), ow=0, outline=False)
    p.ellipse(ax - 44, ay - 30, ax + 44, ay + 50, CH_SKIN, ow=0, outline=False)
    p.rrect(ax - 50, ay - 52, ax + 50, ay - 4, r=28, fill=CH_HAIR, ow=0, outline=False)
    for ex in (ax - 18, ax + 18):
        p.ellipse(ex - 9, ay + 0, ex + 9, ay + 22, EYE_DARK, ow=0, outline=False)
        p.ellipse(ex - 4, ay + 3, ex, ay + 8, (236, 244, 255), outline=False)
    p.ellipse(ax - 20, ay + 26, ax - 14, ay + 38, TEAR, outline=False)
    p.ellipse(ax + 16, ay + 26, ax + 22, ay + 38, TEAR, outline=False)
    # text
    try:
        font = ImageFont.truetype(str(FONT_DIR / "Mukta-Bold.ttf"), 40)
        font_s = ImageFont.truetype(str(FONT_DIR / "Mukta-Bold.ttf"), 30)
    except Exception:  # noqa: BLE001
        font = font_s = ImageFont.load_default()
    d = ImageDraw.Draw(img)
    d.text((ax, 348), "INCOMING CALL", font=font_s, fill=(164, 190, 222), anchor="mm")
    # pulsing ring marks around the avatar
    for i, rr in enumerate((ar + 18, ar + 40, ar + 64)):
        p.arc(ax - rr, ay - rr, ax + rr, ay + rr, 200, 250, fill=(120, 156, 210), width=5)
        p.arc(ax - rr, ay - rr, ax + rr, ay + rr, 20, 70, fill=(120, 156, 210), width=5)
    # accept / decline buttons
    p.ellipse(ax - 100, 470, ax - 30, 540, (58, 168, 96), ow=6)
    p.ellipse(ax + 30, 470, ax + 100, 540, (196, 60, 54), ow=6)
    # phone glyphs
    p.arc(ax - 80, 488, ax - 50, 522, 120, 300, fill=(240, 248, 244), width=6)
    p.line([(ax + 50, 486), (ax + 80, 524)], fill=(250, 240, 236), width=7)
    p.line([(ax + 80, 486), (ax + 50, 524)], fill=(250, 240, 236), width=7)
    p.rrect(ax - 26, 576, ax + 26, 590, r=7, fill=(96, 120, 156), ow=0, outline=False)
    return img


# ---------------------------------------------------------------------------
# Light / fx helpers
# ---------------------------------------------------------------------------

def draw_dots(frame: Image.Image, view: View, pts, r_world: float, color=(196, 222, 250), alpha: float = 1.0):
    """Draw small glowing ellipses at world points (eyes, glints, drops)."""
    if alpha <= 0.01:
        return
    lay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    a = int(255 * max(0.0, min(1.0, alpha)))
    for (wx, wy) in pts:
        fx, fy = view.pt(wx, wy)
        r = max(1.2, r_world * view.s)
        d.ellipse((fx - r, fy - r * 0.8, fx + r, fy + r * 0.8), fill=color + (a,))
    frame.paste(lay, (0, 0), lay)


def light_beam(frame: Image.Image, view: View, origin, target, w0: float, w1: float,
               strength: float = 0.4, color=(196, 220, 255)):
    """Soft torch beam (polygon in screen space) from origin to target (world coords)."""
    strength = max(0.0, min(1.0, strength))
    if strength <= 0.01:
        return frame
    ox, oy = view.pt(*origin)
    tx, ty = view.pt(*target)
    dx, dy = tx - ox, ty - oy
    n = math.hypot(dx, dy) or 1.0
    px, py = -dy / n, dx / n
    a0, a1 = w0 * view.s, w1 * view.s
    poly = [(ox + px * a0, oy + py * a0), (tx + px * a1, ty + py * a1),
            (tx - px * a1, ty - py * a1), (ox - px * a0, oy - py * a0)]
    lay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.polygon(poly, fill=color + (int(92 * strength),))
    lay = lay.filter(ImageFilter.GaussianBlur(7))
    frame.paste(lay, (0, 0), lay)
    return frame


def puddle(frame: Image.Image, view: View, cx: float, cy: float, r_world: float, alpha: float = 0.32):
    """Dark wet patch on the floor."""
    if alpha <= 0.01:
        return
    lay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    fx, fy = view.pt(cx, cy)
    rx = r_world * view.s
    ry = max(2.0, rx * 0.20)
    a = int(255 * max(0.0, min(1.0, alpha)))
    d.ellipse((fx - rx, fy - ry, fx + rx, fy + ry), fill=(64, 82, 112, a))
    d.ellipse((fx - rx * 0.62, fy - ry * 0.5, fx + rx * 0.5, fy + ry * 0.35), fill=(110, 136, 172, max(0, a // 2)))
    frame.paste(lay, (0, 0), lay)


def drips(frame: Image.Image, view: View, cx: float, feet: float, world_h: float, t: float,
          rate: float = 1.0, alpha: float = 1.0):
    """Falling water drops from the black woman's hair and hands."""
    src = [((86, 590), 0.00), ((274, 590), 0.37), ((56, 714), 0.62), ((312, 720), 0.18),
           ((150, 640), 0.80), ((232, 664), 0.50)]
    lay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for (lx, ly), off in src:
        wx = cx + (lx - 180.0) * world_h / 920.0
        wy = feet + (ly - 903.0) * world_h / 920.0
        phase = (t * 1.15 * rate + off) % 1.0
        fy_w = wy + phase * world_h * 0.26
        fx, fy = view.pt(wx, fy_w)
        r = max(1.2, 4.0 * view.s * (1.0 - 0.35 * phase))
        a = int(235 * (1.0 - phase) * max(0.0, min(1.0, alpha)))
        d.ellipse((fx - r, fy - r * 1.6, fx + r, fy + r * 1.6), fill=(186, 214, 242, a))
    frame.paste(lay, (0, 0), lay)


def paste_sprite_rot(frame: Image.Image, sprite: Image.Image, view: View, cx: float, feet_y: float,
                     world_h: float, angle: float = 0.0, alpha: float = 1.0, flip: bool = False,
                     anchor_y: float = 0.982, brightness: float = 1.0, tint=None):
    """Paste a sprite rotated around its centre (feet stay anchored in the world)."""
    sh = max(16, int(round(world_h * view.s / 16.0)) * 16)
    sw = max(2, int(round(sh * sprite.width / sprite.height)))
    im = _style_sprite(_resize_cached(sprite, sw, sh), alpha, brightness, tint)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if angle:
        im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
        d = sh * (anchor_y - 0.5)
        th = math.radians(angle)
        ox = d * math.sin(th)
        oy = d * math.cos(th)
    else:
        ox, oy = 0.0, sh * (anchor_y - 0.5)
    fx, fy = view.pt(cx, feet_y)
    x = int(round(fx - im.width / 2.0 - ox))
    y = int(round(fy - im.height / 2.0 - oy))
    frame.paste(im, (x, y), im)
