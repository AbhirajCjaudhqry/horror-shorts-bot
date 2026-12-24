"""Prepare the multi-voice voice-over for "बसंत टॉकीज़" Part 2 (FINAL) — "माँ का राज़".

Part 2 story: the red-frock girl is Maa's little sister. 22 years ago Maa shut her
eyes and ran; the girl stayed. Now the girl is on the screen, Tina's voice comes
from it, Ravi escapes with eyes shut, and at home Maa's eyes are the girl's.
"""
import json
import sys
import time
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from shorts import qa, tts

ROLES = {
    "narr": {"voice": "Charon", "atempo": 1.14},
    "ravi": {"voice": "Puck", "atempo": 1.00},
    "maa": {"voice": "Kore", "atempo": 1.06},
    "girl": {"voice": "Leda", "atempo": 0.98},
    "tina": {"voice": "Zephyr", "atempo": 0.96},
}

# (role, text, shot)
LINES = [
    ("narr", "बसंत टॉकीज़... जहाँ फ़िल्म कभी ख़त्म नहीं होती।", 1),
    ("narr", "पिछली बार... मैंने उसकी आँखों में देख लिया था।", 1),
    ("ravi", "माँ... टीना नहीं है यहाँ।", 2),
    ("narr", "हॉल खाली था। पर स्क्रीन पर... कोई था।", 2),
    ("narr", "तभी दरवाज़े पर... माँ आ गईं।", 3),
    ("maa", "बसंत टॉकीज़?! बेटा... तुम यहाँ कैसे?", 3),
    ("maa", "बाईस साल पहले... मैं यहाँ अपनी छोटी बहन के साथ आई थी।", 4),
    ("narr", "लाल फ्रॉक पहनी थी उसने।", 4),
    ("maa", "फ़िल्म के बीच... सब मेरी तरफ़ मुड़ गए।", 5),
    ("maa", "मैंने आँखें बंद कर लीं... और भाग आई।", 5),
    ("maa", "वो वापस नहीं आई।", 5),
    ("narr", "सिर्फ़ उसकी लाल फ्रॉक... उसी सीट पर रह गई।", 5),
    ("girl", "दीदी... तूने मुझे अकेला छोड़ दिया।", 6),
    ("girl", "भैया... टीना को भी बुला लूँ?", 7),
    ("tina", "भैया... एक बार... देख लो।", 7),
    ("narr", "मैं आँखें बंद करके... भागा।", 8),
    ("narr", "दरवाज़ा... ज़ोर से बंद हुआ।", 8),
    ("narr", "घर पहुँचा... तो माँ मुस्कुरा रही थीं।", 9),
    ("ravi", "माँ... तुम ठीक हो?", 9),
    ("narr", "पर उनकी आँखों में... वही लड़की थी।", 9),
    ("girl", "अब तुम भी... मेरे साथ चलो।", 9),
]

WORKDIR = Path(__file__).resolve().parent.parent / "tmp" / "theater2_voice"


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
            for attempt in range(4):
                try:
                    raw = tts._gemini_tts_request(text)
                    break
                except Exception as exc:  # noqa: BLE001
                    print(f"[voice] line {i + 1} attempt {attempt + 1} failed: {str(exc)[:140]}", flush=True)
                    time.sleep(8 * (attempt + 1))
            if raw is None:
                raise RuntimeError(f"TTS failed for line {i + 1}")
            samples, rate = tts._read_wav_mono(raw)
            samples = _trim(samples, rate)
            with wave.open(str(path), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(samples.astype(np.int16).tobytes())
            time.sleep(1.5)
        with wave.open(str(path), "rb") as r:
            dur = r.getnframes() / r.getframerate()
        parts.append({"i": i + 1, "role": role, "shot": shot, "text": text, "audio": str(path), "duration": dur})
        print(f"line {i + 1:02d} [{role}] {dur:.2f}s {text}", flush=True)

    total = sum(p["duration"] for p in parts)
    print(f"[voice] raw speech total: {total:.2f}s", flush=True)

    for p in parts:
        ok_line, detail_line = qa.voice_matches(Path(p["audio"]), p["text"])
        p["check"] = {"ok": ok_line, "detail": detail_line}
        print(f"[voice] line {p['i']:02d} [{p['role']}] check: {ok_line} {detail_line[:110]}", flush=True)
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
