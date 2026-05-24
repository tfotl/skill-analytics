# Skill Analytics 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建 Web 仪表盘，自动解析 Claude Code/Cursor/Codex 的本地会话日志，统计 skill 使用情况，帮助判断哪些 skill 真正需要。

**Architecture:** FastAPI 后端解析 JSONL 日志，提取 skill 调用事件并聚合统计。前端使用 HTML + Chart.js 展示仪表盘。单进程架构，缓存解析结果避免重复扫描。

**Tech Stack:** Python 3.12+, FastAPI, uvicorn, orjson, Chart.js

---

## 文件结构

```
c:/Tools/Skill-Analytics/
├── main.py                     # FastAPI 入口 + 路由
├── config.py                   # 路径常量配置
├── models.py                   # 数据模型 (dataclass)
├── cache.py                    # JSON 缓存管理
├── scanner.py                  # JSONL 文件发现与增量扫描
├── parsers/
│   ├── __init__.py             # 解析器注册
│   ├── base.py                 # 解析器基类
│   ├── claude_code.py          # Claude Code JSONL 解析
│   ├── cursor.py               # Cursor JSONL 解析
│   └── codex.py                # Codex JSONL 解析
├── analyzer.py                 # 数据聚合分析
├── static/
│   ├── index.html              # 仪表盘页面
│   ├── style.css               # 样式
│   └── app.js                  # 前端逻辑 + Chart.js 图表
├── requirements.txt
├── tests/
│   ├── test_models.py
│   ├── test_parsers.py
│   ├── test_analyzer.py
│   └── fixtures/               # 测试用 JSONL 文件
│       ├── claude_code_session.jsonl
│       ├── cursor_session.jsonl
│       └── codex_session.jsonl
├── cache_data/                 # 运行时缓存 (gitignored)
└── docs/
```

---

### Task 1: 项目基础设施

**Files:**
- Create: `requirements.txt`
- Create: `config.py`
- Create: `models.py`
- Create: `cache.py`

- [ ] **Step 1: 创建 requirements.txt**

```txt
fastapi>=0.115.0
uvicorn>=0.34.0
orjson>=3.10.0
```

- [ ] **Step 2: 创建 config.py — 路径常量**

```python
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
```

- [ ] **Step 3: 创建 models.py — 数据模型**

```python
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum


class ToolSource(str, Enum):
    CLAUDE_CODE = "claude_code"
    CURSOR = "cursor"
    CODEX = "codex"


@dataclass
class SkillEvent:
    skill_name: str
    source: ToolSource
    timestamp: str
    project: str
    session_id: str


@dataclass
class SkillStats:
    name: str
    total_calls: int = 0
    first_used: str = ""
    last_used: str = ""
    sources: dict[ToolSource, int] = field(default_factory=dict)
    projects: dict[str, int] = field(default_factory=dict)

    @property
    def used(self) -> bool:
        return self.total_calls > 0


@dataclass
class InstalledSkill:
    name: str
    source: ToolSource
    path: str


@dataclass
class OverviewData:
    total_events: int = 0
    unique_skills_used: int = 0
    unique_skills_installed: int = 0
    unused_skills_count: int = 0
    total_projects: int = 0
```

- [ ] **Step 4: 创建 cache.py — 缓存管理**

```python
import json
from pathlib import Path
from models import SkillEvent
from config import CACHE_DIR


def _cache_path(name: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{name}.json"


def load_events_cache() -> list[SkillEvent]:
    path = _cache_path("events")
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [
            SkillEvent(
                skill_name=e["skill_name"],
                source=e["source"],
                timestamp=e["timestamp"],
                project=e["project"],
                session_id=e["session_id"],
            )
            for e in json.load(f)
        ]


def save_events_cache(events: list[SkillEvent]) -> None:
    path = _cache_path("events")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(
            [
                {
                    "skill_name": e.skill_name,
                    "source": e.source.value,
                    "timestamp": e.timestamp,
                    "project": e.project,
                    "session_id": e.session_id,
                }
                for e in events
            ],
            f,
            ensure_ascii=False,
            indent=2,
        )


def load_scan_state() -> dict[str, float]:
    path = _cache_path("scan_state")
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_scan_state(state: dict[str, float]) -> None:
    path = _cache_path("scan_state")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f)
```

- [ ] **Step 5: 安装依赖并验证**

Run: `pip install -r requirements.txt`
Expected: 依赖安装成功

---

### Task 2: Claude Code 解析器

**Files:**
- Create: `parsers/__init__.py`
- Create: `parsers/base.py`
- Create: `parsers/claude_code.py`
- Create: `scanner.py`
- Create: `tests/fixtures/claude_code_session.jsonl`
- Create: `tests/test_parsers.py`

- [ ] **Step 1: 创建测试 fixture — Claude Code JSONL**

