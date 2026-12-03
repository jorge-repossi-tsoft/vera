"""Reproducciones declarativas de los bugs conocidos del piloto."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from sandbox import ExecutionRequest, SandboxRunner, default_python_policy


KNOWN_BUGS = {
    "BUG-001": {
        "test": "test_bug_001_applies_discount_as_percentage",
        "expected": "El total de 200.00 con descuento del 10% debe ser 180.00.",
        "file": "src/pilot_app/orders.py",
        "symbol": "calculate_total",
    },
    "BUG-002": {
        "test": "test_bug_002_rejects_zero_quantity",
        "expected": "Una cantidad cero debe generar ValueError.",
        "file": "src/pilot_app/validation.py",
        "symbol": "validate_quantity",
    },
    "BUG-003": {
        "test": "test_bug_003_uses_domain_error_for_missing_product",
        "expected": "Un SKU inexistente debe generar ProductNotFoundError.",
        "file": "src/pilot_app/catalog.py",
        "symbol": "get_product",
    },
}


@dataclass(frozen=True)
class Reproduction:
    bug_id: str
    command: tuple[str, ...]
    expected: str
    actual: str
    reproduced: bool
    return_code: int | None
    output_excerpt: str
    sandbox_isolation: str
    security_boundary: bool


@dataclass(frozen=True)
class ReproductionReport:
    reproductions: tuple[Reproduction, ...]
    all_reproduced: bool
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "reproductions": [asdict(reproduction) for reproduction in self.reproductions],
            "all_reproduced": self.all_reproduced,
            "limitations": list(self.limitations),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2, sort_keys=True)


class BugReproducer:
    """Fuerza los tests xfail para obtener una reproducción observable."""

    def __init__(self, runner: SandboxRunner | None = None) -> None:
        self.runner = runner or SandboxRunner(default_python_policy())

    def reproduce(
        self, root: Path, bug_ids: tuple[str, ...] = tuple(KNOWN_BUGS)
    ) -> ReproductionReport:
        results: list[Reproduction] = []
        for bug_id in bug_ids:
            definition = KNOWN_BUGS[bug_id]
            command = (
                "python",
                "-m",
                "pytest",
                "tests/test_known_bugs.py",
                "-k",
                definition["test"],
                "--runxfail",
                "-q",
            )
            result = self.runner.run(
                ExecutionRequest(
                    workspace_root=root,
                    command=command,
                    timeout_seconds=15,
                    max_output_bytes=16 * 1024,
                )
            )
            output = (result.stdout + result.stderr).strip()
            results.append(
                Reproduction(
                    bug_id=bug_id,
                    command=command,
                    expected=definition["expected"],
                    actual=(
                        "El test esperado falla al forzar la ejecución del xfail."
                        if result.return_code not in (None, 0)
                        else "El test no produjo una falla observable."
                    ),
                    reproduced=result.return_code not in (None, 0),
                    return_code=result.return_code,
                    output_excerpt=output[-2000:],
                    sandbox_isolation=result.isolation,
                    security_boundary=result.security_boundary,
                )
            )

        return ReproductionReport(
            reproductions=tuple(results),
            all_reproduced=all(reproduction.reproduced for reproduction in results),
            limitations=(
                "La reproducción usa el fallback process-copy porque Docker no está disponible.",
                "La ejecución demuestra el fallo del test; no implica que el arreglo sea correcto.",
            ),
        )
