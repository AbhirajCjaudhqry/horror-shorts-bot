"""Original, copyright-free horror music bed, synthesized from code.

Mood: slow, smoky, minor-key cabaret (the feel the user wants) without using
any recorded song. Everything is generated with numpy: pad, walking bass,
music-box melody, soft heartbeat kick, brushes, vinyl crackle and a ghost
"aah" choir. No samples from any copyrighted track.

Usage:
    from tools import horror_bed
    horror_bed.make_bed(total_seconds, WORK / "music.wav")
"""
import math
import wave

import numpy as np

SR = 44100
BPM = 72.0
BEAT = 60.0 / BPM
BAR = 4.0 * BEAT

# 4-bar minor loop (D harmonic minor): Dm | Bb | Gm | A
CHORDS = [
    {"root": 38, "pad": [50, 53, 57, 62], "bass": [38, 45]},       # Dm
    {"root": 34, "pad": [46, 50, 53, 58], "bass": [34, 41]},       # Bb
    {"root": 31, "pad": [43, 46, 50, 55], "bass": [31, 38]},       # Gm
    {"root": 33, "pad": [45, 49, 52, 57], "bass": [33, 40]},       # A (major, eerie)
]

# Original 4-bar music-box phrase: (midi, beat_in_bar, length_beats)
PHRASE = [
    [(74, 0.0, 1.5), (77, 1.5, 1.0), (81, 2.5, 1.5)],
    [(79, 0.0, 1.0), (77, 1.0, 1.5), (74, 2.5, 1.5)],
    [(70, 0.0, 1.5), (74, 1.5, 1.0), (79, 2.5, 1.5)],
    [(73, 0.0, 1.5), (76, 1.5, 1.0), (81, 2.5, 1.5)],
]
# Sparse second voice (lower octave colour), bars 5-8 and 13-16
PHRASE_LOW = [
    [(62, 0.5, 2.0), (65, 2.5, 1.5)],
    [(65, 0.5, 2.0), (62, 2.5, 1.5)],
    [(67, 0.5, 2.0), (70, 2.5, 1.5)],
    [(64, 0.5, 2.0), (69, 2.5, 1.5)],
]


def midi_hz(m: float) -> float:
    return 440.0 * 2.0 ** ((m - 69.0) / 12.0)


def _env_ad(n: int, attack: float, decay: float) -> np.ndarray:
    t = np.arange(n) / SR
    a = np.clip(t / max(1e-4, attack), 0.0, 1.0)
    return a * np.exp(-np.maximum(0.0, t - attack) * decay)


