import io
import json
import re
import urllib.error
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from integrations.jira import sync as sync_module
from integrations.jira.backlog import DONE, IN_PROGRESS, PENDING, SKIPPED, add_task_note, insert_task, next_task_id, parse_tasks, progress_by_task
from integrations.jira.client import JiraClient, JiraError, adf_to_text
from integrations.jira.config import JiraConfig, normalize_base_url
from integrations.jira.hook import should_sync
from integrations.jira.sync import JiraSync, SyncReport, SyncState, apply_pull

TOKEN = "secret-token-123"
TODAY = date(2026, 12, 5)

TASKS_MD = """# Tasks

## Instalación del patrón (marcar al hacer template-ia)
- [ ] Modo detectado: greenfield

## Backlog del proyecto
### Tareas pendientes
- [x] Fase vieja cerrada
    - id: T-20261201-001
    - type: phase-0
- [ ] Integrar Jira
    - id: T-20261204-002
    - priority: high
    - path: integrations/jira/
    - note: revisar columnas en español (2026-12-04)
- [ ] <tarea 1>
    - id: T-YYYYMMDD-001
    - type: page

### Tareas en curso
- [ ] Armar tablero
    - id: T-20261204-003

### Tareas completadas (referenciar en `progress.md`)
- [x] Fase vieja cerrada
    - id: T-20261201-001
- [x] Fase vieja cerrada - resumen sin metadata

### Tareas salteadas (con motivo)
- [-] Probar Trello - motivo: no se usa (2026-12-04)
    - id: T-20261204-004
- [-] <tarea salteada> - motivo: <por qué se salteó> (<fecha>)
"""

PROGRESS_MD = """# Progress
- Se registró `T-20261204-002`: integración con Jira.
- Se preparó la propuesta para `T-20261204-002` y `T-20261204-003`.
- Línea sin ID.
"""

STATUSES = {
    "new": {"name": "Por hacer", "statusCategory": {"key": "new"}},
    "indeterminate": {"name": "En curso", "statusCategory": {"key": "indeterminate"}},
    "done": {"name": "Listo", "statusCategory": {"key": "done"}},
}
TYPE_NAMES = {"1": "Subtask", "2": "Epic", "3": "Historia", "4": "Tarea"}


