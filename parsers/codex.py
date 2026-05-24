from __future__ import annotations
import re
from pathlib import Path
import orjson
from parsers.base import BaseParser
from models import SkillEvent, ToolSource
from config import CODEX_SESSIONS_DIR

_SHELL_SKILL_PATTERNS = [
    re.compile(r"[\\/]\.codex[\\/]skills[\\/]([^\\/]+)[\\/]SKILL\.md", re.IGNORECASE),
    re.compile(r"[\\/]\.codex[\\/]plugins[\\/]cache[\\/].*?[\\/]skills[\\/]([^\\/]+)[\\/]SKILL\.md", re.IGNORECASE),
]

_SKILL_REF_PATTERN = re.compile(r"`([a-zA-Z0-9_-]+(?::[a-zA-Z0-9_-]+)?)`")


def _extract_skill_from_command(args_str: str) -> str | None:
    for pattern in _SHELL_SKILL_PATTERNS:
        m = pattern.search(args_str)
        if m:
            return m.group(1)
    return None


def _extract_skill_refs(text: str) -> list[str]:
    return _SKILL_REF_PATTERN.findall(text)


class CodexParser(BaseParser):
    def scan_sessions(self) -> list[tuple[Path, str]]:
        if not CODEX_SESSIONS_DIR.exists():
            return []
        results = []
        for year_dir in CODEX_SESSIONS_DIR.iterdir():
            if not year_dir.is_dir():
                continue
            for month_dir in year_dir.iterdir():
                if not month_dir.is_dir():
                    continue
                for f in month_dir.glob("rollout-*.jsonl"):
                    results.append((f, month_dir.name))
        return results

    def parse_file(self, file_path: Path, project: str) -> list[SkillEvent]:
        events = []
        session_id = ""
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

                    rec_type = record.get("type")
                    payload = record.get("payload", {})
                    timestamp = record.get("timestamp", "")

                    if rec_type == "session_meta":
                        session_id = payload.get("id", session_id)
                        continue

                    if rec_type == "response_item" and payload.get("type") == "function_call":
                        args_str = payload.get("arguments", "")
                        skill = _extract_skill_from_command(args_str)
                        if skill:
                            events.append(SkillEvent(
                                skill_name=skill,
                                source=ToolSource.CODEX,
                                timestamp=timestamp,
                                project=project,
                                session_id=session_id,
                            ))

                    if rec_type == "event_msg" and payload.get("type") == "agent_message":
                        msg = payload.get("message", "")
                        for ref in _extract_skill_refs(msg):
                            if ":" in ref:
                                events.append(SkillEvent(
                                    skill_name=ref,
                                    source=ToolSource.CODEX,
                                    timestamp=timestamp,
                                    project=project,
                                    session_id=session_id,
                                ))
        except Exception:
            pass
        return events
