from analyzer import compute_stats, compute_timeline, compute_overview, compute_skill_detail, compute_dedup_report
from models import SkillEvent, ToolSource, InstalledSkill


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


def test_compute_skill_detail():
    events = _make_events()
    detail = compute_skill_detail(events, "brainstorming")
    assert detail["total_calls"] == 2
    assert detail["timeline"]["2026-05-20"] == 1
    assert detail["timeline"]["2026-05-21"] == 1
    assert detail["projects"]["proj-a"] == 1
    assert detail["projects"]["proj-b"] == 1
    assert detail["sessions"] == 2


def test_compute_skill_detail_empty():
    detail = compute_skill_detail([], "nonexistent")
    assert detail["total_calls"] == 0
    assert detail["timeline"] == {}


def test_compute_dedup_report():
    installed = [
        InstalledSkill("brainstorming", ToolSource.CLAUDE_CODE, "/a"),
        InstalledSkill("brainstorming", ToolSource.CODEX, "/b"),
        InstalledSkill("tdd", ToolSource.CLAUDE_CODE, "/c"),
    ]
    report = compute_dedup_report(installed)
    assert len(report) == 1
    assert report[0]["name"] == "brainstorming"
    assert report[0]["count"] == 2


def test_compute_dedup_report_no_dup():
    installed = [
        InstalledSkill("brainstorming", ToolSource.CLAUDE_CODE, "/a"),
        InstalledSkill("tdd", ToolSource.CODEX, "/b"),
    ]
    assert compute_dedup_report(installed) == []
