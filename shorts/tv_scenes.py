"""The 13 locked shots of the TV episode:
"रात के ठीक 3 बजे, बंद टीवी अपने आप चालू हो गया।"

Each shot is drawn frame by frame (30 fps) from the locked art in tv_art.py.
The timeline is driven by the verified per-line voice audio.
"""
import math

from PIL import Image

from . import tv_art as A
from .tv_art import ease, ease_out, prog, lerp, View

SCENE_START = 0  # filled by the producer for the global fx clock


# ---------------------------------------------------------------------------
# Small shared helpers
# ---------------------------------------------------------------------------

def wtime(ctx, sub: str, default: float, key: str = "words") -> float:
    for w in ctx.get(key, []):
        if sub and sub in str(w.get("text", "")):
            return float(w["start"])
    return float(default)


def hero_pt(cx: float, feet: float, H: float, lx: float, ly: float) -> tuple[float, float]:
    """Convert a Rohan sprite local point (480x1000 canvas, feet at y=982) to world."""
    return (cx + (lx - 240.0) * H / 1000.0, feet + (ly - 982.0) * H / 1000.0)


def ghost_arm(img, view, shoulder, hand, bend=40.0, width=28.0, hand_r=26.0, hand_angle=180.0):
    """Thin two-segment ghost arm (shoulder -> elbow -> hand) with a small hand."""
    sx, sy = shoulder
    hx, hy = hand
    mx, my = (sx + hx) / 2.0, (sy + hy) / 2.0
    dx, dy = hx - sx, hy - sy
    norm = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / norm, dx / norm
    elbow = (mx + nx * bend, my + ny * bend)
    A.paste_limb(img, view, (sx, sy), elbow, width, A.G_SKIN, ow_world=7)
    A.paste_limb(img, view, elbow, (hx, hy), width * 0.85, A.G_SKIN, ow_world=7)
    A.paste_hand(img, view, (hx, hy), hand_r, fill=A.G_SKIN, fingers=True, angle=hand_angle)


def tv_screen(view: View, mode: str = "off", **kw) -> Image.Image:
    sx0, sy0, sx1, sy1 = A.SCREEN
    pw = max(8, int(round((sx1 - sx0) * view.s)))
    ph = max(8, int(round((sy1 - sy0) * view.s)))
    return A.screen_image(pw, ph, mode=mode, **kw)


def base_frame(view: View, screen=None, photo_glow: float = 0.0, ajar: float = 0.0,
               door_dx: float = 0.0, door_dy: float = 0.0, tv_dx: float = 0.0, tv_dy: float = 0.0) -> Image.Image:
    bg = A.world_mid()
    m = 1.5
    x0, y0 = int(round(view.x * m)), int(round(view.y * m))
    x1, y1 = int(round((view.x + view.w) * m)), int(round((view.y + view.h) * m))
    img = bg.crop((x0, y0, x1, y1)).resize((A.RW, A.RH), Image.LANCZOS)
    # door leaf (shifts right when ajar, rattles on pounds/slam)
    dl = A.DOOR_LEAF
    A.paste_rect_sprite(img, A.door_leaf_sprite(), view, dl[0] + ajar + door_dx, dl[1] + door_dy, dl[2], dl[3])
    # framed photo on the stand
    pr = A.PHOTO_RECT
    ph_img = A.photo_image(int(round(pr[3] * view.s)), glow=photo_glow)
    A.paste_rect_sprite(img, ph_img, view, pr[0], pr[1], pr[2], pr[3])
    # TV cabinet + screen content
    tb = A.TV_BODY
    A.paste_rect_sprite(img, A.tv_body_sprite(), view, tb[0] + tv_dx, tb[1] + tv_dy, tb[2] - tb[0], tb[3] - tb[1])
    if screen is not None:
        sx0, sy0, sx1, sy1 = A.SCREEN
        sc = screen if screen.mode == "RGBA" else screen.convert("RGBA")
        A.paste_rect_sprite(img, sc, view, sx0 + tv_dx, sy0 + tv_dy, sx1 - sx0, sy1 - sy0)
    return img


def finish(frame: Image.Image, t: float, ctx: dict, flash: float = 0.0, fade: float = 0.0,
           fog: float = 0.5, vig: float = 0.96) -> Image.Image:
    frame = A.apply_cinematic_fx(frame, ctx.get("t0", 0.0) + t, fog_strength=fog, vignette=vig)
    if flash > 0:
        frame = A.flash_white(frame, flash)
    if fade > 0:
        frame = A.fade_dark(frame, fade)
    return frame


