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
    TRAE_SKILLS_DIR, TRAE_BUILTIN_SKILLS_DIR,
    GEMINI_SKILLS_DIR, WINDSURF_SKILLS_DIR,
    AGENTS_SKILLS_DIR,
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


def compute_skill_detail(events: list[SkillEvent], skill_name: str) -> dict:
    """计算单个 skill 的详细数据：逐日趋势、项目分布、来源分布。"""
    skill_events = [e for e in events if e.skill_name == skill_name]
    if not skill_events:
        return {"name": skill_name, "total_calls": 0, "timeline": {}, "projects": {}, "sources": {}}

    daily: dict[str, int] = defaultdict(int)
    projects: dict[str, int] = defaultdict(int)
    sources: dict[str, int] = defaultdict(int)
    sessions: set[str] = set()

    for e in skill_events:
        if e.timestamp:
            daily[e.timestamp[:10]] += 1
        projects[e.project] += 1
        sources[e.source.value] += 1
        if e.session_id:
            sessions.add(e.session_id)

    first = min((e.timestamp for e in skill_events if e.timestamp), default="")
    last = max((e.timestamp for e in skill_events if e.timestamp), default="")

    return {
        "name": skill_name,
        "total_calls": len(skill_events),
        "first_used": first,
        "last_used": last,
        "timeline": dict(sorted(daily.items())),
        "projects": dict(sorted(projects.items(), key=lambda x: -x[1])),
        "sources": dict(sources),
        "sessions": len(sessions),
    }


def compute_dedup_report(installed: list[InstalledSkill]) -> list[dict]:
    """找出在多个工具中安装的 skill。"""
    by_name: dict[str, list[InstalledSkill]] = defaultdict(list)
    for s in installed:
        by_name[s.name].append(s)
    return [
        {
            "name": name,
            "sources": [s.source.value for s in skills],
            "count": len(skills),
        }
        for name, skills in sorted(by_name.items())
        if len(skills) > 1
    ]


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

    # Trae skills
    for skills_dir in (TRAE_SKILLS_DIR, TRAE_BUILTIN_SKILLS_DIR):
        if skills_dir.exists():
            for d in skills_dir.iterdir():
                if d.is_dir():
                    skills.append(InstalledSkill(
                        name=d.name, source=ToolSource.TRAE, path=str(d)
                    ))

    # Gemini skills
    if GEMINI_SKILLS_DIR.exists():
        for d in GEMINI_SKILLS_DIR.iterdir():
            if d.is_dir():
                skills.append(InstalledSkill(
                    name=d.name, source=ToolSource.GEMINI, path=str(d)
                ))

    # Windsurf skills (symlinks to .agents/skills)
    if WINDSURF_SKILLS_DIR.exists():
        for d in WINDSURF_SKILLS_DIR.iterdir():
            if d.is_dir():
                skills.append(InstalledSkill(
                    name=d.name, source=ToolSource.WINDSURF, path=str(d)
                ))

    # 共享 .agents/skills 目录
    if AGENTS_SKILLS_DIR.exists():
        for d in AGENTS_SKILLS_DIR.iterdir():
            if d.is_dir():
                skills.append(InstalledSkill(
                    name=d.name, source=ToolSource.WINDSURF, path=str(d)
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
