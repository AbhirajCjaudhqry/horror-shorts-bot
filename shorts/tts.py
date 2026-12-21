"""Hindi voice-over: deep human-like Gemini TTS (free tier, whole story in one request)
with edge-tts fallback. Splits the story audio into scenes by pause detection."""
import asyncio
import base64
import io
import json
import re
import subprocess
import time
import wave
from pathlib import Path

import numpy as np
import requests

from . import qa
from .settings import (
    GEMINI_TTS_MODEL,
    GEMINI_TTS_VOICE,
    TTS_PITCH,
    TTS_PROVIDER,
    TTS_RATE,
    TTS_VOICE,
    env,
)

GEMINI_TTS_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
EDGE_MODELS = ("gemini-3.8-flash-lite-tts", "gemini-2.5-flash-preview-tts")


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


def estimate_words(text: str, duration: float) -> list[dict]:
    """Approximate word timings for captions when the TTS gives no word boundaries."""
    tokens = re.findall(r"\S+", text)
    if not tokens:
        return []
    cores: list[float] = []
    pauses: list[float] = []
    for token in tokens:
        clean = re.sub(r"[।,?!.;:\"'()\-–—]", "", token)
        cores.append(max(1.0, float(len(clean))))
        if token.endswith(("।", "?", "!")):
            pauses.append(3.2)
        elif token.endswith((",", ";", ":")):
            pauses.append(1.8)
        else:
            pauses.append(0.0)
    total = sum(cores) + sum(pauses)
    t = 0.0
    words: list[dict] = []
    for token, core, pause in zip(tokens, cores, pauses):
        span = core / total * duration
        words.append({"start": t, "end": t + span, "text": token})
        t += span + pause / total * duration
    return words


# ---------------------------------------------------------------------------
# Gemini TTS (deep voice, 1 request per whole short)
# ---------------------------------------------------------------------------

def _pcm_bits(mime: str) -> int:
    m = re.search(r"rate=(\d+)", mime or "")
    return int(m.group(1)) if m else 24000


def _to_wav(raw: bytes, mime: str) -> bytes:
    if "wav" in mime or raw[:4] == b"RIFF":
        return raw
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(_pcm_bits(mime))
        w.writeframes(raw)
    return buf.getvalue()


def _model_chain() -> list[str]:
    chain = [GEMINI_TTS_MODEL]
    extras = env("GEMINI_TTS_FALLBACKS", ",".join(EDGE_MODELS)) or ""
    for m in extras.split(","):
        m = m.strip()
        if m and m not in chain:
            chain.append(m)
    return chain