# ---------------------------------------------------------------------------
# Shot events (shared by animation + sound design)
# ---------------------------------------------------------------------------

def events(no: int, ctx: dict) -> dict:
    d = float(ctx["dur"])
    if no == 1:
        return {"on": wtime(ctx, "चालू", 2.1) - 0.08}
    if no == 2:
        wake = wtime(ctx, "नींद", 0.6) - 0.10
        sit0 = wtime(ctx, "स्क्रीन", 1.85) - 0.15
        return {"wake": wake, "sit0": sit0, "sit1": sit0 + 0.60}
    if no == 3:
        return {"ghost0": wtime(ctx, "औरत", 1.2)}
    if no == 4:
        pick = wtime(ctx, "रिमोट", 0.7)
        pr = wtime(ctx, "बंद", 1.8)
        return {"pick": pick, "presses": [pr - 0.36, pr, pr + 0.44, pr + 0.88]}
    if no == 5:
        h0 = wtime(ctx, "सिर", 1.35) - 0.05
        return {"head0": h0, "head1": h0 + 1.05, "eyes": wtime(ctx, "आँखों", 2.6)}
    if no == 6:
        return {"fingers": wtime(ctx, "उँगलियाँ", 1.4) - 0.1}
    if no == 7:
        return {"out0": wtime(ctx, "बाहर", 1.1), "grip": wtime(ctx, "पकड़", 2.15)}
    if no == 8:
        run0 = wtime(ctx, "भागा", 0.55)
        slam = wtime(ctx, "बंद", 1.75)
        return {"run0": run0, "slam": slam, "pounds": [slam + 0.55, slam + 0.90, slam + 1.25, slam + 1.60]}
    if no == 9:
        return {"light": wtime(ctx, "लाइट", 0.55), "photo": wtime(ctx, "फोटो", 2.1)}
    if no == 10:
        return {"photo": 0.0, "mother": wtime(ctx, "माँ", 0.35)}
    if no == 11:
        h0 = wtime(ctx, "धीरे", 0.5)
        return {"hand0": h0 + 0.15, "hand1": h0 + 1.0, "say": wtime(ctx, "बेटा", 1.3)}
    if no == 12:
        return {"look": wtime(ctx, "नीचे", 0.35), "reveal": wtime(ctx, "देह", 1.9)}
    if no == 13:
        return ctx["ev"]
    return {}


# ---------------------------------------------------------------------------
# Shot 1 - Midnight hook (wide room, TV switches itself on)
# ---------------------------------------------------------------------------

