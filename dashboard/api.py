"""API HTTP local de solo lectura para el dashboard."""

from __future__ import annotations

import json
import hashlib
import shutil
import re
import threading
import uuid
from datetime import datetime, timezone
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from pathlib import PurePosixPath
from urllib.parse import parse_qs, urlparse

from .check_execution import CheckExecutionError, execute_check, prepare_dependencies_and_execute_check
from .benchmark_execution import BenchmarkExecutionError, compare_benchmark_results, execute_benchmark
from .exports import render_export
from .project_analysis import ProjectInputError, build_project_snapshot, persist_project_snapshot
from .runtime_execution import RuntimeExecutionError, execute_runtime, prepare_dependencies_and_execute_runtime
from .store import MetricStore
from integrations.remote_repositories import RemoteIntegrationError, analyze_remote, list_branches, list_projects, provider_statuses


ROOT = Path(__file__).resolve().parents[1]
STORE = MetricStore(ROOT / "dashboard" / "data" / "metrics.sqlite3")
JOBS: dict[str, dict[str, object]] = {}
JOBS_LOCK = threading.Lock()
UPLOAD_ROOT = ROOT / "dashboard" / "data" / "uploads"
DASHBOARD_JSON = ROOT / "dashboard" / "data" / "dashboard.json"
REMOTE_ANALYSIS_JSON = ROOT / "dashboard" / "data" / "remote-analysis.json"
MAX_UPLOAD_BYTES = 128 * 1024 * 1024
IGNORED_UPLOAD_PARTS = {".git", ".venv", "node_modules", "__pycache__", ".pytest_cache", "dist", "build"}


