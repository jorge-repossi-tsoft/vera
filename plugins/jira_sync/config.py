"""Configuración de la sincronización GRAPH -> Jira.

Las credenciales se leen solo desde variables de entorno o desde el `.env`
local del proyecto. Nunca se imprimen, se registran en logs ni se devuelven.
"""

from __future__ import annotations

import os
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(os.getenv("JIRA_PROJECT_ROOT") or Path.cwd()).resolve()
ENV_FILE = Path(os.getenv("JIRA_ENV_FILE") or (PROJECT_ROOT / ".env")).resolve()
API_TOKEN_REQUIRED_VARS = ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN", "JIRA_PROJECT_KEY")
OAUTH_REQUIRED_VARS = (
    "JIRA_BASE_URL",
    "JIRA_PROJECT_KEY",
    "JIRA_CLOUD_ID",
    "JIRA_OAUTH_CLIENT_ID",
    "JIRA_OAUTH_CLIENT_SECRET",
    "JIRA_OAUTH_REFRESH_TOKEN",
)
STATUS_VARS = (("new", "JIRA_STATUS_TODO"), ("indeterminate", "JIRA_STATUS_IN_PROGRESS"), ("done", "JIRA_STATUS_DONE"))
_TRUE = {"1", "true", "yes", "y", "si", "sí", "on"}
_FALSE = {"0", "false", "no", "n", "off"}


def load_env_file(path: Path) -> dict[str, str]:
    """Lee pares KEY=VALUE de un .env simple, sin ejecutar nada."""
    values: dict[str, str] = {}
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return values
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("export "):
            stripped = stripped[len("export "):].lstrip()
        key, separator, raw = stripped.partition("=")
        if separator:
            values[key.strip()] = raw.strip().strip("\"'")
    return values


def normalize_base_url(value: str) -> str:
    """Reduce cualquier URL pegada del navegador a `https://sitio.atlassian.net`."""
    value = value.strip()
    if not value:
        return ""
    if "://" not in value:
        value = f"https://{value}"
    parsed = urllib.parse.urlparse(value)
    if not parsed.netloc:
        return ""
    return f"{parsed.scheme or 'https'}://{parsed.netloc}"


def _flag(value: str | None, default: bool) -> bool:
    if value is None or not value.strip():
        return default
    lowered = value.strip().lower()
    if lowered in _TRUE:
        return True
    if lowered in _FALSE:
        return False
    return default


@dataclass(frozen=True)
class JiraConfig:
    base_url: str
    email: str
    api_token: str = field(repr=False)
    project_key: str
    issue_type: str | None = None
    status_names: dict[str, str] = field(default_factory=dict)
    enabled: bool = True
    sync_progress: bool = True
    sync_pull: bool = True
    auth_mode: str = "api_token"
    cloud_id: str = ""
    oauth_client_id: str = field(default="", repr=False)
    oauth_client_secret: str = field(default="", repr=False)
    oauth_refresh_token: str = field(default="", repr=False)
    oauth_redirect_uri: str = "http://127.0.0.1:8765/oauth/callback"
    oauth_scopes: tuple[str, ...] = ()

    @property
    def missing(self) -> list[str]:
        values = {
            "JIRA_BASE_URL": self.base_url,
            "JIRA_EMAIL": self.email,
            "JIRA_API_TOKEN": self.api_token,
            "JIRA_PROJECT_KEY": self.project_key,
            "JIRA_CLOUD_ID": self.cloud_id,
            "JIRA_OAUTH_CLIENT_ID": self.oauth_client_id,
            "JIRA_OAUTH_CLIENT_SECRET": self.oauth_client_secret,
            "JIRA_OAUTH_REFRESH_TOKEN": self.oauth_refresh_token,
        }
        required = OAUTH_REQUIRED_VARS if self.auth_mode == "oauth" else API_TOKEN_REQUIRED_VARS
        return [name for name in required if not values[name]]

    @property
    def configured(self) -> bool:
        return not self.missing

    @property
    def oauth_login_configured(self) -> bool:
        """Indica si se puede iniciar el login aunque aún no exista refresh token."""
        return bool(self.base_url and self.oauth_client_id and self.oauth_client_secret and self.oauth_redirect_uri)

    @classmethod
    def load(cls, env_file: Path | None = None) -> "JiraConfig":
        file_values = load_env_file(env_file or ENV_FILE)

        def get(name: str) -> str | None:
            value = os.getenv(name)
            if value is None or not value.strip():
                value = file_values.get(name)
            return value.strip() if value and value.strip() else None

        auth_mode = (get("JIRA_AUTH_MODE") or "").lower()
        if auth_mode not in {"api_token", "oauth"}:
            auth_mode = "oauth" if get("JIRA_OAUTH_REFRESH_TOKEN") else "api_token"
        scope_text = get("JIRA_OAUTH_SCOPES") or "read:jira-user read:jira-work write:jira-work"
        oauth_scopes = tuple(item for item in scope_text.replace(",", " ").split() if item)
        status_names = {category: name for category, var in STATUS_VARS if (name := get(var))}
        return cls(
            base_url=normalize_base_url(get("JIRA_BASE_URL") or ""),
            email=get("JIRA_EMAIL") or "",
            api_token=get("JIRA_API_TOKEN") or "",
            project_key=(get("JIRA_PROJECT_KEY") or "").upper(),
            issue_type=get("JIRA_ISSUE_TYPE"),
            status_names=status_names,
            enabled=_flag(get("JIRA_SYNC_ENABLED"), True),
            sync_progress=_flag(get("JIRA_SYNC_PROGRESS"), True),
            sync_pull=_flag(get("JIRA_SYNC_PULL"), True),
            auth_mode=auth_mode,
            cloud_id=get("JIRA_CLOUD_ID") or "",
            oauth_client_id=get("JIRA_OAUTH_CLIENT_ID") or "",
            oauth_client_secret=get("JIRA_OAUTH_CLIENT_SECRET") or "",
            oauth_refresh_token=get("JIRA_OAUTH_REFRESH_TOKEN") or "",
            oauth_redirect_uri=get("JIRA_OAUTH_REDIRECT_URI") or "http://127.0.0.1:8765/oauth/callback",
            oauth_scopes=oauth_scopes,
        )
