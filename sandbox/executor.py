"""Ejecutor de comandos con controles locales y trazabilidad.

El modo implementado en esta fase usa una copia descartable y un proceso sin
shell. No es una frontera de seguridad para código hostil: Docker no está
disponible en el entorno actual. El resultado lo declara explícitamente para
que el orquestador no confunda aislamiento operativo con aislamiento fuerte.
"""

from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping, Sequence


class SandboxError(RuntimeError):
    """Error al preparar o ejecutar un sandbox."""


class CommandRejected(SandboxError):
    """El comando no cumple la política de ejecución."""


@dataclass(frozen=True)
class SandboxPolicy:
    """Política explícita para un ejecutor.

    `allowed_executables` mapea nombres lógicos a ejecutables concretos.
    `allowed_argument_prefixes` evita que un alias permitido se convierta en
    una terminal genérica. Los argumentos posteriores al prefijo están
    permitidos para opciones del comando, pero nunca se usa `shell=True`.
    """

    allowed_executables: Mapping[str, str]
    allowed_argument_prefixes: Mapping[str, tuple[tuple[str, ...], ...]] = field(
        default_factory=dict
    )
    allowed_env_vars: frozenset[str] = frozenset(
        {"PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "NODE_PATH"}
    )
    max_timeout_seconds: float = 30.0
    max_output_bytes: int = 64 * 1024
    ignored_names: tuple[str, ...] = (
        ".git",
        ".venv",
        "venv",
        "env",
        ".pytest_cache",
        "__pycache__",
        "node_modules",
        ".next",
        ".tmp",
        "reducto-out",
        "coverage",
        "*.egg-info",
    )

    def resolve_command(self, command: Sequence[str]) -> list[str]:
        if not command:
            raise CommandRejected("El comando no puede estar vacío")
        if any(not isinstance(part, str) or "\x00" in part for part in command):
            raise CommandRejected("El comando contiene un argumento inválido")

        alias = command[0]
        if alias not in self.allowed_executables:
            raise CommandRejected(f"Ejecutable no permitido: {alias}")
        if Path(alias).name != alias:
            raise CommandRejected("Solo se permiten aliases, no rutas de ejecutables")

        prefixes = self.allowed_argument_prefixes.get(alias)
        args = tuple(command[1:])
        if prefixes and not any(args[: len(prefix)] == prefix for prefix in prefixes):
            raise CommandRejected(f"Argumentos no permitidos para: {alias}")

        executable = Path(self.allowed_executables[alias])
        if not executable.is_file():
            raise CommandRejected(f"Ejecutable configurado inexistente: {executable}")
        return [str(executable), *command[1:]]

    def validate_limits(self, timeout_seconds: float, max_output_bytes: int) -> None:
        if timeout_seconds <= 0 or timeout_seconds > self.max_timeout_seconds:
            raise CommandRejected(
                f"timeout fuera de rango; máximo permitido: {self.max_timeout_seconds}s"
            )
        if max_output_bytes <= 0 or max_output_bytes > self.max_output_bytes:
            raise CommandRejected(
                f"límite de salida fuera de rango; máximo permitido: {self.max_output_bytes} bytes"
            )


@dataclass(frozen=True)
class ExecutionRequest:
    """Solicitud serializable de ejecución."""

    workspace_root: Path
    command: tuple[str, ...]
    workdir: Path = Path(".")
    timeout_seconds: float = 30.0
    max_output_bytes: int = 64 * 1024
    extra_env: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ExecutionResult:
    """Resultado y evidencia mínima de una ejecución."""

    command: tuple[str, ...]
    status: str
    return_code: int | None
    stdout: str
    stderr: str
    duration_ms: int
    timed_out: bool
    output_limit_exceeded: bool
    rejected: bool
    rejection_reason: str | None
    workspace_discarded: bool
    isolation: str
    security_boundary: bool
    started_at: str
    finished_at: str

    def to_dict(self) -> dict[str, object]:
        value = asdict(self)
        value["command"] = list(self.command)
        return value

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True)


