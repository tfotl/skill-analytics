from __future__ import annotations
from pathlib import Path
from parsers.base import BaseParser
from models import SkillEvent
from config import TRAE_DIR


class TraeParser(BaseParser):
    """Trae 会话数据存储在加密 SQLite 中，无法解析调用记录。
    仅扫描已安装 skills 目录用于统计。"""

    def scan_sessions(self) -> list[tuple[Path, str]]:
        # Trae 无可解析的会话日志
        return []

    def parse_file(self, file_path: Path, project: str) -> list[SkillEvent]:
        return []