创建 `tests/fixtures/claude_code_session.jsonl`，包含模拟的 skill 调用记录：

```jsonl
{"type":"queue-operation","operation":"enqueue","timestamp":"2026-05-20T10:00:00.000Z","sessionId":"test-session-001"}
{"type":"user","uuid":"u1","parentUuid":"null","message":{"role":"user","content":[{"type":"text","text":"帮我写一个功能"}]},"timestamp":"2026-05-20T10:00:05.000Z","sessionId":"test-session-001","cwd":"c:\\test-project"}
{"type":"assistant","uuid":"a1","parentUuid":"u1","isSidechain":false,"message":{"id":"msg_1","type":"message","role":"assistant","model":"glm-5.1","content":[{"type":"tool_use","id":"call_1","name":"Skill","input":{"skill":"superpowers:brainstorming"}}],"stop_reason":"tool_use"},"timestamp":"2026-05-20T10:00:10.000Z","sessionId":"test-session-001","cwd":"c:\\test-project"}
{"type":"assistant","uuid":"a2","parentUuid":"a1","isSidechain":false,"message":{"id":"msg_2","type":"message","role":"assistant","model":"glm-5.1","content":[{"type":"tool_use","id":"call_2","name":"Skill","input":{"skill":"superpowers:writing-plans"}}],"stop_reason":"tool_use"},"timestamp":"2026-05-20T10:01:00.000Z","sessionId":"test-session-001","cwd":"c:\\test-project"}
{"type":"assistant","uuid":"a3","parentUuid":"a2","isSidechain":false,"message":{"id":"msg_3","type":"message","role":"assistant","model":"glm-5.1","content":[{"type":"text","text":"好的，我来执行计划"}],"stop_reason":"end_turn"},"timestamp":"2026-05-20T10:02:00.000Z","sessionId":"test-session-001","cwd":"c:\\test-project"}
```

- [ ] **Step 2: 创建 parsers/base.py — 解析器基类**

```python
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
```

- [ ] **Step 3: 创建 parsers/__init__.py — 解析器注册**

```python
from parsers.base import BaseParser


def get_all_parsers() -> list[BaseParser]:
    from parsers.claude_code import ClaudeCodeParser
    from parsers.cursor import CursorParser
    from parsers.codex import CodexParser
    return [ClaudeCodeParser(), CursorParser(), CodexParser()]
```

- [ ] **Step 4: 创建 parsers/claude_code.py**

```python
from __future__ import annotations
from pathlib import Path
import orjson
from parsers.base import BaseParser
from models import SkillEvent, ToolSource
from config import CLAUDE_SESSIONS_DIR


class ClaudeCodeParser(BaseParser):
    def scan_sessions(self) -> list[tuple[Path, str]]:
        if not CLAUDE_SESSIONS_DIR.exists():
            return []
        results = []
        for project_dir in CLAUDE_SESSIONS_DIR.iterdir():
            if not project_dir.is_dir():
                continue
            project = project_dir.name
            for f in project_dir.glob("*.jsonl"):
                if f.name == "history.jsonl":
                    continue
                results.append((f, project))
            # subagents
            for sub in project_dir.rglob("subagents/*.jsonl"):
                results.append((sub, project))
        return results

    def parse_file(self, file_path: Path, project: str) -> list[SkillEvent]:
        events = []
        try:
            with open(file_path, "rb") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        record = orjson.loads(line)
                    except Exception:
                        continue
                    if record.get("type") != "assistant":
                        continue
                    content = record.get("message", {}).get("content", [])
                    if not isinstance(content, list):
                        continue
                    for block in content:
                        if (
                            block.get("type") == "tool_use"
                            and block.get("name") == "Skill"
                            and "input" in block
                            and "skill" in block["input"]
                        ):
                            events.append(SkillEvent(
                                skill_name=block["input"]["skill"],
                                source=ToolSource.CLAUDE_CODE,
                                timestamp=record.get("timestamp", ""),
                                project=project,
                                session_id=record.get("sessionId", ""),
                            ))
        except Exception:
            pass
        return events
```

- [ ] **Step 5: 创建 scanner.py**

```python
from pathlib import Path
from parsers.base import BaseParser
from models import SkillEvent
from cache import load_events_cache, save_events_cache, load_scan_state, save_scan_state


def scan_all(parsers: list[BaseParser], force: bool = False) -> list[SkillEvent]:
    if force:
        events = []
        scan_state = {}
    else:
        events = load_events_cache()
        scan_state = load_scan_state()

    for parser in parsers:
        for file_path, project in parser.scan_sessions():
            mtime = file_path.stat().st_mtime
            key = str(file_path)
            if not force and scan_state.get(key) == mtime:
                continue
            file_events = parser.parse_file(file_path, project)
            if file_events:
                events.extend(file_events)
            scan_state[key] = mtime

    save_events_cache(events)
    save_scan_state(scan_state)
    return events
```

