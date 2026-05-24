from pathlib import Path

HOME = Path.home()

CLAUDE_DIR = HOME / ".claude"
CLAUDE_SESSIONS_DIR = CLAUDE_DIR / "projects"
CLAUDE_SKILLS_DIR = CLAUDE_DIR / "skills"
CLAUDE_PLUGINS_DIR = CLAUDE_DIR / "plugins" / "cache"

CURSOR_DIR = HOME / ".cursor"
CURSOR_SESSIONS_DIR = CURSOR_DIR / "projects"
CURSOR_SKILLS_DIRS = [
    CURSOR_DIR / "skills",
    CURSOR_DIR / "skills-cursor",
]

CODEX_DIR = HOME / ".codex"
CODEX_SESSIONS_DIR = CODEX_DIR / "sessions"
CODEX_SKILLS_DIR = CODEX_DIR / "skills"

CACHE_DIR = Path(__file__).parent / "cache_data"
