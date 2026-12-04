"""Lectura del backlog GRAPH (`tasks.md`) y de `progress.md`, sin modificarlos."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

PENDING = "pending"
IN_PROGRESS = "in_progress"
DONE = "done"
SKIPPED = "skipped"
CLOSED_STATES = frozenset({DONE, SKIPPED})
_RANK = {PENDING: 0, IN_PROGRESS: 1, DONE: 2, SKIPPED: 2}

TASK_ID_PATTERN = re.compile(r"T-\d{8}-\d+", re.IGNORECASE)
_TASK_LINE = re.compile(r"^- \[(?P<mark>[ xX\-])\]\s+(?P<text>.+?)\s*$")
_META_LINE = re.compile(r"^\s{2,}-\s+(?P<key>[A-Za-z_][\w\-]*):\s*(?P<value>.*?)\s*$")
_SKIP_SUFFIX = re.compile(r"^(?P<title>.+?)\s+-\s+motivo:\s*(?P<reason>.+?)(?:\s+\((?P<date>\d{4}-\d{2}-\d{2})\))?\s*$")


@dataclass
class BacklogTask:
    id: str
    title: str
    state: str
    metadata: dict[str, str] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    skip_reason: str | None = None


def parse_tasks(text: str) -> list[BacklogTask]:
    """Devuelve las tareas con ID estable válido, una por ID y en orden de aparición."""
    raw: list[dict] = []
    section = ""
    current: dict | None = None
    for line in text.splitlines():
        if line.startswith("#"):
            section = line.lstrip("#").strip().lower()
            current = None
            continue
        match = _TASK_LINE.match(line)
        if match:
            current = {"mark": match["mark"].lower(), "text": match["text"], "section": section, "meta": {}, "notes": []}
            raw.append(current)
            continue
        if current is None:
            continue
        meta = _META_LINE.match(line)
        if meta:
            key = meta["key"].lower()
            value = meta["value"].strip().strip('"')
            if key == "note":
                current["notes"].append(value)
            else:
                current["meta"].setdefault(key, value)
        elif line.strip():
            current = None

    merged: dict[str, BacklogTask] = {}
    for item in raw:
        task_id = item["meta"].get("id", "").upper()
        if not TASK_ID_PATTERN.fullmatch(task_id):
            continue  # plantillas (<tarea 1>, T-YYYYMMDD-001) o líneas de instalación sin ID
        task = _to_task(task_id, item)
        existing = merged.get(task_id)
        if existing is None:
            merged[task_id] = task
            continue
        if _RANK[task.state] >= _RANK[existing.state]:
            existing.state = task.state
            existing.skip_reason = task.skip_reason or existing.skip_reason
        for key, value in task.metadata.items():
            existing.metadata.setdefault(key, value)
        existing.notes.extend(note for note in task.notes if note not in existing.notes)
    return list(merged.values())


def _to_task(task_id: str, item: dict) -> BacklogTask:
    mark, text, section = item["mark"], item["text"].strip(), item["section"]
    skip_reason = None
    if mark == "-":
        state = SKIPPED
        skipped = _SKIP_SUFFIX.match(text)
        if skipped:
            text, skip_reason = skipped["title"].strip(), skipped["reason"].strip()
    elif mark == "x":
        state = DONE
    elif "en curso" in section:
        state = IN_PROGRESS
    else:
        state = PENDING
    return BacklogTask(id=task_id, title=text, state=state, metadata=dict(item["meta"]), notes=list(item["notes"]), skip_reason=skip_reason)


def progress_by_task(text: str) -> dict[str, list[str]]:
    """Agrupa las líneas de progress.md que mencionan cada ID de tarea."""
    result: dict[str, list[str]] = {}
    for line in text.splitlines():
        ids = {match.upper() for match in TASK_ID_PATTERN.findall(line)}
        if not ids:
            continue
        cleaned = re.sub(r"^\s*[-*]\s+", "", line).replace("`", "").strip()
        if not cleaned:
            continue
        for task_id in ids:
            bucket = result.setdefault(task_id, [])
            if cleaned not in bucket:
                bucket.append(cleaned)
    return result


# --- escritura segura en tasks.md (solo la usa la lectura del tablero, gate 2f1dddb7) ---
JIRA_KEY_PATTERN = re.compile(r"[A-Z][A-Z0-9_]+-\d+")
PULL_NOTE_PREFIX = "Jira:"
LIST_SEPARATOR = "|"


def split_list(value: str | None) -> list[str]:
    """Campos de lista de la plantilla de tareas: elementos separados por ' | '."""
    return [part.strip() for part in (value or "").split(LIST_SEPARATOR) if part.strip()]


def one_line(value: str, limit: int = 400) -> str:
    text = " ".join(str(value).split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def next_task_id(text: str, day: str) -> str:
    """Mismo criterio que el gestor de template-ia: T-<día>-NNN, contador por día sobre todo el archivo."""
    used = [int(match) for match in re.findall(rf"T-{day}-(\d+)", text, re.IGNORECASE)]
    return f"T-{day}-{max(used, default=0) + 1:03d}"


def _newline(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def render_task_block(mark: str, title: str, metadata: dict[str, str]) -> list[str]:
    lines = [f"- [{mark}] {one_line(title, 200)}"]
    lines += [f"    - {key}: {one_line(value, 600)}" for key, value in metadata.items() if str(value).strip()]
    return lines


def add_task_note(text: str, task_id: str, note: str) -> str:
    """Agrega `    - note: ...` al final del bloque de la primera tarea con ese ID."""
    newline = _newline(text)
    lines = text.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if not _TASK_LINE.match(line.rstrip("\r\n")):
            continue
        end, matches = index + 1, False
        while end < len(lines):
            meta = _META_LINE.match(lines[end].rstrip("\r\n"))
            if not meta:
                break
            if meta["key"].lower() == "id" and meta["value"].strip().upper() == task_id.upper():
                matches = True
            end += 1
        if matches:
            if end > 0 and not lines[end - 1].endswith(("\n", "\r")):
                lines[end - 1] += newline
            lines.insert(end, f"    - note: {one_line(note, 600)}{newline}")
            return "".join(lines)
    return text


def insert_task(text: str, section_keyword: str, block: list[str]) -> str:
    """Inserta un bloque de tarea al final de la sección `### ...` que contiene la palabra clave."""
    newline = _newline(text)
    lines = text.splitlines(keepends=True)
    start = next((i for i, line in enumerate(lines) if line.startswith("### ") and section_keyword in line.lower()), None)
    if start is None and section_keyword != "pendientes":
        return insert_task(text, "pendientes", block)
    if start is None:
        if lines and not lines[-1].endswith(("\n", "\r")):
            lines[-1] += newline
        lines += [newline, f"### Tareas pendientes{newline}"]
        start = len(lines) - 1
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("#")), len(lines))
    insert_at = end
    while insert_at > start + 1 and not lines[insert_at - 1].strip():
        insert_at -= 1
    if insert_at > 0 and not lines[insert_at - 1].endswith(("\n", "\r")):
        lines[insert_at - 1] += newline
    lines[insert_at:insert_at] = [f"{line}{newline}" for line in block]
    return "".join(lines)
