from pathlib import Path
from models import ToolSource

FIXTURES = Path(__file__).parent / "fixtures"


def test_claude_code_parse_file():
    from parsers.claude_code import ClaudeCodeParser

    parser = ClaudeCodeParser()
    fixture = FIXTURES / "claude_code_session.jsonl"
    events = parser.parse_file(fixture, "test-project")

    assert len(events) == 2
    assert events[0].skill_name == "superpowers:brainstorming"
    assert events[0].source == ToolSource.CLAUDE_CODE
    assert events[0].project == "test-project"
    assert events[1].skill_name == "superpowers:writing-plans"
    assert events[0].timestamp == "2026-05-20T10:00:10.000Z"


def test_cursor_parse_file():
    from parsers.cursor import CursorParser

    parser = CursorParser()
    fixture = FIXTURES / "cursor_session.jsonl"
    events = parser.parse_file(fixture, "cursor-project")

    assert len(events) == 3
    assert events[0].skill_name == "brainstorming"
    assert events[0].source == ToolSource.CURSOR
    assert events[1].skill_name == "gitnexus-guide"
    assert events[2].skill_name == "gstack"


def test_codex_parse_file():
    from parsers.codex import CodexParser

    parser = CodexParser()
    fixture = FIXTURES / "codex_session.jsonl"
    events = parser.parse_file(fixture, "05")

    # shell_command 读取 SKILL.md: brainstorming, design-patterns
    # agent_message 引用: superpowers:writing-plans
    assert len(events) == 3
    names = [e.skill_name for e in events]
    assert "brainstorming" in names
    assert "design-patterns" in names
    assert "superpowers:writing-plans" in names
    assert all(e.source == ToolSource.CODEX for e in events)
