"""9 locked shots of "बसंत टॉकीज़" Part 2 (FINAL) — "माँ का राज़".

New Part 2 visuals (see theater2_art.py): young Maa 22 years ago, the red-frock
sister, the girl reaching out of the screen, Tina calling from the screen,
Ravi running out, and the home ending where Maa's eyes become the girl's.
"""
import math
import random

from PIL import Image, ImageDraw

from . import theater_art as A
from . import theater2_art as T2
from . import theater_fx as FX
from .theater_art import View, RW, RH, ROWS, COLS, AUD, RAVI, TINA, ROW_BASE, GIRL_STEP, GIRL_SEAT, lerp, ease, ease_out, prog
from .theater_scenes import wtime, line_at, _bob, _call_banner, _card_decor, _screen_flicker, HALL_WIDE


def _pill(img: Image.Image, text: str, y: float, col=(250, 232, 190), bg=(14, 12, 18), border=(168, 126, 66)) -> None:
    d = ImageDraw.Draw(img, "RGBA")
    f = A.font(38)
    w = d.textlength(text, font=f)
    x = RW / 2
    d.rounded_rectangle((x - w / 2 - 28, y - 30, x + w / 2 + 28, y + 30), radius=30, fill=(*bg, 190),
                        outline=(*border, 230), width=3)
    d.text((x, y - 1), text, font=f, fill=col, anchor="mm")


def _black_card(text: str, sub: str, u: float) -> Image.Image:
    img = Image.new("RGB", (RW, RH), (5, 4, 7))
    _card_decor(img, u)
    A.text_center(img, text, 580, 96, fill=(244, 66, 58))
    A.text_center(img, sub, 700, 46, fill=(214, 200, 170))
    if u < 1:
        img = A.fade_dark(img, 1.0 - u)
    return img


# ---------------------------------------------------------------------------
# Shot 1 — Hook: the red frock on the seat, the screen still burning
# ---------------------------------------------------------------------------
def shot_1(t: float, ctx: dict) -> Image.Image:
    d = ctx["dur"]
    u = ease(prog(t, 0.0, d))
    view = View(110 + lerp(0, 26, u), 1086 + lerp(0, 16, u), lerp(452, 420, u))
    img = A.crop_hall(view)
    img = Image.blend(img, Image.new("RGB", (RW, RH), (4, 6, 10)), 0.46)
    # screen flicker from the top
    fl = _screen_flicker(t, 0.95)
    A.glow_ellipse(img, *view.pt(540, 470), 420, 300, (250, 214, 140), 0.20 * fl)
    # the red frock, alone on the seat
    sway = 2.5 * math.sin(t * 1.8)
    A.paste(img, T2.frock_sprite(), view, GIRL_SEAT[0], 1560, 322, rot=sway, brightness=0.95)
    A.glow_ellipse(img, *view.pt(GIRL_SEAT[0], 1470), 120, 110, (220, 60, 52), 0.18)
    FX.light_poly(img, [(130, 20), (RW - 130, 20), (RW - 20, RH), (20, RH)], (250, 220, 160), blur=60, strength=0.10 * fl)
    FX.motes(img, t, n=24, seed=61, color=(255, 228, 184), alpha=0.24)
    _pill(img, "बसंत टॉकीज़ · भाग 2", 132)
    img = A.vignette(img, 0.58)
    img = A.fade_dark(img, 0.64 * (1.0 - prog(t, 0.0, 0.4)))
    return img


