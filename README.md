# Skill Analytics

A web dashboard that automatically parses local session logs from **Claude Code**, **Cursor**, **Codex**, **Trae**, and **Gemini CLI** to analyze AI skill usage patterns — helping you decide which skills you actually need.

[中文文档](README_zh.md)

## Features

- **5 AI tools supported** — Claude Code, Cursor, Codex, Trae, Gemini CLI
- **Automatic parsing** — Extracts skill invocations from JSONL logs, no manual input needed
- **Usage dashboard** — Overview cards, timeline chart, skill ranking table with search & filters
- **Skill detail modal** — Click any skill to see daily trend chart, project distribution, session count
- **Cross-tool dedup report** — Identifies skills installed in multiple tools (e.g., 71+ duplicates found)
- **Adoption rate metric** — Shows what percentage of installed skills are actually used
- **Unused skill detection** — Highlights installed but never-used skills for cleanup
- **Keep/Remove tagging** — Mark skills as "keep" or "remove" with local storage persistence
- **Namespace grouping** — Filter skills by prefix (superpowers, gitnexus, etc.)
- **Data export** — Export skill data as CSV or JSON for external analysis
- **Incremental scanning** — Caches parsed results, only scans new/modified log files
- **Cross-platform** — Windows, macOS, Linux

## Quick Start

### Prerequisites

- Python 3.12+
- At least one of: [Claude Code](https://docs.anthropic.com/en/docs/claude-code), [Cursor](https://cursor.com/), [Codex](https://github.com/openai/codex), [Trae](https://www.trae.ai/), [Gemini CLI](https://github.com/google-gemini/gemini-cli)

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
| Trae | `~/.trae/skills/` | Installed skills only (session data encrypted, cannot parse) |
| Gemini CLI | `~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl` | `tool_calls` in PLANNER_RESPONSE records + SKILL.md path matching |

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
├── cache.py                # JSON cache with atomic writes
├── scanner.py              # File discovery + incremental scanning with dedup
├── analyzer.py             # Data aggregation + dedup report + skill detail
├── parsers/
│   ├── base.py             # Parser abstract base class
│   ├── claude_code.py      # Claude Code JSONL parser
│   ├── cursor.py           # Cursor JSONL parser
│   ├── codex.py            # Codex JSONL parser
│   ├── gemini.py           # Gemini CLI JSONL parser
│   └── trae.py             # Trae installed skills scanner
├── static/
│   ├── index.html          # Dashboard page with modal, filters, export
│   ├── style.css           # Dark theme styles
│   └── app.js              # Frontend logic + Chart.js charts
├── tests/                  # Pytest test suite (11 tests)
├── cache_data/             # Runtime cache (gitignored)
│   └── skill_prefixes.txt  # Optional: custom Codex skill name prefixes
└── requirements.txt
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/overview` | GET | Total calls, adoption rate, unique skills, project count |
| `/api/skills` | GET | All skills with usage stats, sorted by calls |
| `/api/skills/{name}` | GET | Single skill detail: daily trend, projects, sessions |
| `/api/timeline` | GET | Daily call volume (supports `?skill=name` filter) |
| `/api/projects` | GET | Per-project skill call breakdown |
| `/api/dedup` | GET | Cross-tool skill duplication report |
| `/api/export` | GET | Export as `?format=json` or `?format=csv` |
| `/api/refresh` | POST | Force re-scan all log files |

## Configuration

### Custom Skill Prefixes (Codex)

Create `cache_data/skill_prefixes.txt` to add custom skill name prefixes for Codex agent message parsing:

```
my-org:
custom-prefix:
```

### Cross-Platform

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
