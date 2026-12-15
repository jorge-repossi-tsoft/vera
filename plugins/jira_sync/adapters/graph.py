"""Optional GRAPH adapter for tasks.md and progress.md."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

from ..backlog import BacklogTask, insert_task, next_task_id, parse_tasks, progress_by_task, render_task_block
from .contracts import ProjectContext


class GraphMarkdownAdapter:
    """Reads the GRAPH backlog without making GRAPH part of the core plugin."""

    name = "graph-markdown"

    def __init__(self, context: ProjectContext) -> None:
        self.context = context
        self.backlog_path = context.resolve(context.backlog) or context.root / ".agents" / "graph" / "sessions" / "tasks.md"
        self.progress_path = context.resolve(context.progress) or context.root / ".agents" / "graph" / "sessions" / "progress.md"

    def _read(self, path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8", newline="")
        except TypeError:
            return path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return ""

    def load_tasks(self) -> Sequence[BacklogTask]:
        return parse_tasks(self._read(self.backlog_path))

    def progress_for(self, task_id: str) -> Sequence[str]:
        return progress_by_task(self._read(self.progress_path)).get(task_id.upper(), [])

    def progress_text(self) -> str:
        return self._read(self.progress_path)

    def apply_imports(self, imports: Sequence[dict[str, Any]]) -> None:
        """Append provider imports as GRAPH tasks, preserving the file format."""
        text = self._read(self.backlog_path)
        day = __import__("datetime").date.today().strftime("%Y%m%d")
        for item in imports:
            task_id = str(item.get("id") or next_task_id(text, day))
            metadata = {"id": task_id, **{str(k): str(v) for k, v in (item.get("metadata") or {}).items()}}
            mark = "x" if str(item.get("state", "pending")) == "done" else " "
            section = "en curso" if str(item.get("state", "pending")) == "in_progress" else "pendientes"
            text = insert_task(text, section, render_task_block(mark, str(item.get("title") or item.get("key") or task_id), metadata))
        self.backlog_path.parent.mkdir(parents=True, exist_ok=True)
        self.backlog_path.write_text(text, encoding="utf-8", newline="")
