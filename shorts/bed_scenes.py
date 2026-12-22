"""The 13 locked shots of "बिस्तर के नीचे क्या था?"

Each shot is drawn frame by frame (30 fps) from the locked art in bed_art.py.
The timeline is driven by the verified per-line voice audio.
"""
import math
from functools import lru_cache

from PIL import Image

from . import bed_art as A
from .bed_art import ease, ease_out, prog, lerp, View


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


def chizu_pt(cx: float, feet: float, H: float, lx: float, ly: float, mode: str = "sit") -> tuple[float, float]:
    """Chizu sprite local point -> world (canvas 300x560 or 320x270 for peek)."""
    if mode == "peek":
        return (cx + (lx - 160.0) * H / 270.0, feet + (ly - 265.0) * H / 270.0)
    return (cx + (lx - 150.0) * H / 560.0, feet + (ly - 550.0) * H / 560.0)


def kali_pt(cx: float, feet: float, H: float, lx: float, ly: float) -> tuple[float, float]:
    """Kali sprite local point (canvas 360x920, feet at y=903) -> world."""
    return (cx + (lx - 180.0) * H / 920.0, feet + (ly - 903.0) * H / 920.0)


@lru_cache(maxsize=8)
def rohan_lying(mouth: str = "fear") -> Image.Image:
    """Lying Rohan flipped so his head is on the right side (near Chizu / the pull)."""
    return A.rohan_sprite("lying_open", mouth=mouth).transpose(Image.FLIP_LEFT_RIGHT)


def base_room(view: View, door: float = 0.0) -> Image.Image:
    img = A.bg_crop("room", view)
    if door < 0.999:
        op = max(0.0, min(1.0, door))
        ang = math.radians(op * 80.0)
        w = (A.DOOR_X1 - A.DOOR_X0) * max(0.06, math.cos(ang))
        h = (A.DOOR_BOT - A.DOOR_TOP) + 46 * op
        y = A.DOOR_TOP - 18 * op
        A.paste_rect_sprite(img, A.door_leaf_sprite(), view, A.DOOR_X0, y, w, h)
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
        gig = wtime(ctx, "हँसी", d * 0.44)
        return {"giggle": gig, "hand0": gig + 0.22, "hand1": gig + 0.80}
    if no == 2:
        return {"zoom0": wtime(ctx, "छोटी", d * 0.32), "hit": wtime(ctx, "मर", d * 0.70)}
    if no == 3:
        face = wtime(ctx, "आवाज़", d * 0.30)
        name = wtime(ctx, "भैया", d * 0.66)
        return {"face0": face, "face1": face + 0.55, "hand0": name - 0.05, "hand1": name + 0.55}
    if no == 4:
        peek = wtime(ctx, "झाँका", d * 0.66)
        return {"phone": wtime(ctx, "फ़ोन", d * 0.18), "torch": wtime(ctx, "टॉर्च", d * 0.36),
                "peek0": peek, "peek1": peek + 0.65}
    if no == 5:
        return {"eyes": wtime(ctx, "आँखें", d * 0.74)}
    if no == 6:
        finger = wtime(ctx, "उँगली", d * 0.24)
        pull = wtime(ctx, "खींच", d * 0.70)
        return {"finger0": finger, "finger1": finger + 0.5, "pull0": pull, "pull1": min(d - 0.12, pull + 0.52)}
    if no == 7:
        op = wtime(ctx, "दरवाज़ा", d * 0.30)
        ent = wtime(ctx, "काली", d * 0.62)
        return {"open0": op, "open1": op + 0.95, "enter0": ent, "enter1": min(d - 0.15, ent + 1.1)}
    if no == 8:
        mv1 = wtime(ctx, "बिस्तर", d * 0.66)
        return {"move0": 0.12, "move1": mv1, "stop": mv1}
    if no == 9:
        pk = wtime(ctx, "औरत", d * 0.30)
        hd = wtime(ctx, "खींच", d * 0.74)
        return {"peek0": pk, "peek1": pk + 0.8, "hand0": hd, "hand1": min(d - 0.15, hd + 0.62)}
    if no == 10:
        bend = wtime(ctx, "झुकी", d * 0.24)
        hd = wtime(ctx, "हाथ", d * 0.56)
        return {"bend": bend, "hand0": hd, "hand1": min(d - 0.12, hd + 0.92)}
    if no == 11:
        cover = wtime(ctx, "मुँह", d * 0.24)
        go = wtime(ctx, "खुद", d * 0.54)
        grip = wtime(ctx, "हाथ", d * 0.86)
        return {"cover": cover, "go0": go, "go1": min(d - 0.42, go + 0.85), "grip": grip}
    if no == 12:
        to_door = wtime(ctx, "दरवाज़ा", d * 0.46)
        return {"drag0": 0.12, "drag1": to_door, "slam": min(d - 0.35, to_door + 0.42)}
    if no == 13:
        return ctx["ev"]
    return {}


