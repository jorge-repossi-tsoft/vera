"""Mapa estático y explícito de un programa Python."""

from __future__ import annotations

import ast
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path


IGNORED_DIRECTORIES = frozenset(
    {".git", ".venv", "venv", "env", ".pytest_cache", "__pycache__", "node_modules", ".next", ".tmp", "reducto-out", "dist", "build", "coverage"}
)


@dataclass(frozen=True)
class Symbol:
    name: str
    kind: str
    file: str
    line: int
    end_line: int


@dataclass(frozen=True)
class ModuleInfo:
    path: str
    imports: tuple[str, ...]
    symbols: tuple[Symbol, ...]
    entry_point: bool


@dataclass(frozen=True)
class ProgramMap:
    root: str
    language: str
    modules: tuple[ModuleInfo, ...]
    facts: dict[str, object]
    inferences: tuple[str, ...]
    unverified: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "root": self.root,
            "language": self.language,
            "modules": [
                {
                    "path": module.path,
                    "imports": list(module.imports),
                    "symbols": [asdict(symbol) for symbol in module.symbols],
                    "entry_point": module.entry_point,
                }
                for module in self.modules
            ],
            "facts": self.facts,
            "inferences": list(self.inferences),
            "unverified": list(self.unverified),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2, sort_keys=True)


class ProgramMapper:
    """Extrae hechos AST sin intentar inferir una arquitectura completa."""

    def map(self, root: Path) -> ProgramMap:
        root = root.resolve(strict=True)
        if not root.is_dir():
            raise ValueError(f"La ruta no es un directorio: {root}")

        modules: list[ModuleInfo] = []
        unverified: list[str] = []
        for path in _python_files(root):
            relative = path.relative_to(root).as_posix()
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=relative)
            except (OSError, UnicodeDecodeError, SyntaxError) as exc:
                unverified.append(f"{relative}: {type(exc).__name__}")
                continue
            modules.append(_module_info(tree, relative))

        symbols = [symbol for module in modules for symbol in module.symbols]
        imports = [name for module in modules for name in module.imports]
        entry_points = [module.path for module in modules if module.entry_point]
        facts: dict[str, object] = {
            "python_files_analyzed": len(modules),
            "symbols": len(symbols),
            "classes": sum(symbol.kind == "class" for symbol in symbols),
            "functions": sum(symbol.kind == "function" for symbol in symbols),
            "imports": len(imports),
            "entry_points": entry_points,
        }
        inferences = (
            (
                f"Se detectaron {len(entry_points)} entry point(s) explícitos."
                if entry_points
                else "No se detectaron entry points explícitos; el proyecto parece una librería o un piloto invocado por tests."
            ),
            "El mapa no resuelve llamadas dinámicas, imports condicionales ni comportamiento en runtime.",
        )
        return ProgramMap(
            root=str(root),
            language="Python",
            modules=tuple(sorted(modules, key=lambda module: module.path)),
            facts=facts,
            inferences=inferences,
            unverified=tuple(sorted(unverified)),
        )


def _python_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for current, directories, names in os.walk(root, followlinks=False):
        directories[:] = [name for name in directories if name not in IGNORED_DIRECTORIES]
        files.extend(Path(current) / name for name in names if name.endswith(".py"))
    return sorted(files)


def _module_info(tree: ast.Module, relative: str) -> ModuleInfo:
    imports: list[str] = []
    symbols: list[Symbol] = []
    entry_point = False

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.append("." * node.level + (node.module or ""))
        elif isinstance(node, ast.ClassDef):
            symbols.append(_symbol(node, "class", relative, node.name))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            symbols.append(_symbol(node, "function", relative, node.name))
        elif isinstance(node, ast.If) and _is_main_guard(node.test):
            entry_point = True

    return ModuleInfo(
        path=relative,
        imports=tuple(sorted(set(imports))),
        symbols=tuple(sorted(symbols, key=lambda symbol: (symbol.line, symbol.name))),
        entry_point=entry_point,
    )


def _symbol(node: ast.AST, kind: str, relative: str, name: str) -> Symbol:
    return Symbol(
        name=name,
        kind=kind,
        file=relative,
        line=getattr(node, "lineno", 1),
        end_line=getattr(node, "end_lineno", getattr(node, "lineno", 1)),
    )


def _is_main_guard(test: ast.expr) -> bool:
    return (
        isinstance(test, ast.Compare)
        and isinstance(test.left, ast.Name)
        and test.left.id == "__name__"
        and len(test.comparators) == 1
        and isinstance(test.comparators[0], ast.Constant)
        and test.comparators[0].value == "__main__"
    )
