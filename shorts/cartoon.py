"""Procedural flat 2D cartoon art: backgrounds + character cutouts.

The look matches simple flat vector cartoons: flat fills, thick black ink
outlines, simple faces, no texture, no gradients. Everything is drawn with
Pillow so it is instant and never fails.
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
BLACK = (14, 12, 16)

COLORS = {
    "red": (186, 56, 48), "maroon": (120, 36, 44), "blue": (54, 94, 150),
    "navy": (36, 52, 92), "green": (66, 116, 86), "olive": (110, 122, 72),
    "yellow": (230, 182, 66), "orange": (214, 126, 52), "pink": (214, 126, 142),
    "purple": (110, 72, 140), "brown": (124, 84, 54), "grey": (138, 140, 150),
    "white": (232, 230, 224), "cream": (226, 212, 182), "black": (38, 34, 40),
    "teal": (52, 110, 112),
}
SKINS = {"light": (230, 180, 134), "medium": (194, 136, 96), "dark": (146, 94, 62)}
HAIRS = {"black": (26, 22, 24), "brown": (74, 50, 36), "grey": (150, 150, 158), "white": (226, 226, 226)}

SETTINGS = ("village", "road", "forest", "haveli", "room", "corridor", "terrace")
TIMES = ("night", "dusk", "day", "dark")
PROPS = (
    "lantern", "mirror", "photo", "doll", "bed", "table", "chair", "almirah", "door",
    "window", "well", "handpump", "tree", "swing", "bench", "trunk", "clock", "cradle",
    "tv", "cycle", "scarecrow", "grave", "cot",
)
WALL_PROPS = {"mirror", "photo", "clock", "lantern", "window", "tv", "door"}
OUTDOOR_OK = {"tree", "well", "handpump", "swing", "bench", "cycle", "scarecrow", "grave", "lantern", "doll", "cot"}

# Words in the narration that must show up as props in the picture.
KEYWORD_PROPS = (
    ("mirror", ("आईन", "आइन", "शीश", "मिरर")),
    ("photo", ("तस्वीर", "फोटो", "चित्र", "एल्बम", "अलबम")),
    ("doll", ("गुड़िया", "गुड़िय", "पुतली", "खिलौन")),
    ("bed", ("बिस्तर", "पलंग")),
    ("cot", ("चारपाई", "खटिया", "चौकी")),
    ("almirah", ("अलमारी", "आलमारी")),
    ("trunk", ("संदूक", "सन्दूक", "बक्सा", "बक्से")),
    ("cradle", ("पालना", "पालने", "झूला")),
    ("clock", ("घड़ी", "घड़ियाँ")),
    ("door", ("दरवाज", "किवाड़", "द्वार")),
    ("window", ("खिड़की", "खिडकी")),
    ("well", ("कुआँ", "कुएँ", "कुए", "कुआ")),
    ("handpump", ("हैंडपंप", "चापाकल", "पंप")),
    ("tree", ("पेड़", "पेड़ों", "पीपल", "बरगद")),
    ("swing", ("झूला", "झूले")),
    ("bench", ("बेंच", "तख्त")),
    ("tv", ("टीवी", "टेलीविजन")),
    ("cycle", ("साइकिल", "साइकिलें")),
    ("scarecrow", ("बिजूका", "बुत")),
    ("grave", ("कब्र", "कबर", "कब्रों")),
    ("lantern", ("लालटेन", "दीया", "दिये", "मोमबत्ती")),
    ("table", ("मेज़", "टेबल")),
    ("chair", ("कुर्सी")),
)


def props_from_narration(text: str, limit: int = 3) -> list[str]:
    """Pick props from the narration words so the picture matches the story."""
    text = str(text or "")
    found: list[str] = []
    for name, words in KEYWORD_PROPS:
        if any(w in text for w in words) and name not in found:
            found.append(name)
    return found[:limit]


def _c(name, default):
    return COLORS.get(name, default)


class Pen:
    """Draws in output pixel coordinates, scaled by k (supersampling)."""

    def __init__(self, img, k=2.0):
        self.img = img
        self.d = ImageDraw.Draw(img)
        self.k = k

    def _w(self, n):
        return max(1, int(round(n * self.k)))

    def _box(self, x0, y0, x1, y1):
        return (x0 * self.k, y0 * self.k, x1 * self.k, y1 * self.k)

    def rect(self, x0, y0, x1, y1, fill, ow=6, outline=True):
        self.d.rectangle(self._box(x0, y0, x1, y1), fill=fill,
                         outline=BLACK if outline else None, width=self._w(ow) if outline else 0)

    def rrect(self, x0, y0, x1, y1, r, fill, ow=6, outline=True):
        r = max(0.0, min(r, (x1 - x0) / 2 - 0.5, (y1 - y0) / 2 - 0.5))
        self.d.rounded_rectangle(self._box(x0, y0, x1, y1), radius=r * self.k, fill=fill,
                                 outline=BLACK if outline else None, width=self._w(ow) if outline else 0)

    def ellipse(self, x0, y0, x1, y1, fill, ow=6, outline=True):
        self.d.ellipse(self._box(x0, y0, x1, y1), fill=fill,
                       outline=BLACK if outline else None, width=self._w(ow) if outline else 0)

    def poly(self, pts, fill, ow=6, outline=True):
        p = [(x * self.k, y * self.k) for x, y in pts]
        self.d.polygon(p, fill=fill)
        if outline and ow > 0:
            self.d.line(p + [p[0]], fill=BLACK, width=self._w(ow), joint="curve")

    def line(self, pts, fill=BLACK, width=6):
        self.d.line([(x * self.k, y * self.k) for x, y in pts], fill=fill, width=self._w(width), joint="curve")

    def arc(self, x0, y0, x1, y1, a0, a1, fill=BLACK, width=5):
        self.d.arc(self._box(x0, y0, x1, y1), a0, a1, fill=fill, width=self._w(width))

    def limb(self, pts, fill, width, ow=6):
        """Thick rounded limb: black outline first, then color inside."""
        p = [(x * self.k, y * self.k) for x, y in pts]
        w = max(1, int(round(width * self.k)))
        owp = self._w(ow)
        tw = w + 2 * owp
        self.d.line(p, fill=BLACK, width=tw, joint="curve")
        for x, y in (p[0], p[-1]):
            r = tw / 2.0
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=BLACK)
        self.d.line(p, fill=fill, width=w, joint="curve")
        for x, y in (p[0], p[-1]):
            r = w / 2.0
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def _blob(pen, circles, fill, ow=6):
    """Union of circles with one clean black outline."""
    for cx, cy, r in circles:
        pen.ellipse(cx - r - ow, cy - r - ow, cx + r + ow, cy + r + ow, BLACK, outline=False)
    for cx, cy, r in circles:
        pen.ellipse(cx - r, cy - r, cx + r, cy + r, fill, outline=False)


# ---------------------------------------------------------------------------
# Backgrounds (1080x1920)
# ---------------------------------------------------------------------------

SKY = {
    "night": (26, 32, 62), "dusk": (74, 52, 96), "day": (112, 156, 190), "dark": (10, 10, 20),
}


def _sky(pen, time, rng, horizon=1400, moon=True):
    pen.rect(0, 0, W, horizon, SKY.get(time, SKY["night"]), outline=False)
    if time in ("night", "dark", "dusk"):
        for _ in range(46 if time != "dusk" else 16):
            x, y = rng.randint(20, W - 20), rng.randint(16, int(horizon * 0.55))
            r = rng.choice([2, 2, 3, 4])
            pen.ellipse(x - r, y - r, x + r, y + r, (238, 234, 208), outline=False)
        if moon:
            mx, my = rng.choice([210, 850]), rng.randint(230, 330)
            mr = 84
            pen.ellipse(mx - mr, my - mr, mx + mr, my + mr, (246, 238, 196), ow=7)
            pen.ellipse(mx - 34, my - 26, mx - 4, my + 4, (226, 214, 168), outline=False)
            pen.ellipse(mx + 18, my + 16, mx + 40, my + 38, (226, 214, 168), outline=False)
        cloud = (84, 94, 130)
    else:
        cloud = (210, 222, 228)
    for _ in range(2):
        cx, cy = rng.randint(120, W - 120), rng.randint(330, horizon - 420)
        s = rng.uniform(0.8, 1.3)
        _blob(pen, [(cx - 90 * s, cy, 55 * s), (cx, cy - 26 * s, 74 * s), (cx + 96 * s, cy + 6 * s, 58 * s),
                    (cx + 20 * s, cy + 26 * s, 62 * s)], cloud, ow=0)


def _ridge(pen, rng, y, amp, color, bottom):
    ph1, ph2 = rng.random() * 6, rng.random() * 6
    pts = [(0, y)]
    for x in range(0, W + 31, 30):
        yy = y - amp * (0.55 * math.sin(x / 210.0 + ph1) + 0.35 * math.sin(x / 97.0 + ph2))
        pts.append((x, yy))
    top = pts[1:-1] if pts[-1][0] > W else pts[1:]
    poly = pts + [(W, bottom), (0, bottom)]
    pen.poly(poly, color, outline=False)
    pen.line(pts, width=7)


def _cloud_bg_only():
    pass


def _outdoor_base(pen, time, rng, ground_y, ground_color):
    _sky(pen, time, rng, horizon=ground_y + 40)
    _ridge(pen, rng, ground_y - 260, 70, (34, 58, 64), ground_y + 20)
    _ridge(pen, rng, ground_y - 110, 44, (56, 82, 70), ground_y + 20)
    pen.rect(0, ground_y, W, H, ground_color, outline=False)
    pen.line([(0, ground_y), (W, ground_y)], width=8)


def _cloud_tree(pen, cx, base_y, h, rng, leaf=(40, 70, 60), trunk=(70, 48, 36)):
    tw = max(26, h * 0.16)
    pen.poly([(cx - tw, base_y), (cx + tw, base_y), (cx + tw * 0.66, base_y - h * 0.62),
              (cx - tw * 0.66, base_y - h * 0.62)], trunk, ow=7)
    c = [(cx, base_y - h * 0.74, h * 0.34), (cx - h * 0.26, base_y - h * 0.60, h * 0.24),
         (cx + h * 0.27, base_y - h * 0.62, h * 0.25), (cx - h * 0.08, base_y - h * 0.92, h * 0.24),
         (cx + h * 0.12, base_y - h * 0.88, h * 0.19)]
    _blob(pen, [(x, y, r * rng.uniform(0.92, 1.08)) for x, y, r in c], leaf, ow=7)


def _house(pen, cx, base_y, w, h, rng, lit=True):
    wall = rng.choice([(124, 104, 86), (112, 98, 92), (134, 110, 88)])
    roof = rng.choice([(88, 50, 46), (72, 52, 60), (96, 60, 44)])
    x0, x1, top = cx - w / 2, cx + w / 2, base_y - h
    pen.rect(x0, top, x1, base_y, wall, ow=7)
    pen.poly([(x0 - 20, top + 6), (cx, top - h * 0.34), (x1 + 20, top + 6)], roof, ow=7)
    dw, dh = w * 0.20, h * 0.42
    pen.rrect(cx - dw / 2, base_y - dh, cx + dw / 2, base_y, r=4, fill=(66, 42, 34), ow=5)
    kx, ky = cx + dw * 0.24, base_y - dh * 0.5
    pen.ellipse(kx - 4, ky - 4, kx + 4, ky + 4, (236, 204, 96), outline=False)
    for side in (-1, 1):
        wx, wy = cx + side * w * 0.31, top + h * 0.24
        ww, wh = w * 0.15, w * 0.17
        fill = (250, 214, 120) if lit and rng.random() < 0.75 else (34, 40, 62)
        pen.rect(wx - ww / 2, wy, wx + ww / 2, wy + wh, fill, ow=5)
        pen.line([(wx, wy), (wx, wy + wh)], width=4)
        pen.line([(wx - ww / 2, wy + wh / 2), (wx + ww / 2, wy + wh / 2)], width=4)


def bg_village(pen, time, seed):
    rng = random.Random(seed)
    gy = 1420
    _outdoor_base(pen, time, rng, gy, (50, 68, 58))
    xs = [170, 430, 880] if rng.random() < 0.5 else [200, 700, 930]
    for i, cx in enumerate(xs):
        _house(pen, cx, gy + 18 + i * 6, rng.randint(180, 230), rng.randint(190, 250), rng, lit=True)
    _cloud_tree(pen, rng.choice([70, 1010]), gy + 10, rng.randint(380, 470), rng)
    # dirt path in the middle
    pen.poly([(470, gy + 10), (610, gy + 10), (820, H), (260, H)], (92, 80, 66), ow=6)


def bg_road(pen, time, seed):
    rng = random.Random(1)
    gy = 1430
    _outdoor_base(pen, time, rng, gy, (46, 60, 54))
    pen.poly([(490, gy + 4), (590, gy + 4), (1010, H), (70, H)], (62, 62, 74), ow=7)
    for y0, y1, w0 in ((1500, 1570, 16), (1650, 1760, 24), (1840, 1920, 34)):
        pen.poly([(540 - w0 / 2, y0), (540 + w0 / 2, y0), (540 + w0 * 0.7, y1), (540 - w0 * 0.7, y1)],
                 (232, 214, 150), outline=False)
    for cx, h in ((110, 430), (980, 400)):
        _cloud_tree(pen, cx, gy + 30, h, rng)
    # street light pole
    px = 900
    pen.rect(px - 9, gy - 430, px + 9, gy + 30, (50, 52, 62), ow=6)
    pen.line([(px, gy - 430), (px - 70, gy - 470)], width=12)
    pen.ellipse(px - 96, gy - 486, px - 60, gy - 456, (250, 226, 140), ow=6)


def bg_forest(pen, time, seed):
    rng = random.Random(seed)
    gy = 1450
    _outdoor_base(pen, time, rng, gy, (48, 66, 58))
    for cx in (80, 250, 1000, 860):
        h = rng.randint(820, 1050)
        tw = rng.randint(46, 70)
        pen.poly([(cx - tw, gy + 20), (cx + tw, gy + 20), (cx + tw * 0.7, gy - h), (cx - tw * 0.7, gy - h)],
                 rng.choice([(76, 56, 46), (62, 52, 50)]), ow=7)
    for cx in (170, 470, 640, 930):
        cy = rng.randint(330, 520)
        r = rng.randint(170, 220)
        _blob(pen, [(cx - r * 0.6, cy + 40, r * 0.7), (cx, cy, r), (cx + r * 0.65, cy + 30, r * 0.72),
                    (cx, cy + 80, r * 0.8)], (46, 86, 72), ow=7)
    pen.poly([(430, gy + 4), (650, gy + 4), (860, H), (220, H)], (84, 72, 64), ow=6)
    for _ in range(5):
        x = rng.randint(80, W - 80)
        y = rng.randint(gy + 60, H - 60)
        pen.ellipse(x - 26, y - 9, x + 26, y + 9, (104, 90, 78), outline=False)


def bg_haveli(pen, time, seed):
    rng = random.Random(seed)
    gy = 1440
    _outdoor_base(pen, time, rng, gy, (46, 60, 54))
    cx, wall_w, top, base = 540, 780, 520, gy + 6
    wall = (118, 106, 102)
    dark = (104, 92, 92)
    pen.rect(cx - wall_w / 2, top, cx + wall_w / 2, base, wall, ow=8)
    pen.rect(cx - wall_w / 2 - 26, top - 50, cx + wall_w / 2 + 26, top + 4, dark, ow=8)
    for dx in (-250, 0, 250):
        pen.rrect(cx + dx - 62, top - 128, cx + dx + 62, top - 40, r=62, fill=dark, ow=7)
        pen.rrect(cx + dx - 40, top - 100, cx + dx + 40, top - 40, r=40, fill=(60, 54, 60), ow=5)
    pen.line([(cx - wall_w / 2, top + 250), (cx + wall_w / 2, top + 250)], width=8)
    gw, gh = 220, 400
    pen.rrect(cx - gw / 2, base - gh, cx + gw / 2, base, r=gw / 2, fill=(16, 14, 22), ow=8)
    pen.rrect(cx - gw / 2 + 30, base - gh + 46, cx + gw / 2 - 30, base - 10, r=(gw - 60) / 2,
              fill=(8, 8, 14), ow=5)
    for row_y in (top + 70, top + 300):
        for dx in (-250, 0, 250):
            if row_y > top + 100 and dx == 0:
                continue
            ww, wh = 104, 140
            lit = rng.random() < 0.55
            fill = (250, 214, 120) if lit else (30, 34, 54)
            pen.rrect(cx + dx - ww / 2, row_y, cx + dx + ww / 2, row_y + wh, r=ww / 2, fill=fill, ow=6)
            pen.rect(cx + dx - ww / 2, row_y + wh * 0.45, cx + dx + ww / 2, row_y + wh, fill=fill, ow=6)
            pen.line([(cx + dx, row_y), (cx + dx, row_y + wh)], width=4)
        if row_y == top + 70:
            pen.line([(cx - wall_w / 2 + 20, row_y + 150), (cx + wall_w / 2 - 20, row_y + 150)], width=7)
    # cracks
    pen.line([(cx - 330, top + 30), (cx - 300, top + 90), (cx - 318, top + 150)], width=5)
    pen.line([(cx + 320, top + 500), (cx + 292, top + 560), (cx + 312, top + 620)], width=5)
    _cloud_tree(pen, rng.choice([70, 1015]), gy + 20, rng.randint(430, 520), rng)


def bg_room(pen, time, seed):
    rng = random.Random(seed)
    wall = ((92, 82, 96), (88, 80, 76), (78, 88, 104))[seed % 3]
    floor = ((78, 58, 46), (66, 60, 58), (86, 62, 50))[(seed // 3) % 3]
    fy = 1500
    pen.rect(0, 0, W, fy, wall, outline=False)
    pen.rect(0, fy, W, H, floor, outline=False)
    pen.line([(0, fy), (W, fy)], width=8)
    pen.line([(0, fy + 36), (W, fy + 36)], width=4, fill=(42, 34, 36))
    for x in range(180, W, 240):
        pen.line([(x, 120), (x, fy - 30)], width=4, fill=(72, 64, 78) if wall[0] > 80 else (64, 62, 74))
    # window with night view (side alternates between scenes)
    wx = 250 if (seed // 2) % 2 == 0 else 830
    _window(pen, wx, 470, 250, 300, time, rng)
    dx = 830 if wx < 540 else 250
    pen.rrect(dx - 115, fy - 500, dx + 115, fy, r=6, fill=(104, 66, 46), ow=7)
    pen.rrect(dx - 86, fy - 468, dx + 86, fy - 258, r=4, fill=(116, 76, 52), ow=5)
    pen.rrect(dx - 86, fy - 236, dx + 86, fy - 28, r=4, fill=(116, 76, 52), ow=5)
    hx, hy = dx + 70, fy - 240
    pen.ellipse(hx - 11, hy - 11, hx + 11, hy + 11, (236, 204, 96), ow=5)


def _window(pen, cx, top, w, h, time, rng, bars=True):
    x0, x1 = cx - w / 2, cx + w / 2
    pen.rect(x0 - 16, top - 16, x1 + 16, top + h + 16, (108, 74, 48), ow=7)
    pen.rect(x0, top, x1, top + h, (24, 30, 60) if time in ("night", "dark", "dusk") else (120, 164, 196), ow=6)
    if time in ("night", "dark", "dusk"):
        pen.ellipse(x0 + w * 0.56, top + h * 0.14, x0 + w * 0.56 + 52, top + h * 0.14 + 52, (246, 238, 196), ow=5)
        for _ in range(5):
            sx, sy = rng.randint(int(x0 + 14), int(x1 - 14)), rng.randint(int(top + 12), int(top + h * 0.48))
            pen.ellipse(sx - 3, sy - 3, sx + 3, sy + 3, (238, 234, 208), outline=False)
    if bars:
        pen.line([(cx, top), (cx, top + h)], width=8)
        pen.line([(x0, top + h / 2), (x1, top + h / 2)], width=8)
    # curtain on one side
    pen.poly([(x0 - 18, top - 16), (x0 + 52, top - 16), (x0 + 26, top + h * 0.55), (x0 + 44, top + h + 16),
              (x0 - 18, top + h + 16)], (110, 48, 48), ow=6)


def bg_corridor(pen, time, seed):
    rng = random.Random(seed)
    wall = (86, 80, 98)
    floor = (66, 54, 50)
    pen.rect(0, 0, W, H, wall, outline=False)
    bx0, bx1, by0, by1 = 350, 730, 620, 1200
    pen.rect(bx0, by0, bx1, by1, (76, 70, 88), ow=8)
    pen.poly([(0, 0), (W, 0), (bx1, by0), (bx0, by0)], (52, 48, 64), ow=8)
    pen.poly([(0, 0), (bx0, by0), (bx0, by1), (0, H)], (78, 72, 90), ow=8)
    pen.poly([(W, 0), (bx1, by0), (bx1, by1), (W, H)], (78, 72, 90), ow=8)
    pen.poly([(bx0, by1), (bx1, by1), (W, H), (0, H)], floor, ow=8)
    # end door
    pen.rrect(470, 830, 610, by1, r=4, fill=(58, 40, 34), ow=7)
    kx, ky = 588, 1020
    pen.ellipse(kx - 8, ky - 8, kx + 8, ky + 8, (236, 204, 96), outline=False)
    # side doors on the left wall
    for i, (xa, xb, ya, yb) in enumerate(((50, 190, 560, 1500), (230, 300, 760, 1260))):
        pen.poly([(xa + 40, ya), (xb, ya + 90), (xb, yb - 90), (xa + 40, yb)], (84, 56, 42), ow=7)
        kx = xb - 22
        ky = (ya + yb) / 2 + 60
        pen.ellipse(kx - 7, ky - 7, kx + 7, ky + 7, (236, 204, 96), outline=False)
    # mirror on the right wall
    pen.poly([(1000, 640), (930, 700), (930, 1180), (1000, 1320)], (112, 76, 48), ow=7)
    pen.poly([(984, 700), (948, 736), (948, 1140), (984, 1240)], (124, 152, 172), ow=5)
    pen.line([(956, 800), (978, 760)], fill=(206, 222, 232), width=8)
    # ceiling tube light
    pen.rect(488, 70, 592, 100, (246, 232, 168), ow=6)
    for rx in (500, 540, 580):
        pen.line([(rx, 104), (rx - 26 if rx < 540 else rx + 26, 190)], fill=(246, 232, 168), width=5)
    # floor lines (perspective)
    for xb in (200, 340, 740, 880):
        pen.line([(540 + (xb - 540) * 0.35, by1), (xb, H)], fill=(44, 36, 36), width=5)


def bg_terrace(pen, time, seed):
    rng = random.Random(seed)
    _sky(pen, time, rng, horizon=1360)
    for x in range(-20, W, 90):
        bh = rng.randint(140, 420)
        bw = rng.randint(76, 110)
        pen.rect(x, 1340 - bh, x + bw, 1340, (30, 36, 60) if time in ("night", "dark", "dusk") else (96, 108, 128), ow=5)
        if time in ("night", "dark", "dusk") and rng.random() < 0.6:
            for wy in range(1340 - bh + 26, 1320, 70):
                for wx in (x + 20, x + 54):
                    if rng.random() < 0.5:
                        pen.rect(wx, wy, wx + 16, wy + 26, (248, 216, 120), outline=False)
    pen.rect(0, 1340, W, 1560, (98, 90, 98), ow=8)
    pen.rect(0, 1560, W, H, (72, 68, 80), outline=False)
    pen.line([(0, 1560), (W, 1560)], width=8)
    # water tank
    pen.rect(760, 1100, 980, 1340, (54, 60, 76), ow=7)
    pen.rect(786, 1230, 806, 1340, (44, 48, 60), ow=5)
    pen.rect(934, 1230, 954, 1340, (44, 48, 60), ow=5)
    pen.line([(760, 1160), (980, 1160)], width=5)


def bg_for(pen, setting, time, seed):
    fn = {"village": bg_village, "road": bg_road, "forest": bg_forest, "haveli": bg_haveli,
          "room": bg_room, "corridor": bg_corridor, "terrace": bg_terrace}[setting]
    if setting == "terrace":
        bg_terrace(pen, time, seed)
    else:
        fn(pen, time, seed)


# ---------------------------------------------------------------------------
# Props
# ---------------------------------------------------------------------------

def _prop_lantern(pen, cx, by, s, rng):
    pen.ellipse(cx - 76 * s, by - 262 * s, cx + 76 * s, by - 114 * s, (250, 224, 146), outline=False)
    pen.line([(cx, by - 330 * s), (cx, by - 200 * s)], width=7)
    pen.rrect(cx - 44 * s, by - 200 * s, cx + 44 * s, by - 96 * s, r=18 * s, fill=(236, 190, 74), ow=6)
    pen.rect(cx - 52 * s, by - 210 * s, cx + 52 * s, by - 186 * s, (70, 56, 46), ow=5)
    pen.rect(cx - 52 * s, by - 108 * s, cx + 52 * s, by - 86 * s, (70, 56, 46), ow=5)
    pen.line([(cx - 14 * s, by - 190 * s), (cx - 14 * s, by - 108 * s)], width=4)
    pen.line([(cx + 14 * s, by - 190 * s), (cx + 14 * s, by - 108 * s)], width=4)


def _prop_mirror(pen, cx, by, s, rng):
    w, h = 140 * s, 270 * s
    pen.rrect(cx - w / 2, by - h, cx + w / 2, by, r=26 * s, fill=(112, 76, 48), ow=7)
    pen.rrect(cx - w / 2 + 18 * s, by - h + 20 * s, cx + w / 2 - 18 * s, by - 20 * s, r=16 * s,
              fill=(120, 150, 170), ow=5)
    pen.line([(cx - 22 * s, by - h + 80 * s), (cx + 20 * s, by - h + 40 * s)], fill=(210, 226, 236), width=8)
    pen.line([(cx - 12 * s, by - h + 130 * s), (cx + 12 * s, by - h + 100 * s)], fill=(210, 226, 236), width=6)


def _prop_photo(pen, cx, by, s, rng):
    w, h = 150 * s, 190 * s
    pen.rrect(cx - w / 2, by - h, cx + w / 2, by, r=6, fill=(116, 78, 46), ow=7)
    pen.rect(cx - w / 2 + 16 * s, by - h + 16 * s, cx + w / 2 - 16 * s, by - 16 * s, (222, 208, 178), ow=5)
    pen.ellipse(cx - 24 * s, by - h + 42 * s, cx + 24 * s, by - h + 92 * s, (60, 52, 54), ow=5)
    pen.poly([(cx - 44 * s, by - 18 * s), (cx - 30 * s, by - h + 98 * s), (cx + 30 * s, by - h + 98 * s),
              (cx + 44 * s, by - 18 * s)], (84, 72, 70), ow=5)


def _prop_clock(pen, cx, by, s, rng):
    r = 66 * s
    pen.ellipse(cx - r, by - 2 * r, cx + r, by, (226, 214, 186), ow=8)
    pen.line([(cx, by - r), (cx, by - r - 26 * s)], width=7)
    pen.line([(cx, by - r), (cx + 26 * s, by - r - 14 * s)], width=7)
    pen.line([(cx - 10 * s, by - 2 * r), (cx, by - 2 * r - 14 * s), (cx + 10 * s, by - 2 * r)], width=5)


def _prop_doll(pen, cx, by, s, rng):
    pen.poly([(cx - 28 * s, by - 110 * s), (cx + 28 * s, by - 110 * s), (cx + 52 * s, by), (cx - 52 * s, by)],
             rng.choice([(176, 56, 52), (206, 130, 146), (96, 64, 130)]), ow=6)
    pen.ellipse(cx - 34 * s, by - 175 * s, cx + 34 * s, by - 104 * s, (228, 190, 158), ow=6)
    pen.ellipse(cx - 30 * s, by - 192 * s, cx + 30 * s, by - 140 * s, (64, 44, 34), ow=6)
    for ex in (-13, 13):
        pen.ellipse(cx + ex * s - 5 * s, by - 148 * s, cx + ex * s + 5 * s, by - 138 * s, BLACK, outline=False)
    pen.line([(cx - 7 * s, by - 126 * s), (cx + 7 * s, by - 126 * s)], width=4)


def _prop_door(pen, cx, by, s, rng):
    w, h = 220 * s, 480 * s
    pen.rrect(cx - w / 2, by - h, cx + w / 2, by, r=6, fill=(104, 66, 46), ow=8)
    pen.rrect(cx - w / 2 + 26 * s, by - h + 30 * s, cx + w / 2 - 26 * s, by - h * 0.48, r=4, fill=(118, 78, 54), ow=5)
    pen.rrect(cx - w / 2 + 26 * s, by - h * 0.44, cx + w / 2 - 26 * s, by - 26 * s, r=4, fill=(118, 78, 54), ow=5)
    pen.ellipse(cx + w * 0.3 - 10 * s, by - h * 0.5 - 10 * s, cx + w * 0.3 + 10 * s, by - h * 0.5 + 10 * s,
                (236, 204, 96), ow=5)


def _prop_window(pen, cx, by, s, rng):
    _window(pen, cx, by - 290 * s, 220 * s, 260 * s, "night", rng)


def _prop_tv(pen, cx, by, s, rng):
    w, h = 280 * s, 180 * s
    pen.rect(cx - w / 2 - 10 * s, by - h - 12 * s, cx + w / 2 + 10 * s, by + 4 * s, (44, 42, 50), ow=7)
    pen.rect(cx - w / 2 + 8 * s, by - h + 6 * s, cx + w / 2 - 8 * s, by - 14 * s, (120, 168, 190), ow=5)
    pen.poly([(cx - 24 * s, by - 110 * s), (cx - 4 * s, by - 76 * s), (cx - 24 * s, by - 44 * s)],
             (228, 232, 236), ow=5)
    pen.rect(cx - 40 * s, by - 8 * s, cx - 16 * s, by + 2 * s, (30, 30, 36), ow=4)
    pen.rect(cx + 16 * s, by - 8 * s, cx + 40 * s, by + 2 * s, (30, 30, 36), ow=4)


def _prop_bed(pen, cx, by, s, rng):
    w, h = 430 * s, 250 * s
    pen.rrect(cx - w / 2, by - h, cx - w / 2 + 44 * s, by, r=8 * s, fill=(96, 62, 42), ow=7)
    pen.rrect(cx - w / 2, by - 120 * s, cx + w / 2, by - 60 * s, r=14 * s, fill=(150, 110, 76), ow=7)
    pen.rect(cx - w / 2 + 20 * s, by - 60 * s, cx - w / 2 + 44 * s, by, (96, 62, 42), ow=5)
    pen.rect(cx + w / 2 - 44 * s, by - 60 * s, cx + w / 2 - 20 * s, by, (96, 62, 42), ow=5)
    pen.rrect(cx - w / 2 + 26 * s, by - 178 * s, cx - w / 2 + 150 * s, by - 118 * s, r=24 * s, fill=(232, 222, 200), ow=6)
    pen.rrect(cx - w / 2 + 130 * s, by - 164 * s, cx + w / 2 - 6 * s, by - 74 * s, r=20 * s,
              fill=rng.choice([(150, 56, 52), (64, 94, 128), (84, 112, 88)]), ow=6)
    pen.line([(cx - 10 * s, by - 158 * s), (cx + 60 * s, by - 82 * s)], width=5)


def _prop_table(pen, cx, by, s, rng):
    w, h = 300 * s, 150 * s
    pen.rrect(cx - w / 2, by - h, cx + w / 2, by - h + 30 * s, r=8 * s, fill=(116, 78, 50), ow=7)
    pen.rect(cx - w / 2 + 22 * s, by - h + 30 * s, cx - w / 2 + 48 * s, by, (98, 64, 42), ow=6)
    pen.rect(cx + w / 2 - 48 * s, by - h + 30 * s, cx + w / 2 - 22 * s, by, (98, 64, 42), ow=6)


def _prop_chair(pen, cx, by, s, rng):
    w, h = 150 * s, 200 * s
    pen.rrect(cx - w / 2, by - h, cx - w / 2 + 26 * s, by - 40 * s, r=8 * s, fill=(116, 78, 50), ow=6)
    pen.rrect(cx - w / 2, by - h * 0.62, cx + w / 2, by - h * 0.62 + 28 * s, r=6 * s, fill=(124, 84, 54), ow=6)
    pen.rrect(cx - w / 2, by - 70 * s, cx + w / 2, by - 42 * s, r=8 * s, fill=(124, 84, 54), ow=6)
    pen.rect(cx - w / 2 + 10 * s, by - 42 * s, cx - w / 2 + 30 * s, by, (96, 62, 42), ow=5)
    pen.rect(cx + w / 2 - 30 * s, by - 42 * s, cx + w / 2 - 10 * s, by, (96, 62, 42), ow=5)


def _prop_almirah(pen, cx, by, s, rng):
    w, h = 250 * s, 470 * s
    pen.rrect(cx - w / 2, by - h, cx + w / 2, by, r=6, fill=(104, 70, 46), ow=8)
    pen.rect(cx, by - h + 18 * s, cx, by - 18 * s, fill=BLACK, outline=False)
    pen.line([(cx, by - h + 16 * s), (cx, by - 16 * s)], width=6)
    pen.rect(cx - w / 2 + 16 * s, by - h + 18 * s, cx - 8 * s, by - 18 * s, (118, 80, 52), ow=5)
    pen.rect(cx + 8 * s, by - h + 18 * s, cx + w / 2 - 16 * s, by - 18 * s, (118, 80, 52), ow=5)
    for sx in (-20, 20):
        pen.ellipse(cx + sx * s - 7 * s, by - h * 0.5 - 7 * s, cx + sx * s + 7 * s, by - h * 0.5 + 7 * s,
                    (236, 204, 96), ow=4)
    pen.rrect(cx - w / 2 - 8 * s, by - h - 26 * s, cx + w / 2 + 8 * s, by - h + 6 * s, r=6 * s, fill=(84, 56, 38), ow=6)


def _prop_trunk(pen, cx, by, s, rng):
    w, h = 240 * s, 140 * s
    pen.rrect(cx - w / 2, by - h, cx + w / 2, by, r=8 * s, fill=(128, 86, 52), ow=7)
    pen.line([(cx - w / 2, by - h + 34 * s), (cx + w / 2, by - h + 34 * s)], width=6)
    pen.rect(cx - 16 * s, by - h + 22 * s, cx + 16 * s, by - h + 50 * s, (214, 180, 86), ow=5)


def _prop_cradle(pen, cx, by, s, rng):
    pen.ellipse(cx - 90 * s, by - 120 * s, cx + 90 * s, by - 40 * s, (128, 86, 52), ow=7)
    pen.rect(cx - 90 * s, by - 120 * s, cx + 90 * s, by - 96 * s, (144, 100, 60), ow=6)
    pen.line([(cx - 56 * s, by - 50 * s), (cx - 78 * s, by)], width=8)
    pen.line([(cx + 56 * s, by - 50 * s), (cx + 78 * s, by)], width=8)
    pen.ellipse(cx - 30 * s, by - 118 * s, cx + 30 * s, by - 80 * s, (232, 222, 200), ow=5)


def _prop_well(pen, cx, by, s, rng):
    w, h = 260 * s, 170 * s
    pen.rrect(cx - w / 2, by - h, cx + w / 2, by, r=18 * s, fill=(120, 114, 110), ow=8)
    pen.ellipse(cx - w / 2, by - h - 30 * s, cx + w / 2, by - h + 34 * s, (144, 138, 132), ow=8)
    pen.ellipse(cx - w / 2 + 28 * s, by - h - 12 * s, cx + w / 2 - 28 * s, by - h + 22 * s, (12, 12, 20), ow=5)
    pen.line([(cx - w / 2 + 10 * s, by - h * 0.55), (cx + w / 2 - 10 * s, by - h * 0.55)], width=4, fill=(84, 80, 78))
    pen.rect(cx - 10 * s, by - h - 240 * s, cx + 10 * s, by - h - 30 * s, (96, 70, 46), ow=6)
    pen.line([(cx - 70 * s, by - h - 232 * s), (cx + 70 * s, by - h - 232 * s)], width=10)


def _prop_handpump(pen, cx, by, s, rng):
    pen.rect(cx - 16 * s, by - 170 * s, cx + 16 * s, by, (70, 86, 104), ow=7)
    pen.poly([(cx - 14 * s, by - 150 * s), (cx - 90 * s, by - 130 * s), (cx - 90 * s, by - 106 * s),
              (cx - 14 * s, by - 120 * s)], (70, 86, 104), ow=7)
    pen.line([(cx + 14 * s, by - 150 * s), (cx + 90 * s, by - 110 * s)], width=14)
    pen.rrect(cx - 40 * s, by - 20 * s, cx + 40 * s, by, r=6 * s, fill=(96, 98, 106), ow=6)
    pen.line([(cx - 88 * s, by - 104 * s), (cx - 88 * s, by - 50 * s)], fill=(150, 196, 220), width=8)
    pen.ellipse(cx - 120 * s, by - 36 * s, cx - 56 * s, by - 6 * s, (110, 160, 190), ow=5)


def _prop_tree(pen, cx, by, s, rng):
    _cloud_tree(pen, cx, by, 470 * s, rng)


def _prop_swing(pen, cx, by, s, rng):
    top = by - 430 * s
    pen.line([(cx - 110 * s, top), (cx - 90 * s, by - 100 * s)], fill=(140, 110, 70), width=10)
    pen.line([(cx + 110 * s, top), (cx + 90 * s, by - 100 * s)], fill=(140, 110, 70), width=10)
    pen.rrect(cx - 130 * s, by - 112 * s, cx + 130 * s, by - 74 * s, r=10 * s, fill=(128, 86, 52), ow=7)
    pen.line([(cx - 90 * s, top - 50 * s), (cx + 90 * s, top - 50 * s)], width=14)


def _prop_bench(pen, cx, by, s, rng):
    w = 300 * s
    pen.rrect(cx - w / 2, by - 150 * s, cx + w / 2, by - 116 * s, r=8 * s, fill=(124, 84, 54), ow=7)
    pen.rrect(cx - w / 2, by - 240 * s, cx + w / 2, by - 210 * s, r=8 * s, fill=(124, 84, 54), ow=7)
    for sx in (-w / 2 + 24 * s, w / 2 - 44 * s):
        pen.rect(cx + sx, by - 210 * s, cx + sx + 20 * s, by, (98, 64, 42), ow=5)


def _prop_cycle(pen, cx, by, s, rng):
    for wx in (-78, 78):
        pen.ellipse(cx + wx * s - 54 * s, by - 108 * s, cx + wx * s + 54 * s, by, (40, 38, 44), ow=7)
        pen.ellipse(cx + wx * s - 30 * s, by - 84 * s, cx + wx * s + 30 * s, by - 24 * s, (150, 150, 158), ow=4)
    pen.line([(cx - 78 * s, by - 54 * s), (cx - 20 * s, by - 140 * s), (cx + 60 * s, by - 140 * s), (cx + 78 * s, by - 54 * s)], width=12)
    pen.line([(cx - 20 * s, by - 140 * s), (cx + 10 * s, by - 54 * s), (cx + 60 * s, by - 140 * s)], width=10)
    pen.line([(cx + 60 * s, by - 140 * s), (cx + 66 * s, by - 190 * s), (cx + 30 * s, by - 196 * s)], width=10)
    pen.rrect(cx - 46 * s, by - 176 * s, cx - 6 * s, by - 156 * s, r=8 * s, fill=(60, 44, 36), ow=6)


def _prop_scarecrow(pen, cx, by, s, rng):
    pen.rect(cx - 10 * s, by - 340 * s, cx + 10 * s, by, (98, 70, 46), ow=6)
    pen.line([(cx - 130 * s, by - 260 * s), (cx + 130 * s, by - 260 * s)], width=16)
    pen.poly([(cx - 120 * s, by - 268 * s), (cx + 120 * s, by - 268 * s), (cx + 80 * s, by - 170 * s),
              (cx - 80 * s, by - 170 * s)], (112, 86, 74), ow=7)
    pen.ellipse(cx - 52 * s, by - 386 * s, cx + 52 * s, by - 282 * s, (214, 190, 140), ow=7)
    pen.poly([(cx - 96 * s, by - 372 * s), (cx + 96 * s, by - 372 * s), (cx + 34 * s, by - 440 * s),
              (cx - 34 * s, by - 440 * s)], (92, 70, 46), ow=7)
    for ex in (-20, 20):
        pen.ellipse(cx + ex * s - 7 * s, by - 342 * s, cx + ex * s + 7 * s, by - 328 * s, BLACK, outline=False)
    pen.line([(cx - 16 * s, by - 308 * s), (cx + 16 * s, by - 308 * s)], width=5)


def _prop_grave(pen, cx, by, s, rng):
    pen.rrect(cx - 90 * s, by - 60 * s, cx + 90 * s, by, r=8 * s, fill=(110, 106, 102), ow=7)
    pen.rrect(cx - 66 * s, by - 200 * s, cx + 66 * s, by - 46 * s, r=60 * s, fill=(124, 118, 114), ow=7)
    pen.line([(cx - 26 * s, by - 140 * s), (cx + 26 * s, by - 140 * s)], width=6)
    pen.line([(cx, by - 166 * s), (cx, by - 114 * s)], width=6)


def _prop_cot(pen, cx, by, s, rng):
    w = 380 * s
    pen.rrect(cx - w / 2, by - 130 * s, cx + w / 2, by - 100 * s, r=8 * s, fill=(132, 96, 60), ow=7)
    for x in range(int(cx - w / 2 + 30 * s), int(cx + w / 2), int(34 * s)):
        pen.line([(x, by - 126 * s), (x, by - 104 * s)], width=4, fill=(92, 64, 40))
    for sx in (-w / 2 + 18 * s, w / 2 - 40 * s):
        pen.rect(cx + sx, by - 100 * s, cx + sx + 22 * s, by, (100, 70, 44), ow=5)


PROP_FUNCS = {
    "lantern": _prop_lantern, "mirror": _prop_mirror, "photo": _prop_photo, "doll": _prop_doll,
    "bed": _prop_bed, "table": _prop_table, "chair": _prop_chair, "almirah": _prop_almirah,
    "door": _prop_door, "window": _prop_window, "well": _prop_well, "handpump": _prop_handpump,
    "tree": _prop_tree, "swing": _prop_swing, "bench": _prop_bench, "trunk": _prop_trunk,
    "clock": _prop_clock, "cradle": _prop_cradle, "tv": _prop_tv, "cycle": _prop_cycle,
    "scarecrow": _prop_scarecrow, "grave": _prop_grave, "cot": _prop_cot,
}


def _sanitize_scene(scene):
    setting = str(scene.get("setting", "village")).strip().lower()
    if setting not in SETTINGS:
        setting = "village"
    time = str(scene.get("time", "night")).strip().lower()
    if time not in TIMES:
        time = "night"
    props = []
    wanted = props_from_narration(scene.get("narration", "")) + list(scene.get("props") or [])
    for p in wanted:
        name = str(p).strip().lower().replace(" ", "_").replace("-", "_")
        if name in PROP_FUNCS and name not in props:
            props.append(name)
    return setting, time, props[:3]


def _paste_reflection(pen, glass, sprite_path, *, flip=True, opacity=1.0, crop_frac=0.62,
                      width_frac=0.92, anchor="bottom"):
    """Paste the top part of a character sprite inside the mirror glass (pen coords)."""
    if not sprite_path or not Path(sprite_path).exists():
        return
    k = pen.k
    gx0, gy0, gx1, gy1 = [int(round(v * k)) for v in glass]
    gw, gh = gx1 - gx0, gy1 - gy0
    if gw < 4 or gh < 4:
        return
    spr = Image.open(sprite_path).convert("RGBA")
    crop = spr.crop((0, 0, spr.width, max(1, int(spr.height * crop_frac))))
    tw = max(4, int(gw * width_frac))
    th = max(4, int(tw * crop.height / crop.width))
    crop = crop.resize((tw, th), Image.LANCZOS)
    if flip:
        crop = crop.transpose(Image.FLIP_LEFT_RIGHT)
    if opacity < 1.0:
        crop.putalpha(crop.getchannel("A").point(lambda a: int(a * opacity)))
    layer = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
    if th > gh:
        crop = crop.crop((0, th - gh, tw, th))
        th = gh
    x = (gw - tw) // 2
    top_pad = int(gh * 0.06)
    if anchor == "top":
        y = top_pad
    else:
        y = gh - th
    layer.alpha_composite(crop, (x, y))
    mask = Image.new("L", (gw, gh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, gw - 1, gh - 1), radius=int(22 * k), fill=255)
    layer.putalpha(Image.composite(layer.getchannel("A"), Image.new("L", (gw, gh), 0), mask))
    pen.img.paste(layer, (gx0, gy0), layer)


def _draw_big_mirror(pen, cx, by, s, hero_sprite, villain_sprite, rng, cracked=False):
    """Large wall mirror that really shows a reflection (hero, and the ghost behind)."""
    w, h = 140 * s, 270 * s
    pen.rrect(cx - w / 2, by - h, cx + w / 2, by, r=26 * s, fill=(96, 62, 38), ow=8)
    gx0, gy0, gx1, gy1 = cx - w / 2 + 16 * s, by - h + 18 * s, cx + w / 2 - 16 * s, by - 18 * s
    pen.rrect(gx0, gy0, gx1, gy1, r=18 * s, fill=(42, 60, 74), ow=6)
    glass = (gx0, gy0, gx1, gy1)
    if villain_sprite:
        _paste_reflection(pen, glass, villain_sprite, flip=False, opacity=0.92,
                          crop_frac=0.40, width_frac=0.80, anchor="top")
    if hero_sprite:
        _paste_reflection(pen, glass, hero_sprite, flip=True, opacity=1.0,
                          crop_frac=0.62, width_frac=0.92, anchor="bottom")
    else:
        pen.ellipse(gx0 + 60 * s, gy0 + 110 * s, gx1 - 60 * s, gy0 + 190 * s, (30, 42, 56), outline=False)
    if cracked:
        mx, my = (gx0 + gx1) / 2 + 12 * s, gy0 + 150 * s
        for dx, dy in ((-70, -110), (80, -70), (-46, 130), (64, 150), (20, -150)):
            pen.line([(mx, my), (mx + dx * s, my + dy * s)], fill=(208, 224, 234), width=5)
    # glass shine + frame edge on top of the reflection
    pen.line([(gx0 + 18 * s, gy0 + 62 * s), (gx0 + 66 * s, gy0 + 16 * s)], fill=(210, 226, 236), width=8)
    pen.line([(gx0 + 18 * s, gy0 + 106 * s), (gx0 + 44 * s, gy0 + 76 * s)], fill=(210, 226, 236), width=6)
    pen.rrect(gx0, gy0, gx1, gy1, r=18 * s, fill=None, ow=6)


def render_scene(scene: dict, out_path: Path, seed: int, hero_sprite=None, villain_sprite=None) -> Path:
    """Draw one flat 2D cartoon background for a story scene."""
    setting, time, props = _sanitize_scene(scene)
    if "mirror" in props and setting not in ("room", "corridor"):
        setting = "room"
    rng = random.Random(seed)
    img = Image.new("RGB", (W * 2, H * 2), BLACK)
    pen = Pen(img, k=2.0)
    bg_for(pen, setting, time, seed)
    indoor = setting in ("room", "corridor")
    wall_slots = [(190, 1020), (880, 1020)] if indoor else []
    ground_slots = [(210, 1660), (870, 1670), (540, 1700)] if indoor else [(190, 1620), (890, 1630), (420, 1600)]
    wi = gi = 0
    mirror_focus = "mirror" in props and indoor
    if mirror_focus:
        # The mirror is the hero of this shot: big, centered, with a real reflection.
        _draw_big_mirror(pen, 540, 1345, 2.5, hero_sprite, villain_sprite, rng,
                         cracked=bool(scene.get("villain")))
        scene["layout"] = "mirror"
        scene["hero"] = True
        if not scene.get("villain"):
            # keep the ghost overlay out of mirror shots unless the reveal is here
            pass
        props = [p for p in props if p != "mirror"]
    for name in props:
        fn = PROP_FUNCS[name]
        if name in WALL_PROPS:
            if indoor and wi < len(wall_slots):
                cx, by = wall_slots[wi]
                wi += 1
                if name == "lantern":
                    fn(pen, rng.choice([170, 910]), 450, 0.9, rng)
                    wi -= 1
                else:
                    fn(pen, cx, by, 0.95, rng)
            elif not indoor and name in ("lantern", "window", "door"):
                if name == "lantern":
                    fn(pen, 190, 900, 0.9, rng)
                elif name == "window":
                    fn(pen, 840, 1080, 0.95, rng)
                else:
                    fn(pen, 880, 1580, 0.85, rng)
        else:
            if indoor:
                if name in ("cot", "cycle", "well", "handpump", "tree", "swing", "bench", "scarecrow", "grave"):
                    continue
                cx, by = ground_slots[gi % len(ground_slots)]
                gi += 1
                fn(pen, cx, by, 0.90, rng)
            else:
                if name not in OUTDOOR_OK:
                    continue
                cx, by = ground_slots[gi % len(ground_slots)]
                gi += 1
                fn(pen, cx, by, 0.90, rng)
    out = img.resize((W, H), Image.LANCZOS)
    out.save(out_path, "JPEG", quality=93)
    return out_path


# ---------------------------------------------------------------------------
# Characters (480x1000 unit canvas, feet at bottom)
# ---------------------------------------------------------------------------

HERO_KINDS = ("man", "woman", "boy", "girl", "old_man", "old_woman")
VILLAIN_KINDS = ("ghost_woman", "ghost_man", "ghost_child", "shadow", "creature")
HAIR_STYLES = ("short", "long", "bun", "ponytail", "bald", "cap", "messy")


def _pick(value, allowed, default):
    value = str(value or "").strip().lower().replace(" ", "_").replace("-", "_")
    return value if value in allowed else default


def sanitize_hero(spec) -> dict:
    spec = spec if isinstance(spec, dict) else {}
    kind = _pick(spec.get("kind"), HERO_KINDS, "man")
    hair_default = "long" if kind in ("woman", "old_woman") else ("ponytail" if kind == "girl" else "short")
    hair = _pick(spec.get("hair"), HAIR_STYLES, hair_default)
    return {
        "kind": kind,
        "hair": hair,
        "hair_color": _pick(spec.get("hair_color"), tuple(HAIRS), "black"),
        "top_color": _pick(spec.get("top_color"), tuple(COLORS), "cream"),
        "bottom_color": _pick(spec.get("bottom_color"), tuple(COLORS), "brown"),
        "skin": _pick(spec.get("skin"), tuple(SKINS), "medium"),
    }


def sanitize_villain(spec) -> dict | None:
    spec = spec if isinstance(spec, dict) else {}
    kind = _pick(spec.get("kind"), VILLAIN_KINDS + ("none",), "none")
    if kind == "none":
        return None
    hair_default = "long" if kind == "ghost_woman" else ("messy" if kind != "shadow" else "short")
    return {
        "kind": kind,
        "hair": _pick(spec.get("hair"), HAIR_STYLES, hair_default),
        "hair_color": _pick(spec.get("hair_color"), tuple(HAIRS), "black"),
        "top_color": _pick(spec.get("top_color"), tuple(COLORS), "white"),
        "bottom_color": _pick(spec.get("bottom_color"), tuple(COLORS), "white"),
        "skin": _pick(spec.get("skin"), tuple(SKINS), "light"),
        "eyes": _pick(spec.get("eyes"), ("hollow", "glowing_red", "white"), "hollow"),
    }


def _draw_person(pen, spec, expr="neutral"):
    kind = spec.get("kind", "man")
    child = kind in ("boy", "girl", "ghost_child")
    woman = kind in ("woman", "old_woman", "ghost_woman")
    ghost = kind in ("ghost_woman", "ghost_man", "ghost_child")
    shadow = kind in ("shadow", "creature")
    hair = spec.get("hair", "short")
    hair_c = HAIRS.get(spec.get("hair_color"), HAIRS["black"])
    if ghost:
        skin, top, bot = (170, 188, 200), (144, 162, 178), (112, 130, 150)
    elif shadow:
        skin = top = bot = (32, 30, 38)
    else:
        skin = SKINS.get(spec.get("skin"), SKINS["medium"])
        top = _c(spec.get("top_color"), COLORS["cream"])
        bot = _c(spec.get("bottom_color"), COLORS["brown"])

    cx = 240.0
    top_y, feet = 26.0, 982.0
    hh = feet - top_y
    head_h = hh * (0.25 if child else 0.185)
    head_w = head_h * (0.84 if child else 0.74)
    shoulder_y = top_y + head_h + hh * 0.02
    torso_h = hh * (0.32 if child else 0.36)
    hip_y = shoulder_y + torso_h
    torso_w = hh * (0.235 if child else (0.30 if kind in ("man", "old_man", "ghost_man") else 0.27))
    arm_w = hh * (0.050 if ghost else 0.064)
    shoe = (36, 32, 38)

    # Hair behind the body.
    if hair == "long":
        pen.rrect(cx - head_w * 0.64, top_y - head_h * 0.06, cx + head_w * 0.64,
                  shoulder_y + torso_h * 0.44, r=head_w * 0.32, fill=hair_c, ow=6)

    # Lower body.
    if ghost:
        pts = [(cx - torso_w * 0.46, hip_y - 10), (cx + torso_w * 0.46, hip_y - 10),
               (cx + torso_w * 0.58, feet - 70), (cx + torso_w * 0.32, feet - 14),
               (cx + torso_w * 0.10, feet - 56), (cx - torso_w * 0.12, feet), 
               (cx - torso_w * 0.34, feet - 52), (cx - torso_w * 0.58, feet - 88)]
        pen.poly(pts, bot, ow=6)
    elif woman:
        pen.poly([(cx - torso_w * 0.44, hip_y - 12), (cx + torso_w * 0.44, hip_y - 12),
                  (cx + torso_w * 0.60, feet - 24), (cx - torso_w * 0.60, feet - 24)], bot, ow=6)
        for side in (-1, 1):
            fx = cx + side * torso_w * 0.24
            pen.ellipse(fx - 30, feet - 28, fx + 30, feet, shoe, ow=6)
    elif kind == "girl":
        knee_y = hip_y + (feet - hip_y) * 0.62
        for side in (-1, 1):
            lx = cx + side * torso_w * 0.17
            pen.rrect(lx - hh * 0.036, knee_y - 8, lx + hh * 0.036, feet - 20, r=10, fill=skin, ow=5)
            pen.rrect(lx - hh * 0.055, feet - 26, lx + hh * 0.055, feet, r=10, fill=shoe, ow=6)
        pen.poly([(cx - torso_w * 0.44, hip_y - 12), (cx + torso_w * 0.44, hip_y - 12),
                  (cx + torso_w * 0.62, knee_y), (cx - torso_w * 0.62, knee_y)], bot, ow=6)
    else:
        leg_w = torso_w * 0.38
        gap = torso_w * 0.08
        pants_end = hip_y + (feet - hip_y) * (0.68 if kind == "boy" else 1.0)
        for side in (-1, 1):
            lx0 = cx - gap / 2 - leg_w if side < 0 else cx + gap / 2
            if kind == "boy":
                pen.rrect(lx0, pants_end - 10, lx0 + leg_w, feet - 20, r=10, fill=skin, ow=5)
            pen.rrect(lx0, hip_y - 10, lx0 + leg_w, pants_end, r=12, fill=bot, ow=6)
            pen.rrect(lx0 - 6, feet - 28, lx0 + leg_w + 6, feet, r=10, fill=shoe, ow=6)

    # Torso.
    pen.rrect(cx - torso_w / 2, shoulder_y, cx + torso_w / 2, hip_y, r=torso_w * 0.24, fill=top, ow=6)
    if woman and not ghost and kind != "old_woman":
        pen.poly([(cx + torso_w * 0.28, shoulder_y + 8), (cx + torso_w * 0.48, shoulder_y + 8),
                  (cx - torso_w * 0.14, hip_y - 8), (cx - torso_w * 0.44, hip_y - 8)], bot, ow=6)

    # Arms.
    for side in (-1, 1):
        sx = cx + side * (torso_w / 2 - torso_w * 0.08)
        if expr == "scared":
            elbow = (cx + side * torso_w * 0.86, shoulder_y + torso_h * 0.10)
            hand = (cx + side * torso_w * 1.02, shoulder_y - torso_h * 0.16)
        elif ghost:
            elbow = (cx + side * torso_w * 0.76, shoulder_y + torso_h * 0.30)
            hand = (cx + side * torso_w * 0.96, shoulder_y + torso_h * 0.46)
        else:
            elbow = (cx + side * (torso_w * 0.56 + arm_w * 0.2), (shoulder_y + torso_h * 0.52))
            hand = (cx + side * (torso_w * 0.56 + arm_w * 0.35), hip_y + torso_h * 0.08)
        pen.limb([(sx, shoulder_y + torso_w * 0.14), elbow, hand], top, arm_w, ow=6)
        pen.ellipse(hand[0] - arm_w * 0.58, hand[1] - arm_w * 0.58, hand[0] + arm_w * 0.58,
                    hand[1] + arm_w * 0.58, skin, ow=5)

    # Neck.
    pen.rect(cx - head_w * 0.17, top_y + head_h - 10, cx + head_w * 0.17, shoulder_y + 8, skin, ow=5)

    # Ears.
    ear_y = top_y + head_h * 0.56
    for side in (-1, 1):
        ex = cx + side * head_w * 0.5
        pen.ellipse(ex - head_w * 0.13, ear_y - head_w * 0.13, ex + head_w * 0.13, ear_y + head_w * 0.13,
                    skin, ow=5)

    # Head.
    pen.rrect(cx - head_w / 2, top_y, cx + head_w / 2, top_y + head_h, r=head_w * 0.42, fill=skin, ow=6)

    # Side hair, then hair on top.
    if hair == "long":
        for side in (-1, 1):
            x0 = cx + side * head_w * 0.50 - (head_w * 0.14 if side < 0 else 0)
            pen.rrect(x0, top_y + head_h * 0.24, x0 + head_w * 0.14, top_y + head_h * 0.98, r=8,
                      fill=hair_c, ow=5)
    if hair == "ponytail":
        pen.limb([(cx - head_w * 0.44, top_y + head_h * 0.34), (cx - head_w * 0.74, top_y + head_h * 0.92),
                  (cx - head_w * 0.66, shoulder_y + torso_h * 0.32)], hair_c, head_w * 0.20, ow=6)
    if hair == "bun":
        pen.ellipse(cx + head_w * 0.14, top_y - head_h * 0.26, cx + head_w * 0.60, top_y + head_h * 0.14,
                    hair_c, ow=6)
    if hair != "bald":
        pen.rrect(cx - head_w * 0.56, top_y - head_h * 0.10, cx + head_w * 0.56, top_y + head_h * 0.40,
                  r=head_w * 0.42, fill=hair_c, ow=6)
    if hair == "cap":
        pen.poly([(cx - head_w * 0.58, top_y + head_h * 0.18), (cx, top_y - head_h * 0.16),
                  (cx + head_w * 0.58, top_y + head_h * 0.18)], (52, 72, 110), ow=6)
    if hair == "messy":
        for dx, dy in ((-0.52, -0.20), (-0.2, -0.34), (0.16, -0.36), (0.5, -0.22)):
            bx = cx + head_w * dx
            pen.poly([(bx - head_w * 0.10, top_y), (bx + head_w * 0.02, top_y + head_h * dy),
                      (bx + head_w * 0.13, top_y)], hair_c, ow=5)

    # Face.
    eye_y = top_y + head_h * 0.56
    eye_dx = head_w * 0.20
    eye_r = head_w * (0.135 if expr == "scared" else 0.115)
    for side in (-1, 1):
        ex = cx + side * eye_dx
        if ghost or shadow:
            rx, ry = (eye_r * 1.55, eye_r * 1.75) if ghost else (eye_r * 1.2, eye_r * 1.35)
            pen.ellipse(ex - rx, eye_y - ry, ex + rx, eye_y + ry, (10, 8, 12), outline=False)
            if ghost:
                # dark tear / drip under each hollow eye
                pen.line([(ex, eye_y + ry * 0.4), (ex + 2, eye_y + ry * 1.5)], width=5)
            glow = (255, 60, 48) if spec.get("eyes") == "glowing_red" else (236, 242, 242)
            pr = eye_r * 0.28
            pen.ellipse(ex - pr, eye_y - pr, ex + pr, eye_y + pr, glow, outline=False)
            continue
        pen.ellipse(ex - eye_r, eye_y - eye_r, ex + eye_r, eye_y + eye_r, (248, 248, 244), ow=4)
        pr = eye_r * (0.34 if expr == "scared" else 0.46)
        pen.ellipse(ex - pr, eye_y - pr + 1, ex + pr, eye_y + pr + 1, BLACK, outline=False)
        if expr == "scared":
            pen.line([(ex - side * eye_r, eye_y - eye_r * 1.7), (ex + side * eye_r, eye_y - eye_r * 2.2)], width=6)
        else:
            pen.line([(ex - eye_r, eye_y - eye_r * 1.78), (ex + eye_r, eye_y - eye_r * 1.86)], width=6)
    if not (ghost or shadow):
        pen.line([(cx, eye_y + head_h * 0.10), (cx + head_w * 0.06, eye_y + head_h * 0.19),
                  (cx - head_w * 0.02, eye_y + head_h * 0.20)], width=5)
        mouth_y = top_y + head_h * 0.80
        if expr == "scared":
            pen.ellipse(cx - head_w * 0.11, mouth_y - head_w * 0.12, cx + head_w * 0.11,
                        mouth_y + head_w * 0.15, (46, 20, 24), ow=5)
        else:
            pen.line([(cx - head_w * 0.12, mouth_y), (cx + head_w * 0.12, mouth_y)], width=6)
        if kind in ("woman", "girl"):
            pen.ellipse(cx - 5, eye_y - eye_r * 1.9, cx + 5, eye_y - eye_r * 1.9 + 10, (196, 44, 44), outline=False)
    else:
        mouth_y = top_y + head_h * 0.80
        pen.ellipse(cx - head_w * 0.17, mouth_y - head_w * 0.10, cx + head_w * 0.17,
                    mouth_y + head_w * 0.22, (12, 8, 12), ow=5)
        if ghost:
            # jagged pale teeth along the top of the open mouth
            for tx in (-0.11, -0.055, 0.0, 0.055, 0.11):
                bx = cx + head_w * tx
                pen.poly([(bx - head_w * 0.022, mouth_y - head_w * 0.09),
                          (bx + head_w * 0.022, mouth_y - head_w * 0.09),
                          (bx, mouth_y + head_w * 0.02)], (220, 226, 214), ow=3)


def _render_sprite(spec, out_path, expr="neutral", scale=2):
    img = Image.new("RGBA", (480 * scale, 1000 * scale), (0, 0, 0, 0))
    pen = Pen(img, k=float(scale))
    _draw_person(pen, spec, expr)
    img = img.resize((480, 1000), Image.LANCZOS)
    if spec.get("kind", "").startswith("ghost"):
        alpha = img.getchannel("A").point(lambda a: int(a * 0.93))
        img.putalpha(alpha)
    img.save(out_path, "PNG")
    return out_path


def hero_sprite(spec, out_path: Path, expr="neutral") -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    return _render_sprite(sanitize_hero(spec), out_path, expr=expr)


def villain_sprite(spec, out_path: Path) -> Path | None:
    clean = sanitize_villain(spec)
    if clean is None:
        return None
    out_path.parent.mkdir(parents=True, exist_ok=True)
    return _render_sprite(clean, out_path)

