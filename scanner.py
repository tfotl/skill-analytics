from pathlib import Path
from parsers.base import BaseParser
from models import SkillEvent
from cache import load_events_cache, save_events_cache, load_scan_state, save_scan_state


def scan_all(parsers: list[BaseParser], force: bool = False) -> list[SkillEvent]:
    if force:
        events: list[SkillEvent] = []
        scan_state: dict[str, float] = {}
    else:
        events = load_events_cache()
        scan_state = load_scan_state()

    for parser in parsers:
        for file_path, project in parser.scan_sessions():
            mtime = file_path.stat().st_mtime
            key = str(file_path)
            if not force and scan_state.get(key) == mtime:
                continue
            file_events = parser.parse_file(file_path, project)
            if file_events:
                events.extend(file_events)
            scan_state[key] = mtime

    save_events_cache(events)
    save_scan_state(scan_state)
    return events