# ---------------------------------------------------------------------------
# Shot 2 — Ravi alone in the aisle, phone to his ear, Tina's seat empty
# ---------------------------------------------------------------------------
def shot_2(t: float, ctx: dict) -> Image.Image:
    l2, l3 = line_at(ctx, 0), line_at(ctx, 1)
    vib = 4.0 * math.sin(t * 44.0) if t < l2["start"] else 0.0
    view = View(386 + vib, 1170, 366)
    img = A.crop_hall(view)
    img = Image.blend(img, Image.new("RGB", (RW, RH), (6, 8, 12)), 0.30)
    fl = _screen_flicker(t, 0.92)
    A.glow_ellipse(img, *view.pt(540, 330), 430, 300, (250, 214, 140), 0.16 * fl)
    # the empty seat beside him: Tina's yellow dupatta left on it
    A.paste(img, A.tina_back(), view, TINA[0] + 14, ROW_BASE + 30, 246, brightness=0.0, alpha=0.0)  # reserve slot
    A.paste(img, A.ravi_phone("worry"), view, 490, 1650, 500, brightness=0.80)
    fx, fy = view.pt(470, 1360)
    A.glow_ellipse(img, fx, fy, 190, 210, (110, 160, 235), 0.52)
    _call_banner(img, "माँ कॉलिंग...", 140)
    # red screen light creeps in under the phone glow
    A.glow_ellipse(img, *view.pt(540, 430), 300, 150, (220, 70, 60), 0.10 * fl)
    FX.light_poly(img, [(150, 0), (RW - 80, 0), (RW - 30, RH), (60, RH)], (255, 222, 164), blur=58, strength=0.11)
    FX.motes(img, t, n=22, seed=67, color=(210, 224, 250), alpha=0.22)
    img = A.vignette(img, 0.60)
    img = A.fade_dark(img, 0.45 * (1.0 - prog(t, 0.0, 0.25)))
    return img


# ---------------------------------------------------------------------------
# Shot 3 — Maa arrives in the corridor and freezes
# ---------------------------------------------------------------------------
def shot_3(t: float, ctx: dict) -> Image.Image:
    l4, l5 = line_at(ctx, 0), line_at(ctx, 1)
    d = ctx["dur"]
    u = ease(prog(t, 0.0, d))
    walk_u = ease(prog(t, 0.15, l5["start"] + 0.10))
    view = View(lerp(0, 18, u), 0, lerp(1080, 1040, u))
    img = A.crop_bg(A.corridor_bg(), view)
    A.glow_ellipse(img, *view.pt(540, 380), 240, 220, (250, 196, 90), 0.22)
    # Maa walks in from the left, then stops dead
    wx = lerp(96, 540, walk_u)
    moving = 1.0 - walk_u
    bob = _bob(t, 9.0, 8.0) * moving
    sway = 3.2 * math.sin(t * 8.0) * moving
    A.paste(img, A.maa_sprite("shock"), view, wx, 1810 + bob, 1140, rot=sway, brightness=0.90)
    if moving < 0.25:
        # she has seen the screen: cold red light from the hall (right side)
        A.glow_ellipse(img, *view.pt(980, 820), 360, 420, (220, 88, 60), 0.18 * (1.0 - moving * 4))
    FX.light_poly(img, [(bxp := RW * 0.50, 120), (bxp + 60, 120), (RW * 0.86, RH), (RW * 0.18, RH)],
                  (255, 210, 130), blur=58, strength=0.09)
    FX.motes(img, t, n=24, seed=71, color=(255, 224, 176), alpha=0.26)
    img = A.vignette(img, 0.62)
    img = A.fade_dark(img, 0.50 * (1.0 - prog(t, 0.0, 0.3)))
    return img


