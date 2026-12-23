"""Atmosphere + finishing FX for the Basant Talkies films.

Everything is code-drawn with Pillow/numpy: soft baked lights, light beams,
drifting dust motes, bright bloom, film grain and colour grade.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
RENDER_SCALE = 2.0 / 3.0
RW, RH = int(W * RENDER_SCALE), int(H * RENDER_SCALE)

_GRAD = None


def _radial() -> Image.Image:
    global _GRAD
    if _GRAD is None:
        # smooth circular falloff: 255 at centre, exactly 0 at the bounding circle
        yy, xx = np.mgrid[-1:1:256j, -1:1:256j].astype(np.float32)
        r = np.sqrt(xx * xx + yy * yy)
        _GRAD = Image.fromarray((np.clip(1.0 - r, 0.0, 1.0) ** 1.7 * 255.0).astype(np.uint8))
    return _GRAD


def add_light(img: Image.Image, cx: float, cy: float, rx: float, ry: float, color, strength: float = 0.6) -> None:
    """Soft baked light blob (works on any RGB image size, raw pixel coords)."""
    if rx <= 0 or ry <= 0 or strength <= 0:
        return
    w, h = max(2, int(rx * 2)), max(2, int(ry * 2))
    m = _radial().resize((w, h), Image.BILINEAR)
    mask = Image.new("L", img.size, 0)
    mask.paste(m, (int(cx - rx), int(cy - ry)))
    if strength < 1.0:
        mask = mask.point(lambda v: int(v * strength))
    img.paste(Image.new("RGB", img.size, color), mask=mask)


def texture(img: Image.Image, amount: float = 6.0, seed: int = 11) -> Image.Image:
    """Static fine grain baked into a background so flat fills are not flat."""
    rng = np.random.default_rng(seed)
    a = np.asarray(img.convert("RGB"), dtype=np.float32)
    n = rng.normal(0.0, amount, a.shape[:2]).astype(np.float32)[:, :, None]
    # gentle fine mottling (plaster / dust feel), no visible blocks
    small = rng.normal(0.0, amount * 0.55, (a.shape[0] // 3 + 2, a.shape[1] // 3 + 2)).astype(np.float32)
    mot = np.asarray(Image.fromarray(small).resize((a.shape[1], a.shape[0]), Image.BILINEAR), dtype=np.float32)
    a = a + n + mot[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def light_poly(frame: Image.Image, pts, color, blur: float = 36.0, strength: float = 0.35) -> None:
    """Tinted translucent light shaft (after blur)."""
    if strength <= 0:
        return
    lay = Image.new("L", frame.size, 0)
    ImageDraw.Draw(lay).polygon([(float(x), float(y)) for x, y in pts], fill=int(255 * min(1.0, strength)))
    lay = lay.filter(ImageFilter.GaussianBlur(blur))
    frame.paste(Image.new("RGB", frame.size, color), mask=lay)


def motes(frame: Image.Image, t: float, n: int = 26, seed: int = 7, box=None, color=(255, 236, 200),
          alpha: float = 0.30, spread: float = 34.0) -> None:
    """Slow drifting dust specks catching the light."""
    rng = random.Random(seed)
    x0, y0, x1, y1 = box or (0, 0, RW, RH)
    lay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    span = max(1.0, y1 - y0)
    for _ in range(n):
        bx = rng.uniform(x0, x1)
        by = rng.uniform(y0, y1)
        sp = rng.uniform(0.12, 0.45)
        ph = rng.uniform(0.0, 6.283)
        r = rng.uniform(1.1, 3.4)
        drift = rng.uniform(6.0, 22.0)
        x = bx + spread * math.sin(t * sp + ph) + 0.4 * spread * math.sin(t * sp * 2.7 + ph * 1.7)
        y = y0 + ((by - y0 - drift * t) % span)
        tw = 0.55 + 0.45 * math.sin(t * rng.uniform(1.0, 2.6) + ph)
        a = int(255 * alpha * max(0.0, tw))
        if a <= 2:
            continue
        d.ellipse((x - r, y - r, x + r, y + r), fill=(color[0], color[1], color[2], a))
    frame.paste(lay, (0, 0), lay)


_GRAIN = {}


def _grain_field(t: float) -> np.ndarray:
    idx = int(t * 14.0) % 6
    arr = _GRAIN.get(idx)
    if arr is None:
        rng = np.random.default_rng(200 + idx)
        small = rng.normal(0.0, 1.0, (RH // 2 + 1, RW // 2 + 1)).astype(np.float32)
        arr = np.repeat(np.repeat(small, 2, axis=0), 2, axis=1)[:RH, :RW]
        _GRAIN[idx] = arr
    return arr


def finish(img: Image.Image, t: float, grain: float = 5.0, bloom: float = 0.30, tint=(1.0, 1.0, 1.0),
           bloom_cut: float = 150.0, lift: float = 0.0) -> Image.Image:
    """Final frame pass: bloom on bright areas, colour tint, film grain."""
    if img.size != (RW, RH):
        img = img.resize((RW, RH), Image.LANCZOS)
    a = np.asarray(img.convert("RGB"), dtype=np.float32)
    if bloom > 0:
        small = img.convert("RGB").resize((RW // 4, RH // 4), Image.BILINEAR)
        s = np.asarray(small, dtype=np.float32)
        mx = s.max(axis=2, keepdims=True)
        bp = np.clip((mx - bloom_cut) / max(1.0, 255.0 - bloom_cut), 0.0, 1.0) * s
        bi = Image.fromarray(np.clip(bp, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4.5))
        up = np.asarray(bi.resize((RW, RH), Image.BILINEAR), dtype=np.float32)
        a = a + up * (bloom * 1.7)
    if tint != (1.0, 1.0, 1.0):
        a = a * np.asarray(tint, dtype=np.float32)
    if lift:
        a = a + lift
    if grain > 0:
        a = a + _grain_field(t)[:, :, None] * grain
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def screen_haze(frame: Image.Image, x: float, y: float, rx: float, ry: float, color=(190, 220, 226),
                strength: float = 0.16) -> None:
    """Soft tinted haze around a light source (uses paste mask, cheap)."""
    lay = Image.new("L", frame.size, 0)
    d = ImageDraw.Draw(lay)
    d.ellipse((x - rx, y - ry, x + rx, y + ry), fill=int(255 * min(1.0, strength)))
    lay = lay.filter(ImageFilter.GaussianBlur(max(rx, ry) * 0.5))
    frame.paste(Image.new("RGB", frame.size, color), mask=lay)


def grade(img: Image.Image, contrast: float = 1.0, sat: float = 1.0, tint=(1.0, 1.0, 1.0)) -> Image.Image:
    from PIL import ImageEnhance
    out = img
    if contrast != 1.0:
        out = ImageEnhance.Contrast(out).enhance(contrast)
    if sat != 1.0:
        out = ImageEnhance.Color(out).enhance(sat)
    if tint != (1.0, 1.0, 1.0):
        r, g, b = out.split()
        out = Image.merge("RGB", (r.point(lambda v: min(255, int(v * tint[0]))),
                                  g.point(lambda v: min(255, int(v * tint[1]))),
                                  b.point(lambda v: min(255, int(v * tint[2])))))
    return out


def scanlines(img: Image.Image, alpha: float = 0.10, step: int = 6) -> Image.Image:
    """Faint horizontal scanlines for CRT/old-projector feel."""
    a = np.asarray(img.convert("RGB"), dtype=np.float32)
    rows = np.ones(a.shape[0], dtype=np.float32)
    rows[::step] = 1.0 - alpha
    a = a * rows[:, None, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
