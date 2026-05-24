from __future__ import annotations
from abc import ABC, abstractmethod
from pathlib import Path
from models import SkillEvent


class BaseParser(ABC):
    @abstractmethod
    def parse_file(self, file_path: Path, project: str) -> list[SkillEvent]:
        ...

    @abstractmethod
    def scan_sessions(self) -> list[tuple[Path, str]]:
        """返回 (文件路径, 项目名) 列表"""
        ...
