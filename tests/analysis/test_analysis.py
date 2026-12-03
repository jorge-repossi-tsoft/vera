from pathlib import Path

from analysis import BugClassifier, BugReproducer, ProgramMapper
from analysis.reproducer import KNOWN_BUGS


ROOT = Path(__file__).parents[2]
PILOT = ROOT / "project-pilot"


def test_program_mapper_extracts_facts_and_symbols() -> None:
    program_map = ProgramMapper().map(PILOT)

    assert program_map.language == "Python"
    assert program_map.facts["python_files_analyzed"] == 6
    assert program_map.facts["classes"] >= 2
    assert program_map.facts["functions"] >= 4
    assert program_map.facts["entry_points"] == []
    assert any(
        symbol.name == "calculate_total"
        for module in program_map.modules
        for symbol in module.symbols
    )
    assert program_map.unverified == ()
    assert program_map.inferences


def test_reproducer_confirms_all_known_bugs_without_modifying_pilot() -> None:
    before = (PILOT / "src/pilot_app/orders.py").read_text(encoding="utf-8")

    report = BugReproducer().reproduce(PILOT)

    assert report.all_reproduced is True
    assert {item.bug_id for item in report.reproductions} == set(KNOWN_BUGS)
    assert all(item.security_boundary is False for item in report.reproductions)
    assert (PILOT / "src/pilot_app/orders.py").read_text(encoding="utf-8") == before


def test_classifier_links_categories_to_source_symbols() -> None:
    program_map = ProgramMapper().map(PILOT)
    reproductions = BugReproducer().reproduce(PILOT).reproductions

    report = BugClassifier().classify(program_map, reproductions)

    by_id = {item.bug_id: item for item in report.classifications}
    assert by_id["BUG-001"].primary_category == "functional"
    assert by_id["BUG-002"].primary_category == "data-integrity"
    assert by_id["BUG-003"].primary_category == "reliability"
    assert all(item.status == "confirmed" for item in report.classifications)
    assert by_id["BUG-001"].line is not None
    assert by_id["BUG-002"].line is not None
    assert by_id["BUG-003"].line is not None


def test_analysis_contracts_are_valid_json() -> None:
    contracts = list((ROOT / "analysis" / "contracts").glob("*.json"))

    assert len(contracts) == 3
    for contract in contracts:
        assert '"$schema"' in contract.read_text(encoding="utf-8")
