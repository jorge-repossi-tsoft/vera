"""Hallazgos heurísticos de calidad, deuda técnica y usabilidad."""

from __future__ import annotations

import ast
import os
import re
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from .web_graph import build_web_graph
from .web_mapper import IGNORED_DIRECTORIES, WebMap
from .refactor_advisor import build_large_file_refactor_advisor


@dataclass(frozen=True)
class QualityFinding:
    finding_id: str
    category: str
    severity: str
    confidence: str
    status: str
    title: str
    file: str
    line: int | None
    evidence: str
    recommendation: str
    description: str = ""
    impact: str = ""
    verification: tuple[str, ...] = ()
    related_files: tuple[str, ...] = ()
    refactor_advisor: dict[str, Any] | None = None


class QualityAnalyzer:
    def analyze(self, root: Path, web_map: WebMap, stack: str | dict[str, Any] | None = None) -> dict[str, Any]:
        graph = build_web_graph(root, web_map)
        findings: list[QualityFinding] = []
        findings.extend(_todo_findings(root))
        findings.extend(_large_file_findings(root, web_map, stack))
        findings.extend(_accessibility_findings(root, web_map))
        findings.extend(_orphan_candidates(graph))
        # Convert immutable findings to the JSON read model with stable IDs.
        normalized = []
        for index, item in enumerate(findings, start=1):
            data = asdict(item)
            advisor = data.pop("refactor_advisor", None)
            data["finding_id"] = f"QLT-{index:04d}"
            data["description"] = _description(item)
            data["impact"] = _impact(item)
            data["verification"] = list(data["verification"] or _verification(item))
            if advisor:
                data["refactor_advisor"] = advisor
            normalized.append(data)
        improvements = [_improvement(item, index) for index, item in enumerate(normalized, start=1)]
        usability = [item for item in normalized if item["category"] == "usability"]
        quality = [item for item in normalized if item["category"] != "usability"]
        return {
            "findings": normalized,
            "quality": quality,
            "usability": usability,
            "improvements": improvements,
            "facts": {
                "quality_candidates": len(quality),
                "usability_candidates": len(usability),
                "improvement_candidates": len(improvements),
            },
            "graph": graph.to_dict(),
        }


def _todo_findings(root: Path) -> list[QualityFinding]:
    findings = []
    pattern = re.compile(r"\b(TODO|FIXME|HACK|XXX)\b", re.IGNORECASE)
    for path in _source_files(root):
        if path.suffix.lower() not in {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}:
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for line_number, line in enumerate(lines, start=1):
            if match := _comment_marker(pattern, line):
                relative = path.relative_to(root).as_posix()
                findings.append(QualityFinding("", "maintainability", "low", "medium", "candidate", "Marcador de deuda técnica", relative, line_number, line.strip()[:240], "Resolver, documentar o convertir el marcador en una tarea verificable."))
    return findings


def _large_file_findings(root: Path, web_map: WebMap, stack: str | dict[str, Any] | None = None) -> list[QualityFinding]:
    findings = []
    for item in web_map.files:
        if _is_analysis_scope(item.path) and item.lines >= 500:
            findings.append(QualityFinding("", "maintainability", "medium", "high", "candidate", "Archivo grande", item.path, 1, f"{item.lines} líneas de código fuente", "Separar responsabilidades y medir impacto antes de refactorizar."))
    return [
        replace(item, refactor_advisor=build_large_file_refactor_advisor(root, item.file, stack))
        if item.title == "Archivo grande"
        else item
        for item in findings
    ]


def _accessibility_findings(root: Path, web_map: WebMap) -> list[QualityFinding]:
    findings = []
    for item in web_map.files:
        if not _is_analysis_scope(item.path) or not item.path.endswith((".tsx", ".jsx", ".html")):
            continue
        path = root / item.path
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if re.search(r"<img\b", source, re.IGNORECASE) and not re.search(r"\balt\s*=", source):
            findings.append(QualityFinding("", "usability", "medium", "high", "candidate", "Imagen sin texto alternativo", item.path, _line(source, "<img"), "Se encontró <img> sin alt.", "Agregar alt descriptivo o alt vacío si la imagen es decorativa."))
        if re.search(r"<(input|textarea|select)\b", source, re.IGNORECASE) and not re.search(r"<(label|fieldset)\b|aria-label=", source, re.IGNORECASE):
            findings.append(QualityFinding("", "usability", "medium", "medium", "candidate", "Control sin label detectable", item.path, 1, "Hay controles de formulario sin label/fieldset/aria-label detectable.", "Asociar cada control con un label visible y un mensaje de error."))
    return findings


def _orphan_candidates(graph) -> list[QualityFinding]:
    findings = []
    for candidate in graph.orphan_candidates:
        status = str(candidate["status"])
        evidence = str(candidate["reason"])
        if candidate["unresolved_imports"]:
            evidence += " Imports internos no resueltos: " + ", ".join(candidate["unresolved_imports"])
        findings.append(QualityFinding("", "maintainability", "low", str(candidate["confidence"]), status, "Archivo posiblemente huérfano", str(candidate["file"]), int(candidate["line"]), evidence, "Confirmar entrypoint, registro dinámico o consumidor antes de eliminarlo."))
    return findings


def _source_files(root: Path):
    for current, directories, names in os.walk(root, followlinks=False):
        directories[:] = [name for name in directories if name not in IGNORED_DIRECTORIES]
        for name in names:
            path = Path(current) / name
            if _is_analysis_scope(path.relative_to(root).as_posix()):
                yield path


