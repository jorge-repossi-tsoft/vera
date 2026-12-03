"""Benchmarks pequeños y reproducibles para el proyecto piloto."""

from __future__ import annotations

import platform
import statistics
import time
import tracemalloc
from dataclasses import asdict, dataclass
from decimal import Decimal
from typing import Callable

from pilot_app.orders import OrderLine, calculate_total


@dataclass(frozen=True)
class BenchmarkResult:
    name: str
    input_size: int
    repetitions: int
    samples_ms: tuple[float, ...]
    median_ms: float
    min_ms: float
    max_ms: float
    peak_memory_bytes: int
    environment: dict[str, str]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class BenchmarkRunner:
    def __init__(self, repetitions: int = 7) -> None:
        if repetitions < 3:
            raise ValueError("Se requieren al menos 3 repeticiones")
        self.repetitions = repetitions

    def order_total(self, input_size: int) -> BenchmarkResult:
        if input_size <= 0:
            raise ValueError("input_size debe ser positivo")
        lines = [
            OrderLine(f"SKU-{index}", Decimal("12.50"), 1)
            for index in range(input_size)
        ]
        samples: list[float] = []
        peak_memory = 0
        for _ in range(self.repetitions):
            tracemalloc.start()
            started = time.perf_counter_ns()
            calculate_total(lines)
            elapsed_ms = (time.perf_counter_ns() - started) / 1_000_000
            _, current_peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            samples.append(round(elapsed_ms, 6))
            peak_memory = max(peak_memory, current_peak)
        return BenchmarkResult(
            name="calculate_total",
            input_size=input_size,
            repetitions=self.repetitions,
            samples_ms=tuple(samples),
            median_ms=round(statistics.median(samples), 6),
            min_ms=round(min(samples), 6),
            max_ms=round(max(samples), 6),
            peak_memory_bytes=peak_memory,
            environment={
                "python": platform.python_version(),
                "platform": platform.platform(),
            },
        )

    def growth_summary(self, sizes: tuple[int, ...] = (1, 10, 100)) -> dict[str, object]:
        results = tuple(self.order_total(size) for size in sizes)
        baseline = results[0].median_ms
        largest = results[-1].median_ms
        return {
            "name": "calculate_total",
            "results": [result.to_dict() for result in results],
            "observed_ratio_largest_to_smallest": (
                round(largest / baseline, 4) if baseline > 0 else None
            ),
            "interpretation": "observed benchmark only; no production capacity claim",
        }
