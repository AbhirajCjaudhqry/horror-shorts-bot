"""Story generation with the Gemini API (free tier)."""
import json
import random
import re
import time

import requests

from .settings import env

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

DEFAULT_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
]

SCENE_COUNT = 7


def _models() -> list[str]:
    models = []
    configured = env("GEMINI_MODEL")
    if configured:
        models.extend(m.strip() for m in configured.split(",") if m.strip())
    for m in DEFAULT_MODELS:
        if m not in models:
            models.append(m)
    return models


def _response_schema() -> dict:
    return {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "premise": {"type": "string"},
            "hero": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string"},
                    "hair": {"type": "string"},
                    "hair_color": {"type": "string"},
                    "top_color": {"type": "string"},
                    "bottom_color": {"type": "string"},
                    "skin": {"type": "string"},
                },
                "required": ["kind", "hair", "hair_color", "top_color", "bottom_color", "skin"],
            },
            "villain": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string"},
                    "hair": {"type": "string"},
                    "hair_color": {"type": "string"},
                    "eyes": {"type": "string"},
                },
                "required": ["kind", "hair", "hair_color", "eyes"],
            },
            "description": {"type": "string"},
            "tags": {"type": "array", "items": {"type": "string"}},
            "scenes": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "narration": {"type": "string"},
                        "setting": {"type": "string"},
                        "time": {"type": "string"},
                        "props": {"type": "array", "items": {"type": "string"}},
                        "hero": {"type": "boolean"},
                        "villain": {"type": "boolean"},
                    },
                    "required": ["narration", "setting", "time", "props", "hero", "villain"],
                },
            },
        },
        "required": ["title", "premise", "hero", "villain", "description", "tags", "scenes"],
    }


def _build_prompt(avoid_titles: list[str], avoid_premises: list[str]) -> str:
    avoid = ""
    if avoid_titles:
        avoid += "\nAlready used titles (do NOT repeat these stories, settings or twists):\n- " + "\n- ".join(avoid_titles[-60:])
    if avoid_premises:
        avoid += "\nAlready used premises:\n- " + "\n- ".join(avoid_premises[-25:])
    return f"""You write viral Hindi horror stories for a YouTube Shorts channel that makes flat 2D cartoon animated horror shorts.
Write ONE brand-new, self-contained horror micro-story for a 45-65 second vertical Short. It must hook EVERY viewer: men, women, college students, kids and full families. Use everyday Indian life so anyone feels "yeh mere saath bhi ho sakta hai".

Hook rules (most important):
- Scene 1 first sentence MUST be a scroll-stopper of max 10 words: a strange, impossible or dangerous thing happening RIGHT NOW. Start in the middle of the action. No slow setup, no "ek gaon me".
  Good: "रात दो बजे मेरे बिस्तर के नीचे से आवाज़ आई।"  Good: "लिफ्ट का दरवाज़ा खुला, अंदर कोई नहीं था।"
- Every scene must end with a mini-cliffhanger that pulls the viewer to the next line.
- The last scene must have a chilling twist that makes people comment and rewatch (something was watching / the ghost was someone close / the warning was ignored).
- Make the last line of the last scene echo the first line so the Short loops smoothly when it restarts.

Story rules:
- Indian setting anyone knows: family home, hostel, school, bus, train, lift, village, office, wedding, neighbour, old photo, mirror, doll, terrace, haveli, forest road.
- Real, relatable fear. No gore, no abuse, no sexual content, nothing that breaks YouTube rules.
- Narration script: EVERY scene narration MUST be in Devanagari script only (देवनागरी), simple spoken Hindi, no English sentences, no words in Roman letters. Example: "रात के ठीक दो बजे थे।"
- Exactly {SCENE_COUNT} scenes. Each scene narration is 11-16 words (whole story 85-110 words), short and punchy, easy to speak aloud. Count the words before answering; do not make the story shorter than 85 words.
- title: max 85 characters, Roman Hinglish, big curiosity/hook, no lies. Example: "Lift me akeli ladki ne kya dekha? | Hindi Horror Story".
- premise: one short English sentence describing the story and twist.
- hero: the main character as a flat 2D cartoon. kind: one of man, woman, boy, girl, old_man, old_woman. hair: one of short, long, bun, ponytail, bald, cap. hair_color: black, brown, grey, white. top_color and bottom_color: one of red, maroon, blue, navy, green, olive, yellow, orange, pink, purple, brown, grey, white, cream, black, teal. skin: light, medium, dark.
- villain: the ghost or creature. kind: one of ghost_woman, ghost_man, ghost_child, shadow, creature, none. hair: short, long, bun, ponytail, bald, cap, messy. hair_color: black, brown, grey, white. eyes: hollow, glowing_red, white. Use "none" only if the story has no visible entity.
- description: 2-3 lines in Hinglish, plus 3 hashtags (#shorts #horrorstories #hindihorror).
- tags: 8-12 lowercase keywords (Hinglish / English).
- scenes: for each scene give:
  * narration: the Hindi line (Devanagari only).
  * SHOW IT: the picture must show what the narration says. If the narration mentions any object from the props list (mirror, photo, doll, door, window, clock, bed, cradle, trunk, well, almirah and so on), you MUST put that object in props for that scene. In a mirror scene the mirror is the main shot: the hero's reflection is shown, and at the reveal the ghost's face appears inside the mirror behind the hero.
  * setting: one of village, road, forest, haveli, room, corridor, terrace (pick what fits the moment; use at least 3 different settings across the story and never the same setting more than 3 times).
  * time: one of night, dusk, day, dark.
  * props: 0-3 items visible in the scene from this list only: lantern, mirror, photo, doll, bed, table, chair, almirah, door, window, well, handpump, tree, swing, bench, trunk, clock, cradle, tv, cycle, scarecrow, grave, cot.
  * hero: true if the main character is visible in this scene, else false.
  * villain: true ONLY in the final scene (or final two scenes) so the reveal stays a surprise; false everywhere else.
- Never use ideas, openings, characters or twists too similar to the avoided lists below. Pick a fresh sub-genre every time (ghost in mirror, cursed doll, doppelganger, haunted bus stop, time loop, whispering forest, old family photo, possessed phone, etc.).
{avoid}

Return ONLY valid JSON matching the schema."""


