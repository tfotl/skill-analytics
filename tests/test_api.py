"""测试 scanner.py — 增量扫描、去重、事件合并。"""
import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock
from models import SkillEvent, ToolSource
from scanner import scan_all


def _make_parser(file_path, project, events):
    parser = MagicMock()
    parser.scan_sessions.return_value = [(file_path, project)]
    parser.parse_file.return_value = events
    return parser


def test_scan_all_force(tmp_path, monkeypatch):
    monkeypatch.setattr("cache.CACHE_DIR", tmp_path)
    f = tmp_path / "session.jsonl"
    f.write_text("{}", encoding="utf-8")
    events = [SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj", "s1")]
    parser = _make_parser(f, "proj", events)
    result = scan_all([parser], force=True)
    assert len(result) == 1
    assert result[0].skill_name == "tdd"


def test_scan_all_incremental(tmp_path, monkeypatch):
    monkeypatch.setattr("cache.CACHE_DIR", tmp_path)
    f = tmp_path / "session.jsonl"
    f.write_text("{}", encoding="utf-8")
    events = [SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj", "s1")]
    parser = _make_parser(f, "proj", events)
    # 首次扫描
    result1 = scan_all([parser], force=False)
    assert len(result1) == 1
    # 第二次扫描（无变更，应复用缓存）
    parser.parse_file.reset_mock()
    result2 = scan_all([parser], force=False)
    assert len(result2) == 1
    parser.parse_file.assert_not_called()


def test_scan_all_dedup(tmp_path, monkeypatch):
    monkeypatch.setattr("cache.CACHE_DIR", tmp_path)
    f = tmp_path / "session.jsonl"
    f.write_text("{}", encoding="utf-8")
    # force=True 模式不去重，非 force 模式合并时去重
    events = [
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj", "s1"),
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj", "s1"),
    ]
    parser = _make_parser(f, "proj", events)
    result = scan_all([parser], force=True)
    # force 模式直接返回解析结果，包含重复
    assert len(result) == 2
    # 非_force_模式合并缓存时会去重
    result2 = scan_all([parser], force=False)
    assert len(result2) == 1


def test_scan_all_no_parsers(tmp_path, monkeypatch):
    monkeypatch.setattr("cache.CACHE_DIR", tmp_path)
    result = scan_all([], force=True)
    assert result == []
