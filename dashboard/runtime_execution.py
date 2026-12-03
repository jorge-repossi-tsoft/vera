"""Ejecución controlada de servicios locales para una prueba de runtime."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from integrations.remote_repositories import RemoteIntegrationError, _extract_archive, provider
from sandbox.executor import CommandRejected, SandboxPolicy, _copy_workspace, _reject_symlinks, _terminate_process

from .project_analysis import validate_project_path


class RuntimeExecutionError(ValueError):
    """El servicio no puede iniciarse con la política actual."""


def discover_runtime_services(project_root: Path, stack: dict[str, Any]) -> list[dict[str, Any]]:
    services: list[dict[str, Any]] = []
    for root in stack.get("project_roots", []):
        cwd = str(root.get("path") or ".")
        root_path = project_root if cwd == "." else project_root / cwd
        if root.get("stack") == "python" and _has_fastapi_entrypoint(root_path):
            services.append({"id": f"runtime-{root['id']}-api", "name": f"API Python ({cwd})", "kind": "http", "runtime": "python", "cwd": cwd, "entrypoint": "app.main:app", "url": "http://127.0.0.1:{port}/", "status": "detected_not_started", "description": "Servicio FastAPI/Uvicorn detectado por app/main.py. Se inicia solo con confirmación."})
        if root.get("stack") == "node":
            scripts = _package_scripts(root_path)
            script = "dev" if "dev" in scripts else "start" if "start" in scripts else None
            if script:
                services.append({"id": f"runtime-{root['id']}-{script}", "name": f"Frontend Node ({cwd})", "kind": "http", "runtime": "node", "cwd": cwd, "script": script, "url": "http://127.0.0.1:{port}/", "status": "detected_not_started", "description": f"Servicio Node detectado por package.json/{script}. Se inicia solo con confirmación."})
    return services


def execute_runtime(snapshot: dict[str, Any], service_id: str, duration_seconds: float = 8.0) -> dict[str, Any]:
    service = next((item for item in snapshot.get("runtime_services", []) if str(item.get("id")) == service_id), None)
    if service is None:
        raise RuntimeExecutionError("El servicio no existe en esta corrida")
    if service.get("status") not in {"detected_not_started", "failed", "timeout"}:
        raise RuntimeExecutionError("El servicio ya fue evaluado en esta corrida")
    if duration_seconds <= 0 or duration_seconds > 60:
        raise RuntimeExecutionError("La duración debe estar entre 1 y 60 segundos")
    if isinstance(snapshot.get("remote"), dict):
        return _execute_remote_runtime(snapshot, service, service_id, duration_seconds)
    root = validate_project_path(str(snapshot["run"]["source_root"]))
    cwd = _safe_workdir(str(service.get("cwd") or "."))
    port = _free_loopback_port()
    command, executable, prefixes, environment = _service_command(service, root, cwd, port)
    policy = SandboxPolicy(allowed_executables={command[0]: executable}, allowed_argument_prefixes={command[0]: prefixes}, max_timeout_seconds=60.0, max_output_bytes=256 * 1024)
    resolved = policy.resolve_command(command)
    source = root.resolve(strict=True)
    _reject_symlinks(source, policy.ignored_names)
    started = time.monotonic()
    started_at = time.time()
    with tempfile.TemporaryDirectory(prefix="vera-runtime-") as temp:
        copied_root = Path(temp) / "workspace"
        _copy_workspace(source, copied_root, policy.ignored_names)
        copied_cwd = (copied_root / cwd).resolve()
        environment = _sandbox_runtime_environment(environment, copied_root, root, cwd)
        process = subprocess.Popen(resolved, cwd=copied_cwd, env=environment, shell=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, text=True)
        # Python services can spend tens of seconds importing their real application
        # and cloud/storage adapters. That startup time is evidence, not a hang.
        ready = _wait_for_http(f"http://127.0.0.1:{port}/", process, timeout_seconds=60)
        timed_out = False
        observation_completed = False
        if ready:
            deadline = time.monotonic() + duration_seconds
            while time.monotonic() < deadline and process.poll() is None:
                time.sleep(0.1)
            if process.poll() is None:
                observation_completed = True
                _terminate_process(process)
        elif process.poll() is None:
            _terminate_process(process)
        try:
            stdout, stderr = process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            _terminate_process(process)
            stdout, stderr = process.communicate(timeout=5)
    status = "completed" if ready else "timeout" if timed_out else "failed"
    return {"service_id": service_id, "status": status, "command": command, "cwd": str(cwd), "url": f"http://127.0.0.1:{port}/", "ready": ready, "return_code": process.returncode, "stdout": stdout[-256 * 1024:], "stderr": stderr[-256 * 1024:], "duration_ms": round((time.monotonic() - started) * 1000), "timed_out": timed_out, "observation_completed": observation_completed, "termination": "controlled_after_observation" if observation_completed else "process_exit_or_startup_timeout", "workspace_discarded": True, "isolation": "process-copy", "security_boundary": False, "started_at": started_at, "finished_at": time.time()}


def _execute_remote_runtime(snapshot: dict[str, Any], service: dict[str, Any], service_id: str, duration_seconds: float) -> dict[str, Any]:
    remote = snapshot.get("remote", {})
    provider_name = str(remote.get("provider") or "")
    project = str(remote.get("project") or "")
    ref = str(remote.get("head") or "")
    if not provider_name or not project or not ref:
        raise RuntimeExecutionError("La corrida remota no conserva proveedor, repositorio y rama para iniciar el runtime")
    try:
        adapter = provider(provider_name)
        with tempfile.TemporaryDirectory(prefix="vera-remote-runtime-") as temporary:
            root = _extract_archive(adapter.archive(project, ref), Path(temporary))
            local_snapshot = {
                **snapshot,
                "remote": None,
                "run": {**snapshot.get("run", {}), "source_root": str(root)},
            }
            return execute_runtime(local_snapshot, service_id, duration_seconds)
    except RemoteIntegrationError as exc:
        raise RuntimeExecutionError(f"No se pudo preparar el runtime remoto: {exc}") from exc


def _service_command(service: dict[str, Any], root: Path, cwd: Path, port: int) -> tuple[list[str], str, tuple[tuple[str, ...], ...], dict[str, str]]:
    runtime = str(service.get("runtime"))
    if runtime == "python":
        executable = _python_executable(root, cwd)
        command = ["python", "-m", "uvicorn", str(service.get("entrypoint", "app.main:app")), "--host", "127.0.0.1", "--port", str(port)]
        return command, executable, (("-m", "uvicorn"),), _minimal_env()
    if runtime == "node":
        npm = shutil.which("npm") or shutil.which("npm.cmd")
        if not npm:
            raise RuntimeExecutionError("npm no está disponible en PATH")
        script = str(service.get("script") or "dev")
        command = ["npm", "run", script, "--", "--hostname", "127.0.0.1", "--port", str(port)]
        node_bin = root / cwd / "node_modules" / ".bin"
        environment = _minimal_env()
        if node_bin.is_dir():
            environment["PATH"] = f"{node_bin};{environment.get('PATH', '')}"
        node_modules = root / cwd / "node_modules"
        if node_modules.is_dir():
            environment["NODE_PATH"] = str(node_modules.resolve())
        return command, npm, (("run", script),), environment
    raise CommandRejected(f"Runtime no permitido: {runtime}")


def _wait_for_http(url: str, process: subprocess.Popen[str], timeout_seconds: float) -> bool:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline and process.poll() is None:
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                return 200 <= response.status < 500
        except urllib.error.HTTPError as exc:
            # A running API may legitimately answer 404 on `/`; that still
            # proves the process is listening and must not be called a startup failure.
            return 200 <= exc.code < 500
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.25)
    return False


def _has_fastapi_entrypoint(root: Path) -> bool:
    return (root / "app" / "main.py").is_file() or (root / "main.py").is_file()


def _package_scripts(root: Path) -> set[str]:
    import json

    try:
        return {str(name) for name in json.loads((root / "package.json").read_text(encoding="utf-8")).get("scripts", {})}
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return set()


def _python_executable(root: Path, cwd: Path) -> str:
    base = root / cwd
    for candidate in (base / "venv" / "Scripts" / "python.exe", base / ".venv" / "Scripts" / "python.exe", base / "venv" / "bin" / "python", base / ".venv" / "bin" / "python"):
        if candidate.is_file():
            return str(candidate.resolve())
    raise RuntimeExecutionError("No se encontró un Python del entorno del servicio")


def _safe_workdir(raw: str) -> Path:
    path = Path(raw)
    if path.is_absolute() or any(part == ".." for part in path.parts):
        raise RuntimeExecutionError("El cwd del servicio debe estar dentro del proyecto")
    return path


def _free_loopback_port() -> int:
    import socket

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _minimal_env() -> dict[str, str]:
    import os

    return {key: value for key, value in os.environ.items() if key in {"PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "TEMP", "TMP"}}


def _sandbox_runtime_environment(environment: dict[str, str], copied_root: Path, source_root: Path, cwd: Path) -> dict[str, str]:
    """Keep runtime tools available while redirecting user/config state to the copy."""
    import os

    result = dict(environment)
    result["HOME"] = str(copied_root)
    result["USERPROFILE"] = str(copied_root)
    result["HOMEDRIVE"] = copied_root.drive or os.environ.get("HOMEDRIVE", "")
    result["HOMEPATH"] = copied_root.root or os.environ.get("HOMEPATH", "\\")
    node_modules = source_root / cwd / "node_modules"
    if node_modules.is_dir():
        result["NODE_PATH"] = str(node_modules.resolve())
    return result
