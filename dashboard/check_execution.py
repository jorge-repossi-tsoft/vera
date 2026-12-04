"""Ejecucion opt-in de checks del proyecto dentro de una copia descartable."""

from __future__ import annotations

import shutil
import sys
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from integrations.remote_repositories import RemoteIntegrationError, _extract_archive, provider
from sandbox.executor import CommandRejected, ExecutionRequest, SandboxRunner, SandboxPolicy, _copy_workspace, _reject_symlinks, _sandbox_user_environment, _terminate_process

from .project_analysis import validate_project_path
from .runtime_execution import (
    DEPENDENCY_INSTALL_OUTPUT_BYTES,
    DEPENDENCY_INSTALL_TIMEOUT_SECONDS,
    _missing_node_dependencies,
    _minimal_env,
    _run_dependency_install,
)


CHECK_NAMES = {"test", "lint", "typecheck", "build", "check", "compile"}


class CheckExecutionError(ValueError):
    """El check no puede ejecutarse con la politica actual."""


def execute_check(snapshot: dict[str, Any], check_id: str) -> dict[str, Any]:
    if not check_id:
        raise CheckExecutionError("check_id es obligatorio")
    check = next((item for item in snapshot.get("checks", []) if str(item.get("id")) == check_id), None)
    if check is None:
        raise CheckExecutionError("La verificacion no existe en esta corrida")
    if check.get("status") not in {"detected_not_executed", "failed", "timeout", "output_limit", "blocked"}:
        raise CheckExecutionError("La verificacion ya fue evaluada en esta corrida")
    if isinstance(snapshot.get("remote"), dict):
        return _execute_remote_check(snapshot, check, check_id)
    root = validate_project_path(str(snapshot["run"]["source_root"]))
    dependency_problem = _missing_check_dependencies(root, check)
    if dependency_problem:
        return _dependency_missing_result(check_id, check, dependency_problem)
    return _execute_check_in_root(root, check, check_id)


def prepare_dependencies_and_execute_check(snapshot: dict[str, Any], check_id: str) -> dict[str, Any]:
    """Prepara dependencias Node en una copia temporal y vuelve a ejecutar un check."""
    if not check_id:
        raise CheckExecutionError("check_id es obligatorio")
    check = next((item for item in snapshot.get("checks", []) if str(item.get("id")) == check_id), None)
    if check is None:
        raise CheckExecutionError("La verificacion no existe en esta corrida")
    if check.get("runtime") != "node":
        raise CheckExecutionError("La preparación automática está disponible para checks Node; los entornos Python requieren su propio adaptador")
    if check.get("status") not in {"detected_not_executed", "failed", "timeout", "output_limit", "blocked"}:
        raise CheckExecutionError("La verificacion ya fue evaluada en esta corrida")
    if isinstance(snapshot.get("remote"), dict):
        return _prepare_remote_check(snapshot, check, check_id)
    root = validate_project_path(str(snapshot["run"]["source_root"]))
    return _prepare_node_check(root, check, check_id)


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
            dependency_problem = _missing_check_dependencies(root, check)
            if dependency_problem:
                return _dependency_missing_result(check_id, check, dependency_problem)
            return _execute_check_in_root(root, check, check_id)
    except RemoteIntegrationError as exc:
        raise CheckExecutionError(f"No se pudo preparar la verificacion remota: {exc}") from exc


def _prepare_remote_check(snapshot: dict[str, Any], check: dict[str, Any], check_id: str) -> dict[str, Any]:
    remote = snapshot.get("remote", {})
    provider_name = str(remote.get("provider") or "")
    project = str(remote.get("project") or "")
    ref = str(remote.get("head") or "")
    if not provider_name or not project or not ref:
        raise CheckExecutionError("La corrida remota no conserva proveedor, repositorio y rama para preparar dependencias")
    try:
        adapter = provider(provider_name)
        with tempfile.TemporaryDirectory(prefix="vera-remote-check-prepare-") as temporary:
            root = _extract_archive(adapter.archive(project, ref), Path(temporary))
            return _prepare_node_check(root, check, check_id)
    except RemoteIntegrationError as exc:
        raise CheckExecutionError(f"No se pudo preparar la verificacion remota: {exc}") from exc


