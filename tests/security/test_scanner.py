import json
from pathlib import Path

from security import SecurityScanner


def test_scanner_redacts_secrets_and_finds_dangerous_patterns() -> None:
    root = Path(__file__).parent / "fixtures"

    report = SecurityScanner().scan(root)
    evidence = "\n".join(finding.evidence for finding in report.findings)
    categories = {finding.category for finding in report.findings}

    assert len(report.findings) >= 6
    assert "a1b2c3d4e5f6g7h8" not in report.to_json()
    assert "[REDACTED]" in evidence
    assert "security" in categories
    assert "configuration" in categories
    assert all(finding.status == "suspected" for finding in report.findings)


def test_placeholders_do_not_create_secret_findings() -> None:
    root = Path(__file__).parent / "fixtures"

    report = SecurityScanner().scan(root / "clean_sample.py")

    assert report.findings == ()


def test_dependency_inventory_is_local_and_does_not_claim_cves(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        """[project]\nname = 'sample'\ndependencies = ['requests>=2']\n\n[project.optional-dependencies]\ntest = ['pytest>=8']\n\n[build-system]\nrequires = ['setuptools>=68']\n""",
        encoding="utf-8",
    )

    report = SecurityScanner().scan(tmp_path)

    assert {item["name"] for item in report.dependency_inventory} == {
        "requests>=2",
        "pytest>=8 [optional:test]",
        "setuptools>=68",
    }
    assert all(item["advisory_status"] == "not_checked" for item in report.dependency_inventory)


def test_dependency_inventory_reads_node_package_json_without_claiming_cves(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps({"dependencies": {"react": "18.3.1"}, "devDependencies": {"vitest": "2.0.0"}}),
        encoding="utf-8",
    )

    report = SecurityScanner().scan(tmp_path)

    assert {item["name"] for item in report.dependency_inventory} == {"react@18.3.1", "vitest@2.0.0"}
    assert all(item["advisory_status"] == "not_checked" for item in report.dependency_inventory)
    assert any("advisories" in limitation for limitation in report.limitations)


def test_project_pilot_has_no_local_security_findings() -> None:
    report = SecurityScanner().scan(Path("project-pilot"))

    assert report.findings == ()
    assert report.dependency_inventory
    assert all(".venv/" not in path for path in report.scanned_files)
