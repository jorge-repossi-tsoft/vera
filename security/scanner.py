"""Análisis local y determinístico de seguridad.

Este módulo no consulta internet, no ejecuta el código analizado y no afirma
que una dependencia tenga un CVE sin una base de advisories disponible. Sus
hallazgos son heurísticos y conservan evidencia redacted para poder revisarlos
sin filtrar secretos.
"""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable


SUPPORTED_SUFFIXES = frozenset(
    {".py", ".js", ".ts", ".tsx", ".jsx", ".json", ".toml", ".yaml", ".yml", ".ini", ".cfg", ".env"}
)
IGNORED_DIRECTORIES = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "env",
        ".pytest_cache",
        "__pycache__",
        "node_modules",
        ".next",
        ".turbo",
        ".cache",
        ".parcel-cache",
        ".vite",
        "coverage",
        ".tmp",
        "reducto-out",
        "dist",
        "build",
        "out",
        "storybook-static",
    }
)
PLACEHOLDERS = frozenset(
    {"changeme", "change_me", "example", "dummy", "placeholder", "your_token_here"}
)

SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(api[_-]?key|api[_-]?token|secret|token|password|passwd|credential)\b"
    r"\s*[:=]\s*(?P<quote>['\"])(?P<value>[A-Za-z0-9_./+=:-]{8,})(?P=quote)"
)
AWS_ACCESS_KEY = re.compile(r"\bAKIA[0-9A-Z]{16}\b")
PRIVATE_KEY = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")
SHELL_TRUE = re.compile(
    r"\bsubprocess\.(run|Popen|call|check_call|check_output)\s*\([^\n]*\bshell\s*=\s*True"
)
OS_SYSTEM = re.compile(r"\bos\.system\s*\(")
EVAL_OR_EXEC = re.compile(r"(?<![.\w])(?:eval|exec)\s*\(")
DEBUG_TRUE = re.compile(r"(?i)\bdebug\s*[:=]\s*true\b")
VERIFY_FALSE = re.compile(r"(?i)\bverify\s*[:=]\s*false\b")
WILDCARD_ORIGIN = re.compile(r"(?i)(allow_origins|allowed_origins)[^\n]*[\"']\*[\"']")


@dataclass(frozen=True)
class Finding:
    finding_id: str
    category: str
    severity: str
    confidence: str
    status: str
    file: str
    line: int
    evidence: str
    tool: str
    recommendation: str


@dataclass(frozen=True)
class SecurityReport:
    root: str
    findings: tuple[Finding, ...]
    scanned_files: tuple[str, ...]
    skipped_files: tuple[str, ...]
    dependency_inventory: tuple[dict[str, str], ...]
    tools: tuple[dict[str, str], ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "root": self.root,
            "findings": [asdict(finding) for finding in self.findings],
            "scanned_files": list(self.scanned_files),
            "skipped_files": list(self.skipped_files),
            "dependency_inventory": list(self.dependency_inventory),
            "tools": list(self.tools),
            "limitations": list(self.limitations),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2, sort_keys=True)


class SecurityScanner:
    """Escáner local sin red, ejecución de código ni base de CVEs."""

    def scan(self, root: Path) -> SecurityReport:
        root = root.resolve(strict=True)
        findings: list[Finding] = []
        scanned: list[str] = []
        skipped: list[str] = []
        if root.is_file():
            scanned.append(root.name)
            findings.extend(_scan_file(root, root.name))
            inventory_root = root.parent
        elif root.is_dir():
            inventory_root = root
            for path in _iter_candidate_files(root, skipped):
                relative = path.relative_to(root).as_posix()
                scanned.append(relative)
                findings.extend(_scan_file(path, relative))
        else:
            raise ValueError(f"La ruta no es un archivo ni un directorio: {root}")

        return SecurityReport(
            root=str(root),
            findings=tuple(_number_findings(findings)),
            scanned_files=tuple(sorted(scanned)),
            skipped_files=tuple(sorted(skipped)),
            dependency_inventory=tuple(_dependency_inventory(inventory_root)),
            tools=(
                {"name": "local-pattern-scanner", "version": "0.1.0", "network": "false"},
                {"name": "pyproject-parser", "version": "stdlib-tomllib", "network": "false"},
            ),
            limitations=(
                "No se consultó una base de advisories; no se asignan CVEs automáticamente.",
                "Los hallazgos de patrones son heurísticos y requieren revisión.",
                "No se ejecutó el código analizado.",
            ),
        )


def _iter_candidate_files(root: Path, skipped: list[str]) -> Iterable[Path]:
    for current, directories, files in _walk_without_ignored(root):
        for name in files:
            path = current / name
            relative = path.relative_to(root).as_posix()
            if path.name.endswith((".min.js", ".bundle.js")):
                skipped.append(relative)
            elif path.suffix.lower() in SUPPORTED_SUFFIXES or path.name.startswith(".env"):
                yield path
            else:
                skipped.append(relative)


