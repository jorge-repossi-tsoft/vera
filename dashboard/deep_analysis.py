"""Pipeline profundo de lectura de proyectos web y Python."""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from analysis.mapper import ProgramMapper
from analysis.quality import QualityAnalyzer
from analysis.web_mapper import WebMapper
from security.scanner import SecurityScanner

from .runtime_execution import discover_runtime_services
from llm.pipeline import run_pipeline
from .project_analysis import (
    _agents,
    _asdict,
    _load_capability_inventory,
    _metric,
    _project_id,
    _skills,
    _timestamp,
    detect_stack,
    validate_project_path,
)


def build_deep_snapshot(project_root: Path, project_name: str | None = None, progress: Callable[[str, str, int, int], None] | None = None) -> dict[str, Any]:
    total_steps = 10
    _report_progress(progress, "Preparando", "Validando la carpeta del proyecto", 0, total_steps)
    started = time.perf_counter()
    started_at = _timestamp()
    project_root = validate_project_path(str(project_root))
    project_id = _project_id(project_root)
    analysis_id = f"analysis-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')}"
    stack = detect_stack(project_root)
    _report_progress(progress, "Estructura", "Detectando raíces, stack y comandos permitidos", 1, total_steps)
    web_map = WebMapper().map(project_root)
    python_map = ProgramMapper().map(project_root)
    source_count = max(int(web_map.facts.get("source_files", 0)), int(python_map.facts.get("python_files_analyzed", 0)))
    _report_progress(progress, "Lectura", f"Leyendo {source_count} archivos de código fuente", 2, total_steps)
    _report_progress(progress, "Mapa del programa", "Resolviendo símbolos, imports, rutas y endpoints", 3, total_steps)
    security_report = SecurityScanner().scan(project_root)
    scanned_count = len(security_report.scanned_files) if not isinstance(security_report.scanned_files, int) else security_report.scanned_files
    _report_progress(progress, "Seguridad", f"Revisando patrones de seguridad en {scanned_count} archivos", 4, total_steps)
    quality_report = QualityAnalyzer().analyze(project_root, web_map)
    _report_progress(progress, "Calidad", "Calculando deuda técnica, usabilidad y mejoras", 5, total_steps)
    inventory = _load_capability_inventory()
    generated = _generated_directories(project_root)
    finished_at = _timestamp()
    duration_ms = max(0, round((time.perf_counter() - started) * 1000))
    security_findings = [_asdict(item) for item in security_report.findings]
    dependencies = list(security_report.dependency_inventory)
    security_coverage = _security_coverage(security_findings, dependencies)
    quality_findings = quality_report["quality"]
    usability_findings = quality_report["usability"]
    improvements = quality_report["improvements"]
    tests_detected = int(web_map.facts["test_files"])
    checks = _checks(stack, web_map)
    benchmarks = list(stack.get("benchmark_commands", []))
    runtime_services = discover_runtime_services(project_root, stack)
    _report_progress(progress, "Verificaciones", f"Preparando {len(checks)} checks, {len(benchmarks)} benchmarks y {len(runtime_services)} servicios runtime", 6, total_steps)
    checks_detected = len(checks)
    source_files = int(web_map.facts["source_files"])
    confirmed_bugs: int | None = None

    metrics = [
        _metric("analysis_runs", "Análisis realizados", 1, "corrida", "COUNT(runs)", "dashboard/deep_analysis.py", "corrida actual", 1),
        _metric("source_files", "Archivos de código fuente", source_files, "archivos", "COUNT(source files)", "analysis.web_mapper.WebMapper", "corrida actual", source_files),
        _metric("generated_excluded", "Artefactos generados excluidos", len(generated), "carpetas", "COUNT(excluded generated directories)", "security.scanner.SecurityScanner", "corrida actual", len(generated)),
        _metric("confirmed_bugs", "Bugs confirmados", confirmed_bugs, "no evaluado", "COUNT(status=confirmed)", "No se ejecutaron verificaciones en esta corrida", "corrida actual", None),
        _metric("reproduction_rate", "Tasa de reproducciÃ³n", None, "no evaluado", "reproduced / attempted * 100", "No se ejecutaron tests ni comandos del proyecto", "corrida actual", None),
        _metric("bug_candidates", "Candidatos a revisar", len([item for item in quality_findings if item["category"] != "maintainability"]), "candidatos", "COUNT(heuristic candidates)", "analysis.quality.QualityAnalyzer", "corrida actual", len(quality_findings)),
        _metric("tests_detected", "Tests detectados", tests_detected, "archivos", "COUNT(test files)", "analysis.web_mapper.WebMapper", "corrida actual", tests_detected),
        _metric("checks_detected", "Verificaciones disponibles", checks_detected, "comandos", "COUNT(detected scripts and checks)", "dashboard.deep_analysis.py", "corrida actual", checks_detected),
        _metric("runtime_services_detected", "Servicios runtime detectados", len(runtime_services), "servicios", "COUNT(runtime service adapters)", "dashboard.runtime_execution", "corrida actual", len(runtime_services)),
        _metric("security_findings", "Hallazgos de seguridad de código", len(security_findings), "hallazgos", "COUNT(source security findings)", "security.scanner.SecurityScanner", "corrida actual", source_files),
        _metric("dependencies", "Dependencias inventariadas", len(dependencies), "dependencias", "COUNT(dependency inventory)", "security.scanner.SecurityScanner", "corrida actual", len(dependencies)),
        _metric("quality_candidates", "Candidatos de calidad", len(quality_findings), "candidatos", "COUNT(quality findings)", "analysis.quality.QualityAnalyzer", "corrida actual", source_files),
        _metric("usability_candidates", "Candidatos de usabilidad", len(usability_findings), "candidatos", "COUNT(usability findings)", "analysis.quality.QualityAnalyzer", "corrida actual", source_files),
        _metric("improvement_proposals", "Mejoras propuestas", len(improvements), "propuestas", "COUNT(evidence-backed proposals)", "analysis.quality.QualityAnalyzer", "corrida actual", len(quality_findings)),
        _metric("skills", "Capacidades de VERA", inventory["summary"]["unique_skill_names"], "skills", "COUNT(unique skill names)", "capabilities/inventory.json", "inventario de máquina", inventory["summary"]["unique_skill_names"]),
        _metric("agents", "Agentes de VERA", inventory["summary"]["project_agent_roles"], "roles", "COUNT(project agent roles)", "capabilities/inventory.json", "inventario de máquina", inventory["summary"]["project_agent_roles"]),
        _metric("analysis_duration", "Duración del análisis", duration_ms, "ms", "finished_at - started_at", "dashboard/deep_analysis.py", "corrida actual", None),
    ]

    source_label = str(project_root)
    limitations = [
        "No se ejecutaron tests, lint, typecheck ni build: están detectados como candidatos y requieren autorización explícita.",
        "Los candidatos de código huérfano, deuda técnica y usabilidad son heurísticos y requieren revisión.",
        "No se consultó una base de advisories; no se asignan CVEs.",
            "No hay benchmark de workload configurado: la escalabilidad mostrada es estructural, no capacidad de producción.",
        "El sandbox actual usa process-copy y declara security_boundary=false porque Docker no está disponible.",
    ]
    evidence = [
        {"id": f"{analysis_id}-web-map", "kind": "program-map", "title": "Mapa de proyecto web", "source": "analysis.web_mapper.WebMapper", "location": source_label, "payload": web_map.to_dict()},
        {"id": f"{analysis_id}-quality", "kind": "quality", "title": "Calidad, deuda técnica y usabilidad", "source": "analysis.quality.QualityAnalyzer", "location": source_label, "payload": quality_report},
        {"id": f"{analysis_id}-security", "kind": "security", "title": "Escaneo de código fuente", "source": "security.scanner.SecurityScanner", "location": source_label, "payload": security_report.to_dict()},
    ]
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
            "configuration": {"read_only": True, "tests_executed": False, "network": False, "generated_excluded": True},
            "limitations": limitations,
        },
        "metrics": metrics,
        "home": {
            "headline": f"Diagnóstico de {project_name or project_root.name}",
            "subtitle": "Esto es lo que VERA pudo comprobar en esta corrida y lo que todavía requiere una verificación autorizada.",
            "facts": [
                f"Se analizaron {source_files} archivos de código fuente y se excluyeron {len(generated)} carpetas generadas.",
                f"Se detectaron {len(web_map.routes)} rutas, {len(web_map.api_endpoints)} endpoints y {tests_detected} archivos de test.",
                f"Se encontraron {len(quality_findings)} candidatos de calidad y {len(usability_findings)} de usabilidad.",
            ],
            "trend": "Sin tendencia histórica: esta es la primera corrida almacenada para este proyecto.",
        },
        "errors": [],
        "checks": checks,
        "benchmarks": [
            {
                **item,
                "workload": {"kind": "unknown", "declared": False, "name": None, "target": None},
                "measurement_quality": "pending",
                "warnings": [],
                "comparison": {"status": "not_available", "metrics": {}},
            }
            for item in benchmarks
        ],
        "benchmark_results": [],
        "runtime_services": runtime_services,
        "broken_functionality": [
            {"id": item["finding_id"], "title": item["title"], "flow": "Revisión estática pendiente de reproducción", "test": "No ejecutado", "status": item["status"], "source": f"{item['file']}:{item['line'] or '?'}"}
            for item in quality_findings if item["category"] == "functional"
        ],
        "bugs": [],
        "security": security_findings,
        "vulnerabilities": [
            {"id": f"DEP-{index:03d}", "dependency": item["name"], "advisory_status": "not_evaluated", "description": "Dependencia inventariada sin consulta de advisories.", "impact": "No se puede concluir si tiene CVE sin una fuente de advisories conectada.", "recommendation": "Conectar una fuente autorizada de advisories y volver a ejecutar.", "source": "security.scanner.SecurityScanner"}
            for index, item in enumerate(dependencies, start=1)
        ],
        "security_coverage": security_coverage,
        "quality": quality_findings,
        "usability": usability_findings,
        "scalability": {
            "static": {"source_files": source_files, "source_lines": int(web_map.facts["source_lines"]), "functions": int(web_map.facts["functions"]), "imports": int(web_map.facts["imports"]), "routes": len(web_map.routes), "api_endpoints": len(web_map.api_endpoints), "largest_source_files": _largest_files(project_root), **_graph_scalability(quality_report["graph"])},
            "benchmark": {"status": "detected_not_executed" if benchmarks else "not_configured", "measurement_quality": "pending" if benchmarks else "not_evaluated", "results": [], "observed_ratio_largest_to_smallest": None, "command": benchmarks[0].get("name") if benchmarks else None, "workload": {"kind": "unknown", "declared": False}, "warnings": [], "comparison": {"status": "not_available", "metrics": {}}, "interpretation": "Benchmark detectado; requiere autorización para ejecutarse en copia aislada." if benchmarks else "No hay benchmark configurado para este proyecto."},
            "interpretation": "Mediciones estructurales del código; no representan capacidad productiva.",
        },
        "improvements": improvements,
        "skills": _skills_with_details(inventory),
        "agents": _agents_with_details(inventory),
        "evidence": evidence,
        "meta": {"analysis_id": analysis_id, "project_id": project_id, "stack": stack, "generated_at": finished_at, "analysis_scope": ["source inventory", "resolved program graph", "routes and API map", "security source scan", "quality heuristics", "usability heuristics"], "facts_vs_inferences": "Los hechos tienen fuente; los candidatos heurísticos se muestran como candidatos y no como bugs confirmados."},
        "program_graph": quality_report["graph"],
    }
    ai_result = run_pipeline(snapshot, project_root, progress=progress)
    ai = ai_result.to_dict()
    snapshot["ai"] = ai
    snapshot["improvements"].extend(ai_result.proposals)
    if ai["mode"] == "static":
        snapshot["run"]["limitations"].append("La IA explicativa está apagada por configuración; las mejoras de esta corrida son deterministas.")
    elif ai["mode"] == "llm-degraded":
        snapshot["run"]["limitations"].append("La IA explicativa falló o quedó limitada; se conservaron los hallazgos y mejoras deterministas.")
    snapshot["evidence"].append({"id": f"{analysis_id}-ai", "kind": "ai-summary", "title": "Interpretación IA opcional", "source": "llm.pipeline", "location": "backend configuration", "payload": ai})
    snapshot["meta"]["analysis_scope"].append("evidence-based AI interpretation")
    for metric in snapshot["metrics"]:
        if metric.get("id") == "improvement_proposals":
            metric.update({"value": len(snapshot["improvements"]), "source": "analysis.quality.QualityAnalyzer + llm.pipeline" if ai["mode"] == "llm" else "analysis.quality.QualityAnalyzer", "denominator": len(snapshot["quality"])})
        if metric.get("id") == "analysis_duration":
            metric["value"] = max(0, round((time.perf_counter() - started) * 1000))
    snapshot["run"]["finished_at"] = _timestamp()
    snapshot["run"]["duration_ms"] = max(0, round((time.perf_counter() - started) * 1000))
    snapshot["meta"]["generated_at"] = snapshot["run"]["finished_at"]
    _report_progress(progress, "Completado", "Snapshot guardado; el dashboard ya puede mostrar los resultados", total_steps, total_steps)
    return snapshot


