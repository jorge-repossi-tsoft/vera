import json
from pathlib import Path

from plugins.jira_sync import JiraConfig, JiraPlugin
from plugins.jira_sync.adapters import GraphMarkdownAdapter, JsonBacklogAdapter, ProjectContext


class EmptyCardProvider:
    def search_by_label(self, project_key: str, label: str) -> list[dict[str, str]]:
        return []


def test_graph_adapter_is_optional_and_reads_tasks_and_progress(tmp_path: Path) -> None:
    tasks = tmp_path / "tasks.md"
    progress = tmp_path / "progress.md"
    tasks.write_text("""# Backlog\n### Tareas pendientes\n- [ ] Integrar cards\n    - id: T-20261209-100\n""", encoding="utf-8")
    progress.write_text("- Se registró `T-20261209-100`\n", encoding="utf-8")

    adapter = GraphMarkdownAdapter(ProjectContext(tmp_path, backlog=tasks, progress=progress))

    assert adapter.name == "graph-markdown"
    assert [task.id for task in adapter.load_tasks()] == ["T-20261209-100"]
    assert adapter.progress_for("T-20261209-100")


def test_json_adapter_supports_projects_without_graph(tmp_path: Path) -> None:
    backlog = tmp_path / "backlog.json"
    backlog.write_text(json.dumps([{"id": "CARD-1", "title": "Primera card", "state": "pending", "metadata": {"type": "task"}}]), encoding="utf-8")

    adapter = JsonBacklogAdapter(ProjectContext(tmp_path, backlog=backlog))

    task = adapter.load_tasks()[0]
    assert task.id == "CARD-1"
    assert task.title == "Primera card"
    assert task.metadata["type"] == "task"


def test_plugin_dry_run_uses_custom_backlog_and_mapping_without_provider_writes(tmp_path: Path) -> None:
    backlog = tmp_path / "backlog.json"
    mapping = tmp_path / ".jira" / "mapping.json"
    backlog.write_text(json.dumps([{"id": "CARD-1", "title": "Primera card", "state": "pending"}]), encoding="utf-8")
    config = JiraConfig(base_url="https://demo.atlassian.net", email="dev@example.com", api_token="token", project_key="DEMO")
    adapter = JsonBacklogAdapter(ProjectContext(tmp_path, backlog=backlog, mapping=mapping))
    plugin = JiraPlugin(config, EmptyCardProvider(), adapter, ProjectContext(tmp_path, backlog=backlog, mapping=mapping))

    report = plugin.sync(dry_run=True)

    assert any(action.kind == "create" and action.task_id == "CARD-1" for action in report.actions)
    assert not mapping.exists()