- [ ] **Step 6: 创建 tests/test_parsers.py — Claude Code 解析测试**

```python
from pathlib import Path
from parsers.claude_code import ClaudeCodeParser
from models import ToolSource

FIXTURES = Path(__file__).parent / "fixtures"


def test_claude_code_parse_file():
    parser = ClaudeCodeParser()
    fixture = FIXTURES / "claude_code_session.jsonl"
    events = parser.parse_file(fixture, "test-project")

    assert len(events) == 2
    assert events[0].skill_name == "superpowers:brainstorming"
    assert events[0].source == ToolSource.CLAUDE_CODE
    assert events[0].project == "test-project"
    assert events[1].skill_name == "superpowers:writing-plans"
    assert events[0].timestamp == "2026-05-20T10:00:10.000Z"
```

- [ ] **Step 7: 运行测试**

Run: `cd c:/Tools/Skill-Analytics && python -m pytest tests/test_parsers.py::test_claude_code_parse_file -v`
Expected: PASSED

---

### Task 3: Cursor 解析器

**Files:**
- Create: `parsers/cursor.py`
- Create: `tests/fixtures/cursor_session.jsonl`
- Modify: `tests/test_parsers.py`

**Cursor 格式说明：** Cursor 没有 `Skill` 工具。Skill 通过 `ReadFile` 读取 `SKILL.md` 文件。需从路径中匹配 skill 目录模式：
- `.codex/skills/{name}/SKILL.md`
- `.claude/skills/{name}/...SKILL.md`
- `.cursor/skills/{name}/SKILL.md`
- `.cursor/skills-cursor/{name}/SKILL.md`
- `.claude/plugins/cache/**/skills/{name}/SKILL.md`

- [ ] **Step 1: 创建测试 fixture — Cursor JSONL**

创建 `tests/fixtures/cursor_session.jsonl`：

```jsonl
{"role":"user","message":{"content":[{"type":"text","text":"<timestamp>Monday, May 20, 2026, 6:00 PM (UTC+8)</timestamp>\n<user_query>\n帮我重构代码\n</query>"}]}}
{"role":"assistant","message":{"content":[{"type":"text","text":"我来先加载 skill"},{"type":"tool_use","name":"ReadFile","input":{"path":"C:\\Users\\shike\\.codex\\skills\\brainstorming\\SKILL.md"}},{"type":"tool_use","name":"ReadFile","input":{"path":"C:\\Users\\shike\\.cursor\\skills-cursor\\gitnexus-guide\\SKILL.md"}}]}}
{"role":"assistant","message":{"content":[{"type":"text","text":"分析完成"},{"type":"tool_use","name":"ReadFile","input":{"path":"C:\\Users\\shike\\.claude\\skills\\gstack\\careful\\SKILL.md"}}]}}
{"role":"assistant","message":{"content":[{"type":"text","text":"读取普通文件"},{"type":"tool_use","name":"ReadFile","input":{"path":"C:\\Work Projects\\myapp\\src\\main.py"}}]}}
```

- [ ] **Step 2: 创建 parsers/cursor.py**

```python
from __future__ import annotations
import re
from pathlib import Path
import orjson
from parsers.base import BaseParser
from models import SkillEvent, ToolSource
from config import CURSOR_SESSIONS_DIR

# 匹配各种 skill 目录下的 SKILL.md 路径
_SKILL_PATH_PATTERNS = [
    re.compile(r"[\\/]\.codex[\\/]skills[\\/]([^\\/]+)[\\/]"),
    re.compile(r"[\\/]\.claude[\\/]skills[\\/]([^\\/]+)[\\/]"),
    re.compile(r"[\\/]\.cursor[\\/]skills[\\/]([^\\/]+)[\\/]"),
    re.compile(r"[\\/]\.cursor[\\/]skills-cursor[\\/]([^\\/]+)[\\/]"),
    re.compile(r"[\\/]\.claude[\\/]plugins[\\/]cache[\\/].*?[\\/]skills[\\/]([^\\/]+)[\\/]"),
    re.compile(r"[\\/]\.cursor[\\/]plugins[\\/]cache[\\/].*?[\\/]skills[\\/]([^\\/]+)[\\/]"),
]


def _extract_skill_from_path(path: str) -> str | None:
    for pattern in _SKILL_PATH_PATTERNS:
        m = pattern.search(path)
        if m:
            return m.group(1)
    return None


class CursorParser(BaseParser):
    def scan_sessions(self) -> list[tuple[Path, str]]:
        if not CURSOR_SESSIONS_DIR.exists():
            return []
        results = []
        for project_dir in CURSOR_SESSIONS_DIR.iterdir():
            if not project_dir.is_dir():
                continue
            project = project_dir.name
            transcripts = project_dir / "agent-transcripts"
            if not transcripts.exists():
                continue
            for session_dir in transcripts.iterdir():
                if not session_dir.is_dir():
                    continue
                main_file = session_dir / f"{session_dir.name}.jsonl"
                if main_file.exists():
                    results.append((main_file, project))
                for sub in session_dir.glob("subagents/*.jsonl"):
                    results.append((sub, project))
        return results

    def parse_file(self, file_path: Path, project: str) -> list[SkillEvent]:
        events = []
        try:
            with open(file_path, "rb") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        record = orjson.loads(line)
                    except Exception:
                        continue
                    if record.get("role") != "assistant":
                        continue
                    content = record.get("message", {}).get("content", [])
                    if not isinstance(content, list):
                        continue
                    for block in content:
                        if block.get("type") != "tool_use":
                            continue
                        name = block.get("name", "")
                        input_data = block.get("input", {})
                        # ReadFile 包含 SKILL.md 路径
                        if name == "ReadFile" and isinstance(input_data, dict):
                            path = input_data.get("path", "")
                            skill = _extract_skill_from_path(path)
                            if skill:
                                events.append(SkillEvent(
                                    skill_name=skill,
                                    source=ToolSource.CURSOR,
                                    timestamp="",
                                    project=project,
                                    session_id=file_path.stem,
                                ))
        except Exception:
            pass
        return events
```