def shot_1(t, ctx):
    d = ctx["dur"]
    ev = events(1, ctx)
    on = ev["on"]
    u = ease(t / d)
    view = View(lerp(0, 30, u), lerp(0, 26, u), lerp(1080, 1002, u))
    onp = prog(t, on, on + 0.35)
    flick = 0.80 + 0.20 * math.sin(t * 41.0) + 0.08 * math.sin(t * 13.0)
    if onp <= 0:
        scr = tv_screen(view, "off")
    else:
        scr = tv_screen(view, "static", noise=0.90, bright=lerp(0.45, 1.0, onp) * flick)
    img = base_frame(view, screen=scr)
    br = 1.2 * math.sin(t * 1.8)
    A.paste_rect_sprite(img, A.rohan_sprite("lying_closed", mouth="flat"), view,
                        A.SOFA_LYING[0], A.SOFA_LYING[1] + br, A.SOFA_LYING[2], A.SOFA_LYING[3])
    sx, sy = view.pt(849, 962)
    img = A.flashlight_cone(img, sx, sy, 540 * view.s / 2.0, 0.17 * onp * flick)
    img = A.tint_screen_light(img, 0.30 * onp)
    fade = 0.7 * (1.0 - prog(t, 0.0, 0.35))
    return finish(img, t, ctx, fade=fade, fog=0.50, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 2 - Rohan wakes on the sofa, sits up, stares at the hissing TV
# ---------------------------------------------------------------------------

def shot_2(t, ctx):
    ev = events(2, ctx)
    d = ctx["dur"]
    u = ease(t / d)
    view = View(lerp(40, 84, u), lerp(840, 884, u), lerp(760, 690, u))
    flick = 0.80 + 0.20 * math.sin(t * 43.0)
    scr = tv_screen(view, "static", noise=0.90, bright=flick)
    img = base_frame(view, screen=scr)
    wake, sit0, sit1 = ev["wake"], ev["sit0"], ev["sit1"]
    eyes = "closed" if t < wake else "open"
    mouth = "small" if t >= wake else "flat"
    lx, ly, lw, lh = A.SOFA_LYING
    if t < sit0:
        A.paste_rect_sprite(img, A.rohan_sprite(f"lying_{eyes}", mouth=mouth), view, lx, ly + 1.2 * math.sin(t * 1.8), lw, lh)
    elif t < sit1:
        s = ease(prog(t, sit0, sit1))
        A.paste_rect_sprite(img, A.rohan_sprite("lying_open", mouth="small"), view, lx, ly, lw, lh, alpha=1.0 - s)
        A.paste_sprite(img, A.rohan_sprite("sit"), view, 246.0, 1664.0, 830.0, alpha=s, anchor_y=0.982)
    else:
        A.paste_sprite(img, A.rohan_sprite("sit"), view, 246.0, 1664.0 + 1.8 * math.sin((t - sit1) * 3.0), 830.0)
    sx, sy = view.pt(849, 962)
    img = A.flashlight_cone(img, sx, sy, 580 * view.s / 2.0, 0.12 * flick)
    img = A.tint_screen_light(img, 0.24 * flick)
    return finish(img, t, ctx, fog=0.45, vig=0.96)


# ---------------------------------------------------------------------------
# Shot 3 - Static clears: a woman in a white saree, head bowed
# ---------------------------------------------------------------------------

def shot_3(t, ctx):
    ev = events(3, ctx)
    d = ctx["dur"]
    u = ease(t / d)
    view = View(lerp(682, 690, u), lerp(664, 678, u), lerp(342, 316, u))
    g0 = ev["ghost0"]
    ga = ease(prog(t, g0, g0 + 0.55))
    flick = 0.84 + 0.16 * math.sin(t * 39.0)
    scr = tv_screen(view, "static", ghost=ga, ghost_h=0.62, bowed=True, noise=lerp(0.95, 0.24, ga),
                    bright=flick, roll=t * 0.32)
    img = base_frame(view, screen=scr)
    # Rohan's dark shoulder in the foreground
    A.paste_sprite(img, A.rohan_sprite("front", arms="down", eyes="wide", mouth="fear"), view, 736.0, 1306.0, 520.0,
                   brightness=0.22, tint=(0.84, 0.92, 1.08))
    sx, sy = view.pt(849, 962)
    img = A.flashlight_cone(img, sx, sy, 360 * view.s / 2.0, 0.10 * flick)
    return finish(img, t, ctx, fog=0.34, vig=0.98)


# ---------------------------------------------------------------------------
# Shot 4 - Rohan grabs the remote and presses it; the TV stays on
# ---------------------------------------------------------------------------

def shot_4(t, ctx):
    ev = events(4, ctx)
    d = ctx["dur"]
    u = ease(t / d)
    view = View(lerp(300, 328, u), lerp(800, 836, u), lerp(712, 670, u))
    presses = ev["presses"]
    pick = ev["pick"]
    fl = 0.0
    for k in presses:
        if 0 <= t - k < 0.24:
            fl = max(fl, 1.0 - (t - k) / 0.24)
    flick = max(0.42, 0.82 + 0.18 * math.sin(t * 37.0) - 0.36 * fl)
    scr = tv_screen(view, "static", ghost=1.0, ghost_h=0.60, bowed=True, noise=0.38 + 0.32 * fl,
                    bright=flick, roll=t * 0.30)
    img = base_frame(view, screen=scr)

    cx, feet, H = 334.0, 1664.0, 850.0
    A.paste_sprite(img, A.rohan_sprite("sit"), view, cx, feet + 1.5 * math.sin(t * 3.0), H)
    shoulder = hero_pt(cx, feet, H, 330, 462)
    hand_rest = hero_pt(cx, feet, H, 388, 744)
    jab = 0.0
    for k in presses:
        if 0 <= t - k < 0.26:
            jab = max(jab, math.sin(prog(t, k, k + 0.26) * math.pi))
    hand_point = hero_pt(cx, feet, H, 540 + 70 * jab, 566 - 14 * jab)
    pp = ease(prog(t, pick, pick + 0.55))
    if t < pick:
        hand = hand_rest
    else:
        hand = (lerp(hand_rest[0], hand_point[0], pp), lerp(hand_rest[1], hand_point[1], pp))
    A.paste_arm(img, view, shoulder, hand, H_world=H, bend=-22, hand_angle=10)
    dx_, dy_ = hand[0] - shoulder[0], hand[1] - shoulder[1]
    n = math.hypot(dx_, dy_) or 1.0
    if t < pick:
        rx, ry = cx + 182.0, 1408.0
        A.paste_limb(img, view, (rx - 26, ry + 12), (rx + 26, ry - 14), 22, (44, 44, 54), ow_world=5)
        A.paste_hand(img, view, (rx + 8, ry - 4), 8, fill=(206, 62, 54), fingers=False)
    else:
        A.paste_limb(img, view, (hand[0] + dx_ / n * 4, hand[1] + dy_ / n * 4),
                     (hand[0] + dx_ / n * 46, hand[1] + dy_ / n * 46), 22, (44, 44, 54), ow_world=5)
        A.paste_hand(img, view, (hand[0] + dx_ / n * 28, hand[1] + dy_ / n * 24), 7, fill=(206, 62, 54), fingers=False)

    sx, sy = view.pt(849, 962)
    img = A.flashlight_cone(img, sx, sy, 480 * view.s / 2.0, 0.11 * flick)
    hx, hy = view.pt(*hero_pt(cx, feet, H, 240, 180))
    img = A.flashlight_cone(img, hx, hy, 240 * view.s / 2.0, 0.14 * flick)
    img = A.tint_screen_light(img, 0.20 * flick)
    return finish(img, t, ctx, fog=0.42, vig=0.97)


# ---------------------------------------------------------------------------
# Shot 5 - Close-up: she slowly raises her head. Hollow eyes.
# ---------------------------------------------------------------------------

def shot_5(t, ctx):
    ev = events(5, ctx)
    d = ctx["dur"]
    u = ease(t / d)
    view = View(lerp(686, 692, u), lerp(672, 686, u), lerp(326, 292, u))
    h0, h1 = ev["head0"], ev["head1"]
    hp = ease(prog(t, h0, h1))
    flick = 0.86 + 0.14 * math.sin(t * 41.0)
    gh = lerp(0.72, 0.88, u)
    dy = lerp(0.010, -0.004, u)
    common = dict(ghost=1.0, ghost_h=gh, ghost_dy=dy, noise=0.26, bright=flick * lerp(1.0, 1.06, hp), roll=t * 0.34)
    scr = tv_screen(view, "static", bowed=True, **common)
    if hp > 0.01:
        up = tv_screen(view, "static", bowed=False, **common)
        scr = Image.blend(scr, up, hp)
    img = base_frame(view, screen=scr)
    sx, sy = view.pt(849, 962)
    img = A.flashlight_cone(img, sx, sy, 380 * view.s / 2.0, 0.12 * flick)
    return finish(img, t, ctx, fog=0.34, vig=0.98)


# ---------------------------------------------------------------------------
# Shot 6 - Rohan backs away; fingers push out of the screen
# ---------------------------------------------------------------------------

def shot_6(t, ctx):
    ev = events(6, ctx)
    d = ctx["dur"]
    u = ease(t / d)
    view = View(lerp(600, 630, u), lerp(720, 760, u), lerp(540, 482, u))
    f0 = ev["fingers"]
    fp = ease(prog(t, f0, f0 + 0.78))
    flick = 0.82 + 0.18 * math.sin(t * 43.0)
    scr = tv_screen(view, "static", ghost=1.0, ghost_h=0.62, bowed=False, noise=0.30, bright=flick,
                    roll=t * 0.36, tear=0.35 + 0.65 * fp)
    img = base_frame(view, screen=scr)
    back = ease(prog(t, 0.1, 0.95))
    A.paste_sprite(img, A.rohan_sprite("back"), view, lerp(506, 468, back), 1700.0, 900.0,
                   brightness=0.34, tint=(0.84, 0.92, 1.10))
    if fp > 0.01:
        cy = 966.0
        for off in (-36, -12, 12, 36):
            fxp = 849.0 + off
            length = (66.0 - abs(off) * 0.40) * fp
            A.paste_limb(img, view, (fxp, cy + 26), (fxp, cy + 26 - length), 24, A.G_SKIN, ow_world=7)
        A.paste_limb(img, view, (822, cy + 36), (876, cy + 36), 38, A.G_SKIN, ow_world=7)
    sx, sy = view.pt(849, 962)
    img = A.flashlight_cone(img, sx, sy, 440 * view.s / 2.0, 0.12 * flick)
    img = A.tint_screen_light(img, 0.22 * flick)
    return finish(img, t, ctx, fog=0.42, vig=0.97)


# ---------------------------------------------------------------------------
# Shot 7 - A cold hand comes out of the screen and grips his wrist
# ---------------------------------------------------------------------------

def shot_7(t, ctx):
    ev = events(7, ctx)
    out0, grip = ev["out0"], ev["grip"]
    d = ctx["dur"]
    u = ease(t / d)
    view = View(lerp(398, 432, u), lerp(690, 730, u), lerp(724, 640, u))
    op = ease(prog(t, out0, grip))
    after = max(0.0, t - grip)
    flick = 0.84 + 0.16 * math.sin(t * 45.0)
    scr = tv_screen(view, "static", ghost=1.0, ghost_h=0.64, bowed=False, noise=0.30 + 0.22 * op,
                    bright=flick, roll=t * 0.40, tear=0.7 + 0.3 * op)
    img = base_frame(view, screen=scr)

    cx, feet, H = 548.0, 1700.0, 890.0
    jolt = (10.0 * math.exp(-after * 7.0) * math.sin(after * 46.0)) if t >= grip else 0.0
    A.paste_sprite(img, A.rohan_sprite("front", expr="scared", eyes="wide", mouth="scream" if t >= grip else "fear",
                                       extra="no_r"), view, cx + jolt, feet, H, brightness=0.94)
    shoulder = hero_pt(cx + jolt, feet, H, 336, 392)
    rest = (cx + 186.0, 1382.0)
    grab = (cx + 238.0 + jolt * 1.4, 1338.0 - 6.0 * math.sin(t * 22.0) * op)
    rp = ease(prog(t, max(0.0, out0 - 0.25), grip))
    rhand = (lerp(rest[0], grab[0], rp), lerp(rest[1], grab[1], rp) - 26 * math.sin(rp * math.pi))
    A.paste_arm(img, view, shoulder, rhand, H_world=H, bend=-14, hand_angle=8)

    start = (849.0, 972.0)
    mid = (lerp(start[0], rhand[0], 0.45) + 10.0, lerp(start[1], rhand[1], 0.45) - 46.0 * op)
    tip = (rhand[0] + 16.0, rhand[1] - 6.0)
    if op > 0.01:
        g1 = (lerp(start[0], mid[0], op), lerp(start[1], mid[1], op))
        A.paste_limb(img, view, start, g1, 30, A.G_SKIN, ow_world=7)
        if op > 0.45:
            q = (op - 0.45) / 0.55
            g2 = (lerp(mid[0], tip[0], q), lerp(mid[1], tip[1], q))
            A.paste_limb(img, view, g1, g2, 26, A.G_SKIN, ow_world=7)
    if t >= grip - 0.03:
        A.paste_limb(img, view, start, mid, 30, A.G_SKIN, ow_world=7)
        A.paste_limb(img, view, mid, tip, 26, A.G_SKIN, ow_world=7)
        A.paste_hand(img, view, (rhand[0] + 6.0, rhand[1] - 2.0), 32, fill=A.G_SKIN, fingers=True, angle=150)

    sx, sy = view.pt(849, 962)
    img = A.flashlight_cone(img, sx, sy, 480 * view.s / 2.0, 0.12 * flick)
    img = A.tint_screen_light(img, 0.20 * flick)
    if t >= grip:
        img = A.flash_white(img, 0.22 * math.exp(-after * 12.0))
    return finish(img, t, ctx, fog=0.40, vig=0.97)


# ---------------------------------------------------------------------------
# Shot 8 - He runs for the door; it slams shut by itself
# ---------------------------------------------------------------------------

def shot_8(t, ctx):
    ev = events(8, ctx)
    run0, slam = ev["run0"], ev["slam"]
    pounds = ev["pounds"]
    d = ctx["dur"]
    u = ease(t / d)
    view = View(lerp(150, 128, u), lerp(430, 410, u), lerp(910, 866, u))
    ajar = 26.0 * (1.0 - ease(prog(t, slam - 0.16, slam + 0.02)))
    after = max(0.0, t - slam)
    shake = (9.0 * math.exp(-after * 6.0) * math.sin(after * 44.0)) if t >= slam else 0.0
    fshake = sum(3.0 * math.sin((t - k) * 46.0) for k in pounds if 0 <= t - k < 0.18)
    flick = 0.84 + 0.16 * math.sin(t * 46.0)
    scr = tv_screen(view, "static", ghost=1.0, ghost_h=0.60, bowed=False, noise=0.34, bright=flick,
                    roll=t * 0.40, tear=0.9)
    img = base_frame(view, ajar=ajar, door_dx=shake * 0.5 + fshake, screen=scr)

    cx_door = 522.0
    run_end = slam - 0.16
    if t < run0:
        A.paste_sprite(img, A.rohan_sprite("front", expr="scared", eyes="wide", mouth="fear"), view, 676.0, 1700.0, 880.0)
    elif t < run_end:
        p = ease(prog(t, run0, run_end))
        phase = (t - run0) / 0.24
        pose = "walkA" if int(phase) % 2 == 0 else "walkB"
        bob = 10.0 * abs(math.sin(phase * math.pi))
        A.paste_sprite(img, A.rohan_sprite(pose, expr="scared"), view, lerp(676.0, cx_door, p), 1700.0 - bob, 880.0, flip=True)
    else:
        A.paste_sprite(img, A.rohan_sprite("back", arms="grip"), view, cx_door + fshake, 1700.0, 880.0, brightness=0.86)

    sx, sy = view.pt(849, 962)
    img = A.flashlight_cone(img, sx, sy, 520 * view.s / 2.0, 0.12 * flick)
    img = A.tint_screen_light(img, 0.20 * flick)
    return finish(img, t, ctx, fog=0.46, vig=0.96)


# ---------------------------------------------------------------------------
# Shot 9 - The room light snaps on; the photo beside the TV shows her
# ---------------------------------------------------------------------------

def shot_9(t, ctx):
    ev = events(9, ctx)
    light, photo_t = ev["light"], ev["photo"]
    d = ctx["dur"]
    zoom = ease(prog(t, photo_t - 0.55, photo_t + 0.90))
    v0 = (170.0, 560.0, 880.0)
    v1 = (512.0, 946.0, 310.0)
    view = View(lerp(v0[0], v1[0], zoom), lerp(v0[1], v1[1], zoom), lerp(v0[2], v1[2], zoom))
    lp = ease(prog(t, light, light + 0.35))
    flick = 0.84 + 0.16 * math.sin(t * 42.0)
    scr = tv_screen(view, "static", ghost=1.0, ghost_h=0.60, bowed=False, noise=lerp(0.34, 0.16, lp),
                    bright=lerp(flick, 0.86, lp), roll=t * 0.26, tear=0.5)
    img = base_frame(view, screen=scr, photo_glow=prog(t, photo_t, photo_t + 0.4))
    cx, feet, H = 474.0, 1700.0, 880.0
    if zoom < 0.92:
        A.paste_sprite(img, A.rohan_sprite("front", expr="scared", eyes="wide", mouth="small"), view, cx, feet, H,
                       alpha=1.0 - 0.3 * zoom, brightness=0.92)
    img = A.warm_light(img, 0.72 * lp)
    sx, sy = view.pt(849, 962)
    img = A.flashlight_cone(img, sx, sy, 420 * view.s / 2.0, 0.08 * flick)
    pcx, pcy = view.pt(655, 1202)
    img = A.flashlight_cone(img, pcx, pcy, 320 * view.s / 2.0, 0.30 * prog(t, photo_t, photo_t + 0.5))
    return finish(img, t, ctx, fog=0.38, vig=0.97)


# ---------------------------------------------------------------------------
# Shot 10 - Close-up on the framed photo: she is his mother
# ---------------------------------------------------------------------------

def shot_10(t, ctx):
    ev = events(10, ctx)
    d = ctx["dur"]
    u = ease(t / d)
    view = View(lerp(506, 524, u), lerp(962, 950, u), lerp(300, 252, u))
    flick = 0.90 + 0.10 * math.sin(t * 7.0) * math.sin(t * 2.3)
    scr = tv_screen(view, "off")
    img = base_frame(view, screen=scr, photo_glow=0.8 + 0.2 * flick)
    img = A.warm_light(img, 0.80)
    pcx, pcy = view.pt(655, 1202)
    img = A.flashlight_cone(img, pcx, pcy, 400 * view.s / 2.0, 0.26 * flick)
    # gentle memory candle-flicker
    img = A.flash_white(img, 0.05 + 0.03 * math.sin(t * 2.6))
    return finish(img, t, ctx, fog=0.34, vig=0.96)


# ---------------------------------------------------------------------------
# Shot 11 - Mother's ghost: she speaks softly and reaches for him
# ---------------------------------------------------------------------------

def shot_11(t, ctx):
    ev = events(11, ctx)
    hand0, hand1 = ev["hand0"], ev["hand1"]
    d = ctx["dur"]
    u = ease(t / d)
    view = View(lerp(170, 214, u), lerp(590, 630, u), lerp(880, 830, u))
    scr = tv_screen(view, "off")
    img = base_frame(view, screen=scr)

    gcx, gfeet, GH = 664.0, 1700.0, 900.0
    A.paste_sprite(img, A.ghost_sprite("hollow"), view, gcx + 3 * math.sin(t * 1.4), gfeet + 5 * math.sin(t * 2.0), GH,
                   alpha=0.94, tint=(1.0, 0.95, 0.86))
    hp = ease(prog(t, hand0, hand1))
    shoulder = hero_pt(gcx, gfeet, GH, 146, 392)
    rest = (gcx - 168.0, 1470.0)
    reach = (372.0 + 132.0, 1404.0)
    ghand = (lerp(rest[0], reach[0], hp), lerp(rest[1], reach[1], hp) - 22 * math.sin(hp * math.pi))
    ghost_arm(img, view, shoulder, ghand, bend=-34.0, width=27.0, hand_r=26.0, hand_angle=175.0)

    cx, feet, H = 372.0, 1692.0, 880.0
    A.paste_sprite(img, A.rohan_sprite("front", expr="neutral", eyes="open", mouth="flat", arms="down"), view,
                   cx, feet + 2.0 * math.sin(t * 2.2), H, alpha=0.86, tint=(0.86, 0.94, 1.10), brightness=0.94)
    img = A.warm_light(img, 0.62)
    gx, gy = view.pt(gcx, 1080)
    img = A.flashlight_cone(img, gx, gy, 520 * view.s / 2.0, 0.16 + 0.06 * math.sin(t * 2.4))
    return finish(img, t, ctx, fog=0.36, vig=0.97)


# ---------------------------------------------------------------------------
# Shot 12 - Twist: his own lifeless body is lying on the sofa
# ---------------------------------------------------------------------------

def shot_12(t, ctx):
    ev = events(12, ctx)
    look, reveal = ev["look"], ev["reveal"]
    d = ctx["dur"]
    mv = ease(prog(t, look - 0.10, reveal + 0.55))
    v0 = (170.0, 760.0, 780.0)
    v1 = (36.0, 1010.0, 640.0)
    view = View(lerp(v0[0], v1[0], mv), lerp(v0[1], v1[1], mv), lerp(v0[2], v1[2], mv))
    scr = tv_screen(view, "off")
    img = base_frame(view, screen=scr)
    # the body on the sofa (pale, eyes closed)
    lx, ly, lw, lh = A.SOFA_LYING
    A.paste_rect_sprite(img, A.rohan_sprite("lying_closed", mouth="flat"), view, lx, ly, lw, lh, brightness=1.06)
    # his spirit stands beside the sofa, looking down
    sp = ease(prog(t, reveal + 0.15, reveal + 0.75))
    sj = 2.5 * math.sin(t * 28.0) * (0.4 + 0.6 * sp)
    cx, feet, H = 398.0 + sj, 1692.0, 880.0
    A.paste_sprite(img, A.rohan_sprite("front", expr="scared", eyes="wide", mouth="small", arms="down"), view,
                   cx, feet, H, alpha=0.84 - 0.12 * sp, tint=(0.86, 0.94, 1.10), brightness=0.92)
    img = A.warm_light(img, 0.50)
    bcx, bcy = view.pt(250, 1340)
    img = A.flashlight_cone(img, bcx, bcy, 440 * view.s / 2.0, 0.16 + 0.16 * sp)
    return finish(img, t, ctx, fog=0.36, vig=0.97)


# ---------------------------------------------------------------------------
# Shot 13 - Ending: mother takes his hand, both vanish into the TV light;
#           the empty room; the TV switches itself on again (loop)
# ---------------------------------------------------------------------------

def shot_13(t, ctx):
    ev = ctx["ev"]
    d = ctx["dur"]
    cutA, cutB, on2 = ev["cutA"], ev["cutB"], ev["on2"]

    if t < cutA:
        u = ease(t / cutA)
        view = View(lerp(160, 226, u), lerp(560, 600, u), lerp(900, 820, u))
        walk0, walk1, vanish0, vanish1 = ev["walk0"], ev["walk1"], ev["vanish0"], ev["vanish1"]
        wp = ease(prog(t, walk0, walk1))
        vp = ease(prog(t, vanish0, vanish1))
        if vp <= 0:
            scr = tv_screen(view, "off")
        else:
            scr = tv_screen(view, "white", noise=0.22, bright=lerp(0.75, 1.12, vp))
        img = base_frame(view, screen=scr)
        mcx = lerp(636.0, 702.0, wp)
        rcx = lerp(392.0, 642.0, wp)
        feet, GH, RH = 1700.0, 900.0, 880.0
        ma = (1.0 - vp) * 0.96
        ra = (1.0 - vp) * 0.86
        if ma > 0.02:
            A.paste_sprite(img, A.ghost_sprite("hollow"), view, mcx, feet + 4 * math.sin(t * 2.0), GH,
                           alpha=ma, tint=(1.0, 0.95, 0.86))
        if ra > 0.02:
            A.paste_sprite(img, A.rohan_sprite("front", expr="neutral", eyes="open", mouth="flat", arms="down"), view,
                           rcx, feet + 2 * math.sin(t * 2.3), RH, alpha=ra, tint=(0.86, 0.94, 1.10), brightness=0.95)
            msh = hero_pt(mcx, feet, GH, 146, 392)
            join = (rcx + 132.0, 1404.0)
            ghost_arm(img, view, msh, join, bend=30.0, width=27.0, hand_r=27.0, hand_angle=150.0)
        img = A.warm_light(img, 0.5 + 0.4 * vp)
        sx, sy = view.pt(849, 962)
        img = A.flashlight_cone(img, sx, sy, (460 + 520 * vp) * view.s / 2.0, 0.14 + 0.75 * vp)
        if vp > 0.55:
            img = A.flash_white(img, 0.78 * (vp - 0.55) / 0.45)
        return finish(img, t, ctx, fog=0.34 * (1 - 0.5 * vp), vig=0.97)

    if t < cutB:
        u = ease(prog(t, cutA, cutB))
        view = View(lerp(40, 16, u), lerp(60, 30, u), lerp(1020, 960, u))
        scr = tv_screen(view, "off")
        img = base_frame(view, screen=scr)
        img = A.warm_light(img, lerp(0.42, 0.26, u))
        flash = max(0.0, 0.85 - (t - cutA) * 2.6)
        if flash > 0:
            img = A.flash_white(img, flash)
        return finish(img, t, ctx, fog=0.44, vig=0.96)

    # ---- Shot C: the TV snaps on by itself; mother and son are inside, at peace ----
    u = ease(prog(t, cutB, d))
    view = View(lerp(628, 678, u), lerp(704, 760, u), lerp(540, 430, u))
    if t < on2:
        scr = tv_screen(view, "off")
    else:
        op = ease(prog(t, on2, on2 + 0.85))
        flick = 0.86 + 0.14 * math.sin(t * 44.0)
        scr = tv_screen(view, "static", duo=max(0.05, op), noise=lerp(0.95, 0.14, op), bright=flick, roll=t * 0.30)
    img = base_frame(view, screen=scr)
    glow_p = prog(t, on2, on2 + 0.6) if t >= on2 else 0.0
    img = A.warm_light(img, 0.28 + 0.30 * glow_p)
    sx, sy = view.pt(849, 962)
    img = A.flashlight_cone(img, sx, sy, (300 + 320 * glow_p) * view.s / 2.0,
                            0.42 * glow_p * (0.9 + 0.1 * math.sin(t * 9.0)))
    fade = 0.97 * prog(t, d - 1.35, d - 0.12)
    return finish(img, t, ctx, fade=fade, fog=0.36, vig=0.97)


SCENES = {1: shot_1, 2: shot_2, 3: shot_3, 4: shot_4, 5: shot_5, 6: shot_6, 7: shot_7,
          8: shot_8, 9: shot_9, 10: shot_10, 11: shot_11, 12: shot_12, 13: shot_13}


def render_frame(no: int, t: float, ctx: dict) -> Image.Image:
    return SCENES[no](t, ctx)
