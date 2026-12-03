"""Ejecucion opt-in de checks del proyecto dentro de una copia descartable."""

from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

from integrations.remote_repositories import RemoteIntegrationError, _extract_archive, provider
from sandbox.executor import CommandRejected, ExecutionRequest, SandboxRunner, SandboxPolicy

from .project_analysis import validate_project_path


CHECK_NAMES = {"test", "lint", "typecheck", "build", "check", "compile"}


class CheckExecutionError(ValueError):
    """El check no puede ejecutarse con la politica actual."""


def execute_check(snapshot: dict[str, Any], check_id: str) -> dict[str, Any]:
    if not check_id:
        raise CheckExecutionError("check_id es obligatorio")
    check = next((item for item in snapshot.get("checks", []) if str(item.get("id")) == check_id), None)
    if check is None:
        raise CheckExecutionError("La verificacion no existe en esta corrida")
    if check.get("status") not in {"detected_not_executed", "failed", "timeout", "output_limit"}:
        raise CheckExecutionError("La verificacion ya fue evaluada en esta corrida")
    if isinstance(snapshot.get("remote"), dict):
        return _execute_remote_check(snapshot, check, check_id)
    root = validate_project_path(str(snapshot["run"]["source_root"]))
    return _execute_check_in_root(root, check, check_id)


def _execute_remote_check(snapshot: dict[str, Any], check: dict[str, Any], check_id: str) -> dict[str, Any]:
    remote = snapshot.get("remote", {})
    provider_name = str(remote.get("provider") or "")
    project = str(remote.get("project") or "")
    ref = str(remote.get("head") or "")
    if not provider_name or not project or not ref:
        raise CheckExecutionError("La corrida remota no conserva proveedor, repositorio y rama para ejecutar la verificacion")
    try:
        adapter = provider(provider_name)
        with tempfile.TemporaryDirectory(prefix="vera-remote-check-") as temporary:
            root = _extract_archive(adapter.archive(project, ref), Path(temporary))
            return _execute_check_in_root(root, check, check_id)
    except RemoteIntegrationError as exc:
        raise CheckExecutionError(f"No se pudo preparar la verificacion remota: {exc}") from exc


def _execute_check_in_root(root: Path, check: dict[str, Any], check_id: str) -> dict[str, Any]:
    workdir = _workdir(check)
    command = _command_for(check, root, workdir)
    policy = _policy_for(command, root, workdir)
    result = SandboxRunner(policy).run(ExecutionRequest(workspace_root=root, workdir=workdir, command=tuple(command), timeout_seconds=300.0, max_output_bytes=256 * 1024, extra_env=_execution_env(root, workdir)))
    return {"check_id": check_id, **result.to_dict()}


def _command_for(check: dict[str, Any], root: Path, workdir: Path) -> list[str]:
    name = str(check.get("name") or check.get("id") or "").lower()
    command = str(check.get("command") or "")
    if command in {"npm test", "test"} or name in {"npm test", "test"}:
        jest = root / workdir / "node_modules" / "jest" / "bin" / "jest.js"
        if jest.is_file() and shutil.which("node"):
            return ["node", str(jest)]
        return ["npm", "test"]
    if command.startswith("npm run "):
        script = command.removeprefix("npm run ").strip()
        if script in CHECK_NAMES:
            return ["npm", "run", script]
    if name in CHECK_NAMES:
        return ["npm", "test"] if name == "test" else ["npm", "run", name]
    if name == "pytest" or command.startswith("pytest"):
        return ["python", "-m", "pytest"]
    raise CheckExecutionError("El check no coincide con una allowlist de test/lint/typecheck/build")


def _workdir(check: dict[str, Any]) -> Path:
    raw = str(check.get("cwd") or ".")
    candidate = Path(raw)
    if candidate.is_absolute() or any(part == ".." for part in candidate.parts):
        raise CheckExecutionError("El cwd del check debe estar dentro del proyecto")
    return candidate


def _policy_for(command: list[str], root: Path, workdir: Path) -> SandboxPolicy:
    alias = command[0]
    if alias == "python":
        executable = _python_executable(root, workdir)
        return SandboxPolicy(allowed_executables={"python": executable}, allowed_argument_prefixes={"python": (("-m", "pytest"), ("-m", "compileall"))}, max_timeout_seconds=300.0, max_output_bytes=256 * 1024)
    if alias == "node":
        executable = shutil.which("node")
        if not executable:
            raise CheckExecutionError("node no esta disponible en PATH")
        return SandboxPolicy(allowed_executables={"node": executable}, allowed_argument_prefixes={"node": (tuple(command[1:2]),)}, max_timeout_seconds=300.0, max_output_bytes=256 * 1024)
    if alias == "npm":
        executable = shutil.which("npm") or shutil.which("npm.cmd")
        if not executable:
            raise CheckExecutionError("npm no esta disponible en PATH")
        return SandboxPolicy(allowed_executables={"npm": executable}, allowed_argument_prefixes={"npm": (("test",), ("run", "lint"), ("run", "typecheck"), ("run", "build"), ("run", "check"), ("run", "compile"))}, max_timeout_seconds=300.0, max_output_bytes=256 * 1024)
    raise CommandRejected(f"Ejecutable no permitido: {alias}")


def _python_executable(root: Path, workdir: Path) -> str:
    base = root / workdir
    candidates = [base / "venv" / "Scripts" / "python.exe", base / ".venv" / "Scripts" / "python.exe", base / "venv" / "bin" / "python", base / ".venv" / "bin" / "python"]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate.resolve())
    return sys.executable


def _execution_env(root: Path, workdir: Path) -> dict[str, str]:
    import os

    node_root = root / workdir / "node_modules"
    node_bin = node_root / ".bin"
    node_executable = shutil.which("node")
    path_parts = []
    if node_bin.is_dir():
        path_parts.append(str(node_bin))
    if node_executable:
        path_parts.append(str(Path(node_executable).parent))
    if os.environ.get("PATH"):
        path_parts.append(os.environ["PATH"])
    environment = {"PATH": os.pathsep.join(path_parts)} if path_parts else {}
    if node_root.is_dir():
        environment["NODE_PATH"] = str(node_root)
    return environment
