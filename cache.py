import json
import os
import logging
from pathlib import Path
from models import SkillEvent, ToolSource
from config import CACHE_DIR

logger = logging.getLogger(__name__)

_dir_ensured = False


def _ensure_dir() -> None:
    global _dir_ensured
    if not _dir_ensured:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        _dir_ensured = True


def _cache_path(name: str) -> Path:
    _ensure_dir()
    return CACHE_DIR / f"{name}.json"


def load_events_cache() -> list[SkillEvent]:
    path = _cache_path("events")
    if not path.exists():
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        logger.warning("Cache corrupted, resetting: %s", e)
        return []
    events = []
    for e in raw:
        try:
            events.append(SkillEvent(
                skill_name=e["skill_name"],
                source=ToolSource(e["source"]) if isinstance(e["source"], str) else e["source"],
                timestamp=e.get("timestamp", ""),
                project=e.get("project", ""),
                session_id=e.get("session_id", ""),
            ))
        except (KeyError, ValueError):
            continue
    return events


def save_events_cache(events: list[SkillEvent]) -> None:
    path = _cache_path("events")
    data = [
        {
            "skill_name": e.skill_name,
            "source": e.source.value,
            "timestamp": e.timestamp,
            "project": e.project,
            "session_id": e.session_id,
        }
        for e in events
    ]
    _atomic_write(path, data)


def load_scan_state() -> dict[str, float]:
    path = _cache_path("scan_state")
    if not path.exists():
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def save_scan_state(state: dict[str, float]) -> None:
    path = _cache_path("scan_state")
    _atomic_write(path, state)


def _atomic_write(path: Path, data) -> None:
    tmp = path.with_suffix(".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, path)
    except OSError:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise
