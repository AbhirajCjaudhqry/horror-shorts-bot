"""Background music bed from the user's horror song.

Every film uses the same song, at low volume, cut to its best part:
  - start at 1:17.5 (quiet break, then the beat drops at 1:24)
  - if the film is longer, loop from 1:24
  - short fade-in at the start and fade-out at the end

Usage:
  from song_bed import make_bed
  make_bed(total, WORK / "music.wav")          # 58.8 s film
  # then in the mix: L = voice + ml * MUSIC_GAIN + sfx_l * SFX_GAIN
"""
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shorts import tts  # noqa: E402

SONG = ROOT / "assets" / "music" / "user_horror_song.mp3"
BEST_START = 77.5   # 1:17.5 quiet break
LOOP_FROM = 84.0    # 1:24 beat restarts
DEFAULT_GAIN = 0.42  # low: voice stays on top
SR = 44100


def _decode(path: Path) -> np.ndarray:
    raw = subprocess.run(
        [tts.ffmpeg_exe(), "-v", "error", "-i", str(path), "-ac", "2", "-ar", str(SR), "-f", "s16le", "-"],
        capture_output=True, check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64).reshape(-1, 2) / 32768.0


def make_bed(duration: float, out_path: Path | str, gain: float = DEFAULT_GAIN,
             start: float = BEST_START, loop_from: float = LOOP_FROM,
             fade_in: float = 0.8, fade_out: float = 1.5) -> Path:
    """Write a stereo 16-bit WAV bed of `duration` seconds from the user's song."""
    song = _decode(SONG)
    n = int(round(duration * SR))
    a, b = int(start * SR), int(loop_from * SR)
    bed = song[a:]
    if len(bed) >= n:
        bed = bed[:n]
    else:
        loop = song[b:]
        if len(loop) == 0:
            raise RuntimeError(f"song too short for {duration:.1f}s bed")
        parts = [bed]
        need = n - len(bed)
        while need > 0:
            parts.append(loop[:need])
            need -= len(loop)
        bed = np.concatenate(parts, axis=0)
    bed = bed.copy()
    # peak-normalize the cut, then apply the low gain
    peak = float(np.max(np.abs(bed))) or 1.0
    bed *= (0.95 * gain) / peak
    # fades
    fi, fo = int(fade_in * SR), int(fade_out * SR)
    if fi > 0:
        bed[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    if fo > 0 and fo < len(bed):
        bed[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(bed, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(str(out_path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return out_path


if __name__ == "__main__":
    dur = float(sys.argv[1]) if len(sys.argv) > 1 else 58.83
    out = make_bed(dur, ROOT / "tmp" / "song_bed_test.wav")
    data = _decode(out)
    rms = float(np.sqrt(np.mean(data ** 2)))
    print(f"bed {dur:.2f}s -> {out} (rms {20 * np.log10(rms + 1e-12):.1f} dBFS, peak {np.max(np.abs(data)):.2f})")
