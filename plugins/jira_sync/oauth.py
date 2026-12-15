"""OAuth 2.0 Authorization Code / 3LO para Jira Cloud.

El flujo es deliberadamente local: el usuario autoriza en el navegador, VERA
recibe el callback en 127.0.0.1 y guarda únicamente el refresh token en el
`.env` ignorado por Git. Los access tokens viven solo en memoria del proceso.
"""

from __future__ import annotations

import json
import secrets
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Callable

from .config import ENV_FILE, JiraConfig, normalize_base_url

AUTHORIZATION_URL = "https://auth.atlassian.com/authorize"
TOKEN_URL = "https://auth.atlassian.com/oauth/token"
RESOURCES_URL = "https://api.atlassian.com/oauth/token/accessible-resources"
DEFAULT_TIMEOUT = 20.0
MAX_RESPONSE_BYTES = 2 * 1024 * 1024


class OAuthError(RuntimeError):
    """Error seguro para mostrar sin credenciales ni respuestas completas."""

    def __init__(self, code: str, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.status = status


Transport = Callable[[urllib.request.Request, float], tuple[int, bytes]]


def _transport(request: urllib.request.Request, timeout: float) -> tuple[int, bytes]:
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return int(getattr(response, "status", 200)), response.read(MAX_RESPONSE_BYTES + 1)


def _json_request(
    url: str,
    *,
    method: str = "GET",
    body: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    transport: Transport = _transport,
    timeout: float = DEFAULT_TIMEOUT,
) -> Any:
    request_headers = {"Accept": "application/json", "User-Agent": "VERA-graph-jira-sync/1.0"}
    request_headers.update(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        request_headers.setdefault("Content-Type", "application/json")
    request = urllib.request.Request(url, data=data, headers=request_headers, method=method)
    try:
        _status, payload = transport(request, timeout)
    except urllib.error.HTTPError as exc:
        # No copiamos el cuerpo: puede contener detalles del proveedor o tokens.
        if exc.code in {401, 403}:
            raise OAuthError("oauth_denied", "Atlassian rechazó la autenticación OAuth.", exc.code) from None
        raise OAuthError("oauth_http_error", f"Atlassian respondió HTTP {exc.code}.", 502) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise OAuthError("oauth_network_error", "No se pudo conectar con el servicio OAuth de Atlassian.", 502) from None
    if len(payload) > MAX_RESPONSE_BYTES:
        raise OAuthError("oauth_response_too_large", "La respuesta OAuth supera el límite permitido.", 413)
    try:
        return json.loads(payload.decode("utf-8")) if payload.strip() else {}
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise OAuthError("oauth_invalid_response", "Atlassian devolvió una respuesta OAuth inválida.", 502) from None


def authorization_url(config: JiraConfig, state: str) -> str:
    if not config.oauth_login_configured:
        raise OAuthError(
            "oauth_not_configured",
            "Faltan JIRA_OAUTH_CLIENT_ID, JIRA_OAUTH_CLIENT_SECRET o JIRA_OAUTH_REDIRECT_URI en .env.",
        )
    # offline_access es obligatorio: sin él Atlassian no entrega refresh token.
    scopes = list(dict.fromkeys((*config.oauth_scopes, "offline_access")))
    query = urllib.parse.urlencode(
        {
            "audience": "api.atlassian.com",
            "client_id": config.oauth_client_id,
            "scope": " ".join(scopes),
            "redirect_uri": config.oauth_redirect_uri,
            "state": state,
            "response_type": "code",
            "prompt": "consent",
        }
    )
    return f"{AUTHORIZATION_URL}?{query}"


def exchange_code(
    config: JiraConfig,
    code: str,
    *,
    transport: Transport = _transport,
) -> dict[str, Any]:
    payload = _json_request(
        TOKEN_URL,
        method="POST",
        body={
            "grant_type": "authorization_code",
            "client_id": config.oauth_client_id,
            "client_secret": config.oauth_client_secret,
            "code": code,
            "redirect_uri": config.oauth_redirect_uri,
        },
        transport=transport,
    )
    if not payload.get("access_token"):
        raise OAuthError("oauth_invalid_token", "Atlassian no devolvió el access token OAuth.", 502)
    if not payload.get("refresh_token"):
        raise OAuthError(
            "oauth_missing_refresh_token",
            "Atlassian no devolvió refresh token: verificá que la app OAuth permita el scope offline_access.",
            502,
        )
    return payload


def refresh_token(
    config: JiraConfig,
    refresh: str,
    *,
    transport: Transport = _transport,
) -> dict[str, Any]:
    payload = _json_request(
        TOKEN_URL,
        method="POST",
        body={
            "grant_type": "refresh_token",
            "client_id": config.oauth_client_id,
            "client_secret": config.oauth_client_secret,
            "refresh_token": refresh,
        },
        transport=transport,
    )
    if not payload.get("access_token"):
        raise OAuthError("oauth_refresh_failed", "No se pudo renovar la sesión OAuth de Atlassian.", 401)
    return payload


def accessible_resources(access_token: str, *, transport: Transport = _transport) -> list[dict[str, Any]]:
    payload = _json_request(
        RESOURCES_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        transport=transport,
    )
    if not isinstance(payload, list):
        raise OAuthError("oauth_resources_invalid", "Atlassian no devolvió la lista de sitios accesibles.", 502)
    return [item for item in payload if isinstance(item, dict)]


def choose_resource(resources: list[dict[str, Any]], base_url: str) -> dict[str, Any]:
    wanted = normalize_base_url(base_url).casefold()
    matches = [item for item in resources if normalize_base_url(str(item.get("url") or "")).casefold() == wanted]
    if len(matches) == 1:
        return matches[0]
    if not matches and len(resources) == 1:
        return resources[0]
    if not matches:
        raise OAuthError("oauth_site_not_found", "El OAuth no devolvió el sitio Jira configurado.", 403)
    raise OAuthError("oauth_site_ambiguous", "El OAuth devolvió más de un sitio Jira coincidente.", 409)


def persist_env_values(path: Path, values: dict[str, str]) -> None:
    """Actualiza claves concretas conservando el resto del `.env` sin imprimir valores."""
    original: list[str] = []
    try:
        original = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        original = []
    seen: set[str] = set()
    lines: list[str] = []
    for line in original:
        stripped = line.strip()
        key = stripped.split("=", 1)[0].strip() if "=" in stripped and not stripped.startswith("#") else ""
        if key in values:
            lines.append(f"{key}={values[key]}")
            seen.add(key)
        else:
            lines.append(line)
    for key, value in values.items():
        if key not in seen:
            lines.append(f"{key}={value}")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    temporary.replace(path)


@dataclass
class OAuthTokenProvider:
    config: JiraConfig
    transport: Transport = _transport
    timeout: float = DEFAULT_TIMEOUT
    _access_token: str = ""
    _expires_at: float = 0.0
    _refresh_token: str = ""

    def __post_init__(self) -> None:
        self._refresh_token = self.config.oauth_refresh_token

    @property
    def secrets(self) -> tuple[str, ...]:
        return tuple(value for value in (self.config.oauth_client_secret, self._refresh_token, self._access_token) if value)

    def invalidate(self) -> None:
        self._access_token = ""
        self._expires_at = 0.0

    def access_token(self) -> str:
        if self._access_token and time.time() < self._expires_at - 60:
            return self._access_token
        if not self._refresh_token:
            raise OAuthError("oauth_not_configured", "Falta JIRA_OAUTH_REFRESH_TOKEN; ejecutá `py -3 -m integrations.jira.oauth login`.")
        payload = refresh_token(self.config, self._refresh_token, transport=self.transport)
        self._access_token = str(payload["access_token"])
        self._expires_at = time.time() + float(payload.get("expires_in") or 3600)
        rotated = str(payload.get("refresh_token") or self._refresh_token)
        if rotated != self._refresh_token:
            self._refresh_token = rotated
            persist_env_values(ENV_FILE, {"JIRA_OAUTH_REFRESH_TOKEN": rotated})
        return self._access_token


class _ExclusiveCallbackServer(HTTPServer):
    """Servidor de callback que no comparte el puerto con otro login en curso.

    `HTTPServer` activa SO_REUSEADDR; en Windows eso permite que dos procesos
    escuchen el mismo puerto y el callback llegue al login equivocado.
    """

    allow_reuse_address = False

    def server_bind(self) -> None:
        exclusive = getattr(socket, "SO_EXCLUSIVEADDRUSE", None)
        if exclusive is not None:
            self.socket.setsockopt(socket.SOL_SOCKET, exclusive, 1)
        super().server_bind()


_PAGE_DONE = "<html><body><p>Autorizacion completada. Podes cerrar esta ventana.</p></body></html>"
_PAGE_STALE = (
    "<html><body><p>Este enlace pertenece a un intento de autorizacion anterior y se ignoro. "
    "Usa la pestana que abrio el ultimo login.</p></body></html>"
)


def open_callback_server(redirect_uri: str, expected_state: str, callback: dict[str, str]) -> HTTPServer:
    """Abre el callback local. Solo acepta el path configurado y el `state` de esta sesión."""
    redirect = urllib.parse.urlparse(redirect_uri)
    if redirect.hostname not in {"127.0.0.1", "localhost"} or not redirect.port or redirect.path == "":
        raise OAuthError("oauth_callback_invalid", "JIRA_OAUTH_REDIRECT_URI debe ser un callback HTTP local completo.")

    class CallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802 - nombre requerido por http.server
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path != redirect.path:
                # favicon u otros pedidos del navegador: no cierran la espera.
                self._reply(404, "<html><body></body></html>")
                return
            values = urllib.parse.parse_qs(parsed.query)
            if values.get("state", [""])[0] != expected_state:
                # Callback de una sesión OAuth anterior: se ignora y se sigue esperando.
                callback["stale"] = str(int(callback.get("stale", "0")) + 1)
                self._reply(400, _PAGE_STALE)
                return
            callback["code"] = values.get("code", [""])[0]
            callback["error"] = values.get("error", [""])[0]
            callback["done"] = "1"
            self._reply(200, _PAGE_DONE)

        def _reply(self, status: int, page: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(page.encode("utf-8"))

        def log_message(self, _format: str, *_args: Any) -> None:
            return

    try:
        return _ExclusiveCallbackServer((redirect.hostname, redirect.port), CallbackHandler)
    except OSError:
        raise OAuthError(
            "oauth_port_busy",
            f"El puerto {redirect.port} ya está en uso: cerrá el otro login OAuth (u otro proceso) y reintentá.",
            409,
        ) from None


def wait_for_callback(server: HTTPServer, callback: dict[str, str], timeout: float) -> None:
    deadline = time.time() + timeout
    try:
        while not callback.get("done") and time.time() < deadline:
            server.timeout = max(0.1, min(1.0, deadline - time.time()))
            server.handle_request()
    finally:
        server.server_close()


def login(config: JiraConfig, *, timeout: float = 300.0, open_browser: bool = True) -> dict[str, str]:
    """Completa el login local, persiste refresh token/cloud id y devuelve un resumen seguro."""
    state = secrets.token_urlsafe(32)
    callback: dict[str, str] = {}
    # El servidor se abre antes de generar la URL: si el puerto está ocupado no se pide consentimiento.
    server = open_callback_server(config.oauth_redirect_uri, state, callback)
    try:
        url = authorization_url(config, state)
    except OAuthError:
        server.server_close()
        raise
    if not open_browser or not webbrowser.open(url):
        print("Abrí esta URL en el navegador para autorizar Jira:")
        print(url)
    print(f"Esperando la autorización (hasta {int(timeout)} s)...", flush=True)
    wait_for_callback(server, callback, timeout)
    if callback.get("error"):
        raise OAuthError("oauth_consent_denied", "El usuario canceló o Atlassian rechazó el consentimiento OAuth.", 403)
    if not callback.get("code"):
        raise OAuthError("oauth_callback_timeout", "No se recibió el callback OAuth dentro del tiempo esperado.", 408)
    tokens = exchange_code(config, callback["code"])
    resources = accessible_resources(str(tokens["access_token"]))
    resource = choose_resource(resources, config.base_url)
    values = {
        "JIRA_AUTH_MODE": "oauth",
        "JIRA_CLOUD_ID": str(resource.get("id") or ""),
        "JIRA_OAUTH_REFRESH_TOKEN": str(tokens["refresh_token"]),
    }
    if not values["JIRA_CLOUD_ID"]:
        raise OAuthError("oauth_cloud_id_missing", "El sitio OAuth no devolvió un cloud ID.", 502)
    persist_env_values(ENV_FILE, values)
    return {"site": normalize_base_url(str(resource.get("url") or config.base_url)), "name": str(resource.get("name") or ""), "cloud_id": values["JIRA_CLOUD_ID"]}


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Configura OAuth 2.0 3LO para Jira Cloud de VERA.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    login_parser = subparsers.add_parser("login", help="abre el consentimiento OAuth y guarda el refresh token local")
    login_parser.add_argument("--no-browser", action="store_true", help="imprime una URL nueva en vez de abrir el navegador")
    args = parser.parse_args(argv)
    config = JiraConfig.load()
    if args.command == "login":
        if not config.oauth_login_configured:
            print("Faltan JIRA_BASE_URL, JIRA_OAUTH_CLIENT_ID, JIRA_OAUTH_CLIENT_SECRET o JIRA_OAUTH_REDIRECT_URI en .env.")
            return 2
        try:
            result = login(config, open_browser=not args.no_browser)
        except OAuthError as exc:
            print(f"Error OAuth: {exc}")
            return 1
        print(f"OAuth configurado para {result['site']} ({result['name'] or 'sitio Jira'}).")
        print("El refresh token quedó guardado localmente; no se muestra en pantalla.")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