# ---------------------------------------------------------------------------
# Shot 1 - Midnight hook: giggle from under the bed, a small hand slides out
# ---------------------------------------------------------------------------

def shot_1(t, ctx):
    d = ctx["dur"]
    ev = events(1, ctx)
    u = ease(t / d)
    view = A.V(lerp(24, 56, u), lerp(170, 210, u), lerp(930, 870, u))
    img = base_room(view, door=0.0)
    img = A.warm_light(img, 0.20 + 0.025 * math.sin(t * 6.5))

    gig = ev["giggle"]
    if t < gig:
        A.paste_sprite(img, A.rohan_sprite("sit", expr="neutral"), view, 262,
                       1700 + 1.3 * math.sin(t * 2.2), 850)
    else:
        jt = t - gig
        jolt = abs(12.0 * math.exp(-jt * 7.0) * math.sin(jt * 42.0))
        A.paste_sprite(img, A.rohan_sprite("sit", expr="scared", eyes="wide", mouth="fear"), view,
                       262, 1700 - 4.0 - jolt * 0.3, 850)

    # doll dimly visible in the dark gap
    A.paste_sprite(img, A.doll_sprite(), view, A.DOLL_HOME[0], A.DOLL_HOME[1], 104, brightness=0.8)

    # two pale eyes glowing in the gap from the very first frame, then a small
    # hand slides out on the floor when the giggle comes
    if t >= 0.0:
        ep = max(0.72 * ease(prog(t, 0.02, 0.55)), ease(prog(t, gig - 0.08, gig + 0.28)))
        blink = 1.0 if (t * 1.25) % 1.0 > 0.10 else 0.25
        A.draw_dots(img, view, [(498, 1410), (534, 1410)], 7.0, (196, 224, 252), 0.95 * ep * blink)
    hp = ease(prog(t, ev["hand0"], ev["hand1"]))
    if hp > 0.0:
        hx = lerp(474, 402, hp)
        hy = 1476
        A.paste_limb(img, view, (534, 1456), (hx, hy), 20, A.CH_SKIN, ow_world=5)
        A.paste_hand(img, view, (hx, hy), 15, fill=A.CH_SKIN, fingers=True, angle=205)

    gx, gy = view.pt(514, 1408)
    img = A.flashlight_cone(img, gx, gy, 140 * view.s, 0.08 + 0.08 * ease(prog(t, gig, gig + 0.5)))
    fade = 0.55 * (1.0 - prog(t, 0.0, 0.30))
    return finish(img, t, ctx, fade=fade, fog=0.42, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 2 - But Chizu, his little sister, died a year ago (push to her photo)
# ---------------------------------------------------------------------------

def shot_2(t, ctx):
    d = ctx["dur"]
    ev = events(2, ctx)
    z = ease(prog(t, ev["zoom0"], d - 0.30))
    view = A.V(lerp(112, A.PHOTO_C[0] - 150, z), lerp(640, A.PHOTO_C[1] - 267, z), lerp(700, 300, z))
    img = base_room(view, door=0.0)
    img = A.warm_light(img, 0.20 * (1 - z) + 0.06)

    if z < 0.92:
        A.paste_sprite(img, A.rohan_sprite("sit", expr="scared", eyes="wide", mouth="small"), view,
                       262, 1700, 850, alpha=1.0 - 0.45 * z)

    glow = ease(prog(t, ev["hit"] - 0.25, ev["hit"] + 0.35))
    fx, fy = view.pt(*A.PHOTO_C)
    img = A.flashlight_cone(img, fx, fy, 170 * view.s + 60, 0.10 + 0.30 * glow)
    flash = 0.10 * glow * (0.6 + 0.4 * math.sin(t * 9.0))
    return finish(img, t, ctx, flash=flash, fog=lerp(0.42, 0.30, z), vig=0.96)


# ---------------------------------------------------------------------------
# Shot 3 - A whisper from under the bed: "Bhaiya..."
# ---------------------------------------------------------------------------

def shot_3(t, ctx):
    d = ctx["dur"]
    ev = events(3, ctx)
    u = ease(t / d)
    view = A.V(lerp(150, 300, u), lerp(980, 1128, u), lerp(700, 430, u))
    img = base_room(view, door=0.0)
    img = A.warm_light(img, 0.18)
    A.paste_sprite(img, A.rohan_sprite("sit", expr="scared", eyes="wide", mouth="small"), view, 262, 1700, 850)
    A.paste_sprite(img, A.doll_sprite(), view, A.DOLL_HOME[0], A.DOLL_HOME[1], 104, brightness=0.8)

    fp = ease(prog(t, ev["face0"], ev["face1"]))
    if fp > 0.0:
        A.paste_sprite(img, A.chizu_sprite("peek"), view, 498 + 1.6 * math.sin(t * 2.0),
                       1456, 124, alpha=fp, tint=(0.84, 0.92, 1.08))
    hp = ease(prog(t, ev["hand0"], ev["hand1"]))
    if hp > 0.0:
        hx = lerp(566, 428, hp)
        hy = 1478
        A.paste_limb(img, view, (566, 1458), (hx, hy), 20, A.CH_SKIN, ow_world=5)
        A.paste_hand(img, view, (hx, hy), 15, fill=A.CH_SKIN, fingers=True, angle=200)

    gx, gy = view.pt(498, 1400)
    img = A.flashlight_cone(img, gx, gy, 170 * view.s, 0.08 + 0.14 * fp)
    return finish(img, t, ctx, fog=0.40, vig=0.96)


# ---------------------------------------------------------------------------
# Shot 4 - Rohan turns his phone torch on and looks under the bed
# ---------------------------------------------------------------------------

def shot_4(t, ctx):
    d = ctx["dur"]
    ev = events(4, ctx)
    u = ease(t / d)
    view = A.V(lerp(96, 190, u), lerp(930, 1000, u), lerp(700, 580, u))
    img = base_room(view, door=0.0)
    img = A.warm_light(img, 0.16)

    tp = ease(prog(t, ev["torch"], ev["torch"] + 0.35))
    lean = ease(prog(t, ev["peek0"], ev["peek0"] + 0.6))
    cx = lerp(300, 356, lean)
    feet, H = 1740.0, 800.0
    expr = "scared" if t >= ev["torch"] - 0.05 else "neutral"
    A.paste_sprite(img, A.rohan_sprite("sit", expr=expr, eyes="wide" if t >= ev["torch"] else "open",
                                       mouth="fear" if t >= ev["peek0"] else "small"),
                   view, cx, feet, H)

    shoulder = hero_pt(cx, feet, H, 330, 462)
    rest = hero_pt(cx, feet, H, 420, 706)
    aim = (cx + 190, 1326 - 10 * lean)
    ap = ease(prog(t, ev["torch"], ev["torch"] + 0.45))
    hand = (lerp(rest[0], aim[0], ap), lerp(rest[1], aim[1], ap))
    A.paste_arm(img, view, shoulder, hand, H_world=H, bend=-18, hand_angle=60)

    # phone body (torch off -> bright screen)
    A.paste_rect_sprite(img, A.phone_sprite("light" if tp > 0.02 else "off"), view,
                        hand[0] - 16, hand[1] - 38, 34, 68, angle=-18)

    # the lit gap: Chizu peeks out, the doll lies beside her
    if tp > 0.01:
        A.paste_sprite(img, A.chizu_sprite("peek"), view, 484, 1456, 124,
                       alpha=0.25 + 0.75 * tp, tint=(0.84, 0.92, 1.08))
        A.light_beam(img, view, (hand[0], hand[1] + 6), (480, 1440), 8, 140,
                     0.46 * tp * (0.92 + 0.08 * math.sin(t * 31)))
    fx, fy = view.pt(484, 1420)
    img = A.flashlight_cone(img, fx, fy, 190 * view.s, 0.24 * tp)
    if lean > 0.0 and tp > 0.01:
        A.draw_dots(img, view, [(470, 1410), (500, 1410)], 5.4, (196, 224, 252), 0.9 * tp)
    return finish(img, t, ctx, fog=0.40, vig=0.96)


# ---------------------------------------------------------------------------
# Shot 5 - Under the bed: Chizu sits there, crying
# ---------------------------------------------------------------------------

def shot_5(t, ctx):
    d = ctx["dur"]
    ev = events(5, ctx)
    u = ease(t / d)
    view = A.V(lerp(110, 214, u), lerp(640, 872, u), lerp(760, 520, u))
    img = A.bg_crop("gap", view)

    cx, feet, H = 470.0, 1624.0, 450.0
    bob = 1.6 * math.sin(t * 1.6)
    # doll beside her
    A.paste_sprite(img, A.doll_sprite(), view, 656, 1610, 152, brightness=0.94)
    # Chizu sits, hugging her knees
    A.paste_sprite(img, A.chizu_sprite("sit"), view, cx, feet + bob, H, tint=(0.84, 0.92, 1.08))
    # tear glints when she lifts her eyes
    eyes = ev["eyes"]
    if t > eyes - 0.35:
        ep = ease(prog(t, eyes - 0.35, eyes + 0.15))
        t1 = chizu_pt(cx, feet + bob, H, 130, 151)
        t2 = chizu_pt(cx, feet + bob, H, 177, 153)
        A.draw_dots(img, view, [t1, t2], 4.6, (168, 214, 252), 0.95 * ep)

    # torch light from the gap mouth (right)
    tx, ty = view.pt(470, 1330)
    img = A.flashlight_cone(img, tx, ty, 640 * view.s / 2.0, 0.34 + 0.03 * math.sin(t * 10.0))
    A.light_beam(img, view, (1090, 1500), (470, 1430), 150, 320, 0.32)
    return finish(img, t, ctx, fog=0.36, vig=0.98)


# ---------------------------------------------------------------------------
# Shot 6 - Finger on the lips ("shhh") and she pulls Rohan under the bed
# ---------------------------------------------------------------------------

def shot_6(t, ctx):
    d = ctx["dur"]
    ev = events(6, ctx)
    u = ease(t / d)
    view = A.V(lerp(250, 228, u), lerp(800, 800, u), lerp(500, 610, u))
    img = A.bg_crop("gap", view)

    sh = ease(prog(t, ev["finger0"], ev["finger1"]))
    pp = ease(prog(t, ev["pull0"] + 0.04, ev["pull1"]))

    # Rohan pulled in head-first from the gap mouth (right)
    if pp > 0.0:
        rx = lerp(1120, 610, pp)
        shake = 8.0 * math.sin(t * 46.0) * pp
        A.paste_rect_sprite(img, A.rohan_sprite("lying_open", mouth="fear"), view,
                            rx, 1588 + shake * 0.4, 440, 262)

    # Chizu: sit -> shush
    if sh < 0.99:
        A.paste_sprite(img, A.chizu_sprite("sit"), view, 470, 1624, 450, tint=(0.84, 0.92, 1.08),
                       alpha=1.0 - sh)
    if sh > 0.01:
        A.paste_sprite(img, A.chizu_sprite("shush"), view, 470, 1624, 450, tint=(0.84, 0.92, 1.08),
                       alpha=sh)

    # Rohan's arm reaches in from the right before the pull
    ap = ease(prog(t, ev["pull0"] - 0.38, ev["pull0"]))
    if ap > 0.0 and pp < 0.35:
        hand = (lerp(1100, 560, ap), 1486)
        A.paste_limb(img, view, (1040, 1580), (lerp(980, 640, ap), 1520), 44, A.SHIRT, ow_world=7)
        A.paste_limb(img, view, (lerp(960, 620, ap), 1520), hand, 32, A.SKIN, ow_world=7)
        A.paste_hand(img, view, hand, 25, fill=A.SKIN, fingers=True, angle=190)
        # Chizu's hand grabbing his
        A.paste_limb(img, view, chizu_pt(470, 1624, 450, 104, 344), (hand[0] + 14, hand[1] - 4), 20, A.CH_SKIN, ow_world=5)

    img = A.flashlight_cone(img, *view.pt(470, 1400), 480 * view.s / 2.0, 0.20)
    A.light_beam(img, view, (1090, 1500), (470, 1430), 150, 280, 0.24)
    flash = 0.12 * math.sin(pp * math.pi) if pp > 0 else 0.0
    return finish(img, t, ctx, flash=flash, fog=0.36, vig=0.98)


# ---------------------------------------------------------------------------
# Shot 7 - The door opens by itself and the black woman comes in
# ---------------------------------------------------------------------------

def shot_7(t, ctx):
    d = ctx["dur"]
    ev = events(7, ctx)
    u = ease(t / d)
    view = A.V(lerp(206, 248, u), lerp(520, 560, u), lerp(850, 770, u))
    op = ease(prog(t, ev["open0"], ev["open1"]))
    img = base_room(view, door=op)
    img = A.warm_light(img, 0.15)
    A.paste_sprite(img, A.doll_sprite(), view, A.DOLL_HOME[0], A.DOLL_HOME[1], 104, brightness=0.75)

    # a cold glow spills out of the opened corridor
    if op > 0.02:
        dx, dy = view.pt(680, 1120)
        img = A.flashlight_cone(img, dx, dy, 220 * view.s, 0.26 * op)

    # Kali glides in through the doorway
    en = ease(prog(t, ev["enter0"], ev["enter1"]))
    if t >= ev["enter0"] - 0.02:
        kcx = lerp(682, 640, en)
        kfeet = lerp(1452, 1574, en)
        kH = lerp(560, 800, en)
        a = min(1.0, (t - ev["enter0"] + 0.05) / 0.28)
        A.puddle(img, view, kcx, kfeet + 6, 150 + 80 * en, 0.34 * a)
        A.paste_sprite(img, A.kali_sprite("stand"), view, kcx + 3 * math.sin(t * 1.8), kfeet, kH,
                       alpha=a, tint=(0.86, 0.92, 1.06))
        A.drips(img, view, kcx, kfeet, kH, t, alpha=a)
    return finish(img, t, ctx, fog=0.44, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 8 - Her wet hair touched the floor. She went straight to the bed.
# ---------------------------------------------------------------------------

def shot_8(t, ctx):
    d = ctx["dur"]
    ev = events(8, ctx)
    m = ease(prog(t, ev["move0"], ev["move1"]))
    view = A.V(lerp(120, 170, m), lerp(690, 736, m), lerp(860, 780, m))
    img = base_room(view, door=1.0)
    img = A.warm_light(img, 0.13)
    A.paste_sprite(img, A.doll_sprite(), view, A.DOLL_HOME[0], A.DOLL_HOME[1], 104, brightness=0.7)

    kcx = lerp(900, 596, m)
    kfeet = lerp(1516, 1604, m)
    kH = lerp(760, 840, m)
    # wet trail on the floor behind her
    A.puddle(img, view, lerp(900, 760, m), 1540, 130, 0.20)
    A.puddle(img, view, kcx, kfeet + 8, 190, 0.34)
    A.paste_sprite(img, A.kali_sprite("stand"), view, kcx + 4 * math.sin(t * 1.7), kfeet, kH,
                   tint=(0.84, 0.92, 1.08))
    A.drips(img, view, kcx, kfeet, kH, t, rate=1.25)
    # tiny eyes still hiding in the gap
    A.draw_dots(img, view, [(470, 1410), (504, 1410)], 5.6, (180, 210, 244), 0.75)
    dx, dy = view.pt(660, 1180)
    img = A.flashlight_cone(img, dx, dy, 230 * view.s, 0.18)
    return finish(img, t, ctx, fog=0.46, vig=0.95)


# ---------------------------------------------------------------------------
# Shot 9 - Last year too, this same woman dragged Chizu out from under the bed
# ---------------------------------------------------------------------------

def shot_9(t, ctx):
    d = ctx["dur"]
    ev = events(9, ctx)
    u = ease(t / d)
    view = A.V(lerp(70, 138, u), lerp(560, 600, u), lerp(910, 800, u))
    img = A.bg_crop("gap", view)

    # Rohan lying, shaking; Chizu beside his head
    shake = 2.5 * math.sin(t * 30.0) * ease(prog(t, ev["peek0"], ev["peek0"] + 0.6))
    A.paste_rect_sprite(img, rohan_lying("fear"), view, 64 + shake, 1512, 470, 278)
    A.paste_sprite(img, A.chizu_sprite("sit"), view, 606, 1626, 430, tint=(0.84, 0.92, 1.08))
    t1 = chizu_pt(606, 1626, 430, 130, 151)
    t2 = chizu_pt(606, 1626, 430, 177, 153)
    A.draw_dots(img, view, [t1, t2], 4.4, (168, 214, 252), 0.90)

    # Kali peeks into the gap from the right
    pk = ease(prog(t, ev["peek0"], ev["peek1"]))
    if pk > 0.0:
        kcx = lerp(1020, 836, pk)
        A.paste_sprite(img, A.kali_sprite("peek"), view, kcx, 1642, 370 * pk + 30,
                       flip=True, tint=(0.86, 0.92, 1.06))
        A.puddle(img, view, kcx - 40, 1650, 180, 0.22 * pk)

    # her long arm reaches across the floor
    hp = ease(prog(t, ev["hand0"], ev["hand1"]))
    if hp > 0.0:
        sx, sy = 760.0, 1552.0
        hx = lerp(760, 548, hp)
        hy = 1586 + 20 * math.sin(hp * math.pi)
        mid = ((sx + hx) / 2.0, (sy + hy) / 2.0 - 34)
        A.paste_limb(img, view, (sx, sy), mid, 36, A.KS_SKIN, ow_world=7)
        A.paste_limb(img, view, mid, (hx, hy), 32, A.KS_SKIN, ow_world=7)
        A.paste_hand(img, view, (hx, hy), 30, fill=A.KS_SKIN, fingers=True, angle=188)

    img = A.flashlight_cone(img, *view.pt(420, 1450), 540 * view.s / 2.0, 0.18 + 0.03 * math.sin(t * 9.0))
    return finish(img, t, ctx, fog=0.38, vig=0.98)


# ---------------------------------------------------------------------------
# Shot 10 - Now she bent down and her cold hand came under the bed again
# ---------------------------------------------------------------------------

def shot_10(t, ctx):
    d = ctx["dur"]
    ev = events(10, ctx)
    u = ease(t / d)
    view = A.V(lerp(228, 286, u), lerp(690, 756, u), lerp(664, 556, u))
    img = A.bg_crop("gap", view)

    A.paste_rect_sprite(img, rohan_lying("fear"), view, 64 + 2.0 * math.sin(t * 30.0), 1512, 470, 278)
    A.paste_sprite(img, A.chizu_sprite("sit"), view, 606, 1626, 430, tint=(0.84, 0.92, 1.08))

    # she lowers herself to the floor
    b = ease(prog(t, ev["bend"], ev["bend"] + 0.8))
    A.paste_sprite(img, A.kali_sprite("peek"), view, lerp(930, 872, b), lerp(1622, 1660, b),
                   lerp(330, 412, b), flip=True, tint=(0.86, 0.92, 1.06))
    A.puddle(img, view, 840, 1672, 190, 0.24)

    # her arm crawls in
    hp = ease(prog(t, ev["hand0"], ev["hand1"]))
    if hp > 0.0:
        sx, sy = 800.0, 1536.0
        hx = lerp(720, 492, hp)
        hy = lerp(1548, 1612, hp) + 18 * math.sin(hp * math.pi)
        mid = ((sx + hx) / 2.0, (sy + hy) / 2.0 - 42)
        A.paste_limb(img, view, (sx, sy), mid, 38, A.KS_SKIN, ow_world=7)
        A.paste_limb(img, view, mid, (hx, hy), 32, A.KS_SKIN, ow_world=7)
        A.paste_hand(img, view, (hx, hy), 32, fill=A.KS_SKIN, fingers=True, angle=196)
        A.flashlight_cone(img, *view.pt(hx, hy), 240 * view.s, 0.20 * hp)

    gx, gy = view.pt(640, 1300)
    img = A.flashlight_cone(img, gx, gy, 420 * view.s / 2.0, 0.16)
    flash = 0.14 * math.exp(-max(0.0, t - ev["hand1"]) * 10) if t >= ev["hand1"] else 0.0
    return finish(img, t, ctx, flash=flash, fog=0.38, vig=0.98)


# ---------------------------------------------------------------------------
# Shot 11 - Chizu covered Rohan's mouth, and gave herself to that hand
# ---------------------------------------------------------------------------

def shot_11(t, ctx):
    d = ctx["dur"]
    ev = events(11, ctx)
    u = ease(t / d)
    view = A.V(lerp(200, 236, u), lerp(720, 760, u), lerp(724, 650, u))
    img = A.bg_crop("gap", view)

    # Rohan on the floor, screaming silently
    A.paste_rect_sprite(img, rohan_lying("scream"), view, 64 + 1.8 * math.sin(t * 32.0), 1512, 470, 278)

    # Rohan's arm reaching after her
    rp = ease(prog(t, ev["cover"] + 0.10, ev["go0"] + 0.35))
    if rp > 0.0:
        hx = lerp(430, 660, rp)
        hy = lerp(1566, 1620, rp)
        A.paste_limb(img, view, (360, 1610), (hx, hy), 42, A.SHIRT, ow_world=7)
        A.paste_hand(img, view, (hx, hy), 24, fill=A.SKIN, fingers=True, angle=0)

    # Chizu: covers his mouth, then crawls to the waiting hand
    go = ease(prog(t, ev["go0"], ev["go1"]))
    ccx = lerp(606, 806, go)
    cfeet = lerp(1626, 1638, go) - 12 * math.sin(go * math.pi)
    cH = lerp(430, 370, go)
    A.paste_sprite(img, A.chizu_sprite("sit"), view, ccx, cfeet, cH, tint=(0.84, 0.92, 1.08))
    cv = ease(prog(t, ev["cover"], ev["cover"] + 0.32))
    if cv > 0.0:
        mouth_pt = (446.0, 1592.0)
        sh = chizu_pt(ccx, cfeet, cH, 108, 330)
        hand = (lerp(sh[0], mouth_pt[0], cv), lerp(sh[1], mouth_pt[1], cv))
        A.paste_limb(img, view, sh, hand, 20, A.CH_SKIN, ow_world=5)
        A.paste_hand(img, view, hand, 22, fill=A.CH_SKIN, fingers=True, angle=180)
        t1 = chizu_pt(ccx, cfeet, cH, 130, 151)
        t2 = chizu_pt(ccx, cfeet, cH, 177, 153)
        A.draw_dots(img, view, [t1, t2], 4.2, (168, 214, 252), 0.9)

    # Kali's head + the hand that takes Chizu
    A.paste_sprite(img, A.kali_sprite("peek"), view, 900, 1662, 420, flip=True, tint=(0.86, 0.92, 1.06))
    grip = ease(prog(t, ev["grip"] - 0.08, ev["grip"] + 0.10))
    hx = lerp(796, 742, go)
    hy = lerp(1578, 1610, go)
    mid = ((800 + hx) / 2.0, (1538 + hy) / 2.0 - 40)
    A.paste_limb(img, view, (800, 1538), mid, 38, A.KS_SKIN, ow_world=7)
    A.paste_limb(img, view, mid, (hx, hy), 32, A.KS_SKIN, ow_world=7)
    A.paste_hand(img, view, (hx, hy), 32 + 5 * grip, fill=A.KS_SKIN, fingers=True,
                 angle=lerp(190, 150, grip))

    gx, gy = view.pt(640, 1320)
    img = A.flashlight_cone(img, gx, gy, 440 * view.s / 2.0, 0.16)
    flash = 0.22 * math.exp(-max(0.0, t - ev["grip"]) * 9) if t >= ev["grip"] else 0.0
    return finish(img, t, ctx, flash=flash, fog=0.38, vig=0.98)


# ---------------------------------------------------------------------------
# Shot 12 - The black woman dragged her away; the door slammed shut
# ---------------------------------------------------------------------------

def shot_12(t, ctx):
    d = ctx["dur"]
    ev = events(12, ctx)
    u = ease(t / d)
    sl = ev["slam"]
    after = max(0.0, t - sl)
    shk = 10.0 * math.exp(-after * 7.0) * math.sin(after * 44.0) if t >= sl else 0.0
    door_op = 1.0 - ease(prog(t, sl - 0.10, sl + 0.02))
    view = A.V(lerp(70, 150, u) + shk, lerp(520, 600, u), lerp(940, 820, u))
    img = base_room(view, door=door_op)
    img = A.warm_light(img, 0.14)

    # Rohan's eyes watching from the dark gap, then gone
    ep = 1.0 - ease(prog(t, ev["drag0"], ev["drag0"] + 0.45))
    if ep > 0.02:
        A.draw_dots(img, view, [(486, 1408), (520, 1408)], 6.4, (196, 222, 250), 0.9 * ep)

    m = ease(prog(t, ev["drag0"], ev["drag1"]))
    kcx = lerp(430, 700, m)
    kfeet = lerp(1584, 1500, m)
    kH = lerp(800, 660, m)
    fade = ease(prog(t, ev["drag1"] - 0.24, ev["drag1"] + 0.12))
    if fade < 0.99:
        A.puddle(img, view, kcx, kfeet + 6, 190, 0.32 * (1 - fade))
        A.paste_sprite(img, A.kali_sprite("stand"), view, kcx, kfeet, kH, alpha=1.0 - fade,
                       tint=(0.84, 0.92, 1.08))
        # Chizu dragged beside her (tilted, dimming)
        ccx = kcx + lerp(98, 58, m)
        A.paste_sprite_rot(img, A.chizu_sprite("stand"), view, ccx, kfeet - 18, lerp(320, 250, m),
                           angle=lerp(-12, -26, m), alpha=0.84 * (1 - fade), tint=(0.84, 0.92, 1.08))
        # her arm holding Chizu's wrist
        A.paste_limb(img, view, kali_pt(kcx, kfeet, kH, 300, 672), (ccx - 26, kfeet - kH * 0.40),
                     26, A.KS_SKIN, ow_world=6)
        A.drips(img, view, kcx, kfeet, kH, t, alpha=1 - fade)

    if t >= sl:
        img = A.flash_white(img, 0.16 * math.exp(-after * 14))
    return finish(img, t, ctx, fog=0.46, vig=0.94)


# ---------------------------------------------------------------------------
# Shot 13 - Rohan crawls out; the phone says "Chizu"; the giggle returns
# ---------------------------------------------------------------------------

def shot_13(t, ctx):
    ev = ctx["ev"]
    d = ctx["dur"]
    cutA, cutB = ev["cutA"], ev["cutB"]
    out0, out1 = ev["out0"], ev["out1"]
    gig2, h0, h1 = ev["gig2"], ev["hand0"], ev["hand1"]

    if t < cutA:
        # ---- Part A: he crawls out, the doll lies there, the phone lights up ----
        uA = ease(prog(t, 0.0, cutA))
        zoom = ease(prog(t, ev["name0"] - 0.35, ev["name0"] + 0.80))
        view = A.V(lerp(lerp(96, 214, uA), 330, zoom), lerp(lerp(890, 980, uA), 1066, zoom),
                   lerp(lerp(760, 600, uA), 490, zoom))
        img = base_room(view, door=0.0)
        img = A.warm_light(img, 0.17)

        if t < out0:
            A.draw_dots(img, view, [(462, 1410), (496, 1410)], 6.0, (196, 224, 252),
                        0.9 + 0.1 * math.sin(t * 10.0))
        elif t < out1:
            p = ease(prog(t, out0, out1))
            rx = lerp(540, 118, p)
            A.paste_rect_sprite(img, rohan_lying("fear"), view, rx, 1508 + 4 * math.sin(t * 28.0) * p, 470, 278)
        else:
            p = ease(prog(t, out1, out1 + 0.35))
            if p < 1.0:
                rx = lerp(118, 86, p)
                A.paste_rect_sprite(img, rohan_lying("fear"), view, rx, 1508, 470, 278, alpha=1.0 - p)
            A.paste_sprite(img, A.rohan_sprite("sit", expr="scared", eyes="wide", mouth="small"), view,
                           396, 1742, 800, alpha=p)

        # doll on the floor at the mouth of the gap
        A.paste_sprite(img, A.doll_sprite(), view, 636, 1500, 120)

        # phone on the floor beside him
        call = t >= ev["phone0"]
        buzz = 2.5 * math.sin(t * 38.0) if call else 0.0
        A.paste_rect_sprite(img, A.phone_sprite("call" if call else "dim"), view,
                            600 + buzz * 0.6, 1638, 96, 186, angle=-6)
        if call:
            ph = ease(prog(t, ev["phone0"], ev["phone0"] + 0.35))
            gx, gy = view.pt(600, 1724)
            img = A.flashlight_cone(img, gx, gy, 200 * view.s, 0.38 * ph * (0.9 + 0.1 * math.sin(t * 24.0)))
            img = A.tint_screen_light(img, 0.10 * ph)

        fade = 0.6 * (1.0 - prog(t, 0.0, 0.28))
        return finish(img, t, ctx, fade=fade, fog=0.42, vig=0.96)

    # ---- Part B: the loop - the phone still rings, the giggle comes back ----
    uB = ease(prog(t, cutA, cutB))
    view = A.V(lerp(150, 196, uB), lerp(972, 1010, uB), lerp(620, 560, uB))
    img = base_room(view, door=0.0)
    img = A.warm_light(img, 0.16)

    jit = 2.6 * math.sin(t * 40.0) if gig2 <= t < gig2 + 0.55 else 0.0
    A.paste_sprite(img, A.rohan_sprite("sit", expr="scared", eyes="wide", mouth="small"), view,
                   396 + jit, 1742, 800)

    # phone still ringing and glowing
    buzz = 2.5 * math.sin(t * 38.0)
    A.paste_rect_sprite(img, A.phone_sprite("call"), view, 600 + buzz * 0.6, 1638, 96, 186, angle=-6)
    gx, gy = view.pt(600, 1724)
    img = A.flashlight_cone(img, gx, gy, 190 * view.s, 0.34 * (0.9 + 0.1 * math.sin(t * 24.0)))

    # the doll is pulled back under the bed
    dp = ease(prog(t, h1, h1 + 0.62))
    dx_ = lerp(636, 562, dp)
    dy_ = lerp(1500, 1452, dp)
    A.paste_sprite(img, A.doll_sprite(), view, dx_, dy_, 120 - 22 * dp,
                   alpha=max(0.0, 1.0 - 1.05 * dp), brightness=0.92)

    # two pale eyes + a small hand in the gap
    if t >= gig2 - 0.22:
        ep = ease(prog(t, gig2 - 0.22, gig2 + 0.20))
        blink = 1.0 if (t * 1.5) % 1.0 > 0.10 else 0.3
        A.draw_dots(img, view, [(548, 1408), (584, 1408)], 6.2, (196, 224, 252), 0.95 * ep * blink)
    hp = ease(prog(t, h0, h1))
    if hp > 0.0 and dp < 0.98:
        hx = lerp(606, 646, hp)
        hy = lerp(1436, 1492, hp)
        A.paste_limb(img, view, (606, 1422), (hx, hy), 20, A.CH_SKIN, ow_world=5)
        A.paste_hand(img, view, (hx, hy), 15, fill=A.CH_SKIN, fingers=True, angle=90)
    gx2, gy2 = view.pt(566, 1422)
    img = A.flashlight_cone(img, gx2, gy2, 80 * view.s, 0.14 * ease(prog(t, gig2, gig2 + 0.4)))

    fade = 0.97 * prog(t, d - 1.55, d - 0.18)
    return finish(img, t, ctx, fade=fade, fog=0.44, vig=0.95)


SCENES = {1: shot_1, 2: shot_2, 3: shot_3, 4: shot_4, 5: shot_5, 6: shot_6, 7: shot_7,
          8: shot_8, 9: shot_9, 10: shot_10, 11: shot_11, 12: shot_12, 13: shot_13}


def render_frame(no: int, t: float, ctx: dict) -> Image.Image:
    return SCENES[no](t, ctx)
