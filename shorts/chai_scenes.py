"""The 13 locked shots of "आख़िरी ट्रेन के बाद की चाय" (The tea after the last train).

Each shot is drawn frame by frame (30 fps) from the locked art in chai_art.py.
The timeline is driven by the verified per-line voice audio.
"""
import math

from PIL import Image, ImageDraw

from . import chai_art as A
from .chai_art import ease, prog, lerp, View


# ---------------------------------------------------------------------------
# Small shared helpers
# ---------------------------------------------------------------------------

def wtime(ctx, sub, default, key="words"):
    for w in ctx.get(key, []):
        if sub and sub in str(w.get("text", "")):
            return float(w["start"])
    return float(default)


def finish(frame, t, ctx, flash=0.0, fade=0.0, fog=0.5, vig=0.96):
    frame = A.apply_cinematic_fx(frame, ctx.get("t0", 0.0) + t, fog_strength=fog, vignette=vig)
    if flash > 0:
        frame = A.flash_white(frame, flash)
    if fade > 0:
        frame = A.fade_dark(frame, fade)
    return frame


def paste_cup(frame, view, cx, base_y, h, alpha=1.0):
    w = h * 110.0 / 150.0
    A.paste_rect_sprite(frame, A.cup_sprite(), view, cx - w / 2.0, base_y - h, w, h, alpha=alpha)


def paste_bottle(frame, view, cx, cy, h):
    w = h * 70.0 / 150.0
    A.paste_rect_sprite(frame, A.bottle_sprite(), view, cx - w / 2.0, cy - h / 2.0, w, h)


def paste_coin(frame, view, cx, cy, size):
    A.paste_rect_sprite(frame, A.coin_sprite(), view, cx - size / 2.0, cy - size / 2.0, size, size)


def paste_photo(frame, view, cx, cy, w, angle=0.0, alpha=1.0):
    h = w * 640.0 / 520.0
    A.paste_rect_sprite(frame, A.photo_sprite(), view, cx - w / 2.0, cy - h / 2.0, w, h, angle=angle, alpha=alpha)


def paste_lantern(frame, view, cx, base_y, h):
    w = h * 120.0 / 190.0
    A.paste_rect_sprite(frame, A.lantern_sprite(), view, cx - w / 2.0, base_y - h, w, h)


def paste_train(frame, view, x, y, height, alpha=1.0):
    w = height * 2200.0 / 230.0
    A.paste_rect_sprite(frame, A.train_sprite(), view, x, y, w, height, alpha=alpha)


def bulb(img, view, t, amount=0.30, flicker=1.0):
    fl = flicker * (0.93 + 0.07 * math.sin(t * 12.0) + 0.03 * math.sin(t * 29.0))
    img = A.glow_add(img, view, A.BULB[0], A.BULB[1], 620, 0.62 * amount * fl, (255, 186, 98))
    img = A.glow_add(img, view, A.BULB[0], A.BULB[1], 170, 1.5 * amount * fl, (255, 220, 160))
    return img


def arm2(frame, view, p0, p1, bend, sleeve_w, sleeve_col, skin_w, skin_col, hand_r,
         fingers=True, angle=0.0, sleeve_len=0.42):
    """Two-part arm (sleeve, then bare forearm) between world points with a bend offset."""
    sx, sy = p0
    hx, hy = p1
    dx, dy = hx - sx, hy - sy
    n = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / n, dx / n
    mx, my = (sx + hx) / 2.0 + nx * bend, (sy + hy) / 2.0 + ny * bend
    ex, ey = lerp(sx, mx, sleeve_len), lerp(sy, my, sleeve_len)
    A.paste_limb(frame, view, (sx, sy), (ex, ey), sleeve_w, sleeve_col, ow_world=6)
    A.paste_limb(frame, view, (ex, ey), (mx, my), skin_w, skin_col, ow_world=6)
    A.paste_limb(frame, view, (mx, my), (hx, hy), skin_w, skin_col, ow_world=6)
    A.paste_hand(frame, view, (hx, hy), hand_r, fill=skin_col, fingers=fingers, angle=angle)


def mix_tint(cool, warm, k):
    """Blend a sprite tint from cold to warm."""
    return tuple(lerp(cool[i], warm[i], k) for i in range(3))


# ---------------------------------------------------------------------------
# Shot events (shared by animation + sound design)
# ---------------------------------------------------------------------------

