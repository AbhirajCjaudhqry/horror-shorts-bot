"""Art engine for the TV episode: "रात के 3 बजे टीवी अपने आप क्यों चला?"

One locked living-room layout, the same Rohan and the same white-saree woman
from the almirah episode, plus an old CRT television, a sofa, a door and a
framed photo. Everything is flat 2D cut-out cartoon drawn in code with Pillow.
World coordinates are 1080x1920 logical; the room is drawn at 3x.
"""
import math
import random
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from .cartoon import BLACK, Pen
from .settings import TMP_DIR
from .wardrobe_art import (  # noqa: F401
    W, H, RW, RH, K, View, ease, ease_out, prog, lerp,
    rohan_sprite, ghost_sprite, apply_cinematic_fx, flashlight_cone, flash_white, fade_dark,
    paste_sprite, paste_sprite_squash, paste_rect_sprite, paste_limb, paste_hand, paste_arm,
    _resize_cached, _tint,
    SKIN, SKIN_SHADE, SHIRT, SHIRT_SHADE, PANTS, FOOT,
    G_SKIN, G_SKIN_SHADE, G_SAREE, G_HAIR, G_BLACK,
)

# ---------------------------------------------------------------------------
# Locked world coordinates
# ---------------------------------------------------------------------------
FLOOR_Y = 1460
WIN = (86, 238, 346, 640)                 # window outer rect
CLOCK_CX, CLOCK_CY, CLOCK_R = 849, 196, 72
DOOR_X0, DOOR_X1, DOOR_TOP, DOOR_BOT = 428, 612, 742, 1470
DOOR_LEAF = (428.0, 742.0, 180.0, 724.0)  # x, y, w, h
DOOR_HANDLE = (464.0, 1150.0)
STAND = (612, 1258, 1010, 1656)
TV_BODY = (700, 770, 998, 1262)
SCREEN = (734, 812, 964, 1112)            # x0, y0, x1, y1
PHOTO_RECT = (620.0, 1148.0, 70.0, 108.0)
SOFA_LYING = (44.0, 1218.0, 424.0, 255.0)  # where Rohan sleeps on the sofa

# Palette
WALL = (48, 66, 68)
WALL_STRIPE = (44, 61, 63)
FLOOR = (56, 44, 40)
SOFA = (86, 62, 88)
SOFA_DARK = (62, 44, 64)
SOFA_HI = (110, 82, 110)
WOOD = (98, 66, 44)
WOOD_DARK = (76, 50, 34)
WOOD_LIGHT = (132, 92, 60)
OLDLACE = (222, 228, 222)
OLDCLOTH = (110, 116, 112)