def _prepare_node_check(root: Path, check: dict[str, Any], check_id: str) -> dict[str, Any]:
    workdir = _workdir(check)
    install_command, install_executable, install_prefixes, lockfile = _dependency_install_plan(root, workdir)
    install_policy = SandboxPolicy(
        allowed_executables={install_command[0]: install_executable},
        allowed_argument_prefixes={install_command[0]: install_prefixes},
        max_timeout_seconds=DEPENDENCY_INSTALL_TIMEOUT_SECONDS,
        max_output_bytes=DEPENDENCY_INSTALL_OUTPUT_BYTES,
    )
    resolved_install = install_policy.resolve_command(install_command)
    source = root.resolve(strict=True)
    _reject_symlinks(source, install_policy.ignored_names)
    started = time.monotonic()
    started_at = datetime.now(timezone.utc).isoformat()
    with tempfile.TemporaryDirectory(prefix="vera-check-dependencies-") as temporary:
        copied_root = Path(temporary) / "workspace"
        _copy_workspace(source, copied_root, install_policy.ignored_names)
        copied_workdir = (copied_root / workdir).resolve()
        environment = _minimal_env()
        environment.update(_execution_env(copied_root, workdir))
        environment = _sandbox_user_environment(environment, copied_root)
        install_result = _run_dependency_install(resolved_install, copied_workdir, environment)
        preparation = {
            "status": install_result["status"],
            "command": install_command,
            "lockfile": lockfile,
            "manager": install_command[0],
            "reproducibility": "reproducible" if lockfile else "non_reproducible",
            "network_required": True,
            "scripts": "ignored",
            "duration_ms": install_result["duration_ms"],
            "stdout": install_result["stdout"],
            "stderr": install_result["stderr"],
        }
        if install_result["status"] != "completed":
            message = "La preparacion de dependencias agoto el tiempo permitido." if install_result["status"] == "timeout" else "El gestor no pudo preparar las dependencias."
            return _check_execution_result(
                check_id,
                check,
                status="timeout" if install_result["status"] == "timeout" else "failed",
                command=install_command,
                cwd=workdir,
                started_at=started_at,
                started=started,
                return_code=install_result["return_code"],
                stdout=install_result["stdout"],
                stderr=install_result["stderr"],
                timed_out=install_result["timed_out"],
                preparation=preparation,
                error_code="dependency_install_timeout" if install_result["status"] == "timeout" else "dependency_install_failed",
                message=message,
                failure_stage="dependency_install",
            )
        command = _command_for(check, copied_root, workdir)
        policy = _policy_for(command, copied_root, workdir)
        result = _run_check_process(policy, command, copied_workdir, environment, check_id, check, workdir, started, started_at)
        result["preparation"] = preparation
        result["dependencies_status"] = "prepared"
        result["message"] = "Dependencias preparadas en copia temporal y check ejecutado."
        return result


def _run_check_process(policy: SandboxPolicy, command: list[str], cwd: Path, environment: dict[str, str], check_id: str, check: dict[str, Any], workdir: Path, started: float, started_at: str) -> dict[str, Any]:
    resolved = policy.resolve_command(command)
    process = subprocess.Popen(resolved, cwd=cwd, env=environment, shell=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, text=True)
    timed_out = False
    try:
        stdout, stderr = process.communicate(timeout=300.0)
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        _terminate_process(process)
        extra_stdout, extra_stderr = process.communicate(timeout=5)
        stdout = (exc.stdout or "") + (extra_stdout or "")
        stderr = (exc.stderr or "") + (extra_stderr or "")
    stdout = (stdout or "")[-256 * 1024:]
    stderr = (stderr or "")[-256 * 1024:]
    status = "timeout" if timed_out else "completed" if process.returncode == 0 else "failed"
    return _check_execution_result(check_id, check, status=status, command=command, cwd=workdir, started_at=started_at, started=started, return_code=process.returncode, stdout=stdout, stderr=stderr, timed_out=timed_out)


