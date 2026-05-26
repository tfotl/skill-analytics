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
    # 时间戳应使用文件修改时间作为回退，非空
    assert all(e.timestamp != "" for e in events)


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


def test_gemini_parse_file():
    from parsers.gemini import GeminiParser

    parser = GeminiParser()
    # Gemini 使用标准 transcript.jsonl 格式
    content = (
        '{"step_index":1,"source":"USER_EXPLICIT","type":"USER_INPUT","content":"hello"}\n'
        '{"step_index":2,"source":"MODEL","type":"PLANNER_RESPONSE","created_at":"2026-05-20T10:00:00Z","tool_calls":[{"name":"search_web","args":{"query":"test"}}]}\n'
        '{"step_index":3,"source":"MODEL","type":"PLANNER_RESPONSE","created_at":"2026-05-20T10:01:00Z","tool_calls":[{"name":"view_file","args":{"path":"C:\\\\Users\\\\test\\\\.gemini\\\\skills\\\\brainstorming\\\\SKILL.md"}}]}\n'
    )
    fixture = FIXTURES / "gemini_session.jsonl"
    fixture.write_text(content, encoding="utf-8")
    events = parser.parse_file(fixture, "gemini-project")

    # search_web -> web-search, view_file SKILL.md -> brainstorming
    assert len(events) == 2
    names = [e.skill_name for e in events]
    assert "web-search" in names
    assert "brainstorming" in names
    assert all(e.source == ToolSource.GEMINI for e in events)
