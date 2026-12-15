from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import jira_sync
from jira_sync import JiraCloudConfig
from jira_sync.adapters import GraphMarkdownAdapter

from integrations.jira.external import main


class JiraSyncConsumerTest(unittest.TestCase):
    def test_vera_consumes_the_installable_package(self) -> None:
        self.assertEqual(jira_sync.__version__, "0.6.0")

    def test_graph_adapter_preserves_vera_ids_and_historical_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sessions = root / ".agents" / "graph" / "sessions"
            sessions.mkdir(parents=True)
            (sessions / "tasks.md").write_text(
                "# Tasks\n\n"
                "- [ ] Modo detectado: greenfield\n\n"
                "### Tareas pendientes\n"
                "- [ ] Tarea abierta\n    - id: T-20261215-001\n\n"
                "### Tareas completadas\n"
                "- [x] Tarea abierta\n    - id: T-20261215-001\n",
                encoding="utf-8",
            )
            (sessions / "progress.md").write_text("# Progress\n", encoding="utf-8")

            tasks = GraphMarkdownAdapter(root).load_tasks()

            self.assertEqual([task.id for task in tasks], ["T-20261215-001"])
            self.assertEqual(tasks[0].state.value, "done")

    def test_legacy_cli_translates_to_external_sync(self) -> None:
        values = {
            "JIRA_BASE_URL": "https://demo.atlassian.net",
            "JIRA_PROJECT_KEY": "VERA",
            "JIRA_EMAIL": "dev@example.com",
            "JIRA_API_TOKEN": "test-token",
            "JIRA_AUTH_MODE": "api_token",
            "JIRA_SYNC_ENABLED": "true",
            "JIRA_SYNC_PULL": "false",
        }
        with patch.dict(os.environ, values, clear=False), patch("jira_sync.cli.main", return_value=0) as runner:
            result = main(["--dry-run", "--backfill", "--task", "T-20261215-001", "--no-pull"])

        self.assertEqual(result, 0)
        runner.assert_called_once_with(["sync", "--dry-run", "--backfill", "--task", "T-20261215-001"])

    def test_external_config_reads_vera_dotenv_without_pythonpath(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".env").write_text(
                "JIRA_BASE_URL=https://demo.atlassian.net\n"
                "JIRA_PROJECT_KEY=VERA\n"
                "JIRA_API_TOKEN=test-token\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True), patch("jira_sync.config.Path.cwd", return_value=root):
                config = JiraCloudConfig.from_environment()

        self.assertEqual(config.base_url, "https://demo.atlassian.net")
        self.assertEqual(config.project_key, "VERA")


if __name__ == "__main__":
    unittest.main()
