"""New art for "बसंत टॉकीज़" Part 2 (FINAL) — "माँ का राज़".

Adds the Part 2 cast and sets on top of theater_art.py:
  * young Maa (22 years ago) with calm / scared / eyes-shut poses + 2 walk frames
  * Maa's back view and a big close-up whose eyes turn into the red-frock girl's
  * a dark home room for the ending
  * Ravi running from behind (2-step run cycle)
  * the red frock left on a seat
  * new screen contents: the girl reaching out of the screen, Tina calling from it
"""
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from . import theater_art as A
from .cartoon import BLACK, Pen
from .theater_fx import add_light, texture

W, H = 1080, 1920
RW, RH = A.RW, A.RH
RSW, RSH = A.RSW, A.RSH

# young Maa palette (22 years ago)
YSKIN = (214, 160, 120)
YSKIN_D = (176, 122, 86)
YHAIR = (24, 20, 24)
YMUSTARD = (214, 158, 58)
YMUSTARD_D = (172, 120, 38)
YDUPATTA = (176, 40, 42)
CREAM = (240, 232, 212)
GREEN = (62, 112, 84)
GREEN_D = (44, 82, 62)
GOLD = (226, 180, 84)
MAMA_SKIN = (182, 126, 88)
MAMA_SKIN_D = (150, 100, 68)


