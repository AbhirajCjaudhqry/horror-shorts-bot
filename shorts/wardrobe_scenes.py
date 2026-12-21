"""The 13 locked shots of the wardrobe episode.

Each shot is drawn frame by frame (30 fps) from the locked art in
wardrobe_art.py. Timeline is driven by the verified per-line voice audio.
"""
import math
import random

from PIL import Image

from . import wardrobe_art as A
from .wardrobe_art import DOOR_HINGE_X, DOOR_TOP, DOOR_W, DOOR_H, HANDLE_WORLD, BUNDLE_RECT, lerp, ease, ease_out, prog, View

SCENE_START = 0  # filled by producer for global fx clock


# ---------------------------------------------------------------------------
# Small shared helpers
# ---------------------------------------------------------------------------

def wtime(ctx, sub: str, default: float, key: str = "words") -> float:
    for w in ctx.get(key, []):
        if sub and sub in str(w.get("text", "")):
            return float(w["start"])
    return float(default)


def door_width(angle: float) -> float:
    a = min(max(angle, 0.0), 100.0)
    w = DOOR_W * math.cos(math.radians(min(a, 80.0)))
    if a > 80.0:
        w = max(11.0, w - (a - 80.0) * 0.72)
    return w


def handle_pos(angle: float) -> tuple[float, float]:
    w = door_width(angle)
    return (DOOR_HINGE_X + w * ((HANDLE_WORLD[0] - DOOR_HINGE_X) / DOOR_W), HANDLE_WORLD[1])


def hero_pt(cx: float, feet: float, H: float, lx: float, ly: float) -> tuple[float, float]:
    return (cx + (lx - 240.0) * H / 1000.0, feet + (ly - 982.0) * H / 1000.0)


def rattle_offset(t: float, knocks: list[float], amp: float = 4.0) -> tuple[float, float]:
    dx = dy = 0.0
    for k in knocks:
        if 0.0 <= t - k < 0.17:
            p = (t - k) / 0.17
            dx += amp * math.sin(p * math.pi * 2.0) * (1.0 - p * 0.4)
            dy += amp * 0.45 * math.sin(p * math.pi * 3.0) * (1.0 - p * 0.4)
    return dx, dy


def base_frame(view: View, door_angle: float = 0.0, bundle: bool = False, bundle_rect=None,
               rattle=(0.0, 0.0), door: bool = True) -> Image.Image:
    bg = A.world_mid()
    m = 1.5
    x0, y0 = int(round(view.x * m)), int(round(view.y * m))
    x1, y1 = int(round((view.x + view.w) * m)), int(round((view.y + view.h) * m))
    img = bg.crop((x0, y0, x1, y1)).resize((A.RW, A.RH), Image.LANCZOS)
    dx, dy = rattle
    A.paste_rect_sprite(img, A.ward_body_sprite(), view, 570 + dx, 410 + dy, 440, 1310)
    if bundle:
        bx, by, bw, bh = bundle_rect or BUNDLE_RECT
        A.paste_rect_sprite(img, A.bundle_sprite(), view, bx + dx, by + dy, bw, bh)
    if door:
        w_log = door_width(door_angle)
        bright = 1.0 - 0.30 * min(1.0, door_angle / 95.0)
        A.paste_rect_sprite(img, A.door_left_sprite(), view, DOOR_HINGE_X + dx, DOOR_TOP + dy, w_log, DOOR_H,
                            brightness=bright)
    return img


def finish(frame: Image.Image, t: float, ctx: dict, flash: float = 0.0, fade: float = 0.0,
           fog: float = 0.55, vig: float = 0.95) -> Image.Image:
    frame = A.apply_cinematic_fx(frame, ctx.get("t0", 0.0) + t, fog_strength=fog, vignette=vig)
    if flash > 0:
        frame = A.flash_white(frame, flash)
    if fade > 0:
        frame = A.fade_dark(frame, fade)
    return frame


def lying(frame, view, t, ctx, eyes, mouth, feats):
    A.paste_rect_sprite(frame, A.rohan_sprite(f"lying_{eyes}", mouth=mouth), view, 200, 1265, 440, 265)


def mirror_tilt(t: float, amp: float = 0.9, speed: float = 9.0) -> float:
    return amp * math.sin(t * speed)


# ---------------------------------------------------------------------------
# Shot events (shared by animation + sound design)
# ---------------------------------------------------------------------------

