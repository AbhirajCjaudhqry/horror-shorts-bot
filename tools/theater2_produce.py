"""Producer for "बसंत टॉकीज़" Part 2 (FINAL): voice -> timeline -> animation -> sound -> captions -> FINAL.mp4.

Usage:
  python tools/theater_produce.py --stills     # test contact sheets (fast)
  python tools/theater_produce.py --render     # render all shot clips
  python tools/theater_produce.py --audio      # build the mix
  python tools/theater_produce.py --mux        # mux final mp4 + QA frames
"""
import argparse
import json
import math
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shorts import qa, tts  # noqa: E402
from shorts import theater_art as A  # noqa: E402
from shorts import theater2_scenes as S  # noqa: F401  # noqa: E402
from shorts.settings import FONT_DIR, FPS, HEIGHT, WIDTH  # noqa: E402
from tools import horror_bed  # noqa: E402

VOICE_META = ROOT / "tmp" / "theater2_voice" / "voice.json"
WORK = ROOT / "tmp" / "theater2_final"
OUT_DIR = ROOT / "output" / "theater2_final"
OUT_PATH = OUT_DIR / "FINAL.mp4"
SR = 44100
NSHOTS = 9

SHOT_MIN = {1: 5.0, 2: 5.2, 3: 5.4, 4: 6.6, 5: 9.6, 6: 4.8, 7: 5.4, 8: 4.8, 9: 10.6}
SHOT_LEAD = {1: 0.30, 2: 0.20, 3: 0.20, 4: 0.22, 5: 0.18, 6: 0.28, 7: 0.28, 8: 0.22, 9: 0.30}
SHOT_GAPS = {1: [0.30], 2: [0.24], 3: [0.24], 4: [0.26], 5: [0.20, 0.24, 0.26],
             6: [], 7: [0.22], 8: [0.26], 9: [0.26, 0.28, 0.30]}
SHOT_TAIL = {1: 1.00, 2: 0.40, 3: 0.45, 4: 0.45, 5: 0.55, 6: 0.50, 7: 0.50, 8: 0.55, 9: 2.60}

HIGHLIGHT = ["आँखों", "आँखें", "देखना", "देखा", "थिएटर", "टॉकीज़", "बसंत", "स्क्रीन", "माँ", "टीना",
             "लड़की", "दीदी", "भैया", "बहन", "लाल", "फ्रॉक", "सीट", "दरवाज़ा", "अकेला", "चलो",
             "ख़त्म", "खत्म", "कभी", "नहीं", "वापस", "बंद", "खून", "राज़"]

MUSIC_DUCK = 0.50
MUSIC_DUCK_GIRL = 0.40
SFX_GAIN = 0.68


def ffmpeg_bin() -> str:
    return tts.ffmpeg_exe()


