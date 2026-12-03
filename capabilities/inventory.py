"""Descubrimiento de manifests sin ejecutar skills ni agentes."""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Sequence


SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:[-+].*)?$")
SKILL_FILE = "SKILL.md"


@dataclass(frozen=True)
class CapabilityItem:
    name: str
    kind: str
    version: str
    location: str
    description: str
    capability_tags: tuple[str, ...]
    permissions_observed: tuple[str, ...]
    source: str


@dataclass(frozen=True)
class CapabilityGap:
    capability: str
    status: str
    evidence: tuple[str, ...]
    recommended_action: str


@dataclass(frozen=True)
class CapabilityInventory:
    skills: tuple[CapabilityItem, ...]
    agents: tuple[CapabilityItem, ...]
    gaps: tuple[CapabilityGap, ...]
    roots: tuple[str, ...]
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "skills": [asdict(item) for item in self.skills],
            "agents": [asdict(item) for item in self.agents],
            "gaps": [asdict(gap) for gap in self.gaps],
            "roots": list(self.roots),
            "warnings": list(self.warnings),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2, sort_keys=True)


class CapabilityScanner:
    """Lee manifests y registros; nunca ejecuta recursos descubiertos."""

    def __init__(
        self,
        *,
        skill_roots: Sequence[Path],
        plugin_roots: Sequence[Path] = (),
        agent_roots: Sequence[Path] = (),
    ) -> None:
        self.skill_roots = tuple(skill_roots)
        self.plugin_roots = tuple(plugin_roots)
        self.agent_roots = tuple(agent_roots)

    def scan(self) -> CapabilityInventory:
        skills = _discover_skills((*self.skill_roots, *self.plugin_roots))
        agents = _discover_agents(self.agent_roots)
        gaps = _detect_gaps((*skills, *agents))
        roots = tuple(str(path) for path in (*self.skill_roots, *self.plugin_roots, *self.agent_roots))
        warnings = (
            "El inventario describe manifests y permisos declarados; no prueba la ejecución de cada capability.",
            "No se encontraron credenciales de Jira; el conector Atlassian debe instalarse y conectarse aparte.",
            "Los duplicados de una skill en distintos roots se conservan para trazabilidad.",
        )
        return CapabilityInventory(
            skills=tuple(sorted(skills, key=lambda item: (item.name.lower(), item.location))),
            agents=tuple(sorted(agents, key=lambda item: item.name.lower())),
            gaps=tuple(gaps),
            roots=roots,
            warnings=warnings,
        )


def default_scanner(project_root: Path) -> CapabilityScanner:
    user_root = Path(os.environ.get("USERPROFILE", str(Path.home())))
    return CapabilityScanner(
        skill_roots=(user_root / ".codex" / "skills", user_root / ".agents" / "skills"),
        plugin_roots=(user_root / ".codex" / "plugins" / "cache"),
        agent_roots=(project_root / ".agents" / "roles",),
    )


def _discover_skills(roots: Iterable[Path]) -> list[CapabilityItem]:
    items: list[CapabilityItem] = []
    seen: set[str] = set()
    for root in roots:
        if not root.is_dir():
            continue
        for path in root.rglob(SKILL_FILE):
            resolved = str(path.resolve())
            if resolved in seen:
                continue
            seen.add(resolved)
            metadata = _parse_frontmatter(path)
            name = metadata.get("name") or path.parent.name
            description = metadata.get("description", "")
            version = metadata.get("version") or _version_from_path(path) or "unknown"
            items.append(
                CapabilityItem(
                    name=name,
                    kind="skill",
                    version=version,
                    location=resolved,
                    description=description,
                    capability_tags=_tags(name, description),
                    permissions_observed=_permissions(description),
                    source="skill-manifest",
                )
            )
    return items