def events(no: int, ctx: dict) -> dict:
    d = float(ctx["dur"])
    if no == 1:
        return {"knocks": [0.78, 1.15, 1.52], "tick": (0.0, d)}
    if no == 2:
        sit0 = wtime(ctx, "अलमारी", 1.65)
        return {"open": 0.5, "sit0": sit0, "sit1": sit0 + 0.55,
                "rattle": [sit0 + 0.15, sit0 + 0.5, sit0 + 0.85]}
    if no == 3:
        throw = wtime(ctx, "चादर", 1.65) - 0.05
        st0 = wtime(ctx, "पैर", 2.5) - 0.12
        return {"knocks": [0.5, 0.83, 1.16], "throw": throw, "throw1": throw + 0.65,
                "stand0": st0, "stand1": st0 + 0.5}
    if no == 4:
        w0 = 0.35
        w1 = wtime(ctx, "अलमारी", 1.75) + 0.35
        period = 0.27
        steps = []
        s = w0
        while s < w1 - 0.05:
            steps.append(round(s, 3))
            s += period
        return {"walk0": w0, "walk1": w1, "period": period, "steps": steps}
    if no == 5:
        grip = wtime(ctx, "हैंडल", 2.6) - 0.12
        return {"reach0": 0.45, "grip": grip, "turn0": grip + 0.2, "crack0": grip + 0.8}
    if no == 6:
        o0 = wtime(ctx, "दरवाज़ा", 0.75)
        return {"open0": o0, "open1": o0 + 2.55}
    if no == 7:
        return {"push": (0.0, d)}
    if no == 8:
        grip = wtime(ctx, "पकड़ा", 1.35)
        out = wtime(ctx, "बाहर", grip + 0.4)
        return {"reach0": 0.42, "grip": grip, "out": out, "hold": min(d - 0.35, out + 0.55)}
    if no == 9:
        reveal = wtime(ctx, "आईना", 2.6)
        return {"unwrap0": 0.28, "unwrap1": reveal - 0.05, "reveal": reveal}
    if no == 10:
        g0 = wtime(ctx, "पीछे", 0.95)
        return {"ghost0": g0, "ghost1": g0 + 0.7}
    if no == 11:
        t0 = wtime(ctx, "पीछे", 1.75) - 0.18
        t1 = t0 + 0.55
        b0 = wtime(ctx, "देखा", max(t1 + 0.7, d - 1.0))
        b0 = min(b0, d - 0.55)
        return {"turn0": t0, "turn1": t1, "back0": b0, "back1": b0 + 0.45}
    if no == 12:
        h0 = wtime(ctx, "अब", 1.55)
        return {"hand0": h0, "hand1": h0 + 1.0}
    if no == 13:
        return ctx["ev"]
    return {}


# ---------------------------------------------------------------------------
# Shot 1 - Midnight hook (wide bedroom, 3:00, knocks from the closed wardrobe)
# ---------------------------------------------------------------------------

