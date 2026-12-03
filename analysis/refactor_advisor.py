"""Evidence-backed refactor advice for large-file quality findings.

This module never edits the analyzed project. It produces a structured,
illustrative proposal for a later evidence-detail consumer.
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path
from typing import Any


def build_large_file_refactor_advisor(
    root: Path,
    relative_path: str,
    stack: str | dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a non-applied refactor proposal for one large source file."""
    path = root / relative_path
    source = _read_source(path)
    stack_family = _detect_stack(root, path, source, stack)
    symbols = _symbols(path, source)
    signals = _signals(source, stack_family)
    candidate_files = _candidate_files(relative_path, stack_family)

    return {
        "kind": "large_file_refactor",
        "status": "proposed",
        "applied": False,
        "stack": stack_family,
        "summary": _summary(stack_family, relative_path),
        "observations": {
            "file": relative_path,
            "lines": len(source.splitlines()),
            "symbols": symbols,
            "signals": signals,
        },
        "plan": _plan(relative_path, signals),
        "candidate_files": candidate_files,
        "separation_criterion": _separation_criterion(stack_family),
        "example": _example(relative_path, stack_family, candidate_files, signals),
        "verification": _verification(stack_family),
        "note": "Illustrative proposal only: VERA did not apply or verify this refactor.",
    }


