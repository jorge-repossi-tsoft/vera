"""Entrada segura y análisis estático de proyectos locales."""

from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from analysis.mapper import ProgramMapper
from capabilities.inventory import CapabilityInventory
from security.scanner import SecurityScanner

from .store import MetricStore


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "dashboard" / "data"


class ProjectInputError(ValueError):
    """La entrada no cumple el contrato de proyecto local."""


def validate_project_path(raw_path: str) -> Path:
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise ProjectInputError("project_path es obligatorio")
    candidate = Path(raw_path.strip()).expanduser()
    try:
        resolved = candidate.resolve(strict=True)
    except FileNotFoundError as exc:
        raise ProjectInputError("La carpeta indicada no existe") from exc
    if not resolved.is_dir():
        raise ProjectInputError("project_path debe ser una carpeta")
    if resolved == Path(resolved.anchor):
        raise ProjectInputError("No se permite analizar una raíz de disco completa")
    return resolved


def detect_stack(project_root: Path) -> dict[str, Any]:
    project_root = project_root.resolve(strict=True)
    roots = _project_roots(project_root)
    markers = []
    seen: set[tuple[str, str]] = set()
    for item in roots:
        key = (item["stack"], item["path"])
        if key in seen:
            continue
        seen.add(key)
        markers.append({"id": item["stack"], "label": item["label"], "evidence": ", ".join(item["config_files"]), "path": item["path"]})
    test_commands = _test_commands(project_root, roots)
    benchmark_commands = _benchmark_commands(project_root, roots)
    return {
        "stacks": markers,
        "primary": markers[0]["id"] if markers else "unknown",
        "project_roots": roots,
        "test_commands": test_commands,
        "benchmark_commands": benchmark_commands,
        "facts": ["La detección se basa en archivos de configuración; no ejecuta comandos automáticamente."],
    }


def build_project_snapshot(project_root: Path, project_name: str | None = None, progress: Callable[[str, str, int, int], None] | None = None) -> dict[str, Any]:
    from .deep_analysis import build_deep_snapshot

    return build_deep_snapshot(project_root, project_name, progress=progress)

    # Legacy pilot-compatible implementation retained below for reference.
    started = time.perf_counter()
    started_at = _timestamp()
    project_root = validate_project_path(str(project_root))
    project_id = _project_id(project_root)
    analysis_id = f"analysis-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')}"
    stack = detect_stack(project_root)

    python_map = ProgramMapper().map(project_root)
    security_report = SecurityScanner().scan(project_root)
    inventory = _load_capability_inventory()
    finished_at = _timestamp()
    duration_ms = max(0, round((time.perf_counter() - started) * 1000))
    python_files = int(python_map.facts["python_files_analyzed"])
    security_findings = [_asdict(item) for item in security_report.findings]
    dependencies = list(security_report.dependency_inventory)
    source_label = str(project_root)

    metrics = [
        _metric("analysis_runs", "Análisis realizados", 1, "corrida", "COUNT(runs)", "dashboard/project_analysis.py", "corrida actual", 1),
        _metric("python_files", "Archivos Python analizados", python_files, "archivos", "COUNT(archivos Python analizados)", "analysis.mapper.ProgramMapper", "corrida actual", python_files),
        _metric("confirmed_bugs", "Bugs confirmados", 0, "bugs", "COUNT(status=confirmed)", "No hay reproducción configurada para este proyecto", "corrida actual", 0),
        _metric("reproduction_rate", "Tasa de reproducción", None, "sin datos", "reproduced / attempted * 100", "No se ejecutaron tests sin autorización explícita", "corrida actual", None),
        _metric("security_findings", "Hallazgos de seguridad", len(security_findings), "hallazgos", "COUNT(security findings)", "security.scanner.SecurityScanner", "corrida actual", len(security_report.scanned_files)),
        _metric("dependencies", "Dependencias inventariadas", len(dependencies), "dependencias", "COUNT(dependency inventory)", "security.scanner.SecurityScanner", "corrida actual", len(dependencies)),
        _metric("improvement_proposals", "Propuestas de mejora", 0, "propuestas", "COUNT(proposals)", "No hay propuestas automáticas para este proyecto todavía", "corrida actual", 0),
        _metric("skills", "Skills observadas", inventory["summary"]["unique_skill_names"], "skills", "COUNT(unique skill names)", "capabilities/inventory.json", "inventario 2026-12-01", inventory["summary"]["unique_skill_names"]),
        _metric("agents", "Roles de agentes", inventory["summary"]["project_agent_roles"], "roles", "COUNT(project agent roles)", "capabilities/inventory.json", "inventario 2026-12-01", inventory["summary"]["project_agent_roles"]),
        _metric("analysis_duration", "Duración del análisis", duration_ms, "ms", "finished_at - started_at", "dashboard/project_analysis.py", "corrida actual", None),
    ]

    evidence = [
        {"id": f"{analysis_id}-map", "kind": "program-map", "title": "Mapa AST del proyecto", "source": "analysis.mapper.ProgramMapper", "location": source_label, "payload": python_map.to_dict()},
        {"id": f"{analysis_id}-security", "kind": "security", "title": "Escaneo local de seguridad", "source": "security.scanner.SecurityScanner", "location": source_label, "payload": security_report.to_dict()},
        {"id": f"{analysis_id}-stack", "kind": "stack", "title": "Stack y comandos detectados", "source": "dashboard.project_analysis.detect_stack", "location": source_label, "payload": stack},
    ]
    bugs: list[dict[str, Any]] = []
    snapshot = {
        "run": {
            "run_id": analysis_id,
            "project_id": project_id,
            "project_name": project_name or project_root.name,
            "started_at": started_at,
            "finished_at": finished_at,
            "status": "completed",
            "source_root": source_label,
            "duration_ms": duration_ms,
            "configuration": {"read_only": True, "tests_executed": False, "network": False},
            "limitations": [
                "No se ejecutaron tests ni comandos del proyecto en esta primera corrida; solo se detectaron candidatos.",
                "La reproducción automática de bugs requiere adaptadores específicos del proyecto.",
                "El scanner de dependencias no consulta una base de advisories externa.",
                "El sandbox actual usa process-copy y declara security_boundary=false porque Docker no está disponible.",
            ],
        },
        "metrics": metrics,
        "home": {
            "headline": f"Lectura de {project_name or project_root.name}",
            "subtitle": "Corrida local de diagnóstico con entrada de proyecto explícita y modo lectura.",
            "facts": [
                f"Proyecto identificado como {project_id}.",
                f"Stack primario detectado: {stack['primary']}.",
                f"Se analizaron {len(security_report.scanned_files)} archivos compatibles con el scanner de seguridad.",
            ],
            "trend": "Sin tendencia histórica para este proyecto: es su primera corrida.",
        },
        "errors": [],
        "broken_functionality": [],
        "bugs": bugs,
        "security": security_findings,
        "vulnerabilities": [
            {"id": f"DEP-{index:03d}", "dependency": item["name"], "advisory_status": item["advisory_status"], "impact": "Sin evaluación CVE: no hay base de advisories conectada.", "source": "security.scanner.SecurityScanner"}
            for index, item in enumerate(dependencies, start=1)
        ],
        "scalability": {"static": {"python_files": python_files, "non_empty_lines": _non_empty_python_lines(project_root), "branch_nodes": None, "import_statements": None, "mapper_symbols": python_map.facts["symbols"]}, "benchmark": {"results": [], "observed_ratio_largest_to_smallest": None, "interpretation": "Sin benchmark: requiere adaptador de workload y comando aprobado para este proyecto."}, "interpretation": "Lectura estática; no representa capacidad de producción."},
        "improvements": [],
        "skills": _skills(inventory),
        "agents": _agents(inventory),
        "evidence": evidence,
        "meta": {"analysis_id": analysis_id, "project_id": project_id, "stack": stack, "generated_at": finished_at, "facts_vs_inferences": "Los campos de fuente y evidencia son observados; las limitaciones se declaran en la corrida."},
    }
    return snapshot


