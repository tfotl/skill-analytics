import json
from pathlib import Path
from datetime import datetime, timezone
import logging

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.middleware.cors import CORSMiddleware

from parsers import get_all_parsers
from scanner import scan_all
from analyzer import (
    compute_stats, compute_timeline,
    compute_project_stats, compute_overview,
    compute_skill_detail, compute_dedup_report,
    get_installed_skills,
)
from cache import load_events_cache, load_scan_state
from models import SkillEvent

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).parent

app = FastAPI(title="Skill Analytics")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

_events_cache: list[SkillEvent] | None = None
_last_scan_time: str = ""


def _filter_events_by_date(events: list[SkillEvent], date_from: str | None, date_to: str | None) -> list[SkillEvent]:
    if not date_from and not date_to:
        return events
    filtered = []
    for e in events:
        day = e.timestamp[:10] if e.timestamp else ""
        if date_from and day < date_from:
            continue
        if date_to and day > date_to:
            continue
        filtered.append(e)
    return filtered


def _get_events(force: bool = False) -> list[SkillEvent]:
    global _events_cache, _last_scan_time
    if force:
        _events_cache = None
    if _events_cache is not None:
        return _events_cache
    try:
        if force:
            parsers = get_all_parsers()
            events = scan_all(parsers, force=True)
        else:
            events = load_events_cache()
            if not events:
                parsers = get_all_parsers()
                events = scan_all(parsers)
        _events_cache = events
        _last_scan_time = datetime.now(timezone.utc).isoformat()
        return events
    except Exception as e:
        logger.error("Failed to load events: %s", e)
        return []


@app.get("/api/overview")
def api_overview():
    try:
        events = _get_events()
        stats = compute_stats(events)
        overview = compute_overview(events, stats)
        installed = overview.unique_skills_installed
        adoption_rate = round(overview.unique_skills_used / installed * 100, 1) if installed > 0 else 0
        return {
            "total_events": overview.total_events,
            "unique_skills_used": overview.unique_skills_used,
            "unique_skills_installed": overview.unique_skills_installed,
            "unused_skills_count": overview.unused_skills_count,
            "total_projects": overview.total_projects,
            "last_scan_time": _last_scan_time,
            "adoption_rate": adoption_rate,
        }
    except Exception as e:
        logger.error("Overview error: %s", e)
        return {"error": str(e), "total_events": 0}


@app.get("/api/skills")
def api_skills(
    date_from: str | None = None,
    date_to: str | None = None,
    page: int | None = None,
    per_page: int = 20,
):
    try:
        events = _filter_events_by_date(_get_events(), date_from, date_to)
        stats = compute_stats(events)
        installed = get_installed_skills()
        installed_names = {s.name for s in installed}
        all_names = set(stats.keys()) | installed_names

        result = []
        for name in sorted(all_names, key=lambda n: stats[n].total_calls if n in stats else 0, reverse=True):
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
        if page is not None:
            start = (page - 1) * per_page
            return {"total": len(result), "page": page, "per_page": per_page, "skills": result[start:start + per_page]}
        return result
    except Exception as e:
        logger.error("Skills error: %s", e)
        return []


@app.get("/api/skills/{skill_name:path}")
def api_skill_detail(skill_name: str):
    try:
        events = _get_events()
        return compute_skill_detail(events, skill_name)
    except Exception as e:
        logger.error("Skill detail error: %s", e)
        return {"name": skill_name, "total_calls": 0, "timeline": {}, "projects": {}, "sources": {}}


@app.get("/api/timeline")
def api_timeline(skill: str | None = None, date_from: str | None = None, date_to: str | None = None):
    try:
        events = _filter_events_by_date(_get_events(), date_from, date_to)
        if skill:
            return compute_skill_detail(events, skill).get("timeline", {})
        return compute_timeline(events)
    except Exception as e:
        logger.error("Timeline error: %s", e)
        return {}


@app.get("/api/projects")
def api_projects():
    try:
        events = _get_events()
        return compute_project_stats(events)
    except Exception as e:
        logger.error("Projects error: %s", e)
        return {}


@app.get("/api/dedup")
def api_dedup():
    try:
        installed = get_installed_skills()
        return compute_dedup_report(installed)
    except Exception as e:
        logger.error("Dedup error: %s", e)
        return []


@app.get("/api/export")
def api_export(fmt: str = "json"):
    try:
        events = _get_events()
        stats = compute_stats(events)
        installed = get_installed_skills()
        installed_names = {s.name for s in installed}
        all_names = set(stats.keys()) | installed_names
        data = []
        for name in sorted(all_names):
            s = stats.get(name)
            data.append({
                "name": name,
                "total_calls": s.total_calls if s else 0,
                "first_used": (s.first_used or "")[:10],
                "last_used": (s.last_used or "")[:10],
                "sources": {k.value: v for k, v in s.sources.items()} if s else {},
                "installed": name in installed_names,
            })
        if fmt == "csv":
            import csv
            import io
            buf = io.StringIO()
            writer = csv.DictWriter(buf, fieldnames=["name", "total_calls", "first_used", "last_used", "sources", "installed"])
            writer.writeheader()
            for d in data:
                d["sources"] = ";".join(f"{k}:{v}" for k, v in d["sources"].items())
                writer.writerow(d)
            return Response(content=buf.getvalue(), media_type="text/csv", headers={
                "Content-Disposition": "attachment; filename=skill-analytics.csv"
            })
        return JSONResponse(content=data, headers={
            "Content-Disposition": "attachment; filename=skill-analytics.json"
        })
    except Exception as e:
        logger.error("Export error: %s", e)
        return {"error": str(e)}


@app.post("/api/refresh")
def api_refresh():
    global _events_cache
    _events_cache = None
    try:
        events = _get_events(force=True)
        stats = compute_stats(events)
        data = compute_overview(events, stats)
        data["last_scan_time"] = _last_scan_time
        return data
    except Exception as e:
        logger.error("Refresh error: %s", e)
        return {"error": str(e), "total_events": 0}


@app.get("/")
def index():
    return FileResponse(str(BASE_DIR / "static" / "index.html"))


app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


def cli():
    import argparse
    import uvicorn
    parser = argparse.ArgumentParser(description="Skill Analytics Dashboard")
    parser.add_argument("--host", default="0.0.0.0", help="Bind host (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000)")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    args = parser.parse_args()
    uvicorn.run("main:app", host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    cli()