class SandboxRunner:
    """Ejecuta un comando permitido dentro de una copia descartable."""

    def __init__(self, policy: SandboxPolicy) -> None:
        self.policy = policy

    def run(self, request: ExecutionRequest) -> ExecutionResult:
        started_at = _timestamp()
        started = time.monotonic()
        try:
            command = self.policy.resolve_command(request.command)
            self.policy.validate_limits(
                request.timeout_seconds, request.max_output_bytes
            )
            source = _validate_workspace(request.workspace_root)
            _reject_symlinks(source, self.policy.ignored_names)
            _validate_relative_directory(source, request.workdir)
            environment = self._build_environment(request.extra_env)
        except CommandRejected as exc:
            return _rejected_result(request, started_at, started, str(exc))
        except SandboxError:
            raise

        with tempfile.TemporaryDirectory(prefix="software-analysis-sandbox-") as temp:
            copied_root = Path(temp) / "workspace"
            _copy_workspace(source, copied_root, self.policy.ignored_names)
            environment = _sandbox_user_environment(environment, copied_root)
            copied_workdir = _validate_relative_directory(copied_root, request.workdir)
            return self._run_process(
                request=request,
                command=command,
                cwd=copied_workdir,
                environment=environment,
                started_at=started_at,
                started=started,
            )

    def _build_environment(self, extra_env: Mapping[str, str]) -> dict[str, str]:
        invalid = set(extra_env) - self.policy.allowed_env_vars
        if invalid:
            raise CommandRejected(
                f"Variables de entorno no permitidas: {', '.join(sorted(invalid))}"
            )
        environment = {
            key: value
            for key, value in os.environ.items()
            if key in self.policy.allowed_env_vars
        }
        environment.update({key: str(value) for key, value in extra_env.items()})
        environment["PYTHONNOUSERSITE"] = "1"
        return environment

    def _run_process(
        self,
        *,
        request: ExecutionRequest,
        command: list[str],
        cwd: Path,
        environment: Mapping[str, str],
        started_at: str,
        started: float,
    ) -> ExecutionResult:
        creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        process = subprocess.Popen(
            command,
            cwd=cwd,
            env=dict(environment),
            shell=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            stdin=subprocess.DEVNULL,
            creationflags=creationflags,
            text=False,
        )

        events: queue.Queue[tuple[str, bytes | None]] = queue.Queue()
        threads = [
            threading.Thread(
                target=_drain_pipe,
                args=(name, pipe, events),
                daemon=True,
            )
            for name, pipe in (("stdout", process.stdout), ("stderr", process.stderr))
        ]
        for thread in threads:
            thread.start()

        output: dict[str, bytearray] = {"stdout": bytearray(), "stderr": bytearray()}
        output_size = 0
        streams_done = 0
        timed_out = False
        output_limit_exceeded = False
        deadline = time.monotonic() + request.timeout_seconds

        while streams_done < 2:
            if time.monotonic() > deadline and process.poll() is None:
                timed_out = True
                _terminate_process(process)
            try:
                stream, chunk = events.get(timeout=0.05)
            except queue.Empty:
                if process.poll() is not None and all(not t.is_alive() for t in threads):
                    break
                continue

            if chunk is None:
                streams_done += 1
                continue

            remaining = request.max_output_bytes - output_size
            if remaining > 0:
                piece = chunk[:remaining]
                output[stream].extend(piece)
                output_size += len(piece)
            if len(chunk) > remaining and not output_limit_exceeded:
                output_limit_exceeded = True
                _terminate_process(process)

        if process.poll() is None:
            _terminate_process(process)
        process.wait()
        for thread in threads:
            thread.join(timeout=1)

        finished_at = _timestamp()
        status = "completed"
        if timed_out:
            status = "timeout"
        elif output_limit_exceeded:
            status = "output_limit"
        elif process.returncode:
            status = "failed"

        return ExecutionResult(
            command=request.command,
            status=status,
            return_code=process.returncode,
            stdout=bytes(output["stdout"]).decode(errors="replace"),
            stderr=bytes(output["stderr"]).decode(errors="replace"),
            duration_ms=int((time.monotonic() - started) * 1000),
            timed_out=timed_out,
            output_limit_exceeded=output_limit_exceeded,
            rejected=False,
            rejection_reason=None,
            workspace_discarded=True,
            isolation="process-copy",
            security_boundary=False,
            started_at=started_at,
            finished_at=finished_at,
        )


