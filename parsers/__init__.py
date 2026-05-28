from parsers.base import BaseParser


def get_all_parsers() -> list[BaseParser]:
    from parsers.claude_code import ClaudeCodeParser
    from parsers.cursor import CursorParser
    from parsers.codex import CodexParser
    from parsers.gemini import GeminiParser
    from parsers.trae import TraeParser
    from parsers.windsurf import WindsurfParser
    return [ClaudeCodeParser(), CursorParser(), CodexParser(), GeminiParser(), TraeParser(), WindsurfParser()]
