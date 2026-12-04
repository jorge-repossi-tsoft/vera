import json
from pathlib import Path

from dashboard.benchmark_execution import _parse_metrics, compare_benchmark_results, execute_benchmark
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
    assert detected["benchmark_commands"][0]["entrypoint"] == "scripts/benchmark.js"
    assert detected["benchmark_commands"][0]["config_file"] == "package.json"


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


def test_metrics_contract_preserves_source_workload_and_missing_values() -> None:
    parsed = _parse_metrics(
        'VERA_BENCHMARK_JSON {"workload_type":"real","workload_name":"search","target":"orders.csv",'
        '"inputs":[10,100],"results":[{"input_size":10,"median_ms":2.5}],"errors":0}\n'
    )

    assert parsed["status"] == "reported"
    assert parsed["workload"] == {
        "kind": "real",
        "declared": True,
        "name": "search",
        "target": "orders.csv",
    }
    assert parsed["metric_sources"] == {
        "errors": "VERA_BENCHMARK_JSON",
        "results.input_size": "VERA_BENCHMARK_JSON",
        "results.median_ms": "VERA_BENCHMARK_JSON",
    }
    assert parsed["throughput"] is None
    assert parsed["results"] == [{"input_size": 10, "median_ms": 2.5}]


def test_completed_without_metrics_is_a_warning_not_a_measurement(tmp_path: Path) -> None:
    (tmp_path / "benchmark.py").write_text("print('finished')\n", encoding="utf-8")
    snapshot = {
        "run": {"source_root": str(tmp_path)},
        "benchmarks": [{"id": "benchmark", "entrypoint": "benchmark.py", "runtime": "python", "status": "detected_not_executed"}],
    }

    result = execute_benchmark(snapshot, "benchmark")

    assert result["measurement_status"] == "completed_without_metrics"
    assert result["measurement_quality"] == "warning"
    assert result["metrics"]["results"] == []
    assert result["warnings"]
    assert result["next_action"]


def test_comparison_only_uses_compatible_declared_workloads() -> None:
    previous = {
        "benchmark_id": "benchmark",
        "finished_at": "2026-12-04T10:00:00Z",
        "measurement_status": "completed",
        "workload": {"kind": "synthetic"},
        "metrics": {"status": "reported", "throughput": 10, "p95_ms": 20},
    }
    current = {
        "benchmark_id": "benchmark",
        "measurement_status": "completed",
        "workload": {"kind": "synthetic"},
        "metrics": {"status": "reported", "throughput": 12, "p95_ms": 25},
    }

    comparison = compare_benchmark_results([previous], current)

    assert comparison["status"] == "comparable"
    assert comparison["metrics"]["throughput"]["variation_percent"] == 20.0

    unknown = {**current, "workload": {"kind": "unknown"}}
    assert compare_benchmark_results([previous], unknown)["status"] == "not_comparable"


def test_invalid_metric_types_are_not_presented_as_measurements() -> None:
    parsed = _parse_metrics('VERA_BENCHMARK_JSON {"throughput":"fast","errors":null}\n')

    assert parsed["status"] == "invalid_metrics"
    assert "throughput debe ser numérico o null." in parsed["warnings"]
