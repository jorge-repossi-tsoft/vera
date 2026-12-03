"""Ejecuta una lectura real de las fases anteriores y la persiste."""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "project-pilot"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PILOT / "src"))

from analysis.classifier import BugClassifier  # noqa: E402
from analysis.mapper import ProgramMapper  # noqa: E402
from analysis.reproducer import BugReproducer  # noqa: E402
from capabilities.inventory import CapabilityInventory  # noqa: E402
from improvements.analyzer import ImprovementAnalyzer  # noqa: E402
from security.scanner import SecurityScanner  # noqa: E402

from .store import MetricStore  # noqa: E402


def build_snapshot() -> dict[str, Any]:
    started = time.perf_counter()
    started_at = _timestamp()
    analysis_id = f"analysis-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"

    program_map = ProgramMapper().map(PILOT)
    reproduction_report = BugReproducer().reproduce(PILOT)
    classification_report = BugClassifier().classify(
        program_map, reproduction_report.reproductions
    )
    security_report = SecurityScanner().scan(PILOT)
    improvement_report = ImprovementAnalyzer().analyze(PILOT)
    capability_inventory = _load_capability_inventory()
    finished_at = _timestamp()

    bugs = [
        {
            "id": item.bug_id,
            "title": _bug_title(item.bug_id),
            "category": item.primary_category,
            "labels": list(item.labels),
            "severity": item.severity,
            "confidence": item.confidence,
            "status": item.status,
            "file": item.file,
            "line": item.line,
            "evidence": item.evidence,
            "rationale": item.rationale,
        }
        for item in classification_report.classifications
    ]
    security = [_asdict(item) for item in security_report.findings]
    improvements = [_asdict(item) for item in improvement_report.proposals]
    dependencies = list(security_report.dependency_inventory)
    benchmark = improvement_report.benchmarks
    static = improvement_report.static_metrics
    duration_ms = max(0, round((time.perf_counter() - started) * 1000))

    metrics = [
        _metric("analysis_runs", "Análisis realizados", 1, "corrida", "COUNT(runs)", "dashboard/build_snapshot.py", "corrida actual", 1),
        _metric("python_files", "Archivos Python analizados", program_map.facts["python_files_analyzed"], "archivos", "COUNT(archivos Python analizados)", "analysis.mapper.ProgramMapper", "corrida actual", program_map.facts["python_files_analyzed"]),
        _metric("confirmed_bugs", "Bugs confirmados", len([b for b in bugs if b["status"] == "confirmed"]), "bugs", "COUNT(status=confirmed)", "analysis.classifier.BugClassifier", "corrida actual", len(bugs)),
        _metric("reproduction_rate", "Tasa de reproducción", _percentage(sum(r.reproduced for r in reproduction_report.reproductions), len(reproduction_report.reproductions)), "%", "reproduced / attempted * 100", "analysis.reproducer.BugReproducer", "corrida actual", len(reproduction_report.reproductions)),
        _metric("security_findings", "Hallazgos de seguridad", len(security), "hallazgos", "COUNT(security findings)", "security.scanner.SecurityScanner", "corrida actual", len(security_report.scanned_files)),
        _metric("dependencies", "Dependencias inventariadas", len(dependencies), "dependencias", "COUNT(dependency inventory)", "security.scanner.SecurityScanner", "corrida actual", len(dependencies)),
        _metric("improvement_proposals", "Propuestas de mejora", len(improvements), "propuestas", "COUNT(proposals)", "improvements.analyzer.ImprovementAnalyzer", "corrida actual", len(improvements)),
        _metric("skills", "Skills observadas", capability_inventory["summary"]["unique_skill_names"], "skills", "COUNT(unique skill names)", "capabilities/inventory.json", "inventario 2026-12-01", capability_inventory["summary"]["unique_skill_names"]),
        _metric("agents", "Roles de agentes", capability_inventory["summary"]["project_agent_roles"], "roles", "COUNT(project agent roles)", "capabilities/inventory.json", "inventario 2026-12-01", capability_inventory["summary"]["project_agent_roles"]),
        _metric("analysis_duration", "Duración del análisis", duration_ms, "ms", "finished_at - started_at", "dashboard/build_snapshot.py", "corrida actual", None),
    ]

    evidence = _evidence_items(
        analysis_id, program_map, reproduction_report, security_report, improvement_report
    )
    snapshot = {
        "run": {
            "run_id": analysis_id,
            "started_at": started_at,
            "finished_at": finished_at,
            "status": "completed",
            "source_root": str(PILOT),
            "duration_ms": duration_ms,
            "limitations": [
                *reproduction_report.limitations,
                *security_report.limitations,
                *improvement_report.unverified,
                "El inventario de capabilities se leyó del artefacto de la Fase 6; no se ejecutaron skills ni agentes.",
            ],
        },
        "metrics": metrics,
        "home": {
            "headline": "Estado observable del piloto",
            "subtitle": "Una lectura reproducible de evidencia, riesgo y capacidad de mejora.",
            "facts": [
                f"{len(bugs)} bugs conocidos fueron reproducidos y clasificados.",
                f"{len(security)} hallazgos heurísticos de seguridad en {len(security_report.scanned_files)} archivos.",
                f"{len(improvements)} propuestas separan beneficio, riesgo, esfuerzo y verificación.",
            ],
            "trend": "Sin tendencia histórica: existe una sola corrida almacenada.",
        },
        "errors": [
            {
                "id": bug["id"],
                "title": bug["title"],
                "status": bug["status"],
                "severity": bug["severity"],
                "frequency": "1 reproducción confirmada",
                "source": bug["file"],
                "location": f"{bug['file']}:{bug['line'] or '?'}",
            }
            for bug in bugs
        ],
        "broken_functionality": [
            {
                "id": bug["id"],
                "title": bug["title"],
                "flow": _flow_for_bug(bug["id"]),
                "test": _test_for_bug(bug["id"]),
                "status": bug["status"],
                "source": f"{bug['file']}:{bug['line'] or '?'}",
            }
            for bug in bugs
        ],
        "bugs": bugs,
        "security": security,
        "vulnerabilities": [
            {
                "id": f"DEP-{index:03d}",
                "dependency": dependency["name"],
                "advisory_status": dependency["advisory_status"],
                "impact": "Sin evaluación CVE: no hay base de advisories conectada.",
                "source": "security.scanner.SecurityScanner",
            }
            for index, dependency in enumerate(dependencies, start=1)
        ],
        "scalability": {
            "static": static,
            "benchmark": benchmark,
            "interpretation": "Medición local del piloto; no representa capacidad de producción ni carga concurrente.",
        },
        "improvements": improvements,
        "skills": _skills(capability_inventory),
        "agents": _agents(capability_inventory),
        "evidence": evidence,
        "meta": {
            "analysis_id": analysis_id,
            "facts_vs_inferences": "Los campos de fuente y evidencia son observados; las interpretaciones se etiquetan explícitamente.",
            "generated_at": finished_at,
        },
    }
    return snapshot


