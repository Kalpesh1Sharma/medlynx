"""Shared metadata-export fixture with isolated database and credentials."""

from uuid import uuid4

import httpx
import pytest

from evaluation.data import load, source
from evaluation.run import run


@pytest.fixture
def v2():
    project = str(uuid4())

    def respond(request, spans, **overrides):
        if request.url.path == "/api/v2/sessions":
            assert request.url.params["name"] == "medlynx-evaluation"
            return httpx.Response(
                200, json={"items": [{"id": project, "name": "medlynx-evaluation"}]}
            )
        assert request.url.path.startswith("/api/v2/runs/")
        assert request.url.params["project_id"] == project
        items = {span["id"]: span for span in spans}
        span = items[request.url.path.split("/")[-1]]
        parents = []
        cursor = span
        while parent := cursor.get("parent_run_id"):
            parents.insert(0, parent)
            cursor = items[parent]
        body = {
            **span,
            "trace_id": cursor["id"],
            "project_id": project,
            "parent_run_ids": parents,
            **overrides,
        }
        return httpx.Response(
            200, json={k: body.get(k) for k in request.url.params.get_list("selects")}
        )

    return respond


@pytest.fixture
def sample(tmp_path, monkeypatch):
    import evaluation.run as runner

    monkeypatch.setattr(runner, "DB", tmp_path / "test.db")
    monkeypatch.setenv("LANGSMITH_API_KEY", "dummy-test-value")
    monkeypatch.delenv("LANGSMITH_ENDPOINT", raising=False)
    monkeypatch.delenv("LANGSMITH_WORKSPACE_ID", raising=False)
    r = source(load("development")[0])
    out, t = run("rules", retrieve=lambda *_: r)
    assert out["terminal"] == "verified"
    out["question"] = "secret@example.invalid"
    out["draft"]["notes"] = "private-access-token"
    return out, t
