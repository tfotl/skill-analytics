from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum


class ToolSource(str, Enum):
    CLAUDE_CODE = "claude_code"
    CURSOR = "cursor"
    CODEX = "codex"
    TRAE = "trae"
    GEMINI = "gemini"
    WINDSURF = "windsurf"


@dataclass
class SkillEvent:
    skill_name: str
    source: ToolSource
    timestamp: str
    project: str
    session_id: str


@dataclass
class SkillStats:
    name: str
    total_calls: int = 0
    first_used: str = ""
    last_used: str = ""
    sources: dict[ToolSource, int] = field(default_factory=dict)
    projects: dict[str, int] = field(default_factory=dict)

    @property
    def used(self) -> bool:
        return self.total_calls > 0


@dataclass
class InstalledSkill:
    name: str
    source: ToolSource
    path: str


@dataclass
class OverviewData:
    total_events: int = 0
    unique_skills_used: int = 0
    unique_skills_installed: int = 0
    unused_skills_count: int = 0
    total_projects: int = 0
