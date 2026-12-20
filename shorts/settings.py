"""Shared settings and paths."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE_DIR = ROOT / "state"
OUTPUT_DIR = ROOT / "output"
TMP_DIR = ROOT / "tmp"
FONT_DIR = ROOT / "assets" / "fonts"


def env(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name, "").strip()
    return value or default


# Video
WIDTH = 1080
HEIGHT = 1920
FPS = 30
SCENE_GAP = float(env("SCENE_GAP", "0.9"))  # seconds of quiet after each scene
TRANSITION = 0.24  # cross-fade between scenes (seconds)
OUTRO_PAD = 1.2  # extra hold after the last line
CEL_SHADE = env("CEL_SHADE", "1") not in ("0", "false", "no")
MUSIC_VOLUME = float(env("MUSIC_VOLUME", "0.85"))
VOICE_VOLUME = float(env("VOICE_VOLUME", "1.0"))

# Voice
TTS_PROVIDER = env("TTS_PROVIDER", "gemini")  # gemini | edge
TTS_VOICE = env("TTS_VOICE", "hi-IN-MadhurNeural")  # edge-tts fallback
TTS_RATE = env("TTS_RATE", "+8%")
TTS_PITCH = env("TTS_PITCH", "-12Hz")
GEMINI_TTS_MODEL = env("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts")
GEMINI_TTS_FALLBACKS = env("GEMINI_TTS_FALLBACKS", "gemini-3.8-flash-lite-tts,gemini-2.5-flash-preview-tts")
GEMINI_TTS_VOICE = env("GEMINI_TTS_VOICE", "Charon")  # deep male voice

# Images (Cloudflare Workers AI first, Pollinations fallback)
CLOUDFLARE_ACCOUNT_ID = env("CLOUDFLARE_ACCOUNT_ID")
CLOUDFLARE_API_TOKEN = env("CLOUDFLARE_API_TOKEN")
CLOUDFLARE_IMAGE_MODEL = env("CLOUDFLARE_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell")
IMAGE_MODEL = env("IMAGE_MODEL", "flux")
POLLINATIONS_API_KEY = env("POLLINATIONS_API_KEY")

# YouTube
YOUTUBE_PRIVACY = env("YOUTUBE_PRIVACY", "private")
YOUTUBE_CATEGORY_ID = env("YOUTUBE_CATEGORY_ID", "24")  # Entertainment
