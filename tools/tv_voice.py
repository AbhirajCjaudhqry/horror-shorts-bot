"""Prepare the fixed voice-over for the TV episode.

Each narration line is synthesized with the same deep Gemini voice (Charon),
trimmed, then verified with Gemini STT against the exact text. Per-line takes
keep scene audio, captions and on-screen actions exactly in sync.
"""
import json
import sys
import time
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from shorts import qa, tts  # noqa: E402

LINES = [
    "रात के ठीक तीन बजे, बंद टीवी अपने आप चालू हो गया।",
    "शोर से रोहन की नींद खुली। स्क्रीन पर सिर्फ़ चीखती बर्फ़ थी।",
    "फिर बर्फ़ के बीच एक औरत दिखी — सफ़ेद साड़ी, सिर झुका हुआ।",
    "रोहन ने रिमोट उठाया, पर टीवी बंद नहीं हुआ।",
    "तभी उस औरत ने धीरे-धीरे सिर उठाया। उसकी आँखों में अँधेरा था।",
    "रोहन पीछे हटा। तभी टीवी की स्क्रीन में उँगलियाँ उभरीं।",
    "एक ठंडा हाथ स्क्रीन फाड़कर बाहर आया और उसका हाथ पकड़ लिया।",
    "रोहन चीखा और भागा, पर दरवाज़ा ज़ोर से बंद हो चुका था।",
    "तभी कमरे की लाइट जल उठी। टीवी के पास रखी फोटो में वही औरत थी।",
    "वो उसकी माँ थी, जो तीन साल पहले इसी कमरे में गुज़र गई थी।",
    "माँ ने धीरे से कहा — बेटा, तू कल रात इस सोफ़े पर सो गया था। उठा नहीं।",
    "रोहन ने नीचे देखा। सोफ़े पर उसकी अपनी बेजान देह पड़ी थी।",
    "माँ ने उसका हाथ थामा, और दोनों टीवी के उजाले में ग़ायब हो गए।",
    "रात के ठीक तीन बजे, बंद टीवी फिर अपने आप चालू हो गया।",
]

WORKDIR = Path(__file__).resolve().parent.parent / "tmp" / "tv_voice"


def _trim(samples: np.ndarray, rate: int) -> np.ndarray:
    peak = float(np.max(np.abs(samples))) if samples.size else 0.0
    threshold = max(peak * 0.025, 120.0)
    idx = np.flatnonzero(np.abs(samples) > threshold)
    if idx.size == 0:
        return samples
    start = max(0, int(idx[0]) - int(0.06 * rate))
    end = min(samples.size, int(idx[-1]) + int(0.16 * rate))
    return samples[start:end]


def main() -> int:
    WORKDIR.mkdir(parents=True, exist_ok=True)
    meta_path = WORKDIR / "voice.json"
    force = "--force" in sys.argv
    parts = []
    failed = False
    for i, text in enumerate(LINES):
        path = WORKDIR / f"line_{i + 1:02d}.wav"
        if force or not path.exists():
            raw = None
            for attempt in range(5):
                try:
                    raw = tts._gemini_tts_request(text)
                    break
                except Exception as exc:  # noqa: BLE001
                    print(f"[voice] line {i + 1} attempt {attempt + 1} failed: {str(exc)[:120]}", flush=True)
                    time.sleep(4 * (attempt + 1))
            if raw is None:
                raise RuntimeError(f"TTS failed for line {i + 1}")
            samples, rate = tts._read_wav_mono(raw)
            samples = _trim(samples, rate)
            with wave.open(str(path), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(samples.astype(np.int16).tobytes())
            time.sleep(1.0)
        with wave.open(str(path), "rb") as r:
            dur = r.getnframes() / r.getframerate()
        parts.append({"i": i + 1, "text": text, "audio": str(path), "duration": dur})
        print(f"line {i + 1:02d}: {dur:.2f}s {text}", flush=True)

    total = sum(p["duration"] for p in parts)
    print(f"[voice] speech total: {total:.2f}s")

    # Verify each line and the whole narration with STT.
    checks = []
    for p in parts:
        ok_line, detail_line = qa.voice_matches(Path(p["audio"]), p["text"])
        p["check"] = {"ok": ok_line, "detail": detail_line}
        checks.append(ok_line)
        print(f"[voice] line {p['i']:02d} check: {ok_line} {detail_line[:100]}", flush=True)
        if ok_line is False:
            failed = True

    combined = WORKDIR / "story_check.wav"
    frames = []
    params = None
    for p in parts:
        with wave.open(p["audio"], "rb") as r:
            params = r.getparams()
            frames.append(r.readframes(r.getnframes()))
    with wave.open(str(combined), "wb") as w:
        w.setparams(params)
        w.writeframes(b"".join(frames))
    ok, detail = qa.voice_matches(combined, "\n".join(LINES))
    print("[voice] full check:", ok, detail)
    if ok is False:
        failed = True

    meta_path.write_text(
        json.dumps({"lines": LINES, "total_raw": total, "parts": parts}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return 2 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