def _pad_chord(midis, dur: float, rng) -> np.ndarray:
    n = int((dur + 1.6) * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for m in midis:
        f = midi_hz(m)
        for det in (-0.0025, 0.0025):
            ff = f * (1.0 + det)
            ph = rng.uniform(0, 2 * math.pi)
            for k in range(1, 7):
                if k * ff > 1400:
                    break
                out += np.sin(2 * math.pi * k * ff * t + ph * k) / (k ** 1.7) * 0.5
    # smoky vibrato + slow swell
    out *= 1.0 + 0.12 * np.sin(2 * math.pi * 0.23 * t + rng.uniform(0, 6))
    env = np.clip(t / 1.1, 0, 1) * np.clip((dur + 1.6 - t) / 1.5, 0, 1)
    # low-pass feel: tiny moving average
    ker = np.ones(18) / 18.0
    out = np.convolve(out, ker, mode="same")
    return out * env * 0.085


def _ghost_ahh(midi: float, dur: float, rng) -> np.ndarray:
    """Formant-ish 'aah' pad (ghost choir) for the smoky feel."""
    n = int((dur + 1.2) * SR)
    t = np.arange(n) / SR
    f = midi_hz(midi)
    out = np.zeros(n)
    formants = ((760.0, 1.0), (1150.0, 0.7), (2700.0, 0.35))
    for k in range(1, 26):
        fk = k * f
        if fk > 3600:
            break
        amp = 0.03
        for fc, fg in formants:
            amp += fg * math.exp(-((fk - fc) / 160.0) ** 2)
        out += np.sin(2 * math.pi * fk * t + rng.uniform(0, 3)) * amp / k
    out *= 1.0 + 0.2 * np.sin(2 * math.pi * 5.1 * t)   # slight vocal wobble
    env = np.clip(t / 1.4, 0, 1) * np.clip((dur + 1.2 - t) / 1.2, 0, 1)
    return out * env * 0.09


def _bass(midi: float, dur: float) -> np.ndarray:
    n = int((dur + 0.5) * SR)
    t = np.arange(n) / SR
    f = midi_hz(midi)
    s = np.zeros(n)
    for k in range(1, 7):
        s += np.sin(2 * math.pi * k * f * t) / k * np.exp(-t * (1.6 + 0.9 * k))
    env = np.clip(t / 0.02, 0, 1)
    return s * env * 0.28


def _pluck(midi: float, hold: float, rng) -> np.ndarray:
    n = int(max(0.6, hold * 1.6) * SR)
    t = np.arange(n) / SR
    f = midi_hz(midi)
    vib = 1.0 + 0.0035 * np.sin(2 * math.pi * 4.6 * t) * np.clip(t / 0.4, 0, 1)
    ph = 2 * math.pi * np.cumsum(f * vib) / SR
    s = (np.sin(ph) * np.exp(-t * 2.6)
         + 0.35 * np.sin(2.0 * ph) * np.exp(-t * 5.5)
         + 0.18 * np.sin(3.01 * ph) * np.exp(-t * 9.0)
         + 0.10 * np.sin(5.02 * ph) * np.exp(-t * 16.0))
    env = np.clip(t / 0.006, 0, 1) * np.clip((n / SR - t) / 0.08, 0, 1)
    return s * env * 0.62


def _kick(f0=82.0, f1=40.0, decay=11.0) -> np.ndarray:
    n = int(0.42 * SR)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t * 28)
    return np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t * decay) * 0.55


def _brush(rng, dur=0.16, hp=True) -> np.ndarray:
    n = int(dur * SR)
    x = rng.standard_normal(n)
    if hp:
        x = np.diff(x, prepend=0.0)
    t = np.arange(n) / SR
    return x * np.exp(-t * 26) * 0.075


def _tick(rng) -> np.ndarray:
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    x = np.diff(rng.standard_normal(n), prepend=0.0)
    return x * np.exp(-t * 90) * 0.08


def _crackle(rng, dur: float) -> np.ndarray:
    n = int(dur * SR)
    out = np.zeros(n)
    count = int(dur * 22)
    for _ in range(count):
        i = int(rng.uniform(0, max(1, n - 60)))
        m = int(rng.uniform(8, 50))
        t = np.arange(m) / SR
        amp = rng.uniform(0.008, 0.06)
        out[i:i + m] += (rng.standard_normal(m) * np.exp(-t * rng.uniform(400, 1400)) * amp)[: max(0, min(m, n - i))]
    return out + rng.standard_normal(n) * 0.0030