def _check_execution_result(check_id: str, check: dict[str, Any], *, status: str, command: list[str], cwd: Path, started_at: str, started: float, return_code: int | None, stdout: str, stderr: str, timed_out: bool, preparation: dict[str, Any] | None = None, error_code: str | None = None, message: str | None = None, failure_stage: str | None = None) -> dict[str, Any]:
    result = {
        "check_id": check_id,
        "command": command,
        "status": status,
        "return_code": return_code,
        "stdout": stdout,
        "stderr": stderr,
        "duration_ms": round((time.monotonic() - started) * 1000),
        "timed_out": timed_out,
        "output_limit_exceeded": False,
        "rejected": False,
        "rejection_reason": None,
        "workspace_discarded": True,
        "isolation": "process-copy",
        "security_boundary": False,
        "started_at": started_at,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }
    if preparation is not None:
        result["preparation"] = preparation
        result["preparation_required"] = True
    if error_code:
        result["error_code"] = error_code
    if failure_stage:
        result["failure_stage"] = failure_stage
    if message:
        result["message"] = message
    return result


def _missing_check_dependencies(root: Path, check: dict[str, Any]) -> dict[str, str] | None:
    if str(check.get("runtime") or "node") != "node":
        return None
    script = _check_script_name(check)
    if not script:
        return None
    return _missing_node_dependencies(root, _workdir(check), {"runtime": "node", "script": script})


def _check_script_name(check: dict[str, Any]) -> str | None:
    command = str(check.get("command") or "").strip()
    if command == "npm test":
        return "test"
    if command.startswith("npm run "):
        return command.removeprefix("npm run ").split()[0]
    kind = str(check.get("kind") or "").strip()
    return kind if kind in CHECK_NAMES else None


def _dependency_install_plan(root: Path, workdir: Path) -> tuple[list[str], str, tuple[tuple[str, ...], ...], str | None]:
    package_root = root / workdir
    if not (package_root / "package.json").is_file():
        raise CheckExecutionError(f"No se encontro package.json en {workdir}")
    if (package_root / "pnpm-lock.yaml").is_file():
        executable = shutil.which("pnpm") or shutil.which("pnpm.cmd")
        if not executable:
            raise CheckExecutionError("El proyecto usa pnpm, pero pnpm no esta disponible en PATH")
        return ["pnpm", "install", "--frozen-lockfile", "--ignore-scripts"], executable, (("install",),), "pnpm-lock.yaml"
    if (package_root / "yarn.lock").is_file():
        executable = shutil.which("yarn") or shutil.which("yarn.cmd")
        if not executable:
            raise CheckExecutionError("El proyecto usa Yarn, pero yarn no esta disponible en PATH")
        return ["yarn", "install", "--frozen-lockfile", "--ignore-scripts"], executable, (("install",),), "yarn.lock"
    executable = shutil.which("npm") or shutil.which("npm.cmd")
    if not executable:
        raise CheckExecutionError("npm no esta disponible en PATH")
    lockfile = next((name for name in ("package-lock.json", "npm-shrinkwrap.json") if (package_root / name).is_file()), None)
    return ["npm", "ci" if lockfile else "install", "--ignore-scripts", "--no-audit", "--no-fund"], executable, (("ci",), ("install",)), lockfile


def _dependency_missing_result(check_id: str, check: dict[str, Any], problem: dict[str, str]) -> dict[str, Any]:
    command = str(check.get("command") or "")
    return {
        "check_id": check_id,
        "command": command.split() if command else [],
        "status": "blocked",
        "error_code": "dependencies_missing",
        "failure_stage": "preflight",
        "preparation_required": True,
        "message": problem["reason"],
        "cwd": str(check.get("cwd") or "."),
        "return_code": None,
        "stdout": "",
        "stderr": "",
        "duration_ms": 0,
        "timed_out": False,
        "output_limit_exceeded": False,
        "rejected": False,
        "rejection_reason": None,
        "workspace_discarded": False,
        "isolation": "none",
        "security_boundary": False,
        "lockfile": problem.get("lockfile") or None,
        "next_action": "Preparar dependencias en una copia temporal y volver a ejecutar esta verificacion.",
    }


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
