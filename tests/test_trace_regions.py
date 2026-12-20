"""Transport tests use only fake credentials and in-memory LangSmith responses."""

import json
from copy import deepcopy
from uuid import uuid4

import httpx
import pytest

from evaluation import traces

AWS = "https://aws.api.smith.langchain.com"
GCP = "https://api.smith.langchain.com"


@pytest.mark.parametrize("origin", [None, AWS, GCP, GCP + "/"])
def test_region_and_workspace_on_writes_and_reads(sample, monkeypatch, origin, v2):
    if origin is not None:
        monkeypatch.setenv("LANGSMITH_ENDPOINT", origin)
    workspace = str(uuid4())
    if origin:
        monkeypatch.setenv("LANGSMITH_WORKSPACE_ID", workspace.upper())
    base = (origin or AWS).rstrip("/")
    spans = {}
    requests = []

    def respond(request):
        requests.append(request)
        if request.method == "POST":
            span = json.loads(request.content)
            spans[span["id"]] = span
            return httpx.Response(202)
        return v2(request, spans.values())

    result = traces.export(*sample, publish=True, transport=httpx.MockTransport(respond))
    assert result["status"] == "confirmed" and result["endpoint"] == base
    assert result["spans_checked"] == len(spans) == 6
    assert [str(req.url).split("?")[0] for req in requests] == [base + "/runs"] * len(spans) + [
        base + "/api/v2/sessions"
    ] + [base + "/api/v2/runs/" + ident for ident in spans]
    for req in requests:
        assert req.headers["x-api-key"] == "dummy-test-value"
        assert req.headers.get("x-tenant-id") == (workspace if origin else None)
    for private in (
        "dummy-test-value",
        workspace,
        "secret@example.invalid",
        "private-access-token",
    ):
        assert private not in json.dumps([result, spans])
    assert all(item["inputs"] == {} for item in spans.values())


@pytest.mark.parametrize(
    "origin",
    [
        "",
        "http://aws.api.smith.langchain.com",
        "https://example.invalid",
        AWS + ".invalid",
        GCP + "@example.invalid",
        AWS + ":443",
        GCP + "/runs",
        AWS + "?q=x",
        GCP + "#x",
        AWS + "//",
        GCP + "\n",
        "https://aws.smith.langchain.com",
    ],
)
def test_invalid_endpoint_before_secret_access(sample, monkeypatch, origin):
    monkeypatch.setenv("LANGSMITH_ENDPOINT", origin)
    monkeypatch.setattr(traces, "credential", lambda: pytest.fail("credential read"))
    result = traces.export(
        *sample, publish=True, transport=httpx.MockTransport(lambda _: pytest.fail("network"))
    )
    assert result == {"status": "invalid_endpoint"}


def test_invalid_workspace_and_preview_do_not_read_key(sample, monkeypatch):
    monkeypatch.setenv("LANGSMITH_WORKSPACE_ID", "invalid-private-id")
    monkeypatch.setattr(traces, "credential", lambda: pytest.fail("credential read"))
    transport = httpx.MockTransport(lambda _: pytest.fail("network"))
    assert traces.export(*sample, transport=transport)["status"] == "local_only"
    assert traces.export(*sample, publish=True, transport=transport) == {
        "status": "invalid_workspace"
    }


def test_credential_precedence(sample, monkeypatch, tmp_path):
    key = tmp_path / "test-key"
    key.write_text("file-only-test-value\n", encoding="ascii")
    monkeypatch.setattr(traces, "KEY", key)
    assert traces.credential() == "dummy-test-value"
    monkeypatch.delenv("LANGSMITH_API_KEY")
    assert traces.credential() == "file-only-test-value"


@pytest.mark.parametrize("code", [301, 302, 307, 308, 403])
@pytest.mark.parametrize("method", ["POST", "GET"])
def test_refusal_no_redirect_retry_or_fallback(sample, code, method):
    before = deepcopy(sample)
    seen = []

    def respond(request):
        seen.append((request.method, request.url.host))
        if request.method != method:
            return httpx.Response(202)
        return httpx.Response(
            code,
            headers={"Location": "https://example.invalid/stolen"},
            text="private provider diagnostic",
        )

    result = traces.export(*sample, publish=True, transport=httpx.MockTransport(respond))
    assert result == {"status": "http_failure", "code": code}
    assert sample == before
    assert len(seen) == (1 if method == "POST" else 7)
    assert all(host == "aws.api.smith.langchain.com" for _, host in seen)


@pytest.mark.parametrize(
    "changed",
    [
        {"outputs": {}},
        {"error": "private"},
        {"inputs": {"raw": 1}},
        {"project_id": "wrong"},
        {"parent_run_ids": ["wrong"]},
    ],
)
def test_bad_metadata_cannot_confirm_export(sample, changed, v2):
    spans = {}

    def respond(request):
        if request.method == "POST":
            item = json.loads(request.content)
            spans[item["id"]] = item
            return httpx.Response(202)
        return v2(request, spans.values(), **changed)

    assert traces.export(*sample, publish=True, transport=httpx.MockTransport(respond)) == {
        "status": "readback_mismatch"
    }


@pytest.mark.parametrize("visible", [True, False])
def test_delayed_indexing_only_retries_get(sample, monkeypatch, visible, v2):
    delays = []
    monkeypatch.setattr(traces, "sleep", delays.append)
    writes = []
    reads = []

    def respond(request):
        if request.method == "POST":
            writes.append(json.loads(request.content))
            return httpx.Response(202)
        if request.url.path.endswith("/sessions"):
            return v2(request, writes)
        reads.append(request.url.path.split("/")[-1])
        if not visible or len(reads) < 5:
            return httpx.Response(404)
        return v2(request, writes)

    result = traces.export(*sample, publish=True, transport=httpx.MockTransport(respond))
    assert delays == [1, 2, 4, 8]
    assert len(writes) == 6
    assert reads[:5] == [sample[0]["run_id"]] * 5
    if visible:
        assert result["status"] == "confirmed" and len(reads) == 10
    else:
        assert result == {"status": "http_failure", "code": 404} and len(reads) == 5
