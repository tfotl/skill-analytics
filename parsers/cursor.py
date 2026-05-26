from __future__ import annotations
import re
from pathlib import Path
import orjson
from parsers.base import BaseParser
from models import SkillEvent, ToolSource
from config import CURSOR_SESSIONS_DIR

_SKILL_PATH_PATTERNS = [
    re.compile(r"[\\/]\.codex[\\/]skills[\\/]([^\\/]+)[\\/]"),
    re.compile(r"[\\/]\.claude[\\/]skills[\\/]([^\\/]+)[\\/]"),
    re.compile(r"[\\/]\.cursor[\\/]skills[\\/]([^\\/]+)[\\/]"),
    re.compile(r"[\\/]\.cursor[\\/]skills-cursor[\\/]([^\\/]+)[\\/]"),
    re.compile(r"[\\/]\.claude[\\/]plugins[\\/]cache[\\/].*?[\\/]skills[\\/]([^\\/]+)[\\/]"),
    re.compile(r"[\\/]\.cursor[\\/]plugins[\\/]cache[\\/].*?[\\/]skills[\\/]([^\\/]+)[\\/]"),
]


def _extract_skill_from_path(path: str) -> str | None:
    for pattern in _SKILL_PATH_PATTERNS:
        m = pattern.search(path)
        if m:
            return m.group(1)
    return None


class CursorParser(BaseParser):
    def scan_sessions(self) -> list[tuple[Path, str]]:
        if not CURSOR_SESSIONS_DIR.exists():
            return []
        results = []
        for project_dir in CURSOR_SESSIONS_DIR.iterdir():
            if not project_dir.is_dir():
                continue
            project = project_dir.name
            transcripts = project_dir / "agent-transcripts"
            if not transcripts.exists():
                continue
            for session_dir in transcripts.iterdir():
                if not session_dir.is_dir():
                    continue
                main_file = session_dir / f"{session_dir.name}.jsonl"
                if main_file.exists():
                    results.append((main_file, project))
                for sub in session_dir.glob("subagents/*.jsonl"):
                    results.append((sub, project))
        return results

    def parse_file(self, file_path: Path, project: str) -> list[SkillEvent]:
        # 用文件修改时间作为回退时间戳
        try:
            fallback_ts = file_path.stat().st_mtime
        except OSError:
            fallback_ts = 0
        fallback_ts_str = ""
        if fallback_ts:
            from datetime import datetime, timezone
            fallback_ts_str = datetime.fromtimestamp(fallback_ts, tz=timezone.utc).isoformat()

        events = []
        try:
            with open(file_path, "rb") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        record = orjson.loads(line)
                    except Exception:
                        continue
                    if record.get("role") != "assistant":
                        continue
                    content = record.get("message", {}).get("content", [])
                    if not isinstance(content, list):
                        continue
                    for block in content:
                        if block.get("type") != "tool_use":
                            continue
                        name = block.get("name", "")
                        input_data = block.get("input", {})
                        if name == "ReadFile" and isinstance(input_data, dict):
                            path = input_data.get("path", "")
                            skill = _extract_skill_from_path(path)
                            if skill:
                                events.append(SkillEvent(
                                    skill_name=skill,
                                    source=ToolSource.CURSOR,
                                    timestamp=fallback_ts_str,
                                    project=project,
                                    session_id=file_path.stem,
                                ))
        except Exception:
            pass
        return events