class FakeJira:
    """Jira Cloud mínimo en memoria: varios espacios, búsqueda JQL, issues, subtareas, transiciones y comentarios."""

    def __init__(self) -> None:
        self.issues: dict[str, dict] = {}
        self.calls: list[tuple[str, str, object]] = []
        self._counters: dict[str, int] = {}
        self.users = {
            "a1": {"accountId": "a1", "displayName": "Tester", "emailAddress": "dev@example.com", "accountType": "atlassian", "active": True},
            "a2": {"accountId": "a2", "displayName": "Ana", "emailAddress": "ana@example.com", "accountType": "atlassian", "active": True},
            "a3": {"accountId": "a3", "displayName": "Beto", "emailAddress": "beto@example.com", "accountType": "atlassian", "active": True},
        }
        self.unassignable: set[str] = set()

    def add_issue(self, project="VERA", summary="Tarea manual", status="new", type_id="4", parent=None, labels=None, mine=True, description=None, assignee=None) -> str:
        self._counters[project] = self._counters.get(project, 0) + 1
        key = f"{project}-{self._counters[project]}"
        self.issues[key] = {
            "project": project, "summary": summary, "labels": list(labels or []), "type": type_id, "status": status,
            "comments": [], "parent": parent, "description": description, "mine": mine, "assignee": assignee,
        }
        return key

    def __call__(self, request, _timeout):
        method = request.get_method()
        url = urlparse(request.full_url)
        path = url.path.removeprefix("/rest/api/3/")
        body = json.loads(request.data) if request.data else None
        self.calls.append((method, path, body))
        assert request.get_header("Authorization", "").startswith("Basic ")
        result = self._route(method, path, body, parse_qs(url.query))
        return 200, (json.dumps(result).encode() if result is not None else b"")

    def _check_assignable(self, account_id: str | None) -> None:
        if account_id in self.unassignable:
            payload = json.dumps({"errors": {"assignee": f"User '{account_id}' cannot be assigned issues."}}).encode()
            raise urllib.error.HTTPError("https://demo.atlassian.net", 400, "Bad Request", {}, io.BytesIO(payload))

    def _as_search(self, key: str) -> dict:
        issue = self.issues[key]
        return {
            "key": key,
            "fields": {
                "summary": issue["summary"], "status": STATUSES[issue["status"]], "labels": issue["labels"],
                "issuetype": {"name": TYPE_NAMES[issue["type"]]}, "parent": {"key": issue["parent"]} if issue["parent"] else None,
                "project": {"key": issue["project"]}, "description": issue["description"],
                "assignee": {k: self.users[issue["assignee"]][k] for k in ("accountId", "displayName")} if issue["assignee"] else None,
            },
        }

    def _route(self, method, path, body, query):
        if (method, path) == ("GET", "myself"):
            return self.users["a1"]
        if (method, path) == ("GET", "user/search"):
            wanted = query["query"][0].lower()
            return [user for user in self.users.values() if wanted in user["emailAddress"]]
        if (method, path) == ("GET", "project/VERA"):
            return {"key": "VERA", "name": "VERA", "issueTypes": [
                {"id": "1", "name": "Subtask", "subtask": True, "hierarchyLevel": -1},
                {"id": "2", "name": "Epic", "subtask": False, "hierarchyLevel": 1},
                {"id": "3", "name": "Historia", "subtask": False, "hierarchyLevel": 0},
                {"id": "4", "name": "Tarea", "subtask": False, "hierarchyLevel": 0},
            ]}
        if (method, path) == ("GET", "project/VERA/statuses"):
            return [{"name": "Task", "statuses": list(STATUSES.values())}]
        if (method, path) == ("POST", "search/jql"):
            jql = body["jql"]
            if "currentUser()" in jql:
                keys = [k for k, i in self.issues.items() if i["mine"] or (i["project"] == "VERA" and "graph" in i["labels"])]
            else:
                label = re.search(r'labels = "([^"]+)"', jql).group(1)
                keys = [k for k, i in self.issues.items() if label in i["labels"]]
            return {"issues": [self._as_search(k) for k in keys], "isLast": True}
        if (method, path) == ("POST", "issue"):
            fields = body["fields"]
            assignee = (fields.get("assignee") or {}).get("accountId")
            self._check_assignable(assignee)
            key = self.add_issue(
                project=fields["project"]["key"], summary=fields["summary"], type_id=fields["issuetype"]["id"],
                parent=(fields.get("parent") or {}).get("key"), labels=fields["labels"], description=fields["description"],
                assignee=assignee,
            )
            return {"id": key, "key": key}
        match = re.fullmatch(r"issue/([A-Z]+-\d+)(/transitions|/comment|/assignee)?", path)
        if match:
            issue = self.issues[match.group(1)]
            suffix = match.group(2)
            if method == "PUT" and suffix == "/assignee":
                self._check_assignable(body["accountId"])
                issue["assignee"] = body["accountId"]
                return None
            if method == "GET" and suffix is None:
                return {"fields": {"status": STATUSES[issue["status"]]}}
            if method == "GET" and suffix == "/transitions":
                return {"transitions": [{"id": f"t-{cat}", "name": STATUSES[cat]["name"], "to": STATUSES[cat]} for cat in STATUSES if cat != issue["status"]]}
            if method == "POST" and suffix == "/transitions":
                issue["status"] = body["transition"]["id"].removeprefix("t-")
                return None
            if method == "POST" and suffix == "/comment":
                issue["comments"].append(adf_to_text(body["body"]))
                return {"id": "c1"}
            if method == "PUT" and suffix is None:
                if "fields" in body:
                    issue.update({k: v for k, v in body["fields"].items() if k in {"summary", "description"}})
                if "update" in body:
                    issue["labels"] += [item["add"] for item in body["update"]["labels"]]
                return None
        raise AssertionError(f"ruta no simulada: {method} {path}")

    def writes(self):
        return [call for call in self.calls if call[0] in {"POST", "PUT"} and call[1] != "search/jql"]

    def writes_to(self, key: str):
        return [call for call in self.writes() if call[1].startswith(f"issue/{key}")]


def _config(**overrides) -> JiraConfig:
    values = {"base_url": "https://demo.atlassian.net", "email": "dev@example.com", "api_token": TOKEN, "project_key": "VERA"}
    values.update(overrides)
    return JiraConfig(**values)


def _engine(fake: FakeJira, state_path: Path, **options) -> JiraSync:
    config = options.pop("config", _config())
    return JiraSync(config, JiraClient(config, transport=fake), SyncState.load(state_path), today=TODAY, **options)