- [ ] **Step 3: 添加 Cursor 解析测试到 tests/test_parsers.py**

```python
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
```

- [ ] **Step 4: 运行测试**

Run: `cd c:/Tools/Skill-Analytics && python -m pytest tests/test_parsers.py::test_cursor_parse_file -v`
Expected: PASSED

---

### Task 4: Codex 解析器

**Files:**
- Create: `parsers/codex.py`
- Create: `tests/fixtures/codex_session.jsonl`
- Modify: `tests/test_parsers.py`

**Codex 格式说明：** Codex 只有 `shell_command` 一种工具调用。Skill 通过 shell 命令读取 `SKILL.md` 文件。需从 `arguments` 字符串中的命令匹配 skill 路径。同时从 `agent_message` 中提取 skill 名称引用。

- [ ] **Step 1: 创建测试 fixture — Codex JSONL**

创建 `tests/fixtures/codex_session.jsonl`：

```jsonl
{"timestamp":"2026-05-20T10:00:00.000Z","type":"session_meta","payload":{"id":"test-codex-001","cwd":"c:\\Work Projects\\test","cli_version":"0.133.0"}}
{"timestamp":"2026-05-20T10:00:05.000Z","type":"event_msg","payload":{"type":"user_message","message":"帮我重构代码"}}
{"timestamp":"2026-05-20T10:00:10.000Z","type":"response_item","payload":{"type":"function_call","name":"shell_command","arguments":"{\"command\":\"Get-Content -LiteralPath \\\"C:/Users/shike/.codex/skills/brainstorming/SKILL.md\\\" -Encoding UTF8\",\"workdir\":\"c:/Work Projects/test\",\"timeout_ms\":10000}","call_id":"call_001"}}
{"timestamp":"2026-05-20T10:00:15.000Z","type":"event_msg","payload":{"type":"agent_message","message":"我正在使用 superpowers:writing-plans 来规划","phase":"commentary"}}
{"timestamp":"2026-05-20T10:00:20.000Z","type":"response_item","payload":{"type":"function_call","name":"shell_command","arguments":"{\"command\":\"cat \\\"/home/user/.codex/skills/design-patterns/SKILL.md\\\"\",\"workdir\":\"c:/Work Projects/test\",\"timeout_ms\":10000}","call_id":"call_002"}}
{"timestamp":"2026-05-20T10:00:25.000Z","type":"response_item","payload":{"type":"function_call","name":"shell_command","arguments":"{\"command\":\"npm install express\",\"workdir\":\"c:/Work Projects/test\",\"timeout_ms\":60000}","call_id":"call_003"}}
```

- [ ] **Step 2: 创建 parsers/codex.py**

