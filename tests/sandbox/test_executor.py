from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from sandbox import ExecutionRequest, SandboxPolicy, SandboxRunner, default_python_policy


def _runner_for_scripts(*prefixes: tuple[str, ...]) -> SandboxRunner:
    return SandboxRunner(
        SandboxPolicy(
            allowed_executables={"python-script": sys.executable},
            allowed_argument_prefixes={"python-script": prefixes},
            max_timeout_seconds=2,
            max_output_bytes=512,
        )
    )


def test_allowed_python_command_runs_in_copy(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[tool.pytest.ini_options]\n", encoding="utf-8")
    result = SandboxRunner(default_python_policy()).run(
        ExecutionRequest(
            workspace_root=tmp_path,
            command=("python", "-m", "compileall", "-q", "."),
        )
    )

    assert result.status == "completed"
    assert result.return_code == 0
    assert result.workspace_discarded is True
    assert result.security_boundary is False


def test_unapproved_executable_is_rejected(tmp_path: Path) -> None:
    result = SandboxRunner(default_python_policy()).run(
        ExecutionRequest(workspace_root=tmp_path, command=("powershell", "-Command", "dir"))
    )

    assert result.rejected is True
    assert result.status == "rejected"
    assert "no permitido" in (result.rejection_reason or "")


def test_workdir_must_stay_inside_workspace(tmp_path: Path) -> None:
    result = SandboxRunner(default_python_policy()).run(
        ExecutionRequest(
            workspace_root=tmp_path,
            command=("python", "-m", "compileall", "-q", "."),
            workdir=Path(".."),
        )
    )

    assert result.rejected is True
    assert "dentro del workspace" in (result.rejection_reason or "")


def test_source_workspace_is_not_modified(tmp_path: Path) -> None:
    script = tmp_path / "write_marker.py"
    script.write_text("from pathlib import Path\nPath('marker.txt').write_text('copy')\n", encoding="utf-8")
    runner = _runner_for_scripts(("write_marker.py",))

    result = runner.run(
        ExecutionRequest(
            workspace_root=tmp_path,
            command=("python-script", "write_marker.py"),
            timeout_seconds=1,
            max_output_bytes=512,
        )
    )

    assert result.status == "completed"
    assert not (tmp_path / "marker.txt").exists()


def test_secret_environment_is_not_inherited(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SANDBOX_SECRET_SHOULD_NOT_LEAK", "hidden")
    script = tmp_path / "read_env.py"
    script.write_text(
        "import os\nprint(os.getenv('SANDBOX_SECRET_SHOULD_NOT_LEAK', 'MISSING'))\n",
        encoding="utf-8",
    )
    runner = _runner_for_scripts(("read_env.py",))

    result = runner.run(
        ExecutionRequest(
            workspace_root=tmp_path,
            command=("python-script", "read_env.py"),
            timeout_seconds=1,
            max_output_bytes=512,
        )
    )

    assert result.status == "completed"
    assert result.stdout.strip() == "MISSING"


def test_timeout_terminates_process(tmp_path: Path) -> None:
    script = tmp_path / "sleep.py"
    script.write_text("import time\ntime.sleep(1)\n", encoding="utf-8")
    runner = _runner_for_scripts(("sleep.py",))

    result = runner.run(
        ExecutionRequest(
            workspace_root=tmp_path,
            command=("python-script", "sleep.py"),
            timeout_seconds=0.1,
            max_output_bytes=512,
        )
    )

    assert result.status == "timeout"
    assert result.timed_out is True


def test_output_limit_terminates_process(tmp_path: Path) -> None:
    script = tmp_path / "spam.py"
    script.write_text("print('x' * 10000)\n", encoding="utf-8")
    runner = _runner_for_scripts(("spam.py",))

    result = runner.run(
        ExecutionRequest(
            workspace_root=tmp_path,
            command=("python-script", "spam.py"),
            timeout_seconds=1,
            max_output_bytes=128,
        )
    )

    assert result.status == "output_limit"
    assert result.output_limit_exceeded is True
    assert len(result.stdout.encode()) <= 512
