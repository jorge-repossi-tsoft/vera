"""Lectura segura de repositorios GitHub y GitLab.

Los adaptadores son deliberadamente de solo lectura. No usan git, no ejecutan
archivos descargados y nunca incluyen tokens en el modelo de respuesta.
"""

from __future__ import annotations

import io
import json
import os
import re
import tempfile
from datetime import datetime, timezone
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

from analysis.mapper import ProgramMapper
from analysis.quality import QualityAnalyzer
from analysis.web_mapper import WebMapper
from security.scanner import SecurityScanner
from dashboard.project_analysis import detect_stack


MAX_ARCHIVE_BYTES = 128 * 1024 * 1024
MAX_ARCHIVE_FILES = 10_000
MAX_DIFF_FILES = 500
MAX_DIFF_LINES = 20_000
REMOTE_IGNORED = {".git", ".venv", "venv", "env", "node_modules", ".next", "dist", "build", "coverage", "__pycache__"}


class RemoteIntegrationError(RuntimeError):
    """Error seguro y serializable de una operación remota."""

    def __init__(self, code: str, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.status = status


@dataclass(frozen=True)
class RemoteProject:
    provider: str
    project_id: str
    name: str
    full_name: str
    default_branch: str
    web_url: str
    visibility: str
    updated_at: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


class RemoteProvider:
    provider = ""
    label = ""
    token_env = ""
    api_env = ""
    default_api = ""

    def __init__(self) -> None:
        self.api_base = _local_env(self.api_env) or self.default_api
        self._token = _local_env(self.token_env) or _local_env(self.token_env.replace("VERA_", "", 1))

    @property
    def configured(self) -> bool:
        return bool(self._token)

    def status(self) -> dict[str, Any]:
        return {"id": self.provider, "label": self.label, "configured": self.configured, "read_only": True, "token_env": self.token_env}

    def list_projects(self) -> list[RemoteProject]:
        raise NotImplementedError

    def list_branches(self, project: str) -> list[dict[str, Any]]:
        raise NotImplementedError

    def compare(self, project: str, base: str, head: str) -> dict[str, Any]:
        raise NotImplementedError

    def archive(self, project: str, ref: str) -> bytes:
        raise NotImplementedError

    def _request_json(self, path: str, query: dict[str, str] | None = None) -> Any:
        body = self._request(path, query=query, accept="application/json")
        try:
            return json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RemoteIntegrationError("invalid_response", "El proveedor devolvió una respuesta no válida.", 502) from exc

    def _request(self, path: str, query: dict[str, str] | None = None, accept: str = "application/octet-stream") -> bytes:
        if not self.configured:
            raise RemoteIntegrationError("not_configured", f"Configurá {self.token_env} en el backend para leer {self.label}.", 400)
        url = f"{self.api_base}/{path.lstrip('/')}"
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        auth_header = {"PRIVATE-TOKEN": self._token} if self.provider == "gitlab" else {"Authorization": f"Bearer {self._token}"}
        request = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "VERA-read-only/1.0", **auth_header})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                data = response.read(MAX_ARCHIVE_BYTES + 1)
                if len(data) > MAX_ARCHIVE_BYTES:
                    raise RemoteIntegrationError("response_too_large", "La respuesta remota supera el límite de VERA.", 413)
                return data
        except RemoteIntegrationError:
            raise
        except urllib.error.HTTPError as exc:
            if exc.code in {401, 403}:
                raise RemoteIntegrationError("permission_denied", "El token no tiene permisos de lectura o fue rechazado por el proveedor.", exc.code) from exc
            if exc.code == 404:
                raise RemoteIntegrationError("not_found", "El repositorio o la referencia no existe o no es accesible.", 404) from exc
            if exc.code == 429:
                raise RemoteIntegrationError("rate_limited", "El proveedor alcanzó su límite de consultas; intentá más tarde.", 429) from exc
            raise RemoteIntegrationError("provider_error", f"El proveedor respondió con HTTP {exc.code}.", 502) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise RemoteIntegrationError("network_error", "No se pudo conectar con el proveedor remoto.", 502) from exc