```python
from __future__ import annotations
import re
from pathlib import Path
import orjson
from parsers.base import BaseParser
from models import SkillEvent, ToolSource
from config import CODEX_SESSIONS_DIR

_SHELL_SKILL_PATTERNS = [
    re.compile(r"[\\/]\.codex[\\/]skills[\\/]([^\\/]+)[\\/]SKILL\.md", re.IGNORECASE),
    re.compile(r"[\\/]\.codex[\\/]plugins[\\/]cache[\\/].*?[\\/]skills[\\/]([^\\/]+)[\\/]SKILL\.md", re.IGNORECASE),
]

# 匹配 agent_message 中的 skill 引用，如 "superpowers:writing-plans"
_SKILL_REF_PATTERN = re.compile(r"`([a-zA-Z0-9_-]+(?::[a-zA-Z0-9_-]+)?)`")


def _extract_skill_from_command(args_str: str) -> str | None:
    for pattern in _SHELL_SKILL_PATTERNS:
        m = pattern.search(args_str)
        if m:
            return m.group(1)
    return None


def _extract_skill_refs(text: str) -> list[str]:
    return _SKILL_REF_PATTERN.findall(text)


class CodexParser(BaseParser):
    def scan_sessions(self) -> list[tuple[Path, str]]:
        if not CODEX_SESSIONS_DIR.exists():
            return []
        results = []
        for year_dir in CODEX_SESSIONS_DIR.iterdir():
            if not year_dir.is_dir():
                continue
            for month_dir in year_dir.iterdir():
                if not month_dir.is_dir():
                    continue
                for f in month_dir.glob("rollout-*.jsonl"):
                    results.append((f, month_dir.name))
        return results

    def parse_file(self, file_path: Path, project: str) -> list[SkillEvent]:
        events = []
        session_id = ""
        try:
            with open(file_path, "rb") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        record = orjson.loads(line)
                    except Exception:
                        continue

                    rec_type = record.get("type")
                    payload = record.get("payload", {})
                    timestamp = record.get("timestamp", "")

                    # 提取 session_id
                    if rec_type == "session_meta":
                        session_id = payload.get("id", session_id)
                        continue

                    if rec_type == "response_item" and payload.get("type") == "function_call":
                        args_str = payload.get("arguments", "")
                        skill = _extract_skill_from_command(args_str)
                        if skill:
                            events.append(SkillEvent(
                                skill_name=skill,
                                source=ToolSource.CODEX,
                                timestamp=timestamp,
                                project=project,
                                session_id=session_id,
                            ))

                    # agent_message 中的 skill 引用作为补充
                    if rec_type == "event_msg" and payload.get("type") == "agent_message":
                        msg = payload.get("message", "")
                        for ref in _extract_skill_refs(msg):
                            # 只记录包含冒号的（如 superpowers:writing-plans）
                            if ":" in ref:
                                events.append(SkillEvent(
                                    skill_name=ref,
                                    source=ToolSource.CODEX,
                                    timestamp=timestamp,
                                    project=project,
                                    session_id=session_id,
                                ))
        except Exception:
            pass
        return events
```

- [ ] **Step 3: 添加 Codex 解析测试到 tests/test_parsers.py**

```python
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
```

- [ ] **Step 4: 运行全部解析器测试**

Run: `cd c:/Tools/Skill-Analytics && python -m pytest tests/test_parsers.py -v`
Expected: 3 passed

---

### Task 5: 分析器

**Files:**
- Create: `analyzer.py`
- Create: `tests/test_analyzer.py`

- [ ] **Step 1: 创建 analyzer.py — 数据聚合**

```python
from __future__ import annotations
from pathlib import Path
from collections import defaultdict
from models import (
    SkillEvent, SkillStats, InstalledSkill,
    ToolSource, OverviewData,
)
from config import (
    CLAUDE_SKILLS_DIR, CLAUDE_PLUGINS_DIR,
    CURSOR_SKILLS_DIRS, CODEX_SKILLS_DIR,
)


def compute_stats(events: list[SkillEvent]) -> dict[str, SkillStats]:
    stats: dict[str, SkillStats] = {}
    for e in events:
        if e.skill_name not in stats:
            stats[e.skill_name] = SkillStats(name=e.skill_name)
        s = stats[e.skill_name]
        s.total_calls += 1
        s.sources[e.source] = s.sources.get(e.source, 0) + 1
        s.projects[e.project] = s.projects.get(e.project, 0) + 1
        if not s.first_used or e.timestamp < s.first_used:
            s.first_used = e.timestamp
        if not s.last_used or e.timestamp > s.last_used:
            s.last_used = e.timestamp
    return stats


def compute_timeline(events: list[SkillEvent]) -> dict[str, int]:
    daily: dict[str, int] = defaultdict(int)
    for e in events:
        if e.timestamp:
            day = e.timestamp[:10]
            daily[day] += 1
    return dict(sorted(daily.items()))


def compute_project_stats(events: list[SkillEvent]) -> dict[str, int]:
    projects: dict[str, int] = defaultdict(int)
    for e in events:
        projects[e.project] += 1
    return dict(sorted(projects.items(), key=lambda x: -x[1]))


def get_installed_skills() -> list[InstalledSkill]:
    skills = []

    # Claude Code skills
    if CLAUDE_SKILLS_DIR.exists():
        for d in CLAUDE_SKILLS_DIR.iterdir():
            if d.is_dir():
                skills.append(InstalledSkill(
                    name=d.name, source=ToolSource.CLAUDE_CODE, path=str(d)
                ))
    # Claude Code plugins 子 skills
    if CLAUDE_PLUGINS_DIR.exists():
        for plugin_dir in CLAUDE_PLUGINS_DIR.rglob("*/skills/*"):
            if plugin_dir.is_dir():
                skills.append(InstalledSkill(
                    name=plugin_dir.name, source=ToolSource.CLAUDE_CODE, path=str(plugin_dir)
                ))

    # Cursor skills
    for skills_dir in CURSOR_SKILLS_DIRS:
        if skills_dir.exists():
            for d in skills_dir.iterdir():
                if d.is_dir():
                    skills.append(InstalledSkill(
                        name=d.name, source=ToolSource.CURSOR, path=str(d)
                    ))

    # Codex skills
    if CODEX_SKILLS_DIR.exists():
        for d in CODEX_SKILLS_DIR.iterdir():
            if d.is_dir():
                skills.append(InstalledSkill(
                    name=d.name, source=ToolSource.CODEX, path=str(d)
                ))

    return skills


def compute_overview(events: list[SkillEvent], stats: dict[str, SkillStats]) -> OverviewData:
    installed = get_installed_skills()
    installed_names = {s.name for s in installed}
    used_names = set(stats.keys())

    projects = {e.project for e in events}

    return OverviewData(
        total_events=len(events),
        unique_skills_used=len(used_names),
        unique_skills_installed=len(installed_names),
        unused_skills_count=len(installed_names - used_names),
        total_projects=len(projects),
    )
```

