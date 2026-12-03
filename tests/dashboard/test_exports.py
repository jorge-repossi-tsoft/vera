import json

from dashboard.exports import render_export


def _snapshot() -> dict:
    return {
        "run": {"run_id": "analysis-test", "project_name": "Fixture", "source_root": "C:/fixture", "status": "completed", "limitations": ["No se ejecutó runtime"]},
        "metrics": [{"id": "source_files", "label": "Archivos fuente", "value": 2, "unit": "archivos", "source": "fixture"}],
        "quality": [{"title": "Archivo grande", "file": "src/app.ts", "line": 4, "status": "candidate", "description": "Revisar", "category": "maintainability"}],
        "usability": [],
        "security": [],
        "security_coverage": [{"title": "Runtime", "status": "not_evaluated", "value": None}],
        "checks": [],
        "improvements": [{"improvement_id": "IMP-001", "title": "Separar responsabilidades", "source_file": "src/app.ts", "source_line": 4, "priority": "medium", "description": "Revisar", "impact": "Mantenibilidad", "expected_benefit": "Menor acoplamiento", "verification": ["Correr tests"]}],
        "scalability": {"static": {"source_files": 2, "hotspots": []}},
        "meta": {"generated_at": "2026-12-02T00:00:00Z"},
    }


def test_exports_are_downloadable_and_keep_improvements_actionable() -> None:
    snapshot = _snapshot()

    json_body, json_type, json_ext = render_export(snapshot, "json")
    xml_body, xml_type, xml_ext = render_export(snapshot, "xml")
    md_body, md_type, md_ext = render_export(snapshot, "md")

    parsed = json.loads(json_body)
    assert parsed["export"]["apply_mode"] == "manual_review"
    assert parsed["analysis"]["improvements"][0]["source_file"] == "src/app.ts"
    assert json_type.startswith("application/json") and json_ext == "json"
    assert xml_body.startswith(b"<?xml") and xml_type.startswith("application/xml") and xml_ext == "xml"
    assert b"Mejoras propuestas" in md_body
    assert b"No se deben ejecutar como script" in md_body
    assert md_type.startswith("text/markdown") and md_ext == "md"
