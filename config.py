from pathlib import Path

HOME = Path.home()

CLAUDE_DIR = HOME / ".claude"
CLAUDE_SESSIONS_DIR = CLAUDE_DIR / "projects"
CLAUDE_SKILLS_DIR = CLAUDE_DIR / "skills"
CLAUDE_PLUGINS_DIR = CLAUDE_DIR / "plugins" / "cache"

CURSOR_DIR = HOME / ".cursor"
CURSOR_SESSIONS_DIR = CURSOR_DIR / "projects"
CURSOR_SKILLS_DIRS = [
    d for d in CURSOR_DIR.glob("skills*")
    if d.is_dir()
]

CODEX_DIR = HOME / ".codex"
CODEX_SESSIONS_DIR = CODEX_DIR / "sessions"
CODEX_SKILLS_DIR = CODEX_DIR / "skills"

TRAE_DIR = HOME / ".trae"
TRAE_SKILLS_DIR = TRAE_DIR / "skills"
TRAE_BUILTIN_SKILLS_DIR = TRAE_DIR / "builtin_skills"

GEMINI_DIR = HOME / ".gemini"
GEMINI_SESSIONS_DIR = GEMINI_DIR / "antigravity" / "brain"
GEMINI_IDE_SESSIONS_DIR = GEMINI_DIR / "antigravity-ide" / "brain"
GEMINI_SKILLS_DIR = GEMINI_DIR / "skills"

WINDSURF_DIR = HOME / ".codeium" / "windsurf"
WINDSURF_SKILLS_DIR = WINDSURF_DIR / "skills"

AGENTS_DIR = HOME / ".agents"
AGENTS_SKILLS_DIR = AGENTS_DIR / "skills"

CACHE_DIR = Path(__file__).parent / "cache_data"