def shot_1(t, ctx):
    d = ctx["dur"]
    ev = events(1, ctx)
    u = ease(t / d)
    view = View(lerp(0, 26, u), lerp(0, 40, u), lerp(1080, 1024, u))
    dx, dy = rattle_offset(t, ev["knocks"], 5.0)
    img = base_frame(view, door_angle=0.0, rattle=(dx, dy))
    # Rohan asleep on the pillow (breathing: tiny vertical scale pulse).
    A.paste_rect_sprite(img, A.rohan_sprite("lying_closed", mouth="flat"), view, 200, 1265 + 1.2 * math.sin(t * 1.8), 440, 265)
    # Cold window glow pulse + faint clock glint.
    img = A.flashlight_cone(img, *view.pt(300, 1330), 520 * view.s / 2.0, 0.10 + 0.04 * math.sin(t * 2.0))
    fade = 0.7 * (1.0 - prog(t, 0.0, 0.35))
    return finish(img, t, ctx, fade=fade, fog=0.55, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 2 - Reaction (eyes open, looks at the wardrobe, sits up)
# ---------------------------------------------------------------------------

def shot_2(t, ctx):
    ev = events(2, ctx)
    u = ease(t / ctx["dur"])
    view = View(lerp(200, 232, u), lerp(840, 876, u), lerp(600, 540, u))
    dx, dy = rattle_offset(t, ev["rattle"], 3.2)
    img = base_frame(view, door_angle=0.0, rattle=(dx, dy))

    eyes = "closed" if t < ev["open"] else "open"
    mouth = "small" if t >= ev["open"] else "flat"
    sit_cx, sit_feet, sit_h = 352.0, 1745.0, 800.0
    if t < ev["sit0"]:
        A.paste_rect_sprite(img, A.rohan_sprite(f"lying_{eyes}", mouth=mouth), view, 200, 1265, 440, 265)
    elif t < ev["sit1"]:
        s = ease(prog(t, ev["sit0"], ev["sit1"]))
        A.paste_rect_sprite(img, A.rohan_sprite("lying_open", mouth="small"), view, 200, 1265, 440, 265, alpha=1.0 - s)
        A.paste_sprite(img, A.rohan_sprite("sit"), view, sit_cx, sit_feet, sit_h, alpha=s, anchor_y=0.982)
    else:
        breath = 2.0 * math.sin((t - ev["sit1"]) * 3.2)
        A.paste_sprite(img, A.rohan_sprite("sit"), view, sit_cx, sit_feet + breath, sit_h)
        # head jolt when the wardrobe rattles
        jolt = sum(1.5 * math.sin((t - k) * 40) for k in ev["rattle"] if 0 <= t - k < 0.16)
        if abs(jolt) > 0.05:
            A.paste_sprite(img, A.rohan_sprite("sit"), view, sit_cx + jolt, sit_feet, sit_h, alpha=0.0)
    return finish(img, t, ctx, fog=0.5, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 3 - Second sound (three knocks, throws the blanket, feet on the floor, stands)
# ---------------------------------------------------------------------------

def shot_3(t, ctx):
    ev = events(3, ctx)
    u = ease(t / ctx["dur"])
    view = View(lerp(160, 200, u), lerp(580, 610, u), lerp(740, 680, u))
    dx, dy = rattle_offset(t, ev["knocks"], 5.0)
    img = base_frame(view, door_angle=0.0, rattle=(dx, dy))

    # Sitting on the bed edge -> throw blanket -> stand up on the floor.
    if t < ev["stand0"]:
        A.paste_sprite(img, A.rohan_sprite("sit"), view, 352, 1745 + 1.5 * math.sin(t * 3.0), 800)
    elif t < ev["stand1"]:
        s = ease(prog(t, ev["stand0"], ev["stand1"]))
        A.paste_sprite(img, A.rohan_sprite("sit"), view, 352, 1745, 800, alpha=1.0 - s)
        A.paste_sprite(img, A.rohan_sprite("side", expr="scared"), view, lerp(360, 400, s), 1745, 880, alpha=s)
    else:
        A.paste_sprite(img, A.rohan_sprite("side", expr="scared"), view, 400, 1745 + 1.2 * math.sin(t * 2.6), 880)

    # Blanket thrown off to the floor (cloth piece on top of the hero, then flies right-down).
    if ev["throw"] <= t < ev["throw1"] + 0.45:
        p = ease(prog(t, ev["throw"], ev["throw1"]))
        bx = lerp(280, 610, p)
        by = lerp(1310, 1650, p * p)
        ang = -8 + 58 * p
        al = 1.0 if p < 0.82 else max(0.0, 1.0 - (p - 0.82) / 0.18)
        A.paste_rect_sprite(img, A.red_cloth_sprite(), view, bx, by, 250, 185, alpha=al, angle=ang)
    return finish(img, t, ctx, fog=0.5, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 4 - Approaching the wardrobe (hesitant walk, tracking pan)
# ---------------------------------------------------------------------------

def shot_4(t, ctx):
    ev = events(4, ctx)
    u = ease(t / ctx["dur"])
    view = View(lerp(140, 210, u), lerp(470, 500, u), lerp(800, 720, u))
    img = base_frame(view, door_angle=0.0)
    p = ease(prog(t, ev["walk0"], ev["walk1"]))
    cx = lerp(350, 478, p)
    feet = 1745.0
    hh = 880.0
    if ev["walk0"] <= t < ev["walk1"]:
        phase = (t - ev["walk0"]) / ev["period"]
        pose = "walkA" if int(phase) % 2 == 0 else "walkB"
        bob = 9.0 * abs(math.sin(phase * math.pi))
        A.paste_sprite(img, A.rohan_sprite(pose, expr="scared"), view, cx, feet - bob, hh)
    else:
        A.paste_sprite(img, A.rohan_sprite("side", expr="scared"), view, cx, feet + 1.2 * math.sin(t * 2.8), hh)
    return finish(img, t, ctx, fog=0.5, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 5 - Reaching the handle (close-up: trembling hand approaches and grips)
# ---------------------------------------------------------------------------

def shot_5(t, ctx):
    ev = events(5, ctx)
    u = ease(t / ctx["dur"])
    view = View(lerp(410, 475, u), lerp(620, 745, u), lerp(560, 450, u))
    grip = ev["grip"]
    # Tiny crack opens after the grip and the handle turns.
    crack = 6.0 * ease(prog(t, ev["crack0"], ev["crack0"] + 0.65))
    turn = 30.0 * ease(prog(t, ev["turn0"], ev["turn0"] + 0.35))
    img = base_frame(view, door_angle=crack, rattle=(0.8 * math.sin(t * 34) if t < grip else 0.0, 0.0))

    hero_cx, hero_feet, H = 470.0, 1745.0, 900.0
    A.paste_sprite(img, A.rohan_sprite("side", expr="scared", extra="no_r"), view, hero_cx, hero_feet + 1.0 * math.sin(t * 2.4), H)

    shoulder = hero_pt(hero_cx, hero_feet, H, 296, 392)
    hpos = handle_pos(crack)
    rest = (556.0, 1276.0)
    target = (hpos[0] - 6.0, hpos[1] + 6.0)
    if t < ev["reach0"]:
        hand = rest
    elif t < grip:
        rp = ease(prog(t, ev["reach0"], grip - 0.05))
        # arc: first out and up, then to the handle
        hx = lerp(rest[0], target[0], rp)
        hy = lerp(rest[1], target[1], rp) - 26 * math.sin(rp * math.pi)
        tremble = (1.0 - rp) * 0.8 + 1.6
        hand = (hx + tremble * math.sin(t * 31), hy + tremble * 0.6 * math.sin(t * 27 + 1.0))
    else:
        hand = target
        tremble = 1.2 * (1.0 if t < ev["turn0"] + 0.3 else 0.4)
        hand = (hand[0] + tremble * math.sin(t * 29), hand[1] + tremble * 0.5 * math.sin(t * 23))

    A.paste_arm(img, view, shoulder, hand, H_world=H, bend=-22, hand_angle=-80, hand_fingers=True)
    # Draw a brass lever over the handle once the hand grips it (it turns down).
    if t >= grip - 0.05:
        p0 = (hpos[0] - 2, hpos[1] - 14)
        a = math.radians(turn)
        p1 = (p0[0] + 14 * math.sin(a), p0[1] + 30 * math.cos(a) + 4)
        A.paste_limb(img, view, p0, p1, 11, (232, 188, 84), ow_world=4)
        # knuckles over the lever
        A.paste_hand(img, view, (p0[0] - 2, p0[1] + 8), 23, fill=A.SKIN, fingers=True, angle=-70)
    return finish(img, t, ctx, fog=0.42, vig=0.98)


# ---------------------------------------------------------------------------
# Shot 6 - Opening the wardrobe (hand stays on the handle; door swings open)
# ---------------------------------------------------------------------------

def shot_6(t, ctx):
    ev = events(6, ctx)
    d = ctx["dur"]
    u = ease(t / d)
    view = View(lerp(220, 255, u), lerp(470, 500, u), lerp(760, 700, u))
    o0, o1 = ev["open0"], ev["open1"]
    raw = prog(t, o0, o1)
    # creaky, slightly uneven swing (anticipation then eased push)
    ang = 96.0 * (raw * raw * (3 - 2 * raw)) - 4.0 * math.sin(raw * math.pi * 3) * (1 - raw) * raw
    ang = max(0.0, min(96.0, ang))
    img = base_frame(view, door_angle=ang, bundle=True)

    hero_cx, hero_feet, H = 470.0 - 10.0 * raw, 1745.0, 900.0
    A.paste_sprite(img, A.rohan_sprite("side", expr="scared", extra="no_r"), view, hero_cx, hero_feet + 1.2 * math.sin(t * 2.6), H)
    shoulder = hero_pt(hero_cx, hero_feet, H, 296, 392)
    hpos = handle_pos(ang)
    hand = (hpos[0] - 4.0, hpos[1] + 6.0)
    # tiny follow-through shake when the door stops
    after = prog(t, o1, o1 + 0.3)
    if 0 < after < 1:
        hand = (hand[0] + 3.5 * math.sin((t - o1) * 38) * (1 - after), hand[1])
    A.paste_arm(img, view, shoulder, hand, H_world=H, bend=-18, hand_angle=-80)
    a = math.radians(30.0)
    p0 = (hpos[0] - 2, hpos[1] - 14)
    A.paste_limb(img, view, p0, (p0[0] + 14 * math.sin(a), p0[1] + 30 * math.cos(a) + 4), 11, (232, 188, 84), ow_world=4)
    A.paste_hand(img, view, (p0[0] - 2, p0[1] + 8), 23, fill=A.SKIN, fingers=True, angle=-70)
    return finish(img, t, ctx, fog=0.45, vig=0.98)


# ---------------------------------------------------------------------------
# Shot 7 - Inside the wardrobe (over-shoulder view of the red bundle)
# ---------------------------------------------------------------------------

def shot_7(t, ctx):
    u = ease(t / ctx["dur"])
    view = View(lerp(440, 472, u), lerp(770, 800, u), lerp(500, 430, u))
    open_ang = 96.0
    img = base_frame(view, door_angle=open_ang, bundle=True)
    # Rohan's head/shoulder in the left foreground, staring in.
    A.paste_sprite(img, A.rohan_sprite("side", expr="scared"), view, 462, 1745 + 1.2 * math.sin(t * 2.4), 900,
                   brightness=0.80)
    # Red cloth catches the cold light as he notices it.
    pulse = 0.5 + 0.5 * math.sin(t * 4.2)
    bx, by = view.pt(700, 1102)
    img = A.flashlight_cone(img, bx, by, 240 * view.s / 2.2, 0.10 + 0.08 * pulse)
    return finish(img, t, ctx, fog=0.42, vig=0.98)


# ---------------------------------------------------------------------------
# Shot 8 - Taking the object out (reach in, grip, lift, pull out, hold at chest)
# ---------------------------------------------------------------------------

def shot_8(t, ctx):
    ev = events(8, ctx)
    d = ctx["dur"]
    u = ease(t / d)
    view = View(lerp(330, 360, u), lerp(690, 720, u), lerp(660, 600, u))
    open_ang = 96.0
    img = base_frame(view, door_angle=open_ang, bundle=False)

    hero_cx, hero_feet, H = 470.0, 1745.0, 900.0
    A.paste_sprite(img, A.rohan_sprite("side", expr="scared", extra="no_r"), view, hero_cx, hero_feet + 1.0 * math.sin(t * 2.5), H)

    shoulder_r = hero_pt(hero_cx, hero_feet, H, 296, 392)
    shoulder_l = hero_pt(hero_cx, hero_feet, H, 184, 392)
    shelf_center = (700.0, 1102.0)
    hold_center = (588.0, 1284.0)
    grip, out = ev["grip"], ev["out"]
    held = t >= grip
    p = ease(prog(t, grip, out))
    if held:
        bx = lerp(shelf_center[0], hold_center[0], p ** 0.85)
        by = lerp(shelf_center[1], hold_center[1], p ** 1.35)
        hand = (bx + 44.0, by + 8.0)
        bangle = mirror_tilt(t, 0.7, 11.0) * p
    else:
        bx, by = shelf_center
        if t < ev["reach0"]:
            hand = (556.0, 1268.0)
        else:
            rp = ease(prog(t, ev["reach0"], grip))
            hand = (lerp(556.0, shelf_center[0] + 46.0, rp), lerp(1268.0, shelf_center[1] + 10.0, rp) - 34 * math.sin(rp * math.pi))

    # left arm comes across to support the bundle near the end of the pull
    sup = prog(t, grip + (out - grip) * 0.55, out + 0.25)
    if sup > 0:
        lh = (bx - 44.0, by + 20.0)
        A.paste_arm(img, view, shoulder_l, lh, H_world=H, bend=18, hand_angle=10, hand_fingers=True)

    # bundle (still on the shelf until gripped, then parented to the right hand)
    A.paste_rect_sprite(img, A.bundle_sprite(), view, bx - 85, by - 68, 170, 136, angle=bangle if held else 0.0)
    A.paste_arm(img, view, shoulder_r, hand, H_world=H, bend=-16, hand_angle=-70)
    return finish(img, t, ctx, fog=0.45, vig=0.97)


# ---------------------------------------------------------------------------
# Shot 9 - Unwrapping (red cloth pulled away, old mirror revealed in his hands)
# ---------------------------------------------------------------------------

def shot_9(t, ctx):
    ev = events(9, ctx)
    u = ease(t / ctx["dur"])
    view = View(lerp(245, 275, u), lerp(870, 895, u), lerp(510, 460, u))
    img = base_frame(view, door_angle=96.0, bundle=False)
    hero_cx, hero_feet, H = 470.0, 1745.0, 900.0
    A.paste_sprite(img, A.rohan_sprite("front", arms="hold", eyes="wide", mouth="fear"), view, hero_cx,
                   hero_feet + 1.2 * math.sin(t * 2.7), H)

    mcx, mcy, mw, mh = 472.0, 1278.0, 212.0, 292.0
    un = ease(prog(t, ev["unwrap0"], ev["unwrap1"]))
    tilt = mirror_tilt(t, 0.8, 8.0)
    # mirror (dull glass) - visible as the cloth is pulled away
    mimg = A.make_mirror(int(round(mh * view.s)), "dull")
    A.paste_rect_sprite(img, mimg, view, mcx - mw / 2, mcy - mh / 2, mw, mh, angle=tilt)

    # red cloth over it, sliding down-left and falling away
    if t < ev["unwrap1"] + 0.45:
        if t < ev["unwrap0"]:
            cx0, cy0, cang, cal = mcx - mw / 2 - 24, mcy - mh / 2 - 26, 0.0, 1.0
        else:
            f = prog(t, ev["unwrap0"], ev["unwrap1"] + 0.45)
            ff = ease(f)
            cx0 = mcx - mw / 2 - 24 + lerp(0, -150, ff)
            cy0 = mcy - mh / 2 - 26 + lerp(0, 360, ff * ff)
            cang = -24.0 * ff
            cal = 1.0 if f < 0.72 else max(0.0, 1.0 - (f - 0.72) / 0.28)
        A.paste_rect_sprite(img, A.red_cloth_sprite(), view, cx0, cy0, 260, 345, alpha=cal, angle=cang)

    # both hands holding the mirror (drawn over the object so fingers stay in front)
    A.paste_hand(img, view, (mcx - 88, 1380), 34, fill=A.SKIN, fingers=True, angle=-60)
    A.paste_hand(img, view, (mcx + 88, 1380), 34, fill=A.SKIN, fingers=True, angle=-120)
    # glint when the glass is fully revealed
    gl = max(0.0, 1.0 - abs(t - ev["reveal"]) / 0.45) if t >= ev["reveal"] - 0.1 else 0.0
    if gl > 0:
        px, py = view.pt(mcx, mcy)
        img = A.flashlight_cone(img, px, py, 260 * view.s / 2.2, 0.34 * gl)
    return finish(img, t, ctx, fog=0.40, vig=0.98)


# ---------------------------------------------------------------------------
# Shot 10 - Supernatural discovery (mirror reflection: the woman appears behind him)
# ---------------------------------------------------------------------------

def _mirror_scene(t, ctx, view_fn, ghost_lo, ghost_hi, hand_prog=0.0, cracks=0.0, shakes=None, ghost_scale0=0.9,
                  ghost_scale1=1.0, mirror_center=(560.0, 1210.0), mirror_size=(250.0, 345.0), silhouette=True,
                  silhouette_cx=348.0, silhouette_H=1400.0, silhouette_feet=2430.0, flash=0.0, ripples=0.0):
    view = view_fn(t)
    img = base_frame(view, door_angle=96.0, bundle=False)
    g = ease(prog(t, ghost_lo, ghost_hi))
    flick = 0.82 + 0.18 * math.sin(t * 38.0) * (1.0 - g * 0.5)
    ghost_op = 0.96 * g * flick
    gscale = lerp(ghost_scale0, ghost_scale1, g)
    gdy = lerp(18.0, 0.0, g)
    mcx, mcy = mirror_center
    mw, mh = mirror_size
    sh = 0.0
    if shakes:
        sh = sum(math.sin((t - k) * 46) for k in shakes if 0 <= t - k < 0.2)
    tilt = mirror_tilt(t, 0.8, 8.5) + sh * 1.2
    mimg = A.make_mirror(int(round(mh * view.s)), "reflection", ghost=ghost_op, ghost_scale=gscale,
                         ghost_dy=gdy, hero_ref=1.0, cracks=cracks, ripples=ripples)
    A.paste_rect_sprite(img, mimg, view, mcx - mw / 2 + sh * 2.0, mcy - mh / 2, mw, mh, angle=tilt)

    if silhouette:
        A.paste_sprite(img, A.rohan_sprite("back"), view, silhouette_cx, silhouette_feet, silhouette_H,
                       brightness=0.36, tint=(0.84, 0.94, 1.12))
        # fingers wrapped around the mirror's lower corners (dim, in shadow)
        A.paste_hand(img, view, (mcx - mw / 2 + 22, mcy + mh / 2 - 26), 30, fill=(132, 96, 76), fingers=True, angle=-30)
        A.paste_hand(img, view, (mcx + mw / 2 - 22, mcy + mh / 2 - 26), 30, fill=(132, 96, 76), fingers=True, angle=210)

    # The ghost's hand reaches out of the glass toward Rohan's shoulder.
    if hand_prog > 0:
        start = (mcx + 36.0, mcy - 16.0)
        end = (mcx - 178.0, mcy + 168.0)
        u = ease(hand_prog)
        tip = (lerp(start[0], end[0], u), lerp(start[1], end[1], u) - 36 * math.sin(u * math.pi))
        mid = (lerp(start[0], tip[0], 0.5) + 12, lerp(start[1], tip[1], 0.5) + 26)
        col = (196, 212, 224)
        A.paste_limb(img, view, start, mid, 30, col, ow_world=7)
        A.paste_limb(img, view, mid, tip, 25, col, ow_world=7)
        A.paste_hand(img, view, tip, 30, fill=col, fingers=True, angle=200)
    return finish(img, t, ctx, flash=flash, fog=0.38, vig=0.98)


def shot_10(t, ctx):
    ev = events(10, ctx)
    u = ease(t / ctx["dur"])

    def vf(tt):
        uu = ease(tt / ctx["dur"])
        return View(lerp(300, 330, uu), lerp(800, 820, uu), lerp(500, 450, uu))

    return _mirror_scene(t, ctx, vf, ev["ghost0"], ev["ghost1"], ghost_scale0=0.86, ghost_scale1=1.0,
                         silhouette_cx=346.0, silhouette_H=1400.0, silhouette_feet=2430.0)


# ---------------------------------------------------------------------------
# Shot 11 - Reaction (frozen, turns around with the mirror, sees nothing, turns back)
# ---------------------------------------------------------------------------

def shot_11(t, ctx):
    ev = events(11, ctx)
    d = ctx["dur"]
    u = ease(t / d)
    view = View(lerp(150, 190, u), lerp(560, 600, u), lerp(760, 700, u))
    img = base_frame(view, door_angle=96.0, bundle=False)
    cx, feet, H = 470.0, 1745.0, 900.0
    mcx, mcy, mw, mh = 470.0, 1288.0, 196.0, 270.0
    t0, t1, b0, b1 = ev["turn0"], ev["turn1"], ev["back0"], ev["back1"]

    def front_view(tt, mirror_ghost=0.72):
        nonlocal img
        A.paste_sprite(img, A.rohan_sprite("front", arms="hold", eyes="wide", mouth="fear"), view, cx,
                       feet + 1.6 * math.sin(tt * 4.2), H)
        mimg = A.make_mirror(int(round(mh * view.s)), "reflection", ghost=mirror_ghost, ghost_scale=1.0,
                             ghost_dy=0.0, hero_ref=1.0)
        A.paste_rect_sprite(img, mimg, view, mcx - mw / 2, mcy - mh / 2 + 1.2 * math.sin(tt * 5.0), mw, mh,
                            angle=mirror_tilt(tt, 1.0, 9.0))
        A.paste_hand(img, view, (mcx - 86, 1380), 32, fill=A.SKIN, fingers=True, angle=-60)
        A.paste_hand(img, view, (mcx + 86, 1380), 32, fill=A.SKIN, fingers=True, angle=-120)

    if t < t0:
        front_view(t)
    elif t < t1:
        # front pose squashes to an edge and swaps to the back view
        f = prog(t, t0, t1)
        xs = abs(math.cos(f * math.pi))
        if f < 0.5:
            A.paste_sprite_squash(img, A.rohan_sprite("front", arms="hold", eyes="wide", mouth="fear"), view, cx,
                                  feet, H, xscale=max(0.14, math.cos(f * math.pi)))
            # mirror squashes with him
            mimg = A.make_mirror(int(round(mh * view.s)), "reflection", ghost=0.72, hero_ref=1.0)
            sw = int(round(mw * view.s * max(0.14, math.cos(f * math.pi))))
            mi = mimg.resize((max(3, sw), int(round(mh * view.s))), Image.LANCZOS)
            fx, fy = view.pt(mcx, mcy)
            img.paste(mi, (int(fx - mi.width / 2), int(fy - mi.height / 2)), mi)
        else:
            xs = max(0.14, -math.cos(f * math.pi))
            A.paste_sprite_squash(img, A.rohan_sprite("back", arms="grip"), view, cx, feet, H, xscale=xs)
            mb = A.make_mirror_back(int(round(mh * view.s * 0.9)))
            fx, fy = view.pt(cx + 138, 1330)
            sw = max(2, int(mb.width * xs))
            mi = mb.resize((sw, mb.height), Image.LANCZOS)
            img.paste(mi, (int(fx - sw / 2), int(fy - mb.height / 2)), mi)
    elif t < b0:
        # back to camera: looking left, then right across the empty room
        scan = math.sin((t - t1) * 2.4) * 14.0
        A.paste_sprite(img, A.rohan_sprite("back", arms="grip"), view, cx + scan, feet, H)
        mb = A.make_mirror_back(int(round(mh * view.s * 0.9)))
        fx, fy = view.pt(cx + scan + 138, 1330)
        img.paste(mb, (int(fx - mb.width / 2), int(fy - mb.height / 2)), mb)
    elif t < b1:
        f = prog(t, b0, b1)
        if f < 0.5:
            xs = max(0.14, math.cos(f * math.pi))
            scan = math.sin((b0 - t1) * 2.4) * 14.0 * (1 - f)
            A.paste_sprite_squash(img, A.rohan_sprite("back", arms="grip"), view, cx + scan, feet, H, xscale=xs)
        else:
            xs = max(0.14, -math.cos(f * math.pi))
            A.paste_sprite_squash(img, A.rohan_sprite("front", arms="hold", eyes="wide", mouth="fear"), view, cx,
                                  feet, H, xscale=xs)
    else:
        front_view(t, mirror_ghost=0.9)
    return finish(img, t, ctx, fog=0.42, vig=0.98)


# ---------------------------------------------------------------------------
# Shot 12 - Ghost reveal (she is right behind his reflection and reaches out)
# ---------------------------------------------------------------------------

def shot_12(t, ctx):
    ev = events(12, ctx)
    h0, h1 = ev["hand0"], ev["hand1"]
    hp = prog(t, h0, h1)
    cracks = min(1.0, max(0.0, (t - h0 + 0.15) / 0.6))
    u = ease(t / ctx["dur"])
    flash = 0.0
    return _mirror_scene(t, ctx, lambda tt: View(lerp(330, 350, ease(tt / ctx["dur"])), lerp(830, 845, ease(tt / ctx["dur"])), lerp(470, 430, ease(tt / ctx["dur"]))),
                         ghost_lo=-1.0, ghost_hi=-0.5, hand_prog=hp, cracks=cracks, shakes=[h0, h0 + 0.3, h0 + 0.65],
                         ghost_scale0=0.98, ghost_scale1=1.08, mirror_center=(560.0, 1205.0), mirror_size=(265.0, 365.0),
                         silhouette_cx=344.0, silhouette_H=1420.0, silhouette_feet=2450.0, flash=flash,
                         ripples=min(1.0, max(0.0, (t - h0) / 0.5)))


# ---------------------------------------------------------------------------
# Shot 13 - Final twist (swap -> wrapped mirror back in the wardrobe -> knocks, she turns)
# ---------------------------------------------------------------------------

SHOT13_CUTS = {"A": None, "B": None}


def shot_13(t, ctx):
    ev = events(13, ctx)
    d = ctx["dur"]
    cut_a, cut_b = ev["cutA"], ev["cutB"]
    ghost_wide = ev["ghost_wide"]  # ghost cx in the final wide shot

    if t < cut_a:
        # ---- Shot A: flash, the woman is outside holding the mirror with Rohan trapped ----
        view = View(240, 520, 760)
        img = base_frame(view, door_angle=96.0, bundle=False)
        flash = max(0.0, 1.0 - t / 0.42) ** 1.6
        gcx, gfeet, GH = 432.0, 1735.0, 930.0
        # ghost floats and drifts slightly
        A.paste_sprite(img, A.ghost_sprite("hollow"), view, gcx + 4 * math.sin(t * 1.3), gfeet + 6 * math.sin(t * 2.1), GH)
        mcx, mcy, mw, mh = 612.0, 1212.0, 224.0, 310.0
        # Rohan pounds on the glass from inside (mirror shakes on the beats)
        beats = ev.get("beats", [0.75, 1.15, 1.55, 1.95, 2.45, 2.85])
        sh = sum(math.sin((t - k) * 44) for k in beats if 0 <= t - k < 0.16)
        mimg = A.make_mirror(int(round(mh * view.s)), "trapped", trapped=1.0)
        A.paste_rect_sprite(img, mimg, view, mcx - mw / 2 + sh * 2.0, mcy - mh / 2, mw, mh, angle=sh * 1.6 - 2.0)
        # ghost arms hold the mirror
        s_r = hero_pt(gcx, gfeet, GH, 336, 392)
        s_l = hero_pt(gcx, gfeet, GH, 144, 392)
        A.paste_limb(img, view, s_r, (mcx + mw / 2 - 10, mcy + 40), 30, A.G_SKIN, ow_world=7)
        A.paste_hand(img, view, (mcx + mw / 2 - 8, mcy + 42), 28, fill=A.G_SKIN, fingers=True, angle=-20)
        A.paste_limb(img, view, s_l, (mcx - mw / 2 + 10, mcy + 40), 30, A.G_SKIN, ow_world=7)
        A.paste_hand(img, view, (mcx - mw / 2 + 8, mcy + 42), 28, fill=A.G_SKIN, fingers=True, angle=200)
        # wrap the mirror in the red cloth (start after the "कैद" line beat)
        w0, w1 = ev["wrap0"], ev["wrap1"]
        if t >= w0 - 0.1:
            f = ease(prog(t, w0, w1))
            cy = mcy - mh / 2 - 22 + (1 - f) * 330
            A.paste_rect_sprite(img, A.red_cloth_sprite(), view, mcx - mw / 2 - 26, cy, 276, 355, angle=-3.0,
                                alpha=min(1.0, 0.35 + f * 1.2))
        return finish(img, t, ctx, flash=flash, fog=0.34, vig=0.96)

    if t < cut_b:
        # ---- Shot B: she puts the wrapped mirror back on the shelf and closes the wardrobe ----
        u = ease(prog(t, cut_a, cut_b))
        view = View(420, 545, 630)
        pl0, pl1 = ev["place0"], ev["place1"]
        cl0, cl1 = ev["close0"], ev["close1"]
        place = ease(prog(t, pl0, pl1))
        close = ease(prog(t, cl0, cl1))
        ang = 96.0 * (1.0 - close)
        step = ease(prog(t, cl0 - 0.35, cl1))
        img = base_frame(view, door_angle=ang, bundle=False)
        # the wrapped mirror travels from her hands to the middle shelf
        bx = lerp(600.0, BUNDLE_RECT[0] + 85, place)
        by = lerp(1235.0, BUNDLE_RECT[1] + 68, place) - 30 * math.sin(place * math.pi)
        A.paste_rect_sprite(img, A.bundle_sprite(), view, bx - 95, by - 78, 190, 152)
        # ghost stands left of the wardrobe, reaches, then steps back while the door closes
        gcx = lerp(500.0, 452.0, step)
        gfeet, GH = 1745.0, 900.0
        A.paste_sprite(img, A.ghost_sprite("hollow"), view, gcx, gfeet + 4 * math.sin(t * 2.0), GH)
        sh_r = hero_pt(gcx, gfeet, GH, 336, 392)
        if place < 1.0:
            reach_hand = (bx + 40, by - 4)
            if place < 0.15:
                reach_hand = (gcx + 170, 1320)
            A.paste_limb(img, view, sh_r, reach_hand, 30, A.G_SKIN, ow_world=7)
            A.paste_hand(img, view, reach_hand, 28, fill=A.G_SKIN, fingers=True, angle=-40)
        else:
            down = (gcx + 150, 1460)
            A.paste_limb(img, view, sh_r, down, 30, A.G_SKIN, ow_world=7)
            A.paste_hand(img, view, down, 26, fill=A.G_SKIN, fingers=True, angle=80)
        return finish(img, t, ctx, fog=0.36, vig=0.97)

    # ---- Shot C: wide bedroom, door shut, three knocks, she slowly turns to us ----
    k0 = ev["knocks"][0]
    tk = ev["turn"]
    u = ease(prog(t, cut_b, d))
    view = View(lerp(0, 70, u), lerp(0, 40, u), lerp(1080, 930, u))
    dx, dy = rattle_offset(t, ev["knocks"], 5.5)
    img = base_frame(view, door_angle=0.0, rattle=(dx, dy))
    # the woman is now in the room beside the wardrobe; she slowly turns her face to us
    turn = ease(prog(t, tk, tk + 0.75))
    mood = "smile" if turn > 0.55 else "hollow"
    A.paste_sprite_squash(img, A.ghost_sprite(mood), view, ghost_wide, 1735.0 + 5 * math.sin(t * 2.0), 880,
                          xscale=lerp(0.82, 1.0, turn), brightness=lerp(0.78, 1.0, turn))
    if turn > 0.5:
        px, py = view.pt(ghost_wide, 1010)
        img = A.flashlight_cone(img, px, py, 200 * view.s / 2.2, 0.22 * (turn - 0.5) * 2)
    fade = 0.95 * prog(t, d - 0.7, d - 0.08)
    return finish(img, t, ctx, fade=fade, fog=0.42, vig=0.98)


SCENES = {1: shot_1, 2: shot_2, 3: shot_3, 4: shot_4, 5: shot_5, 6: shot_6, 7: shot_7, 8: shot_8,
          9: shot_9, 10: shot_10, 11: shot_11, 12: shot_12, 13: shot_13}


def render_frame(no: int, t: float, ctx: dict) -> Image.Image:
    return SCENES[no](t, ctx)