class GitHubProvider(RemoteProvider):
    provider = "github"
    label = "GitHub"
    token_env = "VERA_GITHUB_TOKEN"
    api_env = "VERA_GITHUB_API_URL"
    default_api = "https://api.github.com"

    def list_projects(self) -> list[RemoteProject]:
        payload = self._request_json("user/repos", {"per_page": "100", "sort": "updated"})
        return [_github_project(item) for item in payload if isinstance(item, dict)]

    def list_branches(self, project: str) -> list[dict[str, Any]]:
        owner, repo = _github_project_parts(project)
        payload = self._request_json(f"repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}/branches", {"per_page": "100"})
        return [{"name": str(item.get("name") or ""), "protected": bool(item.get("protected"))} for item in payload if isinstance(item, dict) and item.get("name")]

    def compare(self, project: str, base: str, head: str) -> dict[str, Any]:
        owner, repo = _github_project_parts(project)
        payload = self._request_json(f"repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}/compare/{urllib.parse.quote(base)}...{urllib.parse.quote(head)}")
        return {"base": base, "head": head, "status": payload.get("status"), "ahead_by": payload.get("ahead_by"), "behind_by": payload.get("behind_by"), "files": payload.get("files", []), "commits": len(payload.get("commits", []))}

    def archive(self, project: str, ref: str) -> bytes:
        owner, repo = _github_project_parts(project)
        # GitHub devuelve HTTP 415 si el endpoint zipball recibe
        # ``Accept: application/octet-stream``. Aunque la respuesta final es
        # un ZIP, este endpoint espera el media type de la API de GitHub.
        return self._request(
            f"repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}/zipball/{urllib.parse.quote(ref)}",
            accept="application/vnd.github+json",
        )


class GitLabProvider(RemoteProvider):
    provider = "gitlab"
    label = "GitLab"
    token_env = "VERA_GITLAB_TOKEN"
    api_env = "VERA_GITLAB_API_URL"
    default_api = "https://gitlab.com/api/v4"

    def list_projects(self) -> list[RemoteProject]:
        payload = self._request_json("projects", {"membership": "true", "simple": "true", "per_page": "100", "order_by": "updated_at", "sort": "desc"})
        return [_gitlab_project(item) for item in payload if isinstance(item, dict)]

    def list_branches(self, project: str) -> list[dict[str, Any]]:
        project_id = urllib.parse.quote(project, safe="")
        payload = self._request_json(f"projects/{project_id}/repository/branches", {"per_page": "100"})
        branches = [{"name": str(item.get("name") or ""), "protected": bool(item.get("protected"))} for item in payload if isinstance(item, dict) and item.get("name")]
        return sorted(branches, key=lambda item: str(item["name"]).lower())

    def compare(self, project: str, base: str, head: str) -> dict[str, Any]:
        project_id = urllib.parse.quote(project, safe="")
        payload = self._request_json(f"projects/{project_id}/repository/compare", {"from": base, "to": head})
        return {"base": base, "head": head, "compare_same_ref": payload.get("compare_same_ref"), "commits": len(payload.get("commits", [])), "files": payload.get("diffs", [])}

    def archive(self, project: str, ref: str) -> bytes:
        project_id = urllib.parse.quote(project, safe="")
        return self._request(f"projects/{project_id}/repository/archive.zip", {"sha": ref})


PROVIDERS = {"github": GitHubProvider, "gitlab": GitLabProvider}


def provider(name: str) -> RemoteProvider:
    try:
        return PROVIDERS[name.lower()]()
    except KeyError as exc:
        raise RemoteIntegrationError("unsupported_provider", "Proveedor no soportado. Elegí GitHub o GitLab.") from exc


def provider_statuses() -> list[dict[str, Any]]:
    return [factory().status() for factory in PROVIDERS.values()]


def list_projects(name: str) -> list[dict[str, str]]:
    return [item.to_dict() for item in provider(name).list_projects()]


def list_branches(name: str, project: str) -> list[dict[str, Any]]:
    if not project:
        raise RemoteIntegrationError("invalid_input", "Elegí un repositorio antes de cargar sus ramas.")
    return provider(name).list_branches(project)


