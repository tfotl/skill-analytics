# Skill Analytics

自动解析 **Claude Code**、**Cursor**、**Codex**、**Trae**、**Gemini CLI**、**Windsurf** 六个 AI 工具的本地会话日志，统计 Skill 使用情况，通过 Web 仪表盘展示，帮助你判断哪些 Skill 真正需要。

[English](README.md)

## 功能特性

- **6 个 AI 工具支持** — Claude Code、Cursor、Codex、Trae、Gemini CLI、Windsurf
- **自动解析** — 从 JSONL 日志中提取 Skill 调用记录，无需手动输入
- **使用仪表盘** — 总览卡片、调用趋势图、来源饼图、使用状态饼图、Skill 排行表格
- **Skill 详情弹窗** — 点击 Skill 名称查看逐日趋势图、项目分布、会话数
- **跨工具重复报告** — 识别在多个工具中安装的 Skill
- **采用率指标** — 显示已安装 Skill 中实际使用的百分比
- **未使用检测** — 高亮显示已安装但从未调用的 Skill，便于清理
- **保留/删除标记** — 对 Skill 标记保留或删除，支持批量操作
- **命名空间分组** — 按前缀过滤 Skill（superpowers、gitnexus 等）
- **数据导出** — 支持 CSV 和 JSON 格式导出
- **增量扫描** — 缓存已解析结果，仅扫描新增或修改的日志文件
- **API 时间过滤 + 分页** — 支持 `?date_from=&date_to=&page=&per_page=` 参数
- **响应式设计** — 移动端自适应布局
- **跨平台** — Windows、macOS、Linux

## 快速开始

### 前置条件

- Python 3.12+
- 至少安装以下之一：[Claude Code](https://docs.anthropic.com/en/docs/claude-code)、[Cursor](https://cursor.com/)、[Codex](https://github.com/openai/codex)、[Trae](https://www.trae.ai/)、[Gemini CLI](https://github.com/google-gemini/gemini-cli)、[Windsurf](https://codeium.com/windsurf)

### 安装与运行

```bash
git clone https://github.com/YOUR_USERNAME/skill-analytics.git
cd skill-analytics
pip install -r requirements.txt
python main.py --host 0.0.0.0 --port 8000
```

或使用 pip 安装：

```bash
pip install -e .
skill-analytics --port 8000
```

或使用 Docker：

```bash
docker compose up -d
```

浏览器打开 `http://localhost:8000` 即可。

## 工作原理

### 数据来源

| 工具 | 日志路径 | Skill 检测方式 |
|------|---------|--------------|
| Claude Code | `~/.claude/projects/*/*.jsonl` | 解析 `"name":"Skill"` 的 tool_use 块中的 `input.skill` 字段 |
| Cursor | `~/.cursor/projects/*/agent-transcripts/*/*.jsonl` | 匹配 ReadFile 调用中包含 skill 目录路径的记录 |
| Codex | `~/.codex/sessions/**/*.jsonl` | 匹配 shell_command 中读取 SKILL.md 的命令 + agent 消息中的 skill 引用 |
| Trae | `~/.trae/skills/` | 仅扫描已安装 skills（会话数据加密，暂无法解析调用记录） |
| Gemini CLI | `~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl` | 解析 PLANNER_RESPONSE 中的 tool_calls + SKILL.md 路径匹配 |
| Windsurf | `~/.codeium/windsurf/skills/` | 仅扫描已安装 skills（符号链接到 `~/.agents/skills/`） |

### 架构

```
FastAPI (uvicorn) → 扫描器 + 解析器 → 静态前端 (Chart.js)
     :8000            JSONL 解析          单页仪表盘
```

单进程架构，零构建依赖 — `pip install` + `python main.py` 即可运行。

### 项目结构

```
skill-analytics/
├── main.py                 # FastAPI 入口 + API 路由 + CLI 入口
├── config.py               # 路径常量（自动适配操作系统）
├── models.py               # 数据模型 (dataclass)
├── cache.py                # JSON 缓存（原子写入）
├── scanner.py              # 文件发现 + 增量扫描 + 事件去重
├── analyzer.py             # 数据聚合 + 去重报告 + Skill 详情分析
├── parsers/
│   ├── base.py             # 解析器抽象基类
│   ├── claude_code.py      # Claude Code JSONL 解析器
│   ├── cursor.py           # Cursor JSONL 解析器
│   ├── codex.py            # Codex JSONL 解析器
│   ├── gemini.py           # Gemini CLI JSONL 解析器
│   ├── trae.py             # Trae 已安装 skills 扫描器
│   └── windsurf.py         # Windsurf 已安装 skills 扫描器
├── static/
│   ├── index.html          # 仪表盘页面（含弹窗、饼图、批量操作）
│   ├── style.css           # 暗色主题 + 响应式样式
│   └── app.js              # 前端逻辑 + Chart.js 图表
├── tests/                  # pytest 测试套件（35 个测试）
├── .github/workflows/      # GitHub Actions CI（跨平台 + 多版本）
├── Dockerfile              # Docker 镜像
├── docker-compose.yml      # Docker Compose 配置
├── pyproject.toml          # 包配置（支持 pip install）
├── cache_data/             # 运行时缓存 (gitignored)
│   └── skill_prefixes.txt  # 可选：自定义 Codex skill 名称前缀
└── requirements.txt
```

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/overview` | GET | 总调用数、采用率、已使用/已安装 Skill 数、项目数 |
| `/api/skills` | GET | 所有 Skill 及使用统计，支持 `?date_from=&date_to=&page=&per_page=` |
| `/api/skills/{name}` | GET | 单个 Skill 详情：逐日趋势、项目分布、会话数 |
| `/api/timeline` | GET | 按天聚合的调用量（支持 `?skill=name&date_from=&date_to=`） |
| `/api/projects` | GET | 按项目维度统计 Skill 调用 |
| `/api/dedup` | GET | 跨工具 Skill 重复安装报告 |
| `/api/export` | GET | 导出为 `?format=json` 或 `?format=csv` |
| `/api/refresh` | POST | 强制重新扫描所有日志文件 |

## 配置

### 自定义 Skill 前缀（Codex）

创建 `cache_data/skill_prefixes.txt` 添加 Codex agent 消息解析的自定义 Skill 命名空间前缀：

```
my-org:
custom-prefix:
```

### 跨平台支持

支持 **Windows**、**macOS** 和 **Linux**：
- 使用 `Path.home()` 自动检测用户目录
- 路径正则同时匹配 `\` 和 `/` 分隔符
- 工具目录不存在时静默跳过，不会报错

## 技术栈

- **后端：** Python, FastAPI, uvicorn, orjson
- **前端：** HTML, CSS, Chart.js（零构建步骤）
- **测试：** pytest（35 个测试）
- **CI/CD：** GitHub Actions（跨平台 3 OS × 2 Python 版本）
- **容器：** Docker + Docker Compose

## 许可证

MIT
