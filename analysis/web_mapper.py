"""Mapa heurístico, explícito y trazable de proyectos JS/TS/Next."""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path


IGNORED_DIRECTORIES = frozenset(
    {".git", ".next", ".turbo", ".cache", ".venv", "venv", "env", "node_modules", ".tmp", "reducto-out", "dist", "build", "out", "coverage", "__pycache__"}
)
SOURCE_SUFFIXES = frozenset({".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"})
TEST_MARKER = re.compile(r"(?:\.test|\.spec)\.(?:js|jsx|ts|tsx)$|(^|/)(?:tests?|__tests__)(?:/|$)")
IMPORT_PATTERN = re.compile(r"(?:import\s+(?:[^;\n]+?)\s+from\s+|import\s*\(|require\s*\()(['\"])(.+?)\1")
FUNCTION_PATTERN = re.compile(r"(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)|(?:export\s+)?(?:const|let)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\(")
EXPORT_PATTERN = re.compile(r"\bexport\s+(?:default\s+)?(?:function|class|const|let|async\s+function)\s+([A-Za-z_$][\w$]*)")


@dataclass(frozen=True)
class WebFile:
    path: str
    lines: int
    imports: tuple[str, ...]
    functions: tuple[str, ...]
    exports: tuple[str, ...]
    is_test: bool
    is_route: bool
    is_api_route: bool


@dataclass(frozen=True)
class WebMap:
    root: str
    files: tuple[WebFile, ...]
    routes: tuple[dict[str, str], ...]
    api_endpoints: tuple[dict[str, str], ...]
    scripts: tuple[dict[str, str], ...]
    ignored: tuple[str, ...]
    facts: dict[str, object]

    def to_dict(self) -> dict[str, object]:
        return {
            "root": self.root,
            "files": [asdict(item) for item in self.files],
            "routes": list(self.routes),
            "api_endpoints": list(self.api_endpoints),
            "scripts": list(self.scripts),
            "ignored": list(self.ignored),
            "facts": self.facts,
        }


class WebMapper:
    def map(self, root: Path) -> WebMap:
        root = root.resolve(strict=True)
        files: list[WebFile] = []
        ignored: list[str] = []
        routes: list[dict[str, str]] = []
        endpoints: list[dict[str, str]] = []
        for current, directories, names in os.walk(root, followlinks=False):
            directories[:] = [name for name in directories if name not in IGNORED_DIRECTORIES]
            for name in names:
                path = Path(current) / name
                relative = path.relative_to(root).as_posix()
                if path.suffix.lower() not in SOURCE_SUFFIXES:
                    continue
                try:
                    source = path.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError):
                    ignored.append(relative)
                    continue
                is_route, is_api = _route_flags(relative)
                item = WebFile(
                    path=relative,
                    lines=len(source.splitlines()),
                    imports=tuple(sorted(set(_imports(source)))),
                    functions=tuple(sorted(set(_functions(source)))),
                    exports=tuple(sorted(set(_exports(source)))),
                    is_test=bool(TEST_MARKER.search(relative)),
                    is_route=is_route,
                    is_api_route=is_api,
                )
                files.append(item)
                if is_route:
                    routes.append({"id": f"ROUTE-{len(routes) + 1:04d}", "path": _route_path(relative), "file": relative, "kind": "api" if is_api else "page"})
                if is_api:
                    endpoints.append({"id": f"API-{len(endpoints) + 1:04d}", "path": _route_path(relative), "file": relative, "kind": "api-route"})
        scripts = _package_scripts(root)
        source_files = [item for item in files if not item.is_test]
        facts = {
            "source_files": len(source_files),
            "test_files": len([item for item in files if item.is_test]),
            "functions": sum(len(item.functions) for item in files),
            "exports": sum(len(item.exports) for item in files),
            "imports": sum(len(item.imports) for item in files),
            "routes": len(routes),
            "api_endpoints": len(endpoints),
            "source_lines": sum(item.lines for item in files),
        }
        return WebMap(str(root), tuple(sorted(files, key=lambda item: item.path)), tuple(routes), tuple(endpoints), tuple(scripts), tuple(sorted(ignored)), facts)


def _imports(source: str) -> list[str]:
    return [match.group(2) for match in IMPORT_PATTERN.finditer(source)]


def _functions(source: str) -> list[str]:
    return [first or second for first, second in FUNCTION_PATTERN.findall(source)]


def _exports(source: str) -> list[str]:
    return [match.group(1) for match in EXPORT_PATTERN.finditer(source)]


def _route_flags(relative: str) -> tuple[bool, bool]:
    parts = relative.split("/")
    is_app_route = "app" in parts and relative.endswith(("page.tsx", "page.ts", "page.jsx", "page.js", "route.ts", "route.js"))
    is_pages_route = "pages" in parts and relative.endswith(tuple(SOURCE_SUFFIXES))
    is_api = relative.endswith(("/route.ts", "/route.js", "/route.tsx", "/route.jsx")) or "/api/" in f"/{relative}/"
    return is_app_route or is_pages_route, is_api


def _route_path(relative: str) -> str:
    parts = relative.replace("\\", "/").split("/")
    for marker in ("app", "pages"):
        if marker in parts:
            route = parts[parts.index(marker) + 1 :]
            route = [part for part in route if part not in {"page.tsx", "page.ts", "page.jsx", "page.js", "route.ts", "route.js", "index.tsx", "index.ts", "index.jsx", "index.js"}]
            return "/" + "/".join(route)
    return "/unknown"


def _package_scripts(root: Path) -> list[dict[str, str]]:
    package = root / "package.json"
    if not package.is_file():
        return []
    try:
        scripts = json.loads(package.read_text(encoding="utf-8")).get("scripts", {})
    except (OSError, json.JSONDecodeError):
        return []
    return [{"name": str(name), "command": str(command), "status": "detected_not_executed"} for name, command in sorted(scripts.items())]
