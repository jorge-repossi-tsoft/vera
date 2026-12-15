"""Public reusable API for the Jira sync plugin."""

from __future__ import annotations

import os
import argparse
from pathlib import Path
from typing import Iterable

from .adapters.contracts import BacklogAdapter, CardProvider, ProjectContext
from .adapters.graph import GraphMarkdownAdapter
from .adapters.json_backlog import JsonBacklogAdapter
from .client import JiraClient
from .config import JiraConfig
from .sync import JiraSync, SyncReport, SyncState, run_check


def context_from_environment(root: Path | None = None) -> ProjectContext:
    """Build project paths from environment without assuming GRAPH."""
    project_root = Path(os.getenv("JIRA_PROJECT_ROOT") or root or Path.cwd()).resolve()

    def path(name: str) -> Path | None:
        value = os.getenv(name, "").strip()
        return Path(value) if value else None

    return ProjectContext(
        root=project_root,
        backlog=path("JIRA_BACKLOG_FILE"),
        progress=path("JIRA_PROGRESS_FILE"),
        mapping=path("JIRA_MAPPING_FILE"),
        runtime=path("JIRA_RUNTIME_DIR"),
        log=path("JIRA_LOG_FILE"),
    )


def backlog_from_environment(context: ProjectContext) -> BacklogAdapter:
    """Select GRAPH or JSON without importing GRAPH in the core API."""
    format_name = os.getenv("JIRA_BACKLOG_FORMAT", "json").strip().lower()
    if format_name in {"json", "json-backlog"}:
        return JsonBacklogAdapter(context)
    return GraphMarkdownAdapter(context)


class JiraPlugin:
    """Run the reusable sync engine with a project backlog and card provider."""

    def __init__(self, config: JiraConfig, provider: CardProvider, backlog: BacklogAdapter, context: ProjectContext) -> None:
        self.config = config
        self.provider = provider
        self.backlog = backlog
        self.context = context

    @classmethod
    def from_environment(cls, *, context: ProjectContext | None = None) -> "JiraPlugin":
        project_context = context or context_from_environment()
        config = JiraConfig.load()
        return cls(config, JiraClient(config), backlog_from_environment(project_context), project_context)

    def sync(self, *, dry_run: bool = False, backfill: bool = False, only: Iterable[str] | None = None) -> SyncReport:
        tasks = list(self.backlog.load_tasks())
        progress_lines: list[str] = []
        for task in tasks:
            progress_lines.extend(f"{task.id}: {line}" for line in self.backlog.progress_for(task.id))
        state = SyncState.load(self.context.mapping_path)
        engine = JiraSync(
            self.config,
            self.provider,
            state,
            dry_run=dry_run,
            backfill=backfill,
            only=set(only) if only is not None else None,
        )
        report = engine.run(tasks, "\n".join(progress_lines))
        if not dry_run:
            state.save()
        return report


def main(argv: list[str] | None = None) -> int:
    """Run the provider/backlog-neutral CLI for an installing project."""
    import sys

    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace", **({} if stream.isatty() else {"encoding": "utf-8"}))
        except (AttributeError, ValueError, OSError):
            pass

    parser = argparse.ArgumentParser(prog="python -m plugins.jira_sync")
    parser.add_argument("--check", action="store_true", help="verify Jira without changing the backlog or mappings")
    parser.add_argument("--dry-run", action="store_true", help="show planned card operations without writing")
    parser.add_argument("--backfill", action="store_true", help="include already closed tasks in the plan")
    parser.add_argument("--task", action="append", default=[], metavar="ID", help="limit the plan to this task (repeatable)")
    args = parser.parse_args(argv)

    config = JiraConfig.load()
    if not config.enabled:
        print("Jira sync disabled (JIRA_SYNC_ENABLED=false).")
        return 0
    if not config.configured:
        print("Jira is not configured: " + ", ".join(config.missing))
        return 2

    plugin = JiraPlugin.from_environment()
    if args.check:
        for line in run_check(config, plugin.provider):
            print(line)
        return 0

    report = plugin.sync(dry_run=args.dry_run, backfill=args.backfill, only=args.task or None)
    for line in report.lines():
        print(line)
    return 0