def analyze_remote(name: str, project: str, base: str, head: str, display_name: str | None = None) -> dict[str, Any]:
    adapter = provider(name)
    if not project or not head:
        raise RemoteIntegrationError("invalid_input", "Proveedor, repositorio y rama a analizar son obligatorios.")
    if name == "gitlab" and not project.isdigit():
        raise RemoteIntegrationError("invalid_project", "El repositorio seleccionado no pertenece al formato de GitLab. Volvé a cargar la lista y elegí un repositorio de GitLab.", 400)
    if name == "github" and len(project.strip("/").split("/")) != 2:
        raise RemoteIntegrationError("invalid_project", "El repositorio seleccionado no pertenece al formato de GitHub. Volvé a cargar la lista y elegí un repositorio de GitHub.", 400)
    analysis_mode = "compare" if base else "branch"
    if base:
        comparison = adapter.compare(project, base, head)
        diff = normalize_diff(name, project, comparison.get("files", []))
    else:
        comparison = {"base": None, "head": head, "status": "single_ref", "ahead_by": None, "behind_by": None, "commits": 0, "files": []}
        diff = []
    with tempfile.TemporaryDirectory(prefix="vera-remote-") as temporary:
        root = _extract_archive(adapter.archive(project, head), Path(temporary))
        stack = detect_stack(root)
        benchmarks = list(stack.get("benchmark_commands", []))
        web_map = WebMapper().map(root)
        python_map = ProgramMapper().map(root)
        security = SecurityScanner().scan(root)
        dependencies = list(security.dependency_inventory)
        from dashboard.deep_analysis import _agents_with_details, _checks, _skills_with_details
        from dashboard.project_analysis import _load_capability_inventory
        from dashboard.runtime_execution import discover_runtime_services
        inventory = _load_capability_inventory()
        checks = _checks(stack, web_map)
        runtime_services = discover_runtime_services(root, stack)
        quality = QualityAnalyzer().analyze(root, web_map)
        changed = {item["new_path"] for item in diff if item.get("new_path") not in {"/dev/null", ""}} | {item["old_path"] for item in diff if item.get("old_path") not in {"/dev/null", ""}}
        scope = "changed_file" if changed else "full_project"
        quality_findings = _filter_rows(quality["quality"], changed, scope=scope)
        usability_findings = _filter_rows(quality["usability"], changed, scope=scope)
        improvements = _filter_rows(quality["improvements"], changed, source_key="source_file", scope=scope)
        security_findings = _filter_rows([asdict(item) for item in security.findings], changed, scope=scope)
        summary = _remote_summary(diff, quality_findings, usability_findings, security_findings, improvements, web_map, python_map)
        summary["benchmarks"] = len(benchmarks)
        finished_at = _timestamp()
        remote_run_id = f"remote-{name}-{_slug(project)}-{_slug(head)[:24]}"
        limitations = [
            "Lectura remota de solo lectura; no se ejecutó código del repositorio.",
            "La interpretación IA depende de VERA_LLM_ENABLED y de un proveedor configurado.",
            "Los bugs se presentan como candidatos hasta ejecutar verificaciones autorizadas.",
        ]
        if benchmarks:
            limitations.append(f"Se detectaron {len(benchmarks)} benchmark(s); requieren autorización para ejecutarse en una copia descartable.")
        else:
            limitations.append("No se detectó un benchmark en los archivos de configuración de esta referencia.")
        if checks:
            limitations.append(f"Se detectaron {len(checks)} verificaciones; requieren autorización para ejecutarse sobre una copia temporal.")
        if runtime_services:
            limitations.append(f"Se detectaron {len(runtime_services)} servicio(s) runtime; la prueba remota requiere una copia temporal y confirmación explícita.")
        snapshot = {
            "run": {"run_id": f"remote-{name}-{_slug(project)}-{head[:12]}", "project_name": display_name or project, "source_root": f"remote://{name}/{project}@{head}", "status": "completed", "base": base, "head": head, "started_at": finished_at, "finished_at": finished_at, "duration_ms": 0, "limitations": ["Lectura remota de solo lectura; no se ejecutó código del repositorio.", "La interpretación IA depende de VERA_LLM_ENABLED y de un proveedor configurado.", "Los bugs se presentan como candidatos hasta ejecutar verificaciones autorizadas." ]},
            "remote": {"provider": name, "project": project, "mode": analysis_mode, "base": base, "head": head, "comparison": {key: value for key, value in comparison.items() if key != "files"}},
            "metrics": _remote_metrics(summary),
            "home": {"headline": f"Diagnóstico remoto de {display_name or project}", "subtitle": "Lectura de código remoto en modo solo lectura; las señales están vinculadas a evidencia de la referencia seleccionada.", "facts": [f"Se analizaron {summary['source_files']} archivos fuente.", f"Se detectaron {summary['changed_files']} archivos modificados en el diff.", f"Se encontraron {summary['improvements']} propuestas de mejora vinculadas al cambio."], "trend": "Sin tendencia histórica para esta referencia remota."},
            "diff": diff,
            "quality": quality_findings,
            "usability": usability_findings,
            "security": security_findings,
            "security_coverage": [{"id": "remote-source-scan", "title": "Escaneo estático del código remoto", "status": "completed", "value": summary["security_findings"], "description": "Patrones revisados sin ejecutar el repositorio."}, {"id": "remote-advisories", "title": "Advisories y CVE", "status": "not_evaluated", "value": None, "description": "No se consultó una base de advisories."}],
            "bugs": [], "broken_functionality": [], "vulnerabilities": [], "errors": [],
            "scalability": {"static": {"source_files": summary["source_files"], "source_lines": int(web_map.facts.get("source_lines", 0)), "functions": int(web_map.facts.get("functions", 0)), "routes": int(web_map.facts.get("routes", 0)), "api_endpoints": int(web_map.facts.get("api_endpoints", 0))}, "benchmark": {"status": "not_configured", "results": [], "observed_ratio_largest_to_smallest": None, "interpretation": "El benchmark remoto no se ejecuta automáticamente."}, "interpretation": "Escalabilidad estructural observada en la referencia remota; no representa capacidad productiva."},
            "improvements": improvements,
            "skills": [], "agents": [], "checks": [], "runtime_services": [], "program_graph": quality.get("graph", {}),
            "evidence": [{"id": "remote-diff", "kind": "remote-diff", "title": "Diff remoto", "source": "integrations.remote_repositories", "location": f"{project}@{head}", "payload": {"files": diff}}, {"id": "remote-quality", "kind": "quality", "title": "Calidad del alcance remoto", "source": "analysis.quality.QualityAnalyzer", "location": f"{project}@{head}", "payload": {"quality": quality_findings, "usability": usability_findings, "improvements": improvements}}],
            "meta": {"analysis_id": f"remote-{name}-{_slug(project)}-{head[:12]}", "generated_at": finished_at, "stack": {"primary": "remote"}, "analysis_scope": ["remote source inventory", "remote diff", "remote quality", "remote security"]},
            "summary": summary,
        }
        snapshot["run"]["run_id"] = remote_run_id
        snapshot["meta"]["analysis_id"] = remote_run_id
        snapshot["run"]["limitations"] = limitations
        reference_label = f"{base} → {head}" if base else f"rama {head}"
        snapshot["home"]["facts"] = [
            f"Referencia analizada: {reference_label}.",
            f"Se analizaron {summary['source_files']} archivos fuente.",
            f"Se encontraron {summary['improvements']} propuestas de mejora y {len(benchmarks)} benchmark(s) declarados.",
        ]
        snapshot["benchmarks"] = [
            {
                **item,
                "workload": {"kind": "unknown", "declared": False, "name": None, "target": None},
                "measurement_quality": "pending",
                "warnings": [],
                "comparison": {"status": "not_available", "metrics": {}},
            }
            for item in benchmarks
        ]
        snapshot["benchmark_results"] = []
        snapshot["checks"] = checks
        snapshot["runtime_services"] = runtime_services
        snapshot["skills"] = _skills_with_details(inventory)
        snapshot["agents"] = _agents_with_details(inventory)
        snapshot["vulnerabilities"] = [
            {
                "id": f"DEP-{index:03d}",
                "dependency": item["name"],
                "advisory_status": item["advisory_status"],
                "description": "Dependencia inventariada sin consulta de advisories.",
                "impact": "No se puede concluir si tiene CVE sin una fuente de advisories conectada.",
                "recommendation": "Conectar una fuente autorizada de advisories y volver a ejecutar.",
                "source": "security.scanner.SecurityScanner",
            }
            for index, item in enumerate(dependencies, start=1)
        ]
        snapshot["scalability"]["benchmark"] = {
            "status": "detected_not_executed" if benchmarks else "not_configured",
            "measurement_quality": "pending" if benchmarks else "not_evaluated",
            "results": [],
            "observed_ratio_largest_to_smallest": None,
            "command": benchmarks[0].get("name") if benchmarks else None,
            "workload": {"kind": "unknown", "declared": False},
            "warnings": [],
            "comparison": {"status": "not_available", "metrics": {}},
            "interpretation": "Benchmark remoto detectado; requiere autorización para ejecutarse en una copia descartable." if benchmarks else "No hay benchmark configurado para esta referencia remota.",
        }
        snapshot["meta"]["stack"] = stack
        snapshot["meta"]["analysis_scope"].append("remote benchmark detection")
        snapshot["evidence"].append({"id": "remote-stack", "kind": "stack", "title": "Stack y benchmarks remotos", "source": "dashboard.project_analysis.detect_stack", "location": f"{project}@{head}", "payload": stack})
        from llm.pipeline import run_pipeline
        ai_result = run_pipeline(snapshot, root)
        snapshot["ai"] = ai_result.to_dict()
        snapshot["improvements"].extend(ai_result.proposals)
        snapshot["summary"]["improvements"] = len(snapshot["improvements"])
        snapshot["metrics"] = _remote_metrics(snapshot["summary"])
        if ai_result.mode == "static":
            snapshot["run"]["limitations"].append("La IA explicativa estÃ¡ apagada por configuraciÃ³n; las mejoras de esta corrida son deterministas.")
        elif ai_result.mode in {"llm-degraded", "error"}:
            snapshot["run"]["limitations"].append("La IA explicativa no pudo completar la interpretaciÃ³n; se conservaron los hallazgos deterministas.")
        snapshot["evidence"].append({"id": f"remote-{name}-ai", "kind": "ai-summary", "title": "InterpretaciÃ³n IA opcional", "source": "llm.pipeline", "location": f"{project}@{head}", "payload": snapshot["ai"]})
        return snapshot


