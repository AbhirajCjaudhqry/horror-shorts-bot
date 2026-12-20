"""Pre-upload checks: the voice must speak the script, and the video must be valid."""
import base64
import difflib
import re
import subprocess
from pathlib import Path

import numpy as np
import requests
from PIL import Image

from .settings import FPS, HEIGHT, WIDTH, env

STT_MODELS = ("gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-2.0-flash")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
FORBIDDEN_SPOKEN = ("read the following", "following hindi", "voice prompt", "only speak the", "narrator voice")


def ffmpeg_exe() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def _run_ffmpeg(args: list[str], timeout: int = 180) -> subprocess.CompletedProcess:
    return subprocess.run(
        [ffmpeg_exe(), "-hide_banner", "-nostdin", *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def transcribe(audio_path: Path, timeout: int = 120) -> str:
    """Transcribe Hindi speech with Gemini (returns '' when unavailable)."""
    api_key = env("GEMINI_API_KEY")
    audio_path = Path(audio_path)
    if not api_key or not audio_path.exists():
        return ""
    mime = "audio/wav" if audio_path.suffix.lower() == ".wav" else "audio/mpeg"
    data = base64.b64encode(audio_path.read_bytes()).decode("ascii")
    body = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"inlineData": {"mimeType": mime, "data": data}},
                    {
                        "text": "Transcribe the Hindi speech in this audio exactly, in Devanagari script. "
                        "Output only the transcript text. Do not translate, do not add notes."
                    },
                ],
            }
        ],
        "generationConfig": {"temperature": 0.0},
    }
    for model in STT_MODELS:
        try:
            response = requests.post(
                GEMINI_URL.format(model=model),
                headers={"x-goog-api-key": api_key},
                json=body,
                timeout=timeout,
            )
        except requests.RequestException:
            continue
        if response.status_code != 200:
            continue
        try:
            parts = response.json()["candidates"][0]["content"]["parts"]
            text = " ".join(str(p.get("text", "")) for p in parts).strip()
            if text:
                return text
        except (KeyError, IndexError, ValueError):
            continue
    return ""


def _norm(text: str) -> tuple[str, str]:
    """Return (devanagari_only, latin_only) lowercase strings."""
    dev = re.sub(r"[^\u0900-\u097F]", "", text or "")
    latin = re.sub(r"[^a-zA-Z]", "", text or "").lower()
    return dev, latin


def voice_matches(audio_path: Path, reference_text: str) -> tuple[bool | None, str]:
    """Check that the voice audio speaks the story text and not a prompt."""
    hyp = transcribe(audio_path)
    if not hyp:
        return None, "STT unavailable, skipped transcript check"
    low = hyp.lower()
    for phrase in FORBIDDEN_SPOKEN:
        if phrase in low:
            return False, f"prompt read aloud: '{phrase}'"
    dev_ref, _ = _norm(reference_text)
    dev_hyp, latin_hyp = _norm(hyp)
    total_letters = len(dev_hyp) + len(latin_hyp)
    if total_letters and len(latin_hyp) / total_letters > 0.18:
        return False, f"transcript is not Hindi speech: {hyp[:80]!r}"
    if not dev_hyp:
        return False, f"empty transcript: {hyp[:80]!r}"
    ratio = difflib.SequenceMatcher(None, dev_ref, dev_hyp).ratio()
    length_ratio = len(dev_hyp) / max(1, len(dev_ref))
    detail = f"match={ratio:.2f}, length={length_ratio:.2f}, heard='{hyp[:60]}...'"
    if ratio < 0.68 or not (0.6 <= length_ratio <= 1.45):
        return False, detail
    return True, detail


def probe_video(path: Path) -> dict:
    proc = _run_ffmpeg(["-i", str(path)], timeout=60)
    err = proc.stderr
    info: dict = {"duration": 0.0, "width": 0, "height": 0, "fps": 0.0, "has_audio": False, "has_video": False}
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", err)
    if m:
        info["duration"] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    m = re.search(r"Stream #\d+:\d+.*?Video:.*?(\d{2,5})x(\d{2,5})", err)
    if m:
        info["has_video"] = True
        info["width"], info["height"] = int(m.group(1)), int(m.group(2))
    m = re.search(r"(\d+(?:\.\d+)?) fps", err)
    if m:
        info["fps"] = float(m.group(1))
    if re.search(r"Stream #\d+:\d+.*?Audio:", err):
        info["has_audio"] = True
    return info


def _frames_ok(path: Path, workdir: Path, duration: float) -> tuple[bool, str]:
    """Extract frames and make sure the picture is not blank or all one color."""
    workdir.mkdir(parents=True, exist_ok=True)
    arrays = []
    for i, frac in enumerate((0.12, 0.4, 0.68, 0.9)):
        shot = workdir / f"qa_frame_{i}.jpg"
        t = max(0.2, duration * frac)
        proc = _run_ffmpeg(["-y", "-ss", f"{t:.2f}", "-i", str(path), "-frames:v", "1", "-q:v", "3", str(shot)], timeout=60)
        if proc.returncode != 0 or not shot.exists():
            return False, "could not extract frame"
        arr = np.asarray(Image.open(shot).convert("RGB"), dtype=np.float32)
        arrays.append(arr)
        if float(arr.std()) < 18.0:
            return False, f"frame at {t:.1f}s looks blank (std={float(arr.std()):.1f})"
        if float(np.percentile(arr, 99) - np.percentile(arr, 1)) < 40:
            return False, f"frame at {t:.1f}s has no contrast"
    diff = float(np.abs(arrays[0] - arrays[-1]).mean())
    if diff < 1.0:
        return False, "video looks frozen"
    return True, f"frames ok (diff={diff:.1f})"


def _audio_ok(path: Path) -> tuple[bool, str]:
    proc = _run_ffmpeg(["-i", str(path), "-af", "volumedetect", "-f", "null", "-"], timeout=120)
    m = re.search(r"mean_volume: (-?\d+(?:\.\d+)?) dB", proc.stderr)
    if not m:
        return False, "no audio loudness info"
    mean = float(m.group(1))
    if mean < -38.0:
        return False, f"audio too quiet ({mean:.1f} dB)"
    return True, f"audio mean {mean:.1f} dB"


def check_video(path: Path, workdir: Path, min_dur: float = 26.0, max_dur: float = 95.0) -> list[str]:
    """Run all final checks. Returns a list of problems (empty = ready to upload)."""
    problems: list[str] = []
    path = Path(path)
    if not path.exists() or path.stat().st_size < 800_000:
        return [f"video file missing or too small: {path}"]
    info = probe_video(path)
    if not (min_dur <= info["duration"] <= max_dur):
        problems.append(f"duration out of range: {info['duration']:.1f}s")
    if (info["width"], info["height"]) != (WIDTH, HEIGHT):
        problems.append(f"wrong size: {info['width']}x{info['height']}")
    if abs(info["fps"] - FPS) > 1.5:
        problems.append(f"wrong fps: {info['fps']:.1f}")
    if not info["has_video"] or not info["has_audio"]:
        problems.append("missing video or audio stream")
        return problems
    ok, detail = _frames_ok(path, workdir, info["duration"])
    if not ok:
        problems.append(detail)
    ok, detail = _audio_ok(path)
    if not ok:
        problems.append(detail)
    return problems