- [ ] **Step 2: 创建 tests/test_analyzer.py**

```python
from analyzer import compute_stats, compute_timeline, compute_overview
from models import SkillEvent, ToolSource, SkillStats


def _make_events():
    return [
        SkillEvent("brainstorming", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00.000Z", "proj-a", "s1"),
        SkillEvent("brainstorming", ToolSource.CURSOR, "2026-05-21T10:00:00.000Z", "proj-b", "s2"),
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-22T10:00:00.000Z", "proj-a", "s3"),
    ]


def test_compute_stats():
    events = _make_events()
    stats = compute_stats(events)

    assert "brainstorming" in stats
    assert stats["brainstorming"].total_calls == 2
    assert stats["brainstorming"].sources[ToolSource.CLAUDE_CODE] == 1
    assert stats["brainstorming"].sources[ToolSource.CURSOR] == 1
    assert stats["brainstorming"].first_used == "2026-05-20T10:00:00.000Z"
    assert stats["brainstorming"].last_used == "2026-05-21T10:00:00.000Z"
    assert stats["tdd"].total_calls == 1
    assert stats["tdd"].used is True


def test_compute_timeline():
    events = _make_events()
    timeline = compute_timeline(events)
    assert timeline == {
        "2026-05-20": 1,
        "2026-05-21": 1,
        "2026-05-22": 1,
    }


def test_compute_overview():
    events = _make_events()
    stats = compute_stats(events)
    overview = compute_overview(events, stats)
    assert overview.total_events == 3
    assert overview.unique_skills_used == 2
```

- [ ] **Step 3: 运行测试**

Run: `cd c:/Tools/Skill-Analytics && python -m pytest tests/test_analyzer.py -v`
Expected: 3 passed

---

### Task 6: FastAPI 后端

**Files:**
- Create: `main.py`

- [ ] **Step 1: 创建 main.py — API 路由 + 静态文件**

```python
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from parsers import get_all_parsers
from scanner import scan_all
from analyzer import (
    compute_stats, compute_timeline,
    compute_project_stats, compute_overview,
    get_installed_skills,
)
from cache import load_events_cache

app = FastAPI(title="Skill Analytics")


def _get_events(force: bool = False) -> list:
    from models import SkillEvent
    if force:
        parsers = get_all_parsers()
        return scan_all(parsers, force=True)
    events = load_events_cache()
    if events:
        return events
    parsers = get_all_parsers()
    return scan_all(parsers)


@app.get("/api/overview")
def api_overview():
    events = _get_events()
    stats = compute_stats(events)
    return compute_overview(events, stats)


@app.get("/api/skills")
def api_skills():
    events = _get_events()
    stats = compute_stats(events)
    installed = get_installed_skills()
    installed_names = {s.name for s in installed}
    all_names = set(stats.keys()) | installed_names

    result = []
    for name in sorted(all_names):
        s = stats.get(name, None)
        if s:
            result.append({
                "name": s.name,
                "total_calls": s.total_calls,
                "first_used": s.first_used,
                "last_used": s.last_used,
                "sources": {k.value: v for k, v in s.sources.items()},
                "projects": s.projects,
                "installed": True,
            })
        else:
            result.append({
                "name": name,
                "total_calls": 0,
                "first_used": "",
                "last_used": "",
                "sources": {},
                "projects": {},
                "installed": True,
            })
    return result


@app.get("/api/timeline")
def api_timeline():
    events = _get_events()
    return compute_timeline(events)


@app.get("/api/projects")
def api_projects():
    events = _get_events()
    return compute_project_stats(events)


@app.get("/api/refresh")
def api_refresh():
    events = _get_events(force=True)
    stats = compute_stats(events)
    return compute_overview(events, stats)


@app.get("/")
def index():
    return FileResponse("static/index.html")


app.mount("/static", StaticFiles(directory="static"), name="static")
```

