"""Producer for "आख़िरी ट्रेन के बाद की चाय": voice -> timeline -> animation -> sound -> captions -> FINAL.mp4.

Usage:
  python tools/chai_produce.py --stills     # test contact sheets (fast)
  python tools/chai_produce.py --render     # render shot clips
  python tools/chai_produce.py --mux        # mux final mp4 + QA frames
  python tools/chai_produce.py --all        # everything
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

from shorts import qa, sfx, tts  # noqa: E402
from shorts import chai_art as A  # noqa: E402
from shorts import chai_scenes as S  # noqa: E402
from shorts.settings import FONT_DIR, FPS, HEIGHT, WIDTH  # noqa: E402

VOICE_META = ROOT / "tmp" / "chai_voice" / "voice.json"
WORK = ROOT / "tmp" / "chai_final"
OUT_DIR = ROOT / "output" / "chai_final"
OUT_PATH = OUT_DIR / "FINAL.mp4"
ATEMPO = 1.30
VOICE_LEAD = 0.13
SR = 44100

MINS = {1: 3.9, 2: 3.6, 3: 3.5, 4: 4.1, 5: 3.8, 6: 4.1, 7: 3.7, 8: 3.8, 9: 3.8, 10: 3.4, 11: 3.9, 12: 4.4}

HIGHLIGHT = ["चाय", "औरत", "कमलपुर", "मुन्ना", "पापा", "ट्रेन", "आख़िरी", "पंद्रह", "सफ़ेद", "साड़ी",
             "सिक्का", "बर्फ़", "नाम", "तस्वीर", "माँ", "बेटा", "तीस", "पटरी", "चीनी", "पैर"]


def ffmpeg_bin() -> str:
    return tts.ffmpeg_exe()


def run_ff(args: list[str], timeout: int = 900) -> None:
    proc = subprocess.run([ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args],
                          capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {' '.join(args)}\n{proc.stderr[-1500:]}")


# ---------------------------------------------------------------------------
# Voice processing (master timeline)
# ---------------------------------------------------------------------------

def process_voice(force=False) -> dict:
    WORK.mkdir(parents=True, exist_ok=True)
    meta = json.loads(VOICE_META.read_text(encoding="utf-8"))
    cache = WORK / "voice_processed.json"
    if cache.exists() and not force:
        old = json.loads(cache.read_text(encoding="utf-8"))
        if len(old.get("parts", [])) == len(meta["parts"]) and all(Path(p["wav"]).exists() for p in old["parts"]):
            return old
    chain = ("aresample=44100,atempo=%.3f,highpass=f=65,"
             "equalizer=f=110:t=q:w=1.0:g=3.5,equalizer=f=3000:t=q:w=1.5:g=1.6,"
             "acompressor=threshold=-20dB:ratio=3:attack=10:release=180:makeup=2,"
             "aecho=0.8:0.7:55|110:0.16|0.08,alimiter=limit=0.95") % ATEMPO
    parts = []
    for i, p in enumerate(meta["parts"]):
        out = WORK / f"voice_{i + 1:02d}.wav"
        run_ff(["-i", p["audio"], "-af", chain, "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(out)])
        dur = tts.media_duration(out)
        parts.append({"i": i + 1, "text": p["text"], "wav": str(out), "dur": dur})
        print(f"[voice] line {i + 1:02d}: raw {p['duration']:.2f}s -> {dur:.2f}s")
    data = {"lines": meta["lines"], "parts": parts, "total": sum(p["dur"] for p in parts)}
    cache.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[voice] processed total: {data['total']:.2f}s")
    return data


def _wfind(words: list[dict], sub: str, default: float) -> float:
    for w in words:
        if sub in str(w.get("text", "")):
            return float(w["start"])
    return float(default)


# ---------------------------------------------------------------------------
# Timeline + scene contexts
# ---------------------------------------------------------------------------

def build_timeline(voice: dict) -> dict:
    parts = voice["parts"]
    d = [p["dur"] for p in parts]
    ctxs = {}
    starts = []
    acc = 0.0
    for no in range(1, 13):
        vd = d[no - 1]
        dur = max(MINS[no], vd + VOICE_LEAD + 0.06)
        words = tts.estimate_words(parts[no - 1]["text"], vd)
        words = [{"start": w["start"] + VOICE_LEAD, "end": w["end"] + VOICE_LEAD, "text": w["text"]} for w in words]
        ctxs[no] = {"no": no, "dur": dur, "vd": vd, "text": parts[no - 1]["text"], "words": words, "t0": acc}
        starts.append(acc)
        acc += dur

    # Shot 13: line 13 (the blessing) + line 14 (next night, loops into line 1).
    lead13 = 0.28
    d13, d14 = d[12], d[13]
    w13 = tts.estimate_words(parts[12]["text"], d13)
    w14 = tts.estimate_words(parts[13]["text"], d14)
    feet0 = lead13 + _wfind(w13, "पैर", d13 * 0.22) - 0.15
    smile0 = lead13 + _wfind(w13, "मुस्कुरा", d13 * 0.70) - 0.10
    beta0 = lead13 + _wfind(w13, "बेटा", d13 * 0.90)
    cutA = lead13 + d13 + 0.50
    t14_start = cutA + 0.30
    train0 = t14_start + _wfind(w14, "ट्रेन", d14 * 0.30) - 0.45
    woman0 = t14_start + _wfind(w14, "औरत", d14 * 0.62) - 0.12
    dur13 = t14_start + d14 + 1.15
    words13 = [{"start": w["start"] + lead13, "end": w["end"] + lead13, "text": w["text"]} for w in w13]
    words13 += [{"start": w["start"] + t14_start, "end": w["end"] + t14_start, "text": w["text"]} for w in w14]
    words13.sort(key=lambda w: w["start"])
    ev = {"lead13": lead13, "cutA": cutA, "t14_start": t14_start, "feet0": feet0, "smile0": smile0,
          "beta0": beta0, "train0": train0, "woman0": woman0}
    ctxs[13] = {"no": 13, "dur": dur13, "vd": d13 + d14,
                "text": parts[12]["text"] + " " + parts[13]["text"], "words": words13, "t0": acc, "ev": ev}
    starts.append(acc)
    acc += dur13
    total = acc
    return {"ctxs": ctxs, "starts": starts, "durs": [ctxs[n]["dur"] for n in range(1, 14)], "total": total,
            "ev13": ev, "voice": voice}


# ---------------------------------------------------------------------------
# ASS captions + hook + end title
# ---------------------------------------------------------------------------

def _ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def _hl(word: str) -> str:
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
        "Style: Caption,Mukta,86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,8,3,2,60,60,360,1\n"
        "Style: Hook,Mukta,78,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,10,4,8,50,50,120,1\n"
        "Style: Title,Mukta,64,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,8,3,5,40,40,0,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    evs = []

    def caption_chunks(ctx):
        words = ctx["words"]
        base, dur = ctx["t0"], ctx["dur"]
        cur, chunks = [], []
        for w in words:
            trial = cur + [w]
            text = " ".join(x["text"] for x in trial)
            endp = cur[-1]["text"][-1:] if cur else ""
            if cur and (len(trial) > 5 or len(text) > 24
                        or (endp in "।?!" and len(cur) >= 1)
                        or (endp in "," and len(cur) >= 2)
                        or (w["start"] - cur[-1]["end"] > 0.55)):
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
        i = 1
        while i < len(chunks):
            if (len(chunks[i]) == 1 and len(chunks[i - 1]) + 1 <= 6
                    and len(" ".join(x["text"] for x in chunks[i - 1] + chunks[i])) <= 32):
                chunks[i - 1].extend(chunks.pop(i))
            else:
                i += 1
        out = []
        for i, ch in enumerate(chunks):
            start = ch[0]["start"]
            end = ch[-1]["end"] + 0.30
            if i + 1 < len(chunks):
                end = min(end, chunks[i + 1][0]["start"] - 0.04)
            end = min(end, max(start + 0.45, dur - 0.02))
            out.append((base + start, base + end, ch))
        return out

    for no in range(1, 14):
        for t0, t1, ch in caption_chunks(tl["ctxs"][no]):
            if t1 - t0 < 0.18:
                continue
            text = _caption_event_text(ch)
            evs.append(
                f"Dialogue: 0,{_ass_time(t0)},{_ass_time(t1)},Caption,,0,0,0,,"
                f"{{\\fad(50,40)\\fscx108\\fscy108\\t(0,90,\\fscx100\\fscy100)}}{text}"
            )

    total = tl["total"]
    hook = "आख़िरी ट्रेन के {\\c&H5AD7FF&}बाद{\\c&HFFFFFF&}..."
    evs.append(
        f"Dialogue: 1,{_ass_time(0.02)},{_ass_time(3.05)},Hook,,0,0,0,,"
        f"{{\\fad(110,200)\\fscx112\\fscy112\\t(0,150,\\fscx100\\fscy100)}}{hook}"
    )
    title1 = "आख़िरी ट्रेन के बाद"
    title2 = "की चाय"
    evs.append(
        f"Dialogue: 1,{_ass_time(total - 1.72)},{_ass_time(total - 0.03)},Title,,0,0,0,,"
        f"{{\\an5\\pos(540,470)\\fad(260,140)\\fscx104\\fscy104\\t(0,240,\\fscx100\\fscy100)}}{title1}\\N{title2}"
    )
    return header + "\n".join(evs) + "\n"


# ---------------------------------------------------------------------------
# Sound design (synced SFX) + music + mix
# ---------------------------------------------------------------------------

def _norm(x: np.ndarray, peak: float = 1.0) -> np.ndarray:
    m = float(np.max(np.abs(x))) or 1.0
    return x / m * peak


def _tick(rng):
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 2100 * t) * np.exp(-t * 130) * 0.5 + np.sin(2 * np.pi * 950 * t) * np.exp(-t * 90) * 0.3)


def _footstep(rng, strength=1.0):
    n = int(0.24 * SR)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (70 * np.exp(-t * 8) + 42) * t) * np.exp(-t * 18)
    scuff = _norm(sfx._spectral_gain(rng.standard_normal(n), "low")) * np.exp(-t * 22)
    return (0.9 * thump + 0.35 * scuff) * strength


def _creak(rng, dur, strength=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    drift = 195 + 55 * np.sin(2 * np.pi * 0.45 * t + rng.random() * 6) + 30 * np.sin(2 * np.pi * 1.3 * t + 1.0)
    drift += 18 * np.cumsum(rng.standard_normal(n)) / SR * 16
    ph = 2 * np.pi * np.cumsum(drift) / SR
    saw = sum(np.sin(k * ph + k * 0.3) / k for k in range(1, 9))
    env = np.clip(t / 0.10, 0, 1) * np.clip((dur - t) / 0.25, 0, 1)
    stutter = 0.55 + 0.45 * (np.sin(2 * np.pi * 1.7 * t + 0.4) > 0.2)
    env = env * stutter
    whisper = _norm(sfx._spectral_gain(rng.standard_normal(n), "mid")) * env * 0.10
    return (0.32 * saw * env + whisper) * strength


def _rustle(rng, dur, strength=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = _norm(sfx._spectral_gain(rng.standard_normal(n), "mid"))
    env = np.clip(t / 0.08, 0, 1) * np.clip((dur - t) / 0.15, 0, 1)
    flutter = 0.55 + 0.45 * np.abs(np.sin(2 * np.pi * (3.5 + rng.random()) * t + rng.random() * 5))
    return noise * env * flutter * 0.55 * strength


def _whoosh(rng, dur=0.5, strength=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = _norm(sfx._spectral_gain(rng.standard_normal(n), "wind"))
    env = np.sin(np.clip(t / dur, 0, 1) * np.pi) ** 1.4
    return noise * env * 0.55 * strength


def _boom(rng, dur=1.5, strength=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    drop = 78 * np.exp(-t * 2.2) + 30
    low = np.sin(2 * np.pi * np.cumsum(drop) / SR) * np.exp(-t * 2.4)
    burst = _norm(rng.standard_normal(n)) * np.exp(-t * 18) * 0.22
    return (low + burst) * strength


def _ping(freq=1500.0, dur=0.12, decay=40.0, strength=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(2 * np.pi * freq * 1.52 * t)) * np.exp(-t * decay) * strength


def _shimmer():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for f in (1760, 2349, 2960, 3520):
        sig += np.sin(2 * np.pi * f * t) * (0.35 + 0.25 * np.sin(2 * np.pi * 6 * t + f))
    return sig * np.exp(-t * 3.4) * np.clip(t / 0.03, 0, 1) * 0.22


def _breath(rng, dur=0.9, strength=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = _norm(sfx._spectral_gain(rng.standard_normal(n), "wind"))
    env = np.sin(np.clip(t / dur, 0, 1) * np.pi) ** 1.6
    hum = np.sin(2 * np.pi * 110 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 5.5 * t)) * 0.25
    return (noise * 0.7 + hum) * env * strength


def _heartbeat(strength=1.0):
    n = int(0.55 * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for off, amp in ((0.0, 1.0), (0.24, 0.62)):
        tt = t - off
        m = tt >= 0
        sig[m] += np.sin(2 * np.pi * (52 * np.exp(-tt[m] * 6) + 34) * tt[m]) * np.exp(-tt[m] * 16) * amp
    return sig * strength


def _click(strength=1.0):
    n = int(0.10 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1400 * t) * np.exp(-t * 70) + 0.5 * np.sin(2 * np.pi * 520 * t) * np.exp(-t * 46)) * strength


def _glass_clink(strength=1.0):
    """Steel tumbler / coin clink: bright inharmonic pings."""
    n = int(0.32 * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for f, a, d in ((2180, 1.0, 26), (3320, 0.55, 34), (4760, 0.30, 48), (1180, 0.35, 18)):
        sig += np.sin(2 * np.pi * f * t) * np.exp(-t * d) * a
    return sig * np.clip(t / 0.002, 0, 1) * strength


def _train(rng, dur, strength=1.0):
    n = max(1, int(dur * SR))
    t = np.arange(n) / SR
    rumble = _norm(sfx._spectral_gain(rng.standard_normal(n), "low"))
    clack = np.zeros(n)
    tt, k = 0.0, 0
    while tt < dur - 0.08:
        L = int(0.09 * SR)
        u = np.arange(L) / SR
        hit = (np.sin(2 * np.pi * (120 * np.exp(-u * 30) + 60) * u) * np.exp(-u * 26)
               + _norm(sfx._spectral_gain(rng.standard_normal(L), "low")) * np.exp(-u * 40) * 0.5)
        i0 = int(tt * SR)
        m = min(L, n - i0)
        if m > 0:
            clack[i0:i0 + m] += hit[:m] * (0.95 if k % 2 == 0 else 0.62)
        tt += 0.235
        k += 1
    env = np.clip(t / 0.22, 0, 1) * np.clip((dur - t) / 0.32, 0, 1)
    env = env * (0.55 + 0.45 * np.sin(np.clip(t / dur, 0, 1) * np.pi))
    return (rumble * 0.55 + clack * 0.85) * env * strength


def _pour(rng, dur, strength=1.0):
    n = max(1, int(dur * SR))
    t = np.arange(n) / SR
    hiss = _norm(sfx._spectral_gain(rng.standard_normal(n), "mid"))
    bub = 0.5 + 0.5 * np.sin(2 * np.pi * (18 + 10 * np.sin(2 * np.pi * 1.7 * t)) * t)
    env = np.clip(t / 0.12, 0, 1) * np.clip((dur - t) / 0.2, 0, 1)
    return (hiss * 0.6 + hiss * bub * 0.5) * env * 0.42 * strength


def _cough(rng, strength=1.0):
    n = int(0.55 * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for off, amp in ((0.0, 1.0), (0.26, 0.8), (0.46, 0.5)):
        L = int(0.14 * SR)
        u = np.arange(L) / SR
        env = np.clip(u / 0.015, 0, 1) * np.exp(-u * 24)
        c = _norm(sfx._spectral_gain(rng.standard_normal(L), "mid")) * env * 0.8
        c += np.sin(2 * np.pi * (150 + 40 * np.sin(2 * np.pi * 9 * u)) * u) * env * 0.35
        i0 = int(off * SR)
        m = min(L, n - i0)
        if m > 0:
            sig[i0:i0 + m] += c[:m] * amp
    return sig * 0.5 * strength


def _chime(freq=880.0, dur=1.6, strength=1.0):
    """Soft bell/pad note for the emotional beats."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for k, a in ((1.0, 1.0), (2.0, 0.42), (3.0, 0.2), (4.01, 0.1)):
        sig += np.sin(2 * np.pi * freq * k * t) * a * np.exp(-t * (1.7 + 0.8 * k))
    return sig * np.clip(t / 0.012, 0, 1) * 0.26 * strength


