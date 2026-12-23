"""12 locked shots of "बसंत टॉकीज़" Part 1.

Every frame is drawn from the art in theater_art.py. The timeline comes from
the verified per-line voice audio (ctx["lines"] + ctx["words"]).
"""
import math
import random

from PIL import Image, ImageDraw

from . import theater_art as A
from .theater_art import (View, RW, RH, ROWS, COLS, AUD, RAVI, TINA, ROW_BASE, GIRL_STEP, GIRL_SEAT,
                          SCREEN, lerp, ease, ease_out, prog)


def wtime(ctx: dict, sub: str, default: float = 0.0) -> float:
    for w in ctx.get("words", []):
        if sub in str(w.get("text", "")):
            return float(w["start"])
    return float(default)


def line_at(ctx: dict, i: int) -> dict:
    lines = ctx.get("lines") or []
    if i < len(lines):
        return lines[i]
    return {"start": 0.0, "dur": float(ctx["dur"]), "end": float(ctx["dur"]), "text": "", "words": []}


def _bob(t: float, amp: float = 3.0, sp: float = 5.0) -> float:
    return amp * math.sin(t * sp)


def _screen_flicker(t: float, base: float = 0.96) -> float:
    return base + 0.05 * math.sin(t * 13.0) + 0.03 * math.sin(t * 31.0)


def _hall_audio_ambient_light() -> None:
    pass


# ---------------------------------------------------------------------------
# Shot 1 - Cold open: Maa's warning on the phone, then white eyes in the dark
# ---------------------------------------------------------------------------
def shot_1(t: float, ctx: dict) -> Image.Image:
    d = ctx["dur"]
    l0 = line_at(ctx, 0)
    title_at = max(l0["end"] + 0.55, d - 1.45)
    if t >= title_at:
        img = Image.new("RGB", (RW, RH), (4, 4, 7))
        u = ease(prog(t, title_at, title_at + 0.3))
        A.text_center(img, "बसंत टॉकीज़", 520, 88, fill=(250, 232, 190))
        A.text_center(img, "भाग 1", 640, 54, fill=(214, 70, 60))
        if u < 1:
            img = A.fade_dark(img, 1.0 - u)
        return img

    view = View(370, 1110 + _bob(t, 3, 1.2), 300)
    img = A.crop_hall(view)
    # darken the hall
    img = Image.blend(img, Image.new("RGB", (RW, RH), (4, 6, 10)), 0.50)
    # Ravi with the phone (lit by the phone only)
    A.paste(img, A.ravi_phone("worry"), view, 492, 1640, 500, brightness=0.62)
    fx, fy = view.pt(470, 1360)
    A.glow_ellipse(img, fx, fy, 170, 190, (110, 160, 235), 0.55)
    A.text_center(img, "माँ कॉलिंग...", 140, 30, fill=(200, 226, 255), stroke=4, stroke_fill=(10, 20, 40))
    # phone screen glow flicker
    if int(t * 9) % 2 == 0:
        A.glow_ellipse(img, fx + 12, fy - 30, 90, 110, (150, 190, 245), 0.25)
    # rows of white eyes opening in the dark all around
    rng = random.Random(21)
    pts = [((70, 330), 0.10), ((170, 290), 0.30), ((640, 250), 0.22), ((60, 560), 0.42),
           ((660, 620), 0.34), ((90, 740), 0.52), ((250, 760), 0.60), ((640, 800), 0.72),
           ((100, 930), 0.80), ((300, 960), 0.90), ((44, 470), 0.66), ((672, 450), 0.50)]
    d_ = ImageDraw.Draw(img)
    for (ex, ey), t0 in pts:
        u = ease(prog(t, 0.25 + t0 * 1.9, 0.25 + t0 * 1.9 + 0.28))
        if u <= 0:
            continue
        ew, eh = 28, max(1, int(13 * u))
        d_.ellipse((ex - ew - 5, ey - eh - 5, ex + ew + 5, ey + eh + 5), fill=(3, 3, 6))
        d_.ellipse((ex - ew, ey - eh, ex + ew, ey + eh), fill=(236, 240, 238))
        d_.ellipse((ex - 4, ey - min(4, eh), ex + 4, ey + min(4, eh)), fill=(10, 10, 14))
    img = A.vignette(img, 0.55)
    return img


