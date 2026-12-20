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
SCENE_GAP = 0.7  # seconds of quiet after each scene

# Voice (edge-tts)
TTS_VOICE = env("TTS_VOICE", "hi-IN-MadhurNeural")
TTS_RATE = env("TTS_RATE", "+12%")

# Images (Pollinations)
IMAGE_MODEL = env("IMAGE_MODEL", "flux")
POLLINATIONS_API_KEY = env("POLLINATIONS_API_KEY")

# YouTube
YOUTUBE_PRIVACY = env("YOUTUBE_PRIVACY", "private")
YOUTUBE_CATEGORY_ID = env("YOUTUBE_CATEGORY_ID", "24")  # Entertainment