def events(no: int, ctx: dict) -> dict:
    d = float(ctx["dur"])
    if no == 1:
        tilt = wtime(ctx, "औरत", d * 0.45)
        arm0 = wtime(ctx, "चाय", d * 0.55) - 0.10
        return {"tilt": tilt, "arm0": arm0, "arm1": arm0 + 0.60}
    if no == 2:
        p0 = wtime(ctx, "चाय", d * 0.55) - 0.25
        return {"pour0": p0, "pour1": p0 + 0.90}
    if no == 3:
        tr0 = max(0.0, wtime(ctx, "ट्रेन", d * 0.30) - 0.85)
        tr1 = wtime(ctx, "बाद", d * 0.45) + 0.45
        p0 = wtime(ctx, "किसी", d * 0.55) - 0.10
        return {"tr0": tr0, "tr1": tr1, "point0": p0, "point1": p0 + 0.45,
                "warn0": wtime(ctx, "चाय", d * 0.74) - 0.10}
    if no == 4:
        f0 = wtime(ctx, "बुख़ार", d * 0.32) - 0.15
        m0 = wtime(ctx, "दवा", d * 0.58) - 0.20
        g0 = wtime(ctx, "स्टॉल", d * 0.82) - 0.20
        return {"fever0": f0, "med0": m0, "med1": m0 + 0.50, "go0": g0, "go1": min(d - 0.15, g0 + 1.0)}
    if no == 5:
        rev0 = wtime(ctx, "सफ़ेद", d * 0.55) - 0.55
        ap0 = wtime(ctx, "सफ़ेद", d * 0.55) - 0.05
        return {"rev0": rev0, "rev1": rev0 + 0.65, "appear0": ap0, "appear1": ap0 + 0.45,
                "look": wtime(ctx, "औरत", d * 0.74)}
    if no == 6:
        s0 = wtime(ctx, "एक", d * 0.14) - 0.08
        c0 = wtime(ctx, "सिक्का", d * 0.60) - 0.15
        f0 = wtime(ctx, "बर्फ़", d * 0.76) - 0.10
        t0 = wtime(ctx, "ठंडा", d * 0.90) - 0.25
        return {"say0": s0, "say1": s0 + 0.65, "coin0": c0, "cold0": f0, "take0": t0}
    if no == 7:
        t0 = wtime(ctx, "ट्रेन", d * 0.55) - 0.25
        return {"tm0": t0, "tm1": t0 + 0.80, "look": wtime(ctx, "पटरी", d * 0.74) - 0.10}
    if no == 8:
        a0 = wtime(ctx, "बेटा", d * 0.56) - 0.15
        return {"ask0": a0, "ask1": a0 + 0.50, "hand0": a0 + 0.10, "hand1": a0 + 0.60,
                "mouth0": max(a0 + 0.75, d - 0.45)}
    if no == 9:
        r0 = max(0.05, wtime(ctx, "पापा", d * 0.34) - 0.45)
        t0 = wtime(ctx, "नाम", d * 0.72) - 0.15
        return {"run0": r0, "run1": r0 + 0.55, "cover0": wtime(ctx, "मत", d * 0.80) - 0.08,
                "turn0": t0, "turn1": t0 + 0.42}
    if no == 10:
        o0 = wtime(ctx, "काँपते", d * 0.22) - 0.10
        return {"out0": o0, "out1": o0 + 0.55, "pic0": wtime(ctx, "पुरानी", d * 0.62) - 0.15}
    if no == 11:
        t0 = wtime(ctx, "छोटा", d * 0.72) - 0.25
        return {"drop0": wtime(ctx, "वही", d * 0.20) + 0.15, "touch0": t0,
                "boy0": wtime(ctx, "छोटा", d * 0.72) - 0.20}
    if no == 12:
        r0 = wtime(ctx, "ढूँढ", d * 0.68) - 0.25
        return {"rec0": r0, "rec1": r0 + 0.50, "grief0": wtime(ctx, "मर", d * 0.88) - 0.10}
    if no == 13:
        return ctx["ev"]
    return {}


# ---------------------------------------------------------------------------
# Shot 1 - Hook: every night after the last train, a woman comes for tea
# ---------------------------------------------------------------------------

