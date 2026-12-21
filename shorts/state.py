"""Persistent state: already used ideas and uploaded videos."""
import datetime
import json
import re
from pathlib import Path

from .settings import STATE_DIR

STATE_FILE = STATE_DIR / "state.json"


def now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def idea_key(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            data.setdefault("ideas", [])
            data.setdefault("uploads", [])
            return data
        except Exception:
            pass
    return {"ideas": [], "uploads": []}


def save_state(state: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STATE_FILE)


def recent_titles(state: dict, limit: int = 60) -> list[str]:
    return [item["title"] for item in state["ideas"][-limit:]]


def is_duplicate(state: dict, title: str) -> bool:
    key = idea_key(title)
    return any(idea_key(i["title"]) == key for i in state["ideas"])


def record_idea(state: dict, story: dict, video_id: str | None = None) -> None:
    state["ideas"].append(
        {
            "title": story["title"],
            "premise": story.get("premise", ""),
            "twist_type": story.get("twist_type", ""),
            "comment_question": story.get("comment_question", ""),
            "added": now_iso(),
            "video_id": video_id,
        }
    )
    if video_id:
        state["uploads"].append(
            {
                "title": story["title"],
                "video_id": video_id,
                "url": f"https://youtube.com/shorts/{video_id}",
                "uploaded": now_iso(),
            }
        )
