"""Prepare the fixed multi-voice voice-over for "बसंत टॉकीज़" Part 1.

Each line gets its own Gemini voice (narrator = Charon, Ravi = Puck,
Maa = Kore, the little girl = Leda), is trimmed, and verified with Gemini STT
against the exact text. Per-line takes keep scenes, captions and SFX in sync.
"""
import json
import sys
import time
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from shorts import qa, tts  # noqa: E402

ROLES = {
    "narr": {"voice": "Charon", "atempo": 1.14},
    "ravi": {"voice": "Puck", "atempo": 1.00},
    "maa": {"voice": "Kore", "atempo": 1.08},
    "girl": {"voice": "Leda", "atempo": 1.00},
}

# (role, text, shot)
LINES = [
    ("maa", "किसी की आँखों में मत देखना।", 1),
    ("narr", "दो घंटे पहले, सब कुछ ठीक था।", 2),
    ("narr", "गाँव के इकलौते थिएटर में 'कंचना 2' का शो चल रहा था।", 3),
    ("narr", "हॉल भरा था। सब हँस रहे थे, पॉपकॉर्न उड़ रहा था।", 3),
    ("narr", "इंटरवल हुआ। मैं पॉपकॉर्न लेने बाहर निकला।", 4),
    ("narr", "लौटते वक़्त सीढ़ी पर एक छोटी लड़की अकेली बैठी थी।", 5),
    ("girl", "भैया... तुम्हारी आँखें बहुत अच्छी हैं।", 5),
    ("narr", "मैंने उसकी आँखों में देखा। पूछा — तू अकेली है?", 5),
    ("girl", "अब नहीं।", 5),
    ("narr", "मैं सीट पर लौटा। फ़िल्म फिर शुरू हुई।", 6),
    ("narr", "तभी जेब में फ़ोन बजा। माँ का नाम।", 7),
    ("ravi", "हैलो माँ... मैं थिएटर में हूँ। बहन के साथ।", 7),
    ("maa", "थिएटर?! बसंत टॉकीज़? बेटा, वहाँ से तुरंत निकल जा!", 8),
    ("ravi", "हाँ माँ...?", 9),
    ("maa", "और किसी की आँखों में मत देखना! किसी की भी!", 9),
    ("narr", "माँ के बोलते ही फ़िल्म रुक गई।", 10),
    ("narr", "हर सीट घूमने लगी। हर सिर मेरी तरफ़। स्क्रीन की हीरोइन भी।", 11),
    ("girl", "पर भैया... तुमने तो मेरी आँखों में देख लिया था।", 12),
]

WORKDIR = Path(__file__).resolve().parent.parent / "tmp" / "theater_voice"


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
    for i, (role, text, shot) in enumerate(LINES):
        path = WORKDIR / f"line_{i + 1:02d}.wav"
        if force or not path.exists():
            raw = None
            tts.GEMINI_TTS_VOICE = ROLES[role]["voice"]
            for attempt in range(3):
                try:
                    raw = tts._gemini_tts_request(text)
                    break
                except Exception as exc:  # noqa: BLE001
                    print(f"[voice] line {i + 1} attempt {attempt + 1} failed: {str(exc)[:140]}")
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
        parts.append({"i": i + 1, "role": role, "shot": shot, "text": text, "audio": str(path), "duration": dur})
        print(f"line {i + 1:02d} [{role}] {dur:.2f}s {text}")

    total = sum(p["duration"] for p in parts)
    print(f"[voice] raw speech total: {total:.2f}s")

    checks = []
    for p in parts:
        ok_line, detail_line = qa.voice_matches(Path(p["audio"]), p["text"])
        p["check"] = {"ok": ok_line, "detail": detail_line}
        checks.append(ok_line)
        print(f"[voice] line {p['i']:02d} [{p['role']}] check: {ok_line} {detail_line[:110]}")
        if ok_line is False:
            failed = True

    meta_path.write_text(
        json.dumps({"roles": ROLES, "lines": [t for _, t, _ in LINES], "total_raw": total, "parts": parts},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return 2 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