def _full_sync(fake: FakeJira, state_path: Path, text: str, progress: str = "", **options) -> tuple[str, SyncReport]:
    """Lo mismo que sync_once, en memoria: lectura del tablero + escritura del espejo."""
    engine = _engine(fake, state_path, **options)
    report = SyncReport(dry_run=engine.dry_run)
    plan = engine.pull(text, report)
    text, assigned = apply_pull(text, plan, engine.known_keys(), TODAY.strftime("%Y%m%d"))
    engine.commit_pull(plan, assigned, report)
    engine.run(parse_tasks(text), progress, report)
    return text, report


def _by_task(fake: FakeJira) -> dict[str, dict]:
    result = {}
    for issue in fake.issues.values():
        match = re.match(r"\[(T-\d{8}-\d+)\]", issue["summary"])
        if match:
            result[match.group(1)] = issue
    return result


# --- backlog -------------------------------------------------------------------
def test_parse_tasks_reads_states_ids_notes_and_ignores_placeholders() -> None:
    tasks = {task.id: task for task in parse_tasks(TASKS_MD)}

    assert set(tasks) == {"T-20261201-001", "T-20261204-002", "T-20261204-003", "T-20261204-004"}
    assert tasks["T-20261201-001"].state == DONE
    assert tasks["T-20261204-002"].state == PENDING
    assert tasks["T-20261204-002"].notes == ["revisar columnas en español (2026-12-04)"]
    assert tasks["T-20261204-002"].metadata["priority"] == "high"
    assert tasks["T-20261204-003"].state == IN_PROGRESS
    assert tasks["T-20261204-004"].state == SKIPPED
    assert tasks["T-20261204-004"].title == "Probar Trello"
    assert tasks["T-20261204-004"].skip_reason == "no se usa"


def test_parse_tasks_merges_duplicated_ids_preferring_the_closed_state() -> None:
    text = "### Tareas pendientes\n- [ ] Algo\n    - id: T-20261204-009\n### Tareas completadas\n- [x] Algo\n    - id: T-20261204-009\n"

    tasks = parse_tasks(text)

    assert len(tasks) == 1 and tasks[0].state == DONE


def test_progress_lines_are_grouped_by_task_id_without_markdown() -> None:
    grouped = progress_by_task(PROGRESS_MD)

    assert grouped["T-20261204-002"] == ["Se registró T-20261204-002: integración con Jira.", "Se preparó la propuesta para T-20261204-002 y T-20261204-003."]
    assert grouped["T-20261204-003"] == ["Se preparó la propuesta para T-20261204-002 y T-20261204-003."]


def test_backlog_writers_keep_crlf_and_place_blocks_in_their_section() -> None:
    text = TASKS_MD.replace("\n", "\r\n")

    text = add_task_note(text, "T-20261204-002", "Jira: algo")
    text = insert_task(text, "en curso", ["- [ ] Importada", "    - id: T-20261205-001"])

    assert "\n" not in text.replace("\r\n", "")
    tasks = {task.id: task for task in parse_tasks(text)}
    assert tasks["T-20261204-002"].notes[-1] == "Jira: algo"
    assert tasks["T-20261205-001"].state == IN_PROGRESS
    assert next_task_id(text, "20261205") == "T-20261205-002"


# --- escritura del espejo ----------------------------------------------------------
def test_first_sync_creates_open_tasks_and_leaves_history_out(tmp_path: Path) -> None:
    fake = FakeJira()

    report = _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), PROGRESS_MD)

    issues = _by_task(fake)
    assert set(issues) == {"T-20261204-002", "T-20261204-003"}
    assert issues["T-20261204-002"]["labels"] == ["graph", "graph-T-20261204-002"]
    assert issues["T-20261204-002"]["type"] == "4"  # "Tarea", no Historia ni Epic
    assert issues["T-20261204-002"]["status"] == "new"
    assert issues["T-20261204-003"]["status"] == "indeterminate"
    assert sorted(report.skipped_historical) == ["T-20261201-001", "T-20261204-004"]
    saved = json.loads((tmp_path / "map.json").read_text(encoding="utf-8"))["projects"]["VERA"]
    assert saved["issues"]["T-20261204-002"]["key"].startswith("VERA-")
    assert saved["baseline_closed"] == ["T-20261201-001", "T-20261204-004"]


def test_second_push_is_idempotent_and_makes_no_calls(tmp_path: Path) -> None:
    fake = FakeJira()
    _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), PROGRESS_MD)
    calls_after_first = len(fake.calls)

    report = _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), PROGRESS_MD)

    assert len(fake.issues) == 2
    assert len(fake.calls) == calls_after_first
    assert report.actions == []
    assert report.lines()[-1] == "Jira y tasks.md ya están al día."
    assert "--backfill" in report.lines()[0]


