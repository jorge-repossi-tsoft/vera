import json
from pathlib import Path

from analysis.quality import QualityAnalyzer
from analysis.web_mapper import WebMapper
from security.scanner import SecurityScanner


def test_web_mapper_detects_routes_scripts_and_ignores_generated_output(tmp_path: Path) -> None:
    (tmp_path / "app" / "dashboard").mkdir(parents=True)
    (tmp_path / "app" / "api" / "health").mkdir(parents=True)
    (tmp_path / ".next" / "server").mkdir(parents=True)
    (tmp_path / "app" / "dashboard" / "page.tsx").write_text(
        "export default function Dashboard() { return <img src='/logo.png' /> }\n",
        encoding="utf-8",
    )
    (tmp_path / "app" / "api" / "health" / "route.ts").write_text(
        "export function GET() { return Response.json({ ok: true }) }\n",
        encoding="utf-8",
    )
    (tmp_path / ".next" / "server" / "generated.js").write_text("eval(userInput)\n", encoding="utf-8")
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"test": "vitest", "lint": "eslint ."}}), encoding="utf-8")

    mapped = WebMapper().map(tmp_path)

    assert {item["path"] for item in mapped.routes} == {"/dashboard", "/api/health"}
    assert {item["path"] for item in mapped.api_endpoints} == {"/api/health"}
    assert {item["name"] for item in mapped.scripts} == {"test", "lint"}
    assert all(".next/" not in item.path for item in mapped.files)


def test_quality_and_security_keep_candidates_explicit(tmp_path: Path) -> None:
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "page.tsx").write_text(
        "export default function Page() { return <img src='/logo.png' /> }\n// TODO: revisar flujo\n",
        encoding="utf-8",
    )
    (tmp_path / ".next").mkdir()
    (tmp_path / ".next" / "generated.js").write_text("eval(userInput)\n", encoding="utf-8")

    mapped = WebMapper().map(tmp_path)
    quality = QualityAnalyzer().analyze(tmp_path, mapped)
    security = SecurityScanner().scan(tmp_path)

    assert quality["usability"]
    assert quality["quality"]
    assert all(item["status"] == "candidate" for item in quality["findings"])
    assert security.findings == ()


def test_todo_markers_only_come_from_comments_and_improvements_are_actionable(tmp_path: Path) -> None:
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "settings.py").write_text(
        'label = "Mostrar Todo: CTOs"\n# TODO: definir el origen de esta configuración\n',
        encoding="utf-8",
    )

    quality = QualityAnalyzer().analyze(tmp_path, WebMapper().map(tmp_path))

    markers = [item for item in quality["findings"] if item["title"] == "Marcador de deuda técnica"]
    assert len(markers) == 1
    improvement = quality["improvements"][0]
    assert improvement["source_line"] == 2
    assert "criterio de cierre" in improvement["change"]
    assert improvement["recommendation"] == improvement["change"]
    assert len(improvement["verification"]) >= 2


def test_program_graph_resolves_aliases_and_does_not_call_screen_entrypoint_orphan(tmp_path: Path) -> None:
    (tmp_path / "src" / "screens" / "Oferta").mkdir(parents=True)
    (tmp_path / "src" / "components").mkdir(parents=True)
    (tmp_path / "tsconfig.json").write_text(json.dumps({"compilerOptions": {"baseUrl": ".", "paths": {"@/*": ["src/*"]}}}), encoding="utf-8")
    (tmp_path / "src" / "screens" / "Oferta" / "index.ts").write_text("export const Oferta = () => null\n", encoding="utf-8")
    (tmp_path / "src" / "components" / "OfertaLink.tsx").write_text("import { Oferta } from '@/screens/Oferta'\nexport const OfertaLink = Oferta\n", encoding="utf-8")

    mapped = WebMapper().map(tmp_path)
    quality = QualityAnalyzer().analyze(tmp_path, mapped)

    orphan_files = {item["file"] for item in quality["quality"] if item["category"] == "maintainability"}
    assert "src/screens/Oferta/index.ts" not in orphan_files
    assert "graph" in quality
    assert quality["graph"]["references"]["src/components/OfertaLink.tsx"] == ["src/screens/Oferta/index.ts"]


def test_pages_route_detection_accepts_source_suffixes(tmp_path: Path) -> None:
    page = tmp_path / "pages" / "index.tsx"
    page.parent.mkdir()
    page.write_text("export default function Page() { return null }\n", encoding="utf-8")

    mapped = WebMapper().map(tmp_path)

    assert mapped.routes[0]["file"] == "pages/index.tsx"