- [ ] **Step 2: 验证服务启动**

Run: `cd c:/Tools/Skill-Analytics && timeout 5 python -c "import main; print('OK')" || true`
Expected: 输出 `OK`

---

### Task 7: 前端仪表盘

**Files:**
- Create: `static/style.css`
- Create: `static/app.js`
- Create: `static/index.html`

- [ ] **Step 1: 创建 static/style.css**

```css
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0f1117; color: #e0e0e0; padding: 24px; }
h1 { font-size: 1.5rem; margin-bottom: 8px; }
.subtitle { color: #888; margin-bottom: 24px; font-size: 0.9rem; }

.overview { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; margin-bottom: 32px; }
.card { background: #1a1d27; border-radius: 8px; padding: 20px; border: 1px solid #2a2d37; }
.card .label { font-size: 0.8rem; color: #888; margin-bottom: 4px; }
.card .value { font-size: 1.8rem; font-weight: 700; }

.section { margin-bottom: 32px; }
.section h2 { font-size: 1.1rem; margin-bottom: 12px; color: #c0c0c0; }

.chart-container { background: #1a1d27; border-radius: 8px; padding: 16px; border: 1px solid #2a2d37; }

table { width: 100%; border-collapse: collapse; background: #1a1d27; border-radius: 8px; overflow: hidden; }
th, td { padding: 10px 16px; text-align: left; border-bottom: 1px solid #2a2d37; }
th { background: #14161e; color: #888; font-size: 0.8rem; text-transform: uppercase; }
tr:hover { background: #22253a; }

.badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 0.75rem; margin-right: 4px; }
.badge.claude_code { background: #1a4a1a; color: #6fcf6f; }
.badge.cursor { background: #1a2a4a; color: #6f9fcf; }
.badge.codex { background: #4a1a2a; color: #cf6f6f; }

.unused { color: #666; }
.tag-keep { color: #6fcf6f; font-size: 0.8rem; }
.tag-remove { color: #cf6f6f; font-size: 0.8rem; }

.btn { padding: 6px 14px; border-radius: 4px; border: none; cursor: pointer; font-size: 0.8rem; margin-right: 4px; }
.btn-refresh { background: #2a4a2a; color: #6fcf6f; }
.btn-keep { background: #2a4a2a; color: #6fcf6f; }
.btn-remove { background: #4a2a2a; color: #cf6f6f; }

.toolbar { margin-bottom: 16px; display: flex; gap: 8px; align-items: center; }
```

- [ ] **Step 2: 创建 static/app.js**

```javascript
const API = '';

async function fetchJSON(url) {
    const res = await fetch(API + url);
    return res.json();
}

async function init() {
    const [overview, skills, timeline, projects] = await Promise.all([
        fetchJSON('/api/overview'),
        fetchJSON('/api/skills'),
        fetchJSON('/api/timeline'),
        fetchJSON('/api/projects'),
    ]);

    renderOverview(overview);
    renderTimeline(timeline);
    renderSkills(skills);
    renderProjects(projects);
}

function renderOverview(o) {
    document.getElementById('total-events').textContent = o.total_events;
    document.getElementById('skills-used').textContent = o.unique_skills_used;
    document.getElementById('skills-installed').textContent = o.unique_skills_installed;
    document.getElementById('skills-unused').textContent = o.unused_skills_count;
    document.getElementById('total-projects').textContent = o.total_projects;
}

function renderTimeline(data) {
    const ctx = document.getElementById('timeline-chart').getContext('2d');
    const labels = Object.keys(data);
    const values = Object.values(data);
    new Chart(ctx, {
        type: 'line',
        data: {
            labels,
            datasets: [{
                label: 'Skill 调用次数',
                data: values,
                borderColor: '#6f9fcf',
                backgroundColor: 'rgba(111,159,207,0.1)',
                fill: true,
                tension: 0.3,
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { labels: { color: '#888' } } },
            scales: {
                x: { ticks: { color: '#666' }, grid: { color: '#2a2d37' } },
                y: { ticks: { color: '#666' }, grid: { color: '#2a2d37' }, beginAtZero: true },
            }
        }
    });
}

function renderSkills(skills) {
    const tbody = document.getElementById('skills-body');
    const verdicts = loadVerdicts();
    tbody.innerHTML = skills.map(s => {
        const sourceBadges = Object.entries(s.sources || {})
            .map(([k, v]) => `<span class="badge ${k}">${k} (${v})</span>`).join('');
        const verdict = verdicts[s.name] || '';
        const verdictTag = verdict === 'keep' ? '<span class="tag-keep">保留</span>'
                         : verdict === 'remove' ? '<span class="tag-remove">删除</span>' : '';
        const rowClass = s.total_calls === 0 ? 'class="unused"' : '';
        return `<tr ${rowClass}>
            <td>${s.name}${verdictTag}</td>
            <td>${s.total_calls}</td>
            <td>${s.first_used ? s.first_used.slice(0, 10) : '-'}</td>
            <td>${s.last_used ? s.last_used.slice(0, 10) : '-'}</td>
            <td>${sourceBadges || '-'}</td>
            <td>
                <button class="btn btn-keep" onclick="setVerdict('${s.name}','keep')">保留</button>
                <button class="btn btn-remove" onclick="setVerdict('${s.name}','remove')">删除</button>
            </td>
        </tr>`;
    }).join('');
}

function renderProjects(projects) {
    const tbody = document.getElementById('projects-body');
    const entries = Object.entries(projects);
    tbody.innerHTML = entries.map(([name, count]) =>
        `<tr><td>${name}</td><td>${count}</td></tr>`
    ).join('');
}

function loadVerdicts() {
    try { return JSON.parse(localStorage.getItem('skill-verdicts') || '{}'); } catch { return {}; }
}

function setVerdict(name, verdict) {
    const v = loadVerdicts();
    v[name] = verdict;
    localStorage.setItem('skill-verdicts', JSON.stringify(v));
    init();
}

async function refresh() {
    await fetchJSON('/api/refresh');
    init();
}

init();
```

