from pathlib import Path

from dashboard.api import _record_reproduced_bugs
from dashboard.check_execution import execute_check, prepare_dependencies_and_execute_check
from dashboard.runtime_execution import _missing_node_dependencies, _safe_workdir, discover_runtime_services, execute_runtime, prepare_dependencies_and_execute_runtime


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


def test_node_runtime_reports_missing_dependencies_before_startup(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        '{"scripts":{"dev":"next dev"},"dependencies":{"next":"latest"}}',
        encoding="utf-8",
    )

    problem = _missing_node_dependencies(
        tmp_path,
        Path("."),
        {"runtime": "node", "script": "dev"},
    )

    assert problem is not None
    assert "faltan dependencias" in problem["reason"]


def test_execute_runtime_returns_actionable_dependency_block(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        '{"scripts":{"dev":"next dev"},"dependencies":{"next":"latest"}}',
        encoding="utf-8",
    )
    snapshot = {
        "run": {"source_root": str(tmp_path)},
        "runtime_services": [
            {"id": "runtime-root-dev", "runtime": "node", "cwd": ".", "script": "dev", "status": "detected_not_started"}
        ],
    }

    result = execute_runtime(snapshot, "runtime-root-dev")

    assert result["status"] == "blocked"
    assert result["error_code"] == "dependencies_missing"
    assert result["preparation_required"] is True
    assert "Preparar dependencias" in result["next_action"]


def test_prepare_dependencies_runs_runtime_only_in_discarded_copy(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        '{"name":"vera-runtime-fixture","version":"1.0.0","scripts":{"dev":"node server.js"}}',
        encoding="utf-8",
    )
    (tmp_path / "package-lock.json").write_text(
        '{"name":"vera-runtime-fixture","version":"1.0.0","lockfileVersion":3,"requires":true,"packages":{"":{"name":"vera-runtime-fixture","version":"1.0.0"}}}',
        encoding="utf-8",
    )
    (tmp_path / "server.js").write_text(
        "const http = require('node:http');\nconst port = Number(process.argv[process.argv.indexOf('--port') + 1]);\nhttp.createServer((req, res) => res.end('ok')).listen(port, '127.0.0.1');\n",
        encoding="utf-8",
    )
    snapshot = {
        "run": {"source_root": str(tmp_path)},
        "runtime_services": [
            {"id": "runtime-root-dev", "runtime": "node", "cwd": ".", "script": "dev", "status": "detected_not_started"}
        ],
    }

    result = prepare_dependencies_and_execute_runtime(snapshot, "runtime-root-dev", duration_seconds=1)

    assert result["status"] == "completed"
    assert result["dependencies_status"] == "prepared"
    assert result["preparation"]["status"] == "completed"
    assert result["workspace_discarded"] is True
    assert not (tmp_path / "node_modules").exists()


def test_check_reports_missing_node_dependencies_before_execution(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        '{"scripts":{"build":"next build"},"dependencies":{"next":"latest"}}',
        encoding="utf-8",
    )
    snapshot = {
        "run": {"source_root": str(tmp_path)},
        "checks": [
            {"id": "node-.-build", "name": "npm run build (raiz)", "command": "npm run build", "cwd": ".", "kind": "build", "runtime": "node", "status": "detected_not_executed"}
        ],
    }

    result = execute_check(snapshot, "node-.-build")

    assert result["status"] == "blocked"
    assert result["error_code"] == "dependencies_missing"
    assert result["preparation_required"] is True


def test_prepare_dependencies_runs_node_check_in_discarded_copy(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        '{"name":"vera-check-fixture","version":"1.0.0","scripts":{"build":"node build.js"}}',
        encoding="utf-8",
    )
    (tmp_path / "package-lock.json").write_text(
        '{"name":"vera-check-fixture","version":"1.0.0","lockfileVersion":3,"requires":true,"packages":{"":{"name":"vera-check-fixture","version":"1.0.0"}}}',
        encoding="utf-8",
    )
    (tmp_path / "build.js").write_text("console.log('build ok')\n", encoding="utf-8")
    snapshot = {
        "run": {"source_root": str(tmp_path)},
        "checks": [
            {"id": "node-.-build", "name": "npm run build (raiz)", "command": "npm run build", "cwd": ".", "kind": "build", "runtime": "node", "status": "blocked"}
        ],
    }

    result = prepare_dependencies_and_execute_check(snapshot, "node-.-build")

    assert result["status"] == "completed"
    assert result["dependencies_status"] == "prepared"
    assert result["preparation"]["status"] == "completed"
    assert result["workspace_discarded"] is True
    assert not (tmp_path / "node_modules").exists()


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


def test_dependency_install_failure_never_becomes_reproduced_bug() -> None:
    snapshot = {
        "checks": [{"id": "node-test", "kind": "test"}],
        "bugs": [],
    }

    _record_reproduced_bugs(
        snapshot,
        {
            "check_id": "node-test",
            "status": "timeout",
            "error_code": "dependency_install_timeout",
            "preparation": {"status": "timeout"},
            "stdout": "FAILED tests/test_demo.js::test_contract\n",
        },
    )

    assert snapshot["bugs"] == []