def test_lost_map_links_existing_issue_by_label_instead_of_duplicating(tmp_path: Path) -> None:
    fake = FakeJira()
    _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), PROGRESS_MD)
    (tmp_path / "map.json").unlink()

    report = _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), PROGRESS_MD)

    assert len(fake.issues) == 2
    assert report.count("link") == 2 and report.count("create") == 0


def test_completing_a_task_moves_it_to_the_done_category(tmp_path: Path) -> None:
    fake = FakeJira()
    _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), PROGRESS_MD)
    completed = TASKS_MD.replace("- [ ] Integrar Jira", "- [x] Integrar Jira")

    report = _engine(fake, tmp_path / "map.json").run(parse_tasks(completed), PROGRESS_MD)

    assert _by_task(fake)["T-20261204-002"]["status"] == "done"
    assert any("→ Listo" in action.detail for action in report.actions)


def test_manual_move_in_jira_is_not_reverted(tmp_path: Path) -> None:
    fake = FakeJira()
    _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), PROGRESS_MD)
    _by_task(fake)["T-20261204-002"]["status"] = "indeterminate"  # el usuario arrastró la tarjeta

    _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), PROGRESS_MD)

    assert _by_task(fake)["T-20261204-002"]["status"] == "indeterminate"


def test_notes_and_progress_become_comments_only_once(tmp_path: Path) -> None:
    fake = FakeJira()
    _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), PROGRESS_MD)
    more_progress = PROGRESS_MD + "- Se ejecutó T-20261204-002 con 10 tests verdes.\n"

    _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), more_progress)

    comments = _by_task(fake)["T-20261204-002"]["comments"]
    assert len(comments) == 3
    assert comments[0] == "Nota del backlog GRAPH: revisar columnas en español (2026-12-04)"
    assert "Se registró T-20261204-002" in comments[1]
    assert "10 tests verdes" in comments[2] and "Se registró" not in comments[2]


def test_skipping_a_synced_task_closes_it_with_label_and_reason(tmp_path: Path) -> None:
    fake = FakeJira()
    _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), "")
    skipped = TASKS_MD.replace("- [ ] Armar tablero\n    - id: T-20261204-003\n", "") + (
        "- [-] Armar tablero - motivo: lo resolvió Jira solo (2026-12-05)\n    - id: T-20261204-003\n"
    )

    _engine(fake, tmp_path / "map.json").run(parse_tasks(skipped), "")

    issue = _by_task(fake)["T-20261204-003"]
    assert issue["status"] == "done"
    assert "graph-skipped" in issue["labels"]
    assert issue["comments"] == ["Tarea salteada en el backlog GRAPH. Motivo: lo resolvió Jira solo"]


def test_dry_run_never_writes_to_jira_or_to_the_map(tmp_path: Path) -> None:
    fake = FakeJira()

    report = _engine(fake, tmp_path / "map.json", dry_run=True).run(parse_tasks(TASKS_MD), PROGRESS_MD)

    assert fake.writes() == []
    assert not (tmp_path / "map.json").exists()
    assert report.count("create") == 2
    assert all(line.startswith("[simulación]") for line in report.lines()[:2])


def test_backfill_includes_tasks_closed_before_the_first_sync(tmp_path: Path) -> None:
    fake = FakeJira()

    _engine(fake, tmp_path / "map.json", backfill=True).run(parse_tasks(TASKS_MD), PROGRESS_MD)

    issues = _by_task(fake)
    assert issues["T-20261201-001"]["status"] == "done"
    assert issues["T-20261204-004"]["status"] == "done"
    assert "graph-skipped" in issues["T-20261204-004"]["labels"]


def test_progress_comments_can_be_disabled(tmp_path: Path) -> None:
    fake = FakeJira()

    _engine(fake, tmp_path / "map.json", config=_config(sync_progress=False)).run(parse_tasks(TASKS_MD), PROGRESS_MD)

    assert _by_task(fake)["T-20261204-003"]["comments"] == []


# --- formato profesional (T-20261204-004) ----------------------------------------
FORMATTED = TASKS_MD.replace(
    "    - path: integrations/jira/\n",
    "    - path: integrations/jira/\n"
    "    - context: Hoy no hay espejo en Jira.\n"
    "    - goal: Ver el backlog en el tablero.\n"
    "    - scope: Crear issues | Mover estados\n"
    "    - acceptance: Cuando creo una tarea → aparece en Jira | Sincronizar dos veces no duplica\n"
    "    - original: quiero ver las tareas en jira\n",
)