# ---------------------------------------------------------------------------
# Shot 4 — Flashback: 22 years ago, young Maa and her little sister
# ---------------------------------------------------------------------------
def shot_4(t: float, ctx: dict) -> Image.Image:
    l6, l7 = line_at(ctx, 0), line_at(ctx, 1)
    d = ctx["dur"]
    u = ease(prog(t, 0.0, d))
    view = View(HALL_WIDE[0], HALL_WIDE[1] + lerp(0, -14, u), lerp(HALL_WIDE[2], 1036, u))
    img = A.crop_hall(view)
    A.paste_screen(img, view, A.screen_film(t), brightness=_screen_flicker(t))
    A.glow_ellipse(img, *view.pt(540, 430), 420, 260, (250, 220, 150), 0.16)
    # they walk down the aisle and sit; walk cycle = 2 frames + bob
    walk_u = ease(prog(t, 0.2, l7["start"] + 0.35))
    wx = lerp(110, 392, walk_u)
    bob = _bob(t, 8, 9.0) * (1.0 - walk_u)
    step = 1 if int(t * 9.0) % 2 == 0 else -1
    sit_u = ease(prog(t, l7["start"] + 0.25, l7["end"] + 0.35))
    base_y = lerp(1596, 1712, sit_u)
    vis = 1.0 - 0.35 * sit_u
    A.paste(img, T2.young_maa("calm", step if sit_u < 0.1 else 0), view, wx, base_y + bob, 500, brightness=0.9 * vis + 0.08)
    A.paste(img, A.girl_sprite(False, False), view, wx + 96, base_y + 8 + bob, 268, brightness=0.92 * vis + 0.06)
    # the little sister's hand reaches for Maa's as they sit
    if sit_u > 0.2:
        reach = ease(prog(t, l7["start"] + 0.25, l7["start"] + 0.75))
        ax, ay = view.pt(wx + 44 + 18 * reach, base_y - 196)
        d_ = ImageDraw.Draw(img)
        d_.ellipse((ax - 9, ay - 9, ax + 9, ay + 9), fill=(214, 160, 120), outline=(20, 14, 14), width=3)
    # old film specks + sepia flashback tint
    rng = random.Random(31)
    d_ = ImageDraw.Draw(img)
    for _ in range(10):
        px, py = rng.randint(10, RW - 10), rng.randint(10, RH - 10)
        d_.point((px, py), fill=(250, 238, 206))
    img = T2.sepia(img, 0.50)
    _pill(img, "22 साल पहले", 140, col=(60, 40, 24), bg=(244, 226, 190), border=(120, 80, 44))
    FX.light_poly(img, [(sx0 := view.pt(96, 648)[0], view.pt(96, 648)[1]), (view.pt(984, 648)[0], view.pt(984, 648)[1]),
                        (view.pt(984, 648)[0] + 130, RH), (sx0 - 130, RH)], (255, 226, 170), blur=52, strength=0.14)
    FX.motes(img, t, n=28, seed=73, box=(60, 260, RW - 60, RH - 180), color=(255, 232, 186), alpha=0.26)
    img = A.vignette(img, 0.58)
    img = A.fade_dark(img, 0.55 * (1.0 - prog(t, 0.0, 0.35)))
    return img


# ---------------------------------------------------------------------------
# Shot 5 — The loss: eyes shut, she runs; the red frock stays on the seat
# ---------------------------------------------------------------------------
def shot_5(t: float, ctx: dict) -> Image.Image:
    l8, l9, l10, l11 = line_at(ctx, 0), line_at(ctx, 1), line_at(ctx, 2), line_at(ctx, 3)
    cut = l10["start"] - 0.05
    if t < cut:
        # beat A: young Maa, eyes shut, hands over her eyes, running out (sepia)
        view = View(40 + 30 * ease(prog(t, 0.0, cut)), 900, 560)
        img = A.crop_hall(view)
        img = Image.blend(img, Image.new("RGB", (RW, RH), (16, 10, 8)), 0.30)
        A.glow_ellipse(img, *view.pt(540, 430), 420, 250, (250, 206, 140), 0.16)
        run_u = prog(t, l8["start"] * 0.5, cut)
        wx = lerp(420, 150, ease(run_u))
        bob = _bob(t, 14, 12.0)
        step = 1 if int(t * 11.0) % 2 == 0 else -1
        shake = 3.0 * math.sin(t * 40.0)
        A.paste(img, T2.young_maa("shut", step), view, wx + shake, 1900 + bob, 700, rot=6 + 3 * math.sin(t * 6.0), brightness=0.94)
        A.glow_ellipse(img, *view.pt(540, 300), 300, 200, (220, 80, 60), 0.12)
        img = T2.sepia(img, 0.46)
        rng = random.Random(37)
        d_ = ImageDraw.Draw(img)
        for _ in range(8):
            d_.point((rng.randint(10, RW - 10), rng.randint(10, RH - 10)), fill=(250, 238, 206))
        FX.motes(img, t, n=22, seed=77, color=(255, 228, 184), alpha=0.24)
        _pill(img, "22 साल पहले", 140, col=(60, 40, 24), bg=(244, 226, 190), border=(120, 80, 44))
        return A.vignette(img, 0.58)
    # beat B: the seat alone — only the red frock is left
    u = ease(prog(t, cut, cut + 0.6))
    view = View(120 + lerp(0, 20, u), 1104 + lerp(0, 12, u), lerp(468, 436, u))
    img = A.crop_hall(view)
    img = Image.blend(img, Image.new("RGB", (RW, RH), (6, 6, 10)), 0.44)
    fl = _screen_flicker(t, 0.9)
    A.glow_ellipse(img, *view.pt(540, 430), 420, 280, (250, 214, 140), 0.16 * fl)
    settle = ease(prog(t, cut, cut + 0.7))
    A.paste(img, T2.frock_sprite(), view, GIRL_SEAT[0], 1560, 326, rot=lerp(-12.0, 0.0, settle), brightness=0.96)
    A.glow_ellipse(img, *view.pt(GIRL_SEAT[0], 1470), 130, 118, (224, 64, 54), 0.22)
    FX.light_poly(img, [(130, 20), (RW - 130, 20), (RW - 20, RH), (20, RH)], (250, 220, 160), blur=60, strength=0.10 * fl)
    FX.motes(img, t, n=24, seed=79, color=(255, 228, 184), alpha=0.24)
    img = A.vignette(img, 0.58)
    return img


