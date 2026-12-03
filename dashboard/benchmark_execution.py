"""Ejecución controlada de benchmarks declarados por el proyecto."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

from integrations.remote_repositories import RemoteIntegrationError, _extract_archive, provider
from sandbox.executor import CommandRejected, ExecutionRequest, SandboxRunner, SandboxPolicy

from .check_execution import _execution_env, _python_executable, _workdir
from .project_analysis import validate_project_path


BENCHMARK_SCRIPTS = {"benchmark", "bench", "perf", "performance"}


class BenchmarkExecutionError(ValueError):
    pass


def execute_benchmark(snapshot: dict[str, Any], benchmark_id: str) -> dict[str, Any]:
    benchmark = next((item for item in snapshot.get("benchmarks", []) if str(item.get("id")) == benchmark_id), None)
    if benchmark is None:
        raise BenchmarkExecutionError("El benchmark no existe o no fue declarado por el proyecto")
    if benchmark.get("status") not in {"detected_not_executed", "failed", "timeout", "output_limit", "blocked", "rejected"}:
        raise BenchmarkExecutionError("El benchmark ya fue evaluado en esta corrida")
    if isinstance(snapshot.get("remote"), dict):
        return _execute_remote_benchmark(snapshot, benchmark, benchmark_id)
    root = validate_project_path(str(snapshot["run"]["source_root"]))
    return _execute_benchmark_in_root(root, benchmark, benchmark_id)


def _execute_remote_benchmark(snapshot: dict[str, Any], benchmark: dict[str, Any], benchmark_id: str) -> dict[str, Any]:
    remote = snapshot.get("remote", {})
    provider_name = str(remote.get("provider") or "")
    project = str(remote.get("project") or "")
    ref = str(remote.get("head") or "")
    if not provider_name or not project or not ref:
        raise BenchmarkExecutionError("La corrida remota no conserva proveedor, repositorio y rama para ejecutar el benchmark")
    try:
        adapter = provider(provider_name)
        with tempfile.TemporaryDirectory(prefix="vera-remote-benchmark-") as temporary:
            root = _extract_archive(adapter.archive(project, ref), Path(temporary))
            return _execute_benchmark_in_root(root, benchmark, benchmark_id)
    except RemoteIntegrationError as exc:
        raise BenchmarkExecutionError(f"No se pudo preparar el benchmark remoto: {exc}") from exc


def _execute_benchmark_in_root(root: Path, benchmark: dict[str, Any], benchmark_id: str) -> dict[str, Any]:
    workdir = _workdir(benchmark)
    command = _command_for(benchmark)
    policy = _policy_for(command, root, workdir)
    result = SandboxRunner(policy).run(
        ExecutionRequest(
            workspace_root=root,
            workdir=workdir,
            command=tuple(command),
            timeout_seconds=min(float(benchmark.get("timeout_seconds") or 300), 300.0),
            max_output_bytes=256 * 1024,
            extra_env=_execution_env(root, workdir),
        )
    )
    parsed = _parse_metrics(result.stdout)
    return {
        "benchmark_id": benchmark_id,
        **result.to_dict(),
        "metrics": parsed,
        "measurement_status": "completed" if result.status == "completed" else "blocked" if result.status == "rejected" else result.status,
        "interpretation": _interpretation(result.status, parsed),
    }


def _command_for(benchmark: dict[str, Any]) -> list[str]:
    runtime = str(benchmark.get("runtime") or "")
    script = str(benchmark.get("script") or "")
    if runtime == "node" and script in BENCHMARK_SCRIPTS:
        return ["npm", "run", script]
    if runtime == "python":
        entry = str(benchmark.get("entrypoint") or "")
        if entry and Path(entry).name in {"benchmark.py", "bench.py", "performance.py"} and ".." not in Path(entry).parts:
            return ["python", entry.replace("\\", "/")]
    raise BenchmarkExecutionError("El benchmark no coincide con la allowlist local de VERA")


def _policy_for(command: list[str], root: Path, workdir: Path) -> SandboxPolicy:
    alias = command[0]
    if alias == "python":
        executable = _python_executable(root, workdir)
        return SandboxPolicy(
            allowed_executables={"python": executable},
            allowed_argument_prefixes={"python": (tuple(command[1:2]),)},
            max_timeout_seconds=300.0,
            max_output_bytes=256 * 1024,
        )
    if alias == "npm":
        executable = shutil.which("npm") or shutil.which("npm.cmd")
        if not executable:
            raise BenchmarkExecutionError("npm no esta disponible en PATH")
        return SandboxPolicy(
            allowed_executables={"npm": executable},
            allowed_argument_prefixes={"npm": (("run", command[2]),)},
            max_timeout_seconds=300.0,
            max_output_bytes=256 * 1024,
        )
    raise CommandRejected(f"Ejecutable de benchmark no permitido: {alias}")


def _parse_metrics(stdout: str) -> dict[str, Any]:
    """Lee una línea JSON explícita; nunca inventa métricas desde texto libre."""
    for line in stdout.splitlines():
        if not line.startswith("VERA_BENCHMARK_JSON"):
            continue
        _, _, payload = line.partition(" ")
        try:
            value = json.loads(payload)
        except json.JSONDecodeError:
            return {"status": "invalid_metrics", "results": []}
        if not isinstance(value, dict):
            return {"status": "invalid_metrics", "results": []}
        return {"status": "reported", "results": value.get("results", []), "throughput": value.get("throughput"), "errors": value.get("errors"), "p50_ms": value.get("p50_ms"), "p95_ms": value.get("p95_ms"), "p99_ms": value.get("p99_ms"), "memory_bytes": value.get("memory_bytes")}
    return {"status": "completed_without_metrics", "results": []}


def _interpretation(status: str, metrics: dict[str, Any]) -> str:
    if status == "rejected":
        return "El benchmark quedo bloqueado por la politica de ejecucion; no se inicio ningun proceso del proyecto."
    if status != "completed":
        return "El benchmark no produjo una medición exitosa; revisar el resultado de ejecución."
    if metrics.get("status") == "reported":
        return "Métricas reportadas explícitamente por el benchmark del proyecto."
    return "El comando terminó, pero no emitió la línea VERA_BENCHMARK_JSON requerida para cuantificar workload."