def test_description_uses_template_sections_with_bullets(tmp_path: Path) -> None:
    fake = FakeJira()

    _engine(fake, tmp_path / "map.json").run(parse_tasks(FORMATTED), "")

    description = _by_task(fake)["T-20261204-002"]["description"]
    headings = [block["content"][0]["text"] for block in description["content"] if block["type"] == "paragraph" and block["content"][0].get("marks")]
    assert headings == ["Contexto", "Objetivo", "Alcance", "Criterios de aceptación", "Pedido original", "Datos"]
    bullets = [block for block in description["content"] if block["type"] == "bulletList"]
    assert len(bullets[1]["content"]) == 2  # dos criterios de aceptación


def test_changing_the_wording_updates_the_issue_once(tmp_path: Path) -> None:
    fake = FakeJira()
    _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), "")
    key = next(k for k, issue in fake.issues.items() if issue["summary"].startswith("[T-20261204-002]"))

    report = _engine(fake, tmp_path / "map.json").run(parse_tasks(FORMATTED.replace("Integrar Jira", "Integrar Jira Cloud")), "")
    again = _engine(fake, tmp_path / "map.json").run(parse_tasks(FORMATTED.replace("Integrar Jira", "Integrar Jira Cloud")), "")

    assert report.count("update") == 1
    assert fake.issues[key]["summary"] == "[T-20261204-002] Integrar Jira Cloud"
    assert "Hoy no hay espejo en Jira." in adf_to_text(fake.issues[key]["description"])
    assert again.count("update") == 0


def test_issues_synced_before_the_fingerprint_existed_are_refreshed_once(tmp_path: Path) -> None:
    fake = FakeJira()
    _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), "")
    data = json.loads((tmp_path / "map.json").read_text(encoding="utf-8"))
    for entry in data["projects"]["VERA"]["issues"].values():
        entry.pop("content")
    (tmp_path / "map.json").write_text(json.dumps(data), encoding="utf-8")

    first = _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), "")
    second = _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), "")

    assert first.count("update") == 2 and second.count("update") == 0


# --- lectura del tablero (T-20261204-003) ---------------------------------------------
def test_manual_move_adds_a_note_once_and_never_reverts_the_card(tmp_path: Path) -> None:
    fake = FakeJira()
    text, _ = _full_sync(fake, tmp_path / "map.json", TASKS_MD)
    key = next(k for k, issue in fake.issues.items() if issue["summary"].startswith("[T-20261204-002]"))
    fake.issues[key]["status"] = "indeterminate"  # alguien la movió en el tablero

    text, report = _full_sync(fake, tmp_path / "map.json", text)
    text_again, again = _full_sync(fake, tmp_path / "map.json", text)

    task = next(task for task in parse_tasks(text) if task.id == "T-20261204-002")
    assert task.state == PENDING  # el backlog local manda
    assert task.notes[-1] == f"Jira: {key} figura en 'En curso' en el tablero; en el backlog está pendiente. Cambio hecho desde Jira (2026-12-05)"
    assert fake.issues[key]["status"] == "indeterminate"  # la tarjeta no se revierte
    assert report.count("pull-note") == 1 and again.count("pull-note") == 0
    assert text_again == text
    assert not any("Jira:" in comment for comment in fake.issues[key]["comments"])  # la nota no vuelve como comentario


def test_backlog_change_still_wins_after_a_manual_move(tmp_path: Path) -> None:
    fake = FakeJira()
    text, _ = _full_sync(fake, tmp_path / "map.json", TASKS_MD)
    key = next(k for k, issue in fake.issues.items() if issue["summary"].startswith("[T-20261204-002]"))
    fake.issues[key]["status"] = "indeterminate"
    text, _ = _full_sync(fake, tmp_path / "map.json", text)

    _full_sync(fake, tmp_path / "map.json", text.replace("- [ ] Integrar Jira", "- [x] Integrar Jira"))

    assert fake.issues[key]["status"] == "done"


def test_task_created_in_jira_is_imported_with_a_stable_id(tmp_path: Path) -> None:
    fake = FakeJira()
    text, _ = _full_sync(fake, tmp_path / "map.json", TASKS_MD)
    key = fake.add_issue(summary="Revisar login", status="indeterminate", description={"type": "doc", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "Falla con SSO"}]}]})

    text, report = _full_sync(fake, tmp_path / "map.json", text)
    text_again, again = _full_sync(fake, tmp_path / "map.json", text)

    imported = next(task for task in parse_tasks(text) if task.metadata.get("jira") == key)
    assert imported.id == "T-20261205-001"
    assert imported.state == IN_PROGRESS
    assert imported.metadata["origin"] == "jira" and imported.metadata["context"] == "Falla con SSO"
    assert report.count("import") == 1 and again.count("import") == 0
    assert text_again == text
    assert fake.writes_to(key) == []  # no se reescribe un issue creado en Jira
    assert len([i for i in fake.issues.values() if i["summary"] == "Revisar login"]) == 1


