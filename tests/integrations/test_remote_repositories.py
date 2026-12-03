import io
import json
import zipfile
from pathlib import Path

import pytest

from integrations.remote_repositories import (
    GitHubProvider,
    GitLabProvider,
    RemoteIntegrationError,
    analyze_remote,
    normalize_diff,
    provider_statuses,
)


class _Response:
    def __init__(self, payload: bytes):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, _limit=-1):
        return self.payload


def test_provider_status_is_read_only_and_does_not_expose_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VERA_GITHUB_TOKEN", "secret-value")
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)

    status = provider_statuses()[0]

    assert status["configured"] is True
    assert status["read_only"] is True
    assert "secret-value" not in json.dumps(status)


def test_github_and_gitlab_adapters_parse_projects_without_real_network(monkeypatch: pytest.MonkeyPatch) -> None:
    payloads = iter(
        [
            json.dumps([{"id": 1, "name": "vera", "full_name": "acme/vera", "default_branch": "main", "html_url": "https://github.com/acme/vera", "visibility": "private", "updated_at": "today"}]).encode(),
            json.dumps([{"id": 2, "name": "vera", "path_with_namespace": "acme/vera", "default_branch": "main", "web_url": "https://gitlab.com/acme/vera", "visibility": "private", "last_activity_at": "today"}]).encode(),
        ]
    )
    monkeypatch.setenv("VERA_GITHUB_TOKEN", "github-secret")
    monkeypatch.setenv("VERA_GITLAB_TOKEN", "gitlab-secret")
    monkeypatch.setattr("urllib.request.urlopen", lambda *_args, **_kwargs: _Response(next(payloads)))

    github = GitHubProvider().list_projects()
    gitlab = GitLabProvider().list_projects()

    assert github[0].full_name == "acme/vera"
    assert gitlab[0].project_id == "2"


def test_missing_token_is_explained_without_attempting_network(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VERA_GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.setattr("integrations.remote_repositories._local_env", lambda _name: None)

    with pytest.raises(RemoteIntegrationError, match="VERA_GITHUB_TOKEN"):
        GitHubProvider().list_projects()


def test_github_archive_uses_github_media_type(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VERA_GITHUB_TOKEN", "test-token")
    captured: dict[str, str | None] = {}

    def fake_urlopen(request, **_kwargs):
        captured["accept"] = request.headers.get("Accept")
        return _Response(b"zip-payload")

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)

    payload = GitHubProvider().archive("acme/vera", "develop")

    assert payload == b"zip-payload"
    assert captured["accept"] == "application/vnd.github+json"


def test_normalize_diff_keeps_hunks_and_line_numbers() -> None:
    diff = normalize_diff(
        "github",
        "acme/vera",
        [{"filename": "src/app.ts", "status": "modified", "additions": 1, "deletions": 1, "patch": "@@ -1,2 +1,2 @@\n-old()\n+new()\n context"}],
    )

    assert diff[0]["new_path"] == "src/app.ts"
    assert diff[0]["hunks"][0]["lines"][0] == {"kind": "remove", "old_line": 1, "new_line": None, "text": "old()"}
    assert diff[0]["hunks"][0]["lines"][1]["kind"] == "add"


def test_analyze_remote_uses_archive_and_only_links_changed_files(monkeypatch: pytest.MonkeyPatch) -> None:
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("vera-head/src/app.ts", "// TODO: replace this\nexport function app() { return 1 }\n")
        zipped.writestr("vera-head/package.json", json.dumps({"scripts": {"benchmark": "node scripts/benchmark.js"}}))
        zipped.writestr("vera-head/scripts/benchmark.js", "console.log('VERA_BENCHMARK_JSON {\\\"results\\\":[]}')\n")
        zipped.writestr("vera-head/README.md", "readme\n")

    class FakeProvider:
        def compare(self, project, base, head):
            return {"base": base, "head": head, "files": [{"filename": "src/app.ts", "status": "modified", "patch": "@@ -1 +1 @@\n-old\n+// TODO: replace this"}]}

        def archive(self, project, ref):
            return archive.getvalue()

    monkeypatch.setattr("integrations.remote_repositories.provider", lambda _name: FakeProvider())

    result = analyze_remote("github", "acme/vera", "main", "feature")

    assert result["summary"]["changed_files"] == 1
    assert result["summary"]["improvements"] >= 1
    assert result["improvements"][0]["remote_scope"] == "changed_file"
    assert result["benchmarks"][0]["script"] == "benchmark"
    assert result["scalability"]["benchmark"]["status"] == "detected_not_executed"
    serialized = json.dumps(result).lower()
    assert "github-secret" not in serialized
    assert "gitlab-secret" not in serialized


def test_analyze_remote_can_read_one_branch_without_comparing(monkeypatch: pytest.MonkeyPatch) -> None:
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("vera-head/package.json", json.dumps({"scripts": {"benchmark": "node scripts/benchmark.js"}}))
        zipped.writestr("vera-head/scripts/benchmark.js", "console.log('VERA_BENCHMARK_JSON {\\\"results\\\":[]}')\n")

    class FakeProvider:
        def compare(self, *_args):
            raise AssertionError("no se debe comparar cuando se analiza una sola rama")

        def archive(self, _project, _ref):
            return archive.getvalue()

    monkeypatch.setattr("integrations.remote_repositories.provider", lambda _name: FakeProvider())

    result = analyze_remote("github", "acme/vera", "", "develop")

    assert result["remote"]["mode"] == "branch"
    assert result["remote"]["base"] == ""
    assert result["remote"]["head"] == "develop"
    assert result["benchmarks"]
