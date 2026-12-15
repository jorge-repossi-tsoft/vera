"""JSON backlog adapter for projects that do not use GRAPH."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

from ..backlog import BacklogTask
from .contracts import ProjectContext


class JsonBacklogAdapter:
    """Maps a small, stable JSON task format to the plugin task contract."""

    name = "json"

    def __init__(self, context: ProjectContext) -> None:
        self.context = context
        self.path = context.resolve(context.backlog) or context.root / "jira-backlog.json"

    def _records(self) -> list[dict[str, Any]]:
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (FileNotFoundError, OSError, UnicodeDecodeError, json.JSONDecodeError):
            return []
        records = payload.get("tasks", []) if isinstance(payload, dict) else payload
        return [item for item in records if isinstance(item, dict)]

    def load_tasks(self) -> Sequence[BacklogTask]:
        tasks: list[BacklogTask] = []
        for item in self._records():
            task_id = str(item.get("id") or "").strip()
            title = str(item.get("title") or "").strip()
            if not task_id or not title:
                continue
            state = str(item.get("state") or "pending").strip().lower()
            if state not in {"pending", "in_progress", "done", "skipped"}:
                state = "pending"
            metadata = {str(k): str(v) for k, v in (item.get("metadata") or {}).items()}
            tasks.append(BacklogTask(task_id, title, state, metadata, list(item.get("notes") or []), item.get("skip_reason")))
        return tasks

    def progress_for(self, task_id: str) -> Sequence[str]:
        for item in self._records():
            if str(item.get("id") or "").strip() == task_id:
                return [str(value) for value in item.get("progress", [])]
        return []

    def apply_imports(self, imports: Sequence[dict[str, Any]]) -> None:
        records = self._records()
        known = {str(item.get("id")) for item in records}
        for item in imports:
            task_id = str(item.get("id") or item.get("key") or "").strip()
            if not task_id or task_id in known:
                continue
            records.append({"id": task_id, "title": str(item.get("title") or task_id), "state": item.get("state", "pending"), "metadata": item.get("metadata", {})})
            known.add(task_id)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
