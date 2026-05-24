from __future__ import annotations
from pathlib import Path
import orjson
from parsers.base import BaseParser
from models import SkillEvent, ToolSource
from config import CLAUDE_SESSIONS_DIR


class ClaudeCodeParser(BaseParser):
    def scan_sessions(self) -> list[tuple[Path, str]]:
        if not CLAUDE_SESSIONS_DIR.exists():
            return []
        results = []
        for project_dir in CLAUDE_SESSIONS_DIR.iterdir():
            if not project_dir.is_dir():
                continue
            project = project_dir.name
            for f in project_dir.glob("*.jsonl"):
                if f.name == "history.jsonl":
                    continue
                results.append((f, project))
            for sub in project_dir.rglob("subagents/*.jsonl"):
                results.append((sub, project))
        return results

    def parse_file(self, file_path: Path, project: str) -> list[SkillEvent]:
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
                    if record.get("type") != "assistant":
                        continue
                    content = record.get("message", {}).get("content", [])
                    if not isinstance(content, list):
                        continue
                    for block in content:
                        if (
                            block.get("type") == "tool_use"
                            and block.get("name") == "Skill"
                            and "input" in block
                            and "skill" in block["input"]
                        ):
                            events.append(SkillEvent(
                                skill_name=block["input"]["skill"],
                                source=ToolSource.CLAUDE_CODE,
                                timestamp=record.get("timestamp", ""),
                                project=project,
                                session_id=record.get("sessionId", ""),
                            ))
        except Exception:
            pass
        return events
