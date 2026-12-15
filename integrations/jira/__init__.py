"""Entrada compatible de VERA para el plugin Jira reusable.

`tasks.md` es la fuente de verdad; Jira es una vista. Gate de aprobación:
`.agents/graph/gates/approved/2026-12-04-jira-task-sync.yml` (deaa3c82).

Uso: `py -m integrations.jira [--check | --dry-run | --backfill | --task T-ID | --reinitialize-site]`.
Plugin reusable: `py -m plugins.jira_sync`.
OAuth: `py -m integrations.jira.oauth login`.
"""