# ---------------------------------------------------------------------------
# Young Maa (22 years ago)
# ---------------------------------------------------------------------------
def _young_maa(expr: str = "calm", step: int = 0):
    img, pen = A._canvas(380, 800)
    cx = 190
    # legs / salwar with stride for the walk cycle
    sw = 0 if step == 0 else (16 if step > 0 else -16)
    for s, off in ((-1, sw), (1, -sw)):
        lx = cx + s * 34 + off
        pen.limb([(lx, 640), (lx, 790)], YMUSTARD, 46, ow=8)
        pen.ellipse(lx - 36, 772, lx + 36, 800, (150, 96, 62), ow=7)   # jooti
        pen.line([(lx - 26, 782), (lx + 22, 782)], fill=(226, 180, 84), width=6)
    # kameez body with folds and side slits
    pen.poly([(cx - 96, 268), (cx + 96, 268), (cx + 118, 664), (cx - 118, 664)], YMUSTARD, ow=9)
    pen.poly([(cx - 66, 300), (cx - 50, 300), (cx - 74, 650), (cx - 90, 650)], YMUSTARD_D, outline=False)
    pen.poly([(cx + 20, 300), (cx + 36, 300), (cx + 52, 650), (cx + 36, 650)], YMUSTARD_D, outline=False)
    pen.line([(cx - 104, 630), (cx + 104, 630)], fill=CREAM, width=12)
    pen.line([(cx - 104, 642), (cx + 104, 642)], fill=YMUSTARD_D, width=5)
    for k in range(5):
        pen.ellipse(cx - 76 + k * 34, 622, cx - 64 + k * 34, 634, (244, 214, 130), ow=2)
    # red dupatta across the chest and over the left shoulder
    pen.poly([(cx - 100, 262), (cx - 40, 276), (cx + 70, 560), (cx + 120, 640), (cx + 84, 652), (cx + 40, 560), (cx - 72, 302)],
             YDUPATTA, ow=7)
    pen.line([(cx - 84, 278), (cx + 56, 574)], fill=(132, 28, 34), width=5)
    for k in range(6):
        pen.ellipse(cx + 14 + k * 12, 520 + k * 18, cx + 26 + k * 12, 532 + k * 18, (244, 214, 130), ow=2)
    pen.poly([(cx - 98, 268), (cx - 52, 270), (cx - 40, 340), (cx - 88, 334)], (86, 140, 106), ow=6)
    # neck + gold chain
    pen.rect(cx - 26, 208, cx + 26, 286, YSKIN, ow=7)
    pen.rect(cx - 26, 208, cx + 26, 236, YSKIN_D, outline=False)
    pen.arc(cx - 40, 250, cx + 40, 310, 20, 160, fill=(238, 196, 100), width=6)
    pen.ellipse(cx - 12, 282, cx + 12, 310, (60, 44, 34), ow=5)
    pen.ellipse(cx - 5, 288, cx + 5, 298, (240, 200, 90), outline=False)
    # long braid over the right shoulder with ribbon + shine
    pen.limb([(cx + 74, 130), (cx + 84, 320), (cx + 70, 380)], YHAIR, 30, ow=7)
    pen.line([(cx + 74, 160), (cx + 82, 300)], fill=(74, 64, 74), width=5)
    pen.ellipse(cx + 56, 366, cx + 90, 396, (214, 40, 44), ow=5)
    pen.poly([(cx + 72, 392), (cx + 94, 428), (cx + 66, 414)], (214, 40, 44), ow=4)
    # head
    pen.ellipse(cx - 78, 70, cx + 78, 222, YSKIN, ow=9)
    pen.arc(cx - 68, 96, cx + 68, 216, 28, 152, fill=YSKIN_D, width=7)
    pen.ellipse(cx - 70, 152, cx - 38, 178, (236, 168, 132), outline=False)
    pen.ellipse(cx + 38, 152, cx + 70, 178, (236, 168, 132), outline=False)
    for s in (-1, 1):
        pen.ellipse(cx + s * 80 - 12, 134, cx + s * 80 + 12, 168, YSKIN, ow=5)
        pen.ellipse(cx + s * 80 - 12, 166, cx + s * 80 + 12, 192, (238, 196, 100), ow=4)
    # hair, fringe, side locks, shine
    pen.ellipse(cx - 84, 54, cx + 84, 136, YHAIR, ow=8)
    pen.poly([(cx - 80, 124), (cx - 34, 92), (cx, 122), (cx + 36, 92), (cx + 80, 124), (cx + 72, 62), (cx - 72, 62)], YHAIR, ow=5)
    pen.arc(cx - 64, 66, cx + 12, 118, 204, 326, fill=(76, 66, 76), width=6)
    pen.ellipse(cx - 92, 120, cx - 60, 210, YHAIR, ow=6)
    pen.ellipse(cx - 8, 128, cx + 8, 142, (176, 28, 34), outline=False)   # bindi
    # eyes / expression
    for s in (-1, 1):
        ex = cx + s * 34
        ey = 158
        if expr == "shut":
            pen.arc(ex - 24, ey - 10, ex + 24, ey + 22, 200, 340, fill=(26, 20, 24), width=8)
            pen.arc(ex - 22, ey - 14, ex + 22, ey + 18, 20, 160, fill=(116, 74, 52), width=4)
        elif expr == "scared":
            pen.ellipse(ex - 24, ey - 24, ex + 24, ey + 24, (252, 248, 240), ow=6)
            pen.ellipse(ex - 8, ey - 9, ex + 8, ey + 9, (56, 36, 28), outline=False)
            pen.ellipse(ex - 4, ey - 5, ex + 4, ey + 5, (20, 16, 20), outline=False)
            pen.ellipse(ex - 5, ey - 7, ex, ey - 2, (255, 255, 255), outline=False)
            pen.line([(ex - 28, ey - 42), (ex + 26, ey - 36)], width=7)
        else:
            pen.ellipse(ex - 22, ey - 16, ex + 22, ey + 16, (252, 248, 240), ow=6)
            pen.ellipse(ex - 16, ey - 14, ex + 16, ey + 14, (88, 54, 34), outline=False)
            pen.ellipse(ex - 10, ey - 10, ex + 10, ey + 10, (28, 20, 18), outline=False)
            pen.ellipse(ex - 10, ey - 12, ex - 2, ey - 4, (255, 255, 255), outline=False)
            pen.line([(ex - 26, ey - 32), (ex + 22, ey - 34)], width=7)
            pen.arc(ex - 24, ey - 20, ex + 24, ey + 24, 22, 158, fill=(116, 74, 52), width=4)
    # nose + mouth
    pen.line([(cx - 4, 172), (cx + 8, 198), (cx - 8, 202)], width=6)
    if expr == "scared":
        pen.ellipse(cx - 16, 210, cx + 16, 242, (48, 20, 24), ow=6)
        pen.rrect(cx - 10, 212, cx + 10, 220, r=3, fill=(240, 234, 222), ow=2)
    else:
        pen.ellipse(cx - 16, 210, cx + 16, 226, (170, 82, 78), ow=5)
        pen.line([(cx - 10, 218), (cx + 10, 218)], fill=(120, 46, 48), width=4)
    # arms; eyes-shut pose = both hands pressed over the eyes
    if expr == "shut":
        for s in (-1, 1):
            pen.limb([(cx + s * 96, 300), (cx + s * 120, 210), (cx + s * 66, 168)], YSKIN, 40, ow=8)
            pen.poly([(cx + s * 96 - 18, 280), (cx + s * 96 + 18, 280), (cx + s * 96 + 14, 310), (cx + s * 96 - 14, 310)], YMUSTARD, ow=6)
            pen.ellipse(cx + s * 44 - 34, 128, cx + s * 44 + 34, 208, YSKIN, ow=8)
            for k in range(3):
                pen.line([(cx + s * 30 - 16 + k * 10, 136), (cx + s * 30 - 10 + k * 10, 190)], fill=YSKIN_D, width=4)
    else:
        for s in (-1, 1):
            pen.limb([(cx + s * 96, 300), (cx + s * 118, 430), (cx + s * 104, 520)], YSKIN, 38, ow=8)
            pen.ellipse(cx + s * 104 - 22, 512, cx + s * 104 + 22, 566, YSKIN, ow=7)
            pen.poly([(cx + s * 96 - 22, 276), (cx + s * 96 + 22, 276), (cx + s * 96 + 16, 320), (cx + s * 96 - 16, 320)], YMUSTARD, ow=6)
    return img