def run_ff(args: list[str], timeout: int = 900) -> None:
    proc = subprocess.run([ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args],
                          capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {' '.join(args)}\n{proc.stderr[-1500:]}")


# ---------------------------------------------------------------------------
# Voice processing (per role)
# ---------------------------------------------------------------------------
def role_chain(role: str) -> str:
    if role == "narr":
        return ("aresample=44100,atempo=1.18,highpass=f=65,"
                "equalizer=f=110:t=q:w=1.0:g=3.5,equalizer=f=3000:t=q:w=1.5:g=1.6,"
                "acompressor=threshold=-20dB:ratio=3:attack=10:release=180:makeup=2,"
                "aecho=0.8:0.7:55|110:0.07|0.035,alimiter=limit=0.95")
    if role == "ravi":
        return ("aresample=44100,atempo=1.05,highpass=f=300,lowpass=f=3400,"
                "acompressor=threshold=-18dB:ratio=4:attack=5:release=120:makeup=3,"
                "volume=1.35,alimiter=limit=0.95")
    if role == "maa":
        return ("aresample=44100,atempo=1.12,highpass=f=280,lowpass=f=3600,"
                "equalizer=f=1200:t=q:w=1.2:g=3,"
                "acompressor=threshold=-18dB:ratio=5:attack=4:release=110:makeup=4,"
                "volume=1.40,aecho=0.8:0.6:45:0.10,alimiter=limit=0.95")
    if role == "tina":
        return ("aresample=44100,atempo=1.02,highpass=f=420,lowpass=f=3000,"
                "equalizer=f=1800:t=q:w=1.4:g=4,"
                "acompressor=threshold=-22dB:ratio=4:attack=6:release=140:makeup=3,"
                "aecho=0.8:0.7:70|140:0.16|0.08,volume=1.30,alimiter=limit=0.95")
    if role == "girl":
        return ("aresample=44100,atempo=1.00,highpass=f=240,"
                "equalizer=f=3200:t=q:w=1.4:g=3,"
                "acompressor=threshold=-22dB:ratio=3:attack=12:release=200:makeup=2,"
                "volume=1.20,alimiter=limit=0.95")
    return role_chain("narr")


def process_voice(force: bool = False) -> dict:
    WORK.mkdir(parents=True, exist_ok=True)
    meta = json.loads(VOICE_META.read_text(encoding="utf-8"))
    cache = WORK / "voice_processed.json"
    if cache.exists() and not force:
        old = json.loads(cache.read_text(encoding="utf-8"))
        if len(old.get("parts", [])) == len(meta["parts"]) and all(Path(p["wav"]).exists() for p in old["parts"]):
            return old
    parts = []
    for i, p in enumerate(meta["parts"]):
        role = p["role"]
        out = WORK / f"voice_{i + 1:02d}.wav"
        run_ff(["-i", p["audio"], "-af", role_chain(role), "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(out)])
        dur = tts.media_duration(out)
        parts.append({"i": i + 1, "role": role, "shot": p["shot"], "text": p["text"], "wav": str(out), "dur": dur})
        print(f"[voice] line {i + 1:02d} [{role}]: raw {p['duration']:.2f}s -> {dur:.2f}s")
    data = {"lines": meta["lines"], "parts": parts, "total": sum(p["dur"] for p in parts)}
    cache.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[voice] processed speech total: {data['total']:.2f}s")
    return data


# ---------------------------------------------------------------------------
# Timeline + scene contexts
# ---------------------------------------------------------------------------
def build_timeline(voice: dict) -> dict:
    parts = voice["parts"]
    by_shot: dict[int, list[int]] = {}
    for i, p in enumerate(parts):
        by_shot.setdefault(int(p["shot"]), []).append(i)
    ctxs = {}
    starts = []
    acc = 0.0
    for no in range(1, NSHOTS + 1):
        idxs = by_shot.get(no, [])
        lead = SHOT_LEAD.get(no, 0.16)
        gaps = SHOT_GAPS.get(no, [])
        lines = []
        words = []
        pos = lead
        for k, idx in enumerate(idxs):
            p = parts[idx]
            if k > 0:
                pos += gaps[k - 1] if k - 1 < len(gaps) else 0.24
            ws = tts.estimate_words(p["text"], p["dur"])
            lws = [{"start": w["start"] + pos, "end": w["end"] + pos, "text": w["text"]} for w in ws]
            lines.append({"role": p["role"], "text": p["text"], "start": pos, "dur": p["dur"],
                          "end": pos + p["dur"], "words": lws})
            words += lws
            pos += p["dur"]
        last_end = pos
        dur = max(SHOT_MIN[no], last_end + SHOT_TAIL.get(no, 0.55))
        ctx = {"no": no, "dur": dur, "t0": acc, "lines": lines, "words": sorted(words, key=lambda w: w["start"]),
               "text": " ".join(l["text"] for l in lines)}
        ctxs[no] = ctx
        starts.append(acc)
        acc += dur
    total = acc
    return {"ctxs": ctxs, "starts": starts, "durs": [ctxs[n]["dur"] for n in range(1, NSHOTS + 1)],
            "total": total, "voice": voice}


# ---------------------------------------------------------------------------
# ASS captions
# ---------------------------------------------------------------------------
def _ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def _hl(word: str) -> str:
    if any(k in word for k in ("अब नहीं",)):
        return f"{{\\c&H5AD7FF&}}{word}{{\\c&HFFFFFF&}}"
    return f"{{\\c&H5AD7FF&}}{word}{{\\c&HFFFFFF&}}"


def _caption_event_text(words: list[dict]) -> str:
    tokens = [w["text"] for w in words]
    plain = " ".join(tokens)
    lines = [tokens]
    if len(plain) > 16 and len(tokens) > 1:
        best, diff = 1, 10 ** 9
        for i in range(1, len(tokens)):
            dd = abs(len(" ".join(tokens[:i])) - len(" ".join(tokens[i:])))
            if dd < diff:
                diff, best = dd, i
        lines = [tokens[:best], tokens[best:]]
    out = []
    for line in lines:
        out.append(" ".join(_hl(t) if any(k in t for k in HIGHLIGHT) else t for t in line))
    return r"\N".join(out)


def build_ass(tl: dict) -> str:
    header = (
        "[Script Info]\nScriptType: v4.00+\n"
        f"PlayResX: {WIDTH}\nPlayResY: {HEIGHT}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Caption,Mukta,86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,8,3,2,60,60,360,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    evs = []

    def caption_chunks(line):
        words = line["words"]
        base, dur = line["start"], line["dur"]
        cur, chunks = [], []
        for w in words:
            trial = cur + [w]
            text = " ".join(x["text"] for x in trial)
            endp = cur[-1]["text"][-1:] if cur else ""
            if cur and (len(trial) > 5 or len(text) > 24 or (endp in "।?!," and len(cur) >= 2)):
                chunks.append(cur)
                cur = [w]
            else:
                cur = trial
        if cur:
            chunks.append(cur)
        while (len(chunks) >= 2 and len(chunks[-1]) == 1 and len(chunks[-2]) <= 5
               and len(" ".join(x["text"] for x in chunks[-2] + chunks[-1])) <= 30):
            chunks[-2].extend(chunks.pop())
        if len(chunks) >= 2 and len(chunks[0]) == 1 and len(chunks[1]) > 3:
            chunks[1].insert(0, chunks[0].pop())
            chunks.pop(0)
        out = []
        for i, ch in enumerate(chunks):
            start = ch[0]["start"]
            end = ch[-1]["end"] + 0.30
            if i + 1 < len(chunks):
                end = min(end, chunks[i + 1][0]["start"] - 0.04)
            end = min(end, max(start + 0.45, dur + 0.15))
            out.append((start, end, ch))
        return out

    for no in range(1, NSHOTS + 1):
        ctx = tl["ctxs"][no]
        base = ctx["t0"]
        for line in ctx["lines"]:
            if line["role"] == "girl":
                # whisper captions slightly smaller / italic look via \fs
                fs = "{\\fs74}"
            else:
                fs = ""
            for t0, t1, ch in caption_chunks(line):
                if t1 - t0 < 0.18:
                    continue
                text = fs + _caption_event_text(ch)
                evs.append(
                    f"Dialogue: 0,{_ass_time(base + t0)},{_ass_time(base + t1)},Caption,,0,0,0,,"
                    f"{{\\fad(50,40)\\fscx108\\fscy108\\t(0,90,\\fscx100\\fscy100)}}{text}"
                )
    return header + "\n".join(evs) + "\n"


# ---------------------------------------------------------------------------
# SFX synth helpers
# ---------------------------------------------------------------------------
def _norm(x: np.ndarray, peak: float = 1.0) -> np.ndarray:
    m = float(np.max(np.abs(x))) or 1.0
    return x / m * peak


def _band_noise(rng, n: int, f0: float, f1: float) -> np.ndarray:
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    X[(f < f0) | (f > f1)] = 0
    y = np.fft.irfft(X, n)
    return y / (float(np.max(np.abs(y))) or 1.0)


def _boom(rng, dur: float = 1.5, strength: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    drop = 78 * np.exp(-t * 2.2) + 30
    low = np.sin(2 * np.pi * np.cumsum(drop) / SR) * np.exp(-t * 2.4)
    burst = _norm(rng.standard_normal(n)) * np.exp(-t * 18) * 0.22
    return (low + burst) * strength


def _whoosh(rng, dur: float = 0.5, strength: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = _band_noise(rng, n, 200, 2200)
    env = np.sin(np.clip(t / dur, 0, 1) * np.pi) ** 1.4
    return noise * env * 0.55 * strength


def _creak(rng, dur: float, strength: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    drift = 220 + 60 * np.sin(2 * np.pi * 0.8 * t + rng.random() * 6) + 24 * np.sin(2 * np.pi * 2.1 * t + 1.0)
    ph = 2 * np.pi * np.cumsum(drift) / SR
    saw = sum(np.sin(k * ph + k * 0.3) / k for k in range(1, 7))
    env = np.clip(t / 0.05, 0, 1) * np.clip((dur - t) / 0.12, 0, 1)
    stut = 0.55 + 0.45 * (np.sin(2 * np.pi * 3.1 * t + 0.4) > 0.1)
    return (0.30 * saw * env * stut) * strength


def _footstep(rng, strength: float = 1.0) -> np.ndarray:
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (74 * np.exp(-t * 8) + 42) * t) * np.exp(-t * 18)
    scuff = _band_noise(rng, n, 120, 900) * np.exp(-t * 24)
    return (0.9 * thump + 0.32 * scuff) * strength


def _rustle(rng, dur: float, strength: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = _band_noise(rng, n, 500, 4500)
    env = np.clip(t / 0.06, 0, 1) * np.clip((dur - t) / 0.12, 0, 1)
    flutter = 0.55 + 0.45 * np.abs(np.sin(2 * np.pi * (4.0 + rng.random() * 2) * t + rng.random() * 5))
    return noise * env * flutter * 0.5 * strength


def _popcorn(rng, dur: float, strength: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    out = np.zeros(n)
    for _ in range(int(dur * 16)):
        i0 = int(rng.uniform(0, max(0.01, dur - 0.05)) * SR)
        m = int(0.03 * SR)
        tt = np.arange(m) / SR
        click = _norm(rng.standard_normal(m)) * np.exp(-tt * 90) * rng.uniform(0.3, 1.0)
        out[i0:i0 + m] += click[: max(0, min(m, n - i0))] * 0.6
    return out * strength


def _heartbeat(strength: float = 1.0, pitch: float = 1.0) -> np.ndarray:
    n = int(0.55 * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for off, amp in ((0.0, 1.0), (0.24, 0.62)):
        tt = t - off
        m = tt >= 0
        sig[m] += np.sin(2 * np.pi * (52 * pitch * np.exp(-tt[m] * 6) + 34 * pitch) * tt[m]) * np.exp(-tt[m] * 16) * amp
    return sig * strength


def _ping(freq: float = 1500.0, dur: float = 0.12, decay: float = 40.0, strength: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(2 * np.pi * freq * 1.52 * t)) * np.exp(-t * decay) * strength


def _bell(rng) -> np.ndarray:
    out = np.zeros(int(0.9 * SR))
    for f, d, off in ((1760, 7.0, 0.0), (2349, 9.0, 0.0), (1760, 8.0, 0.22), (2349, 10.0, 0.22)):
        n = int(0.4 * SR)
        t = np.arange(n) / SR
        s = (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t)) * np.exp(-t * d) * 0.5
        i0 = int(off * SR)
        out[i0:i0 + n] += s[: len(out) - i0]
    return out


def _breath(rng, dur: float = 0.9, strength: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = _band_noise(rng, n, 300, 2400)
    env = np.sin(np.clip(t / dur, 0, 1) * np.pi) ** 1.6
    return noise * env * 0.5 * strength


def _laugh_syllable(rng, f0: float) -> np.ndarray:
    dur = rng.uniform(0.09, 0.15)
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.clip(t / dur, 0, 1) * np.pi) ** 0.7
    voice = sum(np.sin(2 * np.pi * f0 * k * t + k * 0.2) / k for k in range(1, 5)) * 0.45
    br = _band_noise(rng, n, 500, 2400) * 0.7
    return (voice + br) * env


def _crowd_laugh(rng, dur: float, people: int = 7, strength: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    out = np.zeros(n)
    for _ in range(people):
        f0 = rng.uniform(105, 265)
        t0 = rng.uniform(0.0, max(0.01, dur - 0.9))
        ss = rng.uniform(0.14, 0.19)
        for k in range(int(rng.integers(4, 8))):
            syl = _laugh_syllable(rng, f0 * rng.uniform(0.9, 1.15))
            i0 = int((t0 + k * ss) * SR)
            if i0 >= n:
                break
            i1 = min(n, i0 + len(syl))
            out[i0:i1] += syl[: i1 - i0] * rng.uniform(0.5, 1.0)
    return _norm(out, 0.8) * strength


def _crowd_murmur(rng, dur: float, strength: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = _band_noise(rng, n, 180, 1400)
    lfo = 0.55 + 0.25 * np.sin(2 * np.pi * 0.7 * t + rng.random() * 5) + 0.2 * np.sin(2 * np.pi * 1.9 * t + 1.3)
    env = np.clip(t / 0.25, 0, 1) * np.clip((dur - t) / 0.3, 0, 1)
    return noise * lfo * env * 0.35 * strength


def _projector(rng, dur: float, strength: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    clicks = np.zeros(n)
    for k in range(int(dur * 24)):
        i0 = int(k / 24.0 * SR)
        m = int(0.012 * SR)
        if i0 + m > n:
            break
        tt = np.arange(m) / SR
        clicks[i0:i0 + m] += _norm(rng.standard_normal(m)) * np.exp(-tt * 220) * 0.7
    hum = 0.18 * np.sin(2 * np.pi * 120 * t) + 0.08 * np.sin(2 * np.pi * 240 * t)
    whirr = _band_noise(rng, n, 300, 1600) * 0.10
    env = np.clip(t / 0.2, 0, 1) * np.clip((dur - t) / 0.2, 0, 1)
    return (clicks * 0.5 + hum + whirr) * env * strength


def _projector_death(rng) -> np.ndarray:
    dur = 1.3
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 420 * np.exp(-t * 3.4) + 45
    whine = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.6) * 0.55
    thunk = np.zeros(n)
    m = int(0.35 * SR)
    tt = np.arange(m) / SR
    thunk[:m] = np.sin(2 * np.pi * (90 * np.exp(-tt * 9) + 40) * tt) * np.exp(-tt * 14) * 1.0
    clunk = np.zeros(n)
    clunk[:m] = _band_noise(rng, m, 400, 3000) * np.exp(-tt * 40) * 0.4
    return whine + thunk + clunk


def _thali(rng, strength: float = 1.0) -> np.ndarray:
    dur = 1.1
    n = int(dur * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for f, d, a in ((620, 5.0, 0.5), (1180, 7.0, 0.4), (1830, 9.0, 0.35), (2670, 12.0, 0.28), (3410, 14.0, 0.2)):
        sig += np.sin(2 * np.pi * f * t + f) * np.exp(-t * d) * a
    sig += _band_noise(rng, n, 1500, 6000) * np.exp(-t * 60) * 0.5
    return sig * strength


def _neck_crack(rng, strength: float = 1.0) -> np.ndarray:
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    burst = _band_noise(rng, n, 1400, 7000) * np.exp(-t * 70) * 0.9
    ping = _ping(2600, 0.12, 46, 0.45)
    out = burst
    out[: len(ping)] += ping
    return out * strength


def _phone_vib(rng, dur: float = 0.8, strength: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    buzz = np.sin(2 * np.pi * 176 * t) * (0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 24 * t)))
    rattle = _band_noise(rng, n, 300, 2600) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 24 * t))) * 0.4
    env = np.clip(t / 0.04, 0, 1) * np.clip((dur - t) / 0.08, 0, 1)
    return (buzz * 0.7 + rattle) * env * strength


def _phone_crackle(rng, dur: float, strength: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = _band_noise(rng, n, 900, 3200)
    crack = (_band_noise(rng, n, 2000, 6000) > 2.2).astype(np.float64) * 0.6
    env = np.clip(t / 0.1, 0, 1) * np.clip((dur - t) / 0.15, 0, 1)
    return (noise * 0.4 + crack) * env * 0.5 * strength


def _crowd_whisper(rng, dur: float, strength: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    out = np.zeros(n)
    for v in range(7):
        band = _band_noise(rng, n, rng.uniform(900, 1500), rng.uniform(3000, 5200))
        env = np.zeros(n)
        tpos = rng.uniform(0.0, 0.25)
        while tpos < dur:
            L = rng.uniform(0.18, 0.42)
            i0 = int(tpos * SR)
            i1 = min(n, int((tpos + L) * SR))
            if i1 > i0:
                env[i0:i1] += np.sin(np.linspace(0, np.pi, i1 - i0)) ** 0.6
            tpos += L + rng.uniform(0.05, 0.35)
        out += band * env * rng.uniform(0.4, 1.0)
    out *= np.clip(np.arange(n) / (0.8 * SR), 0, 1)
    return _norm(out, 0.8) * strength


def _drone(dur: float, f: float = 46.0, strength: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    sig = (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * (f * 1.5) * t + 0.3)
           + 0.25 * np.sin(2 * np.pi * (f * 2.0) * t))
    env = np.clip(t / 0.6, 0, 1) * np.clip((dur - t) / 0.4, 0, 1)
    return sig * env * 0.5 * strength


# ---------------------------------------------------------------------------
# Audio mix
# ---------------------------------------------------------------------------
def build_audio(tl: dict, force: bool = False) -> Path:
    WORK.mkdir(parents=True, exist_ok=True)
    mix_path = WORK / "mix.wav"
    if mix_path.exists() and not force:
        return mix_path
    total = tl["total"]
    n = int(math.ceil(total * SR))
    voice = np.zeros(n, dtype=np.float64)
    sfx_l = np.zeros(n, dtype=np.float64)
    sfx_r = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(412)

    def read_mono(path) -> np.ndarray:
        with wave.open(str(path), "rb") as r:
            assert r.getframerate() == SR, r.getframerate()
            frames = r.readframes(r.getnframes())
            ch = r.getnchannels()
        a = np.frombuffer(frames, dtype=np.int16).astype(np.float64) / 32768.0
        if ch > 1:
            a = a.reshape(-1, ch).mean(axis=1)
        return a

    # voice
    line_spans = []
    for no in range(1, NSHOTS + 1):
        ctx = tl["ctxs"][no]
        st = tl["starts"][no - 1]
        for k, line in enumerate(ctx["lines"]):
            p = tl["voice"]["parts"][ctx["line_idx"][k]] if "line_idx" in ctx else None
            if p is None:
                continue
            a = read_mono(p["wav"])
            i0 = int((st + line["start"]) * SR)
            i1 = min(n, i0 + len(a))
            voice[i0:i1] += a[: i1 - i0]
            line_spans.append((st + line["start"], st + line["end"], line["role"]))

    def add(sig, t, gain=1.0, pan=0.0):
        i0 = int(max(0.0, t) * SR)
        if i0 >= n:
            return
        i1 = min(n, i0 + len(sig))
        s = sig[: i1 - i0] * gain
        sfx_l[i0:i1] += s * (1.0 - max(0.0, pan))
        sfx_r[i0:i1] += s * (1.0 + min(0.0, pan))

    starts = tl["starts"]
    C = tl["ctxs"]

    def wt(no, sub, default=0.0, nth=0):
        ctx = C[no]
        hits = [w["start"] for w in ctx["words"] if sub in w["text"]]
        if len(hits) > nth:
            return hits[nth]
        return default

    # ---------------- Shot 1: hook (red frock on the seat) ----------------
    c = C[1]; st = starts[0]; d = c["dur"]
    add(_drone(d, 43, 0.6), st, 0.32, 0.0)
    add(_projector(rng, d, 0.9), st, 0.22, 0.0)
    add(_heartbeat(1.0), st + 0.5, 0.40, 0.0)
    add(_heartbeat(1.0), st + 1.35, 0.42, 0.0)
    boom1 = max(c["lines"][1]["end"] + 0.3, d - 1.05)
    add(_boom(rng, 1.6, 1.0), st + boom1, 0.90, 0.0)
    add(_whoosh(rng, 0.5, 0.8), st + boom1 - 0.12, 0.46, 0.0)

    # ---------------- Shot 2: Ravi alone, phone to Maa, empty seat ----------------
    c = C[2]; st = starts[1]; d = c["dur"]
    l0, l1 = c["lines"][0], c["lines"][1]
    add(_projector(rng, d, 0.7), st, 0.15, 0.0)
    add(_phone_vib(rng, 0.85, 1.0), st + max(0.05, l0["start"] - 0.85), 0.52, 0.15)
    add(_ping(1480, 0.14, 30, 0.6), st + l0["start"] - 0.05, 0.32, 0.15)
    add(_phone_crackle(rng, max(0.6, l0["dur"] + 0.5), 0.6), st + l0["start"] - 0.05, 0.34, 0.1)
    add(_breath(rng, 0.7, 0.5), st + l0["start"] - 0.05, 0.22, 0.0)

    # ---------------- Shot 3: Maa arrives in the corridor ----------------
    c = C[3]; st = starts[2]; d = c["dur"]
    l0, l1 = c["lines"][0], c["lines"][1]
    add(_crowd_murmur(rng, d, 0.5), st, 0.20, 0.0)
    for k in range(1, 7):
        tt = 0.10 + k * 0.36 * (l1["start"] / 2.0 + 0.01)
        if tt < l1["start"] + 0.05:
            add(_footstep(rng, 0.85), st + tt, 0.46, -0.25 + k * 0.06)
    add(_thali(rng, 0.9), st + l1["start"] + 0.25, 0.50, -0.15)
    add(_heartbeat(1.0), st + l1["start"] + 0.5, 0.38, 0.0)
    add(_drone(d, 45, 0.5), st, 0.22, 0.0)

    # ---------------- Shot 4: flashback — 22 years ago, two sisters ----------------
    c = C[4]; st = starts[3]; d = c["dur"]
    l0, l1 = c["lines"][0], c["lines"][1]
    add(_crowd_murmur(rng, d, 0.8), st, 0.26, 0.0)
    add(_crowd_laugh(rng, d - 0.3, 6, 0.7), st + 0.2, 0.42, 0.0)
    add(_projector(rng, d, 1.0), st, 0.24, 0.0)
    add(_whoosh(rng, 0.6, 0.8), st + 0.05, 0.42, 0.0)
    # soft music-box notes for the memory
    for k, f in enumerate((1320, 1568, 1320, 1760)):
        n_box = int(0.4 * SR); tq = np.arange(n_box) / SR
        box = (np.sin(2 * np.pi * f * tq) + 0.4 * np.sin(2 * np.pi * f * 2.0 * tq)) * np.exp(-tq * 7) * 0.5
        add(box, st + 0.35 + k * 0.62, 0.28, (-1) ** k * 0.2)
    for k in range(3):
        add(_footstep(rng, 0.6), st + 0.35 + k * 0.36, 0.32, -0.1 + k * 0.05)
    add(_creak(rng, 0.32, 0.4), st + l1["start"] + 0.4, 0.28, 0.0)

    # ---------------- Shot 5: the loss — eyes shut, the red frock stays ----------------
    c = C[5]; st = starts[4]; d = c["dur"]
    l0, l1, l2, l3 = c["lines"][0], c["lines"][1], c["lines"][2], c["lines"][3]
    cut = l2["start"] - 0.05
    add(_drone(max(0.6, cut), 40, 0.7), st, 0.28, 0.0)
    add(_crowd_whisper(rng, max(0.6, cut), 0.8), st + 0.1, 0.34, 0.0)
    for k in range(6):
        tt = 0.15 + k * 0.42
        if tt < cut - 0.1:
            add(_footstep(rng, 0.9), st + tt, 0.46, -0.2 + k * 0.07)
    add(_heartbeat(1.0), st + l1["start"], 0.40, 0.0)
    add(_heartbeat(1.0), st + cut - 0.35, 0.42, 0.0)
    # distant child laugh under the loss line
    n_l = int(1.3 * SR); t_l = np.arange(n_l) / SR
    laugh = np.zeros(n_l)
    for k in range(7):
        m = int(0.11 * SR); tt = np.arange(m) / SR
        syl = (np.sin(2 * np.pi * (620 - k * 14) * tt) + 0.5 * np.sin(4 * np.pi * (620 - k * 14) * tt)) * np.sin(np.pi * tt / 0.11) ** 0.7
        i0 = int(k * 0.15 * SR)
        laugh[i0:i0 + m] += syl[: max(0, min(m, n_l - i0))] * (0.9 - k * 0.09)
    add(laugh * 0.22, st + l2["start"] + 0.1, 0.55, 0.35)
    add(_boom(rng, 1.3, 0.8), st + cut, 0.62, 0.0)
    add(_whoosh(rng, 0.5, 0.7), st + cut - 0.08, 0.42, 0.0)
    add(_heartbeat(1.0), st + l3["start"] + 0.3, 0.46, 0.0)
    add(_heartbeat(1.0), st + l3["start"] + 1.15, 0.48, 0.0)

    # ---------------- Shot 6: girl on the screen, hand reaching out ----------------
    c = C[6]; st = starts[5]; d = c["dur"]
    l0 = c["lines"][0]
    add(_drone(d, 38, 0.8), st, 0.32, 0.0)
    n_sq = int(0.5 * SR); t_sq = np.arange(n_sq) / SR
    sq = np.sin(2 * np.pi * (1400 + 500 * np.sin(2 * np.pi * 7 * t_sq)) * t_sq) * np.exp(-t_sq * 5) * 0.4
    add(sq, st + 0.12, 0.46, 0.0)
    add(_boom(rng, 1.4, 1.0), st + l0["start"] + 0.35, 0.78, 0.0)
    add(_whoosh(rng, 0.7, 0.8), st + l0["start"] + 0.25, 0.44, 0.0)
    add(_crowd_whisper(rng, d - 0.2, 0.8), st + 0.2, 0.34, 0.0)

    # ---------------- Shot 7: Tina on the screen, flickering ----------------
    c = C[7]; st = starts[6]; d = c["dur"]
    l0, l1 = c["lines"][0], c["lines"][1]
    add(_drone(d, 42, 0.8), st, 0.34, 0.0)
    for k in range(9):
        tt = 0.15 + k * 0.27
        if tt < d - 0.2:
            add(_band_noise(rng, int(0.05 * SR), 1200, 6000) * np.exp(-np.arange(int(0.05 * SR)) / SR * 60),
                st + tt, 0.20 + 0.10 * rng.random(), (-1) ** k * 0.3)
    add(_boom(rng, 1.2, 0.8), st + l1["start"] + 0.05, 0.60, 0.0)
    add(_heartbeat(1.0), st + l0["start"] + 0.4, 0.40, 0.0)
    add(_heartbeat(1.0), st + l1["start"], 0.44, 0.0)
    add(_breath(rng, 0.8, 0.6), st + l1["end"] + 0.1, 0.24, 0.0)

    # ---------------- Shot 8: escape — running, the door slams ----------------
    c = C[8]; st = starts[7]; d = c["dur"]
    l0, l1 = c["lines"][0], c["lines"][1]
    slam = l1["start"] + 0.30
    add(_drone(d, 44, 0.7), st, 0.26, 0.0)
    for k in range(8):
        tt = 0.12 + k * 0.33
        if tt < slam - 0.05:
            add(_footstep(rng, 0.95), st + tt, 0.52, -0.25 + k * 0.08)
    add(_whoosh(rng, 0.6, 0.9), st + 0.1, 0.40, 0.0)
    # door slam: heavy thud + burst
    add(_boom(rng, 1.5, 1.0), st + slam, 0.86, 0.0)
    n_sl = int(0.3 * SR); t_sl = np.arange(n_sl) / SR
    add(_band_noise(rng, n_sl, 200, 4000) * np.exp(-t_sl * 26) * 0.8, st + slam, 0.50, 0.0)
    add(_heartbeat(1.0), st + slam + 0.45, 0.44, 0.0)

    # ---------------- Shot 9: home — Maa turns, her eyes are the girl's ----------------
    c = C[9]; st = starts[8]; d = c["dur"]
    l0, l1, l2, l3 = c["lines"][0], c["lines"][1], c["lines"][2], c["lines"][3]
    add(_drone(min(d, l2["start"] + 0.3), 36, 0.6), st, 0.24, 0.0)
    add(_heartbeat(1.0), st + 0.4, 0.36, 0.0)
    add(_heartbeat(1.0), st + 1.2, 0.38, 0.0)
    add(_creak(rng, 0.34, 0.5), st + l1["start"] + 0.2, 0.28, 0.2)
    # eye turn: rising tone + stinger
    eye0, eye1 = l2["start"] + 0.35, l3["start"] + 0.55
    n_r = int(max(0.5, eye1 - eye0) * SR); t_r = np.arange(n_r) / SR
    rise = np.sin(2 * np.pi * (55 + 140 * (t_r / max(0.01, eye1 - eye0)) ** 2) * t_r) * np.clip(t_r / 0.5, 0, 1)
    add(rise * 0.4, st + eye0, 0.42, 0.0)
    add(_boom(rng, 1.8, 1.0), st + l3["start"] + 0.55, 0.86, 0.0)
    add(_heartbeat(1.0), st + l3["start"] + 0.2, 0.48, 0.0)
    add(_heartbeat(1.0), st + l3["start"] + 1.1, 0.50, 0.0)
    black_at = l3["end"] + 0.34
    add(_boom(rng, 1.6, 1.0), st + black_at, 0.92, 0.0)
    add(_whoosh(rng, 0.4, 0.8), st + black_at - 0.08, 0.46, 0.0)

    # ---------------- Music bed: original code-synthesized horror cabaret bed ----------------
    # (no copyrighted song: the T-Series track caused a global Content ID block)
    music_path = WORK / "music.wav"
    horror_bed.make_bed(total, music_path)
    with wave.open(str(music_path), "rb") as r:
        mdata = np.frombuffer(r.readframes(r.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
        mch = r.getnchannels()
    if mch == 2:
        m = mdata.reshape(-1, 2)
        ml, mr = m[:, 0].copy(), m[:, 1].copy()
    else:
        ml = mr = mdata.copy()
    if len(ml) < n:
        ml = np.pad(ml, (0, n - len(ml)))
        mr = np.pad(mr, (0, n - len(mr)))
    ml, mr = ml[:n], mr[:n]

    # music envelope: duck under voice, near-silent through phone section, off at the turn
    env = np.ones(n, dtype=np.float64)

    def apply_seg(t0, t1, level, ramp=0.15):
        i0, i1 = max(0, int(t0 * SR)), min(n, int(t1 * SR))
        if i1 <= i0:
            return
        r_ = int(ramp * SR)
        seg = np.full(i1 - i0, level)
        if r_ > 0 and i1 - i0 > 2 * r_:
            seg[:r_] = np.linspace(env[i0], level, r_)
            seg[-r_:] = np.linspace(level, 1.0, r_)
        env[i0:i1] = np.minimum(env[i0:i1], seg)

    for a, b, role in line_spans:
        apply_seg(a - 0.10, b + 0.14, MUSIC_DUCK_GIRL if role == "girl" else MUSIC_DUCK, ramp=0.10)
    # phone section (shots 2-3): keep the bed almost out
    apply_seg(starts[1] + 0.1, starts[3] - 0.2, 0.24, ramp=0.3)
    # the ending: music dies when her eyes change
    eye_global = starts[8] + C[9]["lines"][2]["start"]
    apply_seg(eye_global, total + 1.0, 0.0, ramp=0.35)
    ml *= env
    mr *= env

    # voice active RMS vs bed RMS (for the mix report)
    act = np.zeros(n, dtype=bool)
    for a, b, role in line_spans:
        act[max(0, int(a * SR)): min(n, int(b * SR))] = True
    v_rms = float(np.sqrt(np.mean(voice[act] ** 2))) if act.any() else 0.0
    b_rms = float(np.sqrt(np.mean((ml[act]) ** 2))) if act.any() else 0.0

    # keep voice the loudest layer
    vpeak = float(np.max(np.abs(voice))) or 1.0
    L = voice * (0.94 / vpeak) + ml + sfx_l * SFX_GAIN
    R = voice * (0.94 / vpeak) + mr + sfx_r * SFX_GAIN
    peak = max(float(np.max(np.abs(L))), float(np.max(np.abs(R))), 1e-9)
    if peak > 0.99:
        L *= 0.99 / peak
        R *= 0.99 / peak
    raw = WORK / "mix_raw.wav"
    stereo = np.stack([L, R], axis=1)
    pcm = (np.clip(stereo, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(str(raw), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    run_ff(["-i", str(raw), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.97",
            "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", str(mix_path)])
    print(f"[audio] voice rms {20 * math.log10(v_rms + 1e-12):.1f} dBFS | bed rms under voice "
          f"{20 * math.log10(b_rms + 1e-12):.1f} dBFS | gap {(20 * math.log10(v_rms + 1e-12) - 20 * math.log10(b_rms + 1e-12)):.1f} dB")
    print(f"[audio] mix ready: {mix_path} (raw peak {peak:.2f}, total {total:.2f}s)")
    return mix_path


# ---------------------------------------------------------------------------
# Frame rendering
# ---------------------------------------------------------------------------
def render_stills(tl: dict) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    times_all = {
        1: [0.3, 2.2, tl["ctxs"][1]["dur"] - 0.8],
        2: [0.4, tl["ctxs"][2]["lines"][0]["start"] + 0.5, tl["ctxs"][2]["dur"] - 0.4],
        3: [0.3, tl["ctxs"][3]["lines"][1]["start"] + 0.4, tl["ctxs"][3]["dur"] - 0.4],
        4: [0.5, tl["ctxs"][4]["lines"][1]["start"] + 0.3, tl["ctxs"][4]["dur"] - 0.4],
        5: [0.6, tl["ctxs"][5]["lines"][0]["start"] + 0.8, tl["ctxs"][5]["lines"][2]["start"] + 0.4,
            tl["ctxs"][5]["dur"] - 0.4],
        6: [0.5, tl["ctxs"][6]["lines"][0]["start"] + 0.6, tl["ctxs"][6]["dur"] - 0.4],
        7: [0.4, tl["ctxs"][7]["lines"][1]["start"] + 0.4, tl["ctxs"][7]["dur"] - 0.4],
        8: [0.4, tl["ctxs"][8]["lines"][1]["start"] + 0.4, tl["ctxs"][8]["dur"] - 0.4],
        9: [0.5, tl["ctxs"][9]["lines"][1]["start"] + 0.5, tl["ctxs"][9]["lines"][2]["start"] + 0.8,
            tl["ctxs"][9]["lines"][3]["start"] + 0.9, tl["ctxs"][9]["dur"] - 0.6],
    }
    tiles = []
    for no in range(1, NSHOTS + 1):
        ctx = tl["ctxs"][no]
        for tt in times_all[no]:
            tt = max(0.05, min(ctx["dur"] - 0.06, tt))
            img = S.render_frame(no, tt, ctx)
            tiles.append((no, tt, img.resize((300, 534), Image.LANCZOS)))
    cols = 6
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 300, rows * 534), (10, 10, 14))
    for i, (no, tt, im) in enumerate(tiles):
        sheet.paste(im, ((i % cols) * 300, (i // cols) * 534))
    out = WORK / "stills_all.jpg"
    sheet.save(out, quality=88)
    print(f"[stills] {out} ({len(tiles)} frames)")


def render_segments(tl: dict, only: list[int] | None = None, force: bool = False) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    seg_dir = WORK / "segments"
    seg_dir.mkdir(exist_ok=True)
    for no in range(1, NSHOTS + 1):
        ctx = tl["ctxs"][no]
        d = ctx["dur"]
        seg = seg_dir / f"seg_{no:02d}.mp4"
        nframes = int(round(d * FPS))
        if only and no not in only:
            continue
        if seg.exists() and not force:
            print(f"[render] shot {no:02d}: cached ({nframes} frames)")
            continue
        t0 = time.time()
        cmd = [ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{A.RW}x{A.RH}", "-r", str(FPS), "-i", "-",
               "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
               "-r", str(FPS), str(seg)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            for i in range(nframes):
                t = i / FPS
                frame = S.render_frame(no, t, ctx)
                proc.stdin.write(frame.tobytes())
                if (i + 1) % 60 == 0:
                    print(f"[render] shot {no:02d} {i + 1}/{nframes} ({time.time() - t0:.0f}s)", flush=True)
        finally:
            if proc.stdin:
                proc.stdin.close()
            err = proc.stderr.read().decode("utf-8", "ignore") if proc.stderr else ""
            rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg encode failed for shot {no}: {err[-1200:]}")
        got = qa.probe_video(seg)
        print(f"[render] shot {no:02d}: {nframes} frames, {got['duration']:.2f}s in {time.time() - t0:.1f}s", flush=True)


def concat_and_mux(tl: dict) -> Path:
    seg_dir = WORK / "segments"
    concat_list = WORK / "concat.txt"
    concat_list.write_text("".join(f"file '{seg_dir / f'seg_{no:02d}.mp4'}'\n" for no in range(1, NSHOTS + 1)),
                           encoding="utf-8")
    combined = WORK / "combined.mp4"
    run_ff(["-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(combined)])
    mix = build_audio(tl)
    ass = WORK / "captions.ass"
    ass.write_text(build_ass(tl), encoding="utf-8")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fonts_arg = str(FONT_DIR).replace("\\", "/").replace(":", r"\:")
    vf = (f"scale={WIDTH}:{HEIGHT}:flags=lanczos,eq=contrast=1.05:saturation=1.07,"
          f"ass={str(ass).replace(':', r'\:')}:fontsdir='{fonts_arg}'")
    run_ff(["-i", str(combined), "-i", str(mix), "-vf", vf, "-map", "0:v", "-map", "1:a",
            "-c:v", "libx264", "-preset", "medium", "-crf", "25", "-maxrate", "4M", "-bufsize", "8M",
            "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart",
            "-t", f"{tl['total']:.3f}", str(OUT_PATH)], timeout=1200)
    print(f"[mux] final: {OUT_PATH}")
    return OUT_PATH


def qc_frames(tl: dict) -> None:
    qdir = WORK / "qc"
    qdir.mkdir(parents=True, exist_ok=True)
    info = qa.probe_video(OUT_PATH)
    print("[qc] probe:", json.dumps(info, ensure_ascii=False))
    times = []
    for no in range(1, NSHOTS + 1):
        st, d = tl["starts"][no - 1], tl["ctxs"][no]["dur"]
        times += [st + d * 0.30, st + d * 0.62, st + d * 0.92]
    tiles = []
    for i, t in enumerate(times):
        shot = qdir / f"q_{i:02d}.png"
        run_ff(["-ss", f"{max(0.05, t):.2f}", "-i", str(OUT_PATH), "-frames:v", "1", "-update", "1",
                "-f", "image2", "-c:v", "png", str(shot)])
        tiles.append((t, Image.open(shot).convert("RGB").resize((300, 534), Image.LANCZOS)))
    cols = 6
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 300, rows * 534), (8, 8, 12))
    for i, (t, im) in enumerate(tiles):
        sheet.paste(im, ((i % cols) * 534 // 534 * 300, (i // cols) * 534))
    out = WORK / "qc_sheet.jpg"
    sheet.save(out, quality=88)
    print(f"[qc] contact sheet: {out}")
    size_mb = OUT_PATH.stat().st_size / (1024 * 1024)
    expected = tl["total"]
    problems = []
    if not (44.0 <= info["duration"] <= 76.0):
        problems.append(f"duration {info['duration']:.2f}")
    if (info["width"], info["height"]) != (WIDTH, HEIGHT):
        problems.append(f"size {info['width']}x{info['height']}")
    if abs(info["fps"] - FPS) > 0.1:
        problems.append(f"fps {info['fps']}")
    if not (info["has_audio"] and info["has_video"]):
        problems.append("missing stream")
    if abs(info["duration"] - expected) > 0.4:
        problems.append(f"duration {info['duration']:.2f} != timeline {expected:.2f}")
    print("[qc] qa problems:", problems or "none")
    print(f"[qc] size: {size_mb:.2f} MB")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--voice", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--audio", action="store_true")
    ap.add_argument("--mux", action="store_true")
    ap.add_argument("--qc", action="store_true")
    args = ap.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    voice = process_voice(force=args.voice or args.force)
    meta = json.loads(VOICE_META.read_text(encoding="utf-8"))
    # remember the index of each line in voice["parts"] for the timeline
    tl = build_timeline(voice)
    idx = 0
    for no in range(1, NSHOTS + 1):
        k = len(tl["ctxs"][no]["lines"])
        tl["ctxs"][no]["line_idx"] = list(range(idx, idx + k))
        idx += k
    print(f"[timeline] total {tl['total']:.2f}s | durs: "
          + ", ".join(f"{n}:{d:.2f}" for n, d in zip(range(1, NSHOTS + 1), tl["durs"])))
    if args.stills:
        render_stills(tl)
    if args.audio:
        build_audio(tl, force=True)
    if args.render:
        only = [int(x) for x in args.only.split(",") if x.strip()] if args.only else None
        render_segments(tl, only=only, force=args.force)
    if args.mux:
        concat_and_mux(tl)
    if args.qc:
        qc_frames(tl)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
