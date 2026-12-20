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
            "character": {"type": "string"},
            "hero_sprite": {"type": "string"},
            "villain_sprite": {"type": "string"},
            "description": {"type": "string"},
            "tags": {"type": "array", "items": {"type": "string"}},
            "scenes": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "narration": {"type": "string"},
                        "image_prompt": {"type": "string"},
                    },
                    "required": ["narration", "image_prompt"],
                },
            },
        },
        "required": [
            "title", "premise", "character", "hero_sprite", "villain_sprite",
            "description", "tags", "scenes",
        ],
    }


def _build_prompt(avoid_titles: list[str], avoid_premises: list[str]) -> str:
    avoid = ""
    if avoid_titles:
        avoid += "\nAlready used titles (do NOT repeat these stories, settings or twists):\n- " + "\n- ".join(avoid_titles[-60:])
    if avoid_premises:
        avoid += "\nAlready used premises:\n- " + "\n- ".join(avoid_premises[-25:])
    return f"""You write viral Hindi horror stories for a YouTube Shorts channel that makes 2D anime-style animated horror shorts.
Write ONE brand-new, self-contained horror micro-story for a 55-85 second vertical Short.

Rules:
- Narration script: EVERY scene narration MUST be written ONLY in Devanagari script (देवनागरी), for example "रात के ठीक दो बजे थे।". NEVER write narration words in Roman/Latin letters (Roman Hinglish is allowed ONLY in the title). Spoken language is simple conversational Hindi; no English sentences in narration.
- Format: exactly {SCENE_COUNT} scenes. Scene 1 is a very strong hook (first 3 seconds must grab the viewer). Each scene narration is 9-15 words (short, punchy, easy to speak aloud). The last scene has a chilling twist ending.
- Story style: Indian setting (village, haveli, hostel, metro, lift, old train, family home, etc.). Real, relatable fear. No gore, no abuse, no sexual content, nothing that breaks YouTube rules.
- title: max 85 characters, Roman Hinglish, big curiosity/hook, no lies. Example style: "Lift me akeli ladki ne kya dekha? | Hindi Horror Story".
- premise: one short English sentence describing the story and twist.
- character: 15-25 words in English describing the main character and main location in a consistent visual way.
- hero_sprite: 20-30 words in English describing ONLY the main character as a full-body 2D anime cartoon cutout: age, gender, hair, clothes, scared expression, standing front view, whole body head to toe, plain white background.
- villain_sprite: 15-25 words in English describing the ghost / creature / cursed figure as a full-body 2D anime cartoon cutout (same cutout rules). Write "none" if the story has no visible entity.
- description: 2-3 lines in Hinglish, plus 3 hashtags (#shorts #horrorstories #hindihorror).
- tags: 8-12 lowercase keywords (Hinglish / English).
- image_prompt: for each scene, 25-40 words in English. A 2D anime horror background illustration for that exact moment, vertical 9:16, Indian setting, consistent with the story. Do NOT include the main character in the image (the hero is added later as an animated 2D cutout); other objects and creatures can be in the scene. No text, no watermark.
- All artwork must be 2D anime / cel-shaded cartoon, NOT realistic, NOT 3D.
- Never use ideas, openings, characters or twists that are too similar to the avoided lists below. Pick a fresh sub-genre every time (ghost, cursed object, doppelganger, haunted road, time loop, possessed doll, whispering forest, old photo, etc.).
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
    scenes = story.get("scenes") or []
    scenes = [s for s in scenes if str(s.get("narration", "")).strip() and str(s.get("image_prompt", "")).strip()]
    story["scenes"] = scenes[:9]
    if len(story["scenes"]) < 5:
        raise ValueError("Too few scenes in story")
    devanagari = re.compile(r"[\u0900-\u097F]")
    for s in story["scenes"]:
        narration = str(s.get("narration", "")).strip()
        letters = re.findall(r"\w", narration)
        dev_count = len(devanagari.findall(narration))
        if letters and dev_count / max(1, len(letters)) < 0.5:
            raise ValueError("Narration must be in Devanagari script")
    for key in ("title", "description", "character", "hero_sprite", "villain_sprite"):
        story[key] = str(story.get(key, "")).strip()
    if not story["title"]:
        raise ValueError("Empty title")
    if not story["hero_sprite"]:
        story["hero_sprite"] = story["character"]
    if story["villain_sprite"].lower() in ("none", "n/a", "null", "-", ""):
        story["villain_sprite"] = ""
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