def test_issue_from_another_space_is_imported_read_only(tmp_path: Path) -> None:
    fake = FakeJira()
    text, _ = _full_sync(fake, tmp_path / "map.json", TASKS_MD)
    key = fake.add_issue(project="KAN", summary="Tarea de otro espacio")
    text, _ = _full_sync(fake, tmp_path / "map.json", text)
    imported = next(task for task in parse_tasks(text) if task.metadata.get("jira") == key)

    closed = text.replace("- [ ] Tarea de otro espacio", "- [x] Tarea de otro espacio")
    _full_sync(fake, tmp_path / "map.json", closed + f"    - note: comentario local\n", PROGRESS_MD + f"- Avance de {imported.id}\n")

    assert imported.metadata["jira_project"] == "KAN"
    assert fake.writes_to(key) == []
    assert fake.issues[key]["status"] == "new"


def test_issues_not_assigned_to_the_user_are_ignored(tmp_path: Path) -> None:
    fake = FakeJira()
    fake.add_issue(project="KAN", summary="De otra persona", mine=False)

    text, report = _full_sync(fake, tmp_path / "map.json", TASKS_MD)

    assert report.count("import") == 0 and "De otra persona" not in text


def test_task_with_parent_is_created_as_a_subtask(tmp_path: Path) -> None:
    fake = FakeJira()
    with_child = TASKS_MD.replace(
        "- [ ] <tarea 1>",
        "- [ ] Ajustar columnas del tablero\n    - id: T-20261205-001\n    - parent: T-20261204-002\n- [ ] <tarea 1>",
    )

    _full_sync(fake, tmp_path / "map.json", with_child)

    issues = _by_task(fake)
    parent_key = next(k for k, i in fake.issues.items() if i["summary"].startswith("[T-20261204-002]"))
    assert issues["T-20261205-001"]["type"] == "1"
    assert issues["T-20261205-001"]["parent"] == parent_key


def test_parent_in_another_space_falls_back_to_a_normal_task(tmp_path: Path) -> None:
    fake = FakeJira()
    with_child = TASKS_MD.replace("- [ ] <tarea 1>", "- [ ] Hija\n    - id: T-20261205-001\n    - parent: KAN-7\n- [ ] <tarea 1>")

    _text, report = _full_sync(fake, tmp_path / "map.json", with_child)

    assert _by_task(fake)["T-20261205-001"]["type"] == "4"
    assert any("otro espacio" in warning for warning in report.warnings)


def test_imported_subtask_points_to_its_parent_task_id(tmp_path: Path) -> None:
    fake = FakeJira()
    text, _ = _full_sync(fake, tmp_path / "map.json", TASKS_MD)
    parent_key = next(k for k, i in fake.issues.items() if i["summary"].startswith("[T-20261204-002]"))
    child_key = fake.add_issue(summary="Subtarea creada en Jira", type_id="1", parent=parent_key)

    text, _ = _full_sync(fake, tmp_path / "map.json", text)

    child = next(task for task in parse_tasks(text) if task.metadata.get("jira") == child_key)
    assert child.metadata["parent"] == "T-20261204-002"


def test_full_dry_run_reports_imports_without_writing_anything(tmp_path: Path) -> None:
    fake = FakeJira()
    fake.add_issue(summary="Creada en Jira")

    _text, report = _full_sync(fake, tmp_path / "map.json", TASKS_MD, dry_run=True)

    assert report.count("import") == 1
    assert fake.writes() == []
    assert not (tmp_path / "map.json").exists()


