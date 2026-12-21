"""Assemble the vertical Short: 2D cut-out animation, captions, music + SFX."""
import math
import random
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import sfx
from .settings import (
    FONT_DIR,
    FPS,
    HEIGHT,
    MUSIC_VOLUME,
    OUTRO_PAD,
    SCENE_GAP,
    TRANSITION,
    VOICE_VOLUME,
    WIDTH,
)
from .tts import ffmpeg_exe

CAPTION_MAX_CHARS = 24
CAPTION_MAX_WORDS = 5

# Words to highlight in gold in captions (generic desi-horror keywords + digits handled separately).
HIGHLIGHT_WORDS = {
    "रात", "भूत", "चुड़ैल", "दरवाज़ा", "खिड़की", "आईना", "अलमारी", "पीछे",
    "खींच", "कैद", "आवाज़", "ठंडा", "तीन", "दस्तक", "सफ़ेद", "काँपते",
}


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

    # Merge a trailing one-word card into the previous card when it fits.
    while (len(chunks) >= 2 and len(chunks[-1]["words"]) == 1
           and len(chunks[-2]["words"]) <= CAPTION_MAX_WORDS
           and len(chunks[-2]["words"]) + 1 <= 6
           and len(" ".join(w["text"] for w in chunks[-2]["words"] + chunks[-1]["words"])) <= 30):
        chunks[-2]["words"] = chunks[-2]["words"] + chunks[-1]["words"]
        chunks[-2]["end"] = chunks[-1]["end"]
        chunks.pop()
    # Move a leading single-word card into the next card.
    if len(chunks) >= 2 and len(chunks[0]["words"]) == 1 and len(chunks[1]["words"]) > 3:
        chunks[1]["words"].insert(0, chunks[0]["words"].pop())
        chunks[1]["start"] = chunks[0]["start"]
        chunks.pop(0)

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
    # Highlight keywords / numbers in gold.
    words = text.split()
    out = []
    for w in words:
        clean = w.strip("।?!,.;:")
        if clean in HIGHLIGHT_WORDS or any(ch.isdigit() for ch in clean):
            out.append(f"{{\\c&H5AD7FF&}}{w}{{\\c&HFFFFFF&}}")
        else:
            out.append(w)
    text = " ".join(out)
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
        "Style: Caption,Mukta,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,"
        "-1,0,0,0,100,100,0,0,1,8,3,2,40,40,300,1\n\n"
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
            f"{{\\fad(90,80)\\fscx112\\fscy112\\t(0,110,\\fscx100\\fscy100)}}{text}"
        )
    return "\n".join(lines) + "\n"


def _zoom_expr(index: int, frames: int) -> tuple[str, str, str]:
    span = max(frames - 1, 1)
    mode = index % 3
    if mode == 0:
        zoom = f"1+0.06*on/{span}"
        y = "ih/2-(ih/zoom/2)"
    elif mode == 1:
        zoom = f"1.06-0.06*on/{span}"
        y = "ih/2-(ih/zoom/2)"
    else:
        zoom = f"1+0.07*on/{span}"
        y = f"(ih-ih/zoom)*(0.35+0.35*on/{span})"
    x = "iw/2-(iw/zoom/2)"
    return zoom, x, y