@lru_cache(maxsize=None)
def young_maa(expr: str = "calm", step: int = 0) -> Image.Image:
    return _young_maa(expr, step)


# ---------------------------------------------------------------------------
# Maa's back view (home ending, before she turns)
# ---------------------------------------------------------------------------
@lru_cache(maxsize=None)
def maa_back() -> Image.Image:
    img, pen = A._canvas(400, 800)
    cx = 200
    # saree back with pallu drape and gold border
    pen.poly([(70, 300), (330, 300), (376, 800), (24, 800)], GREEN, ow=9)
    pen.poly([(cx + 6, 306), (cx + 92, 296), (cx + 150, 800), (cx + 44, 800)], GREEN_D, ow=7)
    pen.line([(cx + 20, 330), (cx + 70, 560), (cx + 110, 800)], fill=(34, 68, 52), width=6)
    pen.line([(cx + 80, 300), (cx + 140, 620), (cx + 150, 800)], fill=GOLD, width=7)
    for k in range(5):
        pen.ellipse(cx + 88 + k * 12, 420 + k * 62, cx + 104 + k * 12, 434 + k * 62, (244, 210, 130), ow=3)
    pen.line([(60, 610), (352, 610)], fill=GREEN_D, width=6)
    # shoulders / blouse back
    pen.poly([(70, 300), (330, 300), (340, 380), (60, 380)], (48, 86, 70), ow=7)
    # bun + hair with grey streaks
    pen.ellipse(cx - 74, 128, cx + 74, 262, (40, 34, 36), ow=9)
    pen.ellipse(cx - 66, 50, cx + 66, 190, (40, 34, 36), ow=8)
    pen.arc(cx - 46, 64, cx + 30, 138, 204, 326, fill=(94, 86, 92), width=8)
    pen.line([(cx - 40, 80), (cx - 34, 122)], fill=(176, 170, 166), width=5)
    pen.line([(cx + 14, 92), (cx + 20, 150)], fill=(150, 144, 142), width=4)
    # bun cover / gajra with small gold clips
    for k in range(5):
        a = math.radians(200 + k * 36)
        pen.ellipse(cx + 52 * math.cos(a) - 9, 132 + 40 * math.sin(a) - 9, cx + 52 * math.cos(a) + 9, 132 + 40 * math.sin(a) + 9,
                    (244, 236, 220), ow=3)
    pen.ellipse(cx - 14, 190, cx + 14, 214, (226, 180, 84), ow=4)
    # pallu end over right shoulder
    pen.poly([(300, 300), (346, 318), (360, 520), (320, 560)], (82, 134, 102), ow=7)
    pen.line([(330, 320), (346, 520)], fill=GOLD, width=6)
    return img


