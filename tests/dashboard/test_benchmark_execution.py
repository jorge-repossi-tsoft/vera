import json
from pathlib import Path

from dashboard.benchmark_execution import _parse_metrics, execute_benchmark
from dashboard.project_analysis import detect_stack


def test_detect_stack_finds_declared_node_benchmark(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps({"scripts": {"benchmark": "node scripts/benchmark.js", "test": "vitest"}}),
        encoding="utf-8",
    )

    detected = detect_stack(tmp_path)

    assert len(detected["benchmark_commands"]) == 1
    assert detected["benchmark_commands"][0]["script"] == "benchmark"
    assert detected["benchmark_commands"][0]["status"] == "detected_not_executed"


def test_execute_python_benchmark_in_discarded_copy_and_parse_metrics(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[project]\nname='fixture'\n", encoding="utf-8")
    (tmp_path / "benchmark.py").write_text(
        "print('VERA_BENCHMARK_JSON {\\\"results\\\":[{\\\"input_size\\\":10,\\\"median_ms\\\":1.25,\\\"peak_memory_bytes\\\":100}],\\\"throughput\\\":8.5,\\\"errors\\\":0,\\\"p95_ms\\\":2.3}')\n",
        encoding="utf-8",
    )
    snapshot = {
        "run": {"source_root": str(tmp_path)},
        "benchmarks": [
            {
                "id": "python-.-benchmark-benchmark.py",
                "entrypoint": "benchmark.py",
                "cwd": ".",
                "runtime": "python",
                "status": "detected_not_executed",
            }
        ],
    }

    result = execute_benchmark(snapshot, "python-.-benchmark-benchmark.py")

    assert result["status"] == "completed"
    assert result["measurement_status"] == "completed"
    assert result["metrics"]["status"] == "reported"
    assert result["metrics"]["throughput"] == 8.5
    assert result["metrics"]["results"][0]["median_ms"] == 1.25
    assert result["workspace_discarded"] is True
    assert result["security_boundary"] is False


def test_missing_benchmark_metrics_are_not_invented() -> None:
    parsed = _parse_metrics("benchmark finished in 12ms\n")

    assert parsed == {"status": "completed_without_metrics", "results": []}