def _read_source(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def _detect_stack(root: Path, path: Path, source: str, stack: str | dict[str, Any] | None) -> str:
    explicit = _stack_text(stack)
    suffix = path.suffix.lower()
    package = _package_metadata(root)
    dependencies = set(package.get("dependencies", {})) | set(package.get("devDependencies", {}))
    dependency_names = {str(item).lower() for item in dependencies}
    has_react = bool({"react", "react-dom", "next"} & dependency_names)
    has_jsx = bool(re.search(r"</?[A-Za-z][^>]*>|\buse(State|Effect|Memo|Callback)\s*\(", source))

    if "react" in explicit or "next" in explicit or (suffix in {".tsx", ".jsx"} and (has_react or has_jsx)):
        return "react-typescript" if suffix in {".ts", ".tsx"} or "typescript" in explicit else "react-javascript"
    if "python" in explicit or suffix == ".py":
        return "python"
    if any(token in explicit for token in ("node", "javascript", "js", "typescript")) or suffix in {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx"}:
        return "node-javascript"
    if any((root / name).is_file() for name in ("pyproject.toml", "setup.py", "requirements.txt")):
        return "python"
    return "generic"


def _stack_text(stack: str | dict[str, Any] | None) -> str:
    if isinstance(stack, str):
        return stack.lower()
    if isinstance(stack, dict):
        values = [stack.get("primary", "")]
        values.extend(item.get("id", "") for item in stack.get("stacks", []) if isinstance(item, dict))
        return " ".join(str(value).lower() for value in values)
    return ""


def _package_metadata(root: Path) -> dict[str, Any]:
    try:
        data = json.loads((root / "package.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _symbols(path: Path, source: str) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".py":
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return []
        return [
            {"name": node.name, "kind": "class" if isinstance(node, ast.ClassDef) else "function", "line": node.lineno}
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        ]

    pattern = re.compile(
        r"(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)|"
        r"(?:export\s+)?(?:const|let)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\(|"
        r"(?:export\s+)?class\s+([A-Za-z_$][\w$]*)"
    )
    symbols: list[dict[str, Any]] = []
    for line, text in enumerate(source.splitlines(), start=1):
        match = pattern.search(text)
        if match:
            name = next(value for value in match.groups() if value)
            symbols.append({"name": name, "kind": "class" if "class" in text else "function", "line": line})
    return symbols


def _signals(source: str, stack: str) -> list[str]:
    checks = {
        "react-typescript": [
            (r"<[/A-Za-z]", "JSX rendering"),
            (r"\buse(State|Effect|Memo|Callback)\s*\(", "UI state or effects"),
            (r"\b(fetch|axios)\b", "HTTP access"),
            (r"\b(on[A-Z]\w*)\s*=", "UI events"),
        ],
        "react-javascript": [
            (r"<[/A-Za-z]", "JSX rendering"),
            (r"\buse(State|Effect|Memo|Callback)\s*\(", "UI state or effects"),
            (r"\b(fetch|axios)\b", "HTTP access"),
        ],
        "python": [
            (r"^\s*(async\s+)?def\s+", "Python functions"),
            (r"^\s*class\s+", "Python classes"),
            (r"\b(requests|httpx|urllib)\b", "HTTP access"),
            (r"\b(sqlalchemy|sqlite3|psycopg|django)\b", "persistence"),
        ],
        "node-javascript": [
            (r"\b(express|koa|fastify|router)\b", "routes or server"),
            (r"\b(fetch|axios)\b", "HTTP access"),
            (r"\b(prisma|sequelize|mongoose|knex)\b", "persistence"),
            (r"\bprocess\.env\b|\bconfig\b", "configuration"),
        ],
    }
    found = [label for pattern, label in checks.get(stack, []) if re.search(pattern, source, re.IGNORECASE | re.MULTILINE)]
    return found or ["multiple potential responsibilities; confirm with the project flow"]


def _candidate_files(relative_path: str, stack: str) -> list[dict[str, str]]:
    source = Path(relative_path)
    directory = source.parent
    name = source.stem if source.stem != "index" else (source.parent.name or "Feature")
    pascal = name[:1].upper() + name[1:]
    base = directory / name

    if stack in {"react-typescript", "react-javascript"}:
        extension = ".tsx" if stack == "react-typescript" else ".jsx"
        files = [
            (base.with_name(f"{pascal}View{extension}"), "presentation and composition component"),
            (base.with_name(f"use{pascal}.ts"), "state, effects and lifecycle hook"),
            (base.with_name(f"{name}Service.ts"), "API access and data transformation"),
        ]
    elif stack == "python":
        files = [
            (base.with_name(f"{name}_service.py"), "use cases and coordination"),
            (base.with_name(f"{name}_io.py"), "I/O, persistence or integrations"),
            (base.with_name(f"{name}_models.py"), "data structures and validation"),
        ]
    elif stack == "node-javascript":
        files = [
            (base.with_name(f"{name}.service.js"), "business rules and use cases"),
            (base.with_name(f"{name}.controller.js"), "HTTP input/output adaptation"),
            (base.with_name(f"{name}.repository.js"), "persistence or external providers"),
        ]
    else:
        files = [
            (base.with_name(f"{name}_core{source.suffix}"), "cohesive business rules"),
            (base.with_name(f"{name}_io{source.suffix}"), "inputs, outputs and integrations"),
        ]

    return [{"path": path.as_posix(), "status": "proposed", "responsibility": role} for path, role in files]


def _plan(relative_path: str, signals: list[str]) -> list[str]:
    return [
        f"Preserve {relative_path} as the entry point while measuring its public contracts.",
        f"Separate observed responsibilities: {', '.join(signals)}.",
        "Extract one responsibility per candidate file without changing behavior in the first step.",
        "Move pure functions first and keep UI, HTTP, persistence and other adapters at the edges.",
        "Update imports and add contract tests before removing code from the original file.",
    ]


def _separation_criterion(stack: str) -> str:
    if stack in {"react-typescript", "react-javascript"}:
        return "Separate by responsibility and lifecycle: the component renders, the hook coordinates state/effects, and the service talks to APIs. One file should not mix all three layers."
    if stack == "python":
        return "Separate by responsibility and dependency: pure functions and models stay isolated; I/O, persistence and integrations remain in adapter modules."
    if stack == "node-javascript":
        return "Separate by input boundary: controller/router adapts requests, service contains business rules, and repository encapsulates persistence or external providers."
    return "Separate by cohesion: each module should have one main reason to change and explicit dependencies on the original file."


def _example(relative_path: str, stack: str, candidate_files: list[dict[str, str]], signals: list[str]) -> dict[str, Any]:
    snippets = {
        "react-typescript": "const data = useFeature(); return <FeatureView data={data} />;",
        "react-javascript": "const data = useFeature(); return <FeatureView data={data} />;",
        "python": "def run(request):\n    data = service.load(request)\n    return presenter.render(data)",
        "node-javascript": "router.get('/', controller.list);\n// controller delegates rules to service and data to repository",
        "generic": "result = core.compute(input)\nreturn io.write(result)",
    }
    return {
        "type": "illustrative_only",
        "before": f"{relative_path} concentrates {', '.join(signals)} in one file.",
        "after": [{"file": item["path"], "role": item["responsibility"]} for item in candidate_files],
        "snippet": snippets[stack],
        "disclaimer": "The snippet is a target example; it is not applied or compiled code.",
    }


def _summary(stack: str, relative_path: str) -> str:
    labels = {
        "react-typescript": "React/TypeScript",
        "react-javascript": "React/JavaScript",
        "python": "Python",
        "node-javascript": "Node/JavaScript",
        "generic": "unclassified stack",
    }
    return f"Refactor proposal for {relative_path} using {labels[stack]}: separate responsibilities without automatic changes."


def _verification(stack: str) -> list[str]:
    checks = ["Compare public API and imports before/after.", "Run module tests and repeat the analysis."]
    if stack in {"react-typescript", "react-javascript"}:
        return checks + ["Run lint, typecheck and build; review the flow in a browser."]
    if stack == "python":
        return checks + ["Run pytest and review circular imports."]
    if stack == "node-javascript":
        return checks + ["Run tests, lint and the package build."]
    return checks + ["Run the project's verifier and integration test."]