class DashboardHandler(BaseHTTPRequestHandler):
    server_version = "VERA-Dashboard/0.1"

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            self._json({"status": "ok", "runs": STORE.run_count()})
            return
        if parsed.path in {"/api/dashboard", "/api/summary"}:
            snapshot = STORE.latest_snapshot()
            if snapshot is None:
                self._json({"error": "No hay corridas almacenadas"}, status=404)
            else:
                _reconcile_execution_records(snapshot)
                persist_project_snapshot(snapshot)
                self._json(snapshot)
            return
        if parsed.path == "/api/integrations/providers":
            self._json({"providers": provider_statuses()})
            return
        if parsed.path.startswith("/api/integrations/") and parsed.path.endswith("/projects"):
            provider_name = parsed.path.strip("/").split("/")[2]
            try:
                self._json({"projects": list_projects(provider_name)})
            except RemoteIntegrationError as exc:
                self._json({"error": str(exc), "code": exc.code}, status=exc.status)
            return
        if parsed.path.startswith("/api/integrations/") and parsed.path.endswith("/branches"):
            provider_name = parsed.path.strip("/").split("/")[2]
            project = parse_qs(parsed.query).get("project", [""])[0]
            try:
                self._json({"branches": list_branches(provider_name, project)})
            except RemoteIntegrationError as exc:
                self._json({"error": str(exc), "code": exc.code}, status=exc.status)
            return
        if parsed.path == "/api/remote-analysis":
            if REMOTE_ANALYSIS_JSON.is_file():
                try:
                    remote_snapshot = _enrich_remote_snapshot(json.loads(REMOTE_ANALYSIS_JSON.read_text(encoding="utf-8")))
                    _persist_remote_analysis(remote_snapshot)
                    self._json(remote_snapshot)
                except (OSError, json.JSONDecodeError):
                    self._json({"error": "No se pudo leer el análisis remoto almacenado."}, status=500)
            else:
                self._json({"error": "No hay análisis remoto almacenado."}, status=404)
            return
        if parsed.path.startswith("/api/analyses/") and parsed.path.endswith("/export"):
            self._handle_export(parsed)
            return
        if parsed.path.startswith("/api/analyses/"):
            job_id = parsed.path.rsplit("/", 1)[-1]
            with JOBS_LOCK:
                job = JOBS.get(job_id)
            if job is None:
                self._json({"error": "Análisis no encontrado"}, status=404)
            else:
                self._json(job)
            return
        self.send_error(404, "Ruta no encontrada")

    def do_DELETE(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/api/remote-analysis":
            try:
                payload = self._read_json()
                if payload.get("confirm") is not True:
                    raise ProjectInputError("La limpieza requiere confirm=true")
                if REMOTE_ANALYSIS_JSON.is_file():
                    REMOTE_ANALYSIS_JSON.unlink()
                self._json({"status": "cleared", "source_projects_touched": False})
            except (ProjectInputError, TypeError, json.JSONDecodeError) as exc:
                self._json({"error": str(exc)}, status=400)
            return
        if parsed.path != "/api/analyses":
            self.send_error(404, "Ruta no encontrada")
            return
        try:
            payload = self._read_json()
            if payload.get("confirm") is not True:
                raise ProjectInputError("La limpieza requiere confirm=true")
            with JOBS_LOCK:
                active = [job for job in JOBS.values() if job.get("status") in {"queued", "running"}]
            if active:
                raise ProjectInputError("No se puede limpiar mientras hay un análisis en curso")
            deleted_runs = STORE.clear()
            if DASHBOARD_JSON.is_file():
                DASHBOARD_JSON.unlink()
            remote_deleted = REMOTE_ANALYSIS_JSON.is_file()
            if remote_deleted:
                REMOTE_ANALYSIS_JSON.unlink()
            _clear_uploads()
            with JOBS_LOCK:
                JOBS.clear()
            self._json({"status": "cleared", "deleted_runs": deleted_runs, "remote_analysis_deleted": remote_deleted, "source_projects_touched": False})
        except (ProjectInputError, TypeError, json.JSONDecodeError) as exc:
            self._json({"error": str(exc)}, status=400)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/api/integrations/analyze":
            self._handle_remote_analysis()
            return
        if parsed.path == "/api/analyses/upload":
            self._handle_upload()
            return
        if parsed.path.startswith("/api/analyses/") and parsed.path.endswith("/checks"):
            self._handle_check(parsed.path)
            return
        if parsed.path.startswith("/api/analyses/") and parsed.path.endswith("/checks/prepare"):
            self._handle_check_prepare(parsed.path)
            return
        if parsed.path.startswith("/api/analyses/") and parsed.path.endswith("/benchmarks"):
            self._handle_benchmark(parsed.path)
            return
        if parsed.path.startswith("/api/analyses/") and parsed.path.endswith("/runtime"):
            self._handle_runtime(parsed.path)
            return
        if parsed.path.startswith("/api/analyses/") and parsed.path.endswith("/runtime/prepare"):
            self._handle_runtime_prepare(parsed.path)
            return
        if parsed.path != "/api/analyses":
            self.send_error(404, "Ruta no encontrada")
            return
        try:
            payload = self._read_json()
            project_path = payload.get("project_path")
            project_name = payload.get("project_name")
            if payload.get("run_tests"):
                self._json({"error": "run_tests requiere un adaptador aprobado; la primera corrida es estática"}, status=400)
                return
            job_id = uuid.uuid4().hex
            with JOBS_LOCK:
                JOBS[job_id] = _new_job(job_id, project_path)
            thread = threading.Thread(target=_run_analysis, args=(job_id, project_path, project_name), daemon=True)
            thread.start()
            self._json({"job_id": job_id, "status": "queued"}, status=202)
        except (ProjectInputError, TypeError, json.JSONDecodeError) as exc:
            self._json({"error": str(exc)}, status=400)

    def _handle_check(self, path: str) -> None:
        parts = path.strip("/").split("/")
        if len(parts) != 4 or parts[0:2] != ["api", "analyses"] or parts[3] != "checks":
            self.send_error(404, "Ruta de verificacion no encontrada")
            return
        try:
            payload = self._read_json()
            if payload.get("confirm") is not True:
                raise CheckExecutionError("La ejecucion requiere confirm=true")
            run_id = parts[2]
            snapshot = STORE.snapshot(run_id) or _load_remote_snapshot(run_id)
            if snapshot is None:
                raise CheckExecutionError("La corrida no existe")
            result = execute_check(snapshot, str(payload.get("check_id") or ""))
            snapshot.setdefault("checks_results", []).append(result)
            for check in snapshot.get("checks", []):
                if str(check.get("id")) == result["check_id"]:
                    check["status"] = result["status"]
                    check["result"] = result
                    break
            _reconcile_execution_records(snapshot)
            _persist_execution_snapshot(snapshot)
            self._json(result, status=200)
        except (CheckExecutionError, ProjectInputError, TypeError, json.JSONDecodeError) as exc:
            self._json({"error": str(exc)}, status=400)

    def _handle_check_prepare(self, path: str) -> None:
        parts = path.strip("/").split("/")
        if len(parts) != 5 or parts[0:2] != ["api", "analyses"] or parts[3:] != ["checks", "prepare"]:
            self.send_error(404, "Ruta de preparación de verificacion no encontrada")
            return
        try:
            payload = self._read_json()
            if payload.get("confirm") is not True:
                raise CheckExecutionError("La preparación de dependencias requiere confirm=true")
            snapshot = STORE.snapshot(parts[2]) or _load_remote_snapshot(parts[2])
            if snapshot is None:
                raise CheckExecutionError("La corrida no existe")
            result = prepare_dependencies_and_execute_check(snapshot, str(payload.get("check_id") or ""))
            snapshot.setdefault("checks_results", []).append(result)
            for check in snapshot.get("checks", []):
                if str(check.get("id")) == result["check_id"]:
                    check["status"] = result["status"]
                    check["result"] = result
                    break
            _reconcile_execution_records(snapshot)
            _persist_execution_snapshot(snapshot)
            self._json(result, status=200)
        except (CheckExecutionError, ProjectInputError, TypeError, ValueError, json.JSONDecodeError) as exc:
            self._json({"error": str(exc)}, status=400)

    def _handle_remote_analysis(self) -> None:
        try:
            payload = self._read_json()
            result = analyze_remote(str(payload.get("provider") or ""), str(payload.get("project") or ""), str(payload.get("base") or ""), str(payload.get("head") or ""), str(payload.get("project_name") or "") or None)
            _persist_remote_analysis(result)
            self._json(result, status=200)
        except RemoteIntegrationError as exc:
            self._json({"error": str(exc), "code": exc.code, "context": {key: payload.get(key) for key in ("provider", "project", "base", "head")}}, status=exc.status)
        except (TypeError, ValueError, OSError) as exc:
            self._json({"error": str(exc)}, status=400)

    def _handle_benchmark(self, path: str) -> None:
        parts = path.strip("/").split("/")
        if len(parts) != 4 or parts[0:2] != ["api", "analyses"] or parts[3] != "benchmarks":
            self.send_error(404, "Ruta de benchmark no encontrada")
            return
        try:
            payload = self._read_json()
            if payload.get("confirm") is not True:
                raise BenchmarkExecutionError("La ejecución del benchmark requiere confirm=true")
            run_id = parts[2]
            snapshot = STORE.snapshot(run_id) or _load_remote_snapshot(run_id)
            if snapshot is None:
                raise BenchmarkExecutionError("La corrida no existe")
            result = execute_benchmark(snapshot, str(payload.get("benchmark_id") or ""))
            history = snapshot.get("benchmark_results", [])
            result["comparison"] = compare_benchmark_results(history if isinstance(history, list) else [], result)
            snapshot.setdefault("benchmark_results", []).append(result)
            for benchmark in snapshot.get("benchmarks", []):
                if str(benchmark.get("id")) == result["benchmark_id"]:
                    benchmark["status"] = result["measurement_status"]
                    benchmark["result"] = result
                    benchmark["workload"] = result.get("workload", {"kind": "unknown", "declared": False})
                    benchmark["measurement_quality"] = result.get("measurement_quality", "warning")
                    benchmark["warnings"] = result.get("warnings", [])
                    benchmark["comparison"] = result.get("comparison", {"status": "not_available", "metrics": {}})
                    break
            _apply_benchmark_result(snapshot, result)
            _persist_execution_snapshot(snapshot)
            self._json(result, status=200)
        except (BenchmarkExecutionError, ProjectInputError, TypeError, ValueError, json.JSONDecodeError) as exc:
            self._json({"error": str(exc)}, status=400)

    def _handle_export(self, parsed) -> None:
        parts = parsed.path.strip("/").split("/")
        if len(parts) != 4 or parts[0:2] != ["api", "analyses"] or parts[3] != "export":
            self.send_error(404, "Ruta de exportación no encontrada")
            return
        output_format = parse_qs(parsed.query).get("format", ["md"])[0]
        snapshot = STORE.snapshot(parts[2]) or _load_remote_snapshot(parts[2])
        if snapshot is None:
            self._json({"error": "La corrida no existe"}, status=404)
            return
        try:
            body, content_type, extension = render_export(snapshot, output_format)
        except ValueError as exc:
            self._json({"error": str(exc)}, status=400)
            return
        run_id = str(snapshot.get("run", {}).get("run_id", parts[2])).replace("/", "-")
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Disposition", f'attachment; filename="vera-{run_id}.{extension}"')
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _handle_runtime(self, path: str) -> None:
        parts = path.strip("/").split("/")
        if len(parts) != 4 or parts[0:2] != ["api", "analyses"] or parts[3] != "runtime":
            self.send_error(404, "Ruta de runtime no encontrada")
            return
        try:
            payload = self._read_json()
            if payload.get("confirm") is not True:
                raise RuntimeExecutionError("La ejecución runtime requiere confirm=true")
            snapshot = STORE.snapshot(parts[2]) or _load_remote_snapshot(parts[2])
            if snapshot is None:
                raise RuntimeExecutionError("La corrida no existe")
            result = execute_runtime(snapshot, str(payload.get("service_id") or ""), float(payload.get("duration_seconds") or 8))
            snapshot.setdefault("runtime_results", []).append(result)
            for service in snapshot.get("runtime_services", []):
                if str(service.get("id")) == result["service_id"]:
                    service["status"] = result["status"]
                    service["result"] = result
                    break
            _refresh_execution_metrics(snapshot)
            _persist_execution_snapshot(snapshot)
            self._json(result, status=200)
        except (RuntimeExecutionError, ProjectInputError, TypeError, ValueError, json.JSONDecodeError) as exc:
            self._json({"error": str(exc)}, status=400)

    def _handle_runtime_prepare(self, path: str) -> None:
        parts = path.strip("/").split("/")
        if len(parts) != 5 or parts[0:2] != ["api", "analyses"] or parts[3:] != ["runtime", "prepare"]:
            self.send_error(404, "Ruta de preparación de runtime no encontrada")
            return
        try:
            payload = self._read_json()
            if payload.get("confirm") is not True:
                raise RuntimeExecutionError("La preparación de dependencias requiere confirm=true")
            snapshot = STORE.snapshot(parts[2]) or _load_remote_snapshot(parts[2])
            if snapshot is None:
                raise RuntimeExecutionError("La corrida no existe")
            result = prepare_dependencies_and_execute_runtime(snapshot, str(payload.get("service_id") or ""), float(payload.get("duration_seconds") or 8))
            snapshot.setdefault("runtime_results", []).append(result)
            for service in snapshot.get("runtime_services", []):
                if str(service.get("id")) == result["service_id"]:
                    service["status"] = result["status"]
                    service["result"] = result
                    break
            _refresh_execution_metrics(snapshot)
            _persist_execution_snapshot(snapshot)
            self._json(result, status=200)
        except (RuntimeExecutionError, ProjectInputError, TypeError, ValueError, json.JSONDecodeError) as exc:
            self._json({"error": str(exc)}, status=400)

    def _handle_upload(self) -> None:
        try:
            content_type = self.headers.get("Content-Type", "")
            if not content_type.startswith("multipart/form-data"):
                raise ProjectInputError("El upload debe usar multipart/form-data")
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_UPLOAD_BYTES:
                raise ProjectInputError("El proyecto seleccionado supera el límite de 128 MiB")
            raw = self.rfile.read(length)
            message = BytesParser(policy=policy.default).parsebytes(
                f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode() + raw
            )
            files: list[tuple[str, bytes]] = []
            project_name = "Proyecto cargado"
            for part in message.iter_parts():
                filename = part.get_filename()
                payload = part.get_payload(decode=True) or b""
                if filename:
                    files.append((filename, payload))
                elif part.get_param("name", header="content-disposition") == "project_name":
                    project_name = payload.decode("utf-8", errors="replace").strip() or project_name
            if not files:
                raise ProjectInputError("No se recibieron archivos de proyecto")
            upload_id = uuid.uuid4().hex
            upload_root = UPLOAD_ROOT / upload_id
            stored = _store_uploaded_files(upload_root, files)
            job_id = uuid.uuid4().hex
            with JOBS_LOCK:
                JOBS[job_id] = _new_job(job_id, f"uploaded:{upload_id}", files=stored)
            thread = threading.Thread(target=_run_analysis, args=(job_id, str(upload_root), project_name), daemon=True)
            thread.start()
            self._json({"job_id": job_id, "status": "queued", "project_name": project_name, "files": stored}, status=202)
        except (ProjectInputError, ValueError, TypeError) as exc:
            self._json({"error": str(exc)}, status=400)

    def _read_json(self) -> dict[str, object]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 16 * 1024:
            raise ProjectInputError("El cuerpo JSON es obligatorio y no puede superar 16 KiB")
        raw = self.rfile.read(length)
        try:
            decoded = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ProjectInputError("El cuerpo JSON debe estar codificado en UTF-8") from exc
        value = json.loads(decoded)
        if not isinstance(value, dict):
            raise ProjectInputError("El cuerpo debe ser un objeto JSON")
        return value

    def _json(self, payload: object, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        print(f"[dashboard-api] {self.address_string()} - {format % args}")


def main() -> None:
    port = 8765
    server = ThreadingHTTPServer(("127.0.0.1", port), DashboardHandler)
    print(f"VERA API listening on http://127.0.0.1:{port}")
    server.serve_forever()


def _run_analysis(job_id: str, project_path: object, project_name: object) -> None:
    _job_event(job_id, "Preparando", "Iniciando análisis en modo lectura", 0, 10)
    try:
        snapshot = build_project_snapshot(str(project_path), str(project_name) if project_name else None, progress=lambda phase, message, current, total: _job_event(job_id, phase, message, current, total))
        persist_project_snapshot(snapshot)
        _job_event(job_id, "Completado", "Corrida completada; preparando el dashboard", 10, 10)
        with JOBS_LOCK:
            JOBS[job_id].update({"status": "completed", "run_id": snapshot["run"]["run_id"], "project_id": snapshot["run"]["project_id"], "project_name": snapshot["run"]["project_name"]})
    except Exception as exc:  # keep the local job API observable
        _job_event(job_id, "Error", f"La corrida falló: {exc}", 0, 10, level="error")
        with JOBS_LOCK:
            JOBS[job_id].update({"status": "failed", "error": str(exc)})


def _new_job(job_id: str, project_path: object, **extra: object) -> dict[str, object]:
    return {"job_id": job_id, "status": "queued", "project_path": project_path, "phase": "En cola", "message": "Esperando iniciar la lectura", "progress": 0, "completed": 0, "total": 10, "events": [], **extra}


def _job_event(job_id: str, phase: str, message: str, current: int, total: int, level: str = "info") -> None:
    with JOBS_LOCK:
        job = JOBS.setdefault(job_id, _new_job(job_id, "desconocido"))
        events = list(job.get("events", []))
        events.append({"at": datetime.now(timezone.utc).isoformat(), "phase": phase, "message": message, "level": level})
        job.update({"status": "running" if phase != "Completado" and level != "error" else job.get("status", "running"), "phase": phase, "message": message, "progress": round(current / total * 100) if total else 0, "completed": current, "total": total, "events": events[-30:]})


def _store_uploaded_files(upload_root: Path, files: list[tuple[str, bytes]]) -> int:
    total = 0
    stored = 0
    max_files = 5000
    if len(files) > max_files:
        raise ProjectInputError(f"El proyecto supera el límite de {max_files} archivos")
    for raw_name, payload in files:
        normalized = raw_name.replace("\\", "/")
        path = PurePosixPath(normalized)
        parts = tuple(part for part in path.parts if part not in {"", "."})
        if not parts or any(part == ".." for part in parts):
            continue
        if any(part in IGNORED_UPLOAD_PARTS for part in parts):
            continue
        relative = parts[1:] if len(parts) > 1 else parts
        if not relative:
            continue
        total += len(payload)
        if total > MAX_UPLOAD_BYTES:
            raise ProjectInputError("El contenido del proyecto supera el límite de 128 MiB")
        target = upload_root.joinpath(*relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
        stored += 1
    if stored == 0:
        raise ProjectInputError("No quedaron archivos analizables después de excluir directorios generados")
    return stored


def _clear_uploads() -> None:
    """Limpia únicamente uploads temporales creados por VERA."""
    data_root = (ROOT / "dashboard" / "data").resolve()
    upload_root = UPLOAD_ROOT.resolve()
    if upload_root.parent != data_root:
        raise ProjectInputError("La ruta de uploads no coincide con el almacenamiento de VERA")
    if not upload_root.is_dir():
        return
    for child in upload_root.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()


def _record_reproduced_bugs(snapshot: dict[str, object], result: dict[str, object]) -> None:
    """Convierte fallos observados de tests en bugs reproducidos, nunca en sospechas estáticas."""
    check_id = str(result.get("check_id") or "")
    if not check_id:
        return
    checks = snapshot.get("checks", [])
    check = next((item for item in checks if str(item.get("id")) == check_id), {}) if isinstance(checks, list) else {}
    bugs = [item for item in snapshot.setdefault("bugs", []) if item.get("check_id") != check_id]
    # Lint/build/typecheck failures remain check evidence. Only a failed test
    # case is strong enough to be shown in the Bugs section as reproduced.
    preparation = result.get("preparation")
    preparation_status = preparation.get("status") if isinstance(preparation, dict) else None
    dependency_failure = str(result.get("error_code") or "").startswith("dependency_")
    if result.get("status") != "failed" or check.get("kind") != "test" or dependency_failure or preparation_status not in {None, "completed"}:
        snapshot["bugs"] = bugs
        return
    stdout = str(result.get("stdout") or "")
    failures = re.findall(r"(?m)^FAILED\s+([^\s]+)", stdout)
    if not failures:
        failures = ["fallo de comando sin caso identificable"]
    for index, failure in enumerate(failures, start=1):
        location, _, test_name = failure.partition("::")
        bug_id = f"BUG-R-{hashlib.sha256(f'{check_id}|{failure}'.encode('utf-8')).hexdigest()[:8].upper()}"
        bugs.append({
            "id": bug_id,
            "finding_id": bug_id,
            "title": f"Test reproduciblemente fallido: {test_name or location}",
            "category": "functional",
            "severity": "high",
            "confidence": "high",
            "status": "reproduced",
            "check_id": check_id,
            "file": location.replace("\\", "/"),
            "line": None,
            "description": "El test del proyecto falló durante una ejecución real en una copia descartable.",
            "impact": "El contrato esperado por el test no se cumple en la implementación actual; requiere corregir código o actualizar explícitamente el contrato.",
            "evidence": _failure_evidence(stdout, failure),
            "recommendation": "Revisar la implementación y el test señalado; corregir y volver a ejecutar la verificación.",
            "verification": ["Repetir el test fallido después del cambio.", "Ejecutar la suite completa del subproyecto."],
            "source": f"pytest: {location}",
        })
    snapshot["bugs"] = bugs


def _failure_evidence(stdout: str, failure: str) -> str:
    position = stdout.find(failure)
    if position < 0:
        return stdout[-3000:]
    return stdout[max(0, position - 1000): position + 2200]


def _refresh_execution_metrics(snapshot: dict[str, object]) -> None:
    """Replace static placeholders with facts observed by authorized executions."""
    metrics = snapshot.get("metrics", [])
    if not isinstance(metrics, list):
        return
    bugs = snapshot.get("bugs", [])
    reproduced = sum(1 for item in bugs if item.get("status") in {"reproduced", "confirmed"}) if isinstance(bugs, list) else 0
    attempts = len(snapshot.get("checks_results", [])) if isinstance(snapshot.get("checks_results"), list) else 0
    for metric in metrics:
        if not isinstance(metric, dict):
            continue
        if metric.get("id") == "confirmed_bugs":
            metric.update({"value": reproduced, "unit": "bugs", "source": "Ejecuciones reales en sandbox", "period": "corrida actual", "denominator": None})
        elif metric.get("id") == "reproduction_rate":
            metric.update({"value": round(reproduced / attempts * 100, 1) if attempts else None, "unit": "%" if attempts else "no evaluado", "source": "Bugs reproducidos / verificaciones ejecutadas", "period": "corrida actual", "denominator": attempts or None})


def _apply_benchmark_result(snapshot: dict[str, object], result: dict[str, object]) -> None:
    scalability = snapshot.setdefault("scalability", {})
    benchmark = scalability.setdefault("benchmark", {})
    metrics = result.get("metrics", {})
    benchmark["status"] = result.get("measurement_status", result.get("status", "failed"))
    benchmark["results"] = metrics.get("results", []) if isinstance(metrics, dict) else []
    for key in ("throughput", "errors", "p50_ms", "p95_ms", "p99_ms", "memory_bytes"):
        benchmark[key] = metrics.get(key) if isinstance(metrics, dict) else None
    benchmark["workload"] = result.get("workload", {"kind": "unknown", "declared": False})
    benchmark["measurement_quality"] = result.get("measurement_quality", "warning")
    benchmark["metric_sources"] = result.get("metric_sources", {})
    benchmark["metric_units"] = metrics.get("metric_units", {}) if isinstance(metrics, dict) else {}
    benchmark["available_metrics"] = metrics.get("available_metrics", []) if isinstance(metrics, dict) else []
    benchmark["warnings"] = result.get("warnings", [])
    benchmark["failure_classification"] = result.get("failure_classification")
    benchmark["next_action"] = result.get("next_action")
    benchmark["evidence"] = result.get("evidence", {})
    benchmark["comparison"] = result.get("comparison", {"status": "not_available", "metrics": {}})
    benchmark["command"] = result.get("command", [])
    benchmark["duration_ms"] = result.get("duration_ms")
    benchmark["interpretation"] = result.get("interpretation", "Resultado de benchmark sin interpretación adicional.")


def _persist_remote_analysis(snapshot: dict[str, object]) -> None:
    REMOTE_ANALYSIS_JSON.parent.mkdir(parents=True, exist_ok=True)
    temporary = REMOTE_ANALYSIS_JSON.with_suffix(".tmp")
    temporary.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(REMOTE_ANALYSIS_JSON)


def _load_remote_snapshot(run_id: str) -> dict[str, object] | None:
    if not REMOTE_ANALYSIS_JSON.is_file():
        return None
    try:
        snapshot = _enrich_remote_snapshot(json.loads(REMOTE_ANALYSIS_JSON.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        return None
    actual_run_id = str(snapshot.get("run", {}).get("run_id", "")) if isinstance(snapshot.get("run"), dict) else ""
    return snapshot if actual_run_id == run_id else None


def _persist_execution_snapshot(snapshot: dict[str, object]) -> None:
    if isinstance(snapshot.get("remote"), dict):
        _persist_remote_analysis(snapshot)
    else:
        persist_project_snapshot(snapshot)


def _enrich_remote_snapshot(snapshot: dict[str, object]) -> dict[str, object]:
    """Upgrade early remote snapshots so the common dashboard can read them."""
    summary = snapshot.get("summary", {}) if isinstance(snapshot.get("summary"), dict) else {}
    remote = snapshot.get("remote", {}) if isinstance(snapshot.get("remote"), dict) else {}
    run = snapshot.setdefault("run", {})
    if not isinstance(run, dict):
        run = {}
        snapshot["run"] = run
    generated = str(snapshot.get("meta", {}).get("generated_at") if isinstance(snapshot.get("meta"), dict) else "") or datetime.now(timezone.utc).isoformat()
    run.setdefault("run_id", "remote-analysis")
    run.setdefault("project_name", remote.get("project", "Repositorio remoto"))
    run.setdefault("source_root", f"remote://{remote.get('provider', 'provider')}/{remote.get('project', 'repository')}@{remote.get('head', 'head')}")
    run.setdefault("status", "completed")
    run.setdefault("started_at", generated)
    run.setdefault("finished_at", generated)
    run.setdefault("duration_ms", 0)
    if remote.get("provider") and remote.get("project") and remote.get("head"):
        safe_head = re.sub(r"[^A-Za-z0-9._-]+", "-", str(remote["head"])).strip("-")[:24] or "head"
        safe_project = re.sub(r"[^A-Za-z0-9._-]+", "-", str(remote["project"])).strip("-") or "project"
        normalized_run_id = f"remote-{remote['provider']}-{safe_project}-{safe_head}"
        if "/" in str(run.get("run_id", "")) or not run.get("run_id"):
            run["run_id"] = normalized_run_id
            if isinstance(snapshot.get("meta"), dict):
                snapshot["meta"]["analysis_id"] = normalized_run_id
    run.setdefault("limitations", ["Lectura remota de solo lectura; no se ejecutó código del repositorio.", "Los bugs requieren verificaciones autorizadas."])
    snapshot.setdefault("metrics", [])
    snapshot.setdefault("benchmark_results", [])
    snapshot.setdefault("home", {"headline": f"Diagnóstico remoto de {run.get('project_name', 'Repositorio')}", "subtitle": "Lectura remota de solo lectura.", "facts": [f"Se analizaron {summary.get('source_files', 0)} archivos fuente.", f"Se detectaron {summary.get('changed_files', 0)} archivos modificados."], "trend": "Sin tendencia histórica."})
    for key, value in {"errors": [], "bugs": [], "broken_functionality": [], "vulnerabilities": [], "skills": [], "agents": [], "checks": [], "runtime_services": [], "program_graph": {}, "evidence": []}.items():
        snapshot.setdefault(key, value)
    snapshot.setdefault("security_coverage", [{"id": "remote-source-scan", "title": "Escaneo estático del código remoto", "status": "completed", "value": summary.get("security_findings", 0), "description": "Patrones revisados sin ejecutar el repositorio."}, {"id": "remote-advisories", "title": "Advisories y CVE", "status": "not_evaluated", "value": None, "description": "No se consultó una base de advisories."}])
    snapshot.setdefault("scalability", {"static": {"source_files": summary.get("source_files", 0)}, "benchmark": {"status": "not_configured", "results": [], "observed_ratio_largest_to_smallest": None, "interpretation": "El benchmark remoto no se ejecuta automáticamente."}, "interpretation": "Escalabilidad estructural remota."})
    snapshot.setdefault("meta", {"analysis_id": run.get("run_id"), "generated_at": generated, "stack": {"primary": "remote"}, "analysis_scope": ["remote source", "remote diff"]})
    return snapshot


def _reconcile_execution_records(snapshot: dict[str, object]) -> None:
    """Keep derived bug and metric views consistent after reruns or upgrades."""
    results = snapshot.get("checks_results", [])
    if isinstance(results, list):
        for result in results:
            if isinstance(result, dict):
                _record_reproduced_bugs(snapshot, result)
    _refresh_execution_metrics(snapshot)


if __name__ == "__main__":
    main()

