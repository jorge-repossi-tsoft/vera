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
TOP_LEVEL_METRICS = ("throughput", "errors", "p50_ms", "p95_ms", "p99_ms", "memory_bytes")
RESULT_METRICS = ("input_size", "median_ms", "p50_ms", "p95_ms", "p99_ms", "peak_memory_bytes", "memory_bytes", "throughput", "errors")
METRIC_UNITS = {"throughput": "operations_per_second", "errors": "count", "p50_ms": "ms", "p95_ms": "ms", "p99_ms": "ms", "memory_bytes": "bytes"}
WORKLOAD_ALIASES = {
    "synthetic": "synthetic",
    "sintetico": "synthetic",
    "sintético": "synthetic",
    "generated": "synthetic",
    "real": "real",
    "production_like": "real",
    "production-like": "real",
    "project": "real",
    "proyecto": "real",
}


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
    workload = _workload_descriptor(benchmark, parsed)
    measurement_status = _measurement_status(result.status, parsed)
    measurement_quality = _measurement_quality(result.status, parsed, workload)
    result_dict = result.to_dict()
    return {
        "benchmark_id": benchmark_id,
        **result_dict,
        "metrics": parsed,
        "measurement_status": measurement_status,
        "measurement_quality": measurement_quality,
        "workload": workload,
        "metric_sources": parsed.get("metric_sources", {}),
        "warnings": _warnings(result.status, parsed, workload),
        "failure_classification": _failure_classification(result.status, result.stderr, benchmark),
        "next_action": _next_action(result.status, parsed, workload),
        "evidence": {
            "source": "VERA_BENCHMARK_JSON" if parsed.get("status") == "reported" else "execution",
            "file": benchmark.get("entrypoint") or benchmark.get("config_file") or benchmark.get("cwd") or ".",
            "command": result_dict.get("command", []),
            "stdout": result.stdout,
            "stderr": result.stderr,
            "return_code": result.return_code,
            "duration_ms": result.duration_ms,
            "isolation": result.isolation,
            "workspace_discarded": result.workspace_discarded,
            "security_boundary": result.security_boundary,
            "started_at": result.started_at,
            "finished_at": result.finished_at,
        },
        "interpretation": _interpretation(result.status, parsed, workload, measurement_quality),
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
        results = value.get("results", [])
        if not isinstance(results, list) or any(not isinstance(item, dict) for item in results):
            return {"status": "invalid_metrics", "results": [], "warnings": ["results debe ser una lista de objetos."]}
        parsed_results = [_normalize_result(item) for item in results]
        parsed = {
            "status": "reported",
            "results": parsed_results,
            "throughput": value.get("throughput"),
            "errors": value.get("errors"),
            "p50_ms": value.get("p50_ms"),
            "p95_ms": value.get("p95_ms"),
            "p99_ms": value.get("p99_ms"),
            "memory_bytes": value.get("memory_bytes"),
            "workload": _declared_workload(value),
            "target": value.get("target") if isinstance(value.get("target"), str) else None,
            "inputs": value.get("inputs") if isinstance(value.get("inputs"), (list, dict)) else None,
        }
        contract_warnings = _contract_warnings(parsed)
        if contract_warnings:
            parsed["status"] = "invalid_metrics"
        parsed["metric_sources"] = _metric_sources(parsed)
        parsed["metric_units"] = {key: METRIC_UNITS[key] for key in TOP_LEVEL_METRICS if parsed.get(key) is not None}
        parsed["available_metrics"] = [key for key in TOP_LEVEL_METRICS if parsed.get(key) is not None]
        warnings: list[str] = contract_warnings
        if parsed["workload"]["kind"] == "unknown":
            warnings.append("El benchmark no declaró si el workload es sintético o real.")
        if not parsed["available_metrics"] and not parsed_results:
            warnings.append("El contrato no contiene métricas cuantitativas ni resultados por entrada.")
        parsed["warnings"] = warnings
        return parsed
    return {"status": "completed_without_metrics", "results": []}


def _normalize_result(item: dict[str, Any]) -> dict[str, Any]:
    """Conserva evidencia declarada sin convertir valores ausentes en ceros."""
    return {key: value for key, value in item.items() if key in RESULT_METRICS or key in {"label", "name", "unit"}}


def _contract_warnings(metrics: dict[str, Any]) -> list[str]:
    warnings: list[str] = []
    for key in TOP_LEVEL_METRICS:
        value = metrics.get(key)
        if value is not None and (not isinstance(value, (int, float)) or isinstance(value, bool)):
            warnings.append(f"{key} debe ser numérico o null.")
    for index, item in enumerate(metrics.get("results", [])):
        for key in RESULT_METRICS:
            value = item.get(key)
            if key != "input_size" and value is not None and (not isinstance(value, (int, float)) or isinstance(value, bool)):
                warnings.append(f"results[{index}].{key} debe ser numérico o null.")
    return warnings


def _declared_workload(value: dict[str, Any]) -> dict[str, Any]:
    raw = value.get("workload_type", value.get("workload_kind"))
    if raw is None and isinstance(value.get("workload"), str):
        raw = value.get("workload")
    kind = WORKLOAD_ALIASES.get(str(raw).strip().lower(), "unknown") if raw is not None else "unknown"
    return {
        "kind": kind,
        "declared": raw is not None,
        "name": value.get("workload_name") if isinstance(value.get("workload_name"), str) else None,
        "target": value.get("target") if isinstance(value.get("target"), str) else None,
    }


def _workload_descriptor(benchmark: dict[str, Any], metrics: dict[str, Any]) -> dict[str, Any]:
    declared = metrics.get("workload") if isinstance(metrics.get("workload"), dict) else {}
    if declared.get("kind") not in {None, "unknown"}:
        return declared
    raw = benchmark.get("workload_type", benchmark.get("workload_kind"))
    kind = WORKLOAD_ALIASES.get(str(raw).strip().lower(), "unknown") if raw is not None else "unknown"
    return {
        "kind": kind,
        "declared": raw is not None,
        "name": benchmark.get("workload_name") or benchmark.get("name"),
        "target": benchmark.get("target"),
    }


def _metric_sources(metrics: dict[str, Any]) -> dict[str, str]:
    sources = {
        key: "VERA_BENCHMARK_JSON"
        for key in TOP_LEVEL_METRICS
        if metrics.get(key) is not None
    }
    for item in metrics.get("results", []):
        if not isinstance(item, dict):
            continue
        for key in RESULT_METRICS:
            if item.get(key) is not None:
                sources.setdefault(f"results.{key}", "VERA_BENCHMARK_JSON")
    return sources


def _next_action(status: str, metrics: dict[str, Any], workload: dict[str, Any]) -> str:
    if status != "completed":
        return "Revisar la evidencia de ejecución y resolver el bloqueo antes de interpretar rendimiento."
    if metrics.get("status") != "reported":
        return "Agregar VERA_BENCHMARK_JSON con resultados y métricas explícitas; volver a ejecutar en copia aislada."
    if workload.get("kind") == "unknown":
        return "Declarar workload_type como synthetic o real y repetir la medición para habilitar comparaciones."
    if workload.get("kind") == "synthetic":
        return "Repetir con el flujo real del proyecto si se necesita una conclusión funcional; esta medición es sintética."
    return "Repetir con el mismo workload y entorno para obtener una comparación compatible."


def _measurement_status(status: str, metrics: dict[str, Any]) -> str:
    if status == "rejected":
        return "blocked"
    if status != "completed":
        return status
    if metrics.get("status") == "reported":
        return "completed"
    if metrics.get("status") == "invalid_metrics":
        return "invalid_metrics"
    return "completed_without_metrics"


def _measurement_quality(status: str, metrics: dict[str, Any], workload: dict[str, Any]) -> str:
    if status == "rejected":
        return "blocked"
    if status != "completed":
        return "failure"
    if metrics.get("status") != "reported" or workload.get("kind") == "unknown":
        return "warning"
    return "valid"


def _warnings(status: str, metrics: dict[str, Any], workload: dict[str, Any]) -> list[str]:
    warnings = list(metrics.get("warnings", [])) if isinstance(metrics.get("warnings"), list) else []
    if workload.get("kind") == "unknown" and "El benchmark no declaró si el workload es sintético o real." not in warnings:
        warnings.append("El benchmark no declaró si el workload es sintético o real.")
    if status != "completed":
        warnings.append("La ejecución no produjo una medición válida.")
    return warnings


def _failure_classification(status: str, stderr: str, benchmark: dict[str, Any]) -> str | None:
    if status == "rejected":
        return "blocked_by_policy"
    if status == "completed":
        return None
    if str(benchmark.get("runtime")) == "node" and any(
        marker in stderr.lower()
        for marker in ("cannot find module", "module_not_found", "command not found", "is not recognized")
    ):
        return "node_dependency_warning"
    return "execution_failure"


def _interpretation(status: str, metrics: dict[str, Any], workload: dict[str, Any] | None = None, quality: str | None = None) -> str:
    if status == "rejected":
        return "El benchmark quedo bloqueado por la politica de ejecucion; no se inicio ningun proceso del proyecto."
    if status != "completed":
        return "El benchmark no produjo una medición válida; revisar la evidencia de ejecución y no interpretarlo como bug del proyecto."
    if metrics.get("status") != "reported":
        return "El comando terminó, pero no emitió la línea VERA_BENCHMARK_JSON requerida para cuantificar workload."
    kind = (workload or {}).get("kind", "unknown")
    if kind == "synthetic":
        return "Medición explícita de un workload sintético; no representa automáticamente el flujo real ni producción."
    if kind == "real":
        return "Medición explícita del workload declarado como real por el benchmark; el entorno sigue limitando la comparación con producción."
    return "Métricas reportadas explícitamente, pero el benchmark no declaró el tipo de workload; resultado con advertencia."


def compare_benchmark_results(history: list[dict[str, Any]], current: dict[str, Any]) -> dict[str, Any]:
    """Compara solo corridas del mismo benchmark y con contrato compatible."""
    candidates = [
        item for item in history
        if isinstance(item, dict)
        and item.get("benchmark_id") == current.get("benchmark_id")
        and item.get("measurement_status") == "completed"
        and isinstance(item.get("metrics"), dict)
        and item["metrics"].get("status") == "reported"
    ]
    if not candidates:
        return {"status": "not_available", "reason": "No hay una corrida anterior compatible para comparar.", "metrics": {}, "limitations": []}
    baseline = candidates[-1]
    current_workload = current.get("workload", {})
    baseline_workload = baseline.get("workload", {})
    if current_workload.get("kind") == "unknown" or baseline_workload.get("kind") == "unknown":
        return {
            "status": "not_comparable",
            "reason": "No se comparan corridas cuyo tipo de workload no fue declarado.",
            "metrics": {},
            "limitations": ["Declarar workload_type como synthetic o real en VERA_BENCHMARK_JSON."],
        }
    if current_workload.get("kind") != baseline_workload.get("kind"):
        return {
            "status": "not_comparable",
            "reason": "Las corridas declaran tipos de workload diferentes.",
            "metrics": {},
            "limitations": ["Comparar workloads sintéticos y reales mezclaría mediciones distintas."],
        }
    current_metrics = current.get("metrics", {})
    baseline_metrics = baseline.get("metrics", {})
    current_units = current_metrics.get("metric_units", {})
    baseline_units = baseline_metrics.get("metric_units", {})
    comparable: dict[str, dict[str, Any]] = {}
    for key in TOP_LEVEL_METRICS:
        previous = baseline_metrics.get(key)
        actual = current_metrics.get(key)
        if current_units.get(key) != baseline_units.get(key):
            continue
        if isinstance(previous, (int, float)) and not isinstance(previous, bool) and isinstance(actual, (int, float)) and not isinstance(actual, bool):
            comparable[key] = {"baseline": previous, "current": actual, "delta": actual - previous, "variation_percent": _variation_percent(previous, actual)}
    if not comparable:
        return {
            "status": "not_comparable",
            "reason": "No hay métricas agregadas compatibles entre ambas corridas.",
            "metrics": {},
            "limitations": ["Las métricas faltantes o con unidades distintas no se rellenan ni se comparan."],
        }
    return {
        "status": "comparable",
        "baseline": {"benchmark_id": baseline.get("benchmark_id"), "finished_at": baseline.get("finished_at")},
        "metrics": comparable,
        "reason": "Se compararon únicamente métricas explícitas del mismo benchmark y workload.",
        "limitations": ["La variación depende del entorno, cache, datos y aislamiento de cada corrida."],
    }


def _variation_percent(previous: float, actual: float) -> float | None:
    if previous == 0:
        return None
    return round(((actual - previous) / abs(previous)) * 100, 2)
