"""Persistencia SQLite de corridas y lecturas del dashboard."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    started_at TEXT NOT NULL,
    finished_at TEXT NOT NULL,
    status TEXT NOT NULL,
    source_root TEXT NOT NULL,
    snapshot_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS metrics (
    run_id TEXT NOT NULL,
    metric_id TEXT NOT NULL,
    label TEXT NOT NULL,
    value REAL,
    unit TEXT,
    formula TEXT NOT NULL,
    source TEXT NOT NULL,
    period TEXT NOT NULL,
    denominator REAL,
    PRIMARY KEY (run_id, metric_id),
    FOREIGN KEY (run_id) REFERENCES runs(run_id)
);
CREATE TABLE IF NOT EXISTS evidence (
    evidence_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    source TEXT NOT NULL,
    location TEXT,
    payload_json TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES runs(run_id)
);
CREATE INDEX IF NOT EXISTS idx_runs_finished_at ON runs(finished_at);
CREATE INDEX IF NOT EXISTS idx_metrics_metric_id ON metrics(metric_id);
"""


class MetricStore:
    """Small append-only read model for local, reproducible analysis runs."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(SCHEMA)

    def save_snapshot(self, snapshot: dict[str, Any]) -> None:
        self.initialize()
        run = snapshot["run"]
        with self._connect() as connection:
            connection.execute(
                """INSERT OR REPLACE INTO runs
                (run_id, started_at, finished_at, status, source_root, snapshot_json)
                VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    run["run_id"],
                    run["started_at"],
                    run["finished_at"],
                    run["status"],
                    run["source_root"],
                    json.dumps(snapshot, ensure_ascii=False),
                ),
            )
            connection.execute("DELETE FROM metrics WHERE run_id = ?", (run["run_id"],))
            for metric in snapshot["metrics"]:
                connection.execute(
                    """INSERT INTO metrics
                    (run_id, metric_id, label, value, unit, formula, source, period, denominator)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        run["run_id"],
                        metric["id"],
                        metric["label"],
                        metric.get("value"),
                        metric.get("unit"),
                        metric["formula"],
                        metric["source"],
                        metric["period"],
                        metric.get("denominator"),
                    ),
                )
            connection.execute("DELETE FROM evidence WHERE run_id = ?", (run["run_id"],))
            for item in snapshot["evidence"]:
                connection.execute(
                    """INSERT OR REPLACE INTO evidence
                    (evidence_id, run_id, kind, title, source, location, payload_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        item["id"],
                        run["run_id"],
                        item["kind"],
                        item["title"],
                        item["source"],
                        item.get("location"),
                        json.dumps(item.get("payload", {}), ensure_ascii=False),
                    ),
                )

    def latest_snapshot(self) -> dict[str, Any] | None:
        self.initialize()
        with self._connect() as connection:
            row = connection.execute(
                "SELECT snapshot_json FROM runs ORDER BY finished_at DESC LIMIT 1"
            ).fetchone()
        return json.loads(row[0]) if row else None

    def snapshot(self, run_id: str) -> dict[str, Any] | None:
        self.initialize()
        with self._connect() as connection:
            row = connection.execute(
                "SELECT snapshot_json FROM runs WHERE run_id = ?", (run_id,)
            ).fetchone()
        return json.loads(row[0]) if row else None

    def run_count(self) -> int:
        self.initialize()
        with self._connect() as connection:
            return int(connection.execute("SELECT COUNT(*) FROM runs").fetchone()[0])

    def clear(self) -> int:
        """Elimina todas las corridas y sus lecturas derivadas, no proyectos fuente."""
        self.initialize()
        with self._connect() as connection:
            count = int(connection.execute("SELECT COUNT(*) FROM runs").fetchone()[0])
            connection.execute("DELETE FROM evidence")
            connection.execute("DELETE FROM metrics")
            connection.execute("DELETE FROM runs")
        return count

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