def _report_progress(progress: Callable[[str, str, int, int], None] | None, phase: str, message: str, current: int, total: int) -> None:
    if progress is not None:
        progress(phase, message, current, total)


def _generated_directories(root: Path) -> list[str]:
    names = {".next", ".turbo", ".cache", ".parcel-cache", ".vite", "coverage", "dist", "build", "out", "storybook-static", "node_modules", ".venv", "venv", "env", ".tmp", "reducto-out"}
    found: list[str] = []
    for current, directories, _ in os.walk(root, followlinks=False):
        kept = []
        for name in directories:
            if name in names:
                found.append((Path(current) / name).relative_to(root).as_posix())
            else:
                kept.append(name)
        directories[:] = kept
    return sorted(found)


def _largest_files(root: Path) -> list[dict[str, Any]]:
    candidates = []
    for current, directories, names in os.walk(root, followlinks=False):
        directories[:] = [name for name in directories if name not in {".git", ".next", "node_modules", ".venv", "venv", "env", ".tmp", "reducto-out", "dist", "build", "coverage"}]
        for name in names:
            path = Path(current) / name
            if path.suffix.lower() not in {".js", ".jsx", ".ts", ".tsx", ".py", ".css", ".scss"}:
                continue
            try:
                candidates.append({"file": path.relative_to(root).as_posix(), "bytes": path.stat().st_size})
            except OSError:
                continue
    return sorted(candidates, key=lambda item: item["bytes"], reverse=True)[:10]