# ---------------------------------------------------------------------------
# Shot 6 — The screen: the red-frock girl, hand reaching out
# ---------------------------------------------------------------------------
def shot_6(t: float, ctx: dict) -> Image.Image:
    l12 = line_at(ctx, 0)
    reach = ease(prog(t, l12["start"], l12["end"] + 0.45))
    view = View(40, 138, 1004)
    img = A.crop_hall(view)
    content = T2.screen_girl(t, int(round(20 * reach)), True)
    content = FX.scanlines(content, 0.10, 5)
    A.paste_screen(img, view, content, brightness=0.96 + 0.06 * math.sin(t * 21))
    A.glow_ellipse(img, *view.pt(540, 430), 430, 250, (230, 110, 90), 0.18 + 0.06 * reach)
    FX.screen_haze(img, *view.pt(540, 424), 520, 300, (220, 130, 110), 0.12 + 0.06 * reach)
    # Ravi's dark silhouette at the foot of the screen
    A.paste(img, A.ravi_back(), view, 540, 1930, 400, brightness=0.36)
    FX.motes(img, t, n=26, seed=83, box=(60, 120, RW - 60, RH - 260), color=(240, 214, 200), alpha=0.24)
    img = A.vignette(img, 0.60)
    return img


# ---------------------------------------------------------------------------
# Shot 7 — Tina's face flickering on the screen: "bhaiya... dekh lo"
# ---------------------------------------------------------------------------
def shot_7(t: float, ctx: dict) -> Image.Image:
    l13, l14 = line_at(ctx, 0), line_at(ctx, 1)
    g = ease(prog(t, l13["start"], l14["start"] + 0.15)) * (0.55 + 0.45 * ease(prog(t, l14["start"], l14["end"])))
    view = View(40, 138, 1004)
    img = A.crop_hall(view)
    content = T2.screen_tina(t, int(round(20 * g)))
    content = FX.scanlines(content, 0.12, 5)
    A.paste_screen(img, view, content, brightness=0.94 + 0.08 * math.sin(t * 27))
    A.glow_ellipse(img, *view.pt(540, 430), 430, 250, (200, 190, 220), 0.16)
    FX.screen_haze(img, *view.pt(540, 424), 520, 300, (190, 200, 220), 0.12)
    # Ravi, shaking, eyes shut
    shake = 4.0 * math.sin(t * 38.0)
    A.paste(img, A.ravi_back(), view, 540 + shake, 1930, 400, brightness=0.36)
    FX.motes(img, t, n=26, seed=89, box=(60, 120, RW - 60, RH - 260), color=(224, 230, 242), alpha=0.24)
    img = A.vignette(img, 0.60)
    return img