def build_audio(tl: dict, force=False) -> Path:
    WORK.mkdir(parents=True, exist_ok=True)
    mix_path = WORK / "mix.wav"
    if mix_path.exists() and not force:
        return mix_path
    total = tl["total"]
    starts = tl["starts"]
    n = int(math.ceil(total * SR))
    voice = np.zeros(n, dtype=np.float64)
    sfx_l = np.zeros(n, dtype=np.float64)
    sfx_r = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(57)

    def read_mono(path) -> np.ndarray:
        with wave.open(str(path), "rb") as r:
            assert r.getframerate() == SR, r.getframerate()
            frames = r.readframes(r.getnframes())
            ch = r.getnchannels()
        a = np.frombuffer(frames, dtype=np.int16).astype(np.float64) / 32768.0
        if ch > 1:
            a = a.reshape(-1, ch).mean(axis=1)
        return a

    parts = tl["voice"]["parts"]
    vpos = []
    for no in range(1, 13):
        vpos.append((no, starts[no - 1] + VOICE_LEAD, no - 1))
    ev13 = tl["ev13"]
    vpos.append((13, starts[12] + ev13["lead13"], 12))
    vpos.append((13, starts[12] + ev13["t14_start"], 13))
    for no, pos, idx in vpos:
        a = read_mono(parts[idx]["wav"])
        i0 = int(pos * SR)
        i1 = min(n, i0 + len(a))
        voice[i0:i1] += a[: i1 - i0]

    def add(sig, t, gain=1.0, pan=0.0):
        i0 = int(max(0.0, t) * SR)
        if i0 >= n:
            return
        i1 = min(n, i0 + len(sig))
        s = sig[: i1 - i0] * gain
        sfx_l[i0:i1] += s * (1.0 - max(0.0, pan))
        sfx_r[i0:i1] += s * (1.0 + min(0.0, pan))

    def ticks(st, dur, gain=0.22, pan=0.05, step=0.5, offset=0.35):
        tt = offset
        while tt < dur - 0.15:
            add(_tick(rng), st + tt, gain, pan)
            tt += step

    def steps(st, dur, gain=0.30, step=0.38, pan=0.1):
        tt = 0.05
        while tt < dur - 0.05:
            add(_footstep(rng, 0.6), st + tt, gain, pan)
            tt += step

    for no in range(1, 14):
        ctx = tl["ctxs"][no]
        st = starts[no - 1]
        dur = ctx["dur"]
        ev = S.events(no, ctx)
        if no == 1:
            ticks(st, dur, 0.20, 0.05, 0.5, 0.30)
            add(_breath(rng, 1.4, 0.5), st + 0.15, 0.24, 0.0)
            add(_heartbeat(1.0), st + 0.55, 0.42, 0.0)
            tilt = ev["tilt"]
            add(_boom(rng, 1.5, 0.8), st + tilt, 0.52, 0.0)
            add(_shimmer(), st + tilt + 0.03, 0.34, 0.0)
            add(_whoosh(rng, 0.6, 0.8), st + max(0.0, tilt - 0.15), 0.32, 0.1)
            add(_glass_clink(0.7), st + ev["arm0"] + 0.35, 0.26, 0.08)
        elif no == 2:
            ticks(st, dur, 0.16, 0.05, 0.5, 0.25)
            p0, p1 = ev["pour0"], ev["pour1"]
            add(_pour(rng, p1 - p0, 1.0), st + p0, 0.36, 0.05)
            add(_glass_clink(0.6), st + p1 - 0.05, 0.20, 0.05)
            for k in range(5):
                add(_footstep(rng, 0.35), st + 0.08 + k * 0.62, 0.22, 0.1 + k * 0.08)
        elif no == 3:
            tr0, tr1 = ev["tr0"], ev["tr1"]
            add(_train(rng, tr1 - tr0, 1.0), st + tr0, 0.52, -0.05)
            add(_whoosh(rng, 0.45, 0.6), st + ev["point0"] - 0.1, 0.26, 0.1)
            add(_heartbeat(1.0), st + ev["point1"], 0.38, 0.0)
            add(_boom(rng, 1.4, 0.7), st + ev["warn0"], 0.42, 0.0)
        elif no == 4:
            add(_breath(rng, 1.3, 0.5), st + 0.1, 0.22, 0.0)
            add(_cough(rng, 0.75), st + max(0.08, ev["fever0"]), 0.44, -0.05)
            add(_cough(rng, 0.55), st + ev["fever0"] + 1.0, 0.34, -0.05)
            add(_heartbeat(1.0), st + ev["med0"], 0.36, 0.0)
            add(_rustle(rng, 0.35, 0.7), st + ev["med0"] - 0.05, 0.26, 0.1)
            add(_footstep(rng, 0.5), st + ev["go0"] + 0.10, 0.28, 0.12)
            add(_footstep(rng, 0.5), st + ev["go0"] + 0.48, 0.30, 0.16)
            add(_footstep(rng, 0.5), st + ev["go0"] + 0.84, 0.30, 0.2)
        elif no == 5:
            ticks(st, ev["rev1"] + 0.3, 0.42, 0.0, 0.5, 0.18)
            ticks(st + ev["rev1"] + 0.3, dur - ev["rev1"] - 0.3, 0.20, 0.05, 0.5, 0.15)
            add(_whoosh(rng, 0.7, 0.8), st + ev["rev0"], 0.30, 0.0)
            add(_boom(rng, 1.7, 0.9), st + ev["appear0"], 0.58, 0.0)
            add(_shimmer(), st + ev["appear0"] + 0.04, 0.42, 0.0)
            add(_heartbeat(1.0), st + ev["appear0"] + 0.12, 0.42, 0.0)
            add(_breath(rng, 1.1, 0.8), st + ev["look"], 0.30, 0.05)
        elif no == 6:
            add(_heartbeat(1.0), st + 0.3, 0.40, 0.0)
            add(_glass_clink(0.8), st + ev["say1"] - 0.04, 0.34, 0.05)
            add(_pour(rng, 0.4, 0.5), st + ev["say1"] - 0.3, 0.14, 0.05)
            add(_glass_clink(1.0), st + ev["coin0"] + 0.34, 0.46, 0.05)
            add(_ping(2600, 0.18, 30, 0.7), st + ev["coin0"] + 0.46, 0.22, 0.05)
            add(_shimmer(), st + ev["cold0"], 0.34, 0.0)
            add(_heartbeat(1.0), st + ev["cold0"] + 0.1, 0.44, 0.0)
            add(_breath(rng, 0.9, 0.7), st + ev["cold0"], 0.28, 0.0)
        elif no == 7:
            add(_breath(rng, 1.8, 0.6), st + 0.15, 0.26, 0.0)
            tm0, tm1 = ev["tm0"], ev["tm1"]
            add(_train(rng, tm1 - tm0 + 0.4, 0.7), st + tm0, 0.26, -0.2)
            add(_heartbeat(1.0), st + ev["look"], 0.36, 0.0)
            add(_chime(392.0, 1.8, 0.5), st + ev["look"], 0.16, 0.0)
        elif no == 8:
            add(_heartbeat(1.0), st + 0.25, 0.42, 0.0)
            add(_heartbeat(1.0), st + 1.35, 0.42, 0.0)
            add(_creak(rng, 0.5, 0.5), st + ev["hand0"], 0.24, 0.1)
            add(_whoosh(rng, 0.5, 0.6), st + ev["ask0"] - 0.1, 0.22, 0.05)
            add(_boom(rng, 1.5, 0.8), st + ev["ask0"], 0.46, 0.0)
            add(_breath(rng, 0.9, 0.8), st + ev["ask0"] + 0.05, 0.26, 0.05)
            add(_boom(rng, 1.1, 0.6), st + ev["mouth0"], 0.30, 0.0)
        elif no == 9:
            r0 = ev["run0"]
            add(_footstep(rng, 0.7), st + r0 + 0.06, 0.42, -0.15)
            add(_footstep(rng, 0.7), st + r0 + 0.26, 0.46, -0.12)
            add(_footstep(rng, 0.7), st + r0 + 0.46, 0.44, -0.08)
            add(_heartbeat(1.0), st + 0.2, 0.44, 0.0)
            add(_boom(rng, 1.4, 0.8), st + ev["cover0"], 0.54, -0.05)
            add(_rustle(rng, 0.4, 0.7), st + ev["cover0"], 0.26, -0.05)
            add(_whoosh(rng, 0.45, 0.8), st + ev["turn0"], 0.34, 0.1)
            add(_boom(rng, 1.6, 0.9), st + ev["turn0"] + 0.05, 0.54, 0.05)
            add(_shimmer(), st + ev["turn0"] + 0.2, 0.42, 0.05)
        elif no == 10:
            add(_heartbeat(1.0), st + 0.2, 0.42, 0.0)
            add(_rustle(rng, 0.5, 0.8), st + ev["out0"], 0.34, -0.05)
            add(_creak(rng, 0.4, 0.5), st + ev["out1"] - 0.2, 0.20, 0.05)
            add(_boom(rng, 1.4, 0.7), st + ev["pic0"], 0.36, 0.0)
        elif no == 11:
            add(_breath(rng, 1.4, 0.6), st + 0.1, 0.24, 0.0)
            add(_rustle(rng, 0.4, 0.6), st + ev["touch0"], 0.26, 0.12)
            add(_ping(1480, 0.3, 20, 0.8), st + ev["drop0"] + 0.45, 0.26, 0.02)
            add(_chime(587.0, 2.0, 0.6), st + ev["drop0"] + 0.5, 0.18, 0.0)
            add(_heartbeat(1.0), st + ev["boy0"], 0.36, 0.0)
        elif no == 12:
            add(_heartbeat(1.0), st + 0.25, 0.44, 0.0)
            add(_boom(rng, 1.8, 0.8), st + ev["rec0"], 0.46, 0.0)
            add(_shimmer(), st + ev["rec0"] + 0.03, 0.42, 0.0)
            add(_chime(587.0, 2.2, 0.7), st + ev["rec1"], 0.20, 0.0)
            add(_breath(rng, 1.2, 0.7), st + ev["grief0"], 0.30, 0.1)
            add(_cough(rng, 0.4), st + ev["grief0"] + 0.1, 0.16, 0.15)
        elif no == 13:
            feet0, smile0, cutA = ev["feet0"], ev["smile0"], ev["cutA"]
            # Part A
            add(_rustle(rng, 0.6, 0.7), st + feet0, 0.30, -0.05)
            add(_footstep(rng, 0.5), st + feet0 + 0.15, 0.26, -0.05)
            add(_chime(784.0, 2.4, 0.9), st + smile0, 0.34, 0.0)
            add(_shimmer(), st + smile0 + 0.08, 0.34, 0.0)
            add(_breath(rng, 1.2, 0.6), st + smile0 + 0.1, 0.22, 0.0)
            add(_chime(1175.0, 2.6, 0.6), st + ev["beta0"], 0.24, 0.0)
            add(_whoosh(rng, 0.7, 0.5), st + cutA - 0.35, 0.22, 0.0)
            # Part B
            tr0 = ev["train0"]
            add(_train(rng, 1.2, 0.8), st + tr0, 0.44, 0.1)
            ticks(st, dur - (cutA + 0.2), 0.18, 0.05, 0.5, cutA + 0.5)
            w0 = ev["woman0"]
            add(_chime(784.0, 2.2, 0.7), st + w0, 0.22, 0.0)
            add(_glass_clink(0.6), st + w0 + 0.15, 0.20, 0.05)
            add(_glass_clink(0.5), st + w0 + 0.40, 0.16, 0.08)
            add(_breath(rng, 1.6, 0.5), st + w0 + 0.2, 0.18, 0.0)

    # dark ambient score, swelling from the photo reveal to the blessing
    music_path = WORK / "music.wav"
    try:
        sfx.make_music(total, starts, starts[10], music_path, seed=57)
        with wave.open(str(music_path), "rb") as r:
            mdata = np.frombuffer(r.readframes(r.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
            mch = r.getnchannels()
        if mch == 2:
            m = mdata.reshape(-1, 2)
            ml = m[:, 0].copy()
            mr = m[:, 1].copy()
        else:
            ml = mr = mdata.copy()
        if len(ml) < n:
            ml = np.pad(ml, (0, n - len(ml)))
            mr = np.pad(mr, (0, n - len(mr)))
        ml, mr = ml[:n], mr[:n]
        MUSIC_GAIN = 0.62
    except Exception as exc:  # noqa: BLE001
        print(f"[audio] music failed: {exc}")
        ml = mr = np.zeros(n)
        MUSIC_GAIN = 0.0

    SFX_GAIN = 0.84
    L = voice + ml * MUSIC_GAIN + sfx_l * SFX_GAIN
    R = voice + mr * MUSIC_GAIN + sfx_r * SFX_GAIN
    peak = max(float(np.max(np.abs(L))), float(np.max(np.abs(R))), 1e-9)
    if peak > 0.98:
        L *= 0.98 / peak
        R *= 0.98 / peak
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
    print(f"[audio] mix ready: {mix_path} (raw peak {peak:.2f}, voice sum {tl['voice']['total']:.1f}s, total {total:.1f}s)")
    return mix_path


# ---------------------------------------------------------------------------
# Frame rendering
# ---------------------------------------------------------------------------

def render_stills(tl: dict) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    picks = {
        1: [0.05, 0.55, 0.95], 2: [0.2, 0.6, 0.9], 3: [0.3, 0.62, 0.92], 4: [0.2, 0.55, 0.9],
        5: [0.25, 0.7, 0.95], 6: [0.3, 0.62, 0.94], 7: [0.25, 0.62, 0.92], 8: [0.3, 0.62, 0.94],
        9: [0.2, 0.55, 0.9], 10: [0.3, 0.65, 0.92], 11: [0.35, 0.7, 0.95], 12: [0.3, 0.7, 0.94],
    }
    t_all = time.time()
    for group, nos in ((1, range(1, 6)), (2, range(6, 11)), (3, range(11, 14))):
        tiles = []
        for no in nos:
            ctx = tl["ctxs"][no]
            dur = ctx["dur"]
            if no == 13:
                ev = ctx["ev"]
                times = [min(dur - 0.05, x) for x in [ev["feet0"] + 0.35, ev["smile0"] + 0.35,
                                                      ev["cutA"] - 0.45, ev["cutA"] + 0.6,
                                                      ev["train0"] + 0.5, ev["woman0"] + 0.5,
                                                      ev["woman0"] + 1.5, dur - 1.0]]
            else:
                times = [round(dur * p, 2) for p in picks[no]]
            for tt in times:
                img = S.render_frame(no, max(0.0, tt), ctx)
                tiles.append((no, tt, img.resize((360, 640), Image.LANCZOS)))
        cols = 6
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 360, rows * 640), (10, 10, 14))
        for i, (no, tt, im) in enumerate(tiles):
            sheet.paste(im, ((i % cols) * 360, (i // cols) * 640))
        out = WORK / f"stills_{group}.jpg"
        sheet.save(out, quality=88)
        print(f"[stills] {out} ({len(tiles)} frames)")
    print(f"[stills] done in {time.time() - t_all:.1f}s")


def render_segments(tl: dict, only: list[int] | None = None, force: bool = False) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    seg_dir = WORK / "segments"
    seg_dir.mkdir(exist_ok=True)
    total_frames = 0
    for no in range(1, 14):
        ctx = tl["ctxs"][no]
        dur = ctx["dur"]
        seg = seg_dir / f"seg_{no:02d}.mp4"
        nframes = int(round(dur * FPS))
        total_frames += nframes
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
                if (i + 1) % 30 == 0:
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
    print(f"[render] total target frames: {total_frames} ({total_frames / FPS:.2f}s)")


def concat_and_mux(tl: dict) -> Path:
    seg_dir = WORK / "segments"
    concat_list = WORK / "concat.txt"
    concat_list.write_text("".join(f"file '{seg_dir / f'seg_{no:02d}.mp4'}'\n" for no in range(1, 14)), encoding="utf-8")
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
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart",
            "-t", f"{tl['total']:.3f}", str(OUT_PATH)], timeout=1200)
    print(f"[mux] final: {OUT_PATH}")
    return OUT_PATH


# ---------------------------------------------------------------------------
# QC frames
# ---------------------------------------------------------------------------

def qc_frames(tl: dict) -> None:
    qdir = WORK / "qc"
    qdir.mkdir(parents=True, exist_ok=True)
    info = qa.probe_video(OUT_PATH)
    print("[qc] probe:", json.dumps(info, ensure_ascii=False))
    times = []
    for no in range(1, 14):
        st, d = tl["starts"][no - 1], tl["ctxs"][no]["dur"]
        times += [st + d * 0.35, st + d * 0.68, st + d * 0.92]
    tiles = []
    for i, t in enumerate(times):
        shot = qdir / f"q_{i:02d}.jpg"
        run_ff(["-ss", f"{max(0.05, t):.2f}", "-i", str(OUT_PATH), "-frames:v", "1", "-q:v", "3", str(shot)])
        tiles.append((t, Image.open(shot).convert("RGB").resize((360, 640), Image.LANCZOS)))
    cols = 6
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 360, rows * 640), (8, 8, 12))
    for i, (t, im) in enumerate(tiles):
        sheet.paste(im, ((i % cols) * 360, (i // cols) * 640))
    out = WORK / "qc_sheet.jpg"
    sheet.save(out, quality=88)
    print(f"[qc] contact sheet: {out}")
    problems = qa.check_video(OUT_PATH, qdir, min_dur=45.0, max_dur=60.0)
    print("[qc] qa.check_video problems:", problems or "none")
    size_mb = OUT_PATH.stat().st_size / (1024 * 1024)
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
    tl = build_timeline(voice)
    print(f"[timeline] total {tl['total']:.2f}s | durs: " + ", ".join(f"{n}:{d:.2f}" for n, d in zip(range(1, 14), tl["durs"])))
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
