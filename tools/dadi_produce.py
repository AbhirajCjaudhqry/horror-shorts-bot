"""Producer for "दादी का गलत पता": voice -> timeline -> animation -> sound -> captions -> FINAL.mp4.

Usage:
  python tools/dadi_produce.py --stills     # test contact sheets (fast)
  python tools/dadi_produce.py --render     # render shot clips
  python tools/dadi_produce.py --mux        # mux final mp4
  python tools/dadi_produce.py --qc         # QC frames + qa.check_video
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
sys.path.insert(0, str(ROOT / "tools"))

from shorts import qa, sfx, tts  # noqa: E402
from shorts import dadi_art as A  # noqa: E402
from shorts import dadi_scenes as S  # noqa: E402
from shorts.settings import FONT_DIR, FPS, HEIGHT, WIDTH  # noqa: E402
import chai_produce as CP  # noqa: E402  (reuse the synth SFX helpers)

VOICE_META = ROOT / "tmp" / "dadi_voice" / "voice.json"
WORK = ROOT / "tmp" / "dadi_final"
OUT_DIR = ROOT / "output" / "dadi_final"
OUT_PATH = OUT_DIR / "FINAL.mp4"
ATEMPO = 1.30
VOICE_LEAD = 0.13
SR = 44100
NSHOTS = 14

MINS = {1: 3.9, 2: 3.8, 3: 3.5, 4: 2.9, 5: 4.0, 6: 3.1, 7: 4.2, 8: 3.0, 9: 3.3, 10: 3.2, 11: 3.3,
        12: 3.6, 13: 3.0}

HIGHLIGHT = ["लाश", "कान", "दादी", "गलत", "पता", "दस्तूर", "बुज़ुर्ग", "औरत", "घर", "रास्ता", "लौटकर",
             "बेटे", "ताऊजी", "मौत", "रस्म", "यमुना", "नीम", "पेड़", "सुन", "सही", "रात", "दरवाज़े",
             "दस्तक", "आवाज़", "बेटा", "गेट", "किसने", "पचपन", "मरे", "लोग", "मुस्कुराईं", "डर",
             "मेरी", "दफ़न"]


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
             "aecho=0.8:0.7:55|110:0.14|0.07,alimiter=limit=0.95") % ATEMPO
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
    for no in range(1, 14):
        vd = d[no - 1]
        dur = max(MINS[no], vd + VOICE_LEAD + 0.06)
        words = tts.estimate_words(parts[no - 1]["text"], vd)
        words = [{"start": w["start"] + VOICE_LEAD, "end": w["end"] + VOICE_LEAD, "text": w["text"]} for w in words]
        ctxs[no] = {"no": no, "dur": dur, "vd": vd, "text": parts[no - 1]["text"], "words": words, "t0": acc}
        starts.append(acc)
        acc += dur

    # Shot 14: Dadi's answer - A1 face, A2 the grave under the neem tree, A3 evil smile + title.
    lead14 = 0.28
    d14 = d[13]
    w14 = tts.estimate_words(parts[13]["text"], d14)
    cut1 = lead14 + _wfind(w14, "यमुना", d14 * 0.40) - 0.22
    cut2 = lead14 + _wfind(w14, "लाश", d14 * 0.80) - 0.34
    cut2 = max(cut2, cut1 + 1.3)
    smile0 = cut2 + 0.62
    dur14 = lead14 + d14 + 2.30
    words14 = [{"start": w["start"] + lead14, "end": w["end"] + lead14, "text": w["text"]} for w in w14]
    ev = {"lead": lead14, "cut1": cut1, "cut2": cut2, "smile0": smile0, "end": dur14}
    ctxs[14] = {"no": 14, "dur": dur14, "vd": d14, "text": parts[13]["text"], "words": words14, "t0": acc, "ev": ev}
    starts.append(acc)
    acc += dur14
    total = acc
    return {"ctxs": ctxs, "starts": starts, "durs": [ctxs[n]["dur"] for n in range(1, NSHOTS + 1)],
            "total": total, "ev14": ev, "voice": voice}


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
        "Style: Hook,Mukta,66,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,10,4,8,40,40,118,1\n"
        "Style: Title,Mukta,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,9,4,5,40,40,0,1\n\n"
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
                        or (endp in ",—" and len(cur) >= 2)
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

    for no in range(1, NSHOTS + 1):
        for t0, t1, ch in caption_chunks(tl["ctxs"][no]):
            if t1 - t0 < 0.18:
                continue
            text = _caption_event_text(ch)
            evs.append(
                f"Dialogue: 0,{_ass_time(t0)},{_ass_time(t1)},Caption,,0,0,0,,"
                f"{{\\fad(50,40)\\fscx108\\fscy108\\t(0,90,\\fscx100\\fscy100)}}{text}"
            )

    total = tl["total"]
    hook = "हर लाश के कान में {\\c&H5AD7FF&}गलत पता{\\c&HFFFFFF&}..."
    evs.append(
        f"Dialogue: 1,{_ass_time(0.02)},{_ass_time(3.05)},Hook,,0,0,0,,"
        f"{{\\fad(110,200)\\fscx112\\fscy112\\t(0,150,\\fscx100\\fscy100)}}{hook}"
    )
    title1 = "दादी का"
    title2 = "{\\c&H5AD7FF&}गलत पता{\\c&HFFFFFF&}"
    evs.append(
        f"Dialogue: 1,{_ass_time(total - 1.80)},{_ass_time(total - 0.03)},Title,,0,0,0,,"
        f"{{\\an5\\pos(540,410)\\fad(240,140)\\fscx104\\fscy104\\t(0,240,\\fscx100\\fscy100)}}{title1}\\N{title2}"
    )
    return header + "\n".join(evs) + "\n"


# ---------------------------------------------------------------------------
# Sound design (synced SFX) + music + mix
# ---------------------------------------------------------------------------

def _knock(rng, strength=1.0):
    """Heavy fist on a wooden gate."""
    n = int(0.30 * SR)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (92 * np.exp(-t * 14) + 48) * t) * np.exp(-t * 22)
    wood = CP._norm(CP.sfx._spectral_gain(rng.standard_normal(n), "mid")) * np.exp(-t * 55) * 0.9
    wood2 = CP._norm(CP.sfx._spectral_gain(rng.standard_normal(n), "low")) * np.exp(-t * 36) * 0.6
    ring = np.sin(2 * np.pi * 310 * t) * np.exp(-t * 30) * 0.25
    return (thump * 0.95 + wood + wood2 + ring) * strength


def _wind(rng, dur, strength=1.0):
    n = max(1, int(dur * SR))
    t = np.arange(n) / SR
    noise = CP._norm(CP.sfx._spectral_gain(rng.standard_normal(n), "wind"))
    env = np.clip(t / 0.5, 0, 1) * np.clip((dur - t) / 0.6, 0, 1)
    mod = 0.55 + 0.45 * np.sin(2 * np.pi * 0.31 * t + 0.7)
    return noise * env * mod * 0.5 * strength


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
    rng = np.random.default_rng(73)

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
    for no in range(1, 14):
        a = read_mono(parts[no - 1]["wav"])
        i0 = int((starts[no - 1] + VOICE_LEAD) * SR)
        i1 = min(n, i0 + len(a))
        voice[i0:i1] += a[: i1 - i0]
    a = read_mono(parts[13]["wav"])
    i0 = int((starts[13] + tl["ev14"]["lead"]) * SR)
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

    def steps(st, dur, gain=0.22, step=0.44, pan=0.0, strength=0.5):
        tt = 0.06
        while tt < dur - 0.05:
            add(CP._footstep(rng, strength), st + tt, gain, pan)
            tt += step

    wind = _wind(rng, total, 1.0)
    add(wind, 0.0, 0.10, 0.0)

    for no in range(1, NSHOTS + 1):
        ctx = tl["ctxs"][no]
        st = starts[no - 1]
        dur = ctx["dur"]
        ev = S.events(no, ctx)
        if no == 1:
            add(CP._breath(rng, 1.3, 0.5), st + 0.10, 0.22, 0.0)
            add(CP._heartbeat(1.0), st + 0.45, 0.40, 0.0)
            add(CP._breath(rng, 1.1, 0.7), st + ev["whisper0"], 0.26, 0.15)
            add(CP._ping(1180, 0.22, 26, 0.6), st + ev["whisper0"] + 0.04, 0.16, 0.15)
            add(CP._boom(rng, 1.5, 0.8), st + ev["pata0"], 0.48, 0.0)
            add(CP._shimmer(), st + ev["pata0"] + 0.03, 0.26, 0.0)
            add(CP._heartbeat(1.0), st + ev["rule0"], 0.34, 0.0)
        elif no == 2:
            add(CP._breath(rng, 1.6, 0.5), st + 0.12, 0.20, 0.0)
            add(CP._rustle(rng, 0.5, 0.6), st + ev["woman0"], 0.20, -0.2)
            add(CP._ping(1480, 0.25, 22, 0.7), st + ev["woman0"] + 0.1, 0.16, -0.2)
            add(CP._breath(rng, 1.0, 0.6), st + ev["say0"], 0.22, 0.12)
            add(CP._boom(rng, 1.3, 0.7), st + ev["pata0"], 0.34, 0.0)
        elif no == 3:
            wob = 0.0
            tt = ev["walk0"]
            while tt < dur - 0.2:
                u = (tt - ev["walk0"]) / max(0.1, dur - ev["walk0"])
                add(CP._footstep(rng, 0.45), st + tt, 0.26 * (1.0 - 0.6 * u), lerp_pan(-0.15, 0.1, u))
                tt += 0.50
            add(CP._whoosh(rng, 0.7, 0.7), st + ev["home0"] - 0.15, 0.24, -0.25)
            add(CP._chime(392.0, 1.8, 0.5), st + ev["home0"], 0.14, -0.2)
            add(CP._breath(rng, 1.6, 0.5), st + ev["back0"], 0.22, 0.1)
            add(CP._shimmer(), st + ev["back0"] + 0.1, 0.18, 0.1)
        elif no == 4:
            add(CP._heartbeat(1.0), st + 0.15, 0.38, 0.0)
            add(CP._breath(rng, 1.2, 0.5), st + ev["son0"], 0.20, 0.0)
            add(CP._boom(rng, 1.8, 0.9), st + ev["dead0"], 0.50, 0.0)
            add(CP._shimmer(), st + ev["dead0"] + 0.05, 0.30, 0.0)
            add(CP._heartbeat(1.0), st + ev["dead0"] + 0.12, 0.36, 0.0)
        elif no == 5:
            add(CP._heartbeat(1.0), st + 0.2, 0.38, 0.0)
            add(CP._breath(rng, 1.2, 0.7), st + ev["say0"], 0.26, -0.2)
            add(CP._ping(1320, 0.25, 24, 0.7), st + ev["say0"] + 0.05, 0.16, -0.2)
            add(CP._boom(rng, 1.4, 0.7), st + ev["tree0"], 0.36, 0.0)
            add(CP._shimmer(), st + ev["tree0"] + 0.04, 0.22, 0.0)
        elif no == 6:
            add(CP._creak(rng, 0.45, 0.45), st + 0.10, 0.20, -0.15)
            add(CP._heartbeat(1.0), st + 0.3, 0.40, 0.0)
            add(CP._heartbeat(1.0), st + 1.25, 0.40, 0.0)
            add(CP._breath(rng, 0.8, 0.7), st + ev["cant0"] - 0.05, 0.24, 0.0)
            add(CP._ping(1560, 0.22, 26, 0.7), st + ev["cant0"] + 0.06, 0.16, 0.0)
            add(CP._boom(rng, 1.2, 0.6), st + ev["cant0"], 0.26, 0.0)
        elif no == 7:
            add(CP._heartbeat(1.0), st + 0.2, 0.40, 0.0)
            steps(st, ev["lean1"] + 0.1, 0.22, 0.42, 0.2, 0.45)
            add(CP._rustle(rng, 0.4, 0.6), st + ev["lean0"], 0.22, 0.2)
            add(CP._breath(rng, 1.0, 0.7), st + ev["say0"], 0.24, 0.15)
            add(CP._chime(784.0, 2.2, 0.7), st + ev["say0"], 0.22, 0.0)
            add(CP._shimmer(), st + ev["say0"] + 0.05, 0.22, 0.0)
            add(CP._ping(1760, 0.22, 24, 0.7), st + ev["pata0"], 0.16, 0.15)
        elif no == 8:
            add(CP._heartbeat(1.0), st + 0.2, 0.40, 0.0)
            add(CP._breath(rng, 1.4, 0.5), st + ev["fog0"], 0.22, 0.0)
            for i, tk in enumerate(ev["knocks"]):
                add(_knock(rng, 1.0 - i * 0.08), st + tk, 0.62, 0.1)
                add(CP._boom(rng, 0.7, 0.6), st + tk, 0.26, 0.1)
            add(CP._shimmer(), st + ev["knocks"][-1] + 0.05, 0.14, 0.0)
        elif no == 9:
            add(CP._heartbeat(1.0), st + 0.15, 0.42, 0.0)
            add(CP._creak(rng, 0.8, 0.4), st + ev["voice0"] - 0.1, 0.22, 0.15)
            add(CP._breath(rng, 1.0, 0.8), st + ev["call0"], 0.24, 0.1)
            add(CP._boom(rng, 1.5, 0.8), st + ev["call0"], 0.40, 0.0)
            add(CP._shimmer(), st + ev["voice0"], 0.24, 0.0)
            for i, tk in enumerate(ev["knocks"]):
                add(_knock(rng, 1.0), st + tk, 0.60, 0.1)
        elif no == 10:
            add(CP._heartbeat(1.0), st + 0.2, 0.42, 0.0)
            add(CP._breath(rng, 1.0, 0.8), st + ev["ask0"], 0.24, 0.1)
            add(CP._boom(rng, 1.4, 0.8), st + ev["ask0"], 0.40, 0.0)
            add(CP._whoosh(rng, 0.45, 0.8), st + ev["point0"] - 0.08, 0.30, 0.0)
            add(CP._ping(980, 0.3, 20, 0.8), st + ev["point0"] + 0.05, 0.24, 0.0)
            add(CP._boom(rng, 1.2, 0.7), st + ev["point1"] - 0.1, 0.30, 0.0)
        elif no == 11:
            add(CP._heartbeat(1.0), st + 0.15, 0.42, 0.0)
            add(CP._breath(rng, 0.8, 0.7), st + ev["who0"], 0.24, -0.25)
            add(CP._creak(rng, 0.35, 0.5), st + ev["hand0"], 0.22, 0.25)
            add(CP._click(0.9), st + ev["open0"] - 0.04, 0.40, 0.1)
            add(CP._creak(rng, 1.25, 1.0), st + ev["open0"], 0.52, 0.0)
            add(CP._boom(rng, 1.6, 0.9), st + ev["open0"] + 0.10, 0.48, 0.0)
            add(CP._shimmer(), st + ev["open0"] + 0.25, 0.34, 0.0)
            add(CP._breath(rng, 1.5, 0.6), st + ev["open0"] + 0.3, 0.22, 0.05)
        elif no == 12:
            add(CP._heartbeat(1.0), st + 0.15, 0.42, 0.0)
            add(CP._boom(rng, 2.0, 1.0), st + ev["crowd0"], 0.56, 0.0)
            add(CP._shimmer(), st + ev["crowd0"] + 0.05, 0.36, 0.0)
            tt = ev["crowd0"] + 0.25
            k = 0
            while tt < ev["crowd1"] + 0.4:
                add(CP._breath(rng, 1.1, 0.5), st + tt, 0.20, -0.3 + 0.1 * (k % 7))
                tt += 0.26
                k += 1
            add(CP._boom(rng, 1.6, 0.8), st + ev["all0"], 0.44, 0.0)
        elif no == 13:
            add(CP._heartbeat(1.0), st + 0.15, 0.44, 0.0)
            add(CP._whoosh(rng, 0.6, 0.8), st + ev["ask0"] - 0.1, 0.28, 0.0)
            add(CP._breath(rng, 1.5, 0.7), st + ev["ask0"], 0.26, 0.0)
            for k in range(5):
                add(CP._breath(rng, 0.9, 0.5), st + ev["ask0"] + 0.15 + k * 0.2, 0.18, -0.3 + 0.15 * k)
            add(CP._boom(rng, 1.5, 0.8), st + ev["point1"], 0.40, 0.0)
            add(CP._heartbeat(1.0), st + ev["why0"], 0.40, 0.0)
        elif no == 14:
            cut1, cut2, smile0 = ev["cut1"], ev["cut2"], ev["smile0"]
            # A1
            add(CP._heartbeat(1.0), st + 0.15, 0.42, 0.0)
            add(CP._breath(rng, 1.2, 0.6), st + ev["lead"], 0.22, 0.0)
            add(CP._whoosh(rng, 0.5, 0.8), st + cut1 - 0.12, 0.30, 0.0)
            # A2 the grave
            add(CP._boom(rng, 1.8, 0.9), st + cut1, 0.50, 0.0)
            add(CP._shimmer(), st + cut1 + 0.05, 0.34, 0.0)
            add(CP._breath(rng, 1.4, 0.6), st + cut1 + 0.2, 0.22, -0.1)
            add(CP._ping(1180, 0.3, 20, 0.7), st + cut1 + 0.45, 0.18, 0.0)
            # A3 the smile
            add(CP._whoosh(rng, 0.45, 0.9), st + cut2 - 0.12, 0.32, 0.0)
            add(CP._boom(rng, 2.0, 1.0), st + cut2, 0.52, 0.0)
            add(CP._chime(196.0, 2.8, 0.9), st + smile0, 0.30, 0.0)
            add(CP._boom(rng, 2.2, 1.0), st + smile0, 0.56, 0.0)
            add(CP._shimmer(), st + smile0 + 0.06, 0.40, 0.0)
            add(CP._breath(rng, 1.6, 0.8), st + smile0 + 0.15, 0.26, 0.0)
            for k in range(4):
                add(CP._heartbeat(1.0), st + smile0 + 0.35 + k * 0.42, 0.40, 0.0)

    # dark ambient score, swelling from the knock on the gate to the reveal
    music_path = WORK / "music.wav"
    try:
        sfx.make_music(total, starts, starts[11], music_path, seed=73)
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
        MUSIC_GAIN = 0.60
    except Exception as exc:  # noqa: BLE001
        print(f"[audio] music failed: {exc}")
        ml = mr = np.zeros(n)
        MUSIC_GAIN = 0.0

    SFX_GAIN = 0.86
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


def lerp_pan(a, b, u):
    return a + (b - a) * u


# ---------------------------------------------------------------------------
# Frame rendering
# ---------------------------------------------------------------------------

def render_stills(tl: dict) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    picks = {
        1: [0.05, 0.45, 0.9], 2: [0.2, 0.6, 0.9], 3: [0.25, 0.6, 0.92], 4: [0.2, 0.62, 0.9],
        5: [0.25, 0.62, 0.92], 6: [0.25, 0.62, 0.92], 7: [0.3, 0.65, 0.94], 8: [0.25, 0.86, 0.98],
        9: [0.3, 0.62, 0.94], 10: [0.3, 0.62, 0.92], 11: [0.2, 0.62, 0.94], 12: [0.35, 0.72, 0.95],
        13: [0.25, 0.6, 0.92],
    }
    t_all = time.time()
    for group, nos in ((1, range(1, 6)), (2, range(6, 11)), (3, range(11, 15))):
        tiles = []
        for no in nos:
            ctx = tl["ctxs"][no]
            dur = ctx["dur"]
            if no == 14:
                ev = ctx["ev"]
                times = [0.2, ev["cut1"] + 0.35, (ev["cut1"] + ev["cut2"]) * 0.5, ev["cut2"] + 0.25,
                         ev["smile0"] + 0.2, ev["smile0"] + 0.8, dur - 1.2, dur - 0.7]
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
    for no in range(1, NSHOTS + 1):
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
    for no in range(1, NSHOTS + 1):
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
    print(f"[timeline] total {tl['total']:.2f}s | durs: " + ", ".join(f"{n}:{d:.2f}" for n, d in zip(range(1, NSHOTS + 1), tl["durs"])))
    print("[timeline] ev14:", {k: round(v, 2) for k, v in tl["ev14"].items()})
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
