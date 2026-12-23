"""The 14 locked shots of "दादी का गलत पता" (Dadi's wrong address).

Each shot is drawn frame by frame (30 fps) from the locked art in dadi_art.py.
The timeline is driven by the verified per-line voice audio.
"""
import math

from PIL import Image, ImageDraw, ImageFilter

from . import dadi_art as A
from .dadi_art import ease, prog, lerp, View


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


def arm2(frame, view, p0, p1, bend, sleeve_w, sleeve_col, skin_w, skin_col, hand_r,
         fingers=True, angle=0.0, sleeve_len=0.42):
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


def mix_tint(a, b, k):
    return tuple(lerp(a[i], b[i], k) for i in range(3))


def diya(frame, view, wx, wy, t, w=90.0, amount=1.0, color=(255, 176, 86), flick=0.0):
    """Paste a clay diya standing on a world point, with a warm flickering glow."""
    h = w * 130.0 / 130.0
    A.paste_rect_sprite(frame, A.diya_sprite(), view, wx - w / 2.0, wy - h, w, h,
                        alpha=min(1.0, 0.4 + amount))
    fl = amount * (0.86 + 0.10 * math.sin(t * 11.0 + flick) + 0.05 * math.sin(t * 27.0 + flick * 2.0))
    frame = A.glow_add(frame, view, wx, wy - h * 0.62, 330, 0.42 * fl, color)
    frame = A.glow_add(frame, view, wx, wy - h * 0.62, 110, 1.05 * fl, (255, 224, 168))
    return frame


def frost_pool(frame, view, t, amount=0.5):
    """Thin cold light + fog leaking under the gate."""
    if amount <= 0.01:
        return frame
    fx, fy = view.pt(200.0, 1478.0)
    fx1, _ = view.pt(880.0, 1478.0)
    lay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    h = max(2, int(14 * view.s))
    a = int(150 * amount * (0.8 + 0.2 * math.sin(t * 6.0)))
    d.rectangle((fx, fy - h / 2, fx1, fy + h / 2), fill=(150, 196, 255, a))
    lay = lay.filter(ImageFilter.GaussianBlur(5))
    frame.paste(lay, (0, 0), lay)
    frame = A.glow_add(frame, view, 540, 1470, 420, 0.24 * amount, (110, 160, 255))
    return frame


def knock_fx(frame, view, t, times, wx=650.0, wy=1180.0):
    """Rings + dust puffs on the gate for each knock time."""
    lay = None
    for tk in times:
        age = t - tk
        if age < 0.0 or age > 0.55:
            continue
        if lay is None:
            lay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        u = age / 0.55
        cx, cy = view.pt(wx, wy)
        rr = (26 + 130 * u) * view.s
        a = int(210 * (1.0 - u))
        wdt = max(2, int(7 * view.s * (1.0 - 0.5 * u)))
        d.ellipse((cx - rr, cy - rr * 0.85, cx + rr, cy + rr * 0.85), outline=(226, 232, 246, a), width=wdt)
        for k in range(8):
            ang = k * math.pi / 4.0 + 0.25
            r0 = (48 + 110 * u) * view.s
            r1 = r0 + 34 * view.s * (1.0 - u)
            d.line([(cx + math.cos(ang) * r0, cy + math.sin(ang) * r0),
                    (cx + math.cos(ang) * r1, cy + math.sin(ang) * r1)],
                   fill=(226, 232, 246, int(a * 0.8)), width=max(2, int(6 * view.s)))
        # dust puffs falling from the lintel
        for k in range(5):
            px = cx + (k - 2) * 46 * view.s + 14 * math.sin(k * 1.7 + age * 6)
            py = view.pt(wx, 500.0)[1] + (60 + 150 * age + k * 14) * view.s
            pr = (7 + 5 * ((k * 0.37) % 1.0)) * view.s
            d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(196, 184, 164, int(120 * (1.0 - u))))
    if lay is not None:
        lay = lay.filter(ImageFilter.GaussianBlur(1.2))
        frame.paste(lay, (0, 0), lay)
    return frame


# ---------------------------------------------------------------------------
# Shot events (shared by animation + sound design)
# ---------------------------------------------------------------------------

