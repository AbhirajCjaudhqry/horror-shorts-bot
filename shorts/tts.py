"""Hindi voice-over with edge-tts and word timings."""
import asyncio
import json
import re
import subprocess
import time
from pathlib import Path

import edge_tts

from .settings import TTS_VOICE, TTS_RATE


def ffmpeg_exe() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def media_duration(path: str | Path) -> float:
    proc = subprocess.run(
        [ffmpeg_exe(), "-hide_banner", "-nostdin", "-i", str(path)],
        capture_output=True,
        text=True,
    )
    match = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", proc.stderr)
    if not match:
        raise RuntimeError(f"Cannot read duration of {path}")
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


async def _synth(text: str, mp3_path: Path, meta_path: Path) -> None:
    communicator = edge_tts.Communicate(text, TTS_VOICE, rate=TTS_RATE, boundary="WordBoundary")
    await communicator.save(str(mp3_path), str(meta_path))


def synth_scene(text: str, workdir: Path, index: int, log=print) -> dict:
    """Create scene audio + metadata. Returns paths, duration and word timings."""
    workdir.mkdir(parents=True, exist_ok=True)
    mp3_path = workdir / f"scene_{index:02d}.mp3"
    meta_path = workdir / f"scene_{index:02d}.jsonl"

    last_error: Exception | None = None
    for attempt in range(4):
        try:
            asyncio.run(_synth(text, mp3_path, meta_path))
            if mp3_path.exists() and mp3_path.stat().st_size > 1000:
                break
        except Exception as exc:  # network hiccups
            last_error = exc
        log(f"[tts] scene {index} attempt {attempt + 1} failed, retrying")
        time.sleep(3 * (attempt + 1))
    else:
        raise RuntimeError(f"TTS failed for scene {index}: {last_error}")

    words: list[dict] = []
    if meta_path.exists():
        for line in meta_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if item.get("type") == "WordBoundary":
                start = item["offset"] / 1e7
                duration = item["duration"] / 1e7
                words.append({"start": start, "end": start + duration, "text": item["text"]})

    duration = media_duration(mp3_path)
    return {"audio": mp3_path, "words": words, "duration": duration, "text": text}