- [ ] **Step 3: 创建 static/index.html**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Skill Analytics</title>
    <link rel="stylesheet" href="/static/style.css">
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script>
</head>
<body>
    <h1>Skill Analytics</h1>
    <p class="subtitle">AI 工具 Skill 使用情况分析 — Claude Code / Cursor / Codex</p>

    <div class="toolbar">
        <button class="btn btn-refresh" onclick="refresh()">刷新数据</button>
    </div>

    <div class="overview">
        <div class="card"><div class="label">总调用次数</div><div class="value" id="total-events">-</div></div>
        <div class="card"><div class="label">已使用 Skill</div><div class="value" id="skills-used">-</div></div>
        <div class="card"><div class="label">已安装 Skill</div><div class="value" id="skills-installed">-</div></div>
        <div class="card"><div class="label">未使用 Skill</div><div class="value" id="skills-unused">-</div></div>
        <div class="card"><div class="label">涉及项目</div><div class="value" id="total-projects">-</div></div>
    </div>

    <div class="section">
        <h2>调用趋势</h2>
        <div class="chart-container">
            <canvas id="timeline-chart"></canvas>
        </div>
    </div>

    <div class="section">
        <h2>Skill 使用排行</h2>
        <table>
            <thead><tr><th>Skill</th><th>调用次数</th><th>首次使用</th><th>最后使用</th><th>来源</th><th>操作</th></tr></thead>
            <tbody id="skills-body"></tbody>
        </table>
    </div>

    <div class="section">
        <h2>项目维度统计</h2>
        <table>
            <thead><tr><th>项目</th><th>Skill 调用次数</th></tr></thead>
            <tbody id="projects-body"></tbody>
        </table>
    </div>

    <script src="/static/app.js"></script>
</body>
</html>
```

- [ ] **Step 4: 验证前端静态文件完整性**

Run: `ls -la c:/Tools/Skill-Analytics/static/`
Expected: index.html, style.css, app.js 均存在

---

### Task 8: 集成测试与启动验证

**Files:**
- Create: `tests/__init__.py`

- [ ] **Step 1: 创建 tests/__init__.py**

空文件，使 tests 成为合法 Python 包。

- [ ] **Step 2: 运行全部测试**

Run: `cd c:/Tools/Skill-Analytics && python -m pytest tests/ -v`
Expected: 全部通过 (6 tests)

- [ ] **Step 3: 启动服务验证完整功能**

Run: `cd c:/Tools/Skill-Analytics && python -m uvicorn main:app --host 0.0.0.0 --port 8000`

浏览器打开 `http://localhost:8000`，验证：
- 总览卡片显示数据
- 趋势图渲染
- Skill 排行表格
- 项目统计表格
- 保留/删除按钮功能

Expected: 仪表盘正常加载并显示统计数据

---

### Task 9: 收尾

**Files:**
- Create: `.gitignore`

- [ ] **Step 1: 创建 .gitignore**

```
__pycache__/
*.pyc
cache_data/
.pytest_cache/
.spec-workflow/
```

- [ ] **Step 2: 初始化 git 仓库**

Run: `cd c:/Tools/Skill-Analytics && git init && git add -A && git status`
Expected: 所有文件已暂存，cache_data 被忽略
