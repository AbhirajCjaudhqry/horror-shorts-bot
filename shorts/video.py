"""Assemble the final vertical Short with ffmpeg (Ken Burns + Hindi captions)."""
import math
import re
import subprocess
from pathlib import Path

from .settings import FONT_DIR, FPS, HEIGHT, SCENE_GAP, WIDTH
from .tts import ffmpeg_exe

CAPTION_MAX_CHARS = 22
CAPTION_MAX_WORDS = 4


def _run(args: list[str], cwd: Path, log=print) -> None:
    proc = subprocess.run(
        [ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {' '.join(args)}\n{proc.stderr[-1500:]}")


def _ass_time(seconds: float) -> str:
    seconds = max(0.0, seconds)
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours}:{minutes:02d}:{secs:05.2f}"


def _chunk_words(words: list[dict], text: str, duration: float) -> list[dict]:
    """Group word timings into short caption chunks."""
    if not words:
        # Fallback: split the narration evenly across the audio.
        tokens = text.split()
        chunks = []
        step = max(1, CAPTION_MAX_WORDS)
        groups = [tokens[i : i + step] for i in range(0, len(tokens), step)] or [[text]]
        per = duration / len(groups)
        for i, group in enumerate(groups):
            chunks.append(
                {"start": i * per, "end": (i + 1) * per, "words": [{"start": 0, "end": 0, "text": w} for w in group]}
            )
        return chunks

    chunks: list[dict] = []
    current: list[dict] = []
    for word in words:
        if not current:
            current = [word]
            continue
        joined = " ".join(w["text"] for w in current + [word])
        last_char = current[-1]["text"][-1:] if current[-1]["text"] else ""
        if len(joined) > CAPTION_MAX_CHARS or len(current) >= CAPTION_MAX_WORDS or last_char in ".।?!":
            chunks.append({"start": current[0]["start"], "end": current[-1]["end"], "words": current})
            current = [word]
        else:
            current.append(word)
    if current:
        chunks.append({"start": current[0]["start"], "end": current[-1]["end"], "words": current})

    # Make the captions continuous and readable.
    for i, chunk in enumerate(chunks):
        chunk["start"] = max(0.0, chunk["start"] - 0.08)
        limit = chunks[i + 1]["start"] if i + 1 < len(chunks) else duration
        chunk["end"] = min(limit, max(chunk["end"] + 0.25, chunk["start"] + 0.6))
    return chunks


def _two_lines(text: str) -> str:
    """Split a caption chunk into at most two balanced lines."""
    if len(text) <= 16:
        return text
    words = text.split()
    if len(words) < 2:
        return text
    best_split = 1
    best_diff = 10**9
    for i in range(1, len(words)):
        left = " ".join(words[:i])
        right = " ".join(words[i:])
        diff = abs(len(left) - len(right))
        if diff < best_diff:
            best_diff = diff
            best_split = i
    return " ".join(words[:best_split]) + r"\N" + " ".join(words[best_split:])


def _caption_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    text = text.replace("{", "(").replace("}", ")")
    return _two_lines(text)


def _build_ass(scene_captions: list[dict]) -> str:
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {WIDTH}\n"
        f"PlayResY: {HEIGHT}\n"
        "WrapStyle: 2\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Caption,Noto Sans Devanagari,88,&H0022F2FF,&H00FFFFFF,&H00000000,&H96000000,"
        "-1,0,0,0,100,100,0,0,1,7,4,2,50,50,400,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    lines = [header]
    for caption in scene_captions:
        if caption["end"] <= caption["start"]:
            continue
        text = _caption_text(caption["text"])
        if not text:
            continue
        lines.append(
            f"Dialogue: 0,{_ass_time(caption['start'])},{_ass_time(caption['end'])},Caption,,0,0,0,,"
            f"{{\\fad(120,120)}}{text}"
        )
    return "\n".join(lines) + "\n"


def _zoom_expr(index: int, frames: int) -> tuple[str, str, str]:
    span = max(frames - 1, 1)
    mode = index % 3
    if mode == 0:
        zoom = f"1+0.14*on/{span}"
        y = "ih/2-(ih/zoom/2)"
    elif mode == 1:
        zoom = f"1.14-0.14*on/{span}"
        y = "ih/2-(ih/zoom/2)"
    else:
        zoom = f"1+0.16*on/{span}"
        y = f"(ih-ih/zoom)*(0.35+0.35*on/{span})"
    x = "iw/2-(iw/zoom/2)"
    return zoom, x, y


def render_short(scene_media: list[dict], workdir: Path, out_path: Path, log=print) -> Path:
    """scene_media: list of {'image': Path, 'audio': Path, 'words': list, 'duration': float, 'text': str}."""
    workdir = Path(workdir).resolve()
    out_path = Path(out_path).resolve()
    workdir.mkdir(parents=True, exist_ok=True)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    scene_captions: list[dict] = []
    segment_paths: list[Path] = []
    offset = 0.0

    for index, scene in enumerate(scene_media):
        duration = float(scene["duration"])
        video_duration = duration + SCENE_GAP
        frames = max(2, int(math.ceil(video_duration * FPS)))

        # Captions for this scene, shifted to the global timeline.
        for chunk in _chunk_words(scene.get("words", []), scene["text"], duration):
            scene_captions.append(
                {
                    "start": offset + chunk["start"],
                    "end": offset + min(chunk["end"], duration),
                    "text": " ".join(w["text"] for w in chunk["words"]),
                }
            )

        zoom, x, y = _zoom_expr(index, frames)
        image_path = Path(scene["image"]).resolve()
        audio_path = Path(scene["audio"]).resolve()
        segment = workdir / f"seg_{index:02d}.mp4"
        filter_complex = (
            f"[0:v]scale={WIDTH * 3 // 2}:{HEIGHT * 3 // 2}:force_original_aspect_ratio=increase,"
            f"crop={WIDTH * 3 // 2}:{HEIGHT * 3 // 2},"
            f"zoompan=z='{zoom}':x='{x}':y='{y}':d={frames}:s={WIDTH}x{HEIGHT}:fps={FPS},"
            f"format=yuv420p[v];"
            f"[1:a]apad=whole_dur={video_duration:.3f},aresample=44100,"
            f"aformat=sample_fmts=fltp:channel_layouts=stereo[a]"
        )
        _run(
            [
                "-i", str(image_path),
                "-i", str(audio_path),
                "-filter_complex", filter_complex,
                "-map", "[v]", "-map", "[a]",
                "-t", f"{video_duration:.3f}",
                "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
                str(segment),
            ],
            cwd=workdir,
        )
        segment_paths.append(segment)
        offset += video_duration
        log(f"[video] scene {index + 1}/{len(scene_media)} done ({video_duration:.1f}s)")

    concat_file = workdir / "concat.txt"
    concat_file.write_text("".join(f"file '{p.name}'\n" for p in segment_paths), encoding="utf-8")
    raw_path = workdir / "raw.mp4"
    _run(["-f", "concat", "-safe", "0", "-i", concat_file.name, "-c", "copy", raw_path.name], cwd=workdir)

    ass_path = workdir / "captions.ass"
    ass_path.write_text(_build_ass(scene_captions), encoding="utf-8")
    fonts_arg = str(FONT_DIR).replace("\\", "/").replace(":", r"\:")
    _run(
        [
            "-i", raw_path.name,
            "-vf", f"ass={ass_path.name}:fontsdir='{fonts_arg}'",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            "-movflags", "+faststart",
            str(out_path),
        ],
        cwd=workdir,
    )
    return out_path
