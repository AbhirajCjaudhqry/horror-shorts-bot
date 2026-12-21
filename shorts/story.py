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
            "twist_type": {"type": "string", "enum": ["sympathetic_ghost", "victim_was_monster", "someone_close", "rule_object", "trapped_narrator"]},
            "comment_question": {"type": "string"},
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
        "required": ["title", "premise", "twist_type", "comment_question", "hero", "villain", "description", "tags", "scenes"],
    }


def _build_prompt(avoid_titles: list[str], avoid_premises: list[str]) -> str:
    avoid = ""
    if avoid_titles:
        avoid += "\nAlready used titles (do NOT repeat these stories, settings, twists, or main objects):\n- " + "\n- ".join(avoid_titles[-60:])
    if avoid_premises:
        avoid += "\nAlready used premises:\n- " + "\n- ".join(avoid_premises[-25:])
    return f"""You write viral Hindi horror stories for a YouTube Shorts channel that makes flat 2D cartoon animated horror shorts (about 45-65 seconds, vertical 9:16).
Write ONE brand-new, self-contained horror micro-story that makes viewers stop scrolling, feel something, and share it.

Viral format to follow (most important):
- Dominant lane = "emotional horror" (sympathetic ghost/chudail/dadi with a grievance, usually a family/moral reversal at the end), like the big Hindi animated horror channels.
- Second lane = pure scare/mystery or horror-comedy. Rotate lanes so you never repeat the same feel two runs in a row.
- Sub-genre must be FRESH every run. Pick one of: dadi ke gaon ka jadui object, hostel room, school classroom, wedding function, mohalla/neighbour, family home at night, purani haveli, train/bus stop, village well/handpump, old photo/phone selfie, cursed mirror, haunted doll, lift/floor, temple steps, shop at closing time, terrace at midnight.
- Setting must be everyday and relatable ("yeh mere saath bhi ho sakta hai"). Use at least 3 different settings across the 7 scenes and never the same setting more than 3 times. Never set two consecutive shorts in the same sub-genre.

Hook rules (most important):
- Scene 1 first sentence MUST be a scroll-stopper of max 10 words: a strange, impossible or dangerous thing happening RIGHT NOW. Start in the middle of the action. No slow setup, no "ek gaon me".
  Good: "रात दो बजे मेरे बिस्तर के नीचे से आवाज़ आई।"  Good: "लिफ्ट का दरवाज़ा खुला, अंदर कोई नहीं था।"
- Every scene must end with a mini-cliffhanger that pulls the viewer to the next line.
- The last scene must have a chilling twist that makes people comment and rewatch.
- Make the last line of the last scene echo the first line so the Short loops smoothly when it restarts.
- Twist type must be FRESH: rotate among (a) ghost had a grievance/moral reversal (sympathetic), (b) the victim was the monster / warning came from the ghost, (c) someone close was the ghost, (d) a rule/object was the real threat, (e) the narrator was already dead/trapped. Do not reuse a twist type from the avoided premises.

Story rules:
- Indian setting anyone knows. Real, relatable fear. No gore, no abuse, no sexual content, nothing that breaks YouTube rules. Do not show children in distress or injury (advertiser policy).
- Do not claim the animation is real footage. It is a folklore-inspired (काल्पनिक) story.
- Narration: EVERY scene narration MUST be in Devanagari only, simple spoken Hindi, no English sentences, no Roman letters.
- Exactly {SCENE_COUNT} scenes. Each scene narration is 11-16 words (whole story 85-110 words), short and punchy, easy to speak aloud. Count words before answering.
- title: max 70 characters, Hinglish (Roman), big curiosity/hook, front-load the hook in the first 40-50 characters, no lies. End with " | Hindi Horror Story". Example: "Raat 3 Baje Darwaze Par Kaun Tha? | Hindi Horror Story"
- premise: one short English sentence describing the story and twist.
- twist_type: one of "sympathetic_ghost", "victim_was_monster", "someone_close", "rule_object", "trapped_narrator".
- comment_question: one short Hinglish/Hindi question that makes viewers argue and comment (e.g. "Kya dadi ko pehle se pata tha?"), to be used as the pinned comment / end line.
- hero: main character as a flat 2D cartoon. kind: one of man, woman, boy, girl, old_man, old_woman. hair: short, long, bun, ponytail, bald, cap. hair_color: black, brown, grey, white. top_color and bottom_color: red, maroon, blue, navy, green, olive, yellow, orange, pink, purple, brown, grey, white, cream, black, teal. skin: light, medium, dark.
- villain: ghost or creature. kind: ghost_woman, ghost_man, ghost_child, shadow, creature, none. hair: short, long, bun, ponytail, bald, cap, messy. hair_color: black, brown, grey, white. eyes: hollow, glowing_red, white. Vary the ghost type and look across shorts (not always a white-saree woman). Use "none" only if no visible entity.
- description: 2-3 lines in Hinglish, include the comment_question, plus 3 hashtags (#shorts #horrorstories #hindihorror).
- tags: 8-12 lowercase keywords (Hinglish / English).
- scenes: for each scene give:
  * narration: the Hindi line (Devanagari only).
  * SHOW IT: the picture must show what the narration says. If the narration mentions any object from the props list (mirror, photo, doll, door, window, clock, bed, cradle, trunk, well, almirah and so on), you MUST put that object in props for that scene. In a mirror scene the mirror is the main shot.
  * setting: one of village, road, forest, haveli, room, corridor, terrace.
  * time: one of night, dusk, day, dark.
  * props: 0-3 items from this list only: lantern, mirror, photo, doll, bed, table, chair, almirah, door, window, well, handpump, tree, swing, bench, trunk, clock, cradle, tv, cycle, scarecrow, grave, cot.
  * hero: true if the main character is visible, else false.
  * villain: true ONLY in the final scene (or final two scenes) so the reveal stays a surprise.
- Never use ideas, openings, characters or twists too similar to the avoided lists below. Pick a fresh sub-genre every time.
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
    for key in ("title", "description", "twist_type", "comment_question"):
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