def persist_project_snapshot(snapshot: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "dashboard.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
    MetricStore(DATA_DIR / "metrics.sqlite3").save_snapshot(snapshot)


def _project_id(path: Path) -> str:
    digest = hashlib.sha256(str(path).lower().encode("utf-8")).hexdigest()[:12]
    return f"project-{digest}"


def _project_roots(path: Path) -> list[dict[str, Any]]:
    ignored = {".git", ".venv", "venv", "env", "node_modules", ".next", ".tmp", "reducto-out", "dist", "build", "coverage", "__pycache__"}
    candidates = [path]
    for current, directories, _ in os.walk(path, followlinks=False):
        directories[:] = [name for name in directories if name not in ignored]
        candidates.extend(Path(current) / name for name in directories)
    roots: list[dict[str, Any]] = []
    for candidate in sorted(set(candidates)):
        stacks: list[tuple[str, str]] = []
        configs_by_stack: dict[str, list[str]] = {}
        if any((candidate / name).is_file() for name in ("pyproject.toml", "setup.py", "requirements.txt", "requirements-dev.txt")):
            configs_by_stack["python"] = [name for name in ("pyproject.toml", "setup.py", "requirements.txt", "requirements-dev.txt") if (candidate / name).is_file()]
            stacks.append(("python", "Python"))
        if (candidate / "package.json").is_file():
            configs_by_stack["node"] = ["package.json"]
            stacks.append(("node", "Node.js"))
        if (candidate / "pom.xml").is_file():
            configs_by_stack["java-maven"] = ["pom.xml"]
            stacks.append(("java-maven", "Java / Maven"))
        if (candidate / "build.gradle").is_file() or (candidate / "build.gradle.kts").is_file():
            configs_by_stack["java-gradle"] = [name for name in ("build.gradle", "build.gradle.kts") if (candidate / name).is_file()]
            stacks.append(("java-gradle", "Java / Gradle"))
        if (candidate / "go.mod").is_file():
            configs_by_stack["go"] = ["go.mod"]
            stacks.append(("go", "Go"))
        if (candidate / "Cargo.toml").is_file():
            configs_by_stack["rust"] = ["Cargo.toml"]
            stacks.append(("rust", "Rust"))
        relative = candidate.relative_to(path).as_posix() if candidate != path else "."
        for stack, label in stacks:
            roots.append({"id": f"{stack}-{relative.replace('/', '-')}", "path": relative, "stack": stack, "label": label, "config_files": configs_by_stack.get(stack, [])})
    return roots


def _test_commands(path: Path, roots: list[dict[str, Any]]) -> list[dict[str, Any]]:
    commands: list[dict[str, str]] = []
    supported_scripts = {"test", "lint", "typecheck", "build", "check", "compile"}
    for root in roots:
        root_path = path if root["path"] == "." else path / root["path"]
        cwd = root["path"]
        suffix = "raíz" if cwd == "." else cwd
        if root["stack"] == "python" and (root_path / "tests").is_dir():
            commands.append({"id": f"{root['id']}-pytest", "name": f"pytest ({suffix})", "label": f"pytest ({suffix})", "command": "pytest", "cwd": cwd, "kind": "test", "runtime": "python", "status": "detected_not_executed", "reason": "Requiere autorización explícita y ejecución aislada."})
        if root["stack"] == "node":
            try:
                package = json.loads((root_path / "package.json").read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                package = {}
            for name, script in package.get("scripts", {}).items():
                if str(name) not in supported_scripts:
                    continue
                commands.append({"id": f"{root['id']}-{name}", "name": f"npm run {name} ({suffix})" if name != "test" else f"npm test ({suffix})", "label": str(name), "command": str(script), "cwd": cwd, "kind": str(name), "runtime": "node", "status": "detected_not_executed", "reason": "Requiere autorización explícita y ejecución aislada."})
    return commands


def _benchmark_commands(path: Path, roots: list[dict[str, Any]]) -> list[dict[str, Any]]:
    commands: list[dict[str, Any]] = []
    for root in roots:
        root_path = path if root["path"] == "." else path / root["path"]
        cwd = root["path"]
        suffix = "raíz" if cwd == "." else cwd
        if root["stack"] == "node":
            try:
                package = json.loads((root_path / "package.json").read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                package = {}
            for name in package.get("scripts", {}):
                if str(name).lower() not in {"benchmark", "bench", "perf", "performance"}:
                    continue
                script_command = str(package.get("scripts", {}).get(name, ""))
                entrypoint = None
                parts = script_command.split()
                for index, part in enumerate(parts[:-1]):
                    if part in {"node", "tsx", "ts-node"} and ".." not in Path(parts[index + 1]).parts:
                        entrypoint = parts[index + 1]
                        break
                commands.append({"id": f"{root['id']}-benchmark-{name}", "name": f"npm run {name} ({suffix})", "script": str(name), "cwd": cwd, "runtime": "node", "kind": "benchmark", "entrypoint": entrypoint, "config_file": "package.json", "status": "detected_not_executed", "reason": "Benchmark declarado por el proyecto; requiere autorización y ejecución aislada."})
        if root["stack"] == "python":
            for relative in ("benchmark.py", "bench.py", "performance.py", "scripts/benchmark.py", "scripts/bench.py", "scripts/performance.py"):
                if (root_path / relative).is_file():
                    commands.append({"id": f"{root['id']}-benchmark-{relative.replace('/', '-')}", "name": f"python {relative} ({suffix})", "entrypoint": relative, "cwd": cwd, "runtime": "python", "kind": "benchmark", "status": "detected_not_executed", "reason": "Script de benchmark declarado por el proyecto; requiere autorización y ejecución aislada."})
    return commands


def _load_capability_inventory() -> dict[str, Any]:
    return json.loads((ROOT / "capabilities" / "inventory.json").read_text(encoding="utf-8"))


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _metric(metric_id: str, label: str, value: Any, unit: str, formula: str, source: str, period: str, denominator: Any) -> dict[str, Any]:
    return {"id": metric_id, "label": label, "value": value, "unit": unit, "formula": formula, "source": source, "period": period, "denominator": denominator}


def _asdict(value: Any) -> dict[str, Any]:
    from dataclasses import asdict
    return asdict(value)


def _non_empty_python_lines(root: Path) -> int:
    total = 0
    for path in root.rglob("*.py"):
        if any(part in {".venv", ".git", "__pycache__", ".pytest_cache", "node_modules", "dist", "build"} for part in path.parts):
            continue
        try:
            total += sum(bool(line.strip()) for line in path.read_text(encoding="utf-8").splitlines())
        except (OSError, UnicodeDecodeError):
            continue
    return total


def _skills(inventory: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"id": f"SKILL-{index:03d}", "name": name, "status": "observed", "source": "capabilities/inventory.json", "usage": "No ejecutada en esta corrida"} for index, name in enumerate(inventory.get("skills_observed_unique", []), start=1)]


def _agents(inventory: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"id": f"AGENT-{index:03d}", "name": item["name"], "version": item["version"], "permissions": item["permissions_observed"], "source": item["source"], "status": "registered"} for index, item in enumerate(inventory.get("agents", []), start=1)]