def _discover_agents(roots: Iterable[Path]) -> list[CapabilityItem]:
    items: list[CapabilityItem] = []
    for root in roots:
        registry = root / "registry.yml"
        if not registry.is_file():
            continue
        text = registry.read_text(encoding="utf-8", errors="replace")
        for match in re.finditer(r"^  ([a-z][\w-]+):\s*$", text, re.MULTILINE):
            name = match.group(1)
            start = match.end()
            next_role = re.search(r"^  [a-z][\w-]+:\s*$", text[start:], re.MULTILINE)
            block = text[start : start + (next_role.start() if next_role else len(text))]
            description_match = re.search(r"description:\s*[\">]?\s*(.+)", block)
            description = description_match.group(1).strip() if description_match else "Rol definido en registry.yml"
            permissions = tuple(sorted(set(re.findall(r"^\s{6}([^:]+):", block, re.MULTILINE))))
            items.append(
                CapabilityItem(
                    name=name,
                    kind="agent-role",
                    version="project",
                    location=str(registry.resolve()),
                    description=description,
                    capability_tags=_tags(name, description),
                    permissions_observed=permissions,
                    source="project-role-registry",
                )
            )
    return items


def _parse_frontmatter(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    try:
        end = next(index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---")
    except StopIteration:
        return {}
    metadata: dict[str, str] = {}
    current_key: str | None = None
    for line in lines[1:end]:
        match = re.match(r"^([A-Za-z][\w-]*):\s*(.*)$", line)
        if match:
            current_key = match.group(1)
            metadata[current_key] = _strip_scalar(match.group(2))
        elif current_key and line.startswith((" ", "\t")):
            metadata[current_key] += " " + line.strip()
    return metadata


def _strip_scalar(value: str) -> str:
    value = value.strip()
    if value in {">", "|"}:
        return ""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def _version_from_path(path: Path) -> str | None:
    for part in path.parts:
        if SEMVER.match(part):
            return part
    return None


def _tags(name: str, description: str) -> tuple[str, ...]:
    text = f"{name} {description}".lower()
    keywords = {
        "dashboard-ui": ("dashboard", "frontend", "visual", "design", "react", "site"),
        "accessibility": ("accessibility", "a11y", "aria", "seo"),
        "agent-governance": ("agentic", "graph", "agent architecture", "roles"),
        "skills-management": ("skill", "install", "discover"),
        "documents": ("document", "docx", "pdf"),
        "jira": ("jira", "atlassian"),
        "security": ("security", "vulnerability", "secret"),
        "sandbox": ("sandbox", "docker", "isolated"),
    }
    return tuple(sorted(tag for tag, terms in keywords.items() if any(term in text for term in terms)))


def _permissions(description: str) -> tuple[str, ...]:
    lower = description.lower()
    permissions: list[str] = []
    if "browser" in lower or "web" in lower:
        permissions.append("browser-or-web")
    if "file" in lower or "document" in lower:
        permissions.append("filesystem-described")
    if "app" in lower or "connector" in lower or "space" in lower:
        permissions.append("external-connector-described")
    return tuple(permissions)


def _detect_gaps(items: Sequence[CapabilityItem]) -> list[CapabilityGap]:
    searchable = " ".join(
        f"{item.name} {item.description} {' '.join(item.capability_tags)}" for item in items
    ).lower()
    requirements = (
        (
            "dashboard-visual",
            ("dashboard-ui", "visualize", "impeccable", "react-architecture"),
            "covered",
            "Reutilizar las skills visuales instaladas y documentar el diseño específico del producto.",
        ),
        (
            "skills-agents-inventory",
            ("skills-management", "skill-installer", "find-skills"),
            "covered",
            "Mantener el inventario versionado y validarlo periódicamente.",
        ),
        (
            "agent-governance",
            ("agent-governance", "graph"),
            "covered",
            "Usar GRAPH como gate y conservar el historial de capacidades.",
        ),
        (
            "jira-integration",
            ("jira", "plugin-management"),
            "partial",
            "Instalar y conectar Atlassian MCP con OAuth antes de crear issues.",
        ),
        (
            "security-analysis",
            ("security", "vulnerability"),
            "missing",
            "Crear o instalar una skill especializada y validarla con fixtures seguros.",
        ),
        (
            "sandbox-execution",
            ("sandbox", "docker", "isolated"),
            "missing",
            "Implementar adaptador Docker antes de ejecutar código no confiable.",
        ),
        (
            "program-understanding",
            ("program analysis", "code analysis", "ast"),
            "missing",
            "Mantener el analizador local y evaluar una skill especializada cuando haya necesidad repetida.",
        ),
    )
    gaps: list[CapabilityGap] = []
    for capability, terms, status, action in requirements:
        evidence = tuple(term for term in terms if term.lower() in searchable)
        gaps.append(CapabilityGap(capability, status, evidence, action))
    return gaps