# ---------------------------------------------------------------------------
# Maa close-up: warm smile, eyes turn into the girl's (eye 0.0 -> 1.0)
# ---------------------------------------------------------------------------
def _maa_close(eye: float = 0.0):
    img, pen = A._canvas(560, 700)
    cx, cy = 280, 280
    e = max(0.0, min(1.0, eye))
    # shoulders + green saree + gold border + mangalsutra
    pen.poly([(40, 560), (150, 520), (cx - 60, 520), (cx + 60, 520), (410, 520), (520, 560), (560, 700), (0, 700)], GREEN, ow=10)
    pen.poly([(cx - 96, 524), (cx - 40, 560), (cx + 40, 560), (cx + 96, 524), (cx + 120, 700), (cx - 120, 700)], (82, 134, 102), ow=8)
    pen.line([(cx - 130, 620), (cx - 100, 700)], fill=GOLD, width=8)
    pen.line([(cx + 130, 620), (cx + 100, 700)], fill=GOLD, width=8)
    for k in range(7):
        bx = cx - 54 + k * 18
        by = 548 + (14 if 1 < k < 5 else 4)
        pen.ellipse(bx - 6, by - 6, bx + 6, by + 6, GOLD, ow=3)
    pen.ellipse(cx - 16, 556, cx + 16, 588, (60, 44, 34), ow=5)
    pen.ellipse(cx - 6, 562, cx + 6, 574, (240, 200, 90), outline=False)
    # neck
    pen.rect(cx - 44, 430, cx + 44, 530, MAMA_SKIN, ow=8)
    pen.rect(cx - 44, 430, cx + 44, 462, MAMA_SKIN_D, outline=False)
    # hair + bun + grey streaks + fringe
    pen.ellipse(cx - 210, cy - 190, cx + 210, cy + 60, (40, 34, 36), ow=10)
    pen.ellipse(cx - 196, cy - 166, cx + 196, cy + 170, MAMA_SKIN, ow=10)
    pen.ellipse(cx - 214, cy - 210, cx - 150, cy - 130, (44, 38, 40), ow=8)
    pen.poly([(cx - 190, cy - 74), (cx - 80, cy - 140), (cx - 4, cy - 70), (cx + 78, cy - 140), (cx + 190, cy - 70),
              (cx + 170, cy - 176), (cx - 170, cy - 180)], (44, 38, 40), ow=7)
    pen.arc(cx - 150, cy - 150, cx - 20, cy - 60, 202, 330, fill=(90, 82, 88), width=9)
    pen.line([(cx - 120, cy - 120), (cx - 112, cy - 80)], fill=(176, 170, 166), width=6)
    pen.line([(cx - 96, cy - 124), (cx - 88, cy - 86)], fill=(152, 146, 144), width=5)
    # jaw shade + cheeks + forehead light
    pen.arc(cx - 166, cy - 30, cx + 166, cy + 180, 26, 154, fill=(154, 104, 72), width=13)
    pen.ellipse(cx - 150, cy + 70, cx - 86, cy + 116, (212, 154, 114), outline=False)
    pen.ellipse(cx + 86, cy + 70, cx + 150, cy + 116, (176, 118, 84), outline=False)
    pen.ellipse(cx - 64, cy - 108, cx + 46, cy - 56, (206, 148, 106), outline=False)
    # ears + jhumkas + nose ring + bindi
    for s in (-1, 1):
        ex = cx + s * 192
        pen.ellipse(ex - 22, cy + 18, ex + 22, cy + 86, MAMA_SKIN, ow=7)
        pen.ellipse(ex - 12, cy + 32, ex + 10, cy + 72, MAMA_SKIN_D, outline=False)
        pen.ellipse(ex - 18, cy + 80, ex + 18, cy + 116, GOLD, ow=5)
        pen.poly([(ex - 26, cy + 116), (ex + 26, cy + 116), (ex + 38, cy + 162), (ex - 38, cy + 162)], GOLD, ow=5)
        for k in range(4):
            pen.ellipse(ex - 32 + k * 20, cy + 158, ex - 16 + k * 20, cy + 180, (246, 210, 120), ow=3)
    pen.arc(cx - 36, cy + 70, cx + 10, cy + 126, 20, 200, fill=GOLD, width=7)
    pen.ellipse(cx - 36, cy + 110, cx - 14, cy + 132, (246, 242, 232), ow=4)
    pen.ellipse(cx - 11, cy - 46, cx + 11, cy - 22, (176, 28, 34), outline=False)
    # eyes
    for s in (-1, 1):
        ex = cx + s * 70
        ey = cy + 26
        # bloodshot sclera as the eye value rises
        sclera = (int(248 - 16 * e), int(244 - 120 * e), int(236 - 128 * e))
        pen.ellipse(ex - 52, ey - 40, ex + 52, ey + 40, sclera, ow=8)
        # veins
        if e > 0.15:
            rng = random.Random(11 + s)
            for _ in range(int(2 + 5 * e)):
                vx = ex + rng.uniform(-46, 46)
                vy = ey + rng.uniform(-34, 34)
                pen.line([(vx, vy), (vx + rng.uniform(-16, 16), vy + rng.uniform(-14, 14)),
                          (vx + rng.uniform(-24, 24), vy + rng.uniform(-22, 22))], fill=(170, 26, 30), width=3)
        # iris: brown -> glowing red, pupil shrinks
        ir = (int(70 + 170 * e), int(42 - 14 * e), int(26))
        pen.ellipse(ex - 26, ey - 26, ex + 26, ey + 26, ir, outline=False)
        if e > 0.3:
            pen.ellipse(ex - 22, ey - 22, ex + 22, ey + 22, (255, int(70 - 40 * e), 50), outline=False)
            pen.ellipse(ex - 12, ey - 12, ex + 12, ey + 12, (255, 180, 120), outline=False)
        pr = int(13 - 8 * e)
        pen.ellipse(ex - pr, ey - pr, ex + pr, ey + pr, (18, 10, 12), outline=False)
        pen.ellipse(ex - 12, ey - 14, ex - 2, ey - 4, (255, 255, 255), outline=False)
        # brows, lids, lashes
        pen.line([(ex - 56, ey - 56), (ex + 52, ey - 48 + (10 if e > 0.4 else 0))], fill=(30, 24, 26), width=9)
        pen.arc(ex - 48, ey - 26, ex + 48, ey + 50, 26, 154, fill=(116, 74, 52), width=5)
        px = ex + s * 52
        for k in range(3):
            pen.line([(px - s * 4, ey - 20 + k * 12), (px + s * 14, ey - 30 + k * 14)], fill=(26, 22, 26), width=5)
        # dark bruise rings as it takes over
        if e > 0.35:
            pen.arc(ex - 60, ey - 52, ex + 60, ey + 56, 0, 360, fill=(72, 20, 26), width=int(4 + 8 * e))
    # nose + mouth: gentle smile; grin grows slightly with e
    pen.line([(cx - 6, cy + 75), (cx + 12, cy + 118), (cx - 12, cy + 124)], width=8)
    pen.ellipse(cx - 10, cy + 82, cx + 4, cy + 102, (218, 160, 118), outline=False)
    pen.ellipse(cx - 16, cy + 112, cx - 2, cy + 124, (122, 78, 56), outline=False)
    mw = int(34 + 30 * e)
    pen.arc(cx - mw, cy + 116, cx + mw, cy + 190 + int(20 * e), 18, 162, fill=(120, 40, 46), width=9)
    pen.arc(cx - mw + 8, cy + 126, cx + mw - 8, cy + 182, 22, 158, fill=(232, 220, 204), width=6)
    return img


