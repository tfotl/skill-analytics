# Skill Analytics - AI 工具 Skill 使用分析仪表盘

## 概述

自动解析 Claude Code、Cursor、Codex 三个工具的本地会话日志，统计各 skill 的使用情况，通过 Web 仪表盘展示，帮助判断哪些 skill 真正需要。

## 架构

```
FastAPI (uvicorn)  →  数据层 (scanners + parsers)  →  静态前端 (HTML/Chart.js)
   :8000                    JSONL/SQLite 解析                  单页仪表盘
```

**单一进程，零构建链路**：`pip install` + `python main.py` 即可运行。

## 数据源

| 工具 | 日志路径 | 格式 | Skill 标识方式 |
|------|---------|------|---------------|
| Claude Code | `~/.claude/projects/*/*.jsonl` | JSONL | assistant message 中 `"name":"Skill"` 的 `input.skill` 字段 |
| Cursor | `~/.cursor/projects/*/agent-transcripts/*/*.jsonl` | JSONL | 解析 tool_use 中的 skill 调用 |
| Codex | `~/.codex/sessions/2026/*/*.jsonl` | JSONL | 解析 tool_use 中的 skill 调用 |

**已安装 Skills 来源**：
- Claude Code: `~/.claude/skills/` 目录列表 + `~/.claude/plugins/` 插件子 skills
- Cursor: `~/.cursor/skills/` + `~/.cursor/skills-cursor/` 目录列表
- Codex: `~/.codex/skills/` 目录列表

## 核心模块

### 1. Scanner（扫描器）
- 递归扫描指定目录，发现所有 JSONL 会话文件
- 记录文件修改时间，支持增量扫描（只解析新增/修改的文件）
- 缓存扫描结果到本地 JSON 文件

### 2. Parser（解析器）
- 逐行读取 JSONL，提取 skill 调用事件
- 每个事件记录：skill 名称、工具来源、时间戳、项目路径、会话 ID
- 不同工具的 JSONL 格式有差异，各自实现解析逻辑

### 3. Analyzer（分析器）
- 聚合统计：调用次数、首次/末次调用时间、按项目分布
- 对比已安装 skills 列表 vs 实际调用记录，找出未使用的 skills
- 时间趋势：按天/周聚合调用频次

### 4. API 层
```
GET /api/overview          — 总览数据（总调用数、skill 数、项目数）
GET /api/skills             — 所有 skill 列表及使用统计
GET /api/skills/{name}      — 单个 skill 详情
GET /api/installed          — 已安装但未使用的 skills
GET /api/timeline           — 时间线数据（按天/周）
GET /api/projects           — 按项目维度统计
```

### 5. 前端仪表盘
- 纯 HTML + CSS + Chart.js，无需构建
- 通过 FastAPI 的 `StaticFiles` 中间件托管
- 页面组成：
  - **总览卡片**：总调用数、已使用 skill 数、未使用 skill 数
  - **调用趋势图**：Chart.js 折线图，按天展示调用量
  - **Skill 排行榜**：按调用次数排序，显示来源工具图标
  - **未使用 Skills 列表**：已安装但从未被调用的 skills，支持标记"保留/删除"

## 项目结构

```
c:/Tools/Skill-Analytics/
├── main.py                    # FastAPI 入口
├── requirements.txt           # Python 依赖
├── config.py                  # 路径配置
├── scanner.py                 # JSONL 文件扫描
├── parsers/
│   ├── __init__.py
│   ├── claude_code.py         # Claude Code JSONL 解析
│   ├── cursor.py              # Cursor JSONL 解析
│   └── codex.py               # Codex JSONL 解析
├── analyzer.py                # 数据聚合分析
├── models.py                  # 数据模型 (dataclass)
├── cache.py                   # 缓存管理
├── static/
│   ├── index.html             # 仪表盘页面
│   ├── style.css              # 样式
│   └── app.js                 # 前端逻辑
├── cache_data/                # 缓存目录 (gitignored)
└── docs/
    └── superpowers/
        └── specs/
            └── 2026-05-24-skill-analytics-design.md
```

## 依赖

```
fastapi
uvicorn
orjson       # 高性能 JSON 解析，处理大 JSONL 文件
```

## 用户交互流程

1. `pip install -r requirements.txt`
2. `python main.py`
3. 浏览器打开 `http://localhost:8000`
4. 查看仪表盘，浏览 skill 使用统计
5. 在"未使用 Skills"列表中标记不需要的 skills