def normalize_diff(name: str, project: str, files: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    total_lines = 0
    for raw in list(files)[:MAX_DIFF_FILES]:
        patch = str(raw.get("patch") or raw.get("diff") or "")
        entry = {
            "provider": name,
            "project": project,
            "old_path": str(raw.get("filename") or raw.get("old_path") or raw.get("oldPath") or ""),
            "new_path": str(raw.get("filename") or raw.get("new_path") or raw.get("newPath") or ""),
            "status": str(raw.get("status") or "modified"),
            "additions": int(raw.get("additions") or _count_diff(patch, "+")),
            "deletions": int(raw.get("deletions") or _count_diff(patch, "-")),
            "binary": not bool(patch),
            "hunks": _hunks(patch),
        }
        total_lines += sum(len(hunk["lines"]) for hunk in entry["hunks"])
        normalized.append(entry)
        if total_lines >= MAX_DIFF_LINES:
            break
    return normalized


def _hunks(patch: str) -> list[dict[str, Any]]:
    if not patch:
        return []
    hunks: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    old_line = new_line = 0
    for line in patch.splitlines():
        match = re.match(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
        if match:
            current = {"header": line, "lines": []}
            hunks.append(current)
            old_line, new_line = int(match.group(1)), int(match.group(2))
            continue
        if current is None or line.startswith(("---", "+++")):
            continue
        kind = "context"
        old_value: int | None = old_line
        new_value: int | None = new_line
        if line.startswith("+"):
            kind, old_value, new_line = "add", None, new_line + 1
        elif line.startswith("-"):
            kind, new_value, old_line = "remove", None, old_line + 1
        else:
            old_line += 1
            new_line += 1
        current["lines"].append({"kind": kind, "old_line": old_value, "new_line": new_value, "text": line[1:] if line[:1] in "+- " else line})
    return hunks


def _count_diff(patch: str, marker: str) -> int:
    return sum(1 for line in patch.splitlines() if line.startswith(marker) and not line.startswith(marker * 3))


def _extract_archive(payload: bytes, temporary: Path) -> Path:
    if len(payload) > MAX_ARCHIVE_BYTES:
        raise RemoteIntegrationError("archive_too_large", "El archivo del repositorio supera el límite de VERA.", 413)
    try:
        archive = zipfile.ZipFile(io.BytesIO(payload))
    except zipfile.BadZipFile as exc:
        raise RemoteIntegrationError("invalid_archive", "El proveedor no devolvió un archivo de repositorio válido.", 502) from exc
    members = archive.infolist()
    if len(members) > MAX_ARCHIVE_FILES:
        raise RemoteIntegrationError("archive_too_many_files", "El repositorio supera el límite de archivos de VERA.", 413)
    root = temporary / "source"
    root.mkdir()
    for member in members:
        relative = Path(member.filename.replace("\\", "/"))
        if relative.is_absolute() or ".." in relative.parts:
            raise RemoteIntegrationError("unsafe_archive", "El archivo remoto contiene una ruta insegura.", 400)
        if any(part in REMOTE_IGNORED for part in relative.parts):
            continue
        target = root / relative
        if member.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(member) as source, target.open("wb") as destination:
            written = 0
            while chunk := source.read(1024 * 1024):
                written += len(chunk)
                if written > MAX_ARCHIVE_BYTES:
                    raise RemoteIntegrationError("archive_too_large", "El contenido extraído supera el límite de VERA.", 413)
                destination.write(chunk)
    directories = [item for item in root.iterdir() if item.is_dir()]
    return directories[0] if len(directories) == 1 else root


def _filter_rows(rows: list[dict[str, Any]], changed: set[str], source_key: str = "file", scope: str = "changed_file") -> list[dict[str, Any]]:
    result = []
    for row in rows:
        source = str(row.get(source_key) or row.get("file") or "").replace("\\", "/")
        if not changed or source in changed:
            result.append({**row, "remote_scope": scope})
    return result


def _github_project(item: dict[str, Any]) -> RemoteProject:
    return RemoteProject("github", str(item.get("full_name") or item.get("id")), str(item.get("name") or ""), str(item.get("full_name") or ""), str(item.get("default_branch") or "main"), str(item.get("html_url") or ""), str(item.get("visibility") or ""), str(item.get("updated_at") or ""))


def _gitlab_project(item: dict[str, Any]) -> RemoteProject:
    return RemoteProject("gitlab", str(item.get("id") or item.get("path_with_namespace")), str(item.get("name") or ""), str(item.get("path_with_namespace") or ""), str(item.get("default_branch") or "main"), str(item.get("web_url") or ""), str(item.get("visibility") or ""), str(item.get("last_activity_at") or ""))


def _github_project_parts(project: str) -> tuple[str, str]:
    parts = project.strip("/").split("/")
    if len(parts) != 2 or not all(parts):
        raise RemoteIntegrationError("invalid_project", "En GitHub el repositorio debe tener formato owner/repository.")
    return parts[0], parts[1]


def _slug(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-") or "remote"


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _remote_summary(diff: list[dict[str, Any]], quality: list[dict[str, Any]], usability: list[dict[str, Any]], security: list[dict[str, Any]], improvements: list[dict[str, Any]], web_map: Any, python_map: Any) -> dict[str, int]:
    return {"changed_files": len(diff), "additions": sum(item["additions"] for item in diff), "deletions": sum(item["deletions"] for item in diff), "quality_findings": len(quality), "usability_findings": len(usability), "security_findings": len(security), "improvements": len(improvements), "source_files": int(web_map.facts.get("source_files", 0)), "python_files": int(python_map.facts.get("python_files_analyzed", 0))}


def _remote_metrics(summary: dict[str, int]) -> list[dict[str, Any]]:
    definitions = [("source_files", "Archivos fuente", summary["source_files"], "archivos"), ("changed_files", "Archivos modificados", summary["changed_files"], "archivos"), ("security_findings", "Hallazgos de seguridad", summary["security_findings"], "hallazgos"), ("quality_candidates", "Candidatos de calidad", summary["quality_findings"], "candidatos"), ("usability_candidates", "Candidatos de usabilidad", summary["usability_findings"], "candidatos"), ("improvement_proposals", "Mejoras propuestas", summary["improvements"], "propuestas")]
    return [{"id": key, "label": label, "value": value, "unit": unit, "formula": "COUNT(remote evidence)", "source": "integrations.remote_repositories", "period": "referencia remota", "denominator": None} for key, label, value, unit in definitions]


def _local_env(name: str) -> str | None:
    """Read only the requested key from VERA's local .env without logging it."""
    value = os.getenv(name)
    if value:
        return value
    env_file = Path(__file__).resolve().parents[1] / ".env"
    try:
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, separator, raw = line.partition("=")
            if separator and key.strip() == name:
                return raw.strip().strip('"\'')
    except (OSError, UnicodeDecodeError):
        return None
    return None