@lru_cache(maxsize=None)
def maa_close(eye_q: int = 0) -> Image.Image:
    return _maa_close(eye_q / 20.0)


# ---------------------------------------------------------------------------
# Red frock left on a seat
# ---------------------------------------------------------------------------
@lru_cache(maxsize=None)
def frock_sprite() -> Image.Image:
    img, pen = A._canvas(320, 330)
    cx = 160
    # skirt flare lying over the seat
    pen.poly([(cx - 44, 150), (cx + 44, 150), (cx + 122, 300), (cx - 122, 300)], A.RED_FROCK, ow=9)
    pen.poly([(cx - 30, 160), (cx - 18, 160), (cx - 58, 292), (cx - 80, 292)], A.RED_D, outline=False)
    pen.poly([(cx + 14, 160), (cx + 26, 160), (cx + 60, 292), (cx + 44, 292)], A.RED_D, outline=False)
    pen.poly([(cx - 48, 220), (cx - 38, 220), (cx - 84, 296), (cx - 100, 296)], A.RED_D, outline=False)
    pen.line([(cx - 86, 268), (cx + 86, 268)], fill=A.RED_D, width=6)
    pen.rrect(cx - 122, 294, cx + 122, 312, r=8, fill=(236, 228, 214), ow=6)
    for k in range(7):
        pen.ellipse(cx - 100 + k * 30, 310, cx - 84 + k * 30, 324, (236, 228, 214), ow=4)
    # bodice with collar and bow
    pen.poly([(cx - 46, 66), (cx + 46, 66), (cx + 50, 156), (cx - 50, 156)], A.RED_FROCK, ow=9)
    pen.poly([(cx - 30, 64), (cx, 98), (cx + 30, 64)], (240, 232, 216), ow=5)
    pen.ellipse(cx - 26, 118, cx - 4, 142, (214, 60, 60), ow=4)
    pen.ellipse(cx + 4, 118, cx + 26, 142, (214, 60, 60), ow=4)
    pen.ellipse(cx - 6, 120, cx + 6, 136, (238, 104, 100), ow=4)
    # empty sleeves folded
    pen.limb([(cx - 48, 78), (cx - 92, 130)], A.RED_FROCK, 22, ow=7)
    pen.limb([(cx + 48, 78), (cx + 92, 130)], A.RED_FROCK, 22, ow=7)
    return img


# ---------------------------------------------------------------------------
# Ravi running away (back view, 2-step run cycle)
# ---------------------------------------------------------------------------
def _ravi_run(step: int = 0):
    img, pen = A._canvas(320, 600)
    cx = 160
    # legs stride
    sw = 34 if step >= 0 else -34
    pen.limb([(cx - 28, 350), (cx - 28 + sw, 450), (cx - 28 + sw * 1.5, 560)], A.PANTS, 48, ow=8)
    pen.limb([(cx + 28, 350), (cx + 28 - sw, 450), (cx + 28 - sw * 1.5, 560)], A.PANTS, 48, ow=8)
    for s in (-1, 1):
        fx = cx + s * 28 - s * sw * 1.5
        pen.ellipse(fx - 30, 548, fx + 34, 592, (40, 34, 36), ow=7)
    # blue shirt back with folds + collar
    pen.poly([(cx - 84, 150), (cx + 84, 150), (cx + 96, 400), (cx - 96, 400)], A.BLUE, ow=9)
    pen.poly([(cx - 60, 168), (cx - 40, 168), (cx - 54, 392), (cx - 76, 392)], A.BLUE_D, outline=False)
    pen.line([(cx, 176), (cx + 4, 392)], fill=A.BLUE_D, width=5)
    pen.poly([(cx - 40, 146), (cx, 176), (cx + 40, 146)], (54, 84, 122), ow=6)
    # swinging arms
    a = 1 if step >= 0 else -1
    pen.limb([(cx - 84, 180), (cx - 118, 280 - 50 * a), (cx - 96, 350 - 60 * a)], A.BLUE, 36, ow=8)
    pen.ellipse(cx - 104 - 18, 344 - 60 * a, cx - 104 + 18, 382 - 60 * a, A.SKIN, ow=7)
    pen.limb([(cx + 84, 180), (cx + 118, 280 + 50 * a), (cx + 96, 350 + 60 * a)], A.BLUE, 36, ow=8)
    pen.ellipse(cx + 104 - 18, 344 + 60 * a, cx + 104 + 18, 382 + 60 * a, A.SKIN, ow=7)
    # neck + head from behind
    pen.rect(cx - 22, 104, cx + 22, 156, A.SKIN_D, ow=6)
    pen.ellipse(cx - 66, 20, cx + 66, 140, A.SKIN, ow=8)
    pen.ellipse(cx - 70, 8, cx + 70, 86, A.HAIR, ow=8)
    pen.arc(cx - 52, 22, cx + 10, 76, 204, 326, fill=(76, 66, 74), width=6)
    for s in (-1, 1):
        pen.ellipse(cx + s * 68 - 9, 76, cx + s * 68 + 9, 108, A.SKIN, ow=5)
    return img


