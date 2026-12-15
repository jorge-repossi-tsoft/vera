"""Entrada compatible de VERA para el paquete Jira reusable.

`tasks.md` es la fuente de verdad; Jira es una vista. Gate de aprobación:
`.agents/graph/gates/approved/2026-12-04-jira-task-sync.yml` (deaa3c82).

Uso: `py -m integrations.jira [--check | --dry-run | --backfill | --task T-ID | --reinitialize-site]`.
Implementación: paquete externo `jira-sync`; la capa local solo conserva la
compatibilidad GRAPH y los flags históricos.
OAuth: `py -m integrations.jira.oauth login`.
"""