# ---------------------------------------------------------------------------
# Shot 2 - Two hours earlier: Basant Talkies from the outside
# ---------------------------------------------------------------------------
def shot_2(t: float, ctx: dict) -> Image.Image:
    d = ctx["dur"]
    u = ease(prog(t, 0.0, d))
    view = View(lerp(0, 26, u * 0.6), lerp(0, 16, u * 0.6), lerp(1080, 1024, u * 0.6))
    img = A.crop_bg(A.ext_bg(), view)
    # Ravi + Tina walk to the door
    wx = lerp(380, 520, u)
    by = 1548 + _bob(t, 4, 9.0)
    A.paste(img, A.ravi_back(), view, wx, by, 300)
    A.paste(img, A.tina_back(), view, wx + 66, by + 4, 238)
    # bulb swing + warm glow at the door
    fx, fy = view.pt(540, 1420)
    A.glow_ellipse(img, fx, fy, 190, 170, (250, 190, 90), 0.30 + 0.04 * math.sin(t * 3.0))
    A.glow_ellipse(img, fx, fy, 90, 90, (255, 230, 170), 0.22)
    img = A.vignette(img, 0.6)
    img = A.fade_dark(img, 0.55 * (1.0 - prog(t, 0.0, 0.35)))
    return img


# ---------------------------------------------------------------------------
# Shot 3 - The hall: full house, everyone laughing (the girl already sits still)
# ---------------------------------------------------------------------------
HALL_WIDE = (0, 100, 1080)


def shot_3(t: float, ctx: dict) -> Image.Image:
    d = ctx["dur"]
    u = ease(prog(t, 0.0, d))
    view = View(HALL_WIDE[0], HALL_WIDE[1] + lerp(0, -14, u), lerp(HALL_WIDE[2], 1040, u))
    img = A.crop_hall(view)
    A.paste_screen(img, view, A.screen_film(t), brightness=_screen_flicker(t))
    A.glow_ellipse(img, *view.pt(540, 430), 420, 260, (250, 220, 150), 0.16)
    # Ravi + Tina in the front row (backs), bobbing with laughter
    A.paste(img, A.ravi_back(), view, RAVI[0], ROW_BASE + _bob(t, 3, 10.0), 300, brightness=0.86)
    A.paste(img, A.tina_back(), view, TINA[0], ROW_BASE + 4 + _bob(t, 3, 10.5), 246, brightness=0.86)
    # the little red-frock girl alone on the aisle steps (far left, very small)
    A.paste(img, A.girl_sprite(False, True), view, GIRL_STEP[0], GIRL_STEP[1], 152, brightness=0.72)
    # subtle row light from the screen on the nearest people
    img = A.vignette(img, 0.55)
    img = A.fade_dark(img, 0.5 * (1.0 - prog(t, 0.0, 0.3)))
    return img


# ---------------------------------------------------------------------------
# Shot 4 - Interval: Ravi at the popcorn counter in the corridor
# ---------------------------------------------------------------------------
def shot_4(t: float, ctx: dict) -> Image.Image:
    d = ctx["dur"]
    u = ease(prog(t, 0.0, d))
    view = View(lerp(0, 22, u), 0, lerp(1080, 1030, u))
    img = A.crop_bg(A.corridor_bg(), view)
    # counterman idle nod
    A.glow_ellipse(img, *view.pt(540, 380), 240, 220, (250, 196, 90), 0.24)
    # Ravi walking in with two popcorn tubs (back view)
    wx = lerp(560, 660, u)
    by = 1730 + _bob(t, 5, 7.5)
    A.paste(img, A.ravi_stand_back(), view, wx, by, 520)
    # two popcorn tubs in his hands (left/right)
    fx, fy = view.pt(wx, by - 520 * 0.42)
    d_ = ImageDraw.Draw(img)
    for s in (-1, 1):
        tx = fx + s * 74
        ty = fy + 12 + _bob(t, 3, 7.5)
        w_, h_ = 56, 64
        d_.rectangle((tx - w_ / 2 - 4, ty - h_ / 2 - 4, tx + w_ / 2 + 4, ty + h_ / 2 + 4), fill=(14, 12, 16))
        d_.rectangle((tx - w_ / 2, ty - h_ / 2, tx + w_ / 2, ty + h_ / 2), fill=(228, 190, 110))
        for k in range(5):
            d_.rectangle((tx - w_ / 2 + 4 + k * 10, ty - h_ / 2, tx - w_ / 2 + 9 + k * 10, ty + h_ / 2), fill=(214, 60, 52))
    img = A.vignette(img, 0.6)
    img = A.fade_dark(img, 0.45 * (1.0 - prog(t, 0.0, 0.3)))
    return img


