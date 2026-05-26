from __future__ import annotations
import re
from pathlib import Path
import orjson
from parsers.base import BaseParser
from models import SkillEvent, ToolSource
from config import CODEX_SESSIONS_DIR, CACHE_DIR

_SHELL_SKILL_PATTERNS = [
    re.compile(r"[\\/]\.codex[\\/]skills[\\/]([^\\/]+)[\\/]SKILL\.md", re.IGNORECASE),
    re.compile(r"[\\/]\.codex[\\/]plugins[\\/]cache[\\/].*?[\\/]skills[\\/]([^\\/]+)[\\/]SKILL\.md", re.IGNORECASE),
]

# 动态加载已知 skill 命名空间前缀，用于过滤 agent_message 中的误报
# 用户可在 cache_data/skill_prefixes.txt 中添加自定义前缀
_FALLBACK_PREFIXES = ("superpowers:", "gitnexus:", "rtk-", "vercel-", "context7:", "code-review:", "commit-commands:")
_SKILL_REF_PATTERN = re.compile(r"`([a-zA-Z0-9_-]+:[a-zA-Z0-9_-]+)`")


def _load_prefixes() -> tuple[str, ...]:
    custom = CACHE_DIR / "skill_prefixes.txt"
    if custom.exists():
        extra = tuple(line.strip() for line in custom.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#"))
        return _FALLBACK_PREFIXES + extra
    return _FALLBACK_PREFIXES


def _extract_skill_from_command(args_str: str) -> str | None:
    for pattern in _SHELL_SKILL_PATTERNS:
        m = pattern.search(args_str)
        if m:
            return m.group(1)
    return None


def _extract_skill_refs(text: str) -> list[str]:
    refs = _SKILL_REF_PATTERN.findall(text)
    return [r for r in refs if any(r.startswith(p) for p in _load_prefixes())]


class CodexParser(BaseParser):
    def scan_sessions(self) -> list[tuple[Path, str]]:
        if not CODEX_SESSIONS_DIR.exists():
            return []
        # 递归搜索所有 rollout-*.jsonl，兼容任意子目录层级
        results = []
        for f in CODEX_SESSIONS_DIR.rglob("rollout-*.jsonl"):
            results.append((f, f.parent.name))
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
