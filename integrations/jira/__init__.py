"""Espejo del backlog GRAPH (`.agents/graph/sessions/tasks.md`) en Jira Cloud.

`tasks.md` es la fuente de verdad; Jira es una vista. Gate de aprobación:
`.agents/graph/gates/approved/2026-12-04-jira-task-sync.yml` (deaa3c82).

Uso: `py -m integrations.jira [--check | --dry-run | --backfill | --task T-ID | --reinitialize-site]`.
OAuth: `py -m integrations.jira.oauth login`.
"""