def events(no: int, ctx: dict) -> dict:
    d = float(ctx["dur"])
    if no == 1:
        return {"whisper0": wtime(ctx, "कान", d * 0.30) - 0.10, "pata0": wtime(ctx, "पता", d * 0.55) - 0.05,
                "rule0": wtime(ctx, "दस्तूर", d * 0.80) - 0.05}
    if no == 2:
        o0 = wtime(ctx, "औरत", d * 0.40) - 0.10
        return {"woman0": o0, "say0": wtime(ctx, "कान", d * 0.62) - 0.05,
                "pata0": wtime(ctx, "पता", d * 0.86) - 0.05}
    if no == 3:
        return {"walk0": 0.18, "home0": wtime(ctx, "घर", d * 0.42) - 0.15,
                "back0": wtime(ctx, "लौटकर", d * 0.72) - 0.10}
    if no == 4:
        return {"son0": wtime(ctx, "बेटे", d * 0.45) - 0.10, "dead0": wtime(ctx, "मौत", d * 0.72) - 0.10}
    if no == 5:
        return {"say0": wtime(ctx, "यमुना", d * 0.52) - 0.10, "tree0": wtime(ctx, "नीम", d * 0.72) - 0.10}
    if no == 6:
        return {"hear0": wtime(ctx, "सुन", d * 0.36) - 0.10, "cant0": wtime(ctx, "नहीं", d * 0.78) - 0.10}
    if no == 7:
        l0 = wtime(ctx, "कान", d * 0.56) - 0.42
        return {"lean0": l0, "lean1": l0 + 0.5, "say0": wtime(ctx, "सही", d * 0.80) - 0.05,
                "pata0": wtime(ctx, "पता", d * 0.92) - 0.05}
    if no == 8:
        k0 = wtime(ctx, "दस्तक", d * 0.74) - 0.05
        return {"fog0": wtime(ctx, "दरवाज़े", d * 0.55) - 0.30, "kn0": k0,
                "knocks": [k0, k0 + 0.36, k0 + 0.70]}
    if no == 9:
        v0 = wtime(ctx, "बाहर", d * 0.12) + 0.15
        c0 = wtime(ctx, "बेटा", d * 0.48) - 0.05
        k0 = wtime(ctx, "गेट", d * 0.82) - 0.05
        return {"voice0": v0, "call0": c0, "open0": k0, "knocks": [k0, k0 + 0.34]}
    if no == 10:
        a0 = wtime(ctx, "कान", d * 0.38) - 0.10
        p0 = wtime(ctx, "किसने", d * 0.78) - 0.10
        return {"ask0": a0, "point0": p0, "point1": p0 + 0.45}
    if no == 11:
        w0 = wtime(ctx, "किसने", d * 0.22) - 0.05
        g0 = wtime(ctx, "गेट", d * 0.66) - 0.06
        return {"who0": w0, "hand0": g0 - 0.30, "open0": g0, "open1": g0 + 0.62}
    if no == 12:
        c0 = wtime(ctx, "पचपन", d * 0.36) - 0.35
        return {"crowd0": c0, "crowd1": c0 + 1.15, "all0": wtime(ctx, "सारे", d * 0.82) - 0.10}
    if no == 13:
        a0 = wtime(ctx, "हमें", d * 0.42) - 0.10
        return {"ask0": a0, "point0": a0 + 0.25, "point1": a0 + 0.80,
                "why0": wtime(ctx, "क्यों", d * 0.76) - 0.05}
    if no == 14:
        return ctx["ev"]
    return {}


# ---------------------------------------------------------------------------
# Shot 1 - Hook: Dadi whispers the wrong address in every corpse's ear
# ---------------------------------------------------------------------------