# ---------------------------------------------------------------------------
# Shot 5 - The girl on the steps
# ---------------------------------------------------------------------------
def shot_5(t: float, ctx: dict) -> Image.Image:
    d = ctx["dur"]
    l6, l7, l8, l9 = line_at(ctx, 0), line_at(ctx, 1), line_at(ctx, 2), line_at(ctx, 3)
    c1 = l7["start"] + 0.75
    c2 = l8["start"] + 0.55
    c3 = l9["start"] - 0.12
    close = (c1 <= t < c2) or (t >= c3)

    if close:
        # insert: the girl's face, huge eyes carrying the glowing hall
        view = View(60, 1100, 330)
        img = A.crop_hall(view)
        img = Image.blend(img, Image.new("RGB", (RW, RH), (6, 10, 14)), 0.35)
        A.paste_screen_glow = None
        A.glow_ellipse(img, RW * 0.0, RH * 0.2, 200, 260, (240, 210, 130), 0.18)
        A.paste(img, A.girl_close(False), view, 152, 1420, 300, anchor=0.5)
        if t >= c3:
            A.glow_ellipse(img, RW * 0.5, RH * 0.42, 240, 180, (150, 210, 240), 0.10)
        return A.vignette(img, 0.6)

    # two-shot on the aisle steps
    u = ease(prog(t, 0.0, d))
    view = View(lerp(0, 12, u), 890, lerp(520, 470, u))
    img = A.crop_hall(view)
    A.glow_ellipse(img, *view.pt(20, 760), 380, 320, (250, 214, 140), 0.20)
    # Ravi standing on the steps (right side), back to camera
    A.paste(img, A.ravi_stand_back(), view, 430, 1660, 600, brightness=0.84)
    # the girl sits on the step, bare feet, red frock
    A.paste(img, A.girl_sprite(False, True), view, GIRL_STEP[0], GIRL_STEP[1] + 26, 250)
    img = A.vignette(img, 0.58)
    return img


# ---------------------------------------------------------------------------
# Shot 6 - Back in his seat; film runs again; the steps are empty
# ---------------------------------------------------------------------------
def shot_6(t: float, ctx: dict) -> Image.Image:
    d = ctx["dur"]
    u = ease(prog(t, 0.0, d))
    view = View(150 + lerp(0, 10, u), 1080 + lerp(0, -8, u), 620)
    img = A.crop_hall(view)
    A.glow_ellipse(img, *view.pt(540, 320), 420, 300, (250, 216, 140), 0.16)
    A.paste(img, A.ravi_back(), view, RAVI[0], ROW_BASE + _bob(t, 2, 3.0), 300, brightness=0.84)
    A.paste(img, A.tina_back(), view, TINA[0], ROW_BASE + 4 + _bob(t, 2, 3.2), 246, brightness=0.84)
    # aisle steps on the left are empty (girl gone)
    img = A.vignette(img, 0.58)
    img = A.fade_dark(img, 0.4 * (1.0 - prog(t, 0.0, 0.25)))
    return img


# ---------------------------------------------------------------------------
# Shot 7 - The phone rings: "Maa calling..."
# ---------------------------------------------------------------------------
def shot_7(t: float, ctx: dict) -> Image.Image:
    d = ctx["dur"]
    l11, l12 = line_at(ctx, 0), line_at(ctx, 1)
    # vibrate before the answer
    vib = 5.0 * math.sin(t * 46.0) if t < l12["start"] else 0.0
    view = View(386 + vib, 1170, 366)
    img = A.crop_hall(view)
    A.glow_ellipse(img, *view.pt(540, 330), 430, 300, (250, 216, 140), 0.14)
    A.glow_ellipse(img, *view.pt(680, 1290), 220, 240, (240, 220, 160), 0.10)
    A.paste(img, A.ravi_phone("worry" if t < l12["start"] else "worry"), view, 490, 1650, 500, brightness=0.78)
    fx, fy = view.pt(470, 1360)
    A.glow_ellipse(img, fx, fy, 190, 210, (110, 160, 235), 0.55)
    A.text_center(img, "माँ कॉलिंग...", 150, 32, fill=(200, 226, 255), stroke=4, stroke_fill=(10, 20, 40))
    img = A.vignette(img, 0.6)
    return img