@lru_cache(maxsize=None)
def ravi_run_back(step: int = 0) -> Image.Image:
    return _ravi_run(step)


# ---------------------------------------------------------------------------
# Home room (ending)
# ---------------------------------------------------------------------------
@lru_cache(maxsize=None)
def home_bg() -> Image.Image:
    img = Image.new("RGB", (W, H), (44, 40, 50))
    pen = Pen(img, k=1.0)
    d = ImageDraw.Draw(img)
    # wall + wainscot + floor
    pen.rect(0, 0, W, 1520, (52, 48, 58), outline=False)
    for x in range(0, W, 150):
        pen.rect(x, 0, x + 46, 1520, (48, 44, 54), outline=False)
    pen.rect(0, 1080, W, 1520, (40, 38, 48), outline=False)
    pen.line([(0, 1080), (W, 1080)], fill=(28, 26, 34), width=7)
    for x in range(0, W, 120):
        pen.line([(x, 1080), (x, 1520)], fill=(34, 32, 42), width=4)
    pen.rect(0, 1520, W, H, (34, 28, 28), outline=False)
    pen.line([(0, 1520), (W, 1520)], width=8)
    # door (left) with dark night outside
    pen.rect(70, 380, 430, 1520, (66, 48, 34), ow=9)
    pen.rect(96, 404, 404, 1496, (10, 14, 30), ow=6)
    pen.rect(104, 1408, 396, 1496, (28, 32, 44), outline=False)   # doorstep
    pen.ellipse(120, 460, 230, 560, (200, 210, 230), ow=0)        # moonlit cloud
    pen.ellipse(104, 460, 210, 556, (16, 22, 44), ow=0)
    # open door leaf edge
    pen.poly([(404, 404), (470, 444), (470, 1470), (404, 1496)], (84, 60, 40), ow=7)
    pen.ellipse(436, 900, 458, 936, (196, 160, 90), ow=4)
    # window (right) with moon and bars
    pen.rect(690, 360, 990, 720, (50, 38, 28), ow=8)
    pen.rect(706, 376, 974, 704, (14, 20, 46), ow=6)
    pen.ellipse(880, 420, 944, 484, (244, 236, 204), ow=4)
    pen.line([(840, 376), (840, 704)], width=7)
    pen.line([(706, 540), (974, 540)], width=7)
    pen.poly([(686, 356), (742, 356), (728, 540), (716, 716), (672, 716)], (92, 52, 46), ow=6)
    pen.poly([(994, 356), (938, 356), (952, 540), (964, 716), (1004, 716)], (92, 52, 46), ow=6)
    # shelf with steel utensils + framed family photo
    pen.rect(540, 800, 1010, 826, (52, 38, 26), ow=7)
    for ux, uh in ((600, 56), (680, 42), (760, 64), (850, 48), (930, 58)):
        pen.ellipse(ux - 22, 760 - uh + 40, ux + 22, 820, (176, 184, 190), ow=5)
        pen.ellipse(ux - 10, 768 - uh + 40, ux + 10, 812, (206, 212, 216), outline=False)
    pen.rect(548, 560, 700, 760, (60, 40, 26), ow=7)
    pen.rect(562, 574, 686, 730, (200, 186, 154), ow=4)
    pen.ellipse(590, 600, 650, 668, A.SKIN, ow=4)       # Maa in photo
    pen.ellipse(590, 592, 650, 626, (40, 34, 36), ow=4)
    pen.ellipse(654, 622, 682, 656, A.SKIN, ow=4)       # small girl beside her
    pen.ellipse(652, 616, 684, 638, (24, 20, 24), ow=4)
    pen.poly([(660, 654), (680, 654), (686, 700), (654, 700)], A.RED_FROCK, ow=3)
    d.text((624, 746), "बसंत टॉकीज़", font=A.font(24), fill=(70, 48, 30), anchor="mm")
    # wooden table + chair (right, low)
    pen.rect(620, 1180, 1000, 1226, (96, 64, 40), ow=8)
    pen.rect(650, 1226, 700, 1560, (74, 48, 30), ow=7)
    pen.rect(920, 1226, 970, 1560, (74, 48, 30), ow=7)
    pen.ellipse(760, 1120, 880, 1180, (176, 184, 190), ow=6)   # thali
    pen.ellipse(786, 1128, 854, 1164, (120, 128, 134), ow=4)
    pen.ellipse(900, 1128, 956, 1176, (214, 220, 224), ow=5)   # steel glass
    pen.rect(906, 1090, 950, 1132, (206, 212, 216), ow=5)
    # hanging bulb + its cord
    pen.line([(540, 0), (540, 250)], fill=(14, 14, 20), width=4)
    pen.ellipse(512, 246, 568, 302, (250, 200, 90), ow=6)
    pen.ellipse(526, 260, 554, 288, (255, 244, 200), outline=False)
    # floor tiles + rug
    for k in range(5):
        fy = 1520 + k * k * 9 + k * 44
        pen.line([(0, fy), (W, fy)], fill=(28, 24, 24), width=4)
    for k in range(-4, 8):
        pen.line([(W / 2 + k * 90, 1520), (W / 2 + k * 230, H)], fill=(28, 24, 24), width=4)
    pen.rrect(300, 1620, 800, 1800, r=20, fill=(92, 40, 44), ow=6)
    pen.rrect(330, 1642, 770, 1778, r=14, fill=(120, 54, 56), ow=4)
    # lighting: dim warm bulb, cold moonlight from the door/window
    add_light(img, 540, 300, 360, 330, (255, 214, 140), 0.20)
    add_light(img, 250, 900, 300, 380, (140, 170, 230), 0.16)
    add_light(img, 840, 540, 200, 220, (150, 180, 236), 0.20)
    img = texture(img, 5.0, seed=57)
    return img