def write_snapshot(snapshot: dict[str, Any]) -> Path:
    data_dir = ROOT / "dashboard" / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    json_path = data_dir / "dashboard.json"
    json_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
    MetricStore(data_dir / "metrics.sqlite3").save_snapshot(snapshot)
    return json_path


def main() -> None:
    snapshot = build_snapshot()
    path = write_snapshot(snapshot)
    print(json.dumps({"run_id": snapshot["run"]["run_id"], "path": str(path), "metrics": len(snapshot["metrics"])}, ensure_ascii=False))


def _load_capability_inventory() -> dict[str, Any]:
    return json.loads((ROOT / "capabilities" / "inventory.json").read_text(encoding="utf-8"))


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _percentage(numerator: int, denominator: int) -> float | None:
    return round((numerator / denominator) * 100, 2) if denominator else None


def _metric(metric_id: str, label: str, value: Any, unit: str, formula: str, source: str, period: str, denominator: Any) -> dict[str, Any]:
    return {"id": metric_id, "label": label, "value": value, "unit": unit, "formula": formula, "source": source, "period": period, "denominator": denominator}


def _asdict(value: Any) -> dict[str, Any]:
    if hasattr(value, "to_dict"):
        return value.to_dict()
    from dataclasses import asdict
    return asdict(value)


def _bug_title(bug_id: str) -> str:
    return {"BUG-001": "El descuento no se aplica como porcentaje", "BUG-002": "La cantidad cero atraviesa la validación", "BUG-003": "El catálogo expone KeyError interno"}.get(bug_id, bug_id)


def _flow_for_bug(bug_id: str) -> str:
    return {"BUG-001": "Crear pedido y calcular total", "BUG-002": "Validar línea de pedido", "BUG-003": "Consultar SKU inexistente"}.get(bug_id, "Flujo no documentado")


def _test_for_bug(bug_id: str) -> str:
    return {"BUG-001": "test_bug_001_applies_discount_as_percentage", "BUG-002": "test_bug_002_rejects_zero_quantity", "BUG-003": "test_bug_003_uses_domain_error_for_missing_product"}.get(bug_id, "Sin test asociado")


def _evidence_items(analysis_id: str, program_map: Any, reproduction: Any, security: Any, improvements: Any) -> list[dict[str, Any]]:
    return [
        {"id": f"{analysis_id}-map", "kind": "program-map", "title": "Mapa AST del programa", "source": "analysis.mapper.ProgramMapper", "location": "project-pilot/", "payload": program_map.to_dict()},
        {"id": f"{analysis_id}-reproduction", "kind": "reproduction", "title": "Reproducción de bugs conocidos", "source": "analysis.reproducer.BugReproducer", "location": "project-pilot/tests/test_known_bugs.py", "payload": reproduction.to_dict()},
        {"id": f"{analysis_id}-security", "kind": "security", "title": "Escaneo local de seguridad", "source": "security.scanner.SecurityScanner", "location": "project-pilot/", "payload": security.to_dict()},
        {"id": f"{analysis_id}-improvements", "kind": "improvements", "title": "Propuestas y benchmarks", "source": "improvements.analyzer.ImprovementAnalyzer", "location": "project-pilot/", "payload": improvements.to_dict()},
    ]


def _skills(inventory: dict[str, Any]) -> list[dict[str, Any]]:
    observed = inventory.get("skills_observed_unique", [])
    return [{"id": f"SKILL-{index:03d}", "name": name, "status": "observed", "source": "capabilities/inventory.json", "usage": "No ejecutada en Fase 6"} for index, name in enumerate(observed, start=1)]


def _agents(inventory: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"id": f"AGENT-{index:03d}", "name": item["name"], "version": item["version"], "permissions": item["permissions_observed"], "source": item["source"], "status": "registered"} for index, item in enumerate(inventory.get("agents", []), start=1)]


if __name__ == "__main__":
    main()

