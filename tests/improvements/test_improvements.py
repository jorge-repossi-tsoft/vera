from pathlib import Path

from improvements import ImprovementAnalyzer, LowRiskImprovementVerifier


ROOT = Path(__file__).parents[2]
PILOT = ROOT / "project-pilot"


def test_analyzer_reports_observed_metrics_and_separate_proposals() -> None:
    report = ImprovementAnalyzer().analyze(PILOT)

    assert report.static_metrics["python_files"] == 6
    assert report.static_metrics["non_empty_lines"] > 0
    assert len(report.proposals) == 4
    assert {proposal.status for proposal in report.proposals} == {"proposed"}
    assert len(report.benchmarks["results"]) == 3
    assert "no representa" in report.inferences[0]


def test_low_risk_change_is_verified_only_in_discardable_copy() -> None:
    original = (PILOT / "src/pilot_app/__init__.py").read_text(encoding="utf-8")

    result = LowRiskImprovementVerifier().verify(PILOT)

    assert result.status == "verified"
    assert result.return_code == 0
    assert result.source_unchanged is True
    assert result.workspace_discarded is True
    assert result.security_boundary is False
    assert (PILOT / "src/pilot_app/__init__.py").read_text(encoding="utf-8") == original


def test_improvement_contract_exists() -> None:
    contract = ROOT / "improvements" / "contracts" / "report.schema.json"

    assert contract.is_file()
    assert '"ImprovementReport"' in contract.read_text(encoding="utf-8")
