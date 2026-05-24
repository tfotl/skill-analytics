# Skill Analytics

自动解析 **Claude Code**、**Cursor**、**Codex** 三个 AI 工具的本地会话日志，统计 Skill 使用情况，通过 Web 仪表盘展示，帮助你判断哪些 Skill 真正需要。

[English](README.md)

## 功能特性

- **多工具支持** — 自动扫描 Claude Code、Cursor、Codex 的会话日志
- **自动解析** — 从 JSONL 日志中提取 Skill 调用记录，无需手动输入
- **使用仪表盘** — 总览卡片、调用趋势图、Skill 排行表格
- **未使用检测** — 高亮显示已安装但从未调用的 Skill，便于清理
- **保留/删除标记** — 对 Skill 标记保留或删除，状态持久化到本地存储
- **增量扫描** — 缓存已解析结果，仅扫描新增或修改的日志文件

## 快速开始

### 前置条件

- Python 3.12+
- 已安装 [Claude Code](https://docs.anthropic.com/en/docs/claude-code)、[Cursor](https://cursor.com/) 或 [Codex](https://github.com/openai/codex)（本地存在会话日志）

### 安装与运行

```bash
git clone https://github.com/YOUR_USERNAME/skill-analytics.git
cd skill-analytics
pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

浏览器打开 `http://localhost:8000` 即可。

## 工作原理

### 数据来源

| 工具 | 日志路径 | Skill 检测方式 |
|------|---------|--------------|
| Claude Code | `~/.claude/projects/*/*.jsonl` | 解析 `"name":"Skill"` 的 tool_use 块中的 `input.skill` 字段 |
| Cursor | `~/.cursor/projects/*/agent-transcripts/*/*.jsonl` | 匹配 ReadFile 调用中包含 skill 目录路径的记录 |
| Codex | `~/.codex/sessions/**/*.jsonl` | 匹配 shell_command 中读取 SKILL.md 的命令 + agent 消息中的 skill 引用 |

### 架构

```
FastAPI (uvicorn) → 扫描器 + 解析器 → 静态前端 (Chart.js)
     :8000            JSONL 解析          单页仪表盘
```

单进程架构，零构建依赖 — `pip install` + `python main.py` 即可运行。

### 项目结构

```
skill-analytics/
├── main.py                 # FastAPI 入口 + API 路由
├── config.py               # 路径常量（自动适配操作系统）
├── models.py               # 数据模型 (dataclass)
├── cache.py                # 扫描结果 JSON 缓存
├── scanner.py              # 文件发现 + 增量扫描
├── analyzer.py             # 数据聚合 + 已安装 Skill 发现
├── parsers/
│   ├── base.py             # 解析器抽象基类
│   ├── claude_code.py      # Claude Code JSONL 解析器
│   ├── cursor.py           # Cursor JSONL 解析器
│   └── codex.py            # Codex JSONL 解析器
├── static/
│   ├── index.html          # 仪表盘页面
│   ├── style.css           # 暗色主题样式
│   └── app.js              # 前端逻辑 + Chart.js 图表
├── tests/                  # pytest 测试套件
└── requirements.txt
```

## API 接口

| 接口 | 说明 |
|------|------|
| `GET /api/overview` | 总调用数、已使用/已安装 Skill 数、项目数 |
| `GET /api/skills` | 所有 Skill 及使用统计，按调用次数排序 |
| `GET /api/timeline` | 按天聚合的调用量，用于趋势图 |
| `GET /api/projects` | 按项目维度统计 Skill 调用 |
| `GET /api/refresh` | 强制重新扫描所有日志文件 |

## 跨平台支持

支持 **Windows**、**macOS** 和 **Linux**：
- 使用 `Path.home()` 自动检测用户目录
- 路径正则同时匹配 `\` 和 `/` 分隔符
- 工具目录不存在时静默跳过，不会报错

## 技术栈

- **后端：** Python, FastAPI, uvicorn, orjson
- **前端：** HTML, CSS, Chart.js（零构建步骤）
- **测试：** pytest

## 许可证

MIT
