import json
from pathlib import Path
from models import SkillEvent, ToolSource
from config import CACHE_DIR


def _cache_path(name: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{name}.json"


def load_events_cache() -> list[SkillEvent]:
    path = _cache_path("events")
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [
            SkillEvent(
                skill_name=e["skill_name"],
                source=ToolSource(e["source"]) if isinstance(e["source"], str) else e["source"],
                timestamp=e["timestamp"],
                project=e["project"],
                session_id=e["session_id"],
            )
            for e in json.load(f)
        ]


def save_events_cache(events: list[SkillEvent]) -> None:
    path = _cache_path("events")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(
            [
                {
                    "skill_name": e.skill_name,
                    "source": e.source.value,
                    "timestamp": e.timestamp,
                    "project": e.project,
                    "session_id": e.session_id,
                }
                for e in events
            ],
            f,
            ensure_ascii=False,
            indent=2,
        )


def load_scan_state() -> dict[str, float]:
    path = _cache_path("scan_state")
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_scan_state(state: dict[str, float]) -> None:
    path = _cache_path("scan_state")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f)