def _is_analysis_scope(relative: str) -> bool:
    parts = Path(relative).as_posix().split("/")
    if not parts:
        return False
    functional_directories = {"src", "app", "pages", "lib", "components", "hooks", "screens", "features", "server", "routes", "api"}
    if any(part in functional_directories for part in parts[:-1]):
        return True
    return parts[0] in {"main.ts", "main.tsx", "main.js", "main.jsx", "index.ts", "index.tsx", "index.js", "index.jsx"}


def _line(source: str, needle: str) -> int:
    for index, line in enumerate(source.splitlines(), start=1):
        if needle.lower() in line.lower():
            return index
    return 1


def _improvement(item: dict[str, Any], index: int) -> dict[str, Any]:
    change = _improvement_plan(item)
    plan = change
    result = {
        "improvement_id": f"IMP-Q-{index:04d}",
        "title": item["title"],
        "category": item["category"],
        "priority": item["severity"],
        "status": "proposed",
        "evidence": [f"{item['file']}:{item['line'] or '?'} — {item['evidence']}"],
        "expected_benefit": item["impact"],
        "change": change,
        "plan": plan,
        "recommendation": change,
        "risk": "low",
        "effort": "small",
        "verification": _improvement_verification(item),
        "description": item.get("description", ""),
        "impact": item.get("impact", ""),
        "source_file": item["file"],
        "source_line": item["line"],
    }
    if item.get("refactor_advisor"):
        advisor = item["refactor_advisor"]
        result["refactor_advisor"] = advisor
        result["candidate_files"] = advisor["candidate_files"]
        result["separation_criterion"] = advisor["separation_criterion"]
        result["example"] = advisor["example"]
        result["plan"] = advisor["plan"]
    return result


def _comment_marker(pattern: re.Pattern[str], line: str) -> re.Match[str] | None:
    """Only treat explicit comment lines as TODO debt, never arbitrary strings."""
    stripped = line.lstrip()
    if not stripped.startswith(("#", "//", "/*", "*")):
        return None
    return pattern.search(stripped)


def _improvement_plan(item: dict[str, Any]) -> str:
    if item["title"] == "Marcador de deuda técnica":
        return f"Resolver el marcador del comentario en {item['file']}:{item['line']}: convertirlo en código, documentarlo o abrir una tarea con responsable y criterio de cierre."
    if item["title"] == "Archivo grande":
        return f"Separar responsabilidades de {item['file']} en módulos cohesivos, manteniendo las interfaces públicas y agregando tests antes de mover lógica."
    if item["title"] == "Control sin label detectable":
        return f"Asociar un label visible o un aria-label al control en {item['file']} y verificar foco, teclado y mensaje de error."
    if item["title"] == "Imagen sin texto alternativo":
        return f"Agregar alt descriptivo en {item['file']} o alt vacío si la imagen es decorativa."
    if item["title"] == "Archivo posiblemente huérfano":
        return f"Confirmar consumidores estáticos y dinámicos de {item['file']} antes de eliminarlo; si no tiene uso, retirarlo junto con sus tests."
    return str(item["recommendation"])


def _improvement_verification(item: dict[str, Any]) -> list[str]:
    if item["title"] == "Marcador de deuda técnica":
        return ["Resolver o registrar el marcador con un criterio de cierre.", "Ejecutar los tests del módulo afectado.", "Repetir el análisis y confirmar que el comentario ya no representa trabajo pendiente sin dueño."]
    if item["title"] == "Archivo grande":
        return ["Ejecutar tests del módulo antes y después de separar responsabilidades.", "Ejecutar lint/typecheck/build del subproyecto.", "Comparar rutas y contratos públicos."]
    if item["category"] == "usability":
        return ["Revisar el componente en navegador y con teclado.", "Ejecutar tests del componente.", "Repetir el análisis después del cambio."]
    if item["title"] == "Archivo posiblemente huérfano":
        return ["Revisar imports y registros dinámicos.", "Ejecutar tests, lint y build autorizados.", "Eliminar solo si no quedan consumidores."]
    return ["Aplicar el cambio sugerido en el archivo señalado.", "Ejecutar los checks del subproyecto.", "Repetir el análisis y comparar la evidencia."]


def _description(item: QualityFinding) -> str:
    if item.title == "Archivo posiblemente huérfano":
        return "No se pudo demostrar una referencia entrante desde el grafo estático dentro de los roots funcionales."
    if item.title == "Control sin label detectable":
        return "Se detectó un control de formulario sin una etiqueta asociada que el análisis estático pueda reconocer."
    if item.title == "Imagen sin texto alternativo":
        return "La interfaz incluye una imagen sin atributo alt detectable."
    if item.title == "Marcador de deuda técnica":
        return "El archivo contiene un marcador que indica trabajo pendiente o una decisión postergada."
    if item.title == "Archivo grande":
        return "El archivo supera el umbral estático de tamaño y puede concentrar demasiadas responsabilidades."
    return "Hallazgo estático que requiere revisión con el contexto del proyecto."


def _impact(item: QualityFinding) -> str:
    if item.category == "usability":
        return "Puede afectar accesibilidad, navegación con teclado o comprensión de la interfaz."
    if item.title == "Archivo posiblemente huérfano":
        return "Eliminarlo sin confirmar el flujo podría romper una ruta, un registro dinámico o una entrada del producto."
    return "Puede aumentar deuda técnica o dificultar cambios futuros; no es un bug confirmado."


def _verification(item: QualityFinding) -> list[str]:
    if item.title == "Archivo posiblemente huérfano":
        return ["Revisar el grafo de imports y registros dinámicos.", "Ejecutar tests, lint y build autorizados."]
    if item.category == "usability":
        return ["Revisar el componente en navegador y con teclado.", "Repetir el análisis después de corregirlo."]
    return ["Revisar el archivo y repetir la corrida después del cambio."]
