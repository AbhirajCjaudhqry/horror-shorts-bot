"""Procedural horror background music + sound effects (royalty free, made locally)."""
import math
import random
import wave
from pathlib import Path

import numpy as np

SR = 44100


def _write_wav(path: Path, stereo: np.ndarray) -> None:
    data = np.clip(stereo, -1.0, 1.0)
    pcm = (data * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as writer:
        writer.setnchannels(2)
        writer.setsampwidth(2)
        writer.setframerate(SR)
        writer.writeframes(pcm.tobytes())


def _spectral_gain(x: np.ndarray, kind: str) -> np.ndarray:
    n = len(x)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    f = np.maximum(freqs, 1.0)
    if kind == "low":
        gain = 1.0 / (1.0 + (f / 110.0) ** 2)
    elif kind == "wind":
        gain = np.exp(-((np.log(f / 420.0)) ** 2) / 0.9)
    elif kind == "mid":
        gain = np.exp(-((np.log(f / 900.0)) ** 2) / 0.7)
    else:
        gain = np.zeros_like(f)
    return np.fft.irfft(spec * gain, n=n)


def _envelope(t: np.ndarray, start: float, end: float, attack: float, release: float) -> np.ndarray:
    env = np.ones_like(t)
    env = np.where(t < start, 0.0, env)
    env = np.where(t > end, 0.0, env)
    if attack > 0:
        env *= np.clip((t - start) / attack, 0.0, 1.0)
    if release > 0:
        env *= np.clip((end - t) / release, 0.0, 1.0)
    return env


def make_music(
    duration: float,
    scene_starts: list[float],
    climax_time: float,
    out_path: Path,
    seed: int = 7,
) -> Path:
    """Create a dark ambient horror score with hits aligned to the story."""
    rng = random.Random(seed)
    n = max(int(duration * SR), SR)
    t = np.arange(n, dtype=np.float64) / SR
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    # --- Low drone (two detuned layers for stereo width) ---
    root = 55.0
    fifth = 82.5
    tension = root * 1.06  # minor-second unease
    for channel, detune in ((left, -0.35), (right, 0.35)):
        lfo1 = 0.55 + 0.45 * np.sin(2 * np.pi * 0.055 * t + detune)
        lfo2 = 0.5 + 0.5 * np.sin(2 * np.pi * 0.083 * t + detune * 2.1 + 1.3)
        lfo3 = 0.5 + 0.5 * np.sin(2 * np.pi * 0.041 * t + detune + 2.4)
        channel += 0.24 * lfo1 * np.sin(2 * np.pi * (root + detune) * t)
        channel += 0.14 * lfo2 * np.sin(2 * np.pi * (fifth + detune) * t + 0.7)
        channel += 0.08 * lfo3 * np.sin(2 * np.pi * (tension + detune) * t + 1.9)
        channel += 0.05 * lfo2 * np.sin(2 * np.pi * (root * 2 + detune) * t + 0.3)

    # --- Rumble / wind noise bed ---
    white = np.random.default_rng(seed).standard_normal(n)
    low_noise = _spectral_gain(white, "low")
    low_noise /= max(1e-9, np.max(np.abs(low_noise)))
    wind = _spectral_gain(np.random.default_rng(seed + 1).standard_normal(n), "wind")
    wind /= max(1e-9, np.max(np.abs(wind)))
    wind_lfo = 0.35 + 0.65 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.071 * t + 0.5))
    wind_lfo2 = 0.35 + 0.65 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.063 * t + 2.2))
    left += 0.11 * low_noise + 0.075 * wind * wind_lfo
    right += 0.11 * low_noise + 0.075 * wind * wind_lfo2

    # --- Eerie sparse high tones ---
    for start in np.linspace(1.8, max(2.0, duration - 4.0), 5):
        start = float(start) + rng.uniform(-0.6, 0.6)
        freq = rng.choice([740.0, 880.0, 988.0, 1318.0])
        span = rng.uniform(2.2, 3.4)
        env = _envelope(t, start, start + span, 0.9, 1.2) * 0.035
        vibrato = 1.0 + 0.004 * np.sin(2 * np.pi * 5.2 * t)
        tone = np.sin(2 * np.pi * freq * t * vibrato)
        pan = rng.uniform(0.25, 0.75)
        left += tone * env * (1.0 - pan)
        right += tone * env * pan

    # --- Heartbeat (speeds up and gets louder toward the twist) ---
    bpm_start, bpm_end = 58.0, 92.0
    beat_t = 0.6
    while beat_t < duration - 0.4:
        progress = min(1.0, beat_t / max(1.0, climax_time))
        bpm = bpm_start + (bpm_end - bpm_start) * progress
        period = 60.0 / bpm
        amp = 0.10 + 0.24 * progress
        for offset, strength in ((0.0, 1.0), (0.27, 0.62)):
            start = beat_t + offset
            if start >= duration - 0.2:
                continue
            length = 0.22
            idx0 = int(start * SR)
            idx1 = min(n, idx0 + int(length * SR))
            if idx1 <= idx0:
                continue
            tt = np.arange(idx1 - idx0) / SR
            freq = 52.0 * np.exp(-tt * 5.5) + 34.0
            phase = 2 * np.pi * np.cumsum(freq) / SR
            pulse = np.sin(phase) * np.exp(-tt * 16.0) * amp * strength
            left[idx0:idx1] += pulse
            right[idx0:idx1] += pulse
        beat_t += period

    # --- Scene transition whooshes ---
    for i, start in enumerate(scene_starts):
        if i == 0:
            continue
        center = max(0.1, start - 0.28)
        a = max(0.0, center - 0.55)
        b = min(duration, center + 0.55)
        ia, ib = int(a * SR), int(b * SR)
        if ib <= ia:
            continue
        tt = np.arange(ib - ia) / SR
        env = np.exp(-(((tt - (center - a)) / 0.24) ** 2))
        noise = np.random.default_rng(seed + 10 + i).standard_normal(ib - ia)
        swell = 0.19 * noise * env
        # sweep tone rising into the cut
        sweep_freq = 60.0 + 240.0 * (tt / max(1e-6, tt[-1]))
        sweep = 0.13 * np.sin(2 * np.pi * np.cumsum(sweep_freq) / SR) * env
        pan = 0.5 + 0.18 * (1 if i % 2 else -1)
        left[ia:ib] += (swell + sweep) * (1.0 - pan) * 1.4
        right[ia:ib] += (swell + sweep) * pan * 1.4

    # --- Climax hit (twist reveal) ---
    ia = int(max(0.0, climax_time - 0.05) * SR)
    ib = min(n, ia + int(1.8 * SR))
    if ib > ia:
        tt = np.arange(ib - ia) / SR
        drop_freq = 86.0 * np.exp(-tt * 2.4) + 30.0
        boom = 0.72 * np.sin(2 * np.pi * np.cumsum(drop_freq) / SR) * np.exp(-tt * 2.6)
        burst_rng = np.random.default_rng(seed + 99)
        burst = 0.26 * burst_rng.standard_normal(ib - ia) * np.exp(-tt * 9.0)
        screech_freq = 1180.0 + 90.0 * np.sin(2 * np.pi * 7.0 * tt)
        screech = 0.07 * np.sin(2 * np.pi * np.cumsum(screech_freq) / SR) * np.exp(-tt * 3.0)
        hit = boom + burst + screech
        left[ia:ib] += hit
        right[ia:ib] += hit * 0.96

    # --- Master envelope: fade in, hold, fade out ---
    fade_in = np.clip(t / 1.6, 0.0, 1.0)
    fade_out = np.clip((duration - t) / 1.6, 0.0, 1.0)
    master = fade_in * fade_out
    left *= master
    right *= master

    stereo = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(stereo))) or 1.0
    stereo = stereo / peak * 0.82
    out_path.parent.mkdir(parents=True, exist_ok=True)
    _write_wav(out_path, stereo)
    return out_path