# ---------------------------------------------------------------------------
# Shot 8 — Escape: Ravi runs out with eyes shut, the hall door slams
# ---------------------------------------------------------------------------
def shot_8(t: float, ctx: dict) -> Image.Image:
    l15, l16 = line_at(ctx, 0), line_at(ctx, 1)
    slam = l16["start"] + 0.30
    u = ease(prog(t, 0.0, ctx["dur"]))
    view = View(lerp(0, 14, u), 0, lerp(1080, 1046, u))
    img = A.crop_bg(A.corridor_bg(), view)
    # red hall light leaking from the doorway on the left
    A.glow_ellipse(img, *view.pt(120, 980), 260, 420, (220, 70, 54), 0.26)
    # Ravi runs away down the corridor, eyes shut (back view, run cycle)
    run_u = prog(t, 0.05, l16["end"] + 0.5)
    rx = lerp(400, 660, ease(run_u))
    step = 1 if (t * 9.0) % 1.0 < 0.5 else 0
    bob = abs(math.sin(t * 18.0)) * 14.0
    A.paste(img, T2.ravi_run_back(step), view, rx, 1770 - 26 * run_u + bob, 560, rot=lerp(-5.0, 4.0, run_u), brightness=0.82)
    # the hall door (left) slams shut
    d_ = ImageDraw.Draw(img)
    dx0, dy0 = view.pt(24, 760)
    dx1, dy1 = view.pt(250, 1620)
    leaf_u = ease(prog(t, slam, slam + 0.18))
    w_now = lerp(dx1 - dx0, 16, leaf_u)
    # frame
    d_.rectangle((dx0, dy0, dx1, dy1), outline=(70, 52, 36), width=10)
    # inside darkness before / red crack after
    d_.rectangle((dx0 + 8, dy0 + 8, dx1 - 8, dy1 - 8), fill=(10, 8, 10))
    # door leaf closing from the left
    d_.rectangle((dx0 + 8, dy0 + 8, dx0 + 8 + w_now, dy1 - 8), fill=(58, 40, 28), outline=(20, 16, 14), width=4)
    if t >= slam:
        k = prog(t, slam, slam + 0.3)
        d_.rectangle((dx0 + 8, dy0 + 8, dx1 - 8, dy1 - 8), fill=(8, 6, 8))
        d_.line([(dx1 - 10, dy0 + 10), (dx1 - 10, dy1 - 10)], fill=(int(200 * (1 - k)), 60, 46), width=5)
    # slam flash + camera shake
    if 0 <= t - slam < 0.22:
        img = A.fade_dark(img, 0.0)
        k = 1.0 - (t - slam) / 0.22
        img = Image.blend(img, Image.new("RGB", (RW, RH), (250, 240, 230)), 0.28 * k)
    FX.motes(img, t, n=22, seed=97, color=(255, 224, 176), alpha=0.22)
    img = A.vignette(img, 0.60)
    return img


# ---------------------------------------------------------------------------
# Shot 9 — Home: Maa turns, smiles... her eyes are the girl's. "खत्म"
# ---------------------------------------------------------------------------
HOME_EYE_W, HOME_EYE_H = 560, 700