def _graph_scalability(graph: dict[str, Any]) -> dict[str, Any]:
    references = graph.get("references", {})
    referenced_by = graph.get("referenced_by", {})
    fan_out = sorted(({"file": file, "count": len(targets)} for file, targets in references.items()), key=lambda item: item["count"], reverse=True)
    fan_in = sorted(({"file": file, "count": len(sources)} for file, sources in referenced_by.items()), key=lambda item: item["count"], reverse=True)
    return {
        "hotspots": fan_in[:10],
        "fan_in": fan_in[:10],
        "fan_out": fan_out[:10],
        "unresolved_imports": list(graph.get("unresolved", []))[:20],
        "graph_nodes": len(references),
    }


def _security_coverage(findings: list[dict[str, Any]], dependencies: list[dict[str, str]]) -> list[dict[str, Any]]:
    return [
        {"id": "source_patterns", "title": "Patrones de riesgo en código fuente", "status": "completed", "value": len(findings), "description": "Se revisaron archivos compatibles con el scanner local sin ejecutar el proyecto ni usar red."},
        {"id": "dependency_advisories", "title": "Advisories y CVE de dependencias", "status": "not_evaluated", "value": None, "description": f"Se inventariaron {len(dependencies)} dependencias, pero no se consultó una base de advisories."},
        {"id": "runtime_exposure", "title": "Exposición externa y runtime", "status": "not_evaluated", "value": None, "description": "No se probaron puertos, autenticación, autorización ni comportamiento de runtime."},
    ]


