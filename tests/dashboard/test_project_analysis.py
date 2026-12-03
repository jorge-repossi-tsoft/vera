from pathlib import Path

import pytest

from dashboard.project_analysis import (
    ProjectInputError,
    build_project_snapshot,
    detect_stack,
    validate_project_path,
)


def test_detect_stack_reports_python_and_does_not_execute(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[project]\nname='fixture'\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()

    detected = detect_stack(tmp_path)

    assert detected["primary"] == "python"
    assert detected["test_commands"][0]["status"] == "detected_not_executed"


def test_detect_stack_finds_nested_backend_and_frontend_roots(tmp_path: Path) -> None:
    backend = tmp_path / "backend"
    frontend = tmp_path / "frontend"
    (backend / "tests").mkdir(parents=True)
    frontend.mkdir()
    (backend / "requirements.txt").write_text("pytest\n", encoding="utf-8")
    (frontend / "package.json").write_text('{"scripts":{"test":"jest","build":"next build","dev":"next dev"}}', encoding="utf-8")

    detected = detect_stack(tmp_path)

    assert {item["path"] for item in detected["project_roots"]} == {"backend", "frontend"}
    assert {item["cwd"] for item in detected["test_commands"]} == {"backend", "frontend"}
    assert {item["kind"] for item in detected["test_commands"]} == {"test", "build"}


def test_real_project_snapshot_is_read_only_and_separate(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[project]\nname='fixture'\n", encoding="utf-8")
    source = tmp_path / "src" / "fixture.py"
    source.parent.mkdir()
    source.write_text("def hello():\n    return 'world'\n", encoding="utf-8")

    snapshot = build_project_snapshot(tmp_path, "Fixture local")

    assert snapshot["run"]["project_name"] == "Fixture local"
    assert snapshot["run"]["source_root"] == str(tmp_path.resolve())
    assert snapshot["run"]["configuration"] == {"read_only": True, "tests_executed": False, "network": False, "generated_excluded": True}
    assert snapshot["run"]["project_id"].startswith("project-")
    assert source.read_text(encoding="utf-8") == "def hello():\n    return 'world'\n"


def test_root_disk_is_rejected() -> None:
    with pytest.raises(ProjectInputError):
        validate_project_path(Path.cwd().anchor)