def _extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object in model output")
    return json.loads(text[start : end + 1])


def _validate(story: dict) -> dict:
    from . import cartoon

    scenes = story.get("scenes") or []
    scenes = [s for s in scenes if str(s.get("narration", "")).strip()]
    story["scenes"] = scenes[:9]
    if len(story["scenes"]) < 5:
        raise ValueError("Too few scenes in story")
    total_words = sum(len(str(s.get("narration", "")).split()) for s in story["scenes"])
    if total_words < 78:
        raise ValueError(f"Story too short ({total_words} words)")
    devanagari = re.compile(r"[\u0900-\u097F]")
    used_settings = set()
    for s in story["scenes"]:
        narration = str(s.get("narration", "")).strip()
        letters = re.findall(r"\w", narration)
        dev_count = len(devanagari.findall(narration))
        if letters and dev_count / max(1, len(letters)) < 0.5:
            raise ValueError("Narration must be in Devanagari script")
        stray = [ch for ch in narration if ch.isalpha() and not ("\u0900" <= ch <= "\u097F")]
        if stray:
            raise ValueError(f"Narration has non-Devanagari letters: {stray[:5]}")
        if len(narration.split()) < 7:
            raise ValueError("Scene narration is too short")
        s["narration"] = narration
        setting = str(s.get("setting", "")).strip().lower()
        time = str(s.get("time", "night")).strip().lower()
        if setting not in cartoon.SETTINGS:
            setting = "village"
        if time not in cartoon.TIMES:
            time = "night"
        props = []
        for p in cartoon.props_from_narration(narration) + list(s.get("props") or []):
            name = str(p).strip().lower().replace(" ", "_").replace("-", "_")
            if name in cartoon.PROPS and name not in props:
                props.append(name)
        hero_visible = bool(s.get("hero", True)) or "mirror" in props
        s.update(
            {
                "setting": setting,
                "time": time,
                "props": props[:3],
                "hero": hero_visible,
                "villain": bool(s.get("villain", False)),
            }
        )
        used_settings.add(setting)
    # Keep the visuals varied if the model repeats one location everywhere.
    used_settings = {s["setting"] for s in story["scenes"]}
    if len(used_settings) < 3:
        rng = random.Random(story.get("title", ""))
        pool = [s for s in cartoon.SETTINGS if s not in used_settings]
        rng.shuffle(pool)
        for s in story["scenes"][1::2]:
            if pool:
                s["setting"] = pool.pop()
                s["props"] = []
            else:
                break
    story["hero"] = cartoon.sanitize_hero(story.get("hero")) or cartoon.sanitize_hero({})
    story["villain"] = cartoon.sanitize_villain(story.get("villain"))
    if story["villain"] is not None:
        # Keep the ghost hidden until the ending so the twist is not spoiled.
        for s in story["scenes"][:-2]:
            s["villain"] = False
        story["scenes"][-1]["villain"] = True
        story["scenes"][-1]["hero"] = True
    else:
        for s in story["scenes"]:
            s["villain"] = False
    for key in ("title", "description"):
        story[key] = str(story.get(key, "")).strip()
    if not story["title"]:
        raise ValueError("Empty title")
    story["tags"] = [str(t).strip().lstrip("#") for t in (story.get("tags") or []) if str(t).strip()][:12]
    return story


def _call_once(model: str, api_key: str, prompt: str, timeout: int) -> str:
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 1.0,
            "responseMimeType": "application/json",
            "responseSchema": _response_schema(),
        },
    }
    response = requests.post(
        GEMINI_URL.format(model=model),
        params={"key": api_key},
        json=body,
        timeout=timeout,
    )
    return response


def generate_story(avoid_titles: list[str], avoid_premises: list[str], log=print) -> dict:
    api_key = env("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set")

    prompt = _build_prompt(avoid_titles, avoid_premises)
    last_error: Exception | None = None

    for model in _models():
        for attempt in range(2):
            try:
                response = _call_once(model, api_key, prompt, timeout=90)
            except requests.RequestException as exc:
                last_error = exc
                time.sleep(5 * (attempt + 1))
                continue

            if response.status_code == 200:
                data = response.json()
                try:
                    text = data["candidates"][0]["content"]["parts"][0]["text"]
                    story = _validate(_extract_json(text))
                    log(f"[story] generated with {model}: {story['title']}")
                    return story
                except Exception as exc:
                    last_error = exc
                    log(f"[story] bad output from {model}, retrying: {exc}")
                    continue

            body = response.text[:200]
            if response.status_code == 404:
                log(f"[story] model {model} not available, trying next")
                break
            if response.status_code in (429, 500, 503):
                log(f"[story] {model} busy ({response.status_code}), waiting")
                time.sleep(20 * (attempt + 1))
                last_error = RuntimeError(f"Gemini {response.status_code}: {body}")
                continue
            raise RuntimeError(f"Gemini error {response.status_code}: {body}")

    raise RuntimeError(f"Story generation failed for all models: {last_error}")


def random_seed() -> int:
    return random.randint(1, 2_000_000_000)
