"""2D anime scene backgrounds + character cutouts.

Image providers: Cloudflare Workers AI FLUX (free daily tier) first, then
Pollinations (legacy keyless), then a dark PIL fallback.
"""
import base64
import io
import math
import random
import re
import threading
import time
from pathlib import Path
from urllib.parse import quote

import numpy as np
import requests
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from .settings import (
    CEL_SHADE,
    CLOUDFLARE_ACCOUNT_ID,
    CLOUDFLARE_API_TOKEN,
    CLOUDFLARE_IMAGE_MODEL,
    HEIGHT,
    IMAGE_MODEL,
    POLLINATIONS_API_KEY,
    WIDTH,
)

POLLINATIONS_URL = "https://image.pollinations.ai/prompt/{prompt}"
RETRY_WAITS = [5, 20, 40, 45, 60]
_ANIME_SESSION = None
_ANIME_LOCK = threading.Lock()


def provider() -> str:
    if CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN:
        return "cloudflare"
    return "pollinations"


def gap_seconds() -> float:
    if provider() == "cloudflare":
        return 0.6
    return 3.0 if POLLINATIONS_API_KEY else 44.0


def _fetch_cloudflare(prompt: str, out_path: Path, seed: int, log=print, attempts: int = 4) -> bool:
    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{CLOUDFLARE_ACCOUNT_ID}/ai/run/{CLOUDFLARE_IMAGE_MODEL}"
    )
    headers = {"Authorization": f"Bearer {CLOUDFLARE_API_TOKEN}"}
    last_note = ""
    for attempt in range(attempts):
        try:
            response = requests.post(
                url, headers=headers, json={"prompt": prompt, "steps": 4}, timeout=180
            )
            if response.status_code == 200:
                payload = response.json()
                b64 = (payload.get("result") or {}).get("image")
                if b64:
                    out_path.write_bytes(base64.b64decode(b64))
                    return True
                last_note = str(payload)[:200]
            else:
                last_note = f"HTTP {response.status_code} {response.text[:160]}"
        except Exception as exc:  # network hiccups
            last_note = str(exc)
        log(f"[image] cloudflare retry {attempt + 1}/{attempts}: {last_note}")
        time.sleep(RETRY_WAITS[min(attempt, len(RETRY_WAITS) - 1)])
    return False


def _fetch_pollinations(prompt: str, out_path: Path, seed: int, log=print, attempts: int = 6) -> bool:
    params = {
        "width": WIDTH,
        "height": HEIGHT,
        "seed": seed,
        "model": IMAGE_MODEL,
        "nologo": "true",
        "enhance": "false",
        "private": "true",
    }
    url = POLLINATIONS_URL.format(prompt=quote(prompt, safe=""))
    headers = {"User-Agent": "horror-shorts-bot/1.0"}
    if POLLINATIONS_API_KEY:
        headers["Authorization"] = f"Bearer {POLLINATIONS_API_KEY}"

    last_note = ""
    for attempt in range(attempts):
        try:
            response = requests.get(url, params=params, headers=headers, timeout=180)
        except requests.RequestException as exc:
            last_note = str(exc)
            log(f"[image] network error: {last_note}")
            time.sleep(RETRY_WAITS[min(attempt, len(RETRY_WAITS) - 1)])
            continue

        content_type = response.headers.get("content-type", "")
        if response.status_code == 200 and content_type.startswith("image") and len(response.content) > 5000:
            out_path.write_bytes(response.content)
            return True

        last_note = f"HTTP {response.status_code} {response.text[:140]}"
        log(f"[image] pollinations retry {attempt + 1}/{attempts}: {last_note}")
        hint = re.search(r"Retry after (\d+)", response.text)
        wait = min(90, int(hint.group(1)) + 3) if hint else RETRY_WAITS[min(attempt, len(RETRY_WAITS) - 1)]
        time.sleep(max(3, wait))

    log(f"[image] giving up on Pollinations: {last_note}")
    return False


def _generate_raw(prompt: str, raw_path: Path, seed: int, log=print) -> str | None:
    """Try each image provider. Returns the provider name that worked."""
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    if CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN:
        if _fetch_cloudflare(prompt, raw_path, seed, log=log):
            return "cloudflare"
        log("[image] Cloudflare failed, trying Pollinations")
    if _fetch_pollinations(prompt, raw_path, seed, log=log):
        return "pollinations"
    return None


