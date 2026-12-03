from __future__ import annotations

from pathlib import Path

from llm.pipeline import run_pipeline
from llm.provider import SimulatedProvider


def _snapshot() -> dict:
    return {
        "meta": {"stack": {"primary": "python"}},
        "metrics": [{"id": "source_files", "value": 1}],
        "quality": [{"file": "app.py", "line": 4, "title": "Archivo grande"}],
        "usability": [],
        "security": [],
        "improvements": [],
        "scalability": {"static": {"source_files": 1}},
        "checks": [],
        "runtime_services": [],
    }


def test_disabled_ai_never_calls_provider(tmp_path: Path, monkeypatch):
    (tmp_path / "app.py").write_text("def run():\n    return 1\n", encoding="utf-8")
    monkeypatch.delenv("VERA_LLM_ENABLED", raising=False)
    provider = SimulatedProvider()

    result = run_pipeline(_snapshot(), tmp_path, provider=provider)

    assert result.mode == "static"
    assert result.proposals == []
    assert provider.calls == []
    assert result.files_sent == []
    assert "apagada" in result.warnings[0]


def test_enabled_ai_returns_evidence_backed_proposal_and_review(tmp_path: Path, monkeypatch):
    (tmp_path / "app.py").write_text("def run():\n    return 1\n", encoding="utf-8")
    monkeypatch.setenv("VERA_LLM_ENABLED", "true")
    provider = SimulatedProvider(responses=[
        {"json": {"proposals": [{
            "name": "separar-run",
            "purpose": "Separar una responsabilidad del modulo.",
            "scope": ["app.py"],
            "evidence": ["app.py:1"],
            "change": "Extraer la responsabilidad a una funcion dedicada.",
            "plan": ["Agregar test", "Extraer funcion"],
            "category": "architecture",
            "impact": "Facilita cambios futuros.",
            "effort": "small",
            "confidence": 0.8,
            "risk": "low",
            "verification": ["Ejecutar pytest"],
        }]}, "usage": {"output_tokens": 20}},
        {"json": {"reviews": [{"name": "separar-run", "verdict": "accept", "confidence": 0.7, "reason": "La evidencia coincide."}]}, "usage": {"output_tokens": 10}},
    ])

    result = run_pipeline(_snapshot(), tmp_path, provider=provider)

    assert result.mode == "llm"
    assert result.files_sent == ["app.py"]
    assert result.proposals[0]["source"] == "llm"
    assert result.proposals[0]["source_file"] == "app.py"
    assert result.proposals[0]["review"]["verdict"] == "accept"
    assert len(provider.calls) == 2


def test_invalid_scope_is_dropped_and_secret_is_not_in_dossier(tmp_path: Path, monkeypatch):
    (tmp_path / "app.py").write_text("API_KEY = 'super-secret-value'\n", encoding="utf-8")
    monkeypatch.setenv("VERA_LLM_ENABLED", "true")
    provider = SimulatedProvider(responses=[
        {"json": {"proposals": [{"name": "inventada", "scope": ["missing.py"], "evidence": ["missing.py:1"]}]}, "usage": {}},
    ])

    result = run_pipeline(_snapshot(), tmp_path, provider=provider)

    assert result.mode == "llm"
    assert result.proposals == []
    assert result.dropped == 1
    assert "super-secret-value" not in provider.calls[0]["user"]


def test_provider_error_degrades_without_losing_static_analysis(tmp_path: Path, monkeypatch):
    (tmp_path / "app.py").write_text("print('ok')\n", encoding="utf-8")
    monkeypatch.setenv("VERA_LLM_ENABLED", "true")
    provider = SimulatedProvider(fail_with=RuntimeError("proveedor caido"))

    result = run_pipeline(_snapshot(), tmp_path, provider=provider)

    assert result.mode == "llm-degraded"
    assert result.proposals == []
    assert "proveedor caido" in result.warnings[0]


def test_string_evidence_and_line_in_scope_are_normalized(tmp_path: Path, monkeypatch):
    (tmp_path / "app.py").write_text("def run():\n    return 1\n", encoding="utf-8")
    monkeypatch.setenv("VERA_LLM_ENABLED", "true")
    provider = SimulatedProvider(responses=[
        {"json": {"proposals": [{
            "name": "revisar-run",
            "scope": ["app.py:1"],
            "evidence": "La funcion se encuentra en app.py:1 y debe revisarse.",
            "change": "Separar la responsabilidad.",
            "confidence": "high",
            "verification": "Ejecutar tests",
        }]}, "usage": {}},
        {"json": {"reviews": []}, "usage": {}},
    ])

    result = run_pipeline(_snapshot(), tmp_path, provider=provider)

    assert result.mode == "llm"
    assert result.dropped == 0
    assert result.proposals[0]["source_file"] == "app.py"
    assert result.proposals[0]["confidence"] == 0.85
    assert result.proposals[0]["verification"] == ["Ejecutar tests"]
