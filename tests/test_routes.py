"""测试 FastAPI 路由。"""
import pytest
from unittest.mock import patch, MagicMock
from models import SkillEvent, ToolSource, OverviewData


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from main import app
    return TestClient(app)


def test_api_overview(client):
    mock_events = [
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj", "s1"),
    ]
    with patch("main._get_events", return_value=mock_events):
        resp = client.get("/api/overview")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_events"] == 1
        assert data["unique_skills_used"] == 1


def test_api_skills(client):
    mock_events = [
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj", "s1"),
        SkillEvent("tdd", ToolSource.CURSOR, "2026-05-21T10:00:00Z", "proj", "s2"),
    ]
    with patch("main._get_events", return_value=mock_events), \
         patch("main.get_installed_skills", return_value=[]):
        resp = client.get("/api/skills")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["total_calls"] == 2


def test_api_skill_detail(client):
    mock_events = [
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj", "s1"),
    ]
    with patch("main._get_events", return_value=mock_events):
        resp = client.get("/api/skills/tdd")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_calls"] == 1
        assert data["sessions"] == 1


def test_api_timeline(client):
    mock_events = [
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj", "s1"),
    ]
    with patch("main._get_events", return_value=mock_events):
        resp = client.get("/api/timeline")
        assert resp.status_code == 200
        data = resp.json()
        assert "2026-05-20" in data


def test_api_timeline_with_skill_filter(client):
    mock_events = [
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj", "s1"),
    ]
    with patch("main._get_events", return_value=mock_events):
        resp = client.get("/api/timeline?skill=tdd")
        assert resp.status_code == 200


def test_api_projects(client):
    mock_events = [
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj-a", "s1"),
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj-b", "s2"),
    ]
    with patch("main._get_events", return_value=mock_events):
        resp = client.get("/api/projects")
        assert resp.status_code == 200
        data = resp.json()
        assert "proj-a" in data
        assert "proj-b" in data


def test_api_dedup(client):
    from models import InstalledSkill
    installed = [
        InstalledSkill("tdd", ToolSource.CLAUDE_CODE, "/a"),
        InstalledSkill("tdd", ToolSource.CODEX, "/b"),
    ]
    with patch("main.get_installed_skills", return_value=installed):
        resp = client.get("/api/dedup")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["name"] == "tdd"


def test_api_export_json(client):
    mock_events = [
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj", "s1"),
    ]
    with patch("main._get_events", return_value=mock_events), \
         patch("main.get_installed_skills", return_value=[]):
        resp = client.get("/api/export?fmt=json")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1


def test_api_export_csv(client):
    mock_events = [
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj", "s1"),
    ]
    with patch("main._get_events", return_value=mock_events), \
         patch("main.get_installed_skills", return_value=[]):
        resp = client.get("/api/export?fmt=csv")
        assert resp.status_code == 200
        assert "text/csv" in resp.headers["content-type"]


def test_api_refresh(client):
    mock_events = []
    with patch("main._get_events", return_value=mock_events) as mock_get:
        mock_get.return_value = []
        resp = client.post("/api/refresh")
        assert resp.status_code == 200


def test_index_page(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]


def test_api_skills_pagination(client):
    mock_events = [
        SkillEvent(f"skill-{i}", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj", f"s{i}")
        for i in range(25)
    ]
    with patch("main._get_events", return_value=mock_events), \
         patch("main.get_installed_skills", return_value=[]):
        resp = client.get("/api/skills?page=1&per_page=10")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 25
        assert data["page"] == 1
        assert len(data["skills"]) == 10


def test_api_skills_date_filter(client):
    mock_events = [
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj", "s1"),
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-04-10T10:00:00Z", "proj", "s2"),
    ]
    with patch("main._get_events", return_value=mock_events), \
         patch("main.get_installed_skills", return_value=[]):
        resp = client.get("/api/skills?date_from=2026-05-01&date_to=2026-05-31")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["total_calls"] == 1


def test_api_timeline_date_filter(client):
    mock_events = [
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-05-20T10:00:00Z", "proj", "s1"),
        SkillEvent("tdd", ToolSource.CLAUDE_CODE, "2026-04-10T10:00:00Z", "proj", "s2"),
    ]
    with patch("main._get_events", return_value=mock_events):
        resp = client.get("/api/timeline?date_from=2026-05-01")
        assert resp.status_code == 200
        data = resp.json()
        assert "2026-05-20" in data
        assert "2026-04-10" not in data
