"""Vikunja task client for daily ticket."""

import requests
from dataclasses import dataclass, field
from typing import List, Dict


@dataclass
class TaskData:
    """Structured task data for the ticket."""
    tasks: List[Dict] = field(default_factory=list)


@dataclass
class TaskError:
    """Returned when task fetch fails."""
    message: str


def fetch_tasks(base_url: str, api_token: str, project_name: str) -> TaskData | TaskError:
    """Fetch pending tasks from Vikunja API."""
    base_url = base_url.rstrip("/")
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }

    try:
        # Find project by name
        resp = requests.get(f"{base_url}/api/v1/projects", headers=headers, timeout=10)
        resp.raise_for_status()
        projects = resp.json()

        project_id = None
        for project in projects:
            if project.get("title", "").lower() == project_name.lower():
                project_id = project.get("id")
                break

        if project_id is None:
            return TaskError(message=f"Project '{project_name}' not found")

        # Fetch tasks
        resp = requests.get(
            f"{base_url}/api/v1/projects/{project_id}/tasks",
            headers=headers,
            timeout=10,
        )
        resp.raise_for_status()
        all_tasks = resp.json()

        # Filter pending, sort by priority desc then created asc
        pending = [t for t in all_tasks if not t.get("done", False)]
        pending.sort(key=lambda x: (-x.get("priority", 0), x.get("created", "")))

        return TaskData(tasks=pending)

    except Exception as e:
        return TaskError(message=f"Could not reach Vikunja: {e}")
