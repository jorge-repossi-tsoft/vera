"""Cliente REST mínimo de Jira Cloud (API v3) sin dependencias externas."""

from __future__ import annotations

import base64
import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

from .config import JiraConfig
from .oauth import OAuthError, OAuthTokenProvider

MAX_RESPONSE_BYTES = 8 * 1024 * 1024
MAX_ADF_TEXT = 30_000
MAX_SEARCH_RESULTS = 1_000
USER_AGENT = "VERA-graph-jira-sync/1.0"

Transport = Callable[[urllib.request.Request, float], tuple[int, bytes]]


class JiraError(RuntimeError):
    """Error seguro de mostrar: nunca incluye credenciales."""

    def __init__(self, code: str, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.status = status


def _urllib_transport(request: urllib.request.Request, timeout: float) -> tuple[int, bytes]:
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return int(getattr(response, "status", 200)), response.read(MAX_RESPONSE_BYTES + 1)


def _quote(value: str) -> str:
    return urllib.parse.quote(str(value), safe="")


def adf_document(text: str) -> dict[str, Any]:
    """Convierte texto plano a Atlassian Document Format (un párrafo por línea)."""
    paragraphs = [line.rstrip() for line in text[:MAX_ADF_TEXT].splitlines() if line.strip()] or ["(sin texto)"]
    return {
        "type": "doc",
        "version": 1,
        "content": [{"type": "paragraph", "content": [{"type": "text", "text": paragraph}]} for paragraph in paragraphs],
    }


def adf_to_text(document: Any) -> str:
    """Texto plano de un documento ADF (descripciones de issues creados en Jira)."""
    parts: list[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if node.get("type") == "text" and node.get("text"):
                parts.append(str(node["text"]))
            for child in node.get("content") or []:
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)

    if isinstance(document, str):
        return " ".join(document.split())
    walk(document)
    return " ".join(" ".join(parts).split())


def adf_blocks(blocks: list[tuple[str, Any]]) -> dict[str, Any]:
    """Documento ADF a partir de bloques ("heading", texto) / ("paragraph", texto) / ("bullets", [textos])."""
    content: list[dict[str, Any]] = []
    budget = MAX_ADF_TEXT

    def text_node(value: str, strong: bool = False) -> dict[str, Any]:
        nonlocal budget
        value = " ".join(str(value).split())[: max(budget, 1)] or "-"
        budget -= len(value)
        node: dict[str, Any] = {"type": "text", "text": value}
        if strong:
            node["marks"] = [{"type": "strong"}]
        return node

    for kind, value in blocks:
        if budget <= 0:
            break
        if kind == "bullets":
            items = [item for item in value if str(item).strip()]
            if items:
                content.append(
                    {
                        "type": "bulletList",
                        "content": [{"type": "listItem", "content": [{"type": "paragraph", "content": [text_node(item)]}]} for item in items],
                    }
                )
        elif str(value).strip():
            content.append({"type": "paragraph", "content": [text_node(value, strong=kind == "heading")]})
    return {"type": "doc", "version": 1, "content": content or [{"type": "paragraph", "content": [{"type": "text", "text": "(sin texto)"}]}]}


class JiraClient:
    def __init__(self, config: JiraConfig, transport: Transport | None = None, timeout: float = 20.0) -> None:
        if not config.configured:
            raise JiraError("not_configured", "Faltan variables de Jira en .env: " + ", ".join(config.missing) + ".")
        self.config = config
        self.timeout = timeout
        self._transport = transport or _urllib_transport
        self._oauth: OAuthTokenProvider | None = None
        if config.auth_mode == "oauth":
            self.base_url = f"https://api.atlassian.com/ex/jira/{urllib.parse.quote(config.cloud_id, safe='')}"
            self._oauth = OAuthTokenProvider(config, transport=self._transport, timeout=timeout)
            self._authorization = ""
        else:
            self.base_url = config.base_url
            credentials = f"{config.email}:{config.api_token}".encode("utf-8")
            self._authorization = "Basic " + base64.b64encode(credentials).decode("ascii")
        self._secrets = tuple(secret for secret in (config.api_token, config.oauth_client_secret, self._authorization) if secret)

    # --- lectura -----------------------------------------------------------
    def myself(self) -> dict[str, Any]:
        return self._call("GET", "myself") or {}

    def project(self, key: str) -> dict[str, Any]:
        return self._call("GET", f"project/{_quote(key)}") or {}

    def project_statuses(self, key: str) -> list[dict[str, Any]]:
        return list(self._call("GET", f"project/{_quote(key)}/statuses") or [])

    def search(self, jql: str, fields: list[str], limit: int = MAX_SEARCH_RESULTS) -> list[dict[str, Any]]:
        """Búsqueda JQL paginada (POST /search/jql con nextPageToken)."""
        issues: list[dict[str, Any]] = []
        token: str | None = None
        while len(issues) < limit:
            body: dict[str, Any] = {"jql": jql, "fields": fields, "maxResults": min(100, limit - len(issues))}
            if token:
                body["nextPageToken"] = token
            payload = self._call("POST", "search/jql", body) or {}
            issues.extend(payload.get("issues") or [])
            token = payload.get("nextPageToken")
            if not token or payload.get("isLast", False):
                break
        return issues[:limit]

    def search_by_label(self, project_key: str, label: str) -> list[dict[str, Any]]:
        jql = f'project = "{project_key}" AND labels = "{label}" ORDER BY created ASC'
        return self.search(jql, ["summary", "status", "labels"], limit=10)

    def find_user_by_email(self, email: str) -> dict[str, Any] | None:
        """Persona del sitio con ese email. Si Jira oculta los emails por privacidad, acepta un único resultado activo."""
        users = self._call("GET", "user/search", query={"query": email, "maxResults": "10"}) or []
        users = [user for user in users if isinstance(user, dict) and user.get("active", True)]
        wanted = email.strip().casefold()
        exact = [user for user in users if str(user.get("emailAddress", "")).casefold() == wanted]
        if exact:
            return exact[0]
        people = [user for user in users if user.get("accountType", "atlassian") == "atlassian" and not user.get("emailAddress")]
        return people[0] if len(people) == 1 else None

    def issue_status(self, key: str) -> dict[str, Any]:
        payload = self._call("GET", f"issue/{_quote(key)}", query={"fields": "status"}) or {}
        return (payload.get("fields") or {}).get("status") or {}

    def transitions(self, key: str) -> list[dict[str, Any]]:
        payload = self._call("GET", f"issue/{_quote(key)}/transitions") or {}
        return [item for item in payload.get("transitions") or [] if item.get("isAvailable", True)]

    # --- escritura ---------------------------------------------------------
    def create_issue(self, fields: dict[str, Any]) -> str:
        payload = self._call("POST", "issue", {"fields": fields}) or {}
        key = payload.get("key")
        if not key:
            raise JiraError("invalid_response", "Jira no devolvió la clave del issue creado.", 502)
        return str(key)

    def transition(self, key: str, transition_id: str) -> None:
        self._call("POST", f"issue/{_quote(key)}/transitions", {"transition": {"id": str(transition_id)}})

    def add_comment(self, key: str, text: str) -> None:
        self._call("POST", f"issue/{_quote(key)}/comment", {"body": adf_document(text)})

    def assign_issue(self, key: str, account_id: str) -> None:
        self._call("PUT", f"issue/{_quote(key)}/assignee", {"accountId": account_id})

    def update_issue(self, key: str, fields: dict[str, Any]) -> None:
        self._call("PUT", f"issue/{_quote(key)}", {"fields": fields})

    def add_labels(self, key: str, labels: list[str]) -> None:
        self._call("PUT", f"issue/{_quote(key)}", {"update": {"labels": [{"add": label} for label in labels]}})

    # --- transporte --------------------------------------------------------
    def _authorization_header(self) -> str:
        if self._oauth is None:
            return self._authorization
        try:
            token = self._oauth.access_token()
        except OAuthError as exc:
            raise JiraError(exc.code, str(exc), exc.status) from None
        self._secrets = tuple(secret for secret in (*self._secrets, token, *self._oauth.secrets) if secret)
        return f"Bearer {token}"

    def _call(
        self,
        method: str,
        path: str,
        body: Any = None,
        query: dict[str, str] | None = None,
        *,
        _retry_auth: bool = True,
    ) -> Any:
        url = f"{self.base_url}/rest/api/3/{path}"
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        headers = {"Accept": "application/json", "Authorization": self._authorization_header(), "User-Agent": USER_AGENT}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            _status, payload = self._transport(request, self.timeout)
        except urllib.error.HTTPError as exc:
            if exc.code == 401 and self._oauth is not None and _retry_auth:
                self._oauth.invalidate()
                return self._call(method, path, body, query, _retry_auth=False)
            raise self._http_error(exc) from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise JiraError("network_error", "No se pudo conectar con Jira. Revisá JIRA_BASE_URL y la conexión.", 502) from None
        if len(payload) > MAX_RESPONSE_BYTES:
            raise JiraError("response_too_large", "La respuesta de Jira supera el límite permitido.", 413)
        if not payload.strip():
            return None
        try:
            return json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise JiraError("invalid_response", "Jira devolvió una respuesta no válida.", 502) from None

    def _scrub(self, text: str) -> str:
        for secret in self._secrets:
            text = text.replace(secret, "***")
        return text

    def _http_error(self, exc: urllib.error.HTTPError) -> JiraError:
        detail = ""
        try:
            parsed = json.loads(exc.read(64 * 1024).decode("utf-8", "replace"))
            messages = [str(item) for item in parsed.get("errorMessages") or []]
            messages += [f"{field}: {message}" for field, message in (parsed.get("errors") or {}).items()]
            detail = "; ".join(messages)
        except Exception:  # cuerpo vacío o no JSON: alcanza con el código HTTP
            detail = ""
        detail = self._scrub(detail)[:300]
        suffix = f" Detalle: {detail}" if detail else ""
        if exc.code == 401:
            if self.config.auth_mode == "oauth":
                return JiraError("auth_failed", "Jira rechazó la sesión OAuth: ejecutá `py -3 -m integrations.jira.oauth login` y revisá los permisos.", 401)
            return JiraError("auth_failed", "Jira rechazó las credenciales: revisá JIRA_EMAIL y JIRA_API_TOKEN en .env.", 401)
        if exc.code == 403:
            return JiraError("permission_denied", "La cuenta no tiene permiso para esta operación en Jira." + suffix, 403)
        if exc.code == 404:
            return JiraError("not_found", "Jira no encontró el recurso (revisá JIRA_PROJECT_KEY)." + suffix, 404)
        if exc.code == 429:
            return JiraError("rate_limited", "Jira limitó las consultas; se reintenta en la próxima sincronización.", 429)
        return JiraError("jira_error", f"Jira respondió HTTP {exc.code}." + suffix, 502 if exc.code >= 500 else 400)