# ---------------------------------------------------------------------------
# New projector-screen contents
# ---------------------------------------------------------------------------
def _screen_base(pen: Pen, rng):
    """Dark old-film backdrop shared by the Part 2 screen shots."""
    pen.rect(0, 0, RSW, RSH, (22, 14, 20), outline=False)
    for x in range(0, RSW, 74):
        pen.rect(x, 0, x + 26, RSH, (28, 18, 24), outline=False)
    pen.rect(0, 360, RSW, RSH, (16, 10, 16), outline=False)
    for _ in range(16):
        px, py = rng.randint(10, RSW - 10), rng.randint(10, RSH - 10)
        pen.ellipse(px - 2, py - 2, px + 2, py + 2, (238, 228, 204), outline=False)
    pen.line([(706, 0), (702, 150), (708, 300), (704, RSH)], fill=(214, 202, 180), width=2)


def _reach_arm(pen: Pen, progress: float):
    """The girl's arm reaching out of the screen from the lower right, growing."""
    p = max(0.0, min(1.0, progress))
    if p <= 0.02:
        return
    hand_x = 660 - 210 * p
    hand_y = 470 - 150 * p
    scale = 0.55 + 0.75 * p
    # red sleeve from the bottom-right corner
    pen.limb([(RSW - 20, RSH + 40), ((RSW - 20 + hand_x) / 2 + 30, (RSH + hand_y) / 2 + 40), (hand_x + 26, hand_y + 34)],
             A.RED_FROCK, 66 * scale, ow=9)
    pen.limb([((RSW - 20 + hand_x) / 2 + 34, (RSH + hand_y) / 2 + 40), (hand_x + 26, hand_y + 34)], (236, 228, 214), 14 * scale, ow=5)
    # palm
    pen.ellipse(hand_x - 40 * scale, hand_y - 34 * scale, hand_x + 40 * scale, hand_y + 34 * scale, A.SKIN, ow=8)
    # four fingers fanning up-left + thumb
    for k, ang in enumerate((-150, -120, -92, -64)):
        a = math.radians(ang)
        fx = hand_x + math.cos(a) * 84 * scale
        fy = hand_y + math.sin(a) * 84 * scale
        pen.limb([(hand_x + math.cos(a) * 22 * scale, hand_y + math.sin(a) * 22 * scale), (fx, fy)], A.SKIN, 20 * scale, ow=7)
    pen.limb([(hand_x + 22 * scale, hand_y + 6 * scale), (hand_x + 78 * scale, hand_y + 40 * scale)], A.SKIN, 20 * scale, ow=7)
    # fingertips catch the light
    for k, ang in enumerate((-150, -120, -92, -64)):
        a = math.radians(ang)
        fx = hand_x + math.cos(a) * 84 * scale
        fy = hand_y + math.sin(a) * 84 * scale
        pen.ellipse(fx - 7 * scale, fy - 7 * scale, fx + 7 * scale, fy + 7 * scale, (238, 186, 148), outline=False)


