"""测试 cache.py — 缓存读写、原子写入、损坏文件处理。"""
import json
import pytest
from pathlib import Path
from models import SkillEvent, ToolSource
from cache import load_events_cache, save_events_cache, load_scan_state, save_scan_state


def test_save_and_load_events(tmp_path, monkeypatch):
    monkeypatch.setattr("cache.CACHE_DIR", tmp_path)
    events = [
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj", "s1"),
        SkillEvent("brainstorming", ToolSource.CURSOR, "2026-05-21T10:00:00Z", "proj", "s2"),
    ]
    save_events_cache(events)
    loaded = load_events_cache()
    assert len(loaded) == 2
    assert loaded[0].skill_name == "tdd"
    assert loaded[0].source == ToolSource.CLAUDE_CODE
    assert loaded[1].skill_name == "brainstorming"


def test_load_corrupted_cache(tmp_path, monkeypatch):
    monkeypatch.setattr("cache.CACHE_DIR", tmp_path)
    cache_file = tmp_path / "events.json"
    cache_file.write_text("NOT VALID JSON{{{", encoding="utf-8")
    loaded = load_events_cache()
    assert loaded == []


def test_load_missing_cache(tmp_path, monkeypatch):
    monkeypatch.setattr("cache.CACHE_DIR", tmp_path)
    loaded = load_events_cache()
    assert loaded == []


def test_load_cache_with_invalid_source(tmp_path, monkeypatch):
    monkeypatch.setattr("cache.CACHE_DIR", tmp_path)
    cache_file = tmp_path / "events.json"
    data = [
        {"skill_name": "tdd", "source": "claude_code", "timestamp": "", "project": "", "session_id": ""},
        {"skill_name": "bad", "source": "invalid_source", "timestamp": "", "project": "", "session_id": ""},
    ]
    cache_file.write_text(json.dumps(data), encoding="utf-8")
    loaded = load_events_cache()
    assert len(loaded) == 1
    assert loaded[0].skill_name == "tdd"


def test_save_and_load_scan_state(tmp_path, monkeypatch):
    monkeypatch.setattr("cache.CACHE_DIR", tmp_path)
    state = {"/path/to/file.jsonl": 1234567890.0, "/other/file.jsonl": 1234567891.0}
    save_scan_state(state)
    loaded = load_scan_state()
    assert loaded == state


def test_load_scan_state_corrupted(tmp_path, monkeypatch):
    monkeypatch.setattr("cache.CACHE_DIR", tmp_path)
    cache_file = tmp_path / "scan_state.json"
    cache_file.write_text("BROKEN", encoding="utf-8")
    assert load_scan_state() == {}
