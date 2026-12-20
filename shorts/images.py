"""Scene images from Pollinations (free), with retry + dark fallback."""
import math
import random
import re
import time
from pathlib import Path
from urllib.parse import quote

import requests

from .settings import IMAGE_MODEL, HEIGHT, POLLINATIONS_API_KEY, WIDTH

POLLINATIONS_URL = "https://image.pollinations.ai/prompt/{prompt}"
RETRY_WAITS = [5, 20, 40, 45, 60]


def gap_seconds() -> float:
    # Without a key the free endpoint allows about one image per 45 seconds.
    return 3.0 if POLLINATIONS_API_KEY else 46.0


def fetch_image(prompt: str, out_path: Path, seed: int, log=print, attempts: int = 6) -> bool:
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
        log(f"[image] retry {attempt + 1}/{attempts}: {last_note}")
        hint = re.search(r"Retry after (\d+)", response.text)
        wait = min(90, int(hint.group(1)) + 3) if hint else RETRY_WAITS[min(attempt, len(RETRY_WAITS) - 1)]
        time.sleep(max(3, wait))

    log(f"[image] giving up on Pollinations: {last_note}")
    return False


def fallback_image(out_path: Path, seed: int) -> None:
    """Dark atmospheric placeholder, used only if every Pollinations retry fails."""
    from PIL import Image, ImageFilter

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


def make_scene_image(prompt: str, out_path: Path, seed: int, log=print) -> None:
    if fetch_image(prompt, out_path, seed, log=log):
        return
    log("[image] using dark fallback image")
    fallback_image(out_path, seed)