def shot_1(t, ctx):
    d = ctx["dur"]
    ev = events(1, ctx)
    u = ease(t / d)
    view = A.V(lerp(100, 150, u), lerp(330, 420, u), lerp(880, 800, u))
    img = A.bg_crop("station", view)
    img = A.clock_hand(img, view, t, start_deg=150)
    img = A.warm_light(img, 0.16)

    # Munna behind the counter, already scared of her
    A.paste_munna(img, view, 215, 1600, 700, expr="worried" if t < ev["tilt"] else "scared")
    img = A.restore_counter(img, view)

    # the woman in the white saree stands at the counter from frame 0
    tilt = ease(prog(t, ev["tilt"], ev["tilt"] + 0.40))
    wcx, wfeet, wH = 420.0, 1700.0, 870.0
    A.paste_woman(img, view, wcx + 3.0 * math.sin(t * 1.3), wfeet, wH, "stand", "hollow",
                  rot=5.0 * tilt, tint=(0.93, 0.95, 1.04))

    # her cold hand rises with a glass and reaches toward the counter
    ap = ease(prog(t, ev["arm0"], ev["arm1"]))
    if ap > 0.0:
        sh = A.woman_pt(wcx, wfeet, wH, 264, 318)
        rest = A.woman_pt(wcx, wfeet, wH, 294, 600)
        hand = (lerp(rest[0], 512, ap), lerp(rest[1], 1272, ap) - 40 * math.sin(ap * math.pi))
        arm2(img, view, sh, hand, bend=34, sleeve_w=30, sleeve_col=A.W_SAREE, skin_w=22,
             skin_col=A.W_SKIN, hand_r=24, angle=20, sleeve_len=0.30)
        paste_cup(img, view, hand[0] + 14, hand[1] + 22, 92, alpha=min(1.0, ap * 1.6))
        A.steam(img, view, hand[0] + 14, hand[1] - 40, t, 130, 0.42 * ap)

    img = bulb(img, view, t, 0.30)
    cold = 0.16 + 0.14 * tilt
    img = A.glow_add(img, view, wcx, 1130, 360, cold, (96, 150, 255))
    img = A.tint_cold(img, 0.10 + 0.10 * tilt)
    fade = 0.42 * (1.0 - prog(t, 0.0, 0.16))
    flash = 0.10 * ease(prog(t, ev["tilt"], ev["tilt"] + 0.12)) * (1.0 - ease(prog(t, ev["tilt"] + 0.12, ev["tilt"] + 0.40)))
    return finish(img, t, ctx, flash=flash, fade=fade, fog=0.42, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 2 - Kamalpur: Munna sold tea here every night with his father
# ---------------------------------------------------------------------------

def shot_2(t, ctx):
    d = ctx["dur"]
    ev = events(2, ctx)
    u = ease(t / d)
    view = A.V(lerp(30, 80, u), lerp(140, 200, u), lerp(1010, 930, u))
    img = A.bg_crop("station", view)
    img = A.clock_hand(img, view, t, start_deg=96)
    img = A.warm_light(img, 0.18)

    # a late traveller walks along the platform
    wx = lerp(590, 1040, prog(t, 0.0, d))
    wf = 1210.0
    ph = t * 11.0
    iy = A._style_sprite  # noqa: F841
    from PIL import ImageDraw
    lay = img
    for lx, off in ((-12, 0.0), (12, math.pi)):
        ax, ay = view.pt(wx + lx + 16 * math.sin(ph + off), wf - 60)
        bx, by = view.pt(wx + lx + 14 * math.sin(ph + off), wf)
        A.paste_limb(lay, view, (wx + lx + 16 * math.sin(ph + off), wf - 62),
                     (wx + lx + 14 * math.sin(ph + off), wf), 20, (18, 22, 34), ow_world=0)
    A.paste_limb(lay, view, (wx + 20, wf - 152), (wx + 30 - 16 * math.sin(ph), wf - 90), 16, (18, 22, 34), ow_world=0)
    A.paste_limb(lay, view, (wx - 20, wf - 152), (wx - 30 + 16 * math.sin(ph), wf - 90), 16, (18, 22, 34), ow_world=0)
    A.paste_rect_sprite(lay, _sil_torso(), view, wx - 30, wf - 168, 60, 112)
    A.paste_rect_sprite(lay, _sil_head(), view, wx - 22, wf - 212, 44, 44)

    # Munna and Papa behind the counter
    A.paste_munna(img, view, 232, 1600, 700, expr="neutral")
    A.paste_papa(img, view, 424, 1600, 790, expr="soft")
    img = A.restore_counter(img, view)

    # Papa pours hot tea into a glass (kettle tilts during the pour)
    pour = ease(prog(t, ev["pour0"], ev["pour0"] + 0.25)) * (1.0 - ease(prog(t, ev["pour1"] - 0.25, ev["pour1"])))
    paste_cup(img, view, 524, 1312, 112)
    sh = A.papa_pt(424, 1600, 790, 258, 318)
    hand = (508.0, 1100.0 - 12 * pour)
    arm2(img, view, sh, hand, bend=-26, sleeve_w=30, sleeve_col=A.P_KURTA, skin_w=22,
         skin_col=A.P_SKIN, hand_r=21, angle=150, sleeve_len=0.5)
    ang = -44.0 * pour
    A.paste_rect_sprite(img, A.kettle_sprite(), view, 512 - 150 / 2.0, 1090 - 142 / 2.0, 150, 142, angle=ang)
    if pour > 0.55:
        x0, y0 = view.pt(564, 1136)
        x1, y1 = view.pt(527, 1196)
        d_img = ImageDraw.Draw(img, "RGBA")
        d_img.line([(x0, y0), (x1, y1)], fill=(206, 128, 52, 235), width=max(2, int(8 * view.s)))
    A.steam(img, view, 526, 1210, t, 150, 0.30 + 0.35 * pour)

    img = bulb(img, view, t, 0.30)
    img = A.glow_add(img, view, 980, 520, 420, 0.12, (150, 176, 230))
    return finish(img, t, ctx, fog=0.40, vig=0.95)


def _sil_torso():
    from PIL import Image
    if not hasattr(_sil_torso, "im"):
        im = Image.new("RGBA", (60, 112), (0, 0, 0, 0))
        from PIL import ImageDraw
        ImageDraw.Draw(im).rounded_rectangle((4, 4, 56, 108), radius=18, fill=(18, 22, 34, 255))
        _sil_torso.im = im
    return _sil_torso.im


def _sil_head():
    from PIL import Image
    if not hasattr(_sil_head, "im"):
        im = Image.new("RGBA", (44, 44), (0, 0, 0, 0))
        from PIL import ImageDraw
        ImageDraw.Draw(im).ellipse((2, 2, 42, 42), fill=(18, 22, 34, 255))
        _sil_head.im = im
    return _sil_head.im


# ---------------------------------------------------------------------------
# Shot 3 - Papa's rule: after the last train, give tea to no one
# ---------------------------------------------------------------------------

def shot_3(t, ctx):
    d = ctx["dur"]
    ev = events(3, ctx)
    u = ease(t / d)
    view = A.V(lerp(120, 160, u), lerp(500, 498, u), lerp(820, 760, u))
    img = A.bg_crop("station", view)
    img = A.warm_light(img, 0.15)

    # the last train passes behind them
    tr = prog(t, ev["tr0"], ev["tr1"])
    if 0.0 < tr < 1.0:
        tx = lerp(-1950.0, 1150.0, tr)
        paste_train(img, view, tx, 652, 190)
        gx = tx + 950
        if -200 < gx < 1300:
            img = A.glow_add(img, view, gx, 760, 300, 0.22, (255, 196, 110))

    pt = ease(prog(t, ev["point0"], ev["point1"]))
    lean = ease(prog(t, 0.02, 0.45))
    A.paste_munna(img, view, 238, 1600, 700, expr="worried" if t < ev["warn0"] else "scared",
                  rot=-1.5 * math.sin(prog(t, ev["warn0"], ev["warn0"] + 0.4) * math.pi))
    A.paste_papa(img, view, 432, 1700, 810, expr="neutral", rot=5.0 * lean)
    img = A.restore_counter(img, view)

    # his hand on Munna's shoulder
    sh_l = A.papa_pt(432, 1700, 810, 122, 316)
    tgt = A.munna_pt(238, 1600, 700, 204, 300)
    hand = (lerp(sh_l[0], tgt[0], lean), lerp(sh_l[1], tgt[1], lean))
    arm2(img, view, sh_l, hand, bend=24, sleeve_w=30, sleeve_col=A.P_KURTA, skin_w=22,
         skin_col=A.P_SKIN, hand_r=21, angle=20, sleeve_len=0.5)
    # his other arm points at the tracks (the last train)
    sh_r = A.papa_pt(432, 1700, 810, 258, 316)
    rest_r = A.papa_pt(432, 1700, 810, 290, 600)
    tip = (lerp(rest_r[0], 862, pt), lerp(rest_r[1], 690, pt))
    arm2(img, view, sh_r, tip, bend=-22, sleeve_w=30, sleeve_col=A.P_KURTA, skin_w=22,
         skin_col=A.P_SKIN, hand_r=21, angle=300, sleeve_len=0.5)

    img = bulb(img, view, t, 0.26)
    return finish(img, t, ctx, fog=0.42, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 4 - That night Papa had a high fever; Munna left the stall open
# ---------------------------------------------------------------------------

def shot_4(t, ctx):
    d = ctx["dur"]
    ev = events(4, ctx)
    u = ease(t / d)
    view = A.V(lerp(60, 110, u), lerp(240, 300, u), lerp(960, 880, u))
    img = A.bg_crop("home", view)
    img = A.warm_light(img, 0.14)

    fever = ease(prog(t, ev["fever0"], ev["fever0"] + 0.4))
    shiver = (1.2 + 3.0 * fever) * math.sin(t * 27.0)
    # Papa on the cot under the blanket, shivering
    A.paste_rect_sprite(img, A.papa_sick_sprite(), view, 224 + shiver, 1148, 624, 332)

    # kerosene lantern flicker
    lf = 0.88 + 0.08 * math.sin(t * 17.0) + 0.04 * math.sin(t * 41.0)
    img = A.glow_add(img, view, 934, 1330, 520, 0.34 * lf, (255, 180, 92))
    img = A.glow_add(img, view, 934, 1330, 130, 0.55 * lf, (255, 214, 150))
    paste_lantern(img, view, 934, 1400, 142)

    # empty medicine bottle on the stool, then in Munna's hand
    mp = ease(prog(t, ev["med0"], ev["med1"]))
    gp = ease(prog(t, ev["go0"], ev["go1"]))
    mcx = lerp(700, 1075, gp)
    mfeet = 1795.0 - 10.0 * abs(math.sin((t - ev["go0"]) * 11.0)) * (1.0 if gp > 0.0 else 0.0)
    m_alpha = 1.0 - ease(prog(mcx, 990, 1068))
    A.paste_munna(img, view, mcx, mfeet, 790, expr="worried", alpha=m_alpha,
                  rot=3.0 * math.sin(gp * math.pi) if gp > 0 else 0.0)
    hand_pt = A.munna_pt(mcx, mfeet, 790, 224, 428)
    b_start = (127.0, 1286.0)
    b_end = (hand_pt[0] - 6, hand_pt[1] - 62)
    bx, by = lerp(b_start[0], b_end[0], mp), lerp(b_start[1], b_end[1], mp)
    if t >= ev["med0"] - 0.01:
        paste_bottle(img, view, bx, by, 104)
    else:
        paste_bottle(img, view, b_start[0], b_start[1], 104)

    img = A.glow_add(img, view, 180, 380, 240, 0.10, (140, 170, 230))
    fade = 0.30 * (1.0 - prog(t, 0.0, 0.22))
    return finish(img, t, ctx, fade=fade, fog=0.32, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 5 - At 2:15 sharp, the woman in the white saree stood in front of him
# ---------------------------------------------------------------------------

def shot_5(t, ctx):
    d = ctx["dur"]
    ev = events(5, ctx)
    z = ease(prog(t, ev["rev0"], ev["rev1"]))
    view = A.V(lerp(96, 118, z), lerp(800, 420, z), lerp(400, 860, z))
    img = A.bg_crop("station", view)
    img = A.clock_hand(img, view, t, start_deg=162)
    img = A.warm_light(img, 0.15)

    cold = ease(prog(t, ev["look"], ev["look"] + 0.3))
    A.paste_munna(img, view, 215, 1600, 700, expr="neutral" if t < ev["look"] else "scared",
                  rot=-2.0 * math.sin(prog(t, ev["look"], ev["look"] + 0.35) * math.pi))
    img = A.restore_counter(img, view)

    ap = ease(prog(t, ev["appear0"], ev["appear1"]))
    wcx, wfeet, wH = 420.0, 1700.0, 870.0
    if ap > 0.0 and z > 0.0:
        A.paste_woman(img, view, wcx, wfeet, wH, "stand", "hollow", alpha=ap,
                      tint=(0.90, 0.94, 1.05))
        img = A.glow_add(img, view, wcx, 1150, 380, 0.30 * ap, (96, 150, 255))
        A.motes(img, view, wcx, 1500, 120, 60, t, 16, 0.55 * ap, color=(176, 212, 255), rise=220)
        img = A.tint_cold(img, 0.16 * ap)

    img = bulb(img, view, t, 0.26)
    flash = 0.16 * ap * (1.0 - ap) * 4.0
    return finish(img, t, ctx, flash=flash, fog=lerp(0.44, 0.40, z), vig=0.95)


# ---------------------------------------------------------------------------
# Shot 6 - "One tea, without sugar." The coin was cold as ice
# ---------------------------------------------------------------------------

def shot_6(t, ctx):
    d = ctx["dur"]
    ev = events(6, ctx)
    u = ease(t / d)
    view = A.V(lerp(8, 44, u), 802, lerp(652, 592, u))
    img = A.bg_crop("station", view)
    img = A.warm_light(img, 0.16)

    take = ease(prog(t, ev["take0"], ev["take0"] + 0.45))
    scared = t >= ev["coin0"]
    A.paste_munna(img, view, 196, 1600, 700, expr="scared" if scared else "worried")
    img = A.restore_counter(img, view)

    # the woman at the right edge of the counter (her face half in shadow)
    wcx, wfeet, wH = 452.0, 1710.0, 880.0
    A.paste_woman(img, view, wcx, wfeet, wH, "stand", "hollow", tint=(0.88, 0.92, 1.05))
    img = A.glow_add(img, view, 430, 1120, 330, 0.24, (96, 150, 255))

    # glass: slides from her hand onto the counter
    sp = ease(prog(t, ev["say0"], ev["say1"]))
    glass_x = lerp(520, 432, sp)
    glass_y = lerp(1240, 1300, sp)
    sh = A.woman_pt(wcx, wfeet, wH, 86, 460)
    rest = A.woman_pt(wcx, wfeet, wH, 86, 600)
    coin0 = ev["coin0"]
    cold = ease(prog(t, ev["cold0"], ev["cold0"] + 0.35))

    if t < coin0:
        hand = (lerp(rest[0], 470, sp), lerp(rest[1], 1250, sp))
        hx = hand[0]
        arm2(img, view, sh, hand, bend=22, sleeve_w=17, sleeve_col=A.W_SKIN, skin_w=17,
             skin_col=A.W_SKIN, hand_r=18, angle=10, sleeve_len=0.40)
        paste_cup(img, view, glass_x, glass_y, 112)
        A.steam(img, view, glass_x, glass_y - 112, t, 140, 0.45 * sp)
    else:
        paste_cup(img, view, 432, 1300, 112)
        A.steam(img, view, 432, 1188, t, 140, 0.45)
        # her hand comes back, puts the frozen coin down and retreats
        cp = ease(prog(t, coin0, coin0 + 0.40))
        rp = ease(prog(t, coin0 + 0.55, coin0 + 0.95))
        hand = (lerp(lerp(rest[0], 520, 1.0), 452, cp), lerp(1220, 1306, cp) - 90 * rp)
        a_arm = 1.0 - rp
        if a_arm > 0.02:
            arm2(img, view, sh, hand, bend=22, sleeve_w=17, sleeve_col=A.W_SKIN, skin_w=17,
                 skin_col=A.W_SKIN, hand_r=18, angle=10, sleeve_len=0.40)
        if cp > 0.55 and rp < 0.05:
            paste_coin(img, view, 452, 1312, 56)
        elif rp < 0.05:
            paste_coin(img, view, hand[0] - 2, hand[1] + 10, 56)

    if t >= ev["coin0"] + 0.25:
        coin_a = ease(prog(t, ev["coin0"] + 0.25, ev["coin0"] + 0.55))
        A.frost(img, view, 452, 1308, 74, t, coin_a * (0.55 + 0.45 * cold))
        img = A.glow_add(img, view, 452, 1308, 190, 0.22 * cold, (150, 196, 255))

    # Munna's small hand reaches for the coin, then stops short
    if take > 0.0:
        msh = A.munna_pt(196, 1600, 700, 222, 330)
        mrest = A.munna_pt(196, 1600, 700, 222, 400)
        mhand = (lerp(mrest[0], 384, take), lerp(mrest[1], 1322, take) - 10 * math.sin(take * math.pi))
        A.paste_limb(img, view, msh, mhand, 22, A.M_SKIN, ow_world=6)
        A.paste_hand(img, view, mhand, 17, fill=A.M_SKIN, fingers=True, angle=350)

    img = bulb(img, view, t, 0.26, flicker=1.0 - 0.25 * cold * (0.5 + 0.5 * math.sin(t * 26.0)))
    img = A.tint_cold(img, 0.10 + 0.12 * cold)
    flash = 0.10 * cold * (1.0 - cold) * 4.0
    return finish(img, t, ctx, flash=flash, fog=0.40, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 7 - She asked for the same tea every night, and watched the tracks
# ---------------------------------------------------------------------------

def shot_7(t, ctx):
    d = ctx["dur"]
    ev = events(7, ctx)
    u = ease(t / d)
    view = A.V(lerp(400, 468, u), lerp(700, 712, u), lerp(664, 572, u))
    img = A.bg_crop("station", view)
    img = A.warm_light(img, 0.10)

    tm = prog(t, ev["tm0"], ev["tm1"])
    if 0.0 < tm < 1.0:
        paste_train(img, view, lerp(-760.0, 1250.0, tm), 668, 86, alpha=0.9)
        img = A.glow_add(img, view, lerp(-760.0, 1250.0, tm) + 420, 730, 330, 0.22, (255, 196, 110))

    look = ease(prog(t, ev["look"], ev["look"] + 0.55))
    bob = 1.6 * math.sin(t * 1.4)
    seat = 1502.0
    spr_alpha = 0.88 + 0.08 * math.sin(t * 2.2)
    A.paste_sprite_rot(img, A.woman_sprite("sit_back"), view, 848, seat + bob, 560,
                       angle=-4.0 * look, alpha=spr_alpha, anchor_y=0.967, tint=(0.92, 0.95, 1.04))
    # her glass, untouched, steaming beside her
    paste_cup(img, view, 772 + 3 * look, 1420 + bob, 86, alpha=0.95)
    A.steam(img, view, 772 + 3 * look, 1334 + bob, t, 150, 0.42)
    img = bulb(img, view, t, 0.16)
    img = A.glow_add(img, view, 848, 1240, 330, 0.20, (96, 150, 255))
    img = A.tint_cold(img, 0.10)
    return finish(img, t, ctx, fog=0.46, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 8 - Then one night she asked Munna: "Beta, what is your name?"
# ---------------------------------------------------------------------------

def shot_8(t, ctx):
    d = ctx["dur"]
    ev = events(8, ctx)
    u = ease(t / d)
    view = A.V(lerp(130, 168, u), lerp(820, 850, u), lerp(550, 480, u))
    img = A.bg_crop("station", view)
    img = A.clock_hand(img, view, t, start_deg=40)
    img = A.warm_light(img, 0.14)

    ask = ease(prog(t, ev["ask0"], ev["ask1"]))
    mouth = t >= ev["mouth0"]
    if mouth:
        m_expr = "open"
    elif t >= ev["hand0"]:
        m_expr = "scared"
    else:
        m_expr = "worried"
    A.paste_munna(img, view, 205, 1600, 700, expr=m_expr)
    img = A.restore_counter(img, view)

    wcx = lerp(384, 356, ask)
    wfeet, wH = 1705.0, 880.0
    A.paste_woman(img, view, wcx, wfeet, wH, "stand", "hollow", alpha=1.0 - ask, rot=3.5 * ask,
                  tint=(0.90, 0.94, 1.05))
    if ask > 0.01:
        A.paste_woman(img, view, wcx, wfeet, wH, "stand", "ask", alpha=ask, rot=3.5 * ask,
                      tint=(0.90, 0.94, 1.05))
    # her hand comes forward to rest on the counter
    hp = ease(prog(t, ev["hand0"], ev["hand1"]))
    if hp > 0.0:
        sh = A.woman_pt(wcx, wfeet, wH, 88, 460)
        rest = A.woman_pt(wcx, wfeet, wH, 86, 600)
        hand = (lerp(rest[0], 468, hp), lerp(rest[1], 1292, hp))
        arm2(img, view, sh, hand, bend=22, sleeve_w=17, sleeve_col=A.W_SKIN, skin_w=17,
             skin_col=A.W_SKIN, hand_r=18, angle=15, sleeve_len=0.40)

    img = bulb(img, view, t, 0.28)
    img = A.glow_add(img, view, wcx, 1010, 230, 0.26, (96, 150, 255))
    img = A.tint_cold(img, 0.14)
    flash = 0.10 * ease(prog(t, ev["mouth0"], ev["mouth0"] + 0.12))
    return finish(img, t, ctx, flash=flash, fog=0.40, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 9 - Munna opened his mouth... and Papa screamed: "Don't tell your name!"
# ---------------------------------------------------------------------------

def shot_9(t, ctx):
    d = ctx["dur"]
    ev = events(9, ctx)
    u = ease(t / d)
    view = A.V(lerp(56, 92, u), 442, lerp(880, 850, u))
    img = A.bg_crop("station", view)
    img = A.clock_hand(img, view, t, start_deg=10)
    img = A.warm_light(img, 0.15)

    cover = ease(prog(t, ev["cover0"], ev["cover0"] + 0.30))
    A.paste_munna(img, view, 300, 1600, 700, expr="scared" if t >= ev["cover0"] else "open")
    img = A.restore_counter(img, view)

    # the woman, back to the camera, huge in the right foreground
    wcx, wfeet, wH = 650.0, 1800.0, 990.0
    turn = prog(t, ev["turn0"], ev["turn1"])
    if turn <= 0.0:
        A.paste_sprite(img, A.woman_sprite("back"), view, wcx, wfeet - 2 * math.sin(t * 1.5), wH,
                       anchor_y=0.979, tint=(0.92, 0.95, 1.04))
    elif turn < 0.5:
        A.paste_sprite_squash(img, A.woman_sprite("back"), view, wcx, wfeet, wH,
                              xscale=max(0.14, 1.0 - 2.0 * turn), anchor_y=0.979, tint=(0.92, 0.95, 1.04))
    else:
        e = (turn - 0.5) * 2.0
        A.paste_sprite_squash(img, A.woman_sprite("stand", "hollow"), view, wcx, wfeet, wH,
                              xscale=max(0.14, e), anchor_y=0.979, tint=(0.88, 0.93, 1.06))

    # Papa runs in from the left and clamps his hand over Munna's mouth
    rp = ease(prog(t, ev["run0"], ev["run1"]))
    pcx = lerp(-30, 172, rp)
    pfeet = 1810.0 - 10.0 * abs(math.sin((t - ev["run0"]) * 13.0)) * (1.0 if rp < 1.0 else 0.0)
    A.paste_papa(img, view, pcx, pfeet, 840, expr="fear", rot=4.0 * math.sin((t - ev["run0"]) * 13.0) * (1.0 if rp < 1.0 else 0.0) + 4.0 * cover)
    if rp > 0.3:
        sh = A.papa_pt(pcx, pfeet, 840, 258, 316)
        m_mouth = A.munna_pt(300, 1600, 700, 150, 204)
        start = (sh[0] + 96, sh[1] + 30)
        hand = (lerp(start[0], m_mouth[0] + 16, cover), lerp(start[1], m_mouth[1], cover))
        arm2(img, view, sh, hand, bend=-18, sleeve_w=32, sleeve_col=A.P_KURTA, skin_w=23,
             skin_col=A.P_SKIN, hand_r=24, angle=0, sleeve_len=0.5)
        if cover > 0.55:
            A.paste_hand(img, view, hand, 25, fill=A.P_SKIN, fingers=True, angle=0)

    img = bulb(img, view, t, 0.28)
    cold = 0.16 + 0.10 * ease(prog(t, ev["turn1"] - 0.1, ev["turn1"] + 0.2))
    img = A.glow_add(img, view, wcx, 1200, 340, 0.20 + 0.12 * ease(prog(t, ev["turn0"], ev["turn1"])), (100, 152, 255))
    img = A.tint_cold(img, cold)
    flash = 0.22 * ease(prog(t, ev["turn0"], ev["turn0"] + 0.12)) * (1.0 - ease(prog(t, ev["turn0"] + 0.12, ev["turn0"] + 0.45)))
    flash += 0.12 * ease(prog(t, ev["cover0"], ev["cover0"] + 0.1)) * (1.0 - ease(prog(t, ev["cover0"] + 0.1, ev["cover0"] + 0.4)))
    return finish(img, t, ctx, flash=flash, fog=0.42, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 10 - Papa pulled out an old photograph with trembling hands
# ---------------------------------------------------------------------------

def shot_10(t, ctx):
    d = ctx["dur"]
    ev = events(10, ctx)
    z = ease(prog(t, ev["pic0"], d - 0.12))
    view = A.V(lerp(130, 424, z), lerp(620, 946, z), lerp(720, 400, z))
    img = A.bg_crop("station", view)
    img = A.warm_light(img, 0.16)

    # the woman's back at the right edge, watching
    A.paste_sprite(img, A.woman_sprite("back"), view, 760, 1810, 990, anchor_y=0.979,
                   tint=(0.90, 0.94, 1.05))
    # Papa, tears on his face, holding the photo out with a shaking hand
    A.paste_papa(img, view, 336, 1745, 830, expr="cry", rot=3.0)
    out = ease(prog(t, ev["out0"], ev["out1"]))
    tremble = 4.0 * math.sin(t * 33.0) * (0.4 + 0.6 * out)
    fold = A.papa_pt(336, 1745, 830, 300, 560)
    ext = (588.0, 1250.0)
    hand = (lerp(fold[0], ext[0], out) + tremble, lerp(fold[1], ext[1], out) + tremble * 0.6)
    sh = A.papa_pt(336, 1745, 830, 258, 316)
    arm2(img, view, sh, hand, bend=30, sleeve_w=34, sleeve_col=A.P_KURTA, skin_w=24,
         skin_col=A.P_SKIN, hand_r=24, angle=330, sleeve_len=0.5)
    paste_photo(img, view, hand[0] + 58, hand[1] - 6, 196, angle=-6.0 + 1.5 * math.sin(t * 33.0))

    img = bulb(img, view, t, 0.20)
    img = A.glow_add(img, view, 760, 1250, 340, 0.16, (100, 152, 255))
    img = A.tint_cold(img, 0.10)
    flash = 0.10 * ease(prog(t, ev["pic0"], ev["pic0"] + 0.15))
    return finish(img, t, ctx, flash=flash, fog=0.42, vig=0.96)


# ---------------------------------------------------------------------------
# Shot 11 - In it: the same woman... and little Papa in her lap
# ---------------------------------------------------------------------------

def shot_11(t, ctx):
    d = ctx["dur"]
    ev = events(11, ctx)
    z = ease(prog(t, ev["boy0"], ev["boy0"] + 0.65))
    drift = ease(t / d)
    view = A.V(lerp(306, 330, z), lerp(838, 1020, z) + 5 * drift, lerp(520, 420, z))
    img = A.bg_crop("station", view)
    img = A.fade_dark(img, 0.58)
    img = A.warm_light(img, 0.22)

    pcx, pcy, pw = 566.0, 1300.0, 470.0
    img = A.glow_add(img, view, pcx, pcy, 520, 0.34, (255, 196, 120))
    paste_photo(img, view, pcx, pcy, pw, angle=-4.0, alpha=1.0)

    # Papa's thumb on the lower-left corner of the photo
    A.paste_hand(img, view, (382, 1478), 34, fill=A.P_SKIN, fingers=False, angle=0)
    A.paste_limb(img, view, (318, 1560), (384, 1490), 50, A.P_KURTA, ow_world=6)

    # the woman's pale fingers reach in from the right and rest near the boy
    touch = ease(prog(t, ev["touch0"], ev["touch0"] + 0.55))
    if touch > 0.0:
        off = (1.0 - touch) * 130.0 - 24.0
        px, py = 884.0 + off, 1372.0
        skin2 = (198, 212, 228)
        for i, (ln, dy) in enumerate(((170, -30), (206, -12), (198, 8), (160, 28))):
            tipp = (px - ln, py + dy + ln * 0.05)
            A.paste_limb(img, view, (px, py + dy * 0.35), tipp, 12, skin2, ow_world=4)
        A.paste_hand(img, view, (px + 16, py - 2), 30, fill=skin2, fingers=False, angle=186)

    # a tear falls onto the photo and beads on the paper
    fell = prog(t, ev["drop0"], ev["drop0"] + 0.45)
    if 0.0 < fell < 1.0:
        dy = lerp(950, 1392, fell * fell)
        dx = 612 + 10 * math.sin(t * 20.0) * 0.3
        fx, fy = view.pt(dx, dy)
        from PIL import ImageDraw
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        r = max(2, 8 * view.s)
        ImageDraw.Draw(lay).ellipse((fx - r, fy - r * 1.5, fx + r, fy + r * 1.5), fill=(190, 220, 250, 235))
        img.paste(lay, (0, 0), lay)
    elif fell >= 1.0:
        hit = ease(prog(t, ev["drop0"] + 0.45, ev["drop0"] + 1.1))
        fx, fy = view.pt(612, 1394)
        A.glow_add(img, view, 612, 1394, 120, 0.20 * (1 - 0.5 * hit), (150, 196, 255))
        from PIL import ImageDraw
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        r = (10 + 26 * hit) * view.s
        ImageDraw.Draw(lay).ellipse((fx - r, fy - r * 0.5, fx + r, fy + r * 0.5),
                                    outline=(206, 228, 252, int(200 * (1 - hit))), width=max(2, int(4 * view.s)))
        img.paste(lay, (0, 0), lay)

    return finish(img, t, ctx, fog=0.30, vig=0.94)


# ---------------------------------------------------------------------------
# Shot 12 - She was Papa's mother, who died searching for him thirty years ago
# ---------------------------------------------------------------------------

def shot_12(t, ctx):
    d = ctx["dur"]
    ev = events(12, ctx)
    u = ease(t / d)
    view = A.V(lerp(80, 128, u), lerp(520, 560, u), lerp(820, 720, u))
    img = A.bg_crop("station", view)
    img = A.clock_hand(img, view, t, start_deg=310)
    img = A.warm_light(img, 0.15)

    rec = ease(prog(t, ev["rec0"], ev["rec1"]))
    grief = ease(prog(t, ev["grief0"], ev["grief0"] + 0.45))

    A.paste_munna(img, view, 505, 1600, 700, expr="scared" if t >= ev["grief0"] else "worried")
    img = A.restore_counter(img, view)

    # the woman: hollow, then her eyes fill with tears as she understands
    wcx, wfeet, wH = 302.0, 1700.0, 870.0
    wt = mix_tint((0.90, 0.94, 1.05), (1.06, 1.0, 0.93), rec)
    if rec < 0.99:
        A.paste_woman(img, view, wcx, wfeet, wH, "stand", "hollow", alpha=1.0 - rec, tint=wt)
    if rec > 0.01:
        A.paste_woman(img, view, wcx, wfeet, wH, "stand", "tears", alpha=rec, tint=wt,
                      rot=2.0 * rec)

    # Papa, crying, bowing his head more with every word
    A.paste_papa(img, view, 700, 1750, lerp(820, 788, grief), expr="cry", rot=4.0 + 5.0 * grief)

    img = bulb(img, view, t, 0.28)
    img = A.glow_add(img, view, wcx, 1120, 360, 0.30 * (1.0 - 0.65 * rec), (96, 150, 255))
    img = A.glow_add(img, view, wcx, 1110, 320, 0.26 * rec, (255, 200, 130))
    img = A.tint_cold(img, 0.16 * (1.0 - 0.75 * rec))
    img = A.warm_light(img, 0.08 * rec)
    flash = 0.12 * ease(prog(t, ev["rec0"], ev["rec0"] + 0.15)) * (1.0 - ease(prog(t, ev["rec0"] + 0.15, ev["rec0"] + 0.55)))
    return finish(img, t, ctx, flash=flash, fog=0.42, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 13 - Papa touches her feet; she smiles: "Mera beta." / next night loop
# ---------------------------------------------------------------------------

def shot_13(t, ctx):
    ev = ctx["ev"]
    d = ctx["dur"]
    cutA, t14 = ev["cutA"], ev["t14_start"]

    if t < cutA:
        # ---- Part A: the blessing, the first smile ----
        u = ease(prog(t, 0.0, cutA))
        view = A.V(lerp(58, 108, u), lerp(620, 660, u), lerp(800, 700, u))
        img = A.bg_crop("station", view)
        img = A.clock_hand(img, view, t, start_deg=250)
        img = A.warm_light(img, 0.16)

        smile = ease(prog(t, ev["smile0"] - 0.05, ev["smile0"] + 0.45))
        feet = ease(prog(t, ev["feet0"], ev["feet0"] + 0.55))
        put = ease(prog(t, ev["feet0"] + 0.45, ev["feet0"] + 0.95))

        A.paste_munna(img, view, 250, 1600, 700, expr="worried")
        img = A.restore_counter(img, view)

        wcx, wfeet, wH = 352.0, 1700.0, 880.0
        wt = mix_tint((0.90, 0.94, 1.05), (1.08, 1.0, 0.90), smile)
        wal = 1.0 - 0.18 * smile
        if smile < 0.99:
            A.paste_woman(img, view, wcx, wfeet, wH, "stand", "tears", alpha=1.0 - smile, tint=wt)
        if smile > 0.01:
            A.paste_woman(img, view, wcx, wfeet, wH, "stand", "smile", alpha=smile, tint=wt)

        # Papa bends and touches her feet
        pcx = lerp(690, 592, feet)
        pH = lerp(840, 736, feet)
        A.paste_papa(img, view, pcx, 1750, pH, expr="soft" if smile > 0.6 else "cry", rot=10.0 * feet)
        if feet > 0.0:
            sh = A.papa_pt(pcx, 1750, pH, 116, 316)
            rest = A.papa_pt(pcx, 1750, pH, 92, 600)
            hand = (lerp(rest[0], 456, feet), lerp(rest[1], 1668, feet))
            arm2(img, view, sh, hand, bend=30, sleeve_w=32, sleeve_col=A.P_KURTA, skin_w=22,
                 skin_col=A.P_SKIN, hand_r=22, angle=110, sleeve_len=0.5)

        # her hand rises and rests on his head (blessing)
        if put > 0.0:
            sh_w = A.woman_pt(wcx, wfeet, wH, 262, 322)
            rest_w = A.woman_pt(wcx, wfeet, wH, 294, 590)
            head_pt = (pcx - 8, 1750 - 0.93 * pH)
            hand_w = (lerp(rest_w[0], head_pt[0], put), lerp(rest_w[1], head_pt[1], put) - 34 * math.sin(put * math.pi))
            arm2(img, view, sh_w, hand_w, bend=-16, sleeve_w=18, sleeve_col=A.W_SKIN, skin_w=18,
                 skin_col=A.W_SKIN, hand_r=23, angle=70, sleeve_len=0.40)

        img = bulb(img, view, t, 0.28)
        img = A.glow_add(img, view, wcx, 1100, 420, 0.42 * smile, (255, 204, 132))
        img = A.glow_add(img, view, wcx, 1120, 360, 0.24 * (1.0 - smile), (96, 150, 255))
        A.motes(img, view, wcx, 1600, 150, 70, t, 22, 0.85 * max(0.15, smile), color=(255, 220, 150), rise=420)
        img = A.tint_cold(img, 0.12 * (1.0 - 0.85 * smile))
        img = A.warm_light(img, 0.10 * smile)
        fade = 0.50 * ease(prog(t, cutA - 0.24, cutA - 0.02))
        flash = 0.14 * ease(prog(t, ev["smile0"], ev["smile0"] + 0.15)) * (1.0 - ease(prog(t, ev["smile0"] + 0.15, ev["smile0"] + 0.6)))
        return finish(img, t, ctx, flash=flash, fade=fade, fog=lerp(0.42, 0.30, smile), vig=0.95)

    # ---- Part B: next night, after the last train, she comes for tea again ----
    tb = t - cutA
    ub = ease(prog(t, cutA, d))
    view = A.V(lerp(56, 100, ub), 336, lerp(900, 840, ub))
    img = A.bg_crop("station", view)
    img = A.clock_hand(img, view, t, start_deg=0)
    img = A.warm_light(img, 0.18)

    tr = prog(t, ev["train0"], ev["train0"] + 1.15)
    if 0.0 < tr < 1.0:
        tx = lerp(-1780.0, 960.0, tr)
        paste_train(img, view, tx, 650, 176, alpha=0.95)
        img = A.glow_add(img, view, tx + 1500, 740, 320, 0.20, (255, 196, 110))

    A.paste_munna(img, view, 215, 1600, 700, expr="neutral")
    A.paste_papa(img, view, 478, 1640, 780, expr="soft")
    img = A.restore_counter(img, view)

    # two glasses of tea on the counter, both steaming
    paste_cup(img, view, 390, 1312, 104)
    paste_cup(img, view, 448, 1312, 104)
    A.steam(img, view, 390, 1208, t, 130, 0.40)
    A.steam(img, view, 448, 1208, t + 0.7, 130, 0.40)

    wa = ease(prog(t, ev["woman0"], ev["woman0"] + 0.55))
    wcx, wfeet, wH = 420.0, 1700.0, 870.0
    if wa > 0.0:
        A.paste_woman(img, view, wcx + 3.0 * math.sin(t * 1.2), wfeet, wH, "stand", "smile",
                      alpha=0.96 * wa, tint=(1.05, 1.0, 0.93))
        img = A.glow_add(img, view, wcx, 1120, 420, 0.34 * wa, (255, 204, 132))
        A.motes(img, view, wcx, 1560, 130, 60, t, 18, 0.55 * wa, color=(255, 222, 156), rise=360)

    img = bulb(img, view, t, 0.30)
    fade = 0.30 * (1.0 - prog(t, cutA, cutA + 0.14)) + 0.97 * prog(t, d - 1.55, d - 0.18)
    img = A.warm_light(img, 0.06 * wa)
    return finish(img, t, ctx, fade=min(1.0, fade), fog=0.42, vig=0.95)


SCENES = {1: shot_1, 2: shot_2, 3: shot_3, 4: shot_4, 5: shot_5, 6: shot_6, 7: shot_7,
          8: shot_8, 9: shot_9, 10: shot_10, 11: shot_11, 12: shot_12, 13: shot_13}


def render_frame(no: int, t: float, ctx: dict):
    return SCENES[no](t, ctx)
