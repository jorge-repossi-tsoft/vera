"""Compatibility CLI that keeps VERA's historical ``integrations.jira`` entrypoint.

The implementation lives in the installable ``jira-sync`` package. This module
only translates the old VERA flags and configuration names; it intentionally
does not contain a second synchronization engine.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import shutil
from datetime import datetime
from pathlib import Path

from .config import JiraConfig


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="py -m integrations.jira",
        description="Sincroniza el backlog GRAPH de VERA mediante jira-sync.",
    )
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--backfill", action="store_true")
    parser.add_argument("--include-closed", action="store_true")
    parser.add_argument("--task", action="append", default=[], metavar="T-ID")
    parser.add_argument("--no-pull", action="store_true")
    parser.add_argument("--reinitialize-site", action="store_true")
    parser.add_argument("--quiet", action="store_true")
    return parser


def _mapping_path() -> Path:
    project_root = Path(os.environ.get("JIRA_PROJECT_ROOT") or Path.cwd()).resolve()
    value = os.environ.get("JIRA_SYNC_MAPPING_FILE", ".jira-sync/mapping.json")
    path = Path(value)
    return path if path.is_absolute() else project_root / path


def _reinitialize_mapping(config: JiraConfig) -> int:
    path = _mapping_path()
    backup = None
    if path.exists():
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = path.with_name(f"{path.stem}.backup-{stamp}{path.suffix}")
        shutil.copy2(path, backup)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": 1,
        "site": config.base_url,
        "project": config.project_key,
        "tasks": {},
    }
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)
    if backup:
        print(f"Mapping reiniciado. Respaldo local: {backup}")
    else:
        print(f"Mapping inicializado para {config.base_url} / {config.project_key}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    config = JiraConfig.load()
    if not config.enabled:
        if not args.quiet:
            print("Sincronización con Jira desactivada (JIRA_SYNC_ENABLED=false).")
        return 0
    if not config.configured:
        if args.quiet:
            return 0
        print("Jira no está configurado. Completá en .env: " + ", ".join(config.missing))
        return 2
    if args.reinitialize_site:
        return _reinitialize_mapping(config)

    external_args: list[str]
    if args.check:
        external_args = ["check"]
    else:
        external_args = ["sync"]
        if args.dry_run:
            external_args.append("--dry-run")
        if args.backfill:
            external_args.append("--backfill")
        if args.include_closed:
            external_args.append("--include-closed")
        if not args.no_pull and config.sync_pull:
            external_args.append("--pull")
        for task_id in args.task:
            external_args.extend(("--task", task_id))

    try:
        from jira_sync.cli import main as external_main
    except ModuleNotFoundError as exc:
        if exc.name == "jira_sync":
            print("Falta instalar la dependencia jira-sync (versión 0.6.0 o superior).")
            return 2
        raise

    if not args.quiet:
        return external_main(external_args)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return external_main(external_args)