# ---------------------------------------------------------------------------
# Shot 8 - Home: Maa in the kitchen
# ---------------------------------------------------------------------------
def shot_8(t: float, ctx: dict) -> Image.Image:
    d = ctx["dur"]
    l13 = line_at(ctx, 0)
    u = ease(prog(t, 0.0, d))
    view = View(140 + lerp(0, 10, u), 320, lerp(800, 780, u))
    img = A.crop_bg(A.kitchen_bg(), view)
    wx = wtime(ctx, "थिएटर", l13["start"] + 0.5)
    shake = 0.0
    if 0 <= t - wx < 0.45:
        shake = 6.0 * math.sin((t - wx) * 60.0) * (1.0 - (t - wx) / 0.45)
    A.paste(img, A.maa_sprite("shock"), view, 540 + shake, 1780, 1140)
    A.glow_ellipse(img, *view.pt(560, 300), 280, 240, (250, 200, 96), 0.24)
    fx, fy = view.pt(790, 480)
    A.glow_ellipse(img, fx, fy, 140, 150, (110, 160, 235), 0.28)
    img = A.vignette(img, 0.62)
    img = A.fade_dark(img, 0.45 * (1.0 - prog(t, 0.0, 0.25)))
    return img


# ---------------------------------------------------------------------------
# Shot 9 - Hall: "Haan Maa...?" / the warning / projector dies
# ---------------------------------------------------------------------------
def shot_9(t: float, ctx: dict) -> Image.Image:
    d = ctx["dur"]
    l14, l15 = line_at(ctx, 0), line_at(ctx, 1)
    death = l15["end"] - 0.08
    view = View(386, 1170, 366)
    img = A.crop_hall(view)
    # the hall light dies with the projector
    dim = 1.0 if t < death else max(0.35, 1.0 - 0.65 * prog(t, death, death + 0.25))
    A.glow_ellipse(img, *view.pt(540, 330), 430, 300, (250, 216, 140), 0.12 * dim)
    A.paste(img, A.ravi_phone("worry" if t < death else "shock"), view, 490, 1650, 500, brightness=0.78 * dim)
    fx, fy = view.pt(470, 1360)
    A.glow_ellipse(img, fx, fy, 190, 210, (110, 160, 235), 0.55)
    if t >= death:
        # frozen white screen light on his face, then a dead-blue cast
        A.glow_ellipse(img, fx, fy - 120, 320, 300, (200, 226, 236), 0.22 * prog(t, death, death + 0.2))
    img = A.vignette(img, 0.6)
    return img


# ---------------------------------------------------------------------------
# Shot 10 - The screen: film freezes, heroine turns, screen shows the hall
# ---------------------------------------------------------------------------
def shot_10(t: float, ctx: dict) -> Image.Image:
    d = ctx["dur"]
    l16 = line_at(ctx, 0)
    t_turn = l16["start"] + 0.35
    t_hall = t_turn + 0.85
    view = View(70, 168, 940)
    img = A.crop_hall(view)
    if t < t_turn:
        content = A.screen_close(0.0, 0.45, t)
    elif t < t_hall:
        content = A.screen_close(1.0, 0.7 + 0.3 * math.sin(t * 40), t)
    else:
        content = A.screen_hall(t)
    A.paste_screen(img, view, content, brightness=1.0 + 0.05 * math.sin(t * 22))
    A.glow_ellipse(img, *view.pt(540, 430), 430, 250, (220, 226, 226), 0.20 if t >= t_hall else 0.10)
    img = A.vignette(img, 0.62)
    return img


