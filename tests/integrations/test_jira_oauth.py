from __future__ import annotations

import json
import urllib.parse
from pathlib import Path

from integrations.jira.client import JiraClient
from integrations.jira.config import JiraConfig
from integrations.jira.oauth import (
    OAuthTokenProvider,
    authorization_url,
    choose_resource,
    exchange_code,
)
from integrations.jira.sync import SyncState


def _oauth_config(**overrides: object) -> JiraConfig:
    values: dict[str, object] = {
        "base_url": "https://one-atlas-csoh.atlassian.net",
        "email": "",
        "api_token": "",
        "project_key": "VERA",
        "auth_mode": "oauth",
        "cloud_id": "cloud-123",
        "oauth_client_id": "client-123",
        "oauth_client_secret": "client-secret",
        "oauth_refresh_token": "refresh-old",
        "oauth_redirect_uri": "http://127.0.0.1:8765/oauth/callback",
        "oauth_scopes": ("read:jira-user", "read:jira-work", "write:jira-work"),
    }
    values.update(overrides)
    return JiraConfig(**values)  # type: ignore[arg-type]


def test_authorization_url_contains_oauth_parameters() -> None:
    url = authorization_url(_oauth_config(), "state-123")
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    assert query["audience"] == ["api.atlassian.com"]
    assert query["client_id"] == ["client-123"]
    assert query["redirect_uri"] == ["http://127.0.0.1:8765/oauth/callback"]
    assert query["state"] == ["state-123"]
    assert set(query["scope"][0].split()) == {"read:jira-user", "read:jira-work", "write:jira-work", "offline_access"}


def test_exchange_code_uses_authorization_code_without_exposing_response() -> None:
    requests: list[tuple[str, dict[str, object]]] = []

    def transport(request, _timeout):
        requests.append((request.full_url, json.loads(request.data.decode("utf-8"))))
        return 200, b'{"access_token":"access-123","refresh_token":"refresh-123","expires_in":3600}'

    payload = exchange_code(_oauth_config(), "authorization-code", transport=transport)
    assert payload["access_token"] == "access-123"
    assert requests[0][0].endswith("/oauth/token")
    assert requests[0][1]["code"] == "authorization-code"
    assert requests[0][1]["client_secret"] == "client-secret"


def test_choose_resource_matches_the_configured_site() -> None:
    resource = choose_resource(
        [
            {"id": "other", "url": "https://other.atlassian.net", "name": "Other"},
            {"id": "target", "url": "https://one-atlas-csoh.atlassian.net", "name": "VERA"},
        ],
        "https://one-atlas-csoh.atlassian.net/jira/software/projects/VERA/boards/1",
    )
    assert resource["id"] == "target"


def test_oauth_client_refreshes_and_rotates_refresh_token(tmp_path: Path, monkeypatch) -> None:
    import integrations.jira.oauth as oauth

    env_file = tmp_path / ".env"
    env_file.write_text("JIRA_AUTH_MODE=oauth\n", encoding="utf-8")
    monkeypatch.setattr(oauth, "ENV_FILE", env_file)
    calls: list[str] = []

    def transport(request, _timeout):
        calls.append(request.full_url)
        return 200, b'{"access_token":"access-rotated","refresh_token":"refresh-new","expires_in":3600}'

    provider = OAuthTokenProvider(_oauth_config(), transport=transport)
    assert provider.access_token() == "access-rotated"
    assert provider.access_token() == "access-rotated"
    assert calls == ["https://auth.atlassian.com/oauth/token"]
    assert "JIRA_OAUTH_REFRESH_TOKEN=refresh-new" in env_file.read_text(encoding="utf-8")


def test_oauth_jira_client_uses_atlassian_api_and_bearer_auth() -> None:
    requests: list[tuple[str, str]] = []

    def transport(request, _timeout):
        requests.append((request.full_url, request.headers.get("Authorization", "")))
        if request.full_url.endswith("/oauth/token"):
            return 200, b'{"access_token":"access-123","expires_in":3600}'
        return 200, b'{"accountId":"account-1","displayName":"Jorge"}'

    client = JiraClient(_oauth_config(), transport=transport)
    assert client.myself()["accountId"] == "account-1"
    assert requests[0][0] == "https://auth.atlassian.com/oauth/token"
    assert requests[1][0] == "https://api.atlassian.com/ex/jira/cloud-123/rest/api/3/myself"
    assert requests[1][1] == "Bearer access-123"


def test_reinitialize_site_backs_up_only_the_selected_project(tmp_path: Path) -> None:
    state_path = tmp_path / "jira-map.json"
    state = SyncState(
        state_path,
        {
            "version": 1,
            "projects": {
                "VERA": {"issues": {"T-1": {"key": "VERA-99"}}, "baseline_closed": []},
                "OTHER": {"issues": {"T-2": {"key": "OTHER-1"}}, "baseline_closed": []},
            },
        },
    )
    backup = state.reinitialize_project("VERA", site="https://one-atlas-csoh.atlassian.net", cloud_id="cloud-123", backup_dir=tmp_path / "backup")
    state.save()
    assert backup is not None and backup.exists()
    assert state.project("VERA") == {
        "baseline_closed": [],
        "issues": {},
        "site": "https://one-atlas-csoh.atlassian.net",
        "cloud_id": "cloud-123",
    }
    assert state.project("OTHER")["issues"]["T-2"]["key"] == "OTHER-1"


def _free_port() -> int:
    import socket

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def _hit(url: str) -> int:
    import urllib.error
    import urllib.request

    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code


def test_callback_ignores_stale_state_and_unrelated_paths() -> None:
    import threading

    from integrations.jira.oauth import open_callback_server, wait_for_callback

    port = _free_port()
    redirect = f"http://127.0.0.1:{port}/oauth/callback"
    callback: dict[str, str] = {}
    server = open_callback_server(redirect, "nuevo", callback)
    waiter = threading.Thread(target=wait_for_callback, args=(server, callback, 10.0))
    waiter.start()
    assert _hit(f"http://127.0.0.1:{port}/favicon.ico") == 404
    assert _hit(f"{redirect}?state=viejo&code=codigo-viejo") == 400
    assert not callback.get("done")
    assert _hit(f"{redirect}?state=nuevo&code=codigo-nuevo") == 200
    waiter.join(timeout=10)
    assert not waiter.is_alive()
    assert callback["code"] == "codigo-nuevo"
    assert callback["stale"] == "1"


def test_callback_reports_busy_port_instead_of_sharing_it() -> None:
    import pytest

    from integrations.jira.oauth import OAuthError, open_callback_server

    port = _free_port()
    redirect = f"http://127.0.0.1:{port}/oauth/callback"
    first = open_callback_server(redirect, "a", {})
    try:
        with pytest.raises(OAuthError) as raised:
            open_callback_server(redirect, "b", {})
        assert raised.value.code == "oauth_port_busy"
    finally:
        first.server_close()