def test_sync_once_writes_tasks_file_preserving_crlf(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    tasks_file, progress_file = tmp_path / "tasks.md", tmp_path / "progress.md"
    tasks_file.write_bytes(TASKS_MD.replace("\n", "\r\n").encode("utf-8"))
    progress_file.write_text("", encoding="utf-8")
    monkeypatch.setattr(sync_module, "TASKS_FILE", tasks_file)
    monkeypatch.setattr(sync_module, "PROGRESS_FILE", progress_file)
    monkeypatch.setattr(sync_module, "STATE_FILE", tmp_path / "map.json")
    fake = FakeJira()
    fake.add_issue(summary="Creada en Jira")
    config = _config()

    report = sync_module.sync_once(config, JiraClient(config, transport=fake), dry_run=False, backfill=False, only=None)

    raw = tasks_file.read_bytes().decode("utf-8")
    assert "\n" not in raw.replace("\r\n", "")
    assert "Creada en Jira" in raw
    assert report.count("import") == 1


# --- responsable (T-20261204-007) ---------------------------------------------------
WITH_ANA = TASKS_MD.replace("    - priority: high\n", "    - priority: high\n    - assignee: Ana@Example.com\n")


def _key_of(fake: FakeJira, task_id: str) -> str:
    return next(k for k, i in fake.issues.items() if i["summary"].startswith(f"[{task_id}]"))


def test_new_cards_are_assigned_to_the_default_user(tmp_path: Path) -> None:
    fake = FakeJira()

    _full_sync(fake, tmp_path / "map.json", TASKS_MD)

    assert {issue["assignee"] for issue in fake.issues.values()} == {"a1"}


def test_card_is_assigned_to_the_team_member_given_by_email(tmp_path: Path) -> None:
    fake = FakeJira()

    _full_sync(fake, tmp_path / "map.json", WITH_ANA)

    assert fake.issues[_key_of(fake, "T-20261204-002")]["assignee"] == "a2"
    assert fake.issues[_key_of(fake, "T-20261204-003")]["assignee"] == "a1"


def test_changing_the_email_in_the_backlog_reassigns_the_card_once(tmp_path: Path) -> None:
    fake = FakeJira()
    text, _ = _full_sync(fake, tmp_path / "map.json", WITH_ANA)

    _text, report = _full_sync(fake, tmp_path / "map.json", text.replace("Ana@Example.com", "beto@example.com"))
    _text, again = _full_sync(fake, tmp_path / "map.json", text.replace("Ana@Example.com", "beto@example.com"))

    assert fake.issues[_key_of(fake, "T-20261204-002")]["assignee"] == "a3"
    assert report.count("assign") == 1 and again.count("assign") == 0


def test_unknown_email_falls_back_to_the_default_user_and_warns_once(tmp_path: Path) -> None:
    fake = FakeJira()
    unknown = WITH_ANA.replace("Ana@Example.com", "nadie@example.com")

    text, report = _full_sync(fake, tmp_path / "map.json", unknown)
    calls = len(fake.calls)
    _text, again = _full_sync(fake, tmp_path / "map.json", text)

    assert fake.issues[_key_of(fake, "T-20261204-002")]["assignee"] == "a1"
    assert any("nadie@example.com" in warning for warning in report.warnings)
    assert again.warnings == [] and len(fake.calls) == calls + 1  # solo la lectura del tablero


def test_member_that_cannot_be_assigned_falls_back_to_the_default_user(tmp_path: Path) -> None:
    fake = FakeJira()
    fake.unassignable.add("a2")

    _text, report = _full_sync(fake, tmp_path / "map.json", WITH_ANA)

    assert fake.issues[_key_of(fake, "T-20261204-002")]["assignee"] == "a1"
    assert any("no permitió asignar" in warning for warning in report.warnings)


def test_existing_cards_without_assignee_are_assigned_once(tmp_path: Path) -> None:
    fake = FakeJira()
    _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), "")
    data = json.loads((tmp_path / "map.json").read_text(encoding="utf-8"))
    for entry in data["projects"]["VERA"]["issues"].values():  # como quedaron antes de esta tarea
        entry.pop("assignee"), entry.pop("assignee_spec")
    (tmp_path / "map.json").write_text(json.dumps(data), encoding="utf-8")
    for issue in fake.issues.values():
        issue["assignee"] = None

    first = _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), "")
    second = _engine(fake, tmp_path / "map.json").run(parse_tasks(TASKS_MD), "")

    assert first.count("assign") == 2 and second.count("assign") == 0
    assert {issue["assignee"] for issue in fake.issues.values()} == {"a1"}


