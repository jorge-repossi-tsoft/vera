"""Resolucion conservadora de referencias para proyectos JS/TS."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath
from typing import Iterable

from .web_mapper import SOURCE_SUFFIXES, WebMap


@dataclass(frozen=True)
class WebGraph:
    """Grafo estatico minimo con referencias resolubles y entradas conocidas."""

    references: dict[str, tuple[str, ...]]
    referenced_by: dict[str, tuple[str, ...]]
    unresolved: dict[str, tuple[str, ...]]
    entrypoints: tuple[str, ...]
    orphan_candidates: tuple[dict[str, object], ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "references": {key: list(value) for key, value in self.references.items()},
            "referenced_by": {key: list(value) for key, value in self.referenced_by.items()},
            "unresolved": {key: list(value) for key, value in self.unresolved.items()},
            "entrypoints": list(self.entrypoints),
            "orphan_candidates": list(self.orphan_candidates),
        }


FUNCTIONAL_ROOTS = frozenset(
    {"src", "app", "pages", "lib", "components", "hooks", "screens", "features", "server", "routes", "api"}
)
ORPHAN_CANDIDATE_ROOTS = frozenset({"components", "hooks", "lib", "utils", "services", "shared"})


def build_web_graph(root: Path, web_map: WebMap) -> WebGraph:
    files = {item.path for item in web_map.files}
    aliases = _read_aliases(root)
    references: dict[str, tuple[str, ...]] = {}
    unresolved: dict[str, tuple[str, ...]] = {}
    reverse: dict[str, list[str]] = {path: [] for path in files}

    for item in web_map.files:
        resolved: list[str] = []
        missing: list[str] = []
        for specifier in item.imports:
            target = _resolve_import(item.path, specifier, files, aliases)
            if target:
                resolved.append(target)
                reverse[target].append(item.path)
            elif _looks_internal(specifier, aliases):
                missing.append(specifier)
        references[item.path] = tuple(sorted(set(resolved)))
        unresolved[item.path] = tuple(sorted(set(missing)))

    entrypoints = tuple(sorted({item.path for item in web_map.files if item.is_route or _is_entrypoint(item.path)}))
    candidates = tuple(_orphan_candidates(web_map, reverse, unresolved, set(entrypoints)))
    return WebGraph(
        references=references,
        referenced_by={key: tuple(sorted(set(value))) for key, value in reverse.items()},
        unresolved=unresolved,
        entrypoints=entrypoints,
        orphan_candidates=candidates,
    )


def _orphan_candidates(web_map: WebMap, reverse: dict[str, list[str]], unresolved: dict[str, tuple[str, ...]], entrypoints: set[str]) -> Iterable[dict[str, object]]:
    for item in web_map.files:
        path = item.path
        if not _in_functional_scope(path) or item.is_test or item.is_route or path in entrypoints:
            continue
        parts = PurePosixPath(path).parts
        root_name = parts[1] if parts[0] == "src" and len(parts) > 1 else parts[0]
        if root_name not in ORPHAN_CANDIDATE_ROOTS:
            continue
        if PurePosixPath(path).stem in {"index", "main", "入口"}:
            continue
        inbound = sorted(set(reverse.get(path, [])))
        if inbound:
            continue
        missing = list(unresolved.get(path, ()))
        yield {
            "file": path,
            "line": 1,
            "confidence": "medium" if not missing else "low",
            "status": "candidate" if not missing else "not_evaluated",
            "reason": "No se resolvio ninguna referencia entrante dentro del grafo estatico.",
            "incoming_references": inbound,
            "unresolved_imports": missing,
        }


def _in_functional_scope(path: str) -> bool:
    parts = PurePosixPath(path).parts
    return bool(parts and (parts[0] in FUNCTIONAL_ROOTS or (parts[0] == "src" and len(parts) > 1 and parts[1] in FUNCTIONAL_ROOTS)))


def _is_entrypoint(path: str) -> bool:
    name = PurePosixPath(path).name
    return name.startswith("main.") or name in {"index.ts", "index.tsx", "index.js", "index.jsx"} and any(part in {"screens", "pages", "features", "routes"} for part in PurePosixPath(path).parts)


def _read_aliases(root: Path) -> dict[str, tuple[str, ...]]:
    aliases: dict[str, tuple[str, ...]] = {}
    for name in ("tsconfig.json", "jsconfig.json"):
        path = root / name
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        options = data.get("compilerOptions", {})
        base_url = str(options.get("baseUrl", "."))
        for pattern, targets in options.get("paths", {}).items():
            if not isinstance(targets, list):
                continue
            for target in targets:
                aliases[str(pattern)] = (base_url, str(target))
        if base_url != ".":
            aliases.setdefault("*", (base_url, "*"))
    return aliases


def _looks_internal(specifier: str, aliases: dict[str, tuple[str, ...]]) -> bool:
    return specifier.startswith(".") or any(_alias_matches(pattern, specifier) for pattern in aliases)


def _resolve_import(importer: str, specifier: str, files: set[str], aliases: dict[str, tuple[str, ...]]) -> str | None:
    if specifier.startswith("."):
        base = PurePosixPath(importer).parent / specifier
        return _match_candidates(base.as_posix(), files)
    for pattern, (base_url, target) in aliases.items():
        if not _alias_matches(pattern, specifier):
            continue
        wildcard = specifier[len(pattern[:-1]):] if pattern.endswith("*") else ""
        mapped = target.replace("*", wildcard)
        base = PurePosixPath(base_url) / mapped
        return _match_candidates(base.as_posix(), files)
    return None


def _alias_matches(pattern: str, specifier: str) -> bool:
    return specifier == pattern or pattern.endswith("*") and specifier.startswith(pattern[:-1])


def _match_candidates(base: str, files: set[str]) -> str | None:
    normalized = str(PurePosixPath(base))
    options = [normalized]
    if not Path(normalized).suffix:
        options.extend(f"{normalized}{suffix}" for suffix in sorted(SOURCE_SUFFIXES))
        options.extend(f"{normalized}/index{suffix}" for suffix in sorted(SOURCE_SUFFIXES))
    for option in options:
        if option in files:
            return option
    return None