def _checks(stack: dict[str, Any], web_map) -> list[dict[str, Any]]:
    checks = []
    seen: set[str] = set()
    for item in [*stack.get("test_commands", []), *web_map.scripts]:
        check_id = str(item.get("id", f"script-{len(checks) + 1}"))
        if check_id in seen:
            continue
        seen.add(check_id)
        runtime = str(item.get("runtime") or ("node" if item.get("name") in {"test", "lint", "typecheck", "build", "check", "compile"} else "python"))
        script_name = str(item.get("label") or item.get("name") or "")
        if runtime == "node" and script_name in {"test", "lint", "typecheck", "build", "check", "compile"}:
            command = "npm test" if script_name == "test" else f"npm run {script_name}"
        elif runtime == "python" and script_name.startswith("pytest"):
            command = "pytest"
        else:
            continue
        checks.append({"id": check_id, "name": str(item.get("name") or script_name), "command": command, "cwd": str(item.get("cwd") or "."), "kind": str(item.get("kind") or ("test" if "test" in script_name else script_name)), "runtime": runtime, "status": "detected_not_executed", "reason": "Requiere autorización explícita y ejecución en sandbox."})
    return checks


def _skills_with_details(inventory: dict[str, Any]) -> list[dict[str, Any]]:
    items = []
    for index, name in enumerate(inventory.get("skills_observed_unique", []), start=1):
        description, when = _capability_text(name)
        items.append({"id": f"SKILL-{index:03d}", "name": name, "kind": "skill", "status": "available_not_executed", "description": description, "when_to_use": when, "usage": "Disponible en la maquina; no fue ejecutada en esta corrida.", "source": "capabilities/inventory.json"})
    return items


