"""Hook PostToolUse de Claude Code: dispara la sincronización con Jira en segundo plano.

Se registra en `.claude/settings.json`. Lee el evento por stdin y, solo si la
herramienta tocó `tasks.md` o `progress.md`, lanza `py -m integrations.jira
--quiet` desacoplado y sale enseguida. Nunca bloquea al agente: siempre sale
con código 0 y sin salida; los errores quedan en `logs/jira-sync.log`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WATCHED_SUFFIXES = (".agents/graph/sessions/tasks.md", ".agents/graph/sessions/progress.md")
WATCHED_NAMES = ("sessions/tasks.md", "sessions/progress.md", "graph-prompt")


def should_sync(event: dict) -> bool:
    tool_input = event.get("tool_input") or {}
    path = str(tool_input.get("file_path") or "").replace("\\", "/").lower()
    if path and path.endswith(WATCHED_SUFFIXES):
        return True
    command = str(tool_input.get("command") or "").replace("\\", "/").lower()
    return bool(command) and any(name in command for name in WATCHED_NAMES)


def spawn_sync() -> None:
    options: dict = {"cwd": str(ROOT), "stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    command = [sys.executable, "-m", "integrations.jira", "--quiet"]
    if os.name == "nt":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        try:  # salir del job del hook para que el proceso sobreviva al cierre del hook
            subprocess.Popen(command, creationflags=flags | subprocess.CREATE_BREAKAWAY_FROM_JOB, **options)
            return
        except OSError:
            subprocess.Popen(command, creationflags=flags, **options)
            return
    subprocess.Popen(command, start_new_session=True, **options)


def main() -> int:
    try:
        event = json.loads(sys.stdin.read() or "{}")
        if isinstance(event, dict) and should_sync(event):
            spawn_sync()
    except Exception as exc:  # el hook jamás debe interrumpir al agente
        try:
            log = ROOT / "logs" / "jira-sync.log"
            log.parent.mkdir(parents=True, exist_ok=True)
            with log.open("a", encoding="utf-8") as handle:
                handle.write(f"hook ERROR {type(exc).__name__}: {exc}\n")
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
