"""Configuración de la sincronización GRAPH -> Jira.

Las credenciales se leen solo desde variables de entorno o desde el `.env`
local del proyecto. Nunca se imprimen, se registran en logs ni se devuelven.
"""

from __future__ import annotations

import os
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"
REQUIRED_VARS = ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN", "JIRA_PROJECT_KEY")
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

    @property
    def missing(self) -> list[str]:
        values = {
            "JIRA_BASE_URL": self.base_url,
            "JIRA_EMAIL": self.email,
            "JIRA_API_TOKEN": self.api_token,
            "JIRA_PROJECT_KEY": self.project_key,
        }
        return [name for name in REQUIRED_VARS if not values[name]]

    @property
    def configured(self) -> bool:
        return not self.missing

    @classmethod
    def load(cls, env_file: Path | None = None) -> "JiraConfig":
        file_values = load_env_file(env_file or ENV_FILE)

        def get(name: str) -> str | None:
            value = os.getenv(name)
            if value is None or not value.strip():
                value = file_values.get(name)
            return value.strip() if value and value.strip() else None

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
        )
