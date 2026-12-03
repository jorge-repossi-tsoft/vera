"""Clasificación estable de bugs basada en reglas y evidencia."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from .mapper import ProgramMap
from .reproducer import KNOWN_BUGS, Reproduction


CLASSIFICATION_RULES = {
    "BUG-001": {
        "primary_category": "functional",
        "labels": ("calculation", "functional"),
        "severity": "medium",
        "rationale": "El cálculo del descuento produce un total incorrecto.",
    },
    "BUG-002": {
        "primary_category": "data-integrity",
        "labels": ("validation", "functional"),
        "severity": "medium",
        "rationale": "Se acepta una cantidad que viola el contrato de datos.",
    },
    "BUG-003": {
        "primary_category": "reliability",
        "labels": ("contract", "functional"),
        "severity": "medium",
        "rationale": "El catálogo expone una excepción interna en lugar del error de dominio.",
    },
}


@dataclass(frozen=True)
class BugClassification:
    bug_id: str
    primary_category: str
    labels: tuple[str, ...]
    severity: str
    confidence: str
    status: str
    file: str
    line: int | None
    evidence: str
    rationale: str


@dataclass(frozen=True)
class ClassificationReport:
    classifications: tuple[BugClassification, ...]
    facts: tuple[str, ...]
    inferences: tuple[str, ...]
    unverified: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "classifications": [asdict(item) for item in self.classifications],
            "facts": list(self.facts),
            "inferences": list(self.inferences),
            "unverified": list(self.unverified),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2, sort_keys=True)


class BugClassifier:
    def classify(
        self, program_map: ProgramMap, reproductions: tuple[Reproduction, ...]
    ) -> ClassificationReport:
        classifications: list[BugClassification] = []
        for reproduction in reproductions:
            rule = CLASSIFICATION_RULES[reproduction.bug_id]
            definition = KNOWN_BUGS[reproduction.bug_id]
            symbol_line = _find_symbol_line(
                program_map, definition["file"], definition["symbol"]
            )
            classifications.append(
                BugClassification(
                    bug_id=reproduction.bug_id,
                    primary_category=rule["primary_category"],
                    labels=rule["labels"],
                    severity=rule["severity"],
                    confidence="high" if reproduction.reproduced else "medium",
                    status="confirmed" if reproduction.reproduced else "suspected",
                    file=definition["file"],
                    line=symbol_line,
                    evidence=(
                        f"reproduced={reproduction.reproduced}; "
                        f"return_code={reproduction.return_code}; "
                        f"test={definition['test']}"
                    ),
                    rationale=rule["rationale"],
                )
            )

        return ClassificationReport(
            classifications=tuple(classifications),
            facts=(
                f"Se clasificaron {len(classifications)} bugs con reglas versionadas.",
                "Cada bug conserva archivo, símbolo, línea cuando fue encontrada y reproducción.",
            ),
            inferences=(
                "La categoría principal representa el impacto dominante; las etiquetas conservan dimensiones secundarias.",
            ),
            unverified=(
                "No se evaluó impacto en producción ni carga real.",
            ),
        )


def _find_symbol_line(program_map: ProgramMap, relative_file: str, symbol_name: str) -> int | None:
    for module in program_map.modules:
        if module.path != relative_file:
            continue
        for symbol in module.symbols:
            if symbol.name == symbol_name:
                return symbol.line
    return None
