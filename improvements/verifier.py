"""Verificación de una mejora de bajo riesgo sobre una copia temporal."""

from __future__ import annotations

import shutil
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from sandbox import ExecutionRequest, SandboxRunner, default_python_policy


@dataclass(frozen=True)
class CopyVerification:
    improvement_id: str
    status: str
    changed_file: str
    test_command: tuple[str, ...]
    return_code: int | None
    source_unchanged: bool
    workspace_discarded: bool
    security_boundary: bool
    output_excerpt: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class LowRiskImprovementVerifier:
    """Prueba un cambio de organización de exports sin tocar el piloto real."""

    def __init__(self, runner: SandboxRunner | None = None) -> None:
        self.runner = runner or SandboxRunner(default_python_policy())

    def verify(self, root: Path) -> CopyVerification:
        root = root.resolve(strict=True)
        source_file = root / "src" / "pilot_app" / "__init__.py"
        original = source_file.read_text(encoding="utf-8")
        command = ("python", "-m", "pytest", "tests/test_smoke.py", "-q")
        with tempfile.TemporaryDirectory(prefix="improvement-copy-") as temp:
            copy_root = Path(temp) / "pilot"
            shutil.copytree(
                root,
                copy_root,
                ignore=shutil.ignore_patterns(".venv", ".pytest_cache", "__pycache__", "*.egg-info"),
            )
            copy_file = copy_root / "src" / "pilot_app" / "__init__.py"
            if "__all__" not in copy_file.read_text(encoding="utf-8"):
                copy_file.write_text(
                    copy_file.read_text(encoding="utf-8")
                    + "\n__all__ = [\"__version__\"]\n",
                    encoding="utf-8",
                )
            result = self.runner.run(
                ExecutionRequest(
                    workspace_root=copy_root,
                    command=command,
                    timeout_seconds=15,
                    max_output_bytes=16 * 1024,
                )
            )
            return CopyVerification(
                improvement_id="IMP-005",
                status="verified" if result.return_code == 0 else "rejected",
                changed_file="src/pilot_app/__init__.py",
                test_command=command,
                return_code=result.return_code,
                source_unchanged=source_file.read_text(encoding="utf-8") == original,
                workspace_discarded=result.workspace_discarded,
                security_boundary=result.security_boundary,
                output_excerpt=(result.stdout + result.stderr)[-2000:],
            )