def _make_fog_texture(path: Path, seed: int = 3, width: int = WIDTH * 2, height: int = HEIGHT) -> None:
    rng = np.random.default_rng(seed)
    small = rng.random((height // 24, width // 24)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8), "L").resize((width, height), Image.BICUBIC)
    im = im.filter(ImageFilter.GaussianBlur(28))
    arr = np.asarray(im).astype(np.float32) / 255.0
    alpha = np.clip((arr - 0.30) * 2.0, 0.0, 1.0) * 95
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[..., 0] = 188
    rgba[..., 1] = 198
    rgba[..., 2] = 214
    rgba[..., 3] = alpha.astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(path)


def _make_particle_texture(path: Path, seed: int = 5) -> None:
    """Seamless vertical tile of floating dust/embers (2 screens tall)."""
    rng = random.Random(seed)
    w, h = WIDTH, HEIGHT * 2
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for _ in range(95):
        x = rng.randint(0, w)
        y = rng.randint(0, HEIGHT)
        r = rng.choice([1, 1, 2, 2, 3, 4])
        a = rng.randint(50, 170)
        color = rng.choice([(255, 214, 150), (255, 190, 120), (225, 228, 240)])
        for yy in (y, y + HEIGHT):
            draw.ellipse((x - r, yy - r, x + r, yy + r), fill=color + (a,))
    layer = layer.filter(ImageFilter.GaussianBlur(0.8))
    layer.save(path)


def _render_scene_video(
    index: int,
    scene: dict,
    length: float,
    workdir: Path,
    hero_sprite: Path | None,
    villain_sprite: Path | None,
    is_last: bool,
    fog_path: Path,
    dust_path: Path,
    hook_text: str | None = None,
    log=print,
) -> Path:
    frames = max(2, int(math.ceil(length * FPS)))
    zoom, zx, zy = _zoom_expr(index, frames)

    inputs: list[str] = ["-loop", "1", "-framerate", str(FPS), "-t", f"{length + 0.2:.3f}", "-i", str(Path(scene["image"]).resolve())]
    next_idx = 1
    hero_idx = fog_idx = dust_idx = villain_idx = None

    if hero_sprite and Path(hero_sprite).exists() and scene.get("hero", True):
        hero_idx = next_idx
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{length + 0.2:.3f}", "-i", str(Path(hero_sprite).resolve())]
        next_idx += 1
    if villain_sprite and Path(villain_sprite).exists() and (scene.get("villain", False) or is_last):
        villain_idx = next_idx
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{length + 0.2:.3f}", "-i", str(Path(villain_sprite).resolve())]
        next_idx += 1
    fog_idx = next_idx
    inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{length + 0.2:.3f}", "-i", str(fog_path)]
    next_idx += 1
    dust_idx = next_idx
    inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{length + 0.2:.3f}", "-i", str(dust_path)]

    fc: list[str] = []
    fc.append(
        f"[0:v]scale={WIDTH * 3 // 2}:{HEIGHT * 3 // 2}:force_original_aspect_ratio=increase,"
        f"crop={WIDTH * 3 // 2}:{HEIGHT * 3 // 2},"
        f"zoompan=z='{zoom}':x='{zx}':y='{zy}':d={frames}:s={WIDTH}x{HEIGHT}:fps={FPS},"
        f"eq=contrast=1.08:saturation=1.12:brightness=0.03,vignette=PI/5,format=rgba[bg]"
    )
    cur = "bg"

    # Fog layer drifting slowly back and forth.
    fc.append(
        f"[{fog_idx}:v]format=rgba,colorchannelmixer=aa=0.42,fps={FPS}[fog]"
    )
    fc.append(
        f"[{cur}][fog]overlay=x='-540+190*sin(2*PI*t/16+{index * 1.3:.2f})':"
        f"y='-30+18*sin(2*PI*t/23+{index:.2f})':eval=frame[v_fog]"
    )
    cur = "v_fog"

    # Floating dust / embers drifting upward.
    fc.append(f"[{dust_idx}:v]format=rgba,colorchannelmixer=aa=0.8,fps={FPS}[dust]")
    fc.append(f"[{cur}][dust]overlay=x=0:y='-mod(t*22,{HEIGHT})':eval=frame[v_dust]")
    cur = "v_dust"

    scare_t = TRANSITION + 0.04  # segment starts one transition before its audio
    villain_t = scare_t if is_last else TRANSITION + 0.05

    if villain_idx is not None:
        vh = 1440
        fc.append(
            f"[{villain_idx}:v]scale=-1:{vh}:flags=lanczos,format=rgba,"
            f"colorchannelmixer=rr=0.86:gg=0.92:bb=0.94,"
            f"fade=t=in:st={villain_t:.3f}:d=0.35:alpha=1[villain]"
        )
        fc.append(
            f"[{cur}][villain]overlay=x='(W-w)/2+26*sin(2*PI*t/4.1)':"
            f"y='190+18*sin(2*PI*t/3.3)':eval=frame:enable='gte(t,{villain_t:.3f})'[v_villain]"
        )
        cur = "v_villain"

    if hero_idx is not None:
        if scene.get("layout") == "mirror":
            # Stand on the left so the big mirror on the right stays visible.
            hh, dx = 900, -360
        else:
            heights = [820, 880, 840, 920, 880, 950, 1020]
            offsets = [70, -70, 45, -55, 60, 0, 0]
            hh = heights[index % len(heights)]
            dx = offsets[index % len(offsets)] if not is_last else 0
        top = 1600 - hh
        fade_out = ""
        if not is_last:
            fade_out = f",fade=t=out:st={max(0.0, length - 0.32):.3f}:d=0.30:alpha=1"
        fc.append(
            f"[{hero_idx}:v]scale=-1:{hh}:flags=lanczos,format=rgba,"
            f"fade=t=in:st=0:d=0.28:alpha=1{fade_out}[hero]"
        )
        fc.append(
            f"[{cur}][hero]overlay=x='(W-w)/2+{dx}+{26 if not is_last else 15}*sin(2*PI*t/{5.6 if not is_last else 3.1}+{index:.2f})':"
            f"y='{top}+{7 if not is_last else 5}*sin(2*PI*t/{1.9 if not is_last else 1.1}+{index:.2f})'"
            f":eval=frame[v_hero]"
        )
        cur = "v_hero"

    if index == 0 and hook_text:
        font = str((FONT_DIR / "Mukta-Bold.ttf").resolve()).replace(":", r"\:")
        fc.append(
            f"[{cur}]drawtext=fontfile='{font}':textfile='hook.txt':fontcolor=white:fontsize=78:"
            f"borderw=9:bordercolor=black:line_spacing=12:x=(w-text_w)/2:y=170:"
            f"enable='between(t,0.10,3.40)'[v_hook]"
        )
        cur = "v_hook"

    if is_last:
        ft = scare_t
        fc.append(
            f"[{cur}]scale={WIDTH + 28}:{HEIGHT + 50}:flags=bilinear,"
            f"crop={WIDTH}:{HEIGHT}:"
            f"x='(iw-{WIDTH})/2+if(between(t,{ft:.3f},{ft + 0.38:.3f}), 15*sin(t*92), 0)':"
            f"y='(ih-{HEIGHT})/2+if(between(t,{ft:.3f},{ft + 0.38:.3f}), 11*cos(t*79), 0)',"
            f"drawbox=x=0:y=0:w=iw:h=ih:color=white@0.85:t=fill:enable='between(t,{ft:.3f},{ft + 0.09:.3f})',"
            f"drawbox=x=0:y=0:w=iw:h=ih:color=0xB41E1E@0.35:t=fill:enable='between(t,{ft + 0.09:.3f},{ft + 0.18:.3f})',"
            f"format=yuv420p[vout]"
        )
        cur = "vout"
    else:
        fc.append(f"[{cur}]format=yuv420p[vout]")
        cur = "vout"

    seg_path = workdir / f"seg_{index:02d}.mp4"
    _run(
        [
            *inputs,
            "-filter_complex", ";".join(fc),
            "-map", f"[{cur}]",
            "-t", f"{length:.3f}",
            "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-r", str(FPS),
            seg_path.name,
        ],
        cwd=workdir,
    )
    return seg_path


def _build_audio(scene_media: list[dict], vdurs: list[float], workdir: Path, total: float, scene_starts: list[float], log=print) -> Path:
    voice_parts: list[Path] = []
    for i, scene in enumerate(scene_media):
        part = workdir / f"voice_{i:02d}.wav"
        vdur = vdurs[i]
        chain = (
            "aresample=44100,atempo=1.08,highpass=f=65,"
            "equalizer=f=110:t=q:w=1.0:g=3.5,equalizer=f=3200:t=q:w=1.6:g=2.0,"
            "acompressor=threshold=-20dB:ratio=3:attack=10:release=180:makeup=2,"
            "aecho=0.8:0.68:52|104:0.22|0.10,alimiter=limit=0.95,"
            f"apad=whole_dur={vdur:.3f}"
        )
        _run(
            [
                "-i", str(Path(scene["audio"]).resolve()),
                "-af", chain,
                "-t", f"{vdur:.3f}",
                "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le",
                part.name,
            ],
            cwd=workdir,
        )
        voice_parts.append(part)

    alist = workdir / "audio_list.txt"
    alist.write_text("".join(f"file '{p.name}'\n" for p in voice_parts), encoding="utf-8")
    voice_full = workdir / "voice_full.wav"
    _run(["-f", "concat", "-safe", "0", "-i", alist.name, "-c:a", "pcm_s16le", voice_full.name], cwd=workdir)

    music_path = workdir / "music.wav"
    has_music = False
    try:
        sfx.make_music(total, scene_starts, scene_starts[-1], music_path)
        has_music = True
    except Exception as exc:
        log(f"[audio] music generation failed ({exc}); using voice only")

    mix_path = workdir / "mix.wav"
    if has_music:
        filter_graph = (
            f"[0:a]volume={VOICE_VOLUME:.3f}[v];"
            f"[1:a]volume={MUSIC_VOLUME:.3f}[m];"
            "[v][m]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0,"
            "loudnorm=I=-14:TP=-1.2:LRA=11,aresample=44100[a]"
        )
        _run(
            [
                "-i", voice_full.name, "-i", music_path.name,
                "-filter_complex", filter_graph,
                "-map", "[a]", "-t", f"{total:.3f}",
                "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le",
                mix_path.name,
            ],
            cwd=workdir,
        )
    else:
        _run(["-i", voice_full.name, "-c:a", "pcm_s16le", mix_path.name], cwd=workdir)
    return mix_path


def _wrap_hook(text: str, width: int = 18, max_lines: int = 2) -> str:
    words = str(text or "").split()
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = (cur + " " + w).strip()
        if cur and len(trial) > width:
            lines.append(cur)
            cur = w
        else:
            cur = trial
        if len(lines) >= max_lines:
            break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    return "\n".join(lines).strip()


def render_short(
    scene_media: list[dict],
    workdir: Path,
    out_path: Path,
    hero_sprite: Path | None = None,
    villain_sprite: Path | None = None,
    hook_text: str | None = None,
    log=print,
) -> Path:
    """scene_media: list of {'image','audio','words','duration','text'}."""
    workdir = Path(workdir).resolve()
    out_path = Path(out_path).resolve()
    workdir.mkdir(parents=True, exist_ok=True)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    n = len(scene_media)
    vdurs = [float(s["duration"]) + SCENE_GAP for s in scene_media]
    vdurs[-1] += OUTRO_PAD
    scene_starts: list[float] = []
    acc = 0.0
    for d in vdurs:
        scene_starts.append(acc)
        acc += d
    total = acc

    # Global caption timeline.
    scene_captions: list[dict] = []
    for i, scene in enumerate(scene_media):
        base = scene_starts[i]
        duration = float(scene["duration"])
        for chunk in _chunk_words(scene.get("words", []), scene["text"], duration):
            scene_captions.append(
                {
                    "start": base + chunk["start"],
                    "end": base + min(chunk["end"], duration),
                    "text": " ".join(w["text"] for w in chunk["words"]),
                }
            )

    log(f"[video] rendering {n} animated scenes, total {total:.1f}s")

    fog_path = workdir / "fog.png"
    dust_path = workdir / "dust.png"
    _make_fog_texture(fog_path)
    _make_particle_texture(dust_path)

    hook = _wrap_hook(hook_text or "")
    if hook:
        (workdir / "hook.txt").write_text(hook, encoding="utf-8")

    segments: list[Path] = []
    for i, scene in enumerate(scene_media):
        if i < n - 1:
            length = scene_starts[i + 1] - scene_starts[i] + TRANSITION
        else:
            length = total - scene_starts[i] + TRANSITION
        seg = _render_scene_video(
            i, scene, length, workdir, hero_sprite, villain_sprite, i == n - 1, fog_path, dust_path,
            hook_text=hook if i == 0 else None, log=log,
        )
        segments.append(seg)
        log(f"[video] scene {i + 1}/{n} animated ({length:.1f}s)")

    # Cross-fade all scenes into one continuous video.
    inputs: list[str] = []
    for seg in segments:
        inputs += ["-i", seg.name]
    fc: list[str] = []
    prev = "[0:v]"
    for i in range(1, n):
        offset = scene_starts[i] - TRANSITION
        transition = "fadewhite" if i == n - 1 else "fade"
        out = f"[x{i}]"
        fc.append(
            f"{prev}[{i}:v]xfade=transition={transition}:duration={TRANSITION:.3f}:offset={offset:.3f}{out}"
        )
        prev = out
    raw_path = workdir / "raw_video.mp4"
    _run(
        [
            *inputs,
            "-filter_complex", ";".join(fc),
            "-map", prev,
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(FPS),
            raw_path.name,
        ],
        cwd=workdir,
    )

    mix_path = _build_audio(scene_media, vdurs, workdir, total, scene_starts, log=log)

    ass_path = workdir / "captions.ass"
    ass_path.write_text(_build_ass(scene_captions), encoding="utf-8")
    fonts_arg = str(FONT_DIR).replace("\\", "/").replace(":", r"\:")
    _run(
        [
            "-i", raw_path.name,
            "-i", mix_path.name,
            "-vf", f"ass={ass_path.name}:fontsdir='{fonts_arg}'",
            "-map", "0:v", "-map", "1:a",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-movflags", "+faststart",
            "-t", f"{total:.3f}",
            str(out_path),
        ],
        cwd=workdir,
    )
    log(f"[video] muxed with captions + music: {out_path}")
    return out_path
