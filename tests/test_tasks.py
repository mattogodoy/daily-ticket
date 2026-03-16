from unittest.mock import patch, MagicMock
from tasks import fetch_tasks, TaskData, TaskError

MOCK_PROJECTS = [
    {"id": 1, "title": "Daily tasks"},
    {"id": 2, "title": "Other project"}
]

MOCK_TASKS = [
    {"title": "Buy groceries", "done": False, "priority": 0, "description": "", "created": "2026-03-14T10:00:00Z"},
    {"title": "Fix deploy pipeline", "done": False, "priority": 5, "description": "Blocking release since Friday", "created": "2026-03-15T08:00:00Z"},
    {"title": "Completed task", "done": True, "priority": 1, "description": "", "created": "2026-03-13T10:00:00Z"},
    {"title": "Review PR #342", "done": False, "priority": 2, "description": "Auth refactor from Carlos", "created": "2026-03-15T09:00:00Z"},
]


@patch("tasks.requests.get")
def test_fetch_tasks_success(mock_get):
    def side_effect(url, **kwargs):
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        if "/projects" in url and "/tasks" not in url:
            resp.json.return_value = MOCK_PROJECTS
        else:
            resp.json.return_value = MOCK_TASKS
        return resp

    mock_get.side_effect = side_effect

    result = fetch_tasks("https://vikunja.example.com", "test-token", "Daily tasks")

    assert isinstance(result, TaskData)
    assert len(result.tasks) == 3  # excludes completed task
    # Sorted by priority desc: Fix deploy (5), Review PR (2), Buy groceries (0)
    assert result.tasks[0]["title"] == "Fix deploy pipeline"
    assert result.tasks[1]["title"] == "Review PR #342"
    assert result.tasks[2]["title"] == "Buy groceries"


@patch("tasks.requests.get")
def test_fetch_tasks_project_not_found(mock_get):
    resp = MagicMock()
    resp.raise_for_status = MagicMock()
    resp.json.return_value = MOCK_PROJECTS
    mock_get.return_value = resp

    result = fetch_tasks("https://vikunja.example.com", "test-token", "Nonexistent")

    assert isinstance(result, TaskError)
    assert "not found" in result.message.lower()


@patch("tasks.requests.get")
def test_fetch_tasks_connection_error(mock_get):
    mock_get.side_effect = Exception("Connection refused")

    result = fetch_tasks("https://vikunja.example.com", "test-token", "Daily tasks")

    assert isinstance(result, TaskError)
