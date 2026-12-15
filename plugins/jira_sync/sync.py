"""Motor de sincronización GRAPH <-> Jira y CLI (`py -3 -m integrations.jira`).

Cada sincronización tiene dos fases:

1. **Lectura del tablero** (gate 2f1dddb7, T-20261204-003). Busca todo lo que está a
   nombre del usuario y los issues del espejo:
   - si una tarjeta tiene en Jira otro estado que en el backlog (y el backlog no
     cambió), agrega una nota `Jira: ...` a la tarea. No cambia el estado local ni
     revierte la tarjeta: el backlog local manda.
   - si un issue a nombre del usuario no está en el backlog, lo importa a tasks.md
     con ID estable (en otros espacios queda de solo lectura).
2. **Escritura del espejo** (gates deaa3c82 y e5acb67b):
   - cada tarea con ID estable es un issue con labels `graph` y `graph-<ID>`; con
     `parent` se crea como subtarea;
   - título y descripción (por secciones de la plantilla) se actualizan cuando
     cambia la redacción en tasks.md;
   - el estado se mueve por categoría (new / indeterminate / done) solo cuando
     cambia en tasks.md;
   - notas, motivo de #skip y líneas de progress.md se suben como comentarios
     una sola vez.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

from .backlog import (
    CLOSED_STATES,
    DONE,
    IN_PROGRESS,
    JIRA_KEY_PATTERN,
    PENDING,
    PULL_NOTE_PREFIX,
    SKIPPED,
    TASK_ID_PATTERN,
    BacklogTask,
    add_task_note,
    insert_task,
    next_task_id,
    one_line,
    parse_tasks,
    progress_by_task,
    render_task_block,
    split_list,
)
from .client import JiraClient, JiraError, adf_blocks, adf_to_text
from .config import PROJECT_ROOT, JiraConfig
from .adapters.contracts import CardProvider

SESSIONS_DIR = PROJECT_ROOT / ".agents" / "graph" / "sessions"
TASKS_FILE = SESSIONS_DIR / "tasks.md"
PROGRESS_FILE = SESSIONS_DIR / "progress.md"
STATE_FILE = SESSIONS_DIR / "jira-map.json"
RUNTIME_DIR = PROJECT_ROOT / ".tmp" / "jira-sync"
LOG_FILE = PROJECT_ROOT / "logs" / "jira-sync.log"

CATEGORY_BY_STATE = {PENDING: "new", IN_PROGRESS: "indeterminate", DONE: "done", SKIPPED: "done"}
STATE_BY_CATEGORY = {"new": PENDING, "indeterminate": IN_PROGRESS, "done": DONE}
CATEGORY_LABEL = {"new": "Por hacer", "indeterminate": "En curso", "done": "Listo"}
STATE_LABEL = {PENDING: "pendiente", IN_PROGRESS: "en curso", DONE: "completada", SKIPPED: "salteada"}
BASE_LABEL = "graph"
SKIPPED_LABEL = "graph-skipped"
PREFERRED_ISSUE_TYPES = ("task", "tarea")
PREFERRED_SUBTASK_TYPES = ("subtask", "subtarea", "sub-task")
PULL_FIELDS = ["summary", "status", "labels", "issuetype", "parent", "project", "description", "assignee"]
NOTED_KEY = {"status": "jira_noted", "assignee": "assignee_noted"}
DEFAULT_ASSIGNEE_LABEL = "usuario por defecto"

# Plantilla de tarea (.agents/graph/templates/task-template.md) -> secciones de la descripción en Jira.
SECTION_FIELDS = (
    ("context", "Contexto"),
    ("goal", "Objetivo"),
    ("scope", "Alcance"),
    ("out_of_scope", "Fuera de alcance"),
    ("decisions", "Decisiones"),
    ("acceptance", "Criterios de aceptación"),
    ("questions", "Preguntas abiertas"),
    ("description", "Descripción"),
    ("original", "Pedido original"),
)
LIST_FIELDS = frozenset({"scope", "out_of_scope", "decisions", "acceptance", "questions"})
DETAIL_FIELDS = (
    ("assignee", "Responsable"),
    ("type", "Tipo"),
    ("priority", "Prioridad"),
    ("requires", "Depende de"),
    ("parent", "Tarea padre"),
    ("path", "Ruta"),
    ("gate", "Gate"),
)


def issue_label(task_id: str) -> str:
    return f"graph-{task_id.upper()}"


def issue_summary(task: BacklogTask) -> str:
    return f"[{task.id}] {task.title}"[:255]


def assignee_spec(task: BacklogTask) -> str:
    """Responsable pedido en tasks.md (email en minúsculas); vacío = usuario por defecto."""
    return task.metadata.get("assignee", "").strip().lower()


def build_description(task: BacklogTask) -> dict[str, Any]:
    blocks: list[tuple[str, Any]] = []
    for key, label in SECTION_FIELDS:
        value = task.metadata.get(key, "").strip()
        if value:
            blocks.append(("heading", label))
            blocks.append(("bullets", split_list(value)) if key in LIST_FIELDS else ("paragraph", value))
    details = [f"{label}: {task.metadata[key]}" for key, label in DETAIL_FIELDS if task.metadata.get(key, "").strip()]
    if details:
        blocks += [("heading", "Datos"), ("bullets", details)]
    blocks.append(("paragraph", f"Tarea {task.id} del backlog GRAPH. Fuente de verdad: .agents/graph/sessions/tasks.md; este issue se sincroniza automáticamente."))
    return adf_blocks(blocks)


def content_fingerprint(summary: str, description: dict[str, Any]) -> str:
    payload = json.dumps({"summary": summary, "description": description}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(payload.encode("utf-8")).hexdigest()[:16]


def _fingerprint(kind: str, text: str) -> str:
    return f"{kind}:" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def select_issue_type(issue_types: list[dict[str, Any]], wanted: str | None) -> dict[str, Any] | None:
    candidates = [item for item in issue_types if not item.get("subtask")]
    if wanted:
        return next((item for item in candidates if str(item.get("name", "")).casefold() == wanted.casefold()), None)
    for name in PREFERRED_ISSUE_TYPES:
        match = next((item for item in candidates if str(item.get("name", "")).casefold() == name), None)
        if match:
            return match
    return next((item for item in candidates if item.get("hierarchyLevel") == 0), candidates[0] if candidates else None)


def select_subtask_type(issue_types: list[dict[str, Any]]) -> dict[str, Any] | None:
    candidates = [item for item in issue_types if item.get("subtask")]
    for name in PREFERRED_SUBTASK_TYPES:
        match = next((item for item in candidates if str(item.get("name", "")).casefold() == name), None)
        if match:
            return match
    return candidates[0] if candidates else None


def _category(status: dict[str, Any]) -> str:
    return str((status.get("statusCategory") or {}).get("key") or "")


def _pick_transition(options: list[dict[str, Any]], category: str, preferred_name: str | None) -> dict[str, Any] | None:
    if preferred_name:
        named = next((item for item in options if str((item.get("to") or {}).get("name", "")).casefold() == preferred_name.casefold()), None)
        if named:
            return named
    return next((item for item in options if _category(item.get("to") or {}) == category), None)


@dataclass
class Action:
    task_id: str
    kind: str
    detail: str


@dataclass
class SyncReport:
    dry_run: bool
    actions: list[Action] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    skipped_historical: list[str] = field(default_factory=list)

    def add(self, task_id: str, kind: str, detail: str) -> None:
        self.actions.append(Action(task_id, kind, detail))

    def count(self, kind: str) -> int:
        return sum(1 for action in self.actions if action.kind == kind)

    def lines(self) -> list[str]:
        prefix = "[simulación] " if self.dry_run else ""
        out = [f"{prefix}{action.task_id}: {action.detail}" for action in self.actions]
        if self.skipped_historical:
            out.append(
                f"{prefix}{len(self.skipped_historical)} tareas ya cerradas antes de la primera sincronización no se suben "
                "(usá --backfill para incluirlas)."
            )
        out += [f"Aviso: {warning}" for warning in self.warnings]
        if not self.actions and not self.warnings:
            out.append("Jira y tasks.md ya están al día.")
        return out


class SyncState:
    """Mapeo persistente T-ID -> issue Jira (`jira-map.json`, versionado, sin secretos)."""

    def __init__(self, path: Path, data: dict[str, Any] | None = None) -> None:
        self.path = path
        self.data = data if data is not None else {"version": 1, "projects": {}}

    @classmethod
    def load(cls, path: Path) -> "SyncState":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return cls(path)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            data = None
        if not isinstance(data, dict) or not isinstance(data.get("projects"), dict):
            raise JiraError("invalid_state", f"No se pudo leer {path.name}; revisalo antes de sincronizar para no duplicar issues.")
        return cls(path, data)

    def project(self, key: str) -> dict[str, Any] | None:
        return self.data["projects"].get(key)

    def init_project(
        self,
        key: str,
        baseline_closed: set[str],
        *,
        site: str = "",
        cloud_id: str = "",
    ) -> dict[str, Any]:
        return self.data["projects"].setdefault(
            key,
            {
                "baseline_closed": sorted(baseline_closed),
                "issues": {},
                "site": site,
                "cloud_id": cloud_id,
            },
        )

    def reinitialize_project(self, key: str, *, site: str, cloud_id: str, backup_dir: Path) -> Path | None:
        """Respalda y vacía solo el mapping del proyecto antes de cambiar de sitio."""
        project = self.data["projects"].get(key)
        backup: Path | None = None
        if project is not None:
            backup_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            backup = backup_dir / f"jira-map-{key.lower()}-before-oauth-{stamp}.json"
            backup.write_text(json.dumps({"version": self.data.get("version", 1), "projects": {key: project}}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.data["projects"][key] = {"baseline_closed": [], "issues": {}, "site": site, "cloud_id": cloud_id}
        return backup

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(self.path.name + ".tmp")
        temporary.write_text(json.dumps(self.data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(temporary, self.path)


@dataclass
class ImportItem:
    key: str
    project: str
    state: str
    title: str
    metadata: dict[str, str]
    parent_key: str | None = None


@dataclass
class PullPlan:
    notes: list[tuple[str, str, str, str]] = field(default_factory=list)  # (task_id, nota, tipo, valor visto)
    cleared: list[tuple[str, str]] = field(default_factory=list)  # (task_id, tipo)
    imports: list[ImportItem] = field(default_factory=list)

    def changes_text(self) -> bool:
        return bool(self.notes or self.imports)

    def empty(self) -> bool:
        return not (self.notes or self.cleared or self.imports)


def apply_pull(text: str, plan: PullPlan, known_keys: dict[str, str], day: str) -> tuple[str, dict[str, str]]:
    """Aplica el plan sobre el texto actual de tasks.md. Los IDs nuevos se asignan acá, sobre el texto fresco."""
    for task_id, note, _kind, _seen in plan.notes:
        text = add_task_note(text, task_id, note)
    assigned: dict[str, str] = {}
    known = dict(known_keys)
    for item in plan.imports:
        task_id = next_task_id(text, day)
        metadata = {"id": task_id, **item.metadata}
        if item.parent_key:
            metadata["parent"] = known.get(item.parent_key, item.parent_key)
        mark = "x" if item.state == DONE else " "
        section = "en curso" if item.state == IN_PROGRESS else "pendientes"
        text = insert_task(text, section, render_task_block(mark, item.title, metadata))
        assigned[item.key] = task_id
        known[item.key] = task_id
    return text, assigned


class JiraSync:
    def __init__(
        self,
        config: JiraConfig,
        client: CardProvider,
        state: SyncState,
        *,
        dry_run: bool = False,
        backfill: bool = False,
        only: set[str] | None = None,
        today: date | None = None,
    ) -> None:
        self.config = config
        self.client = client
        self.state = state
        self.dry_run = dry_run
        self.backfill = backfill
        self.only = {task_id.upper() for task_id in only} if only else None
        self.today = today or date.today()
        self._issue_types: list[dict[str, Any]] | None = None
        self._type_ids: dict[str, str] = {}
        self._default_account: str | None = None
        self._accounts: dict[str, str | None] = {}

    # --- estado persistente ------------------------------------------------
    def _project_state(self, tasks: list[BacklogTask]) -> dict[str, Any]:
        project = self.state.project(self.config.project_key)
        if project is None:
            project = self.state.init_project(
                self.config.project_key,
                {task.id for task in tasks if task.state in CLOSED_STATES},
                site=self.config.base_url,
                cloud_id=self.config.cloud_id,
            )
            self._save()
        elif self.config.auth_mode == "oauth":
            stored_site = str(project.get("site") or "")
            if project.get("issues") and not stored_site:
                raise JiraError(
                    "state_needs_reconcile",
                    "jira-map.json tiene mappings históricos sin sitio; ejecutá `py -3 -m integrations.jira --reinitialize-site` antes de sincronizar.",
                )
            if stored_site and stored_site.casefold() != self.config.base_url.casefold():
                raise JiraError(
                    "state_site_mismatch",
                    "jira-map.json pertenece a otro sitio Jira; ejecutá `py -3 -m integrations.jira --reinitialize-site` antes de sincronizar.",
                )
        project.setdefault("issues", {})
        return project

    def known_keys(self) -> dict[str, str]:
        project = self.state.project(self.config.project_key) or {}
        return {entry["key"]: task_id for task_id, entry in (project.get("issues") or {}).items() if entry.get("key")}

    def _save(self) -> None:
        if not self.dry_run:
            self.state.save()

    # --- fase 1: lectura del tablero -----------------------------------------
    def pull(self, text: str, report: SyncReport) -> PullPlan:
        plan = PullPlan()
        tasks = {task.id: task for task in parse_tasks(text)}
        issues = self._project_state(list(tasks.values()))["issues"]
        by_key = self.known_keys()
        jql = (
            f'assignee = currentUser() OR reporter = currentUser() OR (project = "{self.config.project_key}" '
            f'AND labels = "{BASE_LABEL}") ORDER BY created ASC'
        )
        for issue in self.client.search(jql, PULL_FIELDS):
            key = str(issue.get("key") or "")
            fields = issue.get("fields") or {}
            if not key:
                continue
            task_id = by_key.get(key)
            if task_id is None:
                labels = [str(label).lower() for label in fields.get("labels") or []]
                if any(label.startswith("graph-t-") for label in labels):
                    continue  # issue del espejo con el mapeo perdido: lo vincula la fase de escritura por label
                item = self._import_item(key, fields)
                plan.imports.append(item)
                origin = f" (espacio {item.project}, solo lectura)" if item.project != self.config.project_key else ""
                report.add(key, "import", f"importada a tasks.md como {STATE_LABEL[item.state]}{origin} — {item.title}")
                continue
            task, entry = tasks.get(task_id), issues[task_id]
            if task is None:
                continue
            self._pull_status(key, fields, task, entry, plan, report)
            self._pull_assignee(key, fields, task, entry, plan, report)
        return plan

    def _pull_status(self, key: str, fields: dict[str, Any], task: BacklogTask, entry: dict[str, Any], plan: PullPlan, report: SyncReport) -> None:
        if entry.get("state") != task.state:
            return  # el estado cambió en el backlog: manda la fase de escritura
        status = fields.get("status") or {}
        category = _category(status)
        if not category or category == CATEGORY_BY_STATE[task.state]:
            if entry.get("jira_noted"):
                plan.cleared.append((task.id, "status"))
            return
        seen = str(status.get("name") or CATEGORY_LABEL.get(category, category))
        if entry.get("jira_noted") == seen:
            return
        note = (
            f"{PULL_NOTE_PREFIX} {key} figura en '{seen}' en el tablero; en el backlog está "
            f"{STATE_LABEL[task.state]}. Cambio hecho desde Jira ({self.today.isoformat()})"
        )
        plan.notes.append((task.id, note, "status", seen))
        report.add(task.id, "pull-note", f"{key} está en '{seen}' en Jira → nota en tasks.md (el backlog no cambia)")

    def _pull_assignee(self, key: str, fields: dict[str, Any], task: BacklogTask, entry: dict[str, Any], plan: PullPlan, report: SyncReport) -> None:
        if entry.get("origin") == "jira" or not entry.get("assignee"):
            return  # issue creado en Jira o todavía sin responsable sincronizado
        if entry.get("assignee_spec") != assignee_spec(task):
            return  # el responsable cambió en el backlog: manda la fase de escritura
        person = fields.get("assignee") or {}
        current = str(person.get("accountId") or "")
        if current == entry["assignee"]:
            if entry.get("assignee_noted"):
                plan.cleared.append((task.id, "assignee"))
            return
        seen = current or "sin asignar"
        if entry.get("assignee_noted") == seen:
            return
        name = str(person.get("displayName") or current)
        wanted = entry.get("assignee_spec") or f"el {DEFAULT_ASSIGNEE_LABEL}"
        board = f"está asignada a {name}" if current else "quedó sin persona asignada"
        note = (
            f"{PULL_NOTE_PREFIX} {key} {board} en el tablero; en el backlog el responsable es {wanted}. "
            f"Cambio hecho desde Jira ({self.today.isoformat()})"
        )
        plan.notes.append((task.id, note, "assignee", seen))
        report.add(task.id, "pull-note", f"{key} {board} en Jira → nota en tasks.md (el backlog no cambia)")

    def _import_item(self, key: str, fields: dict[str, Any]) -> ImportItem:
        project = str((fields.get("project") or {}).get("key") or key.rsplit("-", 1)[0])
        metadata = {"jira": key, "origin": "jira"}
        if project != self.config.project_key:
            metadata["jira_project"] = project
        issue_type = (fields.get("issuetype") or {}).get("name")
        if issue_type:
            metadata["jira_type"] = str(issue_type)
        description = adf_to_text(fields.get("description"))
        if description:
            metadata["context"] = one_line(description, 400)
        parent = (fields.get("parent") or {}).get("key")
        state = STATE_BY_CATEGORY.get(_category(fields.get("status") or {}), PENDING)
        return ImportItem(key, project, state, one_line(fields.get("summary") or key, 200), metadata, str(parent) if parent else None)

    def commit_pull(self, plan: PullPlan, assigned: dict[str, str], report: SyncReport) -> None:
        issues = self._project_state([])["issues"]
        for task_id, _note, kind, seen in plan.notes:
            if task_id in issues:
                issues[task_id][NOTED_KEY[kind]] = seen
        for task_id, kind in plan.cleared:
            issues.get(task_id, {}).pop(NOTED_KEY[kind], None)
        for item in plan.imports:
            task_id = assigned.get(item.key)
            if task_id:
                issues[task_id] = {"key": item.key, "state": item.state, "comments": [], "origin": "jira", "project": item.project}
        for action in report.actions:
            if action.kind == "import" and action.task_id in assigned:
                action.detail = f"{action.task_id} {action.detail}"
                action.task_id = assigned[action.task_id]
        self._save()

    # --- fase 2: escritura del espejo ------------------------------------------
    def run(self, tasks: list[BacklogTask], progress_text: str = "", report: SyncReport | None = None) -> SyncReport:
        report = report or SyncReport(dry_run=self.dry_run)
        project = self._project_state(tasks)
        baseline = set(project.get("baseline_closed") or [])
        issues: dict[str, Any] = project["issues"]
        progress = progress_by_task(progress_text) if self.config.sync_progress else {}

        # padres antes que subtareas (orden estable)
        for task in sorted(tasks, key=lambda item: 1 if item.metadata.get("parent") else 0):
            if self.only is not None and task.id not in self.only:
                continue
            entry = issues.get(task.id)
            if entry is None:
                if task.state in CLOSED_STATES and task.id in baseline and not self.backfill:
                    report.skipped_historical.append(task.id)
                    continue
                entry = self._link_or_create(task, issues, report)
                if entry is None:  # simulación de una tarea que todavía no existe en Jira
                    self._plan_new(task, issues, progress.get(task.id, []), report)
                    continue
            if entry.get("project", self.config.project_key) != self.config.project_key:
                continue  # importada de otro espacio: solo lectura
            self._sync_content(task, entry, report)
            self._sync_assignee(task, entry, report)
            self._sync_state(task, entry, report)
            self._sync_comments(task, entry, progress.get(task.id, []), report)
        return report

    def _link_or_create(self, task: BacklogTask, issues: dict[str, Any], report: SyncReport) -> dict[str, Any] | None:
        found = self.client.search_by_label(self.config.project_key, issue_label(task.id))
        if found:
            key = str(found[0].get("key"))
            entry: dict[str, Any] = {"key": key, "state": None, "comments": []}
            report.add(task.id, "link", f"ya existía en Jira como {key}; queda vinculada")
        elif self.dry_run:
            return None
        else:
            fields = self._issue_fields(task, issues, report)
            account, label = self._resolve_assignee(task, report)
            fields["assignee"] = {"accountId": account}
            try:
                key = self.client.create_issue(fields)
            except JiraError:
                if account == self._default_account_id():
                    raise
                report.warnings.append(f"{task.id}: Jira no permitió asignar a {label}; se asigna al {DEFAULT_ASSIGNEE_LABEL}.")
                account, label = self._default_account_id(), DEFAULT_ASSIGNEE_LABEL
                fields["assignee"] = {"accountId": account}
                key = self.client.create_issue(fields)
            kind = "subtarea" if "parent" in fields else "creada"
            report.add(task.id, "create", f"{kind} {key} — {task.title} (responsable: {label})")
            entry = {
                "key": key,
                "state": None,
                "comments": [],
                "content": content_fingerprint(fields["summary"], fields["description"]),
                "assignee": account,
                "assignee_spec": assignee_spec(task),
            }
        issues[task.id] = entry
        self._save()
        return entry

    def _plan_new(self, task: BacklogTask, issues: dict[str, Any], progress_lines: list[str], report: SyncReport) -> None:
        target = CATEGORY_BY_STATE[task.state]
        parent = task.metadata.get("parent", "").strip().upper()
        detail = f"se crearía{' como subtarea de ' + parent if parent else ''} — {task.title}"
        if target != "new":
            detail += f" → {CATEGORY_LABEL[target]}"
        comments = len([note for note in task.notes if not note.startswith(PULL_NOTE_PREFIX)])
        comments += (1 if task.skip_reason else 0) + (1 if progress_lines else 0)
        if comments:
            detail += f" (+{comments} comentario{'s' if comments != 1 else ''})"
        report.add(task.id, "create", detail)

    def _issue_fields(self, task: BacklogTask, issues: dict[str, Any], report: SyncReport) -> dict[str, Any]:
        fields: dict[str, Any] = {
            "project": {"key": self.config.project_key},
            "summary": issue_summary(task),
            "labels": [BASE_LABEL, issue_label(task.id)],
            "description": build_description(task),
        }
        parent_key = self._parent_key(task, issues, report)
        if parent_key:
            fields["issuetype"] = {"id": self._issue_type("subtask")}
            fields["parent"] = {"key": parent_key}
        else:
            fields["issuetype"] = {"id": self._issue_type("standard")}
        return fields

    def _parent_key(self, task: BacklogTask, issues: dict[str, Any], report: SyncReport) -> str | None:
        parent = task.metadata.get("parent", "").strip().upper()
        if not parent:
            return None
        if TASK_ID_PATTERN.fullmatch(parent):
            key = (issues.get(parent) or {}).get("key")
        elif JIRA_KEY_PATTERN.fullmatch(parent):
            key = parent
        else:
            key = None
        if not key:
            report.warnings.append(f"{task.id}: la tarea padre {parent} no está en Jira; se crea como tarea normal.")
            return None
        if key.rsplit("-", 1)[0] != self.config.project_key:
            report.warnings.append(f"{task.id}: el padre {key} es de otro espacio (Jira no admite subtareas entre espacios); se crea como tarea normal.")
            return None
        return key

    def _issue_type(self, kind: str) -> str:
        if kind not in self._type_ids:
            if self._issue_types is None:
                self._issue_types = list(self.client.project(self.config.project_key).get("issueTypes") or [])
            chosen = select_subtask_type(self._issue_types) if kind == "subtask" else select_issue_type(self._issue_types, self.config.issue_type)
            if chosen is None or not chosen.get("id"):
                wanted = "Subtarea" if kind == "subtask" else (self.config.issue_type or "Tarea/Task")
                raise JiraError("issue_type_not_found", f"El espacio {self.config.project_key} no tiene el tipo de issue '{wanted}'.")
            self._type_ids[kind] = str(chosen["id"])
        return self._type_ids[kind]

    def _sync_content(self, task: BacklogTask, entry: dict[str, Any], report: SyncReport) -> None:
        if entry.get("origin") == "jira":
            return  # el título y la descripción de un issue creado en Jira son de Jira
        summary, description = issue_summary(task), build_description(task)
        fingerprint = content_fingerprint(summary, description)
        if entry.get("content") == fingerprint:
            return
        if not self.dry_run:
            self.client.update_issue(entry["key"], {"summary": summary, "description": description})
            entry["content"] = fingerprint
            self._save()
        report.add(task.id, "update", f"{entry['key']}: título y descripción actualizados")

    # --- responsable (gate d9145787) -------------------------------------------
    def _default_account_id(self) -> str:
        if self._default_account is None:
            account = str(self.client.myself().get("accountId") or "")
            if not account:
                raise JiraError("invalid_response", "Jira no devolvió el usuario de la integración.", 502)
            self._default_account = account
        return self._default_account

    def _resolve_assignee(self, task: BacklogTask, report: SyncReport) -> tuple[str, str]:
        spec = assignee_spec(task)
        if not spec:
            return self._default_account_id(), DEFAULT_ASSIGNEE_LABEL
        if spec not in self._accounts:
            user = self.client.find_user_by_email(spec)
            self._accounts[spec] = str(user["accountId"]) if user and user.get("accountId") else None
        account = self._accounts[spec]
        if not account:
            report.warnings.append(f"{task.id}: no se encontró a {spec} en el equipo de Jira; se asigna al {DEFAULT_ASSIGNEE_LABEL}.")
            return self._default_account_id(), DEFAULT_ASSIGNEE_LABEL
        return account, spec

    def _sync_assignee(self, task: BacklogTask, entry: dict[str, Any], report: SyncReport) -> None:
        if entry.get("origin") == "jira":
            return  # la persona asignada de un issue creado en Jira es de Jira
        spec = assignee_spec(task)
        if entry.get("assignee") and entry.get("assignee_spec") == spec:
            return  # sin cambios en el backlog (respeta reasignaciones hechas en Jira)
        if self.dry_run:
            report.add(task.id, "assign", f"{entry['key']}: responsable → {spec or DEFAULT_ASSIGNEE_LABEL}")
            return
        account, label = self._resolve_assignee(task, report)
        try:
            self.client.assign_issue(entry["key"], account)
        except JiraError as exc:
            if account == self._default_account_id():
                raise
            report.warnings.append(f"{task.id}: Jira no permitió asignar a {label} ({exc}); se asigna al {DEFAULT_ASSIGNEE_LABEL}.")
            account, label = self._default_account_id(), DEFAULT_ASSIGNEE_LABEL
            self.client.assign_issue(entry["key"], account)
        entry["assignee"] = account
        entry["assignee_spec"] = spec
        entry.pop("assignee_noted", None)
        self._save()
        report.add(task.id, "assign", f"{entry['key']}: responsable → {label}")

    def _sync_state(self, task: BacklogTask, entry: dict[str, Any], report: SyncReport) -> None:
        if entry.get("state") == task.state:
            return  # sin cambios en el backlog: no se toca Jira (respeta movimientos manuales)
        key = entry["key"]
        target = CATEGORY_BY_STATE[task.state]
        preferred = self.config.status_names.get(target)
        status = self.client.issue_status(key)
        already = str(status.get("name", "")).casefold() == preferred.casefold() if preferred else _category(status) == target
        if already:
            self._mark(entry, task.state)
            return
        if self.dry_run:
            report.add(task.id, "transition", f"{key}: {status.get('name', '?')} → {CATEGORY_LABEL[target]}")
            return
        moved_to = self._transition(key, target, preferred)
        if moved_to is None:
            report.warnings.append(f"{task.id} ({key}): el workflow no permite moverla a '{CATEGORY_LABEL[target]}'.")
            return
        self._mark(entry, task.state)
        report.add(task.id, "transition", f"{key}: {status.get('name', '?')} → {moved_to}")

    def _transition(self, key: str, target: str, preferred: str | None) -> str | None:
        options = self.client.transitions(key)
        choice = _pick_transition(options, target, preferred)
        if choice is None and target == "done":
            hop = _pick_transition(options, "indeterminate", None)
            if hop is not None:  # workflows que exigen pasar por "En curso" antes de cerrar
                self.client.transition(key, str(hop["id"]))
                choice = _pick_transition(self.client.transitions(key), target, preferred)
        if choice is None:
            return None
        self.client.transition(key, str(choice["id"]))
        return str((choice.get("to") or {}).get("name") or choice.get("name") or CATEGORY_LABEL[target])

    def _mark(self, entry: dict[str, Any], state: str) -> None:
        entry["state"] = state
        entry.pop("jira_noted", None)
        self._save()

    def _sync_comments(self, task: BacklogTask, entry: dict[str, Any], progress_lines: list[str], report: SyncReport) -> None:
        key = entry["key"]
        sent: list[str] = entry.setdefault("comments", [])
        if task.state == SKIPPED and "label:skipped" not in sent:
            if not self.dry_run:
                self.client.add_labels(key, [SKIPPED_LABEL])
                sent.append("label:skipped")
                self._save()
            report.add(task.id, "label", f"{key}: etiqueta {SKIPPED_LABEL}")

        pending: list[tuple[list[str], str, str]] = []
        if task.state == SKIPPED and task.skip_reason:
            fingerprint = _fingerprint("skip", task.skip_reason)
            if fingerprint not in sent:
                pending.append(([fingerprint], f"Tarea salteada en el backlog GRAPH. Motivo: {task.skip_reason}", "motivo de salteo"))
        for note in task.notes:
            if note.startswith(PULL_NOTE_PREFIX):
                continue  # la nota vino de Jira: no se devuelve como comentario
            fingerprint = _fingerprint("note", note)
            if fingerprint not in sent:
                pending.append(([fingerprint], f"Nota del backlog GRAPH: {note}", "nota"))
        new_progress = [(fp, line) for line in progress_lines if (fp := _fingerprint("progress", line)) not in sent]
        if new_progress:
            text = "Progreso registrado en progress.md:\n" + "\n".join(f"• {line}" for _, line in new_progress)
            pending.append(([fp for fp, _ in new_progress], text, f"{len(new_progress)} línea(s) de progreso"))

        for fingerprints, text, label in pending:
            if not self.dry_run:
                self.client.add_comment(key, text)
                sent.extend(fingerprints)
                self._save()
            report.add(task.id, "comment", f"{key}: comentario con {label}")


# --- verificación de solo lectura ------------------------------------------
def run_check(config: JiraConfig, client: JiraClient) -> list[str]:
    me = client.myself()
    project = client.project(config.project_key)
    issue_types = list(project.get("issueTypes") or [])
    chosen = select_issue_type(issue_types, config.issue_type)
    subtask = select_subtask_type(issue_types)
    lines = [
        f"Conectado como: {me.get('displayName', '?')} (también es el responsable por defecto)",
        f"Sitio: {config.base_url}",
        "Autenticación: " + ("OAuth 2.0 (3LO)" if config.auth_mode == "oauth" else "API token"),
        f"Espacio: {project.get('name', '?')} ({project.get('key', config.project_key)})",
        f"Tipo de issue para tareas: {chosen.get('name') if chosen else 'NO ENCONTRADO'}",
        f"Tipo de issue para subtareas: {subtask.get('name') if subtask else 'NO ENCONTRADO'}",
        f"Lectura del tablero: {'activada' if config.sync_pull else 'desactivada (JIRA_SYNC_PULL=false)'}",
    ]
    columns: dict[str, list[str]] = {}
    for entry in client.project_statuses(config.project_key):
        for status in entry.get("statuses") or []:
            bucket = columns.setdefault(_category(status), [])
            if status.get("name") and status["name"] not in bucket:
                bucket.append(status["name"])
    for category in ("new", "indeterminate", "done"):
        lines.append(f"  {CATEGORY_LABEL[category]:<10} ← {', '.join(columns.get(category, [])) or 'sin columna'}")
    return lines


# --- concurrencia (el hook puede dispararse varias veces seguidas) ----------
class SyncLock:
    def __init__(self, directory: Path, stale_after: float = 600.0) -> None:
        self.directory = directory
        self.lock_path = directory / "sync.lock"
        self.rerun_path = directory / "sync.rerun"
        self.stale_after = stale_after
        self._held = False

    def acquire(self) -> bool:
        self.directory.mkdir(parents=True, exist_ok=True)
        for attempt in range(2):
            try:
                descriptor = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                if attempt == 0 and self._is_stale():
                    self.lock_path.unlink(missing_ok=True)
                    continue
                return False
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                handle.write(str(os.getpid()))
            self._held = True
            return True
        return False

    def _is_stale(self) -> bool:
        try:
            return time.time() - self.lock_path.stat().st_mtime > self.stale_after
        except OSError:
            return True

    def request_rerun(self) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        self.rerun_path.touch()

    def consume_rerun(self) -> bool:
        try:
            self.rerun_path.unlink()
            return True
        except FileNotFoundError:
            return False

    def release(self) -> None:
        if self._held:
            self.lock_path.unlink(missing_ok=True)
            self._held = False


# --- archivos ----------------------------------------------------------------
def _log(message: str) -> None:
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as handle:
            handle.write(f"{datetime.now().isoformat(timespec='seconds')} {message}\n")
    except OSError:
        pass


def _read(path: Path) -> str:
    try:
        with path.open(encoding="utf-8", newline="") as handle:  # conserva CRLF/LF tal cual
            return handle.read()
    except FileNotFoundError:
        return ""


def _write_tasks(plan: PullPlan, known_keys: dict[str, str], day: str) -> tuple[str, dict[str, str]]:
    """Aplica el plan sobre tasks.md releído y escribe solo si nadie lo tocó en el medio."""
    for _ in range(3):
        fresh = _read(TASKS_FILE)
        updated, assigned = apply_pull(fresh, plan, known_keys, day)
        if _read(TASKS_FILE) != fresh:
            continue
        temporary = TASKS_FILE.with_name(TASKS_FILE.name + ".jira-tmp")
        with temporary.open("w", encoding="utf-8", newline="") as handle:
            handle.write(updated)
        os.replace(temporary, TASKS_FILE)
        return updated, assigned
    raise JiraError("tasks_busy", "tasks.md cambió mientras se escribía; se reintenta en la próxima sincronización.")


def sync_once(config: JiraConfig, client: JiraClient, *, dry_run: bool, backfill: bool, only: set[str] | None, pull: bool = True) -> SyncReport:
    state = SyncState.load(STATE_FILE)
    engine = JiraSync(config, client, state, dry_run=dry_run, backfill=backfill, only=only)
    report = SyncReport(dry_run=dry_run)
    text = _read(TASKS_FILE)
    if pull and config.sync_pull:
        plan = engine.pull(text, report)
        if not plan.empty():
            day = engine.today.strftime("%Y%m%d")
            if dry_run or not plan.changes_text():
                text, assigned = apply_pull(text, plan, engine.known_keys(), day)
            else:
                text, assigned = _write_tasks(plan, engine.known_keys(), day)
            engine.commit_pull(plan, assigned, report)
    progress = _read(PROGRESS_FILE) if config.sync_progress else ""
    engine.run(parse_tasks(text), progress, report)
    if not dry_run:
        state.save()
    return report


# --- CLI ---------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:  # en pipes Windows usa cp1252: forzar UTF-8 para que los acentos no se rompan
            stream.reconfigure(errors="replace", **({} if stream.isatty() else {"encoding": "utf-8"}))
        except (AttributeError, ValueError, OSError):
            pass
    parser = argparse.ArgumentParser(prog="py -3 -m integrations.jira", description="Sincroniza el backlog GRAPH (tasks.md) con Jira.")
    parser.add_argument("--check", action="store_true", help="verifica conexión, espacio, tipos de issue y columnas sin escribir nada")
    parser.add_argument("--dry-run", action="store_true", help="muestra qué haría, sin escribir en Jira, tasks.md ni jira-map.json")
    parser.add_argument("--backfill", action="store_true", help="incluye las tareas que ya estaban cerradas antes de la primera sincronización")
    parser.add_argument("--task", action="append", default=[], metavar="T-ID", help="limita la escritura del espejo a esa tarea (repetible)")
    parser.add_argument("--no-pull", action="store_true", help="no lee el tablero (solo escribe el espejo)")
    parser.add_argument(
        "--reinitialize-site",
        action="store_true",
        help="respalda y reinicia solo el mapping del proyecto para un sitio Jira nuevo",
    )
    parser.add_argument("--quiet", action="store_true", help="modo hook: sin salida y silencioso si Jira no está configurado")
    args = parser.parse_args(argv)

    def say(line: str) -> None:
        if not args.quiet:
            print(line)

    config = JiraConfig.load()
    if args.reinitialize_site:
        if not config.base_url or not config.project_key:
            print("Para reinicializar el mapping faltan JIRA_BASE_URL y JIRA_PROJECT_KEY en .env.")
            return 2
        state = SyncState.load(STATE_FILE)
        backup = state.reinitialize_project(
            config.project_key,
            site=config.base_url,
            cloud_id=config.cloud_id,
            backup_dir=RUNTIME_DIR,
        )
        state.save()
        if backup:
            print(f"Mapping de {config.project_key} reiniciado. Respaldo local: {backup}")
        else:
            print(f"Mapping de {config.project_key} inicializado para {config.base_url}.")
        return 0
    if not config.enabled:
        say("Sincronización con Jira desactivada (JIRA_SYNC_ENABLED=false).")
        return 0
    if not config.configured:
        if args.quiet:
            return 0
        print("Jira no está configurado. Completá en .env: " + ", ".join(config.missing))
        return 2

    lock = SyncLock(RUNTIME_DIR)
    writes = not (args.check or args.dry_run)
    try:
        client = JiraClient(config)
        if args.check:
            for line in run_check(config, client):
                print(line)
            return 0
        if writes and not lock.acquire():
            lock.request_rerun()
            say("Ya hay una sincronización en curso; se repite al terminar.")
            return 0
        only = {task_id.upper() for task_id in args.task} or None
        for _ in range(3):
            report = sync_once(config, client, dry_run=args.dry_run, backfill=args.backfill, only=only, pull=not args.no_pull)
            for line in report.lines():
                say(line)
            if writes and report.actions:
                _log(f"OK {len(report.actions)} acciones: " + " | ".join(f"{a.task_id} {a.detail}" for a in report.actions))
            for warning in report.warnings:
                _log(f"AVISO {warning}")
            if not writes or not lock.consume_rerun():
                break
        return 0
    except JiraError as exc:
        _log(f"ERROR {exc.code}: {exc}")
        if not args.quiet:
            print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        lock.release()


if __name__ == "__main__":
    raise SystemExit(main())