def shot_9(t: float, ctx: dict) -> Image.Image:
    l17, l18, l19, l20 = line_at(ctx, 0), line_at(ctx, 1), line_at(ctx, 2), line_at(ctx, 3)
    end_at = l20["end"] + 0.34
    if t >= end_at:
        u = ease(prog(t, end_at + 0.20, end_at + 0.52))
        if u <= 0:
            return Image.new("RGB", (RW, RH), (5, 4, 7))
        return _black_card("खत्म", "बसंत टॉकीज़", u)

    u = ease(prog(t, 0.0, ctx["dur"]))
    img = A.crop_bg(T2.home_bg(), View(lerp(0, 26, u), lerp(0, 18, u), lerp(1080, 1004, u)))
    turn_at = l18["start"] + 0.55
    close_at = l19["start"] - 0.12
    if t < close_at:
        # wide: Maa's back, then she turns round to face Ravi
        if t < turn_at:
            A.paste(img, T2.maa_back(), View(0, 0, 1080), 560, 1780, 1180, brightness=0.92)
        else:
            pop = 1.0 + 0.03 * (1.0 - ease(prog(t, turn_at, turn_at + 0.2)))
            A.paste(img, A.maa_sprite("calm"), View(0, 0, 1080), 560, 1780, 1180 * pop, brightness=0.94)
        A.glow_ellipse(img, 540, 260, 280, 240, (250, 206, 120), 0.20)
    else:
        # close-up: warm smile -> eyes become the red-frock girl's
        eye_u = ease(prog(t, l19["start"] + 0.35, l20["start"] + 0.55))
        zoom = ease(prog(t, l19["start"], end_at))
        world_h = lerp(1080, 1215, zoom)
        q = int(round(20 * eye_u))
        A.paste(img, T2.maa_close(q), View(0, 0, 1080), 540, 1620, world_h, brightness=0.96)
        # screen positions of her two eyes for the red glow
        top = 1620 - world_h
        ey = top + HOME_EYE_H * 0.0 + world_h * (306.0 / HOME_EYE_H)
        for s in (-1, 1):
            A.glow_ellipse(img, 540 + s * world_h * (70.0 / HOME_EYE_W), ey, 150, 120, (255, 48, 36), 0.34 * eye_u)
        if eye_u > 0.25:
            A.glow_ellipse(img, 540, ey, 360, 240, (150, 20, 20), 0.18 * eye_u)
    # warm home light + dust
    FX.light_poly(img, [(RW * 0.42, 100), (RW * 0.58, 100), (RW * 0.86, RH), (RW * 0.14, RH)], (255, 212, 136),
                  blur=60, strength=0.08)
    FX.motes(img, t, n=20, seed=101, box=(80, 120, RW - 80, RH - 300), color=(255, 228, 188), alpha=0.22)
    img = A.vignette(img, 0.62)
    img = A.fade_dark(img, 0.55 * (1.0 - prog(t, 0.0, 0.3)))
    return img


SHOTS = {1: shot_1, 2: shot_2, 3: shot_3, 4: shot_4, 5: shot_5,
         6: shot_6, 7: shot_7, 8: shot_8, 9: shot_9}


FINISH = {
    1: dict(grain=4.6, bloom=0.32, bloom_cut=190, tint=(0.96, 0.98, 1.05)),
    2: dict(grain=4.6, bloom=0.30, bloom_cut=192, tint=(0.97, 0.99, 1.04)),
    3: dict(grain=4.6, bloom=0.30, bloom_cut=208, tint=(1.01, 0.98, 0.97)),
    4: dict(grain=5.0, bloom=0.30, bloom_cut=210, tint=(1.05, 0.99, 0.90)),
    5: dict(grain=5.0, bloom=0.32, bloom_cut=200, tint=(1.04, 0.99, 0.92)),
    6: dict(grain=5.2, bloom=0.34, bloom_cut=190, tint=(1.02, 0.97, 1.00)),
    7: dict(grain=5.2, bloom=0.34, bloom_cut=188, tint=(0.98, 0.98, 1.04)),
    8: dict(grain=4.8, bloom=0.30, bloom_cut=206, tint=(1.01, 0.98, 0.96)),
    9: dict(grain=4.8, bloom=0.34, bloom_cut=200, tint=(1.03, 0.97, 0.95)),
}


def render_frame(no: int, t: float, ctx: dict) -> Image.Image:
    img = SHOTS[no](t, ctx)
    img = img.convert("RGB") if img.mode != "RGB" else img
    lo, hi = img.convert("L").resize((16, 16)).getextrema()
    if hi < 24:
        return img
    return FX.finish(img, t + no * 1.37, **FINISH.get(no, {}))