def _agents_with_details(inventory: dict[str, Any]) -> list[dict[str, Any]]:
    role_text = {"planner": ("Explora el grafo y propone planes.", "Cuando hay que convertir evidencia en una tarea o propuesta."), "executor": ("Ejecuta cambios aprobados y registra evidencia.", "Cuando existe un gate aprobado."), "reviewer": ("Revisa propuestas antes del gate humano.", "Cuando hay que detectar riesgos o inconsistencias antes de aprobar.")}
    items = []
    for index, item in enumerate(inventory.get("agents", []), start=1):
        name = item["name"]
        description, when = role_text.get(name, ("Rol registrado en GRAPH.", "Cuando la tarea coincida con sus permisos."))
        items.append({"id": f"AGENT-{index:03d}", "name": name, "kind": "agent-role", "version": item["version"], "description": description, "when_to_use": when, "permissions": item["permissions_observed"], "status": "registered", "source": item["source"]})
    return items


def _capability_text(name: str) -> tuple[str, str]:
    lower = name.lower()
    if "security" in lower or "vulner" in lower:
        return "Analiza riesgos, secretos o vulnerabilidades segun la capability instalada.", "Cuando el proyecto requiere una revision de seguridad especializada."
    if "react" in lower or "impeccable" in lower or "access" in lower or "seo" in lower:
        return "Revisa y mejora interfaces React, accesibilidad, estructura y experiencia de usuario.", "Cuando el hallazgo pertenece al frontend o al dashboard."
    if "graph" in lower or "template" in lower:
        return "Ayuda a mantener el contexto, los gates y la trazabilidad del sistema de agentes.", "Cuando la tarea necesita memoria persistente y aprobacion humana."
    if "jira" in lower or "plugin" in lower:
        return "Conecta capacidades externas o prepara integraciones, si estan autorizadas.", "Cuando hay que coordinar una accion externa con credenciales y gate."
    return "Capability instalada detectada por su manifest; su ejecucion depende del tipo de tarea.", "Cuando su descripcion y permisos coinciden con el hallazgo a investigar."