# ---------------------------------------------------------------------------
# Shot 11 - Every seat swivels; every head turns to Ravi
# ---------------------------------------------------------------------------
def shot_11(t: float, ctx: dict) -> Image.Image:
    d = ctx["dur"]
    l17 = line_at(ctx, 0)
    turn0 = l17["start"] + 0.20
    u = ease(prog(t, 0.0, d))
    view = View(HALL_WIDE[0], HALL_WIDE[1] + lerp(0, -20, u), lerp(HALL_WIDE[2], 1046, u))
    img = A.crop_hall(view)
    A.paste_screen(img, view, A.screen_hall(t), brightness=0.92 + 0.08 * math.sin(t * 18))
    A.glow_ellipse(img, *view.pt(540, 430), 440, 270, (190, 220, 224), 0.16)
    # audience heads turn, one row after another (far rows first)
    for i, a in enumerate(AUD):
        st = turn0 + i * 0.055
        uu = prog(t, st, st + 0.26)
        if uu <= 0:
            continue
        e = ease_out(uu)
        sq = abs(math.cos(e * math.pi)) * 0.85 + 0.15  # back -> edge -> face (squash)
        base_y = a["yt"] - 6
        A.paste(img, A.turned_head(a["seed"]), view, a["cx"], base_y + 18, 132, anchor=0.98,
                squash=max(0.14, sq), brightness=0.82)
    # Ravi + Tina still face the screen (Tina rigid, back to us)
    shake = 2.5 * math.sin(t * 38) if t > turn0 + 0.9 else 0.0
    A.paste(img, A.ravi_back(), view, RAVI[0] + shake, ROW_BASE, 300, brightness=0.86)
    A.paste(img, A.tina_back(), view, TINA[0], ROW_BASE + 4, 246, brightness=0.86)
    # ticket slips from Ravi's fingers (right side of his seat, falls & flutters)
    if t > turn0 + 1.0:
        tf = t - (turn0 + 1.0)
        d_ = ImageDraw.Draw(img)
        tx, ty = view.pt(RAVI[0] + 74, ROW_BASE - 44 + 130 * min(1.0, tf * 1.1))
        w_, h_ = 30, 16
        d_.rectangle((tx - w_ / 2 - 3, ty - h_ / 2 - 3, tx + w_ / 2 + 3, ty + h_ / 2 + 3), fill=(16, 12, 14))
        d_.rectangle((tx - w_ / 2, ty - h_ / 2, tx + w_ / 2, ty + h_ / 2), fill=(240, 232, 210))
    img = A.vignette(img, 0.55)
    return img


# ---------------------------------------------------------------------------
# Shot 12 - The girl in the aisle seat whispers in his ear ("Bhag 2")
# ---------------------------------------------------------------------------
def shot_12(t: float, ctx: dict) -> Image.Image:
    d = ctx["dur"]
    l18 = line_at(ctx, 0)
    black_at = l18["end"] + 0.18
    if t >= black_at:
        img = Image.new("RGB", (RW, RH), (3, 3, 6))
        u = ease(prog(t, black_at + 0.20, black_at + 0.50))
        if u > 0:
            A.text_center(img, "भाग 2", 560, 96, fill=(240, 60, 54))
            A.text_center(img, "बसंत टॉकीज़", 680, 46, fill=(214, 200, 170))
            if u < 1:
                img = A.fade_dark(img, 1.0 - u)
        return img

    u = ease(prog(t, 0.0, d))
    view = View(lerp(300, 352, u), lerp(1120, 1088, u), lerp(560, 440, u))
    img = A.crop_hall(view)
    dim = 0.82
    A.glow_ellipse(img, *view.pt(540, 330), 440, 300, (200, 226, 236), 0.14)
    # nearest turned heads in the rows behind him
    for a in AUD:
        if a["row"] >= 4 and 250 <= a["cx"] <= 840:
            A.paste(img, A.turned_head(a["seed"]), view, a["cx"], a["yt"] + 16, 178, brightness=0.72)
    # Ravi frozen, phone still at his ear, blue glow on his face
    A.paste(img, A.ravi_phone("frozen"), view, 540, 1680, 560, brightness=dim)
    fx, fy = view.pt(492, 1330)
    A.glow_ellipse(img, fx, fy, 200, 220, (110, 160, 235), 0.50)
    # Tina beside him (back view, still facing the screen)
    A.paste(img, A.tina_back(), view, 700, 1660, 300, brightness=0.7)
    # the red-frock girl now sits in the aisle seat beside him, white eyes
    lean = ease(prog(t, l18["start"] - 0.25, l18["start"] + 0.35))
    gx = lerp(430, 480, lean)
    gy = lerp(1660, 1640, lean)
    A.paste(img, A.girl_sprite(True, True), view, gx, gy, 360, brightness=0.92, rot=lerp(0.0, -7.0, lean))
    A.glow_ellipse(img, *view.pt(gx - 6, gy - 300 + 22), 66, 50, (236, 244, 244), 0.22)
    img = A.vignette(img, 0.6)
    return img


SHOTS = {1: shot_1, 2: shot_2, 3: shot_3, 4: shot_4, 5: shot_5, 6: shot_6,
         7: shot_7, 8: shot_8, 9: shot_9, 10: shot_10, 11: shot_11, 12: shot_12}


def render_frame(no: int, t: float, ctx: dict) -> Image.Image:
    img = SHOTS[no](t, ctx)
    return img.convert("RGB") if img.mode != "RGB" else img
