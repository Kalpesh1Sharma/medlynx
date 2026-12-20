"""Frozen references, independent criticism, local budget and trace privacy regressions."""

import json
import subprocess
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError
from test_semantic import tags

from evaluation import traces
from evaluation.challenge import challenge
from evaluation.data import load, source
from evaluation.score import classification
from medlynx.agents.critic import contrary_passages
from medlynx.agents.eligibility import screen
from medlynx.models import Dataset
from medlynx.provider import Ollama, ProviderError
from medlynx.semantic import LocalReader


def test_reference_integrity():
    dev, hold = load("development"), load("heldout")
    assert len({r["id"] for r in dev + hold}) == 32
    for case in dev + hold:
        assert case["reason"] and set(case["facts"]) == set(case["witnesses"])
        for key, refs in case["witnesses"].items():
            assert bool(refs) == (case["facts"][key] is not None)
            assert all(1 <= i <= len(case["sentences"]) for i in refs)
    assert all("verdict" not in h.record.model_dump() for h in source(*dev).hits)


def test_protected_files():
    for pattern, expected in [
        ("*.pdf", "41e3cd9db4c29bbb94c5bc7dc3524d17f8f0a7325b8d14ae4d99e67caa147464"),
        ("*.json", "01d69e16bbb6fc0bd6ef25e5491c94739eacc55b1dc6cdca9ca8d6818b7310e5"),
    ]:
        assert sha256(next(Path("requirements").glob(pattern)).read_bytes()).hexdigest() == expected
    for path in [".medlynx/private/langsmith.key", ".env", ".medlynx/assessment.sqlite"]:
        subprocess.run(["git", "check-ignore", "-q", path], check=True)


def test_undefined_precision_and_recall():
    scores = classification([{"expected": "Include", "actual": "Needs Review"}])
    assert scores["class_metrics"]["Include"]["precision"] is None
    assert scores["class_metrics"]["Needs Review"]["recall"] is None
    assert scores["macro_f1"] is None and scores["include_positive"]["fn"] == 1


def test_index_still_requires_year():
    r = source(load("development")[0]).hits[0].record.model_copy(update={"publication_year": None})
    assert "year" in screen(r).missing
    with pytest.raises(ValidationError):
        Dataset(dataset_name="sample", description="test", usage="test", records=(r,))


@pytest.mark.parametrize("idx", [2, 3, 4])
def test_correlated_negations(idx):
    record = source(load("development")[idx]).hits[0].record
    assert screen(record).verdict == "Exclude"
    assert list(contrary_passages(record.abstract))


def test_critic_challenges(tmp_path):
    result = challenge(db=tmp_path / "graph.db")
    assert result["detected"] == result["errors"] == 16
    assert result["false_rejections"] == 0 and result["controls"] == 3
    assert [x["terminal"] for x in result["loops"]] == ["verified", "revision_exhausted"]


@pytest.mark.parametrize(
    "text",
    [
        "Adults treated with two medications (metformin, insulin) were randomly assigned (1:1) to placebo or aspirin.",
        "Participants randomly assigned to one agent or another, added to baseline metformin.",
    ],
)
def test_background_is_not_randomized_intervention(text):
    rec = source(load("development")[0]).hits[0].record
    rec = rec.model_copy(update={"abstract": "131 participants were randomly assigned. " + text})
    assert screen(rec).value("metformin") is False
    assert screen(rec).value("sample_size") == 131


