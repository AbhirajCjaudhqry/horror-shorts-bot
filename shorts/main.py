"""Daily pipeline: story -> voice -> flat 2D cartoon art -> animated video -> QA -> YouTube upload."""
import argparse
import datetime
import shutil
import sys
import traceback

from . import cartoon, qa, state, story, tts, upload, video
from .settings import OUTPUT_DIR, TMP_DIR, env


def log(message: str) -> None:
    print(message, flush=True)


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

    base_seed = story.random_seed()

    # Flat 2D cartoon cutouts drawn by code (fast and consistent).
    hero_sprite = cartoon.hero_sprite(chosen["hero"], workdir / "hero.png")
    villain_sprite = cartoon.villain_sprite(chosen.get("villain"), workdir / "villain.png")
    log(f"[main] cartoon sprites ready (villain={'yes' if villain_sprite else 'no'})")

    # Voice for the whole story (one consistent narrator voice), checked against the script.
    voices = tts.synth_scenes([s["narration"] for s in chosen["scenes"]], workdir, log=log)
    scene_media = []
    for scene_index, scene in enumerate(chosen["scenes"]):
        image_path = workdir / f"scene_{scene_index:02d}.jpg"
        cartoon.render_scene(
            scene, image_path, base_seed + scene_index,
            hero_sprite=hero_sprite, villain_sprite=villain_sprite,
        )
        mirror_shot = scene.get("layout") == "mirror"
        log(f"[main] scene {scene_index + 1}: {scene['setting']}/{scene['time']} props={scene['props']} hero={scene['hero']} villain={scene['villain']} mirror={mirror_shot}")
        scene_media.append(
            {
                **voices[scene_index],
                "image": image_path,
                "hero": bool(scene.get("hero", True)),
                "villain": bool(scene.get("villain")) and villain_sprite is not None and not mirror_shot,
                "layout": scene.get("layout", ""),
            }
        )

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
        hook_text=chosen["title"].split("|")[0].strip().upper(),
        log=log,
    )
    log(f"[main] video ready: {out_path}")

    # Check everything before uploading.
    problems = qa.check_video(out_path, workdir)
    if problems:
        raise RuntimeError("Pre-upload check failed: " + "; ".join(problems))
    log("[qa] pre-upload check passed")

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
    parser.add_argument("--count", type=int, default=int(env("SHORTS_PER_RUN", "1")))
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
