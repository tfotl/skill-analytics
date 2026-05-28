from __future__ import annotations
from pathlib import Path
from parsers.base import BaseParser
from models import SkillEvent


class WindsurfParser(BaseParser):
    """Windsurf 会话日志不可用，仅扫描已安装 skills 目录。"""

    def scan_sessions(self) -> list[tuple[Path, str]]:
        return []

    def parse_file(self, file_path: Path, project: str) -> list[SkillEvent]:
        return []
