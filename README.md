# Skill Analytics

A web dashboard that automatically parses local session logs from **Claude Code**, **Cursor**, and **Codex** to analyze AI skill usage patterns — helping you decide which skills you actually need.

[中文文档](README_zh.md)

## Features

- **Multi-tool support** — Scans session logs from Claude Code, Cursor, and Codex
- **Automatic parsing** — Extracts skill invocations from JSONL logs, no manual input needed
- **Usage dashboard** — Overview cards, timeline chart, skill ranking table
- **Unused skill detection** — Highlights installed but never-used skills for cleanup
- **Keep/Remove tagging** — Mark skills as "keep" or "remove" with local storage persistence
- **Incremental scanning** — Caches parsed results, only scans new/modified log files

## Screenshot

> Dashboard showing skill usage across all three AI tools

## Quick Start

### Prerequisites

- Python 3.12+
- [Claude Code](https://docs.anthropic.com/en/docs/claude-code), [Cursor](https://cursor.com/), or [Codex](https://github.com/openai/codex) installed (with local session logs)

### Install & Run

```bash
git clone https://github.com/YOUR_USERNAME/skill-analytics.git
cd skill-analytics
pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000` in your browser.

## How It Works

### Data Sources

| Tool | Log Location | Skill Detection Method |
|------|-------------|----------------------|
| Claude Code | `~/.claude/projects/*/*.jsonl` | `"name":"Skill"` tool_use blocks with `input.skill` |
| Cursor | `~/.cursor/projects/*/agent-transcripts/*/*.jsonl` | `ReadFile` calls matching skill directory paths |
| Codex | `~/.codex/sessions/**/*.jsonl` | `shell_command` calls reading SKILL.md + agent message references |

### Architecture

```
FastAPI (uvicorn) → Scanners + Parsers → Static Frontend (Chart.js)
     :8000              JSONL parsing          Single-page dashboard
```

Single process, zero build pipeline — `pip install` + `python main.py` and you're done.

### Project Structure

```
skill-analytics/
├── main.py                 # FastAPI entry point + API routes
├── config.py               # Path constants (auto-detects OS)
├── models.py               # Data models (dataclass)
├── cache.py                # JSON cache for scan results
├── scanner.py              # File discovery + incremental scanning
├── analyzer.py             # Data aggregation + installed skill discovery
├── parsers/
│   ├── base.py             # Parser abstract base class
│   ├── claude_code.py      # Claude Code JSONL parser
│   ├── cursor.py           # Cursor JSONL parser
│   └── codex.py            # Codex JSONL parser
├── static/
│   ├── index.html          # Dashboard page
│   ├── style.css           # Dark theme styles
│   └── app.js              # Frontend logic + Chart.js charts
├── tests/                  # Pytest test suite
└── requirements.txt
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/overview` | Total calls, unique skills, project count |
| `GET /api/skills` | All skills with usage stats, sorted by calls |
| `GET /api/timeline` | Daily call volume for trend chart |
| `GET /api/projects` | Per-project skill call breakdown |
| `GET /api/refresh` | Force re-scan all log files |

## Cross-Platform

Works on **Windows**, **macOS**, and **Linux**:
- Uses `Path.home()` to auto-detect user directory
- Path regex patterns match both `\` and `/` separators
- Missing tool directories are silently skipped

## Tech Stack

- **Backend:** Python, FastAPI, uvicorn, orjson
- **Frontend:** HTML, CSS, Chart.js (no build step)
- **Testing:** pytest

## License

MIT
