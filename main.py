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
from models import SkillEvent

app = FastAPI(title="Skill Analytics")


def _get_events(force: bool = False) -> list[SkillEvent]:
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
