"""Contracts independent from backlog format and card provider."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, Sequence


@dataclass(frozen=True)
class ProjectContext:
    """State and source paths belonging to a consuming project."""

    root: Path
    backlog: Path | None = None
    progress: Path | None = None
    mapping: Path | None = None
    runtime: Path | None = None
    log: Path | None = None

    def resolve(self, path: Path | None) -> Path | None:
        if path is None:
            return None
        return path if path.is_absolute() else self.root / path

    @property
    def mapping_path(self) -> Path:
        return self.resolve(self.mapping) or self.root / ".jira" / "mapping.json"

    @property
    def runtime_path(self) -> Path:
        return self.resolve(self.runtime) or self.root / ".jira" / "runtime"

    @property
    def log_path(self) -> Path:
        return self.resolve(self.log) or self.root / ".jira" / "sync.log"


class BacklogAdapter(Protocol):
    """Reads tasks and persists provider imports in a project-defined format."""

    name: str

    def load_tasks(self) -> Sequence[Any]:
        """Return items with stable identity, title and state."""

    def progress_for(self, task_id: str) -> Sequence[str]:
        """Return events/comments associated with a task."""

    def apply_imports(self, imports: Sequence[dict[str, Any]]) -> None:
        """Persist provider imports in the selected backlog format."""


class CardProvider(Protocol):
    """Operations required by the sync engine from any card provider."""

    name: str

    def myself(self) -> dict[str, Any]: ...

    def project(self, key: str) -> dict[str, Any]: ...

    def project_statuses(self, key: str) -> list[dict[str, Any]]: ...

    def search(self, jql: str, fields: list[str], limit: int = 1000) -> list[dict[str, Any]]: ...

    def search_by_label(self, project_key: str, label: str) -> list[dict[str, Any]]: ...

    def find_user_by_email(self, email: str) -> dict[str, Any] | None: ...

    def issue_status(self, key: str) -> dict[str, Any]: ...

    def transitions(self, key: str) -> list[dict[str, Any]]: ...

    def create_issue(self, fields: dict[str, Any]) -> str: ...

    def update_issue(self, card_id: str, fields: dict[str, Any]) -> None: ...

    def transition(self, card_id: str, transition_id: str) -> None: ...

    def add_comment(self, card_id: str, text: str) -> None: ...

    def assign_issue(self, card_id: str, account_id: str) -> None: ...

    def add_labels(self, card_id: str, labels: list[str]) -> None: ...
