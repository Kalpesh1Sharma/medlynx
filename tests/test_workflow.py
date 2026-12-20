import sqlite3

import pytest

from medlynx.models import Hit, Record, Result
from medlynx.workflow import execute

REQUEST = {
    "source": "synthetic",
    "question": "Which synthetic studies qualify under the screening rules?",
}


def retrieval(*, status="ok", size=70, source="synthetic"):
    live = source == "pubmed"
    r = Record(
        record_id="PMID:123" if live else "TEST",
        source_type=source,
        pmid="123" if live else None,
        url="https://pubmed.ncbi.nlm.nih.gov/123/" if live else None,
        title="Invented example",
        publication_types=(),
        publication_year=2025,
        abstract=f"Randomized trial enrolled {size} adults with type 2 diabetes. We compared metformin with placebo. The primary outcome was stroke.",
    )
    hits = () if status in ("empty", "failed") else (Hit(record=r, rank=1),)
    return Result(
        source=source,
        query="example",
        status=status,
        total_matches=0 if status == "empty" else 1,
        limit=1,
        order="test",
        hits=hits,
    )


@pytest.mark.parametrize(
    "question,status",
    [
        ("", "invalid"),
        ("Does it work?", "clarify"),
        ("Metformin for stroke in children", "unsupported"),
        ("PubMed cardiovascular metformin", "clarify"),
    ],
)
def test_validate_before_search(tmp_path, question, status):
    def fail(*a, **kw):
        pytest.fail("unexpected retrieval")

    report = execute({**REQUEST, "question": question}, db=tmp_path / "graph.db", retrieve=fail)
    assert report["status"] == status and report["steps"] == ["validate"]


@pytest.mark.parametrize("status", ["empty", "failed", "partial", "ok"])
def test_route_and_reopen(tmp_path, status):
    path = tmp_path / "graph.db"
    calls = []

    def retrieve(*a, **kw):
        calls.append(kw)
        return retrieval(status=status)

    report = execute(REQUEST, db=path, retrieve=retrieve)
    assert report["status"] == ("draft" if status == "ok" else status)
    assert report["steps"] == ["validate", "retrieve"] + (
        [] if status in ("empty", "failed") else ["screen", "summarize"]
    )
    if status in ("partial", "ok"):
        assert report["draft"]["rows"][0]["citation"] == "TEST"
        assert report["draft"]["rows"][0]["counts"] is None
    else:
        assert "draft" not in report
    reopened = execute(run_id=report["run_id"], db=path, retrieve=retrieve)
    assert reopened == report and calls == [{}]
    with sqlite3.connect(path) as conn:
        assert conn.execute("select count(*) from checkpoints").fetchone()[0] >= len(
            report["steps"]
        )


def test_zero_eligible(tmp_path):
    report = execute(REQUEST, db=tmp_path / "db", retrieve=lambda *_: retrieval(size=50))
    assert report["status"] == "no_eligible" and not report["draft"]["rows"]
    assert report["decisions"][0]["verdict"] == "Exclude"


def test_public_route_does_not_forward_user_question(tmp_path):
    def retrieve(source, query, **kwargs):
        assert "private" not in query and kwargs == {"limit": 4, "recent": True}
        return retrieval(source="pubmed")

    report = execute(
        {"source": "pubmed", "question": "private: metformin and stroke", "limit": 4},
        db=tmp_path / "db",
        retrieve=retrieve,
    )
    assert report["draft"]["source"] == "pubmed"
    assert report["draft"]["rows"][0]["citation"] == "PMID:123"
    assert "Fictional" not in str(report["draft"])


def test_reject_mixed_retrieval(tmp_path):
    report = execute(REQUEST, db=tmp_path / "db", retrieve=lambda *_: retrieval(source="pubmed"))
    assert report["status"] == "failed" and "draft" not in report


def test_bad_provider_preserves_successes(tmp_path):
    class Invalid:
        def extract(self, abstract, *, correction):
            return "not-json"

    result = retrieval()
    excluded = retrieval(size=40).hits[0].record.model_copy(update={"record_id": "OTHER"})
    combined = Result(
        source="synthetic",
        query="example",
        status="ok",
        total_matches=2,
        limit=2,
        hits=(*result.hits, Hit(record=excluded, rank=2)),
        order="test",
    )
    report = execute(
        {**REQUEST, "mode": "ollama"},
        db=tmp_path / "db",
        retrieve=lambda *_: combined,
        provider=Invalid(),
    )
    assert report["status"] == "extraction_incomplete"
    assert [d["verdict"] for d in report["decisions"]] == ["Needs Review", "Exclude"]
    assert not report["draft"]["rows"]


def test_tracing_blocked(tmp_path, monkeypatch):
    import langsmith

    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setattr(
        langsmith.Client, "create_run", lambda *a, **kw: pytest.fail("trace exported")
    )

    def retrieve(*args):
        assert langsmith.get_tracing_context()["enabled"] is False
        return retrieval()

    assert execute(REQUEST, db=tmp_path / "db", retrieve=retrieve)["status"] == "draft"