def default_python_policy() -> SandboxPolicy:
    """Política mínima para ejecutar pytest y compileall del piloto."""

    return SandboxPolicy(
        allowed_executables={"python": sys.executable},
        allowed_argument_prefixes={
            "python": (("-m", "pytest"), ("-m", "compileall")),
        },
    )


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _validate_workspace(path: Path) -> Path:
    try:
        root = path.resolve(strict=True)
    except FileNotFoundError as exc:
        raise SandboxError(f"Workspace inexistente: {path}") from exc
    if not root.is_dir():
        raise SandboxError(f"Workspace no es un directorio: {root}")
    return root


def _validate_relative_directory(root: Path, relative: Path) -> Path:
    if relative.is_absolute() or any(part == ".." for part in relative.parts):
        raise CommandRejected("El directorio de trabajo debe estar dentro del workspace")
    candidate = (root / relative).resolve()
    if not candidate.is_dir():
        raise CommandRejected(f"Directorio de trabajo inexistente: {relative}")
    return candidate


def _copy_workspace(source: Path, destination: Path, ignored_names: Sequence[str]) -> None:
    _reject_symlinks(source, ignored_names)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        source,
        destination,
        symlinks=False,
        ignore=shutil.ignore_patterns(*ignored_names),
    )


def _sandbox_user_environment(environment: Mapping[str, str], copied_root: Path) -> dict[str, str]:
    """Evita que librerías del proyecto lean el perfil real del usuario."""
    isolated = dict(environment)
    isolated["HOME"] = str(copied_root)
    if os.name == "nt":
        isolated["USERPROFILE"] = str(copied_root)
        isolated["HOMEDRIVE"] = copied_root.drive
        isolated["HOMEPATH"] = copied_root.root[len(copied_root.drive):] + str(copied_root.relative_to(copied_root.anchor)) if copied_root.anchor else str(copied_root)
    return isolated


def _reject_symlinks(root: Path, ignored_names: Sequence[str]) -> None:
    ignored = set(name for name in ignored_names if "*" not in name)
    for current, directories, files in os.walk(root):
        directories[:] = [name for name in directories if name not in ignored]
        for name in [*directories, *files]:
            path = Path(current) / name
            if path.is_symlink():
                raise SandboxError(f"No se permiten symlinks en el workspace: {path}")


def _drain_pipe(
    name: str,
    pipe: subprocess.Popen[bytes].stdout | subprocess.Popen[bytes].stderr | None,
    events: queue.Queue[tuple[str, bytes | None]],
) -> None:
    if pipe is None:
        events.put((name, None))
        return
    try:
        while chunk := pipe.read(4096):
            events.put((name, chunk))
    finally:
        events.put((name, None))


def _terminate_process(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    else:
        process.kill()


def _rejected_result(
    request: ExecutionRequest,
    started_at: str,
    started: float,
    reason: str,
) -> ExecutionResult:
    return ExecutionResult(
        command=request.command,
        status="rejected",
        return_code=None,
        stdout="",
        stderr="",
        duration_ms=int((time.monotonic() - started) * 1000),
        timed_out=False,
        output_limit_exceeded=False,
        rejected=True,
        rejection_reason=reason,
        workspace_discarded=False,
        isolation="none",
        security_boundary=False,
        started_at=started_at,
        finished_at=_timestamp(),
    )