def _gemini_tts_request(text: str) -> bytes:
    api_key = env("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set")
    # Send ONLY the story text. Style instructions get read aloud by TTS models,
    # so the voice itself (Charon) gives the deep tone.
    body = {
        "contents": [{"role": "user", "parts": [{"text": text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": GEMINI_TTS_VOICE}},
            },
        },
    }
    errors: list[str] = []
    for model in _model_chain():
        try:
            response = requests.post(
                GEMINI_TTS_URL.format(model=model),
                headers={"x-goog-api-key": api_key},
                json=body,
                timeout=240,
            )
        except requests.RequestException as exc:
            errors.append(f"{model}: {exc}")
            continue
        if response.status_code == 200:
            data = response.json()
            parts = data["candidates"][0]["content"]["parts"]
            for part in parts:
                inline = part.get("inlineData")
                if inline:
                    raw = base64.b64decode(inline["data"])
                    return _to_wav(raw, inline.get("mimeType", ""))
            errors.append(f"{model}: no audio in response")
            continue
        errors.append(f"{model}: HTTP {response.status_code} {response.text[:100]}")
        if response.status_code in (429, 500, 503, 404):
            continue
        break
    raise RuntimeError("; ".join(errors))


def _read_wav_mono(raw: bytes) -> tuple[np.ndarray, int]:
    reader = wave.open(io.BytesIO(raw), "rb")
    rate = reader.getframerate()
    channels = reader.getnchannels()
    width = reader.getsampwidth()
    frames = reader.readframes(reader.getnframes())
    reader.close()
    if width != 2:
        raise RuntimeError(f"Unsupported WAV sample width {width}")
    samples = np.frombuffer(frames, dtype=np.int16)
    if channels > 1:
        samples = samples.reshape(-1, channels)[:, 0]
    if samples.size == 0:
        raise RuntimeError("Empty TTS audio")
    return samples.astype(np.float32), rate


def _trim_segment(samples: np.ndarray, rate: int, peak: float) -> np.ndarray:
    threshold = max(peak * 0.025, 120.0)
    idx = np.flatnonzero(np.abs(samples) > threshold)
    if idx.size == 0:
        return samples
    start = max(0, int(idx[0]) - int(0.05 * rate))
    end = min(samples.size, int(idx[-1]) + int(0.12 * rate))
    return samples[start:end]


def _split_story_audio(samples: np.ndarray, rate: int, texts: list[str], log=print) -> list[np.ndarray]:
    """Split one continuous narration into len(texts) parts using the longest pauses."""
    count = len(texts)
    total = samples.size / rate
    if count == 1:
        return [_trim_segment(samples, rate, float(np.max(np.abs(samples))))]

    weights = [max(1, len(t)) + 2.0 for t in texts]
    wsum = sum(weights)
    expected: list[float] = []
    acc = 0.0
    for w in weights[:-1]:
        acc += w
        expected.append(total * acc / wsum)

    win = max(1, int(rate * 0.01))
    nwin = samples.size // win
    rms = np.sqrt(
        np.mean(samples[: nwin * win].reshape(nwin, win) ** 2, axis=1)
    )
    threshold = max(float(rms.max()) * 0.035, 30.0)
    silent = rms < threshold
    runs: list[tuple[float, float]] = []
    i = 0
    while i < nwin:
        if silent[i]:
            j = i
            while j < nwin and silent[j]:
                j += 1
            a, b = i * 0.01, j * 0.01
            if 0.22 <= (b - a) and a > 0.25 and b < total - 0.25:
                runs.append((a, b))
            i = j
        else:
            i += 1

    avg = total / count
    window = avg * 0.42
    cuts: list[float] = []
    prev = 0.35
    for k, exp_t in enumerate(expected):
        lo = max(exp_t - window, prev + 0.8)
        hi = min(exp_t + window, total - 0.8)
        best = None
        for a, b in runs:
            center = (a + b) / 2.0
            if lo <= center <= hi and center > prev + 0.5:
                if best is None or (b - a) > best[1]:
                    best = (center, b - a)
        if best is not None:
            cut = best[0]
        else:
            # Snap to the nearest pause in a wider window, else use the estimate.
            near = [
                (abs((a + b) / 2.0 - exp_t), (a + b) / 2.0)
                for a, b in runs
                if (a + b) / 2.0 > prev + 0.5 and lo - avg * 0.3 <= (a + b) / 2.0 <= hi + avg * 0.3
            ]
            cut = min(near)[1] if near else max(lo, min(hi, exp_t))
        cuts.append(cut)
        prev = cut
    log(f"[tts] story audio split at {[round(c, 1) for c in cuts]}s (pauses found: {len(runs)})")

    bounds = [0.0, *cuts, total]
    peak = float(np.max(np.abs(samples)))
    segments: list[np.ndarray] = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        if b - a < 0.8:
            raise RuntimeError("Bad audio split")
        seg = samples[int(a * rate) : int(b * rate)]
        segments.append(_trim_segment(seg, rate, peak))
    return segments


def _concat_wavs(paths: list[Path], out_path: Path) -> None:
    frames = []
    params = None
    for p in paths:
        with wave.open(str(p), "rb") as reader:
            if params is None:
                params = reader.getparams()
            frames.append(reader.readframes(reader.getnframes()))
    if params is None:
        raise RuntimeError("No audio to join")
    with wave.open(str(out_path), "wb") as writer:
        writer.setparams(params)
        writer.writeframes(b"".join(frames))


def _verify_voice(results: list[dict], texts: list[str], workdir: Path, tag: str, log=print) -> None:
    """Make sure the audio speaks the story and not a prompt. Raises on mismatch."""
    combined = workdir / f"_voice_check_{tag}.wav"
    _concat_wavs([r["audio"] for r in results], combined)
    ok, detail = qa.voice_matches(combined, "\n\n".join(texts))
    log(f"[tts] voice check ({tag}): {detail}")
    if ok is False:
        raise RuntimeError(f"Voice check failed: {detail}")


def _synth_gemini(texts: list[str], workdir: Path, log=print) -> list[dict]:
    raw = _gemini_tts_request("\n\n".join(texts))
    samples, rate = _read_wav_mono(raw)
    if samples.size / rate > 360:
        raise RuntimeError("TTS audio too long")
    parts = _split_story_audio(samples, rate, texts, log=log)
    results: list[dict] = []
    for i, (text, seg) in enumerate(zip(texts, parts)):
        path = workdir / f"scene_{i:02d}.wav"
        with wave.open(str(path), "wb") as writer:
            writer.setnchannels(1)
            writer.setsampwidth(2)
            writer.setframerate(rate)
            writer.writeframes(seg.astype(np.int16).tobytes())
        duration = seg.size / rate
        results.append(
            {"audio": path, "words": estimate_words(text, duration), "duration": duration, "text": text}
        )
    return results


# ---------------------------------------------------------------------------
# edge-tts fallback (consistent voice for the whole short)
# ---------------------------------------------------------------------------

async def _synth_edge_async(text: str, mp3_path: Path, meta_path: Path) -> None:
    import edge_tts

    communicator = edge_tts.Communicate(
        text, TTS_VOICE, rate=TTS_RATE, pitch=TTS_PITCH, boundary="WordBoundary"
    )
    await communicator.save(str(mp3_path), str(meta_path))


def _synth_edge(text: str, workdir: Path, index: int, log=print) -> dict:
    mp3_path = workdir / f"scene_{index:02d}.mp3"
    meta_path = workdir / f"scene_{index:02d}.jsonl"

    last_error: Exception | None = None
    for attempt in range(6):
        try:
            asyncio.run(_synth_edge_async(text, mp3_path, meta_path))
            if mp3_path.exists() and mp3_path.stat().st_size > 1000:
                break
        except Exception as exc:  # network hiccups
            last_error = exc
        log(f"[tts] edge scene {index + 1} attempt {attempt + 1} failed, retrying")
        time.sleep(3 + attempt * 2)
    else:
        raise RuntimeError(f"edge-tts failed for scene {index}: {last_error}")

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


def _synth_gemini_perline(texts: list[str], workdir: Path, log=print) -> list[dict]:
    """Synthesize one Gemini TTS request per line (film-quality sync + STT verify per line)."""
    results: list[dict] = []
    for i, text in enumerate(texts):
        path = workdir / f"scene_{i:02d}.wav"
        raw = None
        for attempt in range(3):
            try:
                raw = _gemini_tts_request(text)
                break
            except Exception as exc:  # noqa: BLE001
                log(f"[tts] line {i + 1} attempt {attempt + 1} failed: {str(exc)[:120]}")
                time.sleep(4 * (attempt + 1))
        if raw is None:
            raise RuntimeError(f"TTS failed for line {i + 1}")
        samples, rate = _read_wav_mono(raw)
        if samples.size / rate > 60:
            raise RuntimeError(f"TTS audio too long for line {i + 1}")
        trimmed = _trim_segment(samples, rate, float(np.max(np.abs(samples))))
        if trimmed.size / rate < 0.4:
            raise RuntimeError(f"TTS audio too short for line {i + 1}")
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(trimmed.astype(np.int16).tobytes())
        duration = trimmed.size / rate
        ok, detail = qa.voice_matches(path, text)
        log(f"[tts] line {i + 1:02d}: {duration:.2f}s check={ok} {str(detail)[:80]}")
        if ok is False:
            raise RuntimeError(f"Voice check failed line {i + 1}: {detail}")
        results.append({"audio": path, "words": estimate_words(text, duration), "duration": duration, "text": text})
        time.sleep(1.0)
    return results


def synth_scenes(texts: list[str], workdir: Path, log=print) -> list[dict]:
    """Create all scene audios in the same voice. Returns list of dicts."""
    workdir.mkdir(parents=True, exist_ok=True)
    if TTS_PROVIDER == "gemini" and env("GEMINI_API_KEY"):
        # Per-line synthesis first (film-quality sync + STT verify per line).
        try:
            results = _synth_gemini_perline(texts, workdir, log=log)
            total = sum(r["duration"] for r in results)
            log(f"[tts] Gemini per-line voice {GEMINI_TTS_VOICE}: {len(results)} scenes, {total:.1f}s total")
            return results
        except Exception as exc:
            log(f"[tts] per-line Gemini TTS failed ({str(exc)[:200]}); trying whole-story split")
        # Fallback: whole-story split by pauses.
        try:
            results = _synth_gemini(texts, workdir, log=log)
            _verify_voice(results, texts, workdir, "gemini", log=log)
            total = sum(r["duration"] for r in results)
            log(f"[tts] Gemini voice {GEMINI_TTS_VOICE}: {len(results)} scenes, {total:.1f}s total")
            return results
        except Exception as exc:
            log(f"[tts] Gemini TTS failed ({str(exc)[:200]}); using edge-tts for the whole short")
    results = [_synth_edge(text, workdir, i, log=log) for i, text in enumerate(texts)]
    _verify_voice(results, texts, workdir, "edge", log=log)
    total = sum(r["duration"] for r in results)
    log(f"[tts] edge voice {TTS_VOICE}: {len(results)} scenes, {total:.1f}s total")
    return results