def test_timeout_budget_and_long_public_input(monkeypatch):
    tags(monkeypatch)
    calls = []

    def timeout(request):
        calls.append(json.loads(request.content))
        raise httpx.ReadTimeout("do not expose this")

    r = source(load("development")[0]).hits[0].record
    r = r.model_copy(
        update={
            "record_id": "PMID:9",
            "source_type": "pubmed",
            "pmid": "9",
            "url": "https://pubmed.ncbi.nlm.nih.gov/9/",
            "abstract": "sample " * 500,
        }
    )
    client = LocalReader()
    client.client = Ollama(httpx.MockTransport(timeout))
    monkeypatch.setattr("medlynx.semantic.sleep", lambda _: None)
    with pytest.raises(ProviderError):
        client.read(r, "screen", lambda _: True)
    assert len(calls) == 2 and calls[0]["options"]["num_ctx"] == 4608
    assert [c.outcome for c in client.calls] == ["timeout", "timeout"]
    with pytest.raises(ProviderError):
        client.read(r.model_copy(update={"abstract": "x" * 4097}), "screen", lambda _: True)
    assert len(calls) == 2


def test_inspect_actual_outbound_bytes_and_readback(sample, v2):
    out, t = sample
    items = {}

    def handle(request):
        assert request.url.host == "aws.api.smith.langchain.com"
        if request.method == "POST":
            assert str(request.url) == traces.API
            obj = json.loads(request.content)
            assert obj["inputs"] == {}
            assert set(obj) <= {
                "id",
                "parent_run_id",
                "name",
                "session_name",
                "run_type",
                "inputs",
                "outputs",
                "start_time",
                "end_time",
                "error",
            }
            assert "dummy-test-value" not in request.content.decode()
            items[obj["id"]] = obj
            return httpx.Response(202)
        return v2(request, items.values())

    reported = traces.export(out, t, publish=True, transport=httpx.MockTransport(handle))
    assert reported["status"] == "confirmed" and len(items) == 6
    raw = json.dumps(items)
    for forbidden in (
        "DEV01",
        "example.invalid",
        "private-access-token",
        "placebo",
        "metformin",
        "abstract",
        "draft_json",
        "Gmail",
    ):
        assert forbidden not in raw
    assert "input_tokens" not in raw


def test_original_corpus_ids_never_export(sample):
    out, t = sample
    out["decisions"][0]["record_id"] = "SYN001"
    assert traces.export(
        out, t, publish=True, transport=httpx.MockTransport(lambda _: pytest.fail("network"))
    ) == {"status": "export_unverified"}


def test_export_requires_credential(sample, monkeypatch, tmp_path):
    out, t = sample
    monkeypatch.delenv("LANGSMITH_API_KEY")
    monkeypatch.setattr(traces, "KEY", tmp_path / "absent")
    assert traces.export(
        out, t, publish=True, transport=httpx.MockTransport(lambda _: pytest.fail("network"))
    ) == {"status": "credential_missing"}


@pytest.mark.parametrize("case", ["review", "delivery", "blocked", "bad_field", "unknown_node"])
def test_no_unapproved_or_raw_state_exports(sample, case):
    out, t = sample
    if case == "review":
        out["review"] = True
    if case == "delivery":
        out["delivery"] = {"gmail_id": "sensitive"}
    if case == "blocked":
        out["terminal"] = "blocked"
    if case == "bad_field":
        t["ms"] = "private"
    if case == "unknown_node":
        t["spans"][0]["name"] = "private"
    result = traces.export(
        out, t, publish=True, transport=httpx.MockTransport(lambda _: pytest.fail("network"))
    )
    assert result == {"status": "export_unverified"}


@pytest.mark.parametrize("failure", [403, 503, 307, "timeout", "bad_readback"])
def test_failing_export_never_changes_state(sample, failure):
    out, t = sample
    before = deepcopy(out)
    calls = []

    def fail(request):
        calls.append(1)
        if failure == "timeout":
            raise httpx.ReadTimeout("sensitive")
        if failure == "bad_readback":
            return httpx.Response(200, json={})
        return httpx.Response(failure, text="sensitive")

    reported = traces.export(out, t, publish=True, transport=httpx.MockTransport(fail))
    assert out == before and not out["review"] and "delivery" not in out
    assert reported["status"] != "confirmed" and "sensitive" not in str(reported)
    assert len(calls) == (7 if failure == "bad_readback" else 1)