def test_reassignment_in_jira_adds_a_note_once_and_is_not_reverted(tmp_path: Path) -> None:
    fake = FakeJira()
    text, _ = _full_sync(fake, tmp_path / "map.json", TASKS_MD)
    key = _key_of(fake, "T-20261204-002")
    fake.issues[key]["assignee"] = "a3"  # alguien la reasignó en el tablero

    text, report = _full_sync(fake, tmp_path / "map.json", text)
    text_again, again = _full_sync(fake, tmp_path / "map.json", text)

    task = next(task for task in parse_tasks(text) if task.id == "T-20261204-002")
    assert task.notes[-1] == f"Jira: {key} está asignada a Beto en el tablero; en el backlog el responsable es el usuario por defecto. Cambio hecho desde Jira (2026-12-05)"
    assert fake.issues[key]["assignee"] == "a3"
    assert report.count("pull-note") == 1 and again.count("pull-note") == 0 and text_again == text
    assert not any("Jira:" in comment for comment in fake.issues[key]["comments"])


def test_cards_created_in_jira_keep_their_own_assignee(tmp_path: Path) -> None:
    fake = FakeJira()
    key = fake.add_issue(summary="Creada en Jira", assignee="a2")

    _full_sync(fake, tmp_path / "map.json", TASKS_MD)
    _full_sync(fake, tmp_path / "map.json", TASKS_MD)

    assert fake.issues[key]["assignee"] == "a2"
    assert fake.writes_to(key) == []


def test_find_user_by_email_handles_hidden_emails() -> None:
    def hidden(_request, _timeout):
        return 200, json.dumps([{"accountId": "x9", "displayName": "Oculta", "accountType": "atlassian", "active": True}]).encode()

    user = JiraClient(_config(), transport=hidden).find_user_by_email("oculta@example.com")

    assert user["accountId"] == "x9"


# --- seguridad y configuración ---------------------------------------------------
def test_errors_and_config_never_expose_the_token() -> None:
    def failing(_request, _timeout):
        raise urllib.error.HTTPError("https://demo.atlassian.net", 400, "Bad", {}, io.BytesIO(json.dumps({"errorMessages": [f"bad token {TOKEN}"]}).encode()))

    with pytest.raises(JiraError) as error:
        JiraClient(_config(), transport=failing).myself()

    assert TOKEN not in str(error.value)
    assert "***" in str(error.value)
    assert TOKEN not in repr(_config())


def test_unauthorized_is_explained_without_details() -> None:
    def unauthorized(_request, _timeout):
        raise urllib.error.HTTPError("https://demo.atlassian.net", 401, "Unauthorized", {}, io.BytesIO(b""))

    with pytest.raises(JiraError) as error:
        JiraClient(_config(), transport=unauthorized).myself()

    assert error.value.code == "auth_failed"


def test_cli_is_silent_and_offline_when_not_configured(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    for name in ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN", "JIRA_PROJECT_KEY", "JIRA_SYNC_ENABLED"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr("integrations.jira.config.ENV_FILE", tmp_path / "missing.env")

    assert sync_module.main(["--quiet"]) == 0
    assert capsys.readouterr().out == ""
    assert sync_module.main([]) == 2


def test_config_reads_env_file_and_normalizes_pasted_browser_url(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN", "JIRA_PROJECT_KEY", "JIRA_SYNC_PROGRESS", "JIRA_SYNC_PULL"):
        monkeypatch.delenv(name, raising=False)
    env = tmp_path / ".env"
    env.write_text(
        "OTHER=1\nJIRA_BASE_URL=https://demo.atlassian.net/jira/software/projects/VERA/boards/1\n"
        f"JIRA_EMAIL=dev@example.com\nJIRA_API_TOKEN={TOKEN}\nJIRA_PROJECT_KEY=vera\nJIRA_SYNC_PROGRESS=false\nJIRA_SYNC_PULL=no\n",
        encoding="utf-8",
    )

    config = JiraConfig.load(env)

    assert config.configured
    assert config.base_url == "https://demo.atlassian.net"
    assert config.project_key == "VERA"
    assert config.sync_progress is False and config.sync_pull is False
    assert normalize_base_url("demo.atlassian.net/") == "https://demo.atlassian.net"


def test_hook_only_reacts_to_backlog_changes() -> None:
    assert should_sync({"tool_name": "Edit", "tool_input": {"file_path": "C:\\Telefonica\\Vera\\.agents\\graph\\sessions\\tasks.md"}})
    assert should_sync({"tool_name": "Write", "tool_input": {"file_path": "/repo/.agents/graph/sessions/progress.md"}})
    assert should_sync({"tool_name": "Bash", "tool_input": {"command": "cat >> .agents/graph/sessions/progress.md <<'EOF'"}})
    assert not should_sync({"tool_name": "Edit", "tool_input": {"file_path": "/repo/dashboard/app.py"}})
    assert not should_sync({"tool_name": "Bash", "tool_input": {"command": "npm run build"}})
