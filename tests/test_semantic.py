"""Simulated Ollama failures. Real model observations are under artifacts/evaluation."""

import json

import httpx
import pytest

from medlynx.models import Hit, Result
from medlynx.provider import Ollama, ProviderError
from medlynx.retrieval.synthetic import DATASET, load_records
from medlynx.semantic import DIGEST, MODEL, LocalReader
from medlynx.workflow import execute


def tags(monkeypatch, digest=DIGEST):
    def get(url, **kwargs):
        assert url == "http://127.0.0.1:11434/api/tags"
        assert kwargs["trust_env"] is False
        return httpx.Response(
            200,
            request=httpx.Request("GET", url),
            json={"models": [{"name": MODEL, "digest": digest}]},
        )

    monkeypatch.setattr(httpx, "get", get)


def test_mismatched_digest(monkeypatch):
    tags(monkeypatch, "wrong")
    with pytest.raises(ProviderError):
        LocalReader()


@pytest.mark.parametrize("failure", ["schema", "unsupported", "disagree", "none"])
def test_hybrid_verification(monkeypatch, tmp_path, failure):
    tags(monkeypatch)
    record = load_records(DATASET)[0]["SYN001"]
    result = Result(
        source="synthetic",
        query="trial",
        order="test",
        total_matches=1,
        limit=1,
        hits=(Hit(record=record, rank=1),),
        status="ok",
    )
    prompts = []

    def chat(self, payload):
        prompts.append(payload["messages"])
        assert json.loads(prompts[-1][1]["content"]) == {"abstract": record.abstract}
        if "design" in payload["format"]["properties"]:
            content = {"design": "randomized", "total": 240}
            if failure == "schema" and len(prompts) == 1:
                content["total"] = False
            if failure == "unsupported":
                content["total"] = 1000
        else:
            content = {
                "role": "background" if failure == "disagree" else "compared",
                "metformin_events": 12,
                "comparator_events": 20,
            }
        return {"message": {"content": json.dumps(content)}}

    monkeypatch.setattr(Ollama, "chat", chat)
    db = tmp_path / "test.db"
    out = execute(
        {"mode": "hybrid", "source": "synthetic", "question": "Which synthetic studies qualify?"},
        db=db,
        retrieve=lambda *_: result,
    )
    calls = out["model_calls"]
    assert len(prompts) == len(calls) <= 3
    assert execute(db=db, run_id=out["run_id"]) == out
    if failure == "schema":
        assert [c["outcome"] for c in calls] == ["invalid_schema", "accepted", "accepted"]
        assert prompts[0] != prompts[1]
    if failure in {"unsupported", "disagree"}:
        assert out["terminal"] == "blocked"
        assert [call["outcome"] for call in calls[-2:]] == ["unsupported"] * 2
        assert calls[-1]["attempt"] == 2
    else:
        assert out["terminal"] == "verified"
        assert calls[-1]["task"] == "review"
        assert calls[-1]["reading"]["metformin_events"] == 12
