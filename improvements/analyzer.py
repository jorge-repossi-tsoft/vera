"""Generación de propuestas de mejora con evidencia estática y benchmarks."""

from __future__ import annotations

import ast
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

from analysis.mapper import ProgramMapper
from analysis.reproducer import KNOWN_BUGS

from .benchmark import BenchmarkRunner


@dataclass(frozen=True)
class ImprovementProposal:
    improvement_id: str
    title: str
    category: str
    priority: str
    status: str
    evidence: tuple[str, ...]
    expected_benefit: str
    risk: str
    effort: str
    verification: tuple[str, ...]


@dataclass(frozen=True)
class ImprovementReport:
    root: str
    static_metrics: dict[str, object]
    benchmarks: dict[str, object]
    proposals: tuple[ImprovementProposal, ...]
    facts: tuple[str, ...]
    inferences: tuple[str, ...]
    unverified: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "root": self.root,
            "static_metrics": self.static_metrics,
            "benchmarks": self.benchmarks,
            "proposals": [asdict(proposal) for proposal in self.proposals],
            "facts": list(self.facts),
            "inferences": list(self.inferences),
            "unverified": list(self.unverified),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2, sort_keys=True)


class ImprovementAnalyzer:
    def __init__(self, benchmark_runner: BenchmarkRunner | None = None) -> None:
        self.benchmark_runner = benchmark_runner or BenchmarkRunner()

    def analyze(self, root: Path) -> ImprovementReport:
        root = root.resolve(strict=True)
        program_map = ProgramMapper().map(root)
        static_metrics = _static_metrics(root, program_map)
        benchmarks = self.benchmark_runner.growth_summary()
        proposals = _proposals(program_map, static_metrics, benchmarks)
        return ImprovementReport(
            root=str(root),
            static_metrics=static_metrics,
            benchmarks=benchmarks,
            proposals=tuple(proposals),
            facts=(
                f"Se midieron {static_metrics['python_files']} archivos Python y {static_metrics['non_empty_lines']} líneas no vacías.",
                f"Se generaron {len(proposals)} propuestas separadas por categoría.",
            ),
            inferences=(
                "La tendencia de crecimiento observada se refiere solo a calculate_total y no representa capacidad de producción.",
                "El esfuerzo y beneficio son estimaciones hasta medir un workload real.",
            ),
            unverified=(
                "No se midió carga concurrente ni persistencia.",
                "No se comparó contra una versión corregida del piloto.",
            ),
        )


def _static_metrics(root: Path, program_map: object) -> dict[str, object]:
    files = sorted(root.rglob("*.py"))
    files = [
        path
        for path in files
        if not any(part in {".venv", ".pytest_cache", "__pycache__", "node_modules"} for part in path.parts)
    ]
    non_empty = 0
    branch_nodes = 0
    imports = 0
    for path in files:
        source = path.read_text(encoding="utf-8")
        non_empty += sum(bool(line.strip()) for line in source.splitlines())
        tree = ast.parse(source, filename=str(path))
        branch_nodes += sum(
            isinstance(node, (ast.If, ast.For, ast.While, ast.Try, ast.IfExp))
            for node in ast.walk(tree)
        )
        imports += sum(isinstance(node, (ast.Import, ast.ImportFrom)) for node in ast.walk(tree))
    return {
        "python_files": len(files),
        "non_empty_lines": non_empty,
        "branch_nodes": branch_nodes,
        "import_statements": imports,
        "mapper_symbols": program_map.facts["symbols"],
    }


def _proposals(program_map: object, static_metrics: dict[str, object], benchmarks: dict[str, object]) -> list[ImprovementProposal]:
    proposals: list[ImprovementProposal] = []
    bug_proposals = (
        (
            "IMP-001",
            "Aplicar el descuento como porcentaje real",
            "functional",
            "medium",
            "BUG-001 y calculate_total reproducido por el test conocido.",
            "Eliminar el cálculo incorrecto del total.",
            "medium",
            "small",
            ("pytest tests/test_known_bugs.py -k BUG-001 --runxfail", "pytest tests/test_smoke.py"),
        ),
        (
            "IMP-002",
            "Rechazar cantidades cero en la entrada",
            "data-integrity",
            "medium",
            "BUG-002 y validate_quantity aceptan un valor fuera del contrato.",
            "Evitar líneas de pedido inválidas.",
            "low",
            "small",
            ("pytest tests/test_known_bugs.py -k BUG-002 --runxfail", "pytest tests/test_smoke.py"),
        ),
        (
            "IMP-003",
            "Traducir KeyError a error de dominio",
            "reliability",
            "medium",
            "BUG-003 y Catalog.get_product exponen una excepción interna.",
            "Estabilizar el contrato del catálogo para consumidores.",
            "low",
            "small",
            ("pytest tests/test_known_bugs.py -k BUG-003 --runxfail", "pytest tests/test_smoke.py"),
        ),
    )
    for item in bug_proposals:
        proposal_id, title, category, priority, evidence, benefit, risk, effort, verification = item
        proposals.append(
            ImprovementProposal(
                improvement_id=proposal_id,
                title=title,
                category=category,
                priority=priority,
                status="proposed",
                evidence=(evidence,),
                expected_benefit=benefit,
                risk=risk,
                effort=effort,
                verification=verification,
            )
        )
    proposals.append(
        ImprovementProposal(
            improvement_id="IMP-004",
            title="Medir calculate_total antes de optimizar",
            category="scalability",
            priority="low",
            status="proposed",
            evidence=(
                f"Benchmark determinístico con tamaños 1, 10 y 100; ratio observado: {benchmarks['observed_ratio_largest_to_smallest']}.",
                f"Complejidad estática: {static_metrics['non_empty_lines']} líneas no vacías y {static_metrics['branch_nodes']} ramas.",
            ),
            expected_benefit="Crear una línea base para comparar cambios futuros.",
            risk="low",
            effort="small",
            verification=("Repetir benchmark en el mismo entorno y conservar muestras.",),
        )
    )
    return proposals
