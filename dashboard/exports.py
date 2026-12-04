"""Exportadores de una corrida de VERA en formatos portables."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from xml.etree.ElementTree import Element, SubElement, tostring


FORMATS = {"json", "xml", "md"}


def render_export(snapshot: dict[str, Any], output_format: str) -> tuple[bytes, str, str]:
    """Devuelve contenido, content-type y extensión para una corrida."""

    output_format = output_format.lower().lstrip(".")
    if output_format not in FORMATS:
        raise ValueError("Formato no soportado; elegí json, xml o md")
    if output_format == "json":
        content = json.dumps(_with_export_metadata(snapshot, output_format), ensure_ascii=False, indent=2).encode("utf-8")
        return content, "application/json; charset=utf-8", "json"
    if output_format == "xml":
        root = _xml_element("vera-analysis", _with_export_metadata(snapshot, output_format))
        content = b'<?xml version="1.0" encoding="UTF-8"?>\n' + tostring(root, encoding="utf-8")
        return content, "application/xml; charset=utf-8", "xml"
    return _markdown(snapshot).encode("utf-8"), "text/markdown; charset=utf-8", "md"


def _with_export_metadata(snapshot: dict[str, Any], output_format: str) -> dict[str, Any]:
    return {
        "export": {
            "format": output_format,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "purpose": "Informe de evidencia para revisión humana y planificación de mejoras.",
            "apply_mode": "manual_review",
            "warning": "Las mejoras propuestas no son parches ejecutables; deben revisarse, aprobarse y aplicarse en el proyecto correspondiente.",
        },
        "analysis": snapshot,
    }


def _xml_element(tag: str, value: Any) -> Element:
    element = Element(_xml_name(tag))
    if isinstance(value, dict):
        for key, child in value.items():
            element.append(_xml_element(str(key), child))
    elif isinstance(value, (list, tuple)):
        for child in value:
            element.append(_xml_element("item", child))
    elif value is None:
        element.text = ""
        element.set("status", "not_evaluated")
    elif isinstance(value, bool):
        element.text = str(value).lower()
    else:
        element.text = str(value)
    return element


def _xml_name(value: str) -> str:
    normalized = "".join(character if character.isalnum() or character in "_.-" else "_" for character in value)
    return normalized or "value"


def _markdown(snapshot: dict[str, Any]) -> str:
    run = snapshot.get("run", {})
    metrics = {str(item.get("id")): item for item in snapshot.get("metrics", [])}
    quality = snapshot.get("quality", [])
    usability = snapshot.get("usability", [])
    security = snapshot.get("security", [])
    improvements = snapshot.get("improvements", [])
    ai = snapshot.get("ai", {})
    checks = snapshot.get("checks", [])
    coverage = snapshot.get("security_coverage", [])
    scalability = snapshot.get("scalability", {}).get("static", {})
    benchmark = snapshot.get("scalability", {}).get("benchmark", {})
    benchmarks = snapshot.get("benchmarks", [])
    lines = [
        f"# Informe de análisis — {run.get('project_name', 'Proyecto local')}",
        "",
        "> Informe generado por VERA. Sirve para revisar evidencia y planificar cambios; no modifica ningún proyecto.",
        "",
        "## Identificación",
        "",
        f"- **Run:** `{run.get('run_id', 'sin id')}`",
        f"- **Proyecto:** `{run.get('project_name', 'sin nombre')}`",
        f"- **Ruta analizada:** `{run.get('source_root', 'no disponible')}`",
        f"- **Estado:** `{run.get('status', 'desconocido')}`",
        f"- **Generado:** `{snapshot.get('meta', {}).get('generated_at', 'sin fecha')}`",
        "",
        "## Resumen cuantificable",
        "",
        "| Indicador | Valor | Estado |",
        "|---|---:|---|",
    ]
    for metric_id in ("source_files", "confirmed_bugs", "security_findings", "quality_candidates", "usability_candidates", "improvement_proposals", "checks_detected"):
        metric = metrics.get(metric_id)
        if metric:
            value = "No evaluado" if metric.get("value") is None else str(metric.get("value"))
            lines.append(f"| {metric.get('label', metric_id)} | {value} {metric.get('unit', '')} | {metric.get('source', '')} |")
    lines += [
        "",
        "## Cobertura de seguridad",
        "",
        "| Área | Estado | Resultado |",
        "|---|---|---:|",
    ]
    for item in coverage:
        result = "No evaluado" if item.get("value") is None else str(item.get("value"))
        lines.append(f"| {item.get('title', item.get('id', 'Área'))} | {item.get('status', '')} | {result} |")
    lines += ["", "## Hallazgos de calidad y usabilidad", ""]
    lines.extend(_finding_lines([*quality, *usability]))
    lines += ["", "## Seguridad de código", ""]
    lines.extend(_finding_lines(security) if security else ["No se detectaron patrones de riesgo en el scanner local de código fuente."])
    lines += ["", "## Interpretación IA", "", f"- **Modo:** `{ai.get('mode', 'static')}`", f"- **Proveedor:** `{ai.get('provider', 'ninguno')}`", f"- **Propuestas IA:** **{ai.get('proposals', 0)}**", f"- **Archivos enviados:** **{len(ai.get('files_sent', []))}**", ""]
    if ai.get("files_sent"):
        lines.append("Archivos incluidos en el dossier: " + ", ".join(f"`{item}`" for item in ai["files_sent"]))
    if ai.get("warnings"):
        lines.append("Advertencias:")
        lines.extend(f"- {warning}" for warning in ai["warnings"])
    if not ai.get("files_sent") and not ai.get("warnings"):
        lines.append("La etapa IA no dejó información adicional en esta corrida.")
    lines += ["", "## Verificaciones disponibles", ""]
    if checks:
        for item in checks:
            lines.append(f"- **{item.get('name', item.get('id'))}** — `{item.get('status', 'sin estado')}`. {item.get('reason', 'Requiere confirmación antes de ejecutar.')}")
    else:
        lines.append("No se detectaron comandos compatibles con la allowlist de VERA.")
    lines += ["", "## Escalabilidad estructural", "", f"- Archivos fuente: **{scalability.get('source_files', 'No evaluado')}**", f"- Líneas fuente: **{scalability.get('source_lines', 'No evaluado')}**", f"- Funciones: **{scalability.get('functions', 'No evaluado')}**", f"- Rutas: **{scalability.get('routes', 'No evaluado')}**", "", "### Hotspots por fan-in", ""]
    hotspots = scalability.get("hotspots", [])
    lines.extend([f"- `{item.get('file')}` — {item.get('count')} referencias" for item in hotspots] or ["No hay hotspots calculados."])
    workload = benchmark.get("workload", {}) if isinstance(benchmark.get("workload"), dict) else {}
    comparison = benchmark.get("comparison", {}) if isinstance(benchmark.get("comparison"), dict) else {}
    lines += [
        "",
        "### Rendimiento ejecutado",
        "",
        f"- Estado: **{benchmark.get('status', 'not_configured')}**",
        f"- Calidad: **{benchmark.get('measurement_quality', 'no_evaluado')}**",
        f"- Workload: **{workload.get('kind', 'no declarado')}**",
        f"- Objetivo: **{workload.get('target', 'no declarado')}**",
        f"- Interpretación: {benchmark.get('interpretation', 'No hay benchmark configurado.')}",
    ]
    if benchmark.get("next_action"):
        lines.append(f"- Próximo paso verificable: {benchmark.get('next_action')}")
    if benchmark.get("command"):
        lines.append(f"- Comando: `{ ' '.join(str(item) for item in benchmark['command']) }`")
    if benchmark.get("duration_ms") is not None:
        lines.append(f"- Duración: **{benchmark.get('duration_ms')} ms**")
    if benchmark.get("throughput") is not None:
        lines.append(f"- Throughput: **{benchmark.get('throughput')}**")
    if benchmark.get("errors") is not None:
        lines.append(f"- Errores: **{benchmark.get('errors')}**")
    for key in ("p50_ms", "p95_ms", "p99_ms"):
        if benchmark.get(key) is not None:
            lines.append(f"- {key}: **{benchmark.get(key)} ms**")
    if benchmark.get("warnings"):
        lines.append("- Advertencias:")
        lines.extend(f"  - {warning}" for warning in benchmark["warnings"])
    if comparison.get("status") == "comparable":
        lines.append("- Comparación: **compatible con la corrida anterior**")
        for key, item in comparison.get("metrics", {}).items():
            lines.append(f"  - {key}: {item.get('baseline')} → {item.get('current')} ({item.get('variation_percent', 'n/d')}%)")
    elif comparison.get("status") == "not_comparable":
        lines.append(f"- Comparación: **no comparable** — {comparison.get('reason', 'contrato incompatible')}")
    if benchmarks:
        lines += ["", "Benchmarks detectados:"]
        lines.extend(f"- `{item.get('name', item.get('id'))}` — `{item.get('status', 'sin estado')}`" for item in benchmarks)
    lines += ["", "## Mejoras propuestas", "", "> Estas propuestas son insumos para una tarea posterior. No se deben ejecutar como script ni copiar sin revisar el contexto del proyecto.", ""]
    if improvements:
        for item in improvements:
            lines += [f"### {item.get('improvement_id', 'MEJORA')} — {item.get('title', 'Mejora')}", "", f"- **Archivo:** `{item.get('source_file', 'sin archivo')}:{item.get('source_line', '?')}`", f"- **Prioridad:** `{item.get('priority', 'sin prioridad')}`", f"- **Qué detectó VERA:** {item.get('description', '')}", f"- **Impacto:** {item.get('impact', '')}", f"- **Beneficio esperado:** {item.get('expected_benefit', '')}", f"- **Verificación:** {'; '.join(str(value) for value in item.get('verification', []))}", ""]
    else:
        lines.append("No hay mejoras propuestas en esta corrida.")
    lines += ["## Limitaciones", "", *[f"- {item}" for item in run.get("limitations", [])], ""]
    return "\n".join(lines) + "\n"


def _finding_lines(items: list[dict[str, Any]]) -> list[str]:
    if not items:
        return ["No hay hallazgos en esta categoría."]
    lines = []
    for item in items:
        location = f"{item.get('file', item.get('source', 'sin origen'))}:{item.get('line', '?')}"
        lines.append(f"- **{item.get('title', item.get('category', 'Hallazgo'))}** — `{location}` — `{item.get('status', 'sin estado')}`. {item.get('description', item.get('recommendation', ''))}")
    return lines