def shot_1(t, ctx):
    d = ctx["dur"]
    ev = events(1, ctx)
    u = ease(t / d)
    view = A.V(lerp(20, 50, u), lerp(140, 200, u), lerp(1000, 910, u))
    img = A.bg_crop("ghatc", view)
    img = A.warm_light(img, 0.06)
    img = A.glow_add(img, view, 838, 110, 420, 0.16, (160, 180, 230))

    # the covered body on the bamboo bier, laid out on the steps
    A.paste_bier(img, view, 520, 1226, 900)
    A.paste_corpse(img, view, 520, 1206, 880)

    # Dadi sits at the head end, leaning in, hand cupped at his ear
    talk = 0.5 + 0.5 * math.sin(t * 14.0)
    A.paste_dadi_kneel(img, view, 1030, 1636 + 3 * talk, 700, "whisper", flip=True, tint=(0.93, 0.91, 0.98))

    img = diya(img, view, 96, 1400, t, 110, 1.0, flick=0.4)
    img = A.glow_add(img, view, 800, 1180, 300, 0.10 + 0.06 * talk, (96, 150, 255))
    img = A.glow_add(img, view, 700, 1480, 360, 0.16, (96, 150, 255))
    img = A.tint_cold(img, 0.10)
    fade = 0.36 * (1.0 - prog(t, 0.0, 0.16))
    flash = 0.07 * (1.0 - prog(t, ev["pata0"], ev["pata0"] + 0.35)) * prog(t, ev["pata0"], ev["pata0"] + 0.08)
    return finish(img, t, ctx, flash=flash, fade=fade, fog=0.44, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 2 - Whoever dies, the oldest woman tells him some other address
# ---------------------------------------------------------------------------

def shot_2(t, ctx):
    d = ctx["dur"]
    ev = events(2, ctx)
    u = ease(t / d)
    view = A.V(lerp(0, 26, u), lerp(0, 16, u), lerp(1080, 1002, u))
    img = A.bg_crop("ghat", view)
    img = A.warm_light(img, 0.08)
    img = A.glow_add(img, view, 250, 168, 420, 0.14, (160, 180, 230))

    # a villager stands far off in the dark with a lantern, head bowed
    A.paste_sprite(img, A.ghost_sprite(2, "flat"), view, 92, 1790, 580, alpha=0.95, tint=(0.22, 0.24, 0.32))
    sway = math.sin(t * 2.2) * 10.0
    lx, ly = 246 + sway, 1372
    A.paste_limb(img, view, (238 + sway * 0.3, 1400), (lx, ly), 14, (26, 22, 22), ow_world=0)
    A.paste_rect_sprite(img, A.diya_sprite(), view, lx - 30, ly - 66 + 8, 60, 60)
    img = A.glow_add(img, view, lx, ly - 22, 300, 0.44, (255, 180, 92))
    img = A.glow_add(img, view, lx, ly - 22, 110, 0.90, (255, 224, 168))

    # the bier and Dadi whispering at the head
    A.paste_bier(img, view, 410, 1716, 760)
    A.paste_corpse(img, view, 410, 1700, 740)
    A.paste_dadi_kneel(img, view, 846, 2030, 620, "whisper", flip=True)

    img = diya(img, view, 70, 1836, t, 84, 0.85, flick=1.1)
    img = A.tint_cold(img, 0.06)
    bend = ease(prog(t, ev["say0"], ev["say0"] + 0.5))
    img = A.glow_add(img, view, 690, 1500, 260, 0.10 + 0.10 * bend, (96, 150, 255))
    return finish(img, t, ctx, fog=0.40, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 3 - So the dead cannot find the way home ... or come back
# ---------------------------------------------------------------------------

def shot_3(t, ctx):
    d = ctx["dur"]
    ev = events(3, ctx)
    u = ease(t / d)
    view = A.V(lerp(0, 30, u), 0.0, lerp(1080, 1024, u))
    img = A.bg_crop("lane", view)
    img = A.warm_light(img, 0.06)

    # warm light spilling out of his own home (left hut)
    img = A.glow_add(img, view, 270, 1080, 380, 0.34, (255, 176, 88))
    img = A.glow_add(img, view, 270, 1090, 150, 0.60, (255, 214, 150))

    # his ghost walks away from the lit door and gets lost in the lane
    uw = prog(t, ev["walk0"], d - 0.15)
    gx = lerp(340, 470, uw) + 16 * math.sin(t * 5.2) * (1.0 - uw * 0.6)
    gy = lerp(1730, 1030, uw)
    gh = lerp(640, 250, uw)
    ga = 0.66 * (1.0 - 0.75 * prog(uw, 0.72, 1.0))
    A.paste_sprite(img, A.ghost_sprite(0, "flat"), view, gx, gy, gh, alpha=ga,
                   tint=(0.94, 0.99, 1.10), flip=uw > 0.55)
    img = A.glow_add(img, view, gx, gy - gh * 0.62, gh * 0.55, 0.18 * ga, (110, 160, 255))

    # cold fog creeping after him
    drift = (t * 0.10) % 1.0
    img = A.glow_add(img, view, 540 + 40 * math.sin(drift * 6.28), 1040, 520, 0.16, (90, 110, 150))
    img = A.tint_cold(img, 0.12)
    return finish(img, t, ctx, fog=0.48, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 4 - One day Dadi's elder son, Tauji, died
# ---------------------------------------------------------------------------

def shot_4(t, ctx):
    d = ctx["dur"]
    ev = events(4, ctx)
    u = ease(t / d)
    view = A.V(lerp(20, 46, u), lerp(186, 214, u), lerp(1010, 952, u))
    img = A.bg_crop("courtyard", view)
    img = A.warm_light(img, 0.10)

    dead = ease(prog(t, ev["dead0"], ev["dead0"] + 0.45))

    # Dadi stands at the feet of the body; the boy keeps to the wall
    A.paste_dadi(img, view, 138, 1470, 800, "stand", "sad" if dead > 0.4 else "calm", rot=2.0 * dead)
    A.paste_bier(img, view, 412, 1356, 680)
    A.paste_corpse(img, view, 412, 1340, 650)
    A.paste_boy(img, view, 884, 1510, 580, "scared" if dead > 0.5 else "worried")

    img = A.glow_add(img, view, 536, 900, 240, 0.34, (255, 178, 90))
    img = diya(img, view, 748, 1436, t, 96, 1.0, flick=0.7)
    img = A.tint_cold(img, 0.16 * dead)
    flash = 0.08 * ease(prog(t, ev["dead0"], ev["dead0"] + 0.10)) * (1.0 - ease(prog(t, ev["dead0"] + 0.10, ev["dead0"] + 0.5)))
    return finish(img, t, ctx, flash=flash, fog=0.40 + 0.10 * dead, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 5 - At the rite Dadi whispers: "Behind the Yamuna, under the neem tree"
# ---------------------------------------------------------------------------

def shot_5(t, ctx):
    d = ctx["dur"]
    ev = events(5, ctx)
    u = ease(t / d)
    view = A.V(lerp(62, 80, u), 620.0, lerp(716, 684, u))
    img = A.bg_crop("courtyard", view)
    img = A.warm_light(img, 0.08)
    img = A.glow_add(img, view, 536, 912, 220, 0.36, (255, 178, 90))

    # the covered body, head at the right
    A.paste_bier(img, view, 430, 1352, 760)
    A.paste_corpse(img, view, 430, 1336, 700)

    # Dadi's face close, leaning in to his ear
    talk = 0.5 + 0.5 * math.sin(t * 13.0)
    dx = lerp(178, 206, ease(prog(t, ev["say0"], ev["say0"] + 0.6)))
    A.paste_rect_sprite(img, A.dadi_sprite("close", "whisper"), view, dx, 878 + 3 * talk * 0.4,
                        470, 470 * 560.0 / 520.0, angle=-9.0)

    # her cupped hand at his ear
    A.paste_limb(img, view, (330, 1356), (560, 1333), 30, A.D_SAREE, ow_world=6)
    A.paste_limb(img, view, (560, 1333), (614, 1318), 22, A.D_SKIN, ow_world=6)
    A.paste_hand(img, view, (630, 1320), 28, fill=A.D_SKIN, fingers=True, angle=40)

    img = diya(img, view, 140, 1470, t, 84, 0.9, flick=0.3)
    coldp = ease(prog(t, ev["tree0"], ev["tree0"] + 0.5))
    img = A.glow_add(img, view, 690, 1400, 300, 0.10 + 0.14 * coldp, (96, 150, 255))
    img = A.tint_cold(img, 0.08 + 0.10 * coldp)
    flash = 0.07 * ease(prog(t, ev["tree0"], ev["tree0"] + 0.1)) * (1.0 - ease(prog(t, ev["tree0"] + 0.1, ev["tree0"] + 0.45)))
    return finish(img, t, ctx, flash=flash, fog=0.44, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 6 - "I stood behind the door and heard everything. I could not stop myself."
# ---------------------------------------------------------------------------

def shot_6(t, ctx):
    d = ctx["dur"]
    ev = events(6, ctx)
    u = ease(t / d)
    view = A.V(lerp(110, 128, u), 880.0, lerp(568, 540, u))
    img = A.bg_crop("courtyard", view)
    img = A.warm_light(img, 0.12)
    img = A.glow_add(img, view, 536, 912, 240, 0.30, (255, 178, 90))

    cant = ease(prog(t, ev["cant0"], ev["cant0"] + 0.25))
    expr = "scared" if cant > 0.5 else "worried"
    bx = 352.0 + 3.0 * math.sin(t * 24.0) * cant
    A.paste_boy(img, view, bx, 1796, 760, expr)
    # the wooden door hides the left side of him: he peeks from behind it
    img = A.restore_rect(img, "courtyard", view, 30, 820, 296, 1250)
    img = A.glow_add(img, view, 400, 1200, 260, 0.12 * cant, (96, 150, 255))
    img = A.tint_cold(img, 0.10 * cant)
    flash = 0.06 * cant * (1.0 - ease(prog(t, ev["cant0"] + 0.2, ev["cant0"] + 0.6)))
    return finish(img, t, ctx, flash=flash, fog=0.42, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 7 - That night the boy whispers his HOME address into Tauji's ear
# ---------------------------------------------------------------------------

def shot_7(t, ctx):
    d = ctx["dur"]
    ev = events(7, ctx)
    u = ease(t / d)
    view = A.V(lerp(26, 96, u), lerp(112, 186, u), lerp(1010, 900, u))
    img = A.bg_crop("ghatc", view)
    img = A.warm_light(img, 0.08)
    img = A.glow_add(img, view, 838, 110, 420, 0.16, (160, 180, 230))

    A.paste_bier(img, view, 470, 1218, 900)
    A.paste_corpse(img, view, 470, 1200, 860)
    img = diya(img, view, 90, 1372, t, 104, 0.95, flick=0.9)

    lean = ease(prog(t, ev["lean0"], ev["lean1"]))
    bx = lerp(996, 876, lean)
    feet = 1700.0
    bh = 720.0
    A.paste_boy(img, view, bx, feet, bh, "whisper" if lean > 0.25 else "worried", rot=lerp(0.0, -15.0, lean))
    # his hand cupped at Tauji's ear
    sh = (bx - 66, feet - 336)
    hand = (lerp(bx - 110, 690, lean), lerp(feet - 320, 1232, lean) - 22 * math.sin(lean * math.pi))
    A.paste_limb(img, view, sh, hand, 26, A.B_KURTA, ow_world=6)
    A.paste_hand(img, view, hand, 24, fill=A.B_SKIN, fingers=True, angle=150)

    warm = ease(prog(t, ev["say0"], ev["say0"] + 0.4))
    img = A.glow_add(img, view, 720, 1190, 260, 0.12 + 0.24 * warm, (255, 190, 110))
    img = A.glow_add(img, view, 560, 1500, 420, 0.14, (96, 150, 255))
    img = A.tint_cold(img, 0.10 - 0.05 * warm)
    flash = 0.08 * ease(prog(t, ev["pata0"], ev["pata0"] + 0.1)) * (1.0 - ease(prog(t, ev["pata0"] + 0.1, ev["pata0"] + 0.45)))
    return finish(img, t, ctx, flash=flash, fog=0.42, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 8 - That same night, after midnight, a knock on the door
# ---------------------------------------------------------------------------

def shot_8(t, ctx):
    d = ctx["dur"]
    ev = events(8, ctx)
    u = ease(t / d)
    view = A.V(lerp(116, 134, u), 424.0, lerp(792, 744, u))
    img = A.bg_crop("gate", view)
    img = A.warm_light(img, 0.04)
    img = A.glow_add(img, view, A.GATE_LAMP[0], A.GATE_LAMP[1] + 60, 320, 0.34 * (0.85 + 0.15 * math.sin(t * 9.0)), (255, 176, 86))

    fogamt = ease(prog(t, ev["fog0"], ev["fog0"] + 0.6))
    img = frost_pool(img, view, t, fogamt * 0.9)

    # the heavy gate shakes on every knock
    shake = 0.0
    for tk in ev["knocks"]:
        age = t - tk
        if 0 <= age < 0.22:
            shake = max(shake, 8.0 * (1.0 - age / 0.22) * math.sin(age * 70.0))
    A.paste_gate(img, view)
    if abs(shake) > 0.2:
        img = A.restore_rect(img, "gate", view, 160, 420, 940, 1560) if False else img
    img = knock_fx(img, view, t, ev["knocks"], 672.0, 1150.0)

    img = A.tint_cold(img, 0.05 + 0.14 * fogamt)
    flash = 0.06 * (1.0 - prog(t, ev["knocks"][0], ev["knocks"][0] + 0.3)) * prog(t, ev["knocks"][0], ev["knocks"][0] + 0.06)
    return finish(img, t, ctx, flash=flash, fog=0.44 + 0.08 * fogamt, vig=0.94)


# ---------------------------------------------------------------------------
# Shot 9 - Tauji's voice from outside: "Beta, it's me... open the gate."
# ---------------------------------------------------------------------------

def shot_9(t, ctx):
    d = ctx["dur"]
    ev = events(9, ctx)
    u = ease(t / d)
    view = A.V(lerp(150, 168, u), 432.0, lerp(724, 690, u))
    img = A.bg_crop("gate", view)
    img = A.warm_light(img, 0.03)
    img = A.glow_add(img, view, A.GATE_LAMP[0], A.GATE_LAMP[1] + 60, 300, 0.26 * (0.8 + 0.2 * math.sin(t * 8.0)), (255, 176, 86))

    fogamt = 0.75 + 0.25 * ease(prog(t, ev["open0"], ev["open0"] + 0.4))
    img = frost_pool(img, view, t, fogamt * 0.95)

    # the closed gate, then Tauji seen through it like a shadow on the wood
    A.paste_gate(img, view)
    talk = 0.5 + 0.5 * math.sin(t * 15.0)
    appear = ease(prog(t, ev["voice0"], ev["voice0"] + 0.5))
    lit = ease(prog(t, ev["open0"] - 0.15, ev["open0"] + 0.25))
    ga = (0.30 + 0.10 * talk) * appear + 0.22 * lit
    if appear > 0.01:
        A.paste_tauji(img, view, 540 + 3.0 * math.sin(t * 2.0), 1452, 760 + 6 * talk, "call",
                      alpha=min(0.85, ga), tint=(0.74, 0.88, 1.16), glow=0.35 + 0.3 * lit)
        img = A.glow_add(img, view, 540, 1120, 420, 0.16 + 0.20 * lit, (110, 160, 255))
    img = knock_fx(img, view, t, ev["knocks"], 672.0, 1150.0)

    img = A.tint_cold(img, 0.10 + 0.14 * lit)
    flash = 0.10 * ease(prog(t, ev["open0"], ev["open0"] + 0.08)) * (1.0 - ease(prog(t, ev["open0"] + 0.08, ev["open0"] + 0.4)))
    return finish(img, t, ctx, flash=flash, fog=0.48 + 0.08 * lit, vig=0.94)


# ---------------------------------------------------------------------------
# Shot 10 - Tauji asks: "Who told my ear the right address?"
# ---------------------------------------------------------------------------

def shot_10(t, ctx):
    d = ctx["dur"]
    ev = events(10, ctx)
    u = ease(t / d)
    view = A.V(lerp(168, 182, u), 440.0, lerp(692, 660, u))
    img = A.bg_crop("gate", view)
    img = A.warm_light(img, 0.03)
    img = A.glow_add(img, view, A.GATE_LAMP[0], A.GATE_LAMP[1] + 60, 280, 0.22 * (0.8 + 0.2 * math.sin(t * 8.0)), (255, 176, 86))
    img = frost_pool(img, view, t, 1.0)

    A.paste_gate(img, view)
    talk = 0.5 + 0.5 * math.sin(t * 15.0)
    ask = ease(prog(t, ev["ask0"], ev["ask0"] + 0.3))
    expr = "ask" if ask > 0.4 or (t > ev["point0"]) else "call"
    A.paste_tauji(img, view, 540 + 4.0 * math.sin(t * 1.8), 1452, 770 + 7 * talk, expr,
                  alpha=0.60 + 0.14 * ask, tint=(0.76, 0.90, 1.14), glow=0.55)
    # he lifts an arm and points straight at the house
    pt = ease(prog(t, ev["point0"], ev["point1"]))
    if pt > 0.0:
        sh = A.tauji_pt(540, 1452, 770, 288, 330)
        rest = A.tauji_pt(540, 1452, 770, 330, 650)
        hand = (lerp(rest[0], 620, pt), lerp(rest[1], 852, pt) - 26 * math.sin(pt * math.pi))
        arm2(img, view, sh, hand, bend=-26, sleeve_w=38, sleeve_col=A.T_KURTA, skin_w=26,
             skin_col=A.T_SKIN, hand_r=32, angle=90, sleeve_len=0.42)

    img = A.glow_add(img, view, 540, 1100, 460, 0.24 + 0.10 * pt, (110, 160, 255))
    img = A.tint_cold(img, 0.24)
    flash = 0.10 * ease(prog(t, ev["point0"], ev["point0"] + 0.08)) * (1.0 - ease(prog(t, ev["point0"] + 0.08, ev["point0"] + 0.4)))
    return finish(img, t, ctx, flash=flash, fog=0.50, vig=0.94)


# ---------------------------------------------------------------------------
# Shot 11 - Dadi: "Who?" ... and the boy opens the gate
# ---------------------------------------------------------------------------

def shot_11(t, ctx):
    d = ctx["dur"]
    ev = events(11, ctx)
    u = ease(t / d)
    view = A.V(lerp(36, 56, u), 332.0, lerp(892, 852, u))
    img = A.bg_crop("gate", view)
    img = A.warm_light(img, 0.04)
    img = A.glow_add(img, view, A.GATE_LAMP[0], A.GATE_LAMP[1] + 60, 300, 0.24 * (0.8 + 0.2 * math.sin(t * 8.0)), (255, 176, 86))

    op = ease(prog(t, ev["open0"], ev["open1"]))
    fogamt = 0.7 + 0.3 * op
    img = frost_pool(img, view, t, 1.0)
    # cold night light pours in as the gate opens
    spill = ease(prog(t, ev["open0"], ev["open0"] + 0.25))
    if spill > 0.01:
        img = A.glow_add(img, view, 540, 1080, 560, 0.52 * spill, (110, 160, 255))
        img = A.glow_add(img, view, 540, 1000, 260, 0.40 * spill, (170, 206, 255))
    # Tauji stands in the doorway behind the leaves
    if op > 0.03:
        ta = ease(prog(op, 0.15, 0.85))
        A.paste_tauji(img, view, 540, 1498, 790, "call", alpha=ta, tint=(0.78, 0.92, 1.14), glow=0.55)
    A.paste_gate(img, view, openness=op)

    # Dadi in the foreground (left), the boy at the right reaching for the latch
    who = ease(prog(t, ev["who0"], ev["who0"] + 0.16)) * (1.0 - ease(prog(t, ev["who0"] + 0.42, ev["who0"] + 0.62)))
    A.paste_dadi(img, view, 196, 1856, 900, "stand", "whisper" if who > 0.35 else "calm")
    A.paste_boy(img, view, 900, 1850, 640, "scared")
    reach = ease(prog(t, ev["hand0"], ev["hand0"] + 0.32))
    sh = A.boy_pt(900, 1850, 640, 98, 292)
    hand = (lerp(852, 652, reach), lerp(1516, 1012, reach))
    arm2(img, view, sh, hand, bend=-30, sleeve_w=30, sleeve_col=A.B_KURTA, skin_w=22,
         skin_col=A.B_SKIN, hand_r=25, angle=95, sleeve_len=0.4)

    img = A.tint_cold(img, 0.08 + 0.18 * op)
    flash = 0.12 * ease(prog(t, ev["open0"] + 0.2, ev["open0"] + 0.3)) * (1.0 - ease(prog(t, ev["open0"] + 0.3, ev["open0"] + 0.8)))
    return finish(img, t, ctx, flash=flash, fog=0.46 + 0.08 * op, vig=0.94)


# ---------------------------------------------------------------------------
# Shot 12 - Behind Tauji stand all the people who died in fifty-five years
# ---------------------------------------------------------------------------

ROW_FAR = [(300, 1), (392, 0), (484, 2), (576, 0), (668, 1), (756, 2), (828, 0)]
ROW_MID = [(268, 0), (356, 1), (448, 0), (634, 2), (722, 1), (806, 0)]
ROW_NEAR = [(246, 2), (330, 0), (752, 1), (836, 0)]


def shot_12(t, ctx):
    d = ctx["dur"]
    ev = events(12, ctx)
    u = ease(t / d)
    view = A.V(lerp(70, 88, u), 284.0, lerp(924, 872, u))
    img = A.bg_crop("gate", view)
    img = A.warm_light(img, 0.03)
    img = A.glow_add(img, view, A.GATE_LAMP[0], A.GATE_LAMP[1] + 60, 300, 0.20 * (0.8 + 0.2 * math.sin(t * 8.0)), (255, 176, 86))
    img = A.glow_add(img, view, 540, 1080, 620, 0.44, (110, 160, 255))

    n_all = len(ROW_FAR) + len(ROW_MID) + len(ROW_NEAR)
    idx = 0
    for row, (gy, gh) in ((ROW_FAR, (1272, 430)), (ROW_MID, (1368, 510)), (ROW_NEAR, (1470, 590))):
        for gx, var in row:
            gt = ev["crowd0"] + (ev["crowd1"] - ev["crowd0"]) * (idx / max(1, n_all - 1))
            ga = ease(prog(t, gt, gt + 0.26))
            if ga > 0.01:
                sway = 4.0 * math.sin(t * 1.3 + idx * 1.7)
                A.paste_ghost(img, view, gx + sway, gy, gh, variant=var, mood="ask", alpha=0.94 * ga,
                              tint=(0.82, 0.90, 1.04) if var != 2 else (0.90, 0.92, 1.0))
                img = A.glow_add(img, view, gx, gy - gh * 0.80, gh * 0.30, 0.10 * ga, (120, 170, 255))
            idx += 1

    # Tauji in front of them, at the threshold
    A.paste_tauji(img, view, 540, 1512, 760, "ask", alpha=1.0, tint=(0.80, 0.92, 1.12), glow=0.55)
    A.paste_gate(img, view, openness=1.0)

    img = A.tint_cold(img, 0.24)
    flash = 0.14 * ease(prog(t, ev["crowd0"], ev["crowd0"] + 0.1)) * (1.0 - ease(prog(t, ev["crowd0"] + 0.1, ev["crowd0"] + 0.5)))
    return finish(img, t, ctx, flash=flash, fog=0.46, vig=0.94)


# ---------------------------------------------------------------------------
# Shot 13 - They all ask Dadi: "Why did you tell us the wrong address?"
# ---------------------------------------------------------------------------

def shot_13(t, ctx):
    d = ctx["dur"]
    ev = events(13, ctx)
    u = ease(t / d)
    view = A.V(lerp(26, 50, u), lerp(130, 150, u), lerp(1000, 960, u))
    img = A.bg_crop("courtyard", view)
    img = A.warm_light(img, 0.04)
    img = A.glow_add(img, view, 540, 1050, 620, 0.36, (110, 160, 255))

    back = [(92, 0), (190, 1), (288, 2), (716, 0), (812, 1), (904, 0), (1000, 2)]
    near = [(122, 1), (868, 0), (984, 2)]
    for gx, var in back:
        A.paste_ghost(img, view, gx + 4.0 * math.sin(t * 1.4 + gx), 1352, 520, variant=var, mood="ask",
                      alpha=0.94, tint=(0.82, 0.90, 1.04))
    for gx, var in near:
        A.paste_ghost(img, view, gx + 4.0 * math.sin(t * 1.1 + gx), 1476, 580, variant=var, mood="ask",
                      alpha=0.96, tint=(0.84, 0.92, 1.06))

    # Tauji at the right, pointing at her
    pt = ease(prog(t, ev["point0"], ev["point1"]))
    A.paste_tauji(img, view, 790, 1546, 770, "ask", tint=(0.82, 0.94, 1.12), glow=0.30)
    sh = A.tauji_pt(790, 1546, 770, 116, 330)
    rest = A.tauji_pt(790, 1546, 770, 92, 650)
    hand = (lerp(rest[0], 626, pt), lerp(rest[1], 1262, pt) - 24 * math.sin(pt * math.pi))
    arm2(img, view, sh, hand, bend=-30, sleeve_w=38, sleeve_col=A.T_KURTA, skin_w=26,
         skin_col=A.T_SKIN, hand_r=32, angle=160, sleeve_len=0.45)

    # Dadi in the middle, small and shaken
    shake_x = 2.5 * math.sin(t * 31.0)
    A.paste_dadi(img, view, 462 + shake_x, 1790, 990, "stand", "shock", rot=1.5 * math.sin(t * 2.0))

    # pale hands reaching in from the front corners
    A.paste_limb(img, view, (-20, 1930), (150, 1620), 30, A.G_PALE, ow_world=7)
    A.paste_limb(img, view, (150, 1620), (272, 1500), 24, A.G_PALE, ow_world=7)
    A.paste_hand(img, view, (280, 1492), 36, fill=A.G_PALE, fingers=True, angle=30)
    A.paste_limb(img, view, (1100, 1930), (980, 1640), 30, A.G_PALE, ow_world=7)
    A.paste_limb(img, view, (980, 1640), (886, 1520), 24, A.G_PALE, ow_world=7)
    A.paste_hand(img, view, (878, 1512), 36, fill=A.G_PALE, fingers=True, angle=150)

    img = A.tint_cold(img, 0.24)
    img = A.glow_add(img, view, 462, 1470, 300, 0.16 * ease(prog(t, ev["ask0"], ev["ask0"] + 0.4)), (255, 200, 140))
    return finish(img, t, ctx, fog=0.46, vig=0.94)


# ---------------------------------------------------------------------------
# Shot 14 - Dadi's answer + the evil smile: "Behind the Yamuna, under the neem
# tree ... my own body is buried there."
# ---------------------------------------------------------------------------

def _grave_mound(img, view, t):
    """Dadi's own grave under the neem tree: fresh earth, white odhni, her stick, a diya."""
    mx, my = 840.0, 1580.0
    fx, fy = view.pt(mx, my)
    s = view.s
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse((fx - 218 * s, fy - 84 * s, fx + 218 * s, fy + 64 * s), fill=(58, 46, 38, 255),
              outline=(14, 12, 12, 255), width=max(2, int(8 * s)))
    d.ellipse((fx - 176 * s, fy - 70 * s, fx + 56 * s, fy - 10 * s), fill=(80, 64, 50, 255))
    d.ellipse((fx - 70 * s, fy + 4 * s, fx + 150 * s, fy + 42 * s), fill=(46, 36, 30, 255))
    for k in range(7):
        px = fx + (-140 + k * 46) * s
        py = fy + (24 + (k % 3) * 12) * s
        d.ellipse((px - 10 * s, py - 6 * s, px + 10 * s, py + 6 * s), fill=(88, 70, 54, 255))
    lay = lay.filter(ImageFilter.GaussianBlur(0.8))
    img.paste(lay, (0, 0), lay)
    # her white odhni half buried in the mound + her stick planted beside it
    A.paste_rect_sprite(img, A.dadi_sprite("close", "calm").crop((40, 30, 480, 520)), view, 762, 1452, 230, 208, angle=12)
    A.paste_limb(img, view, (962, 1590), (1000, 1310), 18, A.D_STICK, ow_world=7)
    A.paste_limb(img, view, (1000, 1310), (1012, 1236), 30, A.D_STICK, ow_world=6)
    img = diya(img, view, 676, 1592, t, 84, 0.95, flick=0.5)
    return img


def shot_14(t, ctx):
    ev = ctx["ev"]
    d = ctx["dur"]
    cut1, cut2, smile0 = ev["cut1"], ev["cut2"], ev["smile0"]

    # ---- A1: Dadi's face, close: "Dadi smiled - because I was afraid of that place." ----
    if t < cut1:
        u = ease(prog(t, 0.0, cut1))
        view = A.V(180, 569, lerp(780, 742, u))
        img = A.bg_crop("courtyard", view)
        img = A.warm_light(img, 0.05)
        img = A.glow_add(img, view, 540, 900, 420, 0.20, (110, 160, 255))
        talk = 0.5 + 0.5 * math.sin(t * 13.0)
        mood = "sad" if t > ev["lead"] * 1.2 else "calm"
        A.paste_rect_sprite(img, A.dadi_sprite("close", mood), view, 148, 946 + 3 * talk, 824, 824 * 560.0 / 520.0)
        img = A.glow_add(img, view, 560, 1330, 360, 0.16, (96, 150, 255))
        img = A.tint_cold(img, 0.16)
        return finish(img, t, ctx, fog=0.44, vig=0.94)

    # ---- A2: flashback - her real grave under the neem tree behind the Yamuna ----
    if t < cut2:
        u = ease(prog(t, cut1, cut2))
        view = A.V(lerp(566, 552, u), 760.0, lerp(520, 528, u))
        img = A.bg_crop("ghatc", view)
        img = A.warm_light(img, 0.04)
        img = A.glow_add(img, view, 838, 110, 520, 0.16, (150, 176, 230))
        img = A.glow_add(img, view, 860, 1000, 640, 0.36, (110, 160, 255))
        # the dead stand around her real grave, looking down at it
        A.paste_ghost(img, view, 606, 1560, 560, variant=1, mood="flat", alpha=0.94, tint=(0.86, 0.94, 1.08))
        A.paste_ghost(img, view, 706, 1530, 520, variant=0, mood="flat", alpha=0.94, tint=(0.86, 0.94, 1.08))
        A.paste_ghost(img, view, 1010, 1570, 580, variant=2, mood="flat", alpha=0.94, tint=(0.90, 0.94, 1.04))
        img = _grave_mound(img, view, t)
        img = A.glow_add(img, view, 840, 1080, 600, 0.30, (110, 160, 255))
        img = A.tint_cold(img, 0.22)
        flash = 0.16 * ease(prog(t, cut1, cut1 + 0.06)) * (1.0 - ease(prog(t, cut1 + 0.06, cut1 + 0.34)))
        return finish(img, t, ctx, flash=flash, fog=0.46, vig=0.94)

    # ---- A3: back on her face - "...my own body is buried there." Then the smile ----
    u = ease(prog(t, cut2, d))
    view = A.V(lerp(206, 190, u), 300.0, lerp(880, 856, u))
    img = A.bg_crop("ghat", view)
    img = A.glow_add(img, view, 250, 190, 460, 0.14, (150, 176, 230))
    img = A.glow_add(img, view, 880, 700, 520, 0.10, (110, 160, 255))

    sm = ease(prog(t, smile0, smile0 + 0.55))
    # the dead crowd behind her, eyes glowing in the dark
    for gx, var, gh in ((70, 1, 560), (186, 0, 590), (300, 2, 560), (760, 0, 600), (884, 1, 580), (1000, 2, 550)):
        A.paste_ghost(img, view, gx, 1960, gh, variant=var, mood="ask", alpha=0.80 + 0.1 * sm, tint=(0.82, 0.90, 1.04))

    cold = 1.0 - 0.55 * sm
    img = A.glow_add(img, view, 560, 1260, 560, 0.40 * cold, (110, 160, 255))
    talk = 0.5 + 0.5 * math.sin(t * 13.0)
    img = A.glow_add(img, view, 560, 1300, 560, 0.26 * sm, (255, 96, 72))

    if sm < 0.99:
        A.paste_rect_sprite(img, A.dadi_sprite("close", "calm"), view, 138, 880 + 3 * talk * (1 - sm),
                            840, 840 * 560.0 / 520.0, alpha=1.0 - sm)
    if sm > 0.01:
        A.paste_rect_sprite(img, A.dadi_sprite("close", "evil"), view, 138, 880 - 8 * sm,
                            840, 840 * 560.0 / 520.0, alpha=sm)

    # ember-red glints in her eyes once the smile is on
    if sm > 0.2:
        pulse = 0.7 + 0.3 * math.sin(t * 9.0)
        for ex in (458, 658):
            img = A.glow_add(img, view, ex, 1294, 74, 0.62 * sm * pulse, (255, 70, 46))

    img = A.tint_cold(img, 0.22 * cold)
    fade_in = 0.55 * (1.0 - prog(t, cut2, cut2 + 0.12))
    fade_out = 0.97 * prog(t, d - 1.55, d - 0.18)
    return finish(img, t, ctx, fade=min(1.0, fade_in + fade_out), fog=0.44, vig=0.94)


SCENES = {1: shot_1, 2: shot_2, 3: shot_3, 4: shot_4, 5: shot_5, 6: shot_6, 7: shot_7,
          8: shot_8, 9: shot_9, 10: shot_10, 11: shot_11, 12: shot_12, 13: shot_13, 14: shot_14}


def render_frame(no: int, t: float, ctx: dict):
    return SCENES[no](t, ctx)