ASSET_DIR = TMP_DIR / "tv_assets"
ASSET_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# World background (living room, locked layout)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def world_bg() -> Image.Image:
    img = Image.new("RGB", (W * K, H * K), (40, 46, 58))
    pen = Pen(img, k=float(K))
    rng = random.Random(23)

    # Wall + wallpaper stripes.
    pen.rect(0, 0, W, FLOOR_Y, WALL, outline=False)
    for x in range(52, W, 86):
        pen.rect(x, 0, x + 20, FLOOR_Y - 40, WALL_STRIPE, outline=False)
    pen.rect(0, 0, W, 64, (36, 46, 50), outline=False)
    pen.rect(0, FLOOR_Y - 40, W, FLOOR_Y, (36, 46, 50), ow=0, outline=False)
    pen.line([(0, FLOOR_Y - 40), (W, FLOOR_Y - 40)], width=6)
    # Faint stains on the old wall.
    pen.poly([(640, 560), (700, 540), (742, 600), (700, 668), (650, 640)], (44, 60, 62), ow=0, outline=False)
    pen.ellipse(520, 900, 640, 1010, (44, 60, 62), outline=False)

    # Floor with wooden planks.
    pen.rect(0, FLOOR_Y, W, H, FLOOR, outline=False)
    pen.line([(0, FLOOR_Y), (W, FLOOR_Y)], width=8)
    for i, y in enumerate(range(FLOOR_Y + 76, H, 76)):
        pen.line([(0, y), (W, y)], fill=(42, 32, 32), width=5)
        off = 94 if i % 2 else 0
        for x in range(off, W, 310):
            pen.line([(x, y), (x, y + 76)], fill=(42, 32, 32), width=4)
    # Cold moonlight patch on the floor from the window.
    pen.poly([(110, FLOOR_Y + 8), (360, FLOOR_Y + 8), (620, 1850), (220, 1880)], (66, 74, 92), outline=False)
    pen.poly([(170, FLOOR_Y + 8), (196, FLOOR_Y + 8), (430, 1862), (384, 1866)], (50, 58, 78), outline=False)
    pen.poly([(250, FLOOR_Y + 8), (276, FLOOR_Y + 8), (520, 1856), (470, 1862)], (50, 58, 78), outline=False)

    # Rug in front of the sofa.
    pen.rrect(14, 1528, 586, 1846, r=22, fill=(84, 46, 46), ow=7)
    pen.rrect(42, 1554, 558, 1820, r=14, fill=(104, 54, 52), ow=4)
    for x in (120, 240, 360, 480):
        pen.poly([(x, 1600), (x + 40, 1650), (x, 1700), (x - 40, 1650)], (132, 74, 62), ow=4)
    pen.rrect(70, 1610, 530, 1690, r=8, fill=(104, 54, 52), ow=4)
    pen.line([(78, 1786), (522, 1786)], fill=(134, 80, 66), width=5)

    # ---------------- Window (left) ----------------
    wx0, wy0, wx1, wy1 = WIN
    pen.rect(wx0 - 18, wy0 - 18, wx1 + 18, wy1 + 18, WOOD, ow=8)
    pen.rect(wx0, wy0, wx1, wy1, (16, 22, 54), ow=6)
    pen.ellipse(252, 296, 322, 366, (248, 240, 204), ow=6)     # moon
    pen.ellipse(274, 318, 294, 336, (226, 214, 168), outline=False)
    pen.ellipse(298, 340, 314, 354, (226, 214, 168), outline=False)
    for _ in range(14):
        sx, sy = rng.randint(wx0 + 12, wx1 - 12), rng.randint(wy0 + 12, wy0 + 268)
        if 246 < sx < 328 and 290 < sy < 372:
            continue
        rr = rng.choice([2, 2, 3])
        pen.ellipse(sx - rr, sy - rr, sx + rr, sy + rr, (238, 234, 214), outline=False)
    # window bars
    pen.line([((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], width=8)
    pen.line([(wx0, wy0 + 200), (wx1, wy0 + 200)], width=8)
    pen.rect(wx0 - 30, wy1 + 14, wx1 + 30, wy1 + 42, WOOD_LIGHT, ow=7)  # sill
    # curtain rod + curtains
    pen.line([(wx0 - 46, wy0 - 32), (wx1 + 50, wy0 - 32)], fill=(58, 44, 36), width=10)
    pen.ellipse(wx0 - 58, wy0 - 44, wx0 - 34, wy0 - 20, (160, 120, 62), ow=5)
    pen.ellipse(wx1 + 38, wy0 - 44, wx1 + 62, wy0 - 20, (160, 120, 62), ow=5)
    pen.poly([(wx0 - 44, wy0 - 24), (wx0 + 40, wy0 - 24), (wx0 + 22, 520), (wx0 + 16, 716), (wx0 - 44, 716)], (104, 44, 48), ow=7)
    pen.poly([(wx1 - 32, wy0 - 24), (wx1 + 46, wy0 - 24), (wx1 + 46, 716), (wx1 - 26, 716), (wx1 - 34, 520)], (104, 44, 48), ow=7)
    for y in (410, 520, 630):
        pen.line([(wx0 - 30, y), (wx0 + 12, y + 14)], fill=(74, 30, 36), width=4)
        pen.line([(wx1 - 18, y), (wx1 + 34, y + 12)], fill=(74, 30, 36), width=4)

    # ---------------- Wall clock (right, above the TV), 3:00 ----------------
    ccx, ccy, cr = CLOCK_CX, CLOCK_CY, CLOCK_R
    pen.ellipse(ccx - cr - 12, ccy - cr - 12, ccx + cr + 12, ccy + cr + 12, (86, 58, 38), ow=8)
    pen.ellipse(ccx - cr + 6, ccy - cr + 6, ccx + cr - 6, ccy + cr - 6, (232, 224, 202), ow=5)
    for i in range(12):
        ang = math.radians(i * 30)
        r0 = cr - 22 if i % 3 == 0 else cr - 15
        r1 = cr - 8
        pen.line([(ccx + math.sin(ang) * r0, ccy - math.cos(ang) * r0),
                  (ccx + math.sin(ang) * r1, ccy - math.cos(ang) * r1)], width=6 if i % 3 == 0 else 4)
    pen.line([(ccx, ccy), (ccx, ccy - cr + 22)], width=8)          # minute hand up
    pen.line([(ccx, ccy), (ccx + cr - 30, ccy)], width=11)         # hour hand right = 3:00
    pen.ellipse(ccx - 9, ccy - 9, ccx + 9, ccy + 9, (150, 110, 54), ow=4)
    pen.line([(ccx - 32, ccy - 40), (ccx - 14, ccy - 50)], fill=(250, 248, 238), width=5)

    # ---------------- Door (center back) ----------------
    pen.rect(DOOR_X0 - 18, DOOR_TOP - 20, DOOR_X1 + 8, DOOR_BOT + 6, WOOD_DARK, ow=8)
    pen.rect(DOOR_X0, DOOR_TOP, DOOR_X1, DOOR_BOT, (13, 14, 22), ow=6)
    # dim corridor hint inside the opening
    pen.rect(DOOR_X0 + 14, DOOR_TOP + 90, DOOR_X1 - 14, DOOR_TOP + 116, (26, 28, 42), outline=False)
    pen.rect(DOOR_X0 + 14, DOOR_TOP + 250, DOOR_X1 - 14, DOOR_TOP + 270, (22, 24, 38), outline=False)
    pen.rect(DOOR_X0 + 14, DOOR_TOP + 520, DOOR_X1 - 14, DOOR_TOP + 540, (22, 24, 38), outline=False)

    # ---------------- Sofa (left) ----------------
    pen.ellipse(18, 1474, 470, 1552, (34, 28, 32), outline=False)
    # legs
    pen.rect(38, 1470, 66, 1508, (52, 36, 28), ow=6)
    pen.rect(400, 1470, 428, 1508, (52, 36, 28), ow=6)
    # base
    pen.rrect(24, 1396, 442, 1478, r=12, fill=SOFA_DARK, ow=8)
    # backrest with two cushions
    pen.rrect(34, 1118, 436, 1404, r=30, fill=SOFA, ow=8)
    pen.rrect(52, 1138, 228, 1368, r=24, fill=SOFA_HI, ow=6)
    pen.rrect(240, 1138, 418, 1368, r=24, fill=SOFA_HI, ow=6)
    for bx, by in ((140, 1220), (330, 1220)):
        pen.ellipse(bx - 8, by - 8, bx + 8, by + 8, SOFA_DARK, ow=4)
    # seat cushions
    pen.rrect(66, 1340, 232, 1436, r=20, fill=SOFA, ow=7)
    pen.rrect(236, 1340, 388, 1436, r=20, fill=SOFA, ow=7)
    pen.line([(88, 1362), (210, 1356)], fill=SOFA_HI, width=5)
    pen.line([(258, 1362), (368, 1356)], fill=SOFA_HI, width=5)
    # arms
    pen.rrect(10, 1306, 76, 1488, r=24, fill=SOFA_HI, ow=8)
    pen.rrect(386, 1306, 450, 1488, r=24, fill=SOFA_HI, ow=8)
    # a small cushion on the right end
    pen.rrect(352, 1268, 428, 1352, r=18, fill=(122, 62, 58), ow=6)
    pen.line([(368, 1290), (410, 1330)], fill=(88, 42, 42), width=4)

    # ---------------- TV stand (right) ----------------
    sx0, sy0, sx1, sy1 = STAND
    pen.ellipse(sx0 - 4, 1690, sx1 + 6, 1752, (34, 28, 32), outline=False)
    pen.rect(sx0 + 28, sy1 - 8, sx0 + 64, 1722, WOOD_DARK, ow=6)
    pen.rect(sx1 - 70, sy1 - 8, sx1 - 34, 1722, WOOD_DARK, ow=6)
    pen.rrect(sx0, sy0, sx1, sy1, r=10, fill=WOOD, ow=8)
    pen.rrect(sx0 - 8, sy0 - 16, sx1 + 8, sy0 + 22, r=10, fill=WOOD_LIGHT, ow=8)
    # drawers and lower shelf
    pen.rrect(sx0 + 22, sy0 + 62, (sx0 + sx1) / 2 - 10, sy0 + 200, r=8, fill=(86, 58, 40), ow=6)
    pen.rrect((sx0 + sx1) / 2 + 10, sy0 + 62, sx1 - 22, sy0 + 200, r=8, fill=(86, 58, 40), ow=6)
    pen.ellipse((sx0 + sx1) / 2 - 46, sy0 + 122, (sx0 + sx1) / 2 - 22, sy0 + 146, (164, 126, 60), ow=5)
    pen.ellipse((sx0 + sx1) / 2 + 22, sy0 + 122, (sx0 + sx1) / 2 + 46, sy0 + 146, (164, 126, 60), ow=5)
    pen.rrect(sx0 + 22, sy0 + 226, sx1 - 22, sy1 - 26, r=8, fill=(70, 46, 34), ow=6)
    # old VCR + a stack of tapes on the lower shelf
    pen.rrect(sx0 + 40, sy0 + 252, sx0 + 220, sy0 + 316, r=8, fill=(52, 50, 58), ow=6)
    pen.rect(sx0 + 58, sy0 + 272, sx0 + 130, sy0 + 290, (26, 28, 36), ow=4)
    pen.ellipse(sx0 + 186, sy0 + 276, sx0 + 204, sy0 + 294, (150, 44, 40), ow=4)
    for i in range(3):
        pen.rrect(sx0 + 252, sy0 + 318 - i * 24, sx0 + 356, sy0 + 338 - i * 24, r=4, fill=(58, 62, 84), ow=4)

    # ---------------- TV antenna (static, behind the TV) ----------------
    pen.line([(849, 782), (780, 668)], fill=(60, 60, 70), width=8)
    pen.line([(849, 782), (920, 668)], fill=(60, 60, 70), width=8)
    pen.ellipse(770, 658, 790, 678, (150, 130, 80), ow=5)
    pen.ellipse(910, 658, 930, 678, (150, 130, 80), ow=5)
    pen.rrect(824, 758, 874, 784, r=8, fill=(52, 50, 58), ow=6)

    del rng
    return img


@lru_cache(maxsize=None)
def world_mid() -> Image.Image:
    """1.5x master of the room for fast camera crops (1620x2880)."""
    return world_bg().resize((W * 3 // 2, H * 3 // 2), Image.LANCZOS)


# ---------------------------------------------------------------------------
# Door leaf + TV body
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def door_leaf_sprite() -> Image.Image:
    """Closed door leaf with brass handle. Local rect = (428,742)-(608,1466)."""
    w, h = 180, 724
    img = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
    pen = Pen(img, k=float(K))
    pen.rect(0, 0, w, h, (112, 74, 46), ow=8)
    for a, ph in ((18, 142), (180, 148), (352, 150), (526, 172)):
        pen.rrect(18, a, w - 18, a + ph, r=6, fill=(98, 64, 42), ow=5)
        pen.line([(30, a + 14), (w - 30, a + 14)], fill=(140, 96, 60), width=4)
    hx = DOOR_HANDLE[0] - DOOR_X0
    hy = DOOR_HANDLE[1] - DOOR_TOP
    pen.rrect(hx - 12, hy - 40, hx + 10, hy + 38, r=9, fill=(152, 116, 54), ow=4)
    pen.ellipse(hx - 16, hy - 14, hx + 6, hy + 8, (226, 184, 84), ow=4)
    pen.ellipse(hx - 8, hy - 6, hx - 2, hy, (252, 230, 150), outline=False)
    pen.ellipse(hx - 6, hy + 20, hx + 2, hy + 28, (38, 28, 24), ow=2)
    return img


@lru_cache(maxsize=None)
def tv_body_sprite() -> Image.Image:
    """Old CRT television cabinet. Local rect = (700,770)-(998,1262)."""
    lw, lh = TV_BODY[2] - TV_BODY[0], TV_BODY[3] - TV_BODY[1]
    img = Image.new("RGBA", (lw * K, lh * K), (0, 0, 0, 0))
    pen = Pen(img, k=float(K))
    pen.rrect(0, 0, lw, lh, r=26, fill=(62, 50, 48), ow=9)
    pen.rrect(10, 10, lw - 10, lh - 10, r=20, fill=(80, 64, 58), ow=5)
    # screen bezel
    pen.rrect(34, 42, 264, 342, r=20, fill=(24, 22, 28), ow=6)
    pen.line([(46, 56), (252, 56)], fill=(104, 88, 78), width=4)
    # control strip
    for dx in (62, 118):
        pen.ellipse(dx - 24, 388, dx + 24, 436, (146, 110, 56), ow=6)
        pen.ellipse(dx - 14, 398, dx + 14, 426, (108, 80, 42), ow=4)
        pen.line([(dx, 412), (dx + 8, 398)], fill=(228, 208, 160), width=4)
    pen.rrect(160, 362, 278, 458, r=8, fill=(42, 36, 36), ow=5)
    for gy in range(374, 450, 12):
        pen.line([(172, gy), (266, gy)], fill=(70, 60, 58), width=3)
    pen.ellipse(60, 448, 72, 460, (200, 52, 46), ow=3)  # power LED
    # feet
    pen.rect(18, lh - 4, 54, lh + 2, (40, 34, 34), ow=5)
    pen.rect(lw - 54, lh - 4, lw - 18, lh + 2, (40, 34, 34), ow=5)
    return img


# ---------------------------------------------------------------------------
# Photo frame (the mother + young Rohan)
# ---------------------------------------------------------------------------

def _sepia(rgba: Image.Image) -> Image.Image:
    if rgba.mode != "RGBA":
        rgba = rgba.convert("RGBA")
    rgb = ImageOps.grayscale(rgba.convert("RGB"))
    rgb = ImageOps.colorize(rgb, black=(34, 24, 18), white=(236, 218, 182), mid=(146, 116, 80))
    out = rgb.convert("RGBA")
    out.putalpha(rgba.getchannel("A"))
    return out


@lru_cache(maxsize=64)
def _ghost_px(h_px: int, mood: str = "hollow", bowed: bool = False) -> Image.Image:
    spr = ghost_sprite(mood)
    if bowed:
        spr = spr.copy()
        lay = Image.new("RGBA", spr.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        s = spr.width / 480.0
        # hair curtain falling over the face (head bowed forward)
        d.rounded_rectangle((146 * s, 80 * s, 334 * s, 250 * s), radius=int(78 * s), fill=G_HAIR + (255,))
        d.ellipse((150 * s, 84 * s, 330 * s, 236 * s), fill=G_HAIR + (255,))
        d.polygon([(196 * s, 200 * s), (222 * s, 200 * s), (214 * s, 340 * s), (196 * s, 330 * s)], fill=G_HAIR + (255,))
        d.polygon([(262 * s, 200 * s), (288 * s, 200 * s), (286 * s, 336 * s), (268 * s, 346 * s)], fill=G_HAIR + (255,))
        d.polygon([(228 * s, 190 * s), (256 * s, 190 * s), (250 * s, 312 * s), (230 * s, 306 * s)], fill=G_HAIR + (255,))
        spr.alpha_composite(lay)
    w = max(2, int(round(h_px * spr.width / spr.height)))
    return spr.resize((w, h_px), Image.LANCZOS)


@lru_cache(maxsize=64)
def _rohan_px(h_px: int, pose: str = "front", expr: str = "scared", eyes: str = "wide",
              mouth: str = "fear", arms: str = "down", extra: str = "") -> Image.Image:
    spr = rohan_sprite(pose, expr=expr, eyes=eyes, mouth=mouth, arms=arms, extra=extra)
    w = max(2, int(round(h_px * spr.width / spr.height)))
    return spr.resize((w, h_px), Image.LANCZOS)


@lru_cache(maxsize=32)
def photo_image(target_h_px: int, glow: float = 0.0) -> Image.Image:
    """Framed photo of the mother with young Rohan. Design space 300x420."""
    target_h_px = max(24, int(round(target_h_px / 8.0)) * 8)
    s = target_h_px / 420.0
    cw = max(8, int(round(300 * s)))
    img = Image.new("RGBA", (cw, target_h_px), (0, 0, 0, 0))
    pen = Pen(img, k=s)
    pen.rrect(0, 0, 300, 420, r=16, fill=(128, 90, 54), ow=9)
    pen.rrect(16, 16, 284, 404, r=10, fill=(98, 66, 40), ow=6)
    pen.rrect(34, 38, 266, 382, r=6, fill=(176, 150, 112), ow=5)

    px0, py0 = int(round(46 * s)), int(round(50 * s))
    px1, py1 = int(round(254 * s)), int(round(368 * s))
    pcw, pch = max(4, px1 - px0), max(4, py1 - py0)
    content = Image.new("RGB", (pcw, pch), (158, 134, 100))
    d = ImageDraw.Draw(content)
    # soft wall + floor in the old photo
    d.rectangle((0, 0, pcw, int(pch * 0.66)), fill=(170, 146, 110))
    d.rectangle((0, int(pch * 0.66), pcw, pch), fill=(120, 98, 72))
    d.line((0, int(pch * 0.66), pcw, int(pch * 0.66)), fill=(92, 74, 54), width=max(2, int(5 * s)))
    d.rectangle((int(pcw * 0.08), int(pch * 0.10), int(pcw * 0.30), int(pch * 0.40)), fill=(140, 120, 92))

    # mother (ghost woman) standing, warm sepia
    g = _sepia(_ghost_px(int(pch * 0.84), "hollow", False))
    content.paste(g, (int(pcw * 0.40 - g.width / 2), int(pch * 0.985 - g.height)), g)
    # young Rohan beside her
    b = _sepia(_rohan_px(int(pch * 0.48), "front", "neutral", "open", "flat", "down"))
    content.paste(b, (int(pcw * 0.78 - b.width / 2), int(pch * 0.995 - b.height)), b)
    img.paste(content, (px0, py0))

    pen = Pen(img, k=s)
    pen.rrect(34, 38, 266, 382, r=6, fill=None, ow=5)
    # glass shine
    pen.line([(62, 232), (88, 60)], fill=(226, 214, 190), width=7)
    pen.line([(66, 300), (80, 220)], fill=(214, 200, 174), width=5)
    pen.line([(236, 356), (244, 312)], fill=(204, 190, 164), width=4)
    if glow > 0.05:
        pen.rrect(3, 3, 297, 417, r=14, fill=None, ow=int(4 + 6 * glow))
    return img


# ---------------------------------------------------------------------------
# TV screen content
# ---------------------------------------------------------------------------

def _noise_img(pw: int, ph: int) -> Image.Image:
    nw, nh = max(8, pw // 4), max(8, ph // 4)
    arr = np.random.default_rng().integers(0, 256, (nh, nw), dtype=np.uint8)
    n = Image.fromarray(arr, "L").resize((pw, ph), Image.BILINEAR).convert("RGB")
    r, g, b = n.split()
    return Image.merge("RGB", (r.point(lambda v: int(v * 0.80)), g.point(lambda v: int(v * 0.90)), b))


def screen_image(pw: int, ph: int, mode: str = "off", ghost: float = 0.0, ghost_h: float = 0.62,
                 ghost_dy: float = 0.0, mood: str = "hollow", bowed: bool = False, noise: float = 0.24,
                 duo: float = 0.0, roll: float | None = None, bright: float = 1.0,
                 tear: float = 0.0, seed: bool = False) -> Image.Image:
    """Build one frame of the CRT screen content (RGB) at pw x ph pixels."""
    pw, ph = max(8, int(pw)), max(8, int(ph))
    if mode == "off":
        im = Image.new("RGB", (pw, ph), (10, 13, 22))
        d = ImageDraw.Draw(im)
        d.polygon([(pw * 0.08, 0), (pw * 0.28, 0), (0, ph * 0.60), (0, ph * 0.34)], fill=(24, 32, 48))
        d.polygon([(pw * 0.36, 0), (pw * 0.44, 0), (0, ph * 0.90), (0, ph * 0.72)], fill=(18, 24, 38))
        d.rectangle((pw * 0.66, ph * 0.30, pw * 0.86, ph * 0.62), fill=(16, 20, 32))
        return im

    if mode == "white":
        base = Image.new("RGB", (pw, ph), (226, 236, 250))
        nimg = _noise_img(pw, ph)
        return Image.blend(base, nimg, 0.22)

    # dim broadcast picture: wall + floor
    base = Image.new("RGB", (pw, ph), (60, 66, 76))
    d = ImageDraw.Draw(base)
    d.rectangle((0, int(ph * 0.74), pw, ph), fill=(42, 46, 56))
    d.line((0, int(ph * 0.74), pw, int(ph * 0.74)), fill=(88, 94, 104), width=max(2, ph // 120))
    d.rectangle((int(pw * 0.64), int(ph * 0.14), int(pw * 0.86), int(ph * 0.48)), fill=(76, 84, 96))
    d.line((int(pw * 0.75), int(ph * 0.14), int(pw * 0.75), int(ph * 0.48)), fill=(60, 68, 78), width=max(2, ph // 140))

    if ghost > 0.01:
        gh = max(8, int(ph * ghost_h))
        g = _tint(_ghost_px(gh, mood, bowed), (0.80, 0.86, 0.95), 1.0 if ghost >= 1 else ghost)
        gx = (pw - g.width) // 2
        gy = int(ph * (0.985 + ghost_dy) - gh)
        base.paste(g, (gx, gy), g)

    if duo > 0.01:
        # ending: mother and son together inside the TV, warm and calm
        warm_base = Image.new("RGB", (pw, ph), (118, 104, 86))
        d2 = ImageDraw.Draw(warm_base)
        d2.rectangle((0, int(ph * 0.76), pw, ph), fill=(96, 82, 66))
        d2.ellipse((pw * 0.12, ph * 0.10, pw * 0.88, ph * 0.78), fill=(150, 134, 108))
        gh = int(ph * 0.74)
        g = _tint(_ghost_px(gh, "hollow", False), (1.0, 0.94, 0.84), min(1.0, duo) * 0.95)
        warm_base.paste(g, (int(pw * 0.36 - g.width / 2), int(ph * 0.985 - gh)), g)
        bh = int(ph * 0.66)
        b = _tint(_rohan_px(bh, "front", "neutral", "open", "flat", "hold"), (1.0, 0.96, 0.88), min(1.0, duo) * 0.95)
        warm_base.paste(b, (int(pw * 0.70 - b.width / 2), int(ph * 0.985 - bh)), b)
        base = Image.blend(base, warm_base, min(1.0, duo))
        noise *= max(0.15, 1.0 - 0.7 * duo)

    # torn / bulging glass around the exit point
    if tear > 0.01:
        tcx, tcy = int(pw * 0.5), int(ph * 0.58)
        d = ImageDraw.Draw(base)
        for i in range(3):
            rr = int((0.08 + 0.10 * i + 0.06 * tear) * pw)
            d.ellipse((tcx - rr, tcy - rr, tcx + rr, tcy + rr), outline=(196, 214, 232), width=max(2, 2 + i))
        d.ellipse((tcx - int(pw * 0.07), tcy - int(pw * 0.07), tcx + int(pw * 0.07), tcy + int(pw * 0.07)),
                  fill=(8, 10, 18))

    if noise > 0:
        base = Image.blend(base, _noise_img(pw, ph), min(0.9, noise))

    # rolling bright bar (old TV)
    if roll is not None:
        bh = max(4, ph // 9)
        y0 = int((roll % 1.0) * (ph + bh)) - bh
        y0c, y1 = max(0, y0), min(ph, y0 + bh)
        if y1 > y0c:
            bar = base.crop((0, y0c, pw, y1))
            bar = Image.blend(bar, Image.new("RGB", bar.size, (170, 186, 206)), 0.28)
            base.paste(bar, (0, y0c))

    # scan lines
    d = ImageDraw.Draw(base)
    for yy in range(0, ph, 4):
        d.line((0, yy, pw, yy), fill=(20, 22, 30), width=1)

    if bright != 1.0:
        arr = np.asarray(base).astype(np.float32) * bright
        base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    return base


# ---------------------------------------------------------------------------
# Light helpers
# ---------------------------------------------------------------------------

def warm_light(frame: Image.Image, amount: float) -> Image.Image:
    amount = max(0.0, min(1.0, amount))
    if amount <= 0.001:
        return frame
    arr = np.asarray(frame).astype(np.float32)
    arr[..., 0] = arr[..., 0] * (1.0 + 0.34 * amount) + 20.0 * amount
    arr[..., 1] = arr[..., 1] * (1.0 + 0.24 * amount) + 10.0 * amount
    arr[..., 2] = arr[..., 2] * (1.0 + 0.10 * amount)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def tint_screen_light(frame: Image.Image, amount: float) -> Image.Image:
    """Cold blue TV glow wash (amount 0..1)."""
    amount = max(0.0, min(1.0, amount))
    if amount <= 0.001:
        return frame
    arr = np.asarray(frame).astype(np.float32)
    arr[..., 0] = arr[..., 0] * (1.0 + 0.06 * amount)
    arr[..., 1] = arr[..., 1] * (1.0 + 0.12 * amount) + 6.0 * amount
    arr[..., 2] = arr[..., 2] * (1.0 + 0.24 * amount) + 16.0 * amount
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
