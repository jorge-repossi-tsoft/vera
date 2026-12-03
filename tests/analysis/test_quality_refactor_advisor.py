import json
from pathlib import Path

from analysis.quality import QualityAnalyzer
from analysis.refactor_advisor import build_large_file_refactor_advisor
from analysis.web_mapper import WebMapper


def _large_source(lines: list[str]) -> str:
    return "\n".join(lines + [f"const filler{index} = {index};" for index in range(520)])


def test_react_typescript_advisor_explains_component_hook_and_service(tmp_path: Path) -> None:
    source_path = tmp_path / "src" / "screens" / "Oferta" / "index.tsx"
    source_path.parent.mkdir(parents=True)
    (tmp_path / "package.json").write_text(json.dumps({"dependencies": {"react": "18.0.0"}}), encoding="utf-8")
    source_path.write_text(
        _large_source([
            "import { useEffect, useState } from 'react';",
            "export function Oferta() {",
            "  const [data, setData] = useState(null);",
            "  useEffect(() => { fetch('/api/oferta').then(setData); }, []);",
            "  return <section>{data}</section>;",
            "}",
        ]),
        encoding="utf-8",
    )

    advisor = build_large_file_refactor_advisor(tmp_path, "src/screens/Oferta/index.tsx")

    assert advisor["stack"] == "react-typescript"
    assert advisor["applied"] is False
    assert len(advisor["plan"]) >= 4
    assert {item["responsibility"] for item in advisor["candidate_files"]} >= {
        "presentation and composition component",
        "state, effects and lifecycle hook",
        "API access and data transformation",
    }
    assert advisor["separation_criterion"]
    assert advisor["example"]["type"] == "illustrative_only"
    assert advisor["example"]["disclaimer"]


def test_python_advisor_uses_functions_and_modules(tmp_path: Path) -> None:
    source_path = tmp_path / "app" / "billing.py"
    source_path.parent.mkdir(parents=True)
    source_path.write_text(
        "\n".join([
            "import requests",
            "def charge(invoice):",
            "    return requests.post('/charge', json=invoice)",
            "class BillingService:",
            "    pass",
            *[f"filler{index} = {index}" for index in range(520)],
        ]),
        encoding="utf-8",
    )

    advisor = build_large_file_refactor_advisor(tmp_path, "app/billing.py", "python")

    assert advisor["stack"] == "python"
    assert [item["path"] for item in advisor["candidate_files"]] == [
        "app/billing_service.py",
        "app/billing_io.py",
        "app/billing_models.py",
    ]
    assert "functions" in advisor["separation_criterion"]
    assert "def run" in advisor["example"]["snippet"]
    assert any(item["name"] == "charge" for item in advisor["observations"]["symbols"])


def test_node_advisor_separates_controller_service_and_repository(tmp_path: Path) -> None:
    source_path = tmp_path / "src" / "orders.js"
    source_path.parent.mkdir(parents=True)
    source_path.write_text(
        _large_source([
            "const express = require('express');",
            "const router = express.Router();",
            "async function listOrders(req, res) {",
            "  const data = await fetch(process.env.ORDERS_URL);",
            "  res.json(data);",
            "}",
        ]),
        encoding="utf-8",
    )

    advisor = build_large_file_refactor_advisor(tmp_path, "src/orders.js", {"primary": "node"})

    assert advisor["stack"] == "node-javascript"
    assert [item["path"] for item in advisor["candidate_files"]] == [
        "src/orders.service.js",
        "src/orders.controller.js",
        "src/orders.repository.js",
    ]
    assert "controller/router" in advisor["separation_criterion"]
    assert "controller.list" in advisor["example"]["snippet"]


def test_quality_finding_and_improvement_include_large_file_advisor(tmp_path: Path) -> None:
    source_path = tmp_path / "src" / "Feature.tsx"
    source_path.parent.mkdir(parents=True)
    (tmp_path / "package.json").write_text(json.dumps({"dependencies": {"react": "18.0.0"}}), encoding="utf-8")
    source_path.write_text(_large_source(["export function Feature() { return <div />; }"]), encoding="utf-8")

    report = QualityAnalyzer().analyze(tmp_path, WebMapper().map(tmp_path), {"primary": "react"})
    finding = next(item for item in report["findings"] if item["title"] == "Archivo grande")
    improvement = next(item for item in report["improvements"] if item["title"] == "Archivo grande")

    assert finding["refactor_advisor"]["status"] == "proposed"
    assert finding["refactor_advisor"]["applied"] is False
    assert improvement["plan"] == finding["refactor_advisor"]["plan"]
    assert improvement["candidate_files"] == finding["refactor_advisor"]["candidate_files"]
    assert improvement["separation_criterion"]
    assert improvement["example"]["type"] == "illustrative_only"