def _walk_without_ignored(root: Path) -> Iterable[tuple[Path, list[str], list[str]]]:
    import os

    for current, directories, files in os.walk(root, followlinks=False):
        directories[:] = [name for name in directories if name not in IGNORED_DIRECTORIES]
        yield Path(current), directories, files


def _scan_file(path: Path, relative: str) -> list[Finding]:
    try:
        content = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return []

    findings: list[Finding] = []
    for line_number, line in enumerate(content.splitlines(), start=1):
        findings.extend(_scan_line(relative, line_number, line))
    return findings


def _scan_line(relative: str, line_number: int, line: str) -> list[Finding]:
    findings: list[Finding] = []

    for pattern, category, severity, confidence, recommendation in (
        (
            AWS_ACCESS_KEY,
            "security",
            "high",
            "high",
            "Revocar la credencial y cargarla desde un gestor de secretos.",
        ),
        (
            PRIVATE_KEY,
            "security",
            "critical",
            "high",
            "Revocar la clave privada expuesta y reemplazarla fuera del repositorio.",
        ),
    ):
        match = pattern.search(line)
        if match:
            findings.append(
                _finding(
                    "security",
                    severity,
                    confidence,
                    relative,
                    line_number,
                    _redact(line, match.group(0)),
                    recommendation,
                )
            )

    assignment = SECRET_ASSIGNMENT.search(line)
    if assignment and not _is_placeholder(assignment.group("value")):
        findings.append(
            _finding(
                "security",
                "high",
                "medium",
                relative,
                line_number,
                _redact(line, assignment.group("value")),
                "Mover el valor a un gestor de secretos y rotar el valor expuesto.",
            )
        )

    for pattern, category, severity, confidence, recommendation in (
        (
            SHELL_TRUE,
            "security",
            "high",
            "medium",
            "Evitar shell=True y pasar argumentos estructurados con shell=False.",
        ),
        (
            OS_SYSTEM,
            "security",
            "high",
            "medium",
            "Evitar os.system y usar un ejecutor allowlisted con argumentos separados.",
        ),
        (
            EVAL_OR_EXEC,
            "security",
            "high",
            "medium",
            "Eliminar evaluación dinámica o aislarla y validar entradas explícitamente.",
        ),
        (
            DEBUG_TRUE,
            "configuration",
            "medium",
            "medium",
            "Desactivar el modo debug fuera de entornos de desarrollo.",
        ),
        (
            VERIFY_FALSE,
            "security",
            "high",
            "medium",
            "Verificar certificados TLS y evitar verify=False.",
        ),
        (
            WILDCARD_ORIGIN,
            "security",
            "medium",
            "medium",
            "Restringir los orígenes a una allowlist explícita.",
        ),
    ):
        if pattern.search(line):
            findings.append(
                _finding(
                    category,
                    severity,
                    confidence,
                    relative,
                    line_number,
                    line.strip(),
                    recommendation,
                )
            )
    return findings


def _finding(
    category: str,
    severity: str,
    confidence: str,
    relative: str,
    line_number: int,
    evidence: str,
    recommendation: str,
) -> Finding:
    return Finding(
        finding_id="PENDING",
        category=category,
        severity=severity,
        confidence=confidence,
        status="suspected",
        file=relative,
        line=line_number,
        evidence=evidence,
        tool="local-pattern-scanner",
        recommendation=recommendation,
    )


def _number_findings(findings: list[Finding]) -> list[Finding]:
    numbered: list[Finding] = []
    for index, finding in enumerate(findings, start=1):
        data = asdict(finding)
        data.pop("finding_id", None)
        numbered.append(Finding(finding_id=f"SEC-{index:04d}", **data))
    return numbered


def _redact(line: str, secret: str) -> str:
    return line.replace(secret, "[REDACTED]")


def _is_placeholder(value: str) -> bool:
    normalized = value.strip("'\"").lower()
    return normalized in PLACEHOLDERS or "placeholder" in normalized or normalized.startswith("your_")


def _dependency_inventory(root: Path) -> list[dict[str, str]]:
    inventory: list[dict[str, str]] = []
    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        try:
            data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            data = {}
        project = data.get("project", {})
        dependencies = list(project.get("dependencies", []))
        optional = project.get("optional-dependencies", {})
        for group, values in optional.items():
            dependencies.extend(f"{value} [optional:{group}]" for value in values)
        build = data.get("build-system", {}).get("requires", [])
        inventory.extend(
            {"name": str(dependency), "source": "pyproject.toml", "advisory_status": "not_checked"}
            for dependency in [*dependencies, *build]
        )

    package_json = root / "package.json"
    if package_json.is_file():
        try:
            package = json.loads(package_json.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            package = {}
        for section in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
            values = package.get(section, {})
            if not isinstance(values, dict):
                continue
            inventory.extend(
                {"name": f"{name}@{version}", "source": f"package.json/{section}", "advisory_status": "not_checked"}
                for name, version in values.items()
            )
    return inventory