def render(duration: float, seed: int = 7, rms_target: float = 0.060) -> np.ndarray:
    """Return (n, 2) float32 stereo bed of the given duration."""
    rng = np.random.default_rng(seed)
    n = int(math.ceil(duration * SR)) + 1
    L = np.zeros(n)
    R = np.zeros(n)

    def add(sig, start, pan=0.0, g=1.0):
        i0 = int(round(start * SR))
        if i0 >= n or i0 < 0:
            return
        i1 = min(n, i0 + len(sig))
        s = sig[: i1 - i0] * g
        L[i0:i1] += s * (1.0 - max(0.0, pan) * 0.85)
        R[i0:i1] += s * (1.0 + min(0.0, pan) * 0.85)

    nbars = int(math.ceil(duration / BAR)) + 1
    kick = _kick()
    for b in range(nbars):
        t0 = b * BAR
        if t0 >= duration:
            break
        ch = CHORDS[b % 4]
        bar_i = b % 16
        # --- pad + smoke
        add(_pad_chord(ch["pad"], BAR, rng), t0, pan=0.0, g=1.0)
        add(_pad_chord([m + 12 for m in ch["pad"][:2]], BAR, rng), t0 + 0.12, pan=0.25 if b % 2 else -0.25, g=0.45)
        # --- ghost choir every second bar (bars 4-7, 12-15)
        if (4 <= bar_i < 8 or 12 <= bar_i < 16) and b % 2 == 0:
            add(_ghost_ahh(ch["pad"][1] + 12, BAR * 2, rng), t0, pan=-0.18, g=1.0)
            add(_ghost_ahh(ch["pad"][2] + 12, BAR * 2, rng), t0 + 0.3, pan=0.18, g=0.8)
        # --- walking bass: beat 1 (long), beat 3 (short, fifth), beat 4.5 pickup
        add(_bass(ch["bass"][0], BEAT * 1.8), t0, g=1.0)
        add(_bass(ch["bass"][1], BEAT * 1.0), t0 + 2 * BEAT, g=0.8)
        add(_bass(ch["bass"][0] + 12, BEAT * 0.5), t0 + 3.5 * BEAT, g=0.5)
        # --- heartbeat kick + brushes (soft, cabaret feel)
        add(kick, t0, g=0.9)
        add(kick, t0 + 2.0 * BEAT, g=0.65)
        add(kick, t0 + 2.5 * BEAT, g=0.45)
        for bt, g in ((1.0, 0.9), (3.0, 1.0)):
            add(_brush(rng, 0.18), t0 + bt * BEAT, pan=-0.15, g=g)
        for bt in (0.5, 1.5, 2.5, 3.5):
            add(_tick(rng), t0 + bt * BEAT, pan=0.3 if bt in (0.5, 2.5) else -0.3, g=0.9)
        # --- music box melody from bar 2, alternate with the low counter-voice
        if b >= 2:
            phrase = PHRASE[b % 4] if (bar_i < 8 or bar_i >= 12) else PHRASE_LOW[b % 4]
            for m, bt, ln in phrase:
                sig = _pluck(m, ln * BEAT, rng)
                pan = 0.22 * math.sin(b * 1.7 + bt)
                add(sig, t0 + bt * BEAT, pan=pan, g=1.0)
                add(sig, t0 + bt * BEAT + 1.5 * BEAT, pan=-pan, g=0.28)   # echo
                add(sig, t0 + bt * BEAT + 3.0 * BEAT, pan=pan, g=0.11)

    # --- vinyl crackle + surface noise
    cr = _crackle(rng, duration)
    L[: len(cr)] += cr
    R[: len(cr)] += np.roll(cr, 37) * 0.9

    # --- gentle stereo chorus on the pad bus
    d = int(0.014 * SR)
    L[d:] += 0.25 * R[:-d]
    R[d:] += 0.25 * L[:-d]

    # --- master envelope: slow fade-in and fade-out
    t = np.arange(n) / SR
    env = np.clip(t / 0.8, 0, 1) * np.clip((duration - t) / 1.5, 0, 1)
    L *= env
    R *= env

    # --- loudness: RMS over the steady 6..50 s window -> rms_target
    a, b = int(6 * SR), min(n, int(50 * SR))
    if b > a:
        cur = float(np.sqrt(np.mean((L[a:b] ** 2 + R[a:b] ** 2) * 0.5))) or 1e-9
        g = rms_target / cur
        L *= g
        R *= g
    peak = max(float(np.max(np.abs(L))), float(np.max(np.abs(R))), 1e-9)
    if peak > 0.85:
        L *= 0.85 / peak
        R *= 0.85 / peak
    return np.stack([L, R], axis=1)


def make_bed(duration: float, out_path, gain: float = 1.0, seed: int = 7, rms_target: float = 0.060) -> str:
    data = render(duration, seed=seed, rms_target=rms_target) * gain
    pcm = (np.clip(data, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(str(out_path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return str(out_path)


if __name__ == "__main__":
    import sys
    dur = float(sys.argv[1]) if len(sys.argv) > 1 else 64.27
    out = sys.argv[2] if len(sys.argv) > 2 else "tmp/horror_bed_test.wav"
    make_bed(dur, out)
    x = render(dur)
    print("wrote", out, "samples", len(x), "peak", float(np.max(np.abs(x))),
          "rms", float(np.sqrt(np.mean(x ** 2))))
