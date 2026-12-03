from pathlib import Path

from dashboard.api import _record_reproduced_bugs
from dashboard.runtime_execution import _safe_workdir, discover_runtime_services


def test_discover_runtime_services_finds_nested_python_and_node_apps(tmp_path: Path) -> None:
    backend = tmp_path / "backend"
    frontend = tmp_path / "frontend"
    (backend / "app").mkdir(parents=True)
    (backend / "app" / "main.py").write_text("app = object()\n", encoding="utf-8")
    frontend.mkdir()
    (frontend / "package.json").write_text('{"scripts":{"dev":"next dev"}}', encoding="utf-8")

    services = discover_runtime_services(
        tmp_path,
        {
            "project_roots": [
                {"id": "backend", "path": "backend", "stack": "python"},
                {"id": "frontend", "path": "frontend", "stack": "node"},
            ]
        },
    )

    assert {service["runtime"] for service in services} == {"python", "node"}
    assert {service["status"] for service in services} == {"detected_not_started"}


def test_runtime_workdir_cannot_escape_project() -> None:
    try:
        _safe_workdir("../outside")
    except ValueError as exc:
        assert "dentro del proyecto" in str(exc)
    else:
        raise AssertionError("Se aceptó un cwd fuera del proyecto")


def test_only_failed_test_cases_become_reproduced_bugs() -> None:
    snapshot = {
        "checks": [
            {"id": "pytest", "kind": "test"},
            {"id": "lint", "kind": "lint"},
        ],
        "bugs": [],
    }
    failed_test = {
        "check_id": "pytest",
        "status": "failed",
        "stdout": "FAILED tests/test_demo.py::test_contract\n",
    }

    _record_reproduced_bugs(snapshot, failed_test)
    first_id = snapshot["bugs"][0]["id"]
    _record_reproduced_bugs(snapshot, failed_test)

    assert len(snapshot["bugs"]) == 1
    assert snapshot["bugs"][0]["id"] == first_id

    _record_reproduced_bugs(snapshot, {"check_id": "lint", "status": "failed", "stdout": "lint error"})
    assert len(snapshot["bugs"]) == 1
    _record_reproduced_bugs(snapshot, {"check_id": "pytest", "status": "completed", "stdout": ""})
    assert snapshot["bugs"] == []