def _screen_girl(t: float, reach_q: int = 0, white: bool = True):
    """The red-frock girl on the projector screen, smiling, reaching out."""
    img, pen = A._canvas(RSW, RSH)
    rng = random.Random(9)
    _screen_base(pen, rng)
    # red glow behind her
    add_light(img, 400 * 2, 230 * 2, 900, 620, (120, 20, 26), 0.55)
    # her close-up kept as a separate sprite, pasted after scaling (canvas is 2x)
    g = A.girl_close(white)
    th = 860
    tw = int(g.width * th / g.height)
    gs = g.resize((tw, th), Image.LANCZOS)
    img.paste(gs, (330 * 2 - gs.width // 2, 12 * 2), gs)
    # the reaching hand drawn on top (pen uses k=2 canvas)
    _reach_arm(pen, reach_q / 20.0)
    # cold rim light on her face + film flicker specks
    if int(t * 12) % 3 == 0:
        pen.line([(40, 40), (150, 120), (100, 210)], fill=(240, 240, 236), width=4)
    return img.resize((RSW, RSH), Image.LANCZOS)


def screen_girl(t: float, reach_q: int = 0, white: bool = True) -> Image.Image:
    return _screen_girl(t, reach_q, white)


def _screen_tina(t: float, glitch_q: int = 0):
    """Tina's face flickering on the screen, calling 'bhaiya... dekh lo'."""
    img, pen = A._canvas(RSW, RSH)
    rng = random.Random(17)
    _screen_base(pen, rng)
    add_light(img, 444 * 2, 220 * 2, 720, 520, (60, 40, 60), 0.55)
    tt = A.tina_turn()
    th = 868
    tw = int(tt.width * th / tt.height)
    ts = tt.resize((tw, th), Image.LANCZOS)
    jx = rng.randint(-14, 14)
    img.paste(ts, (444 * 2 - ts.width // 2 + jx, 6 * 2), ts)
    g = max(0.0, min(1.0, glitch_q / 20.0))
    # open mouth pulse over her smile (calling out)
    if g > 0.25:
        mo = int(26 + 12 * math.sin(t * 16.0))
        pen.ellipse(444 - mo, 208, 444 + mo, 208 + mo * 1.5, (30, 12, 16), ow=6)
        pen.rrect(444 - mo + 8, 210, 444 + mo - 8, 222, r=4, fill=(238, 230, 214), outline=False)
    # glitch bars + tear lines
    if g > 0.15:
        for _ in range(int(3 + 10 * g)):
            gy = rng.randint(0, RSH - 16)
            gh = rng.randint(4, 18)
            gx = rng.randint(0, 260)
            gw = rng.randint(180, 620)
            strip = img.crop((gx * 2, gy * 2, min(RSW * 2, (gx + gw) * 2), (gy + gh) * 2))
            img.paste(strip, (min(RSW * 2 - strip.width, max(0, (gx + rng.randint(-70, 70)) * 2)), gy * 2))
        if g > 0.6:
            pen.line([(90, 60), (260, 200), (200, 300), (430, 430)], fill=(236, 240, 240), width=4)
            pen.line([(720, 40), (620, 170), (700, 250), (560, 380)], fill=(236, 240, 240), width=4)
    # white tear glints on her eyes
    for s in (-1, 1):
        ex = 444 + s * 66
        pen.line([(ex, 154), (ex - 4, 204)], fill=(244, 248, 250), width=5)
    return img.resize((RSW, RSH), Image.LANCZOS)


def screen_tina(t: float, glitch_q: int = 0) -> Image.Image:
    return _screen_tina(t, glitch_q)


def screen_static(t: float) -> Image.Image:
    """Pure snow / dead signal (for the moment the film snaps off)."""
    rng = random.Random(int(t * 60))
    img = Image.new("RGB", (RSW, RSH), (14, 16, 18))
    d = ImageDraw.Draw(img)
    for _ in range(900):
        x, y = rng.randint(0, RSW - 1), rng.randint(0, RSH - 1)
        v = rng.randint(40, 220)
        d.point((x, y), fill=(v, v, v))
    for _ in range(5):
        y = rng.randint(0, RSH - 12)
        d.rectangle((0, y, RSW, y + rng.randint(2, 10)), fill=(180, 184, 184))
    return img


def sepia(img: Image.Image, amount: float = 0.55) -> Image.Image:
    """Warm brown flashback tint."""
    if amount <= 0:
        return img
    a = img.convert("RGB")
    r, g, b = a.split()
    r = r.point(lambda v: min(255, int(v * 1.06)))
    g = g.point(lambda v: min(255, int(v * 0.96)))
    b = b.point(lambda v: int(v * 0.70))
    out = Image.merge("RGB", (r, g, b))
    return Image.blend(a, out, amount)