def fallback_image(out_path: Path, seed: int) -> None:
    """Dark atmospheric placeholder, used only if every image provider fails."""
    rng = random.Random(seed)
    small = Image.new("RGB", (WIDTH // 8, HEIGHT // 8))
    pixels = small.load()
    w, h = small.size
    tint = rng.choice([(40, 8, 10), (20, 8, 35), (10, 20, 25)])
    for y in range(h):
        for x in range(w):
            dx = (x - w / 2) / (w / 2)
            dy = (y - h * 0.45) / (h / 2)
            dist = math.sqrt(dx * dx + dy * dy)
            glow = max(0.0, 1.0 - dist * 0.9)
            noise = rng.randint(0, 26)
            pixels[x, y] = (
                min(255, int(tint[0] * glow + noise)),
                min(255, int(tint[1] * glow + noise * 0.8)),
                min(255, int(tint[2] * glow + noise * 0.8)),
            )
    image = small.resize((WIDTH, HEIGHT), Image.BICUBIC).filter(ImageFilter.GaussianBlur(6))
    image.save(out_path, "JPEG", quality=88)


_vignette_cache: dict[tuple[int, int], Image.Image] = {}


def _vignette_mask(w: int, h: int) -> Image.Image:
    key = (w, h)
    if key in _vignette_cache:
        return _vignette_cache[key]
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xs - w / 2) / (w / 2)
    dy = (ys - h / 2) / (h / 2)
    dist = np.sqrt(dx * dx + dy * dy)
    alpha = np.clip((dist - 0.55) * 0.85, 0.0, 0.55)
    mask = Image.fromarray((alpha * 255).astype(np.uint8), mode="L")
    _vignette_cache[key] = mask
    return mask


def _stylize(im: Image.Image) -> Image.Image:
    """Flat cel-shaded 2D comic look + dark vignette."""
    if CEL_SHADE:
        sm = im.filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
        im = ImageOps.posterize(sm, 5)
        im = ImageEnhance.Color(im).enhance(1.18)
        im = ImageEnhance.Contrast(im).enhance(1.08)
    dark = Image.new("RGB", im.size, (6, 4, 10))
    im = Image.composite(dark, im, _vignette_mask(im.width, im.height))
    return im


def _to_vertical(im: Image.Image, strip_bottom: int = 0) -> Image.Image:
    """Crop/pad any image to 9:16 and scale to 1080x1920."""
    im = im.convert("RGB")
    w, h = im.size
    if strip_bottom:
        im = im.crop((0, 0, w, max(1, h - strip_bottom)))
        w, h = im.size
    target = WIDTH / HEIGHT
    if w / h > target:
        nw = int(h * target)
        left = (w - nw) // 2
        im = im.crop((left, 0, left + nw, h))
    else:
        nh = int(w / target)
        if nh < h:
            top = int((h - nh) * 0.42)
            im = im.crop((0, top, w, top + nh))
        else:
            canvas = Image.new("RGB", (w, nh), (8, 6, 12))
            canvas.paste(im, (0, (nh - h) // 2))
            im = canvas
    return im.resize((WIDTH, HEIGHT), Image.LANCZOS)


def make_scene_image(prompt: str, out_path: Path, seed: int, log=print) -> None:
    raw = out_path.with_suffix(".raw.jpg")
    used = _generate_raw(prompt, raw, seed, log=log)
    if used is None:
        log("[image] using dark fallback image")
        fallback_image(out_path, seed)
        return
    try:
        im = Image.open(raw)
        # Pollinations legacy adds a bottom-right watermark; crop it away.
        im = _to_vertical(im, strip_bottom=56 if used == "pollinations" else 0)
        im = _stylize(im)
        im.save(out_path, "JPEG", quality=93)
        log(f"[image] background ready ({used}, seed {seed})")
    except Exception as exc:
        log(f"[image] bad image from {used} ({exc}); using fallback")
        fallback_image(out_path, seed)


def _anime_session():
    global _ANIME_SESSION
    with _ANIME_LOCK:
        if _ANIME_SESSION is None:
            from rembg import new_session

            _ANIME_SESSION = new_session("isnet-anime")
    return _ANIME_SESSION


def make_sprite(prompt: str, out_path: Path, seed: int, log=print) -> Path | None:
    """Generate a 2D anime character cutout (transparent PNG) for animation."""
    raw = out_path.with_suffix(".raw.jpg")
    used = _generate_raw(prompt, raw, seed, log=log)
    if used is None:
        log("[sprite] image providers failed, skipping cutout")
        return None
    try:
        from rembg import remove

        im = Image.open(raw).convert("RGB")
        if used == "pollinations":
            w, h = im.size
            im = im.crop((0, 0, w, max(1, h - 56)))
        cut = remove(im, session=_anime_session())
        alpha = np.asarray(cut.getchannel("A")).astype(np.float32)
        # Remove the faint leftover background haze so only the character stays.
        alpha = np.clip((alpha - 40.0) * (255.0 / 215.0), 0.0, 255.0)
        cut.putalpha(Image.fromarray(alpha.astype(np.uint8)))
        coverage = float((alpha > 64).mean())
        if coverage < 0.035 or coverage > 0.85:
            log(f"[sprite] cutout rejected (coverage {coverage:.2f})")
            return None
        bbox = cut.getbbox()
        if bbox:
            pad = 6
            cut = cut.crop(
                (
                    max(0, bbox[0] - pad),
                    max(0, bbox[1] - pad),
                    min(cut.width, bbox[2] + pad),
                    min(cut.height, bbox[3] + pad),
                )
            )
        cut.save(out_path, "PNG")
        log(f"[sprite] cutout ready ({used}, coverage {coverage:.2f}, {cut.size[0]}x{cut.size[1]})")
        return out_path
    except Exception as exc:
        log(f"[sprite] cutout failed ({exc})")
        return None
