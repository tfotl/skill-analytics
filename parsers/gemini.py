from __future__ import annotations
import re
from pathlib import Path
from datetime import datetime, timezone
import orjson
from parsers.base import BaseParser
from models import SkillEvent, ToolSource
from config import GEMINI_SESSIONS_DIR, GEMINI_IDE_SESSIONS_DIR


# Gemini CLI 工具名映射为 skill 名称（Gemini 无独立 skill 系统）
_TOOL_MAP = {
    "search_web": "web-search",
    "grep_search": "code-search",
    "run_command": "shell",
}

# 匹配 view_file 中读取 SKILL.md 的路径
_SKILL_PATH_PATTERN = re.compile(
    r"[\\/]\.gemini[\\/]skills[\\/]([^\\/]+)[\\/]"
)
_SKILL_AGENTS_PATTERN = re.compile(
    r"[\\/]\.agents[\\/]skills[\\/]([^\\/]+)[\\/]"
)


def _extract_skill_from_path(path: str) -> str | None:
    for pattern in (_SKILL_PATH_PATTERN, _SKILL_AGENTS_PATTERN):
        m = pattern.search(path)
        if m:
            return m.group(1)
    return None


class GeminiParser(BaseParser):
    def scan_sessions(self) -> list[tuple[Path, str]]:
        results = []
        for sessions_dir in (GEMINI_SESSIONS_DIR, GEMINI_IDE_SESSIONS_DIR):
            if not sessions_dir.exists():
                continue
            for conv_dir in sessions_dir.iterdir():
                if not conv_dir.is_dir():
                    continue
                # CLI transcript
                transcript = conv_dir / ".system_generated" / "logs" / "transcript.jsonl"
                if transcript.exists():
                    results.append((transcript, conv_dir.name))
                # IDE overview
                overview = conv_dir / ".system_generated" / "logs" / "overview.txt"
                if overview.exists():
                    results.append((overview, conv_dir.name))
        return results

    def parse_file(self, file_path: Path, project: str) -> list[SkillEvent]:
        events = []
        try:
            fallback_ts = ""
            try:
                mtime = file_path.stat().st_mtime
                fallback_ts = datetime.fromtimestamp(mtime, tz=timezone.utc).isoformat()
            except OSError:
                pass

            with open(file_path, "rb") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        record = orjson.loads(line)
                    except Exception:
                        continue

                    tool_calls = record.get("tool_calls", [])
                    if not tool_calls:
                        continue

                    ts = record.get("created_at", fallback_ts)

                    for tc in tool_calls:
                        name = tc.get("name", "")
                        args = tc.get("args", {})

                        # 检查是否读取了 SKILL.md
                        if name in ("view_file", "read_file"):
                            path_val = ""
                            for v in args.values():
                                if isinstance(v, str) and "SKILL.md" in v:
                                    path_val = v
                                    break
                            if path_val:
                                skill = _extract_skill_from_path(path_val)
                                if skill:
                                    events.append(SkillEvent(
                                        skill_name=skill,
                                        source=ToolSource.GEMINI,
                                        timestamp=ts,
                                        project=project,
                                        session_id=file_path.stem,
                                    ))
                                    continue

                        # 映射内置工具为 skill 名称
                        mapped = _TOOL_MAP.get(name)
                        if mapped:
                            events.append(SkillEvent(
                                skill_name=mapped,
                                source=ToolSource.GEMINI,
                                timestamp=ts,
                                project=project,
                                session_id=file_path.stem,
                            ))
        except Exception:
            pass
        return events
