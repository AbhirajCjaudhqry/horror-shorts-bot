"""Prepare the fixed voice-over for "आख़िरी ट्रेन के बाद की चाय".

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
    "हर रात आख़िरी ट्रेन के बाद, कमलपुर स्टेशन पर एक औरत चाय माँगने आती है।",
    "कमलपुर। मुन्ना रोज़ रात अपने पापा के साथ यहीं चाय बेचता था।",
    "पापा ने कहा था — आख़िरी ट्रेन के बाद किसी को चाय मत देना।",
    "उस रात पापा को तेज़ बुख़ार था। मुन्ना दवा के लिए स्टॉल खुला छोड़ गया।",
    "ठीक दो बजकर पंद्रह मिनट पर, सफ़ेद साड़ी वाली औरत सामने खड़ी थी।",
    "उसने कहा — एक चाय, बिना चीनी की। और सिक्का बर्फ़ जैसा ठंडा था।",
    "वो हर रात वही चाय माँगती, और ट्रेन की पटरी की तरफ़ देखती रहती।",
    "फिर एक रात उसने मुन्ना से पूछा — बेटा, तेरा नाम क्या है?",
    "मुन्ना ने मुँह खोला ही था, कि दूर से पापा चिल्लाए — नाम मत बताना!",
    "पापा ने काँपते हाथों से एक पुरानी तस्वीर निकाली।",
    "उसमें वही औरत थी... और उसकी गोद में छोटा सा पापा।",
    "पापा तीस साल पहले घर से भागे थे — और वो उन्हें ढूँढते हुए मर गई थीं।",
    "पापा ने उसके पैर छुए... और उसने मुस्कुराकर कहा — मेरा बेटा।",
    "हर रात आख़िरी ट्रेन के बाद, कमलपुर स्टेशन पर एक औरत चाय माँगने आती है।",
]

WORKDIR = Path(__file__).resolve().parent.parent / "tmp" / "chai_voice"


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

    # Verify each line with STT (individual line takes are the sync unit).
    for p in parts:
        ok_line, detail_line = qa.voice_matches(Path(p["audio"]), p["text"])
        p["check"] = {"ok": ok_line, "detail": detail_line}
        print(f"[voice] line {p['i']:02d} check: {ok_line} {detail_line[:100]}", flush=True)
        if ok_line is False:
            failed = True

    meta_path.write_text(
        json.dumps({"lines": LINES, "total_raw": total, "parts": parts}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return 2 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
