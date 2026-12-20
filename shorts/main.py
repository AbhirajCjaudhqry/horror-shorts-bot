"""Daily pipeline: story -> voice -> 2D anime art -> animated video -> YouTube upload."""
import argparse
import datetime
import shutil
import sys
import time
import traceback

from . import images, state, story, tts, upload, video
from .settings import OUTPUT_DIR, TMP_DIR, env


def log(message: str) -> None:
    print(message, flush=True)


BG_STYLE = (
    "2D anime horror illustration background, flat cel shading, bold clean black ink outlines, "
    "dark moody teal purple and crimson palette, cinematic lighting, Indian setting, "
    "vertical 9:16 composition, no text, no watermark, no logo"
)

SPRITE_STYLE = (
    "2D anime cartoon character cutout, flat cel shading, bold black ink outlines, full body head to toe, "
    "standing front view, plain solid white background, no text, no watermark, no logo"
)


def make_one(index: int, run_state: dict, no_upload: bool) -> dict | None:
    avoid_titles = state.recent_titles(run_state)
    avoid_premises = [i.get("premise", "") for i in run_state["ideas"][-25:] if i.get("premise")]

    chosen = None
    for attempt in range(3):
        candidate = story.generate_story(avoid_titles, avoid_premises, log=log)
        if not state.is_duplicate(run_state, candidate["title"]):
            chosen = candidate
            break
        log(f"[story] duplicate title, regenerating: {candidate['title']}")
        avoid_titles.append(candidate["title"])
    if chosen is None:
        raise RuntimeError("Could not generate a unique story")

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    workdir = TMP_DIR / f"short-{stamp}-{index}"
    if workdir.exists():
        shutil.rmtree(workdir)
    workdir.mkdir(parents=True, exist_ok=True)

    log(f"[main] story: {chosen['title']} ({len(chosen['scenes'])} scenes)")
    log(f"[main] image provider: {images.provider()}")

    base_seed = story.random_seed()

    # 2D character cutouts (animated over the backgrounds later).
    hero_sprite = None
    villain_sprite = None
    hero_prompt = f"{chosen.get('hero_sprite') or chosen['character']}. {SPRITE_STYLE}"
    hero_sprite = images.make_sprite(hero_prompt, workdir / "hero.png", base_seed + 100, log=log)
    time.sleep(images.gap_seconds())
    if chosen.get("villain_sprite"):
        villain_prompt = f"{chosen['villain_sprite']}. {SPRITE_STYLE}"
        villain_sprite = images.make_sprite(villain_prompt, workdir / "villain.png", base_seed + 200, log=log)
        time.sleep(images.gap_seconds())

    # Voice for the whole story (one consistent narrator voice), then background art per scene.
    voices = tts.synth_scenes([s["narration"] for s in chosen["scenes"]], workdir, log=log)
    scene_media = []
    for scene_index, scene in enumerate(chosen["scenes"]):
        prompt = f"{scene['image_prompt']}. {BG_STYLE}"
        image_path = workdir / f"scene_{scene_index:02d}.jpg"
        images.make_scene_image(prompt, image_path, base_seed + scene_index, log=log)
        time.sleep(images.gap_seconds())
        scene_media.append({**voices[scene_index], "image": image_path})

    total = sum(s["duration"] for s in scene_media)
    log(f"[main] voice total {total:.1f}s")

    day_dir = OUTPUT_DIR / datetime.datetime.now().strftime("%Y-%m-%d")
    out_path = day_dir / f"short-{index}.mp4"
    video.render_short(
        scene_media,
        workdir,
        out_path,
        hero_sprite=hero_sprite,
        villain_sprite=villain_sprite,
        log=log,
    )
    log(f"[main] video ready: {out_path}")

    video_id = None
    if not no_upload:
        if upload.has_youtube_credentials():
            video_id = upload.upload_video(
                out_path,
                title=chosen["title"],
                description=chosen["description"],
                tags=chosen["tags"],
                log=log,
            )
        else:
            log("[upload] skipped: YouTube credentials are not set")

    state.record_idea(run_state, chosen, video_id)
    state.save_state(run_state)
    return {"title": chosen["title"], "file": str(out_path), "video_id": video_id}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Make daily Hindi horror Shorts")
    parser.add_argument("--count", type=int, default=int(env("SHORTS_PER_RUN", "3")))
    parser.add_argument("--no-upload", action="store_true")
    parser.add_argument("--keep-temp", action="store_true")
    args = parser.parse_args(argv)

    run_state = state.load_state()
    failures = 0
    for index in range(1, args.count + 1):
        log(f"===== Short {index}/{args.count} =====")
        try:
            result = make_one(index, run_state, args.no_upload)
            if result:
                log(f"[done] {result['title']} -> {result['file']} (video_id={result['video_id']})")
        except Exception:
            failures += 1
            log(f"[error] short {index} failed:\n{traceback.format_exc()}")

    if not args.keep_temp and not env("KEEP_TEMP"):
        shutil.rmtree(TMP_DIR, ignore_errors=True)

    if failures == args.count:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
